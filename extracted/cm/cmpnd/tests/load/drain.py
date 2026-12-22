"""Client rig: how fast does the exporter empty its queue, and when does it drop?

No server, no LM, no DSPy. A `LatencyTransport` stands in for the backend, so the
only thing under measurement is the SDK's own export path — and the server's
contribution is a number the rig sets rather than a variable it cannot hold
still. Everything above the socket is the production path.

The question this answers is the one raising `max_queue_size` does not: a queue
overflowed by more records than it holds was not bursting, it was sustaining, so
what matters is records per second drained. Three things set that ceiling and the
rig separates them:

- **Round trips per flush.** `_flush_batch_async` sends one request per trace, so N
  concurrent traces cost one round trip each, concurrently. It used to fan out
  across *item types* instead — every span in the flush, for every trace, on one
  future looping trace-by-trace — and `spans_serial` puts that shape back by
  serializing the per-trace POSTs, so the gain stays measurable rather than
  becoming a number in a document.
- **Copying bodies on the sender thread.** `SealedBody.wire_dict` runs in the
  flush's sequential first phase, on the same thread that then waits on the wire.
  The rig times it, so a ceiling set by CPU is not misread as one set by the
  network.
- **Append cost that grows with the trace.** `per_span_us` on the transport
  models a server whose append cost rises with accumulated span count. The server
  rig measures the real coefficient; this rig shows what it does to the producer.

Queue depth and the shed/export/error counts come from `BatchExporter.health()`,
the public surface this rig's first run argued for. What it still reaches through
private attributes for is the timing instrumentation — `_flush_batch_async`, the
wire copy of a sealed body — which is measurement of an internal path rather than
something a caller should be able to ask about.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import threading
import time
from dataclasses import asdict, dataclass, field
from typing import Any

from cmpnd.configuration import Config
from cmpnd.exporter_http import BatchExporter
from cmpnd.trace_lifecycle import ClosedSpan, StartedTrace
from cmpnd_ingest.bodies import SealedBody
from tests.load import rlm_shape
from tests.load.latency_transport import LatencyTransport


@dataclass(frozen=True)
class DrainPlan:
    """One rig run. Defaults are the SDK's own, so the baseline is the shipped one."""

    shape: rlm_shape.RlmShape = field(default_factory=rlm_shape.RlmShape)

    # Producer: `workers` threads each running `traces_per_worker` traces in
    # sequence — the report's 4 parallel RLM executors over 20 examples.
    workers: int = 4
    traces_per_worker: int = 5
    # Spans/second each worker emits. None means as fast as it can, which is the
    # honest worst case for a CPU-bound producer but not what an LM-paced one
    # does; set it to pace the producer against a real call rate.
    spans_per_second: float | None = None

    # The server and the link, as three numbers. See LatencyTransport.
    rtt_ms: float = 40.0
    # Default nonzero on purpose: a rig with an infinitely fast link cannot see
    # payload amplification, and payload is what dominated the real failure. Set
    # 0 to turn that axis off (which is what localhost approximates).
    uplink_mbps: float = 50.0
    # The two server coefficients, from the server rig. They differ by three
    # orders of magnitude, so they are separate knobs: one span inserted costs
    # serve close to a millisecond, while one span already in the trace costs the
    # reproject well under a microsecond.
    server_us_per_inserted_span: float = 0.0
    server_us_per_accumulated_span: float = 0.0

    # Exporter settings. These are the SDK defaults; a run that changes one is
    # answering "what would changing it buy".
    max_queue_size: int = 10_000
    batch_size: int = 100
    flush_interval_seconds: float = 5.0
    max_export_workers: int = 4

    # Put the pre-fan-out dispatch shape back: one trace's spans at a time, so
    # what per-trace concurrency is worth stays a measurement.
    spans_serial: bool = False

    # How long to wait for the queue to drain after the producer stops.
    drain_timeout_s: float = 120.0

    @property
    def total_traces(self) -> int:
        return self.workers * self.traces_per_worker

    @property
    def total_records(self) -> int:
        """Records the producer will enqueue: per trace, a start, its spans, a
        finalize and a stats row."""
        return self.total_traces * (self.shape.spans + 3)


