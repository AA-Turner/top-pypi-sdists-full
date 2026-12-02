"""Run the drain rig's whole comparison matrix and print it as markdown tables.

One invocation instead of a dozen, because the interesting numbers are all
*ratios* — this dispatch shape against that one, this payload against that one —
and a ratio assembled from runs typed out by hand at different times on a laptop
doing different things is not a ratio anyone should trust. Running the pair
back-to-back in one process is what makes the comparison mean something.

Each row prints the drain ceiling at the best batch, the worst steady-state
flush, and what was shed and of which record type. The last of those is the
regression check: the two-lane queue's whole claim is that a saturated run sheds
`span` and nothing else, so a row naming any other record type is a defect
however good its throughput looks.

    python -m tests.load sweep                  # everything
    python -m tests.load sweep --only dispatch  # one section

Read for shape, not absolute capacity: the transport models an uplink and an
RTT rather than crossing a real network. `docs/plans/2026-08-20-trace-ingest-load-testing.md`
says what that does and does not license you to conclude.
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict, dataclass, field
from typing import Any

from . import drain, rlm_shape

# The comparison the fan-out fix exists for: same workload, same payload, same
# transport, one difference. Payload sizes span the range because the gain's
# mechanism (N traces, N round trips) predicts the ratio holds across them, and a
# prediction that holds across a 64× payload range is worth more than one point.
_DISPATCH_PAYLOADS = (1024, 4096, 16384, 65536)

# What a saturated producer does. Paced above the ceiling so the queue is
# genuinely the thing under test — an unpaced producer finishes before the
# arithmetic has time to play out, and then the run says nothing about shedding.
_SATURATION_QUEUES = (500, 2000, 10000)


@dataclass
class Row:
    label: str
    ceiling_best: float
    ceiling_steady: float
    flush_worst_steady: float
    dropped: int
    dropped_by_type: dict[str, int] = field(default_factory=dict)
    first_drop_after_s: float | None = None
    exported: int = 0

    @property
    def shed_summary(self) -> str:
        if not self.dropped:
            return "none"
        return ", ".join(f"{k}={v}" for k, v in sorted(self.dropped_by_type.items()))


def _row(label: str, result: drain.DrainResult) -> Row:
    return Row(
        label=label,
        ceiling_best=result.ceiling_best_batch,
        ceiling_steady=result.ceiling_at_batch_size,
        flush_worst_steady=result.flush_seconds_max_steady,
        dropped=result.dropped,
        dropped_by_type=result.dropped_by_type,
        first_drop_after_s=result.first_drop_after_s,
        exported=result.exported,
    )


def _plan(**overrides: Any) -> drain.DrainPlan:
    shape = rlm_shape.RlmShape(
        spans=overrides.pop("spans", 200),
        turns=overrides.pop("turns", 8),
        field_bytes=overrides.pop("field_bytes", 4096),
    )
    return drain.DrainPlan(shape=shape, **overrides)


def _table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join(["---"] * len(header)) + "|"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def dispatch_shape() -> tuple[str, list[Row]]:
    """Per-trace span dispatch against the one-worker-for-all-traces shape."""
    rows: list[Row] = []
    table: list[list[str]] = []
    for payload in _DISPATCH_PAYLOADS:
        serial = drain.run(_plan(field_bytes=payload, workers=4, traces_per_worker=2, spans_serial=True))
        shipped = drain.run(_plan(field_bytes=payload, workers=4, traces_per_worker=2))
        rows.append(_row(f"{payload // 1024} KiB serial", serial))
        rows.append(_row(f"{payload // 1024} KiB per-trace", shipped))
        gain = shipped.ceiling_best_batch / serial.ceiling_best_batch if serial.ceiling_best_batch else 0.0
        table.append(
            [
                f"{payload // 1024} KiB spans",
                f"{serial.ceiling_best_batch:,.0f}",
                f"{shipped.ceiling_best_batch:,.0f}",
                f"{gain:.2f}×",
                f"{serial.flush_seconds_max_steady:.2f}s → {shipped.flush_seconds_max_steady:.2f}s",
            ]
        )
    body = _table(
        ["workload (4 concurrent traces, 40 ms RTT)", "one worker", "per trace", "gain", "worst steady flush"],
        table,
    )
    return body, rows


def saturation() -> tuple[str, list[Row]]:
    """What a producer above the ceiling loses, and which records it loses."""
    rows: list[Row] = []
    table: list[list[str]] = []
    for cap in _SATURATION_QUEUES:
        result = drain.run(
            _plan(
                field_bytes=16384,
                workers=4,
                traces_per_worker=6,
                max_queue_size=cap,
            )
        )
        row = _row(f"queue {cap}", result)
        rows.append(row)
        first = f"{result.first_drop_after_s:.1f}s" if result.first_drop_after_s is not None else "—"
        table.append(
            [
                f"{cap:,}",
                f"{result.ceiling_best_batch:,.0f}",
                f"{result.dropped:,}",
                row.shed_summary,
                first,
            ]
        )
    body = _table(
        ["max_queue_size", "ceiling", "shed", "shed by type", "first drop"],
        table,
    )
    return body, rows


def payload_amplification() -> tuple[str, list[Row]]:
    """The axis that actually moves the ceiling, with dispatch held fixed."""
    rows: list[Row] = []
    table: list[list[str]] = []
    for payload in (1024, 4096, 16384, 65536):
        result = drain.run(_plan(field_bytes=payload, workers=4, traces_per_worker=2))
        rows.append(_row(f"{payload // 1024} KiB", result))
        table.append(
            [
                f"{payload // 1024} KiB",
                f"{result.ceiling_best_batch:,.0f}",
                f"{result.ceiling_at_batch_size:,.0f}",
                f"{result.spans_per_request:,.0f}",
            ]
        )
    body = _table(
        ["span size", "ceiling (best batch)", "ceiling (steady batch)", "spans/request"],
        table,
    )
    return body, rows


def countdown() -> tuple[str, list[Row]]:
    """Check the model, not the throughput.

    Time to first drop is `max_queue_size / (produce rate - drain rate)`, and
    pacing the producer is what makes both terms known before the run instead of
    read off it. A prediction that lands is worth more than any ceiling here: it
    means a user can be told how long they have, rather than told afterwards how
    much they lost.

    **The drain rate is not one number, which is the whole subtlety.** The
    exporter coalesces harder the further behind it falls — a flush takes what is
    queued, so a deeper queue makes bigger batches and a bigger batch amortises
    the per-request cost. So the steady-state cadence is the slowest the exporter
    ever drains and gives the *earliest* the queue can fill; the best batch it
    manages is the fastest and says whether it fills at all. A measured first drop
    belongs between the two, and a measurement outside that bracket means the
    model is wrong rather than the run unlucky.

    Deliberately slow — each row has to run until the queue actually fills.
    """
    rows: list[Row] = []
    table: list[list[str]] = []
    # 64 KiB spans, because the countdown is only checkable when the producer
    # genuinely outruns the drain: the biggest payload gives the lowest ceiling,
    # so a pace a laptop can actually sustain is above it. traces_per_worker is
    # sized to keep producing well past the predicted drop — a producer that
    # finishes first tests nothing.
    for cap, per_worker_rate in ((4000, 200), (10000, 200)):
        result = drain.run(
            _plan(
                field_bytes=65536,
                workers=4,
                traces_per_worker=50,
                spans_per_second=per_worker_rate,
                max_queue_size=cap,
            )
        )
        row = _row(f"queue {cap}", result)
        rows.append(row)
        # Produced records include the three lifecycle records per trace, so read
        # the rate off the run rather than from spans_per_second x workers.
        produced_rate = result.produced / result.produce_seconds if result.produce_seconds else 0.0
        earliest = _fill_seconds(cap, produced_rate, result.ceiling_at_batch_size)
        latest = _fill_seconds(cap, produced_rate, result.ceiling_best_batch)
        measured = result.first_drop_after_s
        bracket = f"{earliest:.0f}s" if earliest else "never"
        bracket += f" – {latest:.0f}s" if latest else " – never"
        in_bracket = (
            measured is not None
            and earliest is not None
            and measured >= earliest * 0.9
            and (latest is None or measured <= latest * 1.1)
        ) or (measured is None and earliest is None)
        table.append(
            [
                f"{cap:,}",
                f"{produced_rate:,.0f}",
                f"{result.ceiling_at_batch_size:,.0f} – {result.ceiling_best_batch:,.0f}",
                bracket,
                f"{measured:.1f}s" if measured is not None else "none",
                "yes" if in_bracket else "**NO**",
                row.shed_summary,
            ]
        )
    body = _table(
        [
            "max_queue_size",
            "produced/s",
            "drain rate (steady – best)",
            "fills between",
            "measured",
            "in bracket",
            "shed by type",
        ],
        table,
    )
    return body, rows


def _fill_seconds(capacity: int, produced_rate: float, drain_rate: float) -> float | None:
    """How long `capacity` slots last at this excess, or None if it never fills."""
    excess = produced_rate - drain_rate
    return capacity / excess if excess > 0 else None


SECTIONS = {
    "dispatch": ("Dispatch shape", dispatch_shape),
    "saturation": ("Saturation and what it sheds", saturation),
    "payload": ("Payload amplification", payload_amplification),
    "countdown": ("The countdown model", countdown),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tests.load sweep", description=__doc__)
    parser.add_argument(
        "--only",
        choices=sorted(SECTIONS),
        action="append",
        help="run one section (repeatable); default is all of them",
    )
    parser.add_argument("--json", dest="json_path", default=None, help="also write every row as JSON here")
    args = parser.parse_args(argv)

    wanted = args.only or sorted(SECTIONS)
    every_row: dict[str, list[dict[str, Any]]] = {}
    started = time.perf_counter()

    for key in wanted:
        title, fn = SECTIONS[key]
        print(f"\n### {title}\n", flush=True)
        body, rows = fn()
        print(body, flush=True)
        every_row[key] = [asdict(r) for r in rows]

    shed_other = {
        key: row["dropped_by_type"]
        for key, rows in every_row.items()
        for row in rows
        if any(name != "span" for name in row["dropped_by_type"])
    }
    print(f"\nswept in {time.perf_counter() - started:.0f}s", flush=True)
    if shed_other:
        # Loud, because a run that sheds a lifecycle record is the failure the
        # two-lane queue exists to prevent, and it is easy to miss in a table.
        print(f"\n** REGRESSION: a run shed something other than a span: {shed_other} **", flush=True)
    else:
        print("every shed record was a span, in every row", flush=True)

    if args.json_path:
        with open(args.json_path, "w") as fh:
            json.dump(every_row, fh, indent=2)
        print(f"wrote {args.json_path}", flush=True)
    return 1 if shed_other else 0


if __name__ == "__main__":
    raise SystemExit(main())
