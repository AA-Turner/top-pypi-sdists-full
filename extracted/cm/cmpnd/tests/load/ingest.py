"""Server rig: what does a span append cost, and does that cost grow?

Real streaming ingest against a running server — start, then spans in batches,
then finalize — with no exporter and no LM in the loop. Direct requests, so every
millisecond is attributable to one append rather than to a flush that carried
several.

The headline number is not throughput. It is **append latency read against the
trace's accumulated span count**, because `AppendSpans` reprojects the whole trace
on every append: it inserts the batch row by row, then runs an aggregate over
*every* span of the trace (twice — the `model_names` subquery scans again), then
re-derives the trace's status, all inside one transaction holding the trace's row
locks. If that is what it costs, a trace's appends get steadily slower as the
trace grows and the total is quadratic in trace size. A flat curve says the
concern is theoretical; a rising one gives its slope.

That slope is also the other rig's input. `--append-us-per-span` on the drain rig
is exactly this coefficient, which is how a server-side cost becomes a
client-side drop.

Bodies go out through the transport's own `_send_json`, so what this rig puts on
the wire is byte-identical to what the SDK would: one JSON encoding, one gzip, the
same headers. A second serialization path here would make the two rigs
incomparable in the one dimension — payload — that matters most.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import threading
import time
from dataclasses import asdict, dataclass, field
from typing import Any

import httpx

from cmpnd.exporter_http import _send_json
from cmpnd_ingest.bodies import span_body, trace_finalize_body, trace_start_body
from tests.load import rlm_shape


@dataclass(frozen=True)
class IngestPlan:
    endpoint: str
    api_key: str
    shape: rlm_shape.RlmShape = field(default_factory=rlm_shape.RlmShape)

    # Traces driven at once, and how many each lane runs in sequence.
    workers: int = 4
    traces_per_worker: int = 1
    # Spans per append request. 100 is what the exporter's default batch_size
    # produces when it is keeping up; a bigger value is what it produces when it
    # has fallen behind, so this knob also asks whether bigger batches help or
    # whether the reproject eats the saving.
    batch_spans: int = 100
    # Read the trace back after finalize and check the server agrees on the count.
    # A rig that never verifies can report a fast ingest that dropped rows.
    verify: bool = True
    timeout_s: float = 120.0

    @property
    def total_traces(self) -> int:
        return self.workers * self.traces_per_worker


@dataclass
class Append:
    """One append request: what it carried, what was already there, what it cost."""

    trace: str
    accumulated_before: int
    spans: int
    bytes_sent: int
    seconds: float
    status: int


@dataclass
class IngestResult:
    plan: dict[str, Any]
    appends: int
    spans_sent: int
    bytes_sent: int
    wall_seconds: float
    spans_per_second: float
    latency_p50_ms: float
    latency_p95_ms: float
    latency_p99_ms: float
    # The curve, bucketed by how many spans the trace already held. This is the
    # result; the aggregate percentiles above average the curve away.
    by_accumulated: list[dict[str, float]]
    # Microseconds of append latency per already-accumulated span, from a
    # least-squares fit over every sample. Feed it to the drain rig as
    # --append-us-per-span.
    us_per_accumulated_span: float
    fit_intercept_ms: float
    verified: list[dict[str, Any]]
    failures: list[dict[str, Any]]

    def summary(self) -> str:
        lines = [
            f"{self.spans_sent} spans over {self.appends} appends in {self.wall_seconds:.1f}s "
            f"({self.spans_per_second:.0f} spans/s, {self.bytes_sent / 1e6:.1f} MB sent)",
            f"  append latency: p50 {self.latency_p50_ms:.0f}ms, p95 {self.latency_p95_ms:.0f}ms, "
            f"p99 {self.latency_p99_ms:.0f}ms",
            f"  slope: {self.us_per_accumulated_span:.1f}µs per accumulated span "
            f"(intercept {self.fit_intercept_ms:.0f}ms) — pass to the drain rig as "
            f"--append-us-per-span {self.us_per_accumulated_span:.1f}",
            "  curve (spans already in the trace → append ms):",
        ]
        for row in self.by_accumulated:
            lines.append(
                f"    {int(row['accumulated']):>6}  n={int(row['n']):<4} "
                f"p50 {row['p50_ms']:>7.0f}  p95 {row['p95_ms']:>7.0f}  max {row['max_ms']:>7.0f}"
            )
        if self.verified:
            for v in self.verified:
                mark = "ok" if v["agrees"] else "MISMATCH"
                lines.append(f"  verify {v['trace'][:8]}: sent {v['sent']}, server says {v['server']} — {mark}")
        if self.failures:
            lines.append(f"  {len(self.failures)} failures:")
            for f in self.failures[:5]:
                lines.append(f"    {f['status']} on {f['what']}: {f['detail'][:160]}")
        return "\n".join(lines)


def run(plan: IngestPlan) -> IngestResult:
    appends: list[Append] = []
    verified: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    lock = threading.Lock()

    def lane() -> None:
        # One client per lane, so connection setup is not charged to the first
        # append of every trace and lanes don't serialize on a shared pool.
        with httpx.Client(
            base_url=plan.endpoint,
            headers={"X-API-Key": plan.api_key, "Content-Type": "application/json"},
            timeout=plan.timeout_s,
        ) as client:
            for _ in range(plan.traces_per_worker):
                _drive_one_trace(client, plan, appends, verified, failures, lock)

    started = time.perf_counter()
    threads = [threading.Thread(target=lane, name=f"loadtest-ingest-{i}") for i in range(plan.workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    wall = time.perf_counter() - started

    return _summarize(plan, appends, verified, failures, wall)


def _drive_one_trace(
    client: httpx.Client,
    plan: IngestPlan,
    appends: list[Append],
    verified: list[dict[str, Any]],
    failures: list[dict[str, Any]],
    lock: threading.Lock,
) -> None:
    trace = rlm_shape.trace_for()
    spans = rlm_shape.spans_for(plan.shape, trace)
    trace_id = str(trace.trace_id)

    _call(
        client,
        "POST",
        f"/api/v1/traces/{trace_id}/start",
        trace_start_body(trace.start_record()),
        "start",
        failures,
        lock,
    )

    accumulated = 0
    for chunk in _chunks(spans, plan.batch_spans):
        payload = {"spans": [span_body(s) for s in chunk]}
        text = json.dumps(payload)
        started = time.perf_counter()
        try:
            response = _send_json(client, "POST", f"/api/v1/traces/{trace_id}/spans", payload)
            elapsed = time.perf_counter() - started
            status = response.status_code
            if status >= 400:
                with lock:
                    failures.append({"status": status, "what": f"spans@{accumulated}", "detail": response.text})
        except Exception as e:  # a transport failure is a data point, not a crash
            elapsed = time.perf_counter() - started
            status = 0
            with lock:
                failures.append({"status": 0, "what": f"spans@{accumulated}", "detail": repr(e)})
        with lock:
            appends.append(
                Append(
                    trace=trace_id,
                    accumulated_before=accumulated,
                    spans=len(chunk),
                    # The serialized length, not the gzipped one: this is the
                    # payload the server has to parse and insert, which is the
                    # cost under study here. The drain rig charges the compressed
                    # size instead, because there the link is what is scarce.
                    bytes_sent=len(text),
                    seconds=elapsed,
                    status=status,
                )
            )
        accumulated += len(chunk)

    finalize = trace_finalize_body(rlm_shape.end_of(trace, spans))
    _call(client, "POST", f"/api/v1/traces/{trace_id}/finalize", finalize, "finalize", failures, lock)

    if plan.verify:
        server_count = _read_back_span_count(client, trace_id, failures, lock)
        with lock:
            verified.append(
                {
                    "trace": trace_id,
                    "sent": accumulated,
                    "server": server_count,
                    "agrees": server_count == accumulated,
                }
            )


def _call(
    client: httpx.Client,
    method: str,
    path: str,
    payload: dict[str, Any],
    what: str,
    failures: list[dict[str, Any]],
    lock: threading.Lock,
) -> None:
    try:
        response = _send_json(client, method, path, payload)
        if response.status_code >= 400:
            with lock:
                failures.append({"status": response.status_code, "what": what, "detail": response.text})
    except Exception as e:
        with lock:
            failures.append({"status": 0, "what": what, "detail": repr(e)})


def _read_back_span_count(
    client: httpx.Client, trace_id: str, failures: list[dict[str, Any]], lock: threading.Lock
) -> int:
    """What the server says the trace holds.

    Read through the public trace endpoint rather than by counting rows in
    Postgres, because the projection the read path serves is the thing a user
    would see — a span that inserted but did not reach `span_count` is still a
    discrepancy worth reporting.
    """
    try:
        # The route answers a page of spans at a time; count every page.
        count, params = 0, {}
        while True:
            response = client.get(f"/api/v1/traces/{trace_id}", params=params)
            if response.status_code >= 400:
                with lock:
                    failures.append({"status": response.status_code, "what": "verify", "detail": response.text})
                return -1
            body = response.json()
            count += len(body.get("spans") or [])
            if not body.get("next_cursor"):
                return count
            params = {"cursor": body["next_cursor"]}
    except Exception as e:
        with lock:
            failures.append({"status": 0, "what": "verify", "detail": repr(e)})
        return -1


def _chunks(items: list[Any], size: int) -> list[list[Any]]:
    return [items[i : i + size] for i in range(0, len(items), size)]


def _summarize(
    plan: IngestPlan,
    appends: list[Append],
    verified: list[dict[str, Any]],
    failures: list[dict[str, Any]],
    wall: float,
) -> IngestResult:
    latencies = [a.seconds * 1000 for a in appends]
    spans_sent = sum(a.spans for a in appends)
    bytes_sent = sum(a.bytes_sent for a in appends)

    buckets: dict[int, list[float]] = {}
    for a in appends:
        buckets.setdefault(a.accumulated_before, []).append(a.seconds * 1000)
    by_accumulated = [
        {
            "accumulated": float(k),
            "n": float(len(v)),
            "p50_ms": round(statistics.median(v), 2),
            "p95_ms": round(_pct(v, 95), 2),
            "max_ms": round(max(v), 2),
        }
        for k, v in sorted(buckets.items())
    ]

    slope, intercept = _fit(appends)
    return IngestResult(
        plan=_plan_dict(plan),
        appends=len(appends),
        spans_sent=spans_sent,
        bytes_sent=bytes_sent,
        wall_seconds=round(wall, 3),
        spans_per_second=round(spans_sent / wall, 1) if wall else 0.0,
        latency_p50_ms=round(_pct(latencies, 50), 2),
        latency_p95_ms=round(_pct(latencies, 95), 2),
        latency_p99_ms=round(_pct(latencies, 99), 2),
        by_accumulated=by_accumulated,
        us_per_accumulated_span=round(slope, 2),
        fit_intercept_ms=round(intercept, 2),
        verified=verified,
        failures=failures,
    )


def _pct(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, int(round((p / 100) * (len(ordered) - 1))))
    return ordered[idx]


def _fit(appends: list[Append]) -> tuple[float, float]:
    """Least squares of append latency against accumulated span count.

    Returns (microseconds per accumulated span, intercept in ms). A slope near
    zero is the flat curve the target asks for; a positive one is the reproject
    showing up, and its value is what the drain rig consumes.
    """
    points = [(a.accumulated_before, a.seconds * 1000) for a in appends if a.status and a.status < 400]
    if len(points) < 3:
        return 0.0, statistics.median([p[1] for p in points]) if points else 0.0
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    mx = statistics.fmean(xs)
    my = statistics.fmean(ys)
    denom = sum((x - mx) ** 2 for x in xs)
    if denom == 0:
        return 0.0, my
    slope_ms_per_span = sum((x - mx) * (y - my) for x, y in points) / denom
    return slope_ms_per_span * 1000, my - slope_ms_per_span * mx


def _plan_dict(plan: IngestPlan) -> dict[str, Any]:
    out = asdict(plan)
    # The key never travels into a result file someone might attach to a ticket.
    out["api_key"] = "<redacted>"
    out["total_traces"] = plan.total_traces
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tests.load ingest",
        description="Measure serve's streaming span-append latency against accumulated span count.",
    )
    parser.add_argument("--spans", type=int, default=2000, help="spans per trace (default 2000)")
    parser.add_argument("--turns", type=int, default=20, help="RLM turns per trace (default 20)")
    parser.add_argument("--field-bytes", type=int, default=4096, help="wire bytes per span (default 4096)")
    parser.add_argument("--history-growth-bytes", type=int, default=0)
    parser.add_argument(
        "--indexable-roots",
        type=int,
        default=1,
        help="spans per trace emitted parentless with a module name — the shape the server's "
        "partial root index keys on (default 1, a real trace; --spans makes every row eligible)",
    )
    parser.add_argument("--workers", type=int, default=1, help="concurrent traces (default 1 — isolate the curve)")
    parser.add_argument("--traces-per-worker", type=int, default=1)
    parser.add_argument("--batch-spans", type=int, default=100, help="spans per append request (default 100)")
    parser.add_argument("--endpoint", default=None, help="default: $CMPND_ENDPOINT, else http://localhost:8081")
    parser.add_argument("--no-verify", action="store_true", help="skip the read-back count check")
    parser.add_argument("--json", dest="json_path", default=None, help="also write the result as JSON here")
    args = parser.parse_args(argv)

    api_key = os.environ.get("CMPND_API_KEY", "")
    if not api_key:
        parser.error("CMPND_API_KEY is not set — run `just seed-dev-key` in serve/ and source .envrc")
    endpoint = args.endpoint or os.environ.get("CMPND_ENDPOINT") or "http://localhost:8081"

    plan = IngestPlan(
        endpoint=endpoint,
        api_key=api_key,
        shape=rlm_shape.RlmShape(
            spans=args.spans,
            turns=args.turns,
            field_bytes=args.field_bytes,
            history_growth_bytes=args.history_growth_bytes,
            indexable_roots=args.indexable_roots,
        ),
        workers=args.workers,
        traces_per_worker=args.traces_per_worker,
        batch_spans=args.batch_spans,
        verify=not args.no_verify,
    )
    result = run(plan)
    print(f"target: {endpoint}\n")
    print(result.summary())
    if args.json_path:
        with open(args.json_path, "w") as fh:
            json.dump(asdict(result), fh, indent=2)
        print(f"\n  wrote {args.json_path}")
    return 1 if result.failures else 0