@dataclass
class DrainResult:
    plan: dict[str, Any]
    produced: int
    exported: int
    dropped: int
    errors: int
    produce_seconds: float
    drain_seconds: float
    wall_seconds: float
    drained_per_second: float
    first_drop_after_s: float | None
    first_drop_at_record: int | None
    queue_depth_max: int
    queue_depth_p50: float
    queue_depth_final: int
    serialize_seconds: float
    wire_seconds: float
    routes: dict[str, dict[str, float]]
    flushes: int
    flush_seconds_max: float
    # Records/second while the exporter is actually flushing — the ceiling, as
    # opposed to `drained_per_second`, which is diluted by every second the
    # exporter spent idle behind a slower producer. Read at the steady-state
    # cadence (a batch near batch_size, which is what a keeping-up exporter
    # flushes) and at the best batch it managed, because the exporter coalesces
    # harder the further behind it falls and the two numbers differ by a lot.
    ceiling_at_batch_size: float
    ceiling_best_batch: float
    largest_batch: int
    # The slowest flush that was NOT an end-of-run drain, and the median batch
    # size. Both exist to keep one specific mistake out of the results: an
    # explicit `flush()` collects the WHOLE queue into a single _flush_batch_async,
    # while the steady-state loop caps a batch at `batch_size`. So the slowest
    # flush overall is almost always the rig's own final drain, and reading it as
    # a mid-run stall would invent a failure mode the exporter does not have.
    flush_seconds_max_steady: float
    batch_size_p50: float
    # Spans per span-request. The exporter coalesces harder the further behind it
    # falls (a flush drains the whole queue, not one batch_size worth), so this
    # number rising is the exporter getting MORE efficient under pressure — which
    # is why a drop is not evidence of a saturated link.
    spans_per_request: float
    # What was shed, by record type. The whole point of the two-lane queue is
    # that this stays `{"span": N}` however hard the run overflows: a shed span
    # costs detail, and a shed trace_finalize leaves a trace unterminated. A run
    # that sheds anything else is a regression, not a slow link.
    dropped_by_type: dict[str, int]

    def summary(self) -> str:
        shed = ", ".join(f"{name}={n}" for name, n in sorted(self.dropped_by_type.items()))
        drop_line = (
            f"{self.dropped} dropped ({shed}; first after {self.first_drop_after_s:.1f}s, "
            f"at record {self.first_drop_at_record})"
            if self.dropped
            else "no drops"
        )
        return "\n".join(
            [
                f"produced {self.produced} records in {self.produce_seconds:.1f}s, drained in {self.wall_seconds:.1f}s",
                f"  {self.drained_per_second:.0f} records/s drained — {drop_line}",
                f"  queue depth: max {self.queue_depth_max}, p50 {self.queue_depth_p50:.0f}, "
                f"final {self.queue_depth_final} (cap {self.plan['max_queue_size']})",
                f"  drain ceiling: {self.ceiling_at_batch_size:.0f} records/s at the steady-state batch, "
                f"{self.ceiling_best_batch:.0f} records/s at its best",
                f"  batches: median {self.batch_size_p50:.0f} records, largest {self.largest_batch} "
                f"(the end-of-run drain takes the whole queue at once)",
                f"  slowest steady-state flush {self.flush_seconds_max_steady:.2f}s "
                f"(slowest of any, end-of-run drain included: {self.flush_seconds_max:.2f}s)",
                f"  sender thread: {self.serialize_seconds:.1f}s copying bodies, "
                f"{self.wire_seconds:.1f}s of wire time across {self.plan['max_export_workers']} workers, "
                f"slowest flush {self.flush_seconds_max:.2f}s over {self.flushes} flushes",
                f"  exported {self.exported}, errors {self.errors}, "
                f"{self.spans_per_request:.0f} spans per span-request",
                "  routes: "
                + ", ".join(f"{r}×{v['requests']} ({v['bytes'] / 1e6:.1f} MB)" for r, v in self.routes.items()),
            ]
        )


def run(plan: DrainPlan) -> DrainResult:
    """Produce the plan's workload through a real exporter and report the drain."""
    transport = LatencyTransport(
        base_ms=plan.rtt_ms,
        uplink_mbps=plan.uplink_mbps,
        per_batch_span_us=plan.server_us_per_inserted_span,
        per_accumulated_span_us=plan.server_us_per_accumulated_span,
    )
    config = Config(
        api_key="loadtest-not-a-real-key",
        endpoint="http://ingest.invalid",
        project_tags=["loadtest"],
        batch_size=plan.batch_size,
        flush_interval_seconds=plan.flush_interval_seconds,
        max_queue_size=plan.max_queue_size,
        max_export_workers=plan.max_export_workers,
    )
    exporter = BatchExporter(config, transport=transport)

    # The workload is built before the clock starts. Generation is the rig's own
    # cost, not the exporter's, and paying it inside the measured window would
    # show up as a slow producer.
    workload: list[tuple[StartedTrace, list[ClosedSpan]]] = []
    for _ in range(plan.total_traces):
        trace = rlm_shape.trace_for()
        workload.append((trace, rlm_shape.spans_for(plan.shape, trace)))

    timings = _SerializationClock()
    depth = _QueueSampler(exporter)
    flushes = _FlushClock(exporter, serialize_spans=plan.spans_serial)

    with timings, flushes:
        exporter.start()
        depth.start()
        started = time.perf_counter()
        produced = _produce(exporter, workload, plan)
        produce_seconds = time.perf_counter() - started

        drain_started = time.perf_counter()
        exporter.flush(timeout=plan.drain_timeout_s)
        drain_seconds = time.perf_counter() - drain_started
        wall_seconds = time.perf_counter() - started

        depth.stop()
        exporter.shutdown()

    samples = depth.samples or [0]
    # One snapshot for every counter in the result, so the totals and the
    # breakdown cannot disagree about the same run.
    health = exporter.health()
    return DrainResult(
        plan=_plan_dict(plan),
        produced=produced,
        exported=health.exported,
        dropped=health.dropped,
        errors=health.errored,
        produce_seconds=round(produce_seconds, 3),
        drain_seconds=round(drain_seconds, 3),
        wall_seconds=round(wall_seconds, 3),
        drained_per_second=round(health.exported / wall_seconds, 1) if wall_seconds else 0.0,
        first_drop_after_s=depth.first_drop_after_s,
        first_drop_at_record=depth.first_drop_at_record,
        queue_depth_max=max(samples),
        queue_depth_p50=round(statistics.median(samples), 1),
        queue_depth_final=samples[-1],
        serialize_seconds=round(timings.seconds, 3),
        wire_seconds=round(transport.wire_seconds, 3),
        routes=transport.snapshot(),
        flushes=flushes.count,
        flush_seconds_max=round(flushes.longest, 3),
        spans_per_request=_spans_per_request(transport.snapshot(), plan),
        dropped_by_type=health.dropped_by_type,
        ceiling_at_batch_size=_ceiling(flushes.batches, plan.batch_size),
        ceiling_best_batch=_ceiling(flushes.batches, None),
        largest_batch=max((n for n, _ in flushes.batches), default=0),
        flush_seconds_max_steady=_steady_max_seconds(flushes.batches, plan.batch_size),
        batch_size_p50=round(statistics.median([n for n, _ in flushes.batches]), 1) if flushes.batches else 0.0,
    )


def _steady_max_seconds(batches: list[tuple[int, float]], batch_size: int) -> float:
    """Slowest flush among those the steady-state loop produced.

    A batch past `batch_size` did not come from the loop's own cadence — the loop
    flushes at `batch_size` — so it is a drain of an accumulated queue and says
    nothing about how long an ordinary flush blocks the sender thread.
    """
    steady = [s for n, s in batches if n <= batch_size]
    return round(max(steady), 3) if steady else 0.0


def _ceiling(batches: list[tuple[int, float]], at_batch_size: int | None) -> float:
    """Records/second the drain achieved, over the flushes worth counting.

    With `at_batch_size`, only flushes within 20% of that size count — the
    cadence of an exporter that is keeping up, and so the rate that decides
    whether it keeps up. Without it, the single best flush, which is the
    coalesced path a badly-behind exporter takes.
    """
    if not batches:
        return 0.0
    if at_batch_size is None:
        return round(max(n / s for n, s in batches if s > 0), 1)
    lo, hi = at_batch_size * 0.8, at_batch_size * 1.2
    steady = [(n, s) for n, s in batches if lo <= n <= hi and s > 0]
    if not steady:
        return 0.0
    return round(sum(n for n, _ in steady) / sum(s for _, s in steady), 1)


def _spans_per_request(routes: dict[str, dict[str, float]], plan: DrainPlan) -> float:
    """How many spans the average span-request carried."""
    requests = routes.get("spans", {}).get("requests", 0)
    if not requests:
        return 0.0
    return round(plan.total_traces * plan.shape.spans / requests, 1)


def _plan_dict(plan: DrainPlan) -> dict[str, Any]:
    out = asdict(plan)
    out["total_traces"] = plan.total_traces
    out["total_records"] = plan.total_records
    return out


def _produce(
    exporter: BatchExporter,
    workload: list[tuple[StartedTrace, list[ClosedSpan]]],
    plan: DrainPlan,
) -> int:
    """Emit the workload from `plan.workers` threads, in the streaming shape.

    Start, then spans, then finalize, then stats — the sequence a streaming root
    takes. The root span is last in each span list, as the real producer emits it.
    """
    counted = _Counter()
    lanes: list[list[tuple[StartedTrace, list[ClosedSpan]]]] = [[] for _ in range(plan.workers)]
    for i, item in enumerate(workload):
        lanes[i % plan.workers].append(item)

    interval = 1.0 / plan.spans_per_second if plan.spans_per_second else 0.0

    def lane(items: list[tuple[StartedTrace, list[ClosedSpan]]]) -> None:
        for trace, spans in items:
            exporter.export_trace_start(trace.start_record())
            counted.bump()
            for span in spans:
                if interval:
                    time.sleep(interval)
                exporter.export_span(span)
                counted.bump()
            exporter.export_trace_finalize(rlm_shape.end_of(trace, spans))
            counted.bump()

    threads = [
        threading.Thread(target=lane, args=(items,), name=f"loadtest-producer-{i}") for i, items in enumerate(lanes)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return counted.value


class _Counter:
    def __init__(self) -> None:
        self._n = 0
        self._lock = threading.Lock()

    def bump(self) -> None:
        with self._lock:
            self._n += 1

    @property
    def value(self) -> int:
        with self._lock:
            return self._n


class _SerializationClock:
    """Times `SealedBody.wire_dict`, which runs on the sender thread in a flush's phase 1.

    Patches the method for the duration of the run. The rig is the only thing sending
    in the process, so nothing else is affected — and the alternative, deriving the
    time by subtracting wire time from flush time, would attribute the queue's own
    overhead to the copy.
    """

    def __init__(self) -> None:
        self.seconds = 0.0
        self._lock = threading.Lock()
        self._original: Any = None

    def __enter__(self) -> _SerializationClock:
        original = SealedBody.wire_dict
        self._original = original

        def timed(body: SealedBody) -> Any:
            started = time.perf_counter()
            try:
                return original(body)
            finally:
                elapsed = time.perf_counter() - started
                with self._lock:
                    self.seconds += elapsed

        SealedBody.wire_dict = timed  # pyright: ignore[reportAttributeAccessIssue]
        return self

    def __exit__(self, *exc: object) -> None:
        SealedBody.wire_dict = self._original


class _FlushClock:
    """Times each `_flush_batch_async`, and optionally takes per-trace concurrency away.

    Per-trace dispatch now ships, so the comparison runs the other way: with
    `serialize_spans`, a shared lock around `_send_spans_for_trace` makes N
    traces cost N sequential round trips again. Nothing else changes — same
    batching, same payloads, same transport — so the difference between the two
    runs is the dispatch shape and only that.
    """

    def __init__(self, exporter: BatchExporter, *, serialize_spans: bool) -> None:
        self._exporter = exporter
        self._serialize_spans = serialize_spans
        self.count = 0
        self.longest = 0.0
        # (records in the flush, seconds it took), per flush. The drain ceiling
        # is read off these rather than off wall time, because wall time includes
        # every second the exporter sat idle waiting for a producer that was
        # slower than it — and an idle exporter's records/s says nothing about
        # what it could have moved.
        self.batches: list[tuple[int, float]] = []
        self._lock = threading.Lock()
        self._saved: list[tuple[str, Any]] = []

    def __enter__(self) -> _FlushClock:
        # The sender runs each batch through `_flush_batch_async` on its event loop.
        original_flush = BatchExporter._flush_batch_async
        self._saved.append(("_flush_batch_async", original_flush))

        async def timed_flush(inner_self: Any, batch: list[Any], *args: Any, **kwargs: Any) -> Any:
            size = len(batch)
            started = time.perf_counter()
            try:
                return await original_flush(inner_self, batch, *args, **kwargs)
            finally:
                elapsed = time.perf_counter() - started
                with self._lock:
                    self.count += 1
                    self.longest = max(self.longest, elapsed)
                    if size:
                        self.batches.append((size, elapsed))

        BatchExporter._flush_batch_async = timed_flush  # pyright: ignore[reportAttributeAccessIssue]

        if self._serialize_spans:
            original_send = BatchExporter._send_spans_for_trace
            self._saved.append(("_send_spans_for_trace", original_send))
            # Every lane's sends run on the one sender loop, so an asyncio lock serializes them.
            one_at_a_time = asyncio.Lock()

            async def serialized(
                inner_self: Any, route: Any, trace_id: str, span_list: list[dict[str, Any]], **kwargs: Any
            ) -> None:
                async with one_at_a_time:
                    await original_send(inner_self, route, trace_id, span_list, **kwargs)

            BatchExporter._send_spans_for_trace = serialized  # pyright: ignore[reportAttributeAccessIssue]
        return self

    def __exit__(self, *exc: object) -> None:
        for name, original in self._saved:
            setattr(BatchExporter, name, original)
        self._saved.clear()


class _QueueSampler:
    """Queue depth over time, and the record the first drop landed on.

    Sampled off the exporter's private queue because the SDK offers no public
    depth or drop count. Time-to-first-drop matters more than the final total: a
    run that dropped once at second 3 and a run that dropped steadily for a
    minute report similar totals and mean very different things.
    """

    INTERVAL_S = 0.05

    def __init__(self, exporter: BatchExporter) -> None:
        self._exporter = exporter
        self.samples: list[int] = []
        self.first_drop_after_s: float | None = None
        self.first_drop_at_record: int | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._started_at = 0.0

    def start(self) -> None:
        self._started_at = time.perf_counter()
        self._thread = threading.Thread(target=self._loop, name="loadtest-queue-sampler", daemon=True)
        self._thread.start()

    def _loop(self) -> None:
        while not self._stop.is_set():
            health = self._exporter.health()
            self.samples.append(health.queue_depth)
            if self.first_drop_after_s is None and health.dropped:
                self.first_drop_after_s = round(time.perf_counter() - self._started_at, 3)
                self.first_drop_at_record = health.dropped + health.exported
            self._stop.wait(self.INTERVAL_S)

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2.0)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tests.load drain",
        description="Measure the SDK exporter's drain rate behind a latency-injecting transport.",
    )
    parser.add_argument("--spans", type=int, default=200, help="spans per trace (default 200)")
    parser.add_argument("--turns", type=int, default=8, help="RLM turns per trace (default 8)")
    parser.add_argument("--field-bytes", type=int, default=4096, help="wire bytes per span (default 4096)")
    parser.add_argument(
        "--history-growth-bytes",
        type=int,
        default=0,
        help="per-turn growth of retained interpreter history (default 0, the flat control)",
    )
    parser.add_argument("--workers", type=int, default=4, help="concurrent producing traces (default 4)")
    parser.add_argument("--traces-per-worker", type=int, default=5, help="traces each worker runs (default 5)")
    parser.add_argument("--spans-per-second", type=float, default=None, help="pace each worker (default: unpaced)")
    parser.add_argument("--rtt-ms", type=float, default=40.0, help="flat per-request latency (default 40)")
    parser.add_argument(
        "--uplink-mbps",
        type=float,
        default=50.0,
        help="outbound link the compressed body is charged against (default 50; 0 = infinitely fast)",
    )
    parser.add_argument(
        "--server-us-per-inserted-span",
        type=float,
        default=0.0,
        help="server cost per span in the request, microseconds — the server rig measures this",
    )
    parser.add_argument(
        "--server-us-per-accumulated-span",
        type=float,
        default=0.0,
        help="server cost per span already in the trace (the reproject), microseconds",
    )
    parser.add_argument("--max-queue-size", type=int, default=10_000)
    parser.add_argument("--batch-size", type=int, default=100)
    parser.add_argument("--flush-interval-seconds", type=float, default=5.0)
    parser.add_argument("--max-export-workers", type=int, default=4)
    parser.add_argument(
        "--spans-serial",
        action="store_true",
        help="POST one trace's spans at a time, the shape that shipped before per-trace dispatch",
    )
    parser.add_argument("--json", dest="json_path", default=None, help="also write the result as JSON here")
    args = parser.parse_args(argv)

    plan = DrainPlan(
        shape=rlm_shape.RlmShape(
            spans=args.spans,
            turns=args.turns,
            field_bytes=args.field_bytes,
            history_growth_bytes=args.history_growth_bytes,
        ),
        workers=args.workers,
        traces_per_worker=args.traces_per_worker,
        spans_per_second=args.spans_per_second,
        rtt_ms=args.rtt_ms,
        uplink_mbps=args.uplink_mbps,
        server_us_per_inserted_span=args.server_us_per_inserted_span,
        server_us_per_accumulated_span=args.server_us_per_accumulated_span,
        max_queue_size=args.max_queue_size,
        batch_size=args.batch_size,
        flush_interval_seconds=args.flush_interval_seconds,
        max_export_workers=args.max_export_workers,
        spans_serial=args.spans_serial,
    )
    result = run(plan)
    print(result.summary())
    if args.json_path:
        with open(args.json_path, "w") as fh:
            json.dump(asdict(result), fh, indent=2)
        print(f"\n  wrote {args.json_path}")
    return 0
