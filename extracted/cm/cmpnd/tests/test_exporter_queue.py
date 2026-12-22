"""What the export queue must do when the producer outruns the drain.

The load rigs in ``tests/load`` measured the failure this file pins down: above
the drain ceiling the queue absorbs nothing, so it fills linearly and then
sheds — and what it shed was whatever happened to arrive, including the record
that terminates a trace. A dropped span costs detail; a dropped ``trace_finalize``
leaves the trace unterminated in the platform forever, which is a different kind
of loss and needs a different answer.

So the properties here are about *which* record is shed, whether anyone can see
it happening, how fast the queue drains, and whether a forked child keeps
recording at all. Real objects and a real ``httpx.MockTransport`` throughout — a
mock queue would pass while the actual one strands traces.
"""

from __future__ import annotations

import asyncio
import gzip
import json
import logging
import os
import sys
import threading
import time
import weakref
from uuid import UUID, uuid4

import httpx
import pytest

from cmpnd.configuration import Config
from cmpnd.exporter import BatchExporter
from cmpnd.models import SpanType
from cmpnd.optimizers.gepa_callback import CmpndGEPACallback
from cmpnd.optimizers.tracker import OptimizationTracker
from cmpnd_ingest import exporter_http
from cmpnd_ingest.trace_records import ClosedSpan, CompletedTrace
from tests._lifecycle import closed_lone_span, completed_trace, lone_span, start_of

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_exporter(handler=None, **config_overrides) -> BatchExporter:
    """An exporter whose every client, the sender's and the synchronous one, answers from `handler`.

    Most tests here deliberately skip `start()`: they are about what `_enqueue`
    decides, and a live sender would race the assertion.
    """
    config = Config(api_key="test-key", endpoint="http://test-backend", **config_overrides)
    if handler is None:

        def handler(request: httpx.Request) -> httpx.Response:  # pyright: ignore[reportRedeclaration]
            return httpx.Response(200, json={"status": "ok"})

    transport = httpx.MockTransport(handler)
    return BatchExporter(config, transport=transport)


def _make_trace(trace_id: UUID | None = None) -> CompletedTrace:
    fields = {"trace_id": trace_id} if trace_id is not None else {}
    return completed_trace((), module_class="TestProgram", signature_name="question -> answer", **fields)


def _make_span(trace_id: UUID) -> ClosedSpan:
    return closed_lone_span(trace_id)


# ---------------------------------------------------------------------------
# Overflow has a priority: detail sheds, lifecycle does not
# ---------------------------------------------------------------------------


class TestOverflowPriority:
    def test_a_span_flood_never_sheds_the_record_that_terminates_a_trace(self):
        """The finding that turns a degraded trace into a broken one."""
        exporter = _make_exporter(max_queue_size=8)
        trace = _make_trace()

        # Far more spans than the detail lane can hold, so shedding is certain.
        for _ in range(200):
            exporter.export_span(_make_span(trace.trace_id))
        exporter.export_trace_finalize(trace)

        pending = exporter._peek_pending()
        assert [i.item_type for i in pending].count("trace_finalize") == 1
        assert exporter._dropped_count > 0
        # Every drop was a span. Nothing else is sheddable.
        assert set(exporter.health().dropped_by_type) == {"span"}

    def test_lifecycle_records_dispatch_ahead_of_a_span_backlog(self):
        """A finalize must not wait behind thousands of queued spans."""
        exporter = _make_exporter(max_queue_size=4096)
        trace = _make_trace()

        for _ in range(500):
            exporter.export_span(_make_span(trace.trace_id))
        exporter.export_trace_finalize(trace)

        first = exporter._peek_pending()[0]
        assert first.item_type == "trace_finalize"

    def test_a_full_lifecycle_lane_still_counts_its_drops(self):
        """The small lane is not unbounded — it just fills far later."""
        exporter = _make_exporter(max_queue_size=2)

        for _ in range(5):
            exporter.export_trace_finalize(_make_trace())

        assert exporter._dropped_count == 3
        assert exporter.health().dropped_by_type == {"trace_finalize": 3}

    def test_spans_shed_before_a_lifecycle_record_is_even_considered(self):
        """Both lanes full: the span lane is the one that loses records."""
        exporter = _make_exporter(max_queue_size=4)
        trace = _make_trace()

        for _ in range(50):
            exporter.export_span(_make_span(trace.trace_id))
        for _ in range(4):
            exporter.export_trace_finalize(_make_trace())

        health = exporter.health()
        assert health.dropped_by_type.get("trace_finalize") is None
        assert health.dropped_by_type["span"] == 46


# ---------------------------------------------------------------------------
# Drops are diagnosable
# ---------------------------------------------------------------------------


class TestDropDiagnosability:
    def test_one_log_line_covers_many_drops(self, caplog: pytest.LogCaptureFixture):
        """2,440 drops produced 2,440 warnings; the log storm became the incident."""
        exporter = _make_exporter(max_queue_size=4)
        trace = _make_trace()

        with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
            for _ in range(500):
                exporter.export_span(_make_span(trace.trace_id))

        drop_lines = [r for r in caplog.records if "drop" in r.getMessage().lower()]
        assert exporter._dropped_count > 400
        assert len(drop_lines) <= 2, f"expected an aggregate, got {len(drop_lines)} lines"

    def test_the_aggregate_line_names_the_count_and_the_window(self, caplog: pytest.LogCaptureFixture):
        exporter = _make_exporter(max_queue_size=2)
        trace = _make_trace()

        with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
            for _ in range(100):
                exporter.export_span(_make_span(trace.trace_id))
            exporter.log_drop_summary()

        message = " ".join(r.getMessage() for r in caplog.records)
        assert "98" in message  # the running total, not "1"
        assert "span" in message

    def test_the_summary_is_not_repeated_over_a_total_nobody_added_to(self, caplog: pytest.LogCaptureFixture):
        """`shutdown` can run twice — the caller's, then the interpreter's."""
        exporter = _make_exporter(max_queue_size=2)
        trace = _make_trace()
        for _ in range(10):
            exporter.export_span(_make_span(trace.trace_id))

        # The onset already logged, on the first drop. Only what follows is at issue.
        caplog.clear()
        with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
            exporter.log_drop_summary()
            exporter.log_drop_summary()
            exporter.log_drop_summary()

        assert len(caplog.records) == 1

        # A drop after the summary is new information, so it says so again.
        caplog.clear()
        exporter.export_span(_make_span(trace.trace_id))
        with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
            exporter.log_drop_summary()
        assert len(caplog.records) == 1

    def test_health_exposes_depth_and_counters_without_private_access(self):
        """The rigs read qsize() and three private counters because there was no surface."""
        exporter = _make_exporter(max_queue_size=64)
        trace = _make_trace()

        for _ in range(10):
            exporter.export_span(_make_span(trace.trace_id))
        exporter.export_trace_finalize(trace)

        health = exporter.health()
        assert health.queue_depth == 11
        assert health.detail_depth == 10
        assert health.lifecycle_depth == 1
        assert health.exported == 0
        assert health.dropped == 0
        assert health.errored == 0
        assert health.queue_capacity == 64

    def test_a_drop_carries_why_not_just_that_it_happened(self):
        """ "we shed under load" and "we were already shut down" are different bugs."""
        exporter = _make_exporter(max_queue_size=1)
        trace = _make_trace()

        for _ in range(5):
            exporter.export_span(_make_span(trace.trace_id))

        assert exporter.health().dropped_by_reason == {"queue_full": 4}


# ---------------------------------------------------------------------------
# The drain ceiling: one dispatch per trace, not one for all traces
# ---------------------------------------------------------------------------


class TestSpanDispatchFanOut:
    def test_two_traces_spans_are_posted_concurrently(self):
        """Serial per-trace dispatch is what halved the measured drain ceiling.

        Asserted through a barrier rather than a timing comparison: each POST
        waits until both are in flight. If they run one after the other the
        second never arrives while the first is held, so the wait times out and
        the test fails for the right reason. The handler is async, because the
        sender's requests share one event loop and a blocking handler would hold
        it.
        """
        arrived = 0
        both: asyncio.Event | None = None
        broken = False

        async def handler(request: httpx.Request) -> httpx.Response:
            nonlocal arrived, both, broken
            if request.url.path.endswith("/spans"):
                both = both or asyncio.Event()
                arrived += 1
                if arrived == 2:
                    both.set()
                try:
                    await asyncio.wait_for(both.wait(), 5.0)
                except TimeoutError:
                    broken = True
            return httpx.Response(200, json={"status": "ok"})

        exporter = _make_exporter(handler)
        first, second = _make_trace(), _make_trace()
        exporter.export_span(_make_span(first.trace_id))
        exporter.export_span(_make_span(second.trace_id))

        exporter._flush_batch(exporter._drain_pending())

        assert not broken, "the two traces' spans were POSTed one after the other"
        assert exporter._error_count == 0

    def test_a_failure_on_one_trace_does_not_lose_the_others_spans(self):
        """Per-trace futures must keep per-trace error accounting."""
        failing = uuid4()

        def handler(request: httpx.Request) -> httpx.Response:
            if str(failing) in request.url.path:
                return httpx.Response(500, json={"error": "nope"})
            return httpx.Response(200, json={"status": "ok"})

        exporter = _make_exporter(handler)
        healthy = uuid4()
        exporter.export_span(_make_span(failing))
        exporter.export_span(_make_span(healthy))

        exporter._flush_batch(exporter._drain_pending())

        assert exporter._exported_count == 1
        assert exporter._error_count == 1


# ---------------------------------------------------------------------------
# A forked child's state
# ---------------------------------------------------------------------------


class TestForkedChildState:
    """What a lane does on first use in a process other than the one that built it.

    Simulated by changing the pid the lane recorded, since a real fork belongs in a
    fresh interpreter (tests/test_sender_scenarios.py). There is no fork hook: the
    rebuild runs on the child's first use of the lane, never at the fork.
    """

    def test_the_child_discards_the_queue_it_inherited(self):
        """The parent will send those records; sending them twice is worse than not."""
        exporter = _make_exporter(max_queue_size=64)
        trace = _make_trace()
        for _ in range(5):
            exporter.export_span(_make_span(trace.trace_id))
        exporter.export_trace_finalize(trace)
        assert exporter.health().queue_depth == 6

        exporter._pid = os.getpid() - 1

        assert exporter.health().queue_depth == 0

    def test_the_child_keeps_its_parents_objects_without_freeing_them(self):
        from cmpnd_ingest import process_local

        exporter = _make_exporter(max_queue_size=64)
        parent_queue, parent_lock = exporter._detail_queue, exporter._stats_lock
        exporter._pid = os.getpid() - 1

        exporter.export_span(_make_span(_make_trace().trace_id))

        assert exporter._detail_queue is not parent_queue
        assert exporter._stats_lock is not parent_lock
        assert any(kept is parent_queue for kept in process_local._inherited)
        # A lock frees nothing the parent uses, so the child drops it.
        assert not any(kept is parent_lock for kept in process_local._inherited)
        assert exporter._pid == os.getpid()

    def test_a_child_that_never_calls_start_still_sends(self):
        """A multiprocessing child uses the lane its parent started, and only enqueues."""
        seen: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen.append(request.url.path)
            return httpx.Response(200, json={"status": "ok"})

        exporter = _make_exporter(handler, max_queue_size=64)
        exporter.start()
        exporter._pid = os.getpid() - 1
        try:
            exporter.export_span(_make_span(_make_trace().trace_id))
            assert exporter.flush(timeout=5.0)
            assert any(path.endswith("/spans") for path in seen)
        finally:
            exporter.shutdown(timeout=2.0)


# ---------------------------------------------------------------------------
# Sharing the process's sender
# ---------------------------------------------------------------------------


def test_a_request_waiting_on_its_lane_holds_none_of_the_process_permits():
    """Each key's waits stay inside its own lane, so one busy key cannot take the
    process's posts from the others."""
    from cmpnd.exporter_http import _Route

    exporter = _make_exporter(max_export_workers=1)

    async def run() -> int:
        lane_permits, process_permits = asyncio.Semaphore(1), asyncio.Semaphore(10)
        route = _Route(httpx.AsyncClient(), lane_permits, process_permits)
        release = asyncio.Event()

        async def send() -> httpx.Response:
            await release.wait()
            return httpx.Response(200)

        requests = [asyncio.create_task(exporter._request(route, send)) for _ in range(5)]
        await asyncio.sleep(0.05)
        held = 10 - process_permits._value
        release.set()
        await asyncio.gather(*requests)
        return held

    assert asyncio.run(run()) == 1


def test_the_process_flush_drains_every_lane_side_by_side():
    """Each of two lanes needs most of the deadline. Drained one after the other they
    would need nearly twice it."""
    from cmpnd_ingest import sender

    async def slow(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(0.6)
        return httpx.Response(200, json={"status": "ok"})

    lanes = [_make_exporter(slow, flush_interval_seconds=60.0) for _ in range(2)]
    for lane in lanes:
        lane.start()
        lane.export_span(_make_span(uuid4()))
    try:
        assert sender.flush(1.0)
    finally:
        for lane in lanes:
            lane.shutdown()


def test_a_flush_is_confirmed_while_producers_keep_queueing():
    """A flush covers what was queued when it was asked for, so later records cannot
    keep it waiting."""
    import threading

    async def slowish(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(0.01)
        return httpx.Response(200, json={"status": "ok"})

    # A small queue keeps the backlog the flush covers short of its deadline on a slow
    # runner, where the producer holds the GIL most of the time.
    exporter = _make_exporter(slowish, batch_size=1, flush_interval_seconds=60.0, max_queue_size=200)
    exporter.start()
    stop = threading.Event()

    def produce() -> None:
        # The producer leaves room in the queue. A record the lane sheds makes the flush
        # False, which is right but not what this test is about, and an unpaced producer
        # overflowed the queue on a loaded runner.
        while not stop.is_set():
            if exporter._detail_queue.qsize() < 150:
                exporter.export_span(_make_span(uuid4()))
            else:
                time.sleep(0.001)

    producer = threading.Thread(target=produce)
    producer.start()
    try:
        assert exporter.flush(3.0)
        assert exporter.health().dropped == 0
    finally:
        stop.set()
        producer.join()
        exporter.shutdown(timeout=0.1)


def test_a_refusal_that_lands_while_a_flush_is_marked_is_charged_to_it():
    """A batch the server refused part of may finish while a flush is being marked.
    The flush covers that batch's records, so it must see the refusal."""
    exporter = _make_exporter()
    exporter.export_span(_make_span(uuid4()))
    exporter._take(10)
    exporter.export_span(_make_span(uuid4()))
    detail = exporter._detail_queue
    real_qsize = detail.qsize
    chargers: list[threading.Thread] = []

    def qsize_then_refuse() -> int:
        size = real_qsize()
        charger = threading.Thread(target=exporter._charge_refusal, args=(sys.maxsize, 0))
        charger.start()
        charger.join(0.3)
        chargers.append(charger)
        return size

    detail.qsize = qsize_then_refuse  # type: ignore[method-assign]
    exporter._mark_flush()
    chargers[0].join(2.0)

    assert [mark.refused for mark in exporter._flush_marks] == [True]


@pytest.mark.parametrize("status", [500, 401, 400])
def test_a_flush_whose_records_the_server_refused_returns_false(status: int):
    """A flush is True only when the server accepted every record it covers.

    The finished trace wakes the lane at once, so the server answers only after the
    flush is marked. A batch that finished before the mark is not the flush's, and
    ``test_a_flush_after_a_refused_one_reports_only_its_own_records`` pins that.
    """
    marked = threading.Event()

    async def handler(request: httpx.Request) -> httpx.Response:
        deadline = time.monotonic() + 5.0
        while not marked.is_set() and time.monotonic() < deadline:
            await asyncio.sleep(0.005)
        return httpx.Response(status, json={"error": "no"})

    exporter = _make_exporter(handler)
    real_mark_flush = exporter._mark_flush

    def mark_flush() -> int:
        target = real_mark_flush()
        marked.set()
        return target

    exporter._mark_flush = mark_flush  # type: ignore[method-assign]
    exporter.start()
    try:
        exporter.export_span(_make_span(uuid4()))
        exporter.export_trace(_make_trace())
        assert exporter.flush(5.0) is False
        assert exporter.health().exported == 0
    finally:
        exporter.shutdown(timeout=0.1)


def test_a_flush_after_a_refused_one_reports_only_its_own_records():
    """A refusal is charged to the flushes that covered the refused records, not to
    a later flush whose records the server accepted."""
    refuse = True

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500 if refuse else 200, json={"status": "ok"})

    exporter = _make_exporter(handler)
    exporter.start()
    try:
        exporter.export_span(_make_span(uuid4()))
        assert exporter.flush(5.0) is False
        refuse = False
        exporter.export_span(_make_span(uuid4()))
        assert exporter.flush(5.0) is True
    finally:
        exporter.shutdown(timeout=0.1)


def test_a_lane_shut_down_and_started_again_is_served_by_one_task():
    """A task an earlier attachment left waiting ends at its next check without a
    turn, so only the current attachment's task drains the lane."""
    from cmpnd_ingest import sender

    exporter = _make_exporter(flush_interval_seconds=60.0)
    exporter.start()
    exporter.export_span(_make_span(uuid4()))
    exporter.shutdown(timeout=1.0)
    exporter.start()
    exporter.export_span(_make_span(uuid4()))
    try:
        assert exporter.flush(2.0)

        async def serving() -> int:
            return sum(
                1
                for task in asyncio.all_tasks()
                if task.get_coro().cr_code.co_name == "_serve"
                and task.get_coro().cr_frame.f_locals["ref"]() is exporter
                and task.get_coro().cr_frame.f_locals["epoch"] == exporter._serve_epoch
            )

        loop = sender.current()._loop
        assert loop is not None
        assert asyncio.run_coroutine_threadsafe(serving(), loop).result(2.0) == 1
    finally:
        exporter.shutdown()


def test_a_flush_asked_for_during_a_turn_is_confirmed_while_producers_keep_queueing():
    """A flush asked for while a turn is sending covers what was queued then, so the
    turn confirms it even though producers refill the queue as fast as it drains."""
    sends = 0
    confirmed_at: list[int] = []
    flush_gen = 0

    def busy(request: httpx.Request) -> httpx.Response:
        nonlocal sends, flush_gen
        sends += 1
        if sends == 1:
            flush_gen = exporter._mark_flush()
        if not confirmed_at and flush_gen and exporter._flush_completed_gen >= flush_gen:
            confirmed_at.append(sends)
        if sends < 40:
            exporter.export_span(_make_span(uuid4()))
        return httpx.Response(200, json={"status": "ok"})

    exporter = _make_exporter(busy, batch_size=1)
    for _ in range(3):
        exporter.export_span(_make_span(uuid4()))

    asyncio.run(exporter._turn(asyncio.Semaphore(10)))

    # Confirmed while the producer was still queueing, which it does until the 40th send.
    assert confirmed_at and confirmed_at[0] < 40


def test_a_record_taken_while_a_flush_is_marked_is_counted_once():
    """A flush counts each queued record once, even when the sender takes it between
    the flush reading the queue and reading what the sender has taken. A record counted
    twice puts the mark past anything the lane will ever hand out, and the flush waits
    for its deadline."""
    exporter = _make_exporter()
    for _ in range(3):
        exporter.export_span(_make_span(uuid4()))
    detail = exporter._detail_queue
    real_qsize = detail.qsize
    takers: list[threading.Thread] = []

    def qsize_then_take() -> int:
        size = real_qsize()
        taker = threading.Thread(target=exporter._take, args=(10,))
        taker.start()
        taker.join(0.3)
        takers.append(taker)
        return size

    detail.qsize = qsize_then_take  # type: ignore[method-assign]
    generation = exporter._mark_flush()
    takers[0].join(2.0)

    assert exporter._taken == [0, 3]
    assert [(mark.generation, mark.lifecycle, mark.detail) for mark in exporter._flush_marks] == [(generation, 0, 3)]


def test_a_turn_from_an_earlier_attachment_stops_taking():
    """Once the lane is attached again, the task that serves the new attachment drains
    it. The older turn sends what it took and takes nothing more."""
    sends = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal sends
        sends += 1
        if sends == 1:
            exporter._serve_epoch += 1
            for _ in range(3):
                exporter.export_span(_make_span(uuid4()))
        return httpx.Response(200, json={"status": "ok"})

    exporter = _make_exporter(handler, batch_size=1)
    for _ in range(2):
        exporter.export_span(_make_span(uuid4()))

    asyncio.run(exporter._turn(asyncio.Semaphore(10), exporter._serve_epoch))

    assert sends == 2
    assert exporter._detail_queue.qsize() == 3


class _OptimizationRun:
    """The least an optimization run record needs, at a given progress."""

    def __init__(self, run_id: str, calls: int) -> None:
        self.optimization_run_id = run_id
        self.calls = calls

    def to_progress_dict(self) -> dict[str, object]:
        return {"current_metric_calls": self.calls, "iteration_points": []}

    def to_api_dict(self) -> dict[str, object]:
        return {"optimization_run_id": self.optimization_run_id, "current_metric_calls": self.calls}

    def mark_progress_delivered(self, progress: object) -> None:
        pass


def test_updates_to_one_optimization_run_land_in_the_order_they_were_recorded():
    """Batches of a lane send side by side, so a slow update to a run must still land
    before a later one to the same run, or the run's progress goes backward. Another
    run's updates do not wait for it."""
    landed: list[tuple[str, str, int]] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        raw = request.content
        if request.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        calls = json.loads(raw)["current_metric_calls"]
        run = request.url.path.split("/")[4]
        if (run, calls) == ("run-a", 1):
            exporter.export_optimization_progress(_OptimizationRun("run-a", 2))
            exporter.export_optimization_progress(_OptimizationRun("run-b", 1))
            await asyncio.sleep(0.3)
        landed.append((run, request.method, calls))
        return httpx.Response(200, json={"status": "ok"})

    exporter = _make_exporter(handler, batch_size=1)
    exporter.export_optimization_progress(_OptimizationRun("run-a", 1))

    asyncio.run(exporter._turn(asyncio.Semaphore(10)))

    assert [entry for entry in landed if entry[0] == "run-a"] == [
        ("run-a", "PATCH", 1),
        ("run-a", "PATCH", 2),
    ]
    assert landed[0] == ("run-b", "PATCH", 1)


def test_progress_queued_before_a_run_closes_is_not_sent_after_it():
    """The closing record skips the queue. Serve refuses progress on a settled run, so
    the progress still queued for it stays unsent, and another run's progress still goes."""
    landed: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        landed.append((request.method, request.url.path))
        return httpx.Response(200, json={"status": "ok"})

    exporter = _make_exporter(handler, batch_size=1)
    exporter.export_optimization_progress(_OptimizationRun("run-a", 1))
    exporter.export_optimization_progress(_OptimizationRun("run-b", 1))
    exporter.export_optimization_complete(_OptimizationRun("run-a", 2))

    asyncio.run(exporter._turn(asyncio.Semaphore(10)))

    assert sorted(landed) == [
        ("PATCH", "/api/v1/optimizations/run-b/progress"),
        ("PUT", "/api/v1/optimizations/run-a"),
    ]
    assert exporter.health().errored == 0


def test_a_close_serve_refused_leaves_the_runs_progress_to_send():
    """A refused close leaves the run open on serve, where a run resumed from its
    checkpoint still reports progress."""
    landed: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        landed.append((request.method, request.url.path))
        if request.method == "PUT":
            return httpx.Response(422, json={"error": "refused"})
        return httpx.Response(200, json={"status": "ok"})

    exporter = _make_exporter(handler, batch_size=1)
    with pytest.raises(RuntimeError):
        exporter.export_optimization_complete(_OptimizationRun("run-a", 2))
    exporter.export_optimization_progress(_OptimizationRun("run-a", 3))

    asyncio.run(exporter._turn(asyncio.Semaphore(10)))

    assert landed == [("PUT", "/api/v1/optimizations/run-a"), ("PATCH", "/api/v1/optimizations/run-a/progress")]


def test_a_lane_remembers_only_its_most_recently_closed_runs(monkeypatch):
    monkeypatch.setattr(exporter_http, "_CLOSED_RUNS_KEPT", 2)
    exporter = _make_exporter()
    for run in ("run-a", "run-b", "run-c"):
        exporter.export_optimization_complete(_OptimizationRun(run, 1))

    assert list(exporter._closed_runs) == ["run-b", "run-c"]


@pytest.mark.parametrize("same_batch", [True, False])
def test_a_traces_finalize_reaches_serve_after_its_start(same_batch: bool):
    """serve keeps no completion for a trace it has no row for, so a finalize that
    overtakes its trace's start is lost and the trace reads in progress for good.
    A trace's finalize waits for its start, in one batch or across two sent side by
    side. Spans need no order."""
    landed: list[str] = []
    trace = _make_trace()

    async def handler(request: httpx.Request) -> httpx.Response:
        kind = request.url.path.rsplit("/", 1)[-1]
        if kind == "start":
            if not same_batch:
                exporter.export_trace_finalize(trace)
            await asyncio.sleep(0.3)
        landed.append(kind)
        return httpx.Response(200, json={"status": "ok"})

    exporter = _make_exporter(handler, batch_size=1, flush_interval_seconds=0.02)
    exporter.export_trace_start(start_of(trace))
    if same_batch:
        exporter.export_trace_finalize(trace)
    else:
        # The lane holds a start back for its trace for up to the flush interval.
        time.sleep(0.05)

    asyncio.run(exporter._turn(asyncio.Semaphore(10)))

    assert landed == ["start", "finalize"]


def test_progress_waiting_behind_a_slow_update_neither_piles_up_nor_holds_up_other_records():
    """While one progress update to a run is slow, the newest progress update waits in
    place of the older ones, since each carries everything the run has not had
    acknowledged. Waiting updates hold no job, so records queued meanwhile still leave."""
    landed: list[tuple[str, int]] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        if "/optimizations/" not in request.url.path:
            landed.append(("span", 0))
            return httpx.Response(200, json={"status": "ok"})
        raw = request.content
        if request.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        calls = json.loads(raw)["current_metric_calls"]
        if calls == 1:
            for later in range(2, 13):
                exporter.export_optimization_progress(_OptimizationRun("run-a", later))
            asyncio.get_running_loop().call_later(0.05, exporter.export_span, _make_span(uuid4()))
            await asyncio.sleep(0.4)
        landed.append(("run-a", calls))
        return httpx.Response(200, json={"status": "ok"})

    exporter = _make_exporter(handler, batch_size=1, flush_interval_seconds=0.02)
    exporter.export_optimization_progress(_OptimizationRun("run-a", 1))

    asyncio.run(exporter._turn(asyncio.Semaphore(10)))

    assert landed.index(("span", 0)) < landed.index(("run-a", 1))
    assert [calls for name, calls in landed if name == "run-a"] == [1, 12]


def test_a_flush_covering_a_replaced_progress_update_waits_for_its_replacement():
    """A progress update replaced while it waits sends nothing, so a flush asked for
    while it was queued is confirmed only once the update that replaced it lands."""
    landed: list[int] = []
    confirmed_when_landing: list[bool] = []
    generation = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal generation
        raw = request.content
        if request.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        calls = json.loads(raw)["current_metric_calls"]
        if calls == 1:
            exporter.export_optimization_progress(_OptimizationRun("run-a", 2))
            generation = exporter._mark_flush()
            loop = asyncio.get_running_loop()
            loop.call_later(0.15, exporter.export_optimization_progress, _OptimizationRun("run-a", 3))
            await asyncio.sleep(0.4)
        else:
            await asyncio.sleep(0.2)
            confirmed_when_landing.append(exporter._flush_completed_gen >= generation)
        landed.append(calls)
        return httpx.Response(200, json={"status": "ok"})

    exporter = _make_exporter(handler, batch_size=1, flush_interval_seconds=0.02)
    exporter.export_optimization_progress(_OptimizationRun("run-a", 1))

    asyncio.run(exporter._turn(asyncio.Semaphore(10)))

    assert landed == [1, 3]
    assert confirmed_when_landing == [False]
    assert exporter._flush_completed_gen >= generation


def _proposing_tracker(run_id: str) -> OptimizationTracker:
    """A real tracker whose iteration 1 has a proposal no update has delivered yet."""
    trk = OptimizationTracker(optimizer_type="GEPA", program_name="P")
    trk.optimization_run_id = run_id
    callback = CmpndGEPACallback(trk)
    callback.on_candidate_selected({"iteration": 1, "candidate_idx": 0, "candidate": {"respond": "Answer."}})
    callback.on_evaluation_end({"iteration": 1, "candidate_idx": 0, "scores": [0.5, 0.25]})
    callback.on_reflective_dataset_built({"iteration": 1, "candidate_idx": 0, "components": ["respond"], "dataset": {}})
    callback.on_proposal_end({"iteration": 1, "new_instructions": {"respond": "Answer in one sentence."}})
    return trk


@pytest.mark.parametrize(("first_status", "resent"), [(200, False), (422, True)])
def test_a_progress_update_waiting_behind_its_run_is_built_when_its_turn_comes(first_status: int, resent: bool):
    """A progress update queued while the run's previous one is on the wire is built
    once that one has finished, so it carries a proposal's texts only if the previous
    update did not deliver them. A dspy.Flex text is a whole source file."""
    trk = _proposing_tracker("run-a")
    bodies: list[dict[str, object]] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        raw = request.content
        if request.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        bodies.append(json.loads(raw))
        if len(bodies) == 1:
            exporter.export_optimization_progress(trk)
            await asyncio.sleep(0.3)
            return httpx.Response(first_status, json={"status": "ok"})
        return httpx.Response(200, json={"status": "ok"})

    exporter = _make_exporter(handler, batch_size=1, flush_interval_seconds=0.02)
    exporter.export_optimization_progress(trk)

    asyncio.run(exporter._turn(asyncio.Semaphore(10)))

    assert len(bodies) == 2
    first, second = (body["iteration_points"] for body in bodies)
    assert [point["proposed_instructions"] for point in first] == [{"respond": "Answer in one sentence."}]
    carried = [point for point in second if "proposed_instructions" in point]  # pyright: ignore[reportOperatorIssue]
    assert bool(carried) is resent


def test_two_turns_on_one_lane_never_run_side_by_side():
    running = peak = 0
    exporter = _make_exporter(batch_size=1)
    turn_locked = exporter._turn_locked

    async def counted(*args, **kwargs) -> None:
        nonlocal running, peak
        running += 1
        peak = max(peak, running)
        try:
            await asyncio.sleep(0.01)
            await turn_locked(*args, **kwargs)
        finally:
            running -= 1

    exporter._turn_locked = counted  # type: ignore[method-assign]
    for _ in range(6):
        exporter.export_span(_make_span(uuid4()))

    async def run() -> None:
        permits = asyncio.Semaphore(10)
        await asyncio.gather(exporter._turn(permits), exporter._turn(permits))

    asyncio.run(run())

    assert peak == 1
    assert exporter._detail_queue.qsize() == 0


def test_a_leftover_sent_on_another_loop_leaves_the_senders_batch_its_own_permits():
    """Shutdown sends a lane's leftover on a private loop while the sender may still
    have a batch of the same lane in flight. Every request of the sender's batch must
    still hold the process's permit."""
    held_by_starts: list[int] = []

    async def run() -> None:
        process_permits = asyncio.Semaphore(10)
        entered, release = asyncio.Event(), asyncio.Event()

        async def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path.endswith("/start"):
                held_by_starts.append(10 - process_permits._value)
                if len(held_by_starts) == 1:
                    entered.set()
                    await release.wait()
            return httpx.Response(200, json={"status": "ok"})

        exporter = _make_exporter(handler)
        exporter.export_trace_start(start_of(_make_trace()))
        exporter.export_trace_start(start_of(_make_trace()))
        # Queue the starts the lane would hold back for their traces.
        exporter._release_starts()
        turn = asyncio.create_task(exporter._turn(process_permits))
        await entered.wait()
        exporter.export_span(_make_span(uuid4()))
        await asyncio.to_thread(exporter._flush_batch, exporter._drain_pending())
        release.set()
        await turn

    asyncio.run(run())

    assert len(held_by_starts) == 2
    assert all(held >= 1 for held in held_by_starts), held_by_starts


def test_a_backlog_flushes_in_a_few_round_trips_on_a_slow_link():
    """3,200 spans of eight traces, queued faster than a 50 ms link answers. Sent
    batch by batch they need 64 round trips, over three seconds. Taken whole they
    leave in a few large requests."""
    requests = 0

    async def slow(request: httpx.Request) -> httpx.Response:
        nonlocal requests
        requests += 1
        await asyncio.sleep(0.05)
        return httpx.Response(200, json={"status": "ok"})

    exporter = _make_exporter(slow, flush_interval_seconds=0.2, max_queue_size=100_000)
    exporter.start()
    traces = [uuid4() for _ in range(8)]
    try:
        began = time.monotonic()
        for _ in range(400):
            for trace_id in traces:
                exporter.export_span(_make_span(trace_id))
        assert exporter.flush(30.0)
        elapsed = time.monotonic() - began
        assert exporter.health().exported == 3200
        assert elapsed < 1.5, f"the backlog took {elapsed:.2f}s in {requests} requests"
        assert requests <= 64, requests
    finally:
        exporter.shutdown()


def test_finished_trace_over_server_limit_keeps_every_fact_and_span():
    from cmpnd_ingest.bodies import completed_trace_body

    trace = completed_trace((str(i) + "x" * 32768 for i in range(810)), module_class="Large")
    expected = completed_trace_body(trace)
    requests: list[tuple[str, int, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        raw = gzip.decompress(request.content)
        if len(raw) > 25 * 1024**2:
            return httpx.Response(413, json={"error_code": "body_too_large"})
        requests.append((request.url.path, len(raw), json.loads(raw)))
        return httpx.Response(202)

    exporter = _make_exporter(handler)
    before, after = _make_trace(), _make_trace()
    exporter.export_trace(before)
    exporter.export_trace_start(start_of(trace))
    exporter.export_trace(trace)
    exporter.export_trace(after)
    assert exporter._flush_batch(exporter._drain_pending())
    assert max(size for _, size, _ in requests) <= 4 * 1024**2
    assert {body["trace_id"] for path, _, body in requests if path == "/api/v1/traces"} == {
        str(before.trace_id),
        str(after.trace_id),
    }
    prefix = f"/api/v1/traces/{trace.trace_id}/"
    parts = [(path.removeprefix(prefix), body) for path, _, body in requests if path.startswith(prefix)]
    (first, start), *chunks, (last, end) = parts
    assert (first, last) == ("start", "finalize")
    assert "completion_fact" not in start and "started_fact" not in end
    assert start | end == {k: v for k, v in expected.items() if k != "spans"}
    assert all(route == "spans" for route, _ in chunks)
    spans = [span for _, body in chunks for span in body["spans"]]
    assert sorted(spans, key=lambda s: s["span_id"]) == sorted(expected["spans"], key=lambda s: s["span_id"])


@pytest.mark.parametrize("extra", [0, 1])
def test_finished_trace_split_boundary(extra: int, monkeypatch: pytest.MonkeyPatch):
    from cmpnd_ingest.bodies import completed_trace_body

    trace = completed_trace(["é" * 100, "b" * 600])
    monkeypatch.setattr(exporter_http, "_REQUEST_BYTES", len(json.dumps(completed_trace_body(trace))) - extra)
    paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path.split("/")[-1])
        return httpx.Response(202)

    exporter = _make_exporter(handler)
    exporter.export_trace(trace)
    assert exporter._flush_batch(exporter._drain_pending())
    assert paths == (["start", "spans", "finalize"] if extra else ["traces"])


@pytest.mark.parametrize("status", [429, 413])
def test_finished_trace_chunk_failure_is_local(status: int, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(exporter_http, "_REQUEST_BYTES", 2000)
    trace = completed_trace(["a", "b" * 3000, "c"])
    attempts: list[bytes] = []
    paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path.split("/")[-1])
        if paths[-1] == "spans" and len(gzip.decompress(request.content)) > 2000:
            attempts.append(request.content)
            if len(attempts) == 1:
                return httpx.Response(
                    status,
                    headers={"Retry-After": "1"},
                    json={
                        "error_code": "trace_rate_limit" if status == 429 else "body_too_large",
                        "retryable": status == 429,
                    },
                )
        return httpx.Response(202)

    exporter = _make_exporter(handler, max_export_workers=1)
    exporter.export_trace(trace)
    assert exporter._flush_batch(exporter._drain_pending()) == (status == 429)
    assert paths == ["start", *(["spans"] * (4 if status == 429 else 3)), "finalize"]
    assert len(attempts) == (2 if status == 429 else 1) and len(set(attempts)) == 1
    assert [s["name"] for s in json.loads(gzip.decompress(attempts[0]))["spans"]] == ["b" * 3000]
    assert exporter.health().dropped_by_reason.get("rejected", 0) == int(status == 413)


def test_slow_chunk_does_not_block_a_small_trace_in_the_same_flush(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(exporter_http, "_REQUEST_BYTES", 2000)
    small_sent = asyncio.Event()

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/spans"):
            await asyncio.wait_for(small_sent.wait(), timeout=2)
        elif request.url.path.endswith("/traces"):
            small_sent.set()
        return httpx.Response(202)

    exporter = _make_exporter(handler, max_export_workers=2)
    exporter.export_trace(completed_trace(["x" * 3000]))
    exporter.export_trace(_make_trace())
    assert exporter._flush_batch(exporter._drain_pending())


def test_chunk_shutdown_only_drops_the_unfinished_trace_entry(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(exporter_http, "_REQUEST_BYTES", 2000)
    trace = completed_trace(["a" * 1500, "b" * 1500])

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/finalize"):
            await asyncio.sleep(60)
        return httpx.Response(202)

    exporter = _make_exporter(handler)
    exporter.export_trace_start(start_of(trace))
    exporter.export_span(trace.spans[0])
    exporter.export_trace(trace)
    assert not exporter._flush_batch(exporter._drain_pending(), timeout=0.5)
    assert exporter.health().dropped_by_reason == {"shutdown_timeout": 1}


def test_a_traces_spans_pack_into_bodies_under_the_request_limit(monkeypatch: pytest.MonkeyPatch):
    """A backlog of one trace's spans leaves as several requests under the limit, each
    byte for byte what json.dumps gives for its spans, and every span exactly once."""
    import gzip
    import json

    from cmpnd_ingest import exporter_http

    monkeypatch.setattr(exporter_http, "_REQUEST_BYTES", 10_000)
    spans = [{"span_id": str(i), "inputs": "\u00e9" + "a" * 1000} for i in range(50)]

    bodies = []
    start, carried = 0, None
    while start < len(spans):
        body, start, carried = exporter_http._encode_next_spans("/api/v1/traces/t/spans", spans, start, carried)
        bodies.append(body)

    assert len(bodies) > 1
    sent: list[dict] = []
    for body in bodies:
        text = gzip.decompress(body.content).decode("utf-8")
        assert len(text) <= 10_000
        assert text == json.dumps({"spans": [spans[i] for i in body.records]})
        sent.extend(json.loads(text)["spans"])
    assert sent == spans


def test_full_traces_pack_into_bodies_under_the_request_limit(monkeypatch: pytest.MonkeyPatch):
    """A backlog of finished traces leaves as several requests under the limit: one
    trace alone and several as a list, both to /traces, each byte for byte
    what json.dumps gives, and every trace exactly once."""
    import gzip
    import json

    from cmpnd_ingest import exporter_http

    monkeypatch.setattr(exporter_http, "_REQUEST_BYTES", 10_000)
    sizes = [1000, 1000, 1000, 9000, 1000, 9500, 500]
    traces = [{"trace_id": str(i), "spans": [{"inputs": "\u00e9" + "a" * size}]} for i, size in enumerate(sizes)]

    bodies = []
    start, carried = 0, None
    while start < len(traces):
        body, start, carried = exporter_http._encode_next_traces(traces, start, carried)
        assert isinstance(body, exporter_http._Body)
        bodies.append(body)

    assert [body.records for body in bodies] == [(0, 1, 2), (3,), (4,), (5,), (6,)]
    sent: list[dict] = []
    for body in bodies:
        text = gzip.decompress(body.content).decode("utf-8")
        carried_traces = [traces[i] for i in body.records]
        assert body.path == "/api/v1/traces"
        if len(carried_traces) == 1:
            assert text == json.dumps(carried_traces[0])
            sent.append(json.loads(text))
        else:
            assert len(text) <= 10_000
            assert text == json.dumps(carried_traces)
            sent.extend(json.loads(text))
    assert sent == traces


def test_bodies_are_compressed_at_gzip_level_6(monkeypatch: pytest.MonkeyPatch):
    """Compression is nearly all of a body's encoding cost. Level 6 takes about half
    level 9's time on DSPy-shaped spans, for bodies about 1% larger."""
    from cmpnd_ingest import exporter_http

    levels: list[int] = []
    real = gzip.compress

    def recording(data: bytes, compresslevel: int = 9, **kwargs: object) -> bytes:
        levels.append(compresslevel)
        return real(data, compresslevel, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(exporter_http.gzip, "compress", recording)
    body = exporter_http._encode_text("POST", "/api/v1/traces", '{"spans": []}')
    assert levels == [6]
    assert gzip.decompress(body) == b'{"spans": []}'


def test_a_lane_that_compresses_a_lot_never_holds_up_another_lanes_send():
    """One lane's backlog takes most of a second to compress. Another lane's one span,
    flushed meanwhile, goes out without waiting for it: the sender compresses on its
    own threads, not on the loop every lane's I/O runs on."""
    import random

    async def ok(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"status": "ok"})

    rng = random.Random(7)
    words = ["".join(rng.choice("abcdefghij") for _ in range(rng.randint(2, 8))) for _ in range(300)]
    text = " ".join(rng.choice(words) for _ in range(12_000))

    heavy_trace = uuid4()

    def big() -> ClosedSpan:
        span = lone_span("predict", SpanType.PREDICT, trace_id=heavy_trace, inputs=text, outputs=text)
        return span.close()

    heavy = _make_exporter(ok, flush_interval_seconds=60.0, max_queue_size=100_000)
    light = _make_exporter(ok, flush_interval_seconds=60.0)
    heavy.start()
    light.start()
    try:
        # One trace, so one job compresses the whole backlog in one call.
        for index in range(160):
            heavy.export_span(big())
        heavy_target = heavy._request_flush()
        assert heavy_target is not None
        time.sleep(0.05)
        began = time.monotonic()
        light.export_span(_make_span(uuid4()))
        assert light.flush(10.0)
        light_took = time.monotonic() - began
        assert heavy._await_flush(heavy_target, time.monotonic() + 30.0)
        heavy_took = time.monotonic() - began
        assert light_took < 0.4, f"the light lane waited {light_took:.2f}s; the heavy one took {heavy_took:.2f}s"
    finally:
        heavy.shutdown()
        light.shutdown()


def test_a_lane_served_by_a_second_loop_uses_none_of_the_first_loops_objects():
    """A sender whose thread starts again runs a new loop. A lane it serves there must
    not wait on a lock, or count batches, that belong to the loop that ended."""
    exporter = _make_exporter(batch_size=1)

    async def two_turns() -> None:
        exporter.export_span(_make_span(uuid4()))
        permits = asyncio.Semaphore(10)
        await asyncio.gather(exporter._turn(permits), exporter._turn(permits))

    asyncio.run(two_turns())
    asyncio.run(two_turns())
    assert exporter.health().exported == 2


def test_the_encoding_threads_serve_a_second_loop():
    from cmpnd_ingest import sender

    pool = sender.EncodePool(1)

    async def more_jobs_than_wait() -> list[None]:
        return await asyncio.gather(*(pool.run(time.sleep, 0.01) for _ in range(4)))

    asyncio.run(more_jobs_than_wait())
    assert asyncio.run(more_jobs_than_wait()) == [None] * 4


def test_an_idle_encoding_thread_holds_nothing_of_its_last_job():
    """A worker that kept its last job's arguments and result held a sent body until
    another job replaced it, which an idle process may never run."""
    import gc
    import weakref

    from cmpnd_ingest import sender

    class Records(list):
        pass

    class Body:
        def __init__(self, data: bytes) -> None:
            self.data = data

    pool = sender.EncodePool(1)
    records = Records([b"x" * 1024])
    held = weakref.ref(records)

    async def encode_once(rs: Records) -> weakref.ref[Body]:
        body = await pool.run(lambda r: Body(b"".join(r)), rs)
        return weakref.ref(body)

    body = asyncio.run(encode_once(records))
    del records
    deadline = time.monotonic() + 5.0
    while (held() is not None or body() is not None) and time.monotonic() < deadline:
        gc.collect()
        time.sleep(0.01)
    assert held() is None, "an idle encoding thread holds its last job's records"
    assert body() is None, "an idle encoding thread holds its last job's body"


def test_a_client_that_cannot_be_built_is_reported_once_and_the_lane_recovers(caplog: pytest.LogCaptureFixture):
    """With no file descriptors free, the lane's client cannot be built. The lane says
    so once, never through asyncio's unhandled-callback traceback, and sends once a
    client builds again."""
    exporter = _make_exporter(flush_interval_seconds=0.05)
    real = exporter._client_kwargs
    failing = True

    def client_kwargs(*, asynchronous: bool = False, base_url: str | None = None) -> dict[str, object]:
        if failing and asynchronous:
            raise OSError(24, "Too many open files")
        return real(asynchronous=asynchronous, base_url=base_url)

    exporter._client_kwargs = client_kwargs  # type: ignore[method-assign]
    exporter.start()
    try:
        with caplog.at_level(logging.DEBUG):
            for _ in range(5):
                exporter.export_span(_make_span(uuid4()))
                assert exporter.flush(0.2) is False
            failing = False
            assert exporter.flush(5.0) is True
        errors = [record for record in caplog.records if record.levelno >= logging.ERROR]
        assert len(errors) == 1, [record.getMessage() for record in errors]
        assert "Too many open files" in errors[0].getMessage()
        assert not [record for record in caplog.records if record.name == "asyncio" and record.levelno >= logging.ERROR]
    finally:
        exporter.shutdown(timeout=0.1)


def test_sending_a_lanes_leftover_leaves_the_callers_event_loop_alone():
    """The leftover goes out on a loop of its own, never one the caller's thread runs
    or has set, so the caller's loop is still its loop afterwards."""
    exporter = _make_exporter()
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        exporter.export_span(_make_span(uuid4()))
        exporter._flush_batch(exporter._drain_pending())
        assert asyncio.get_event_loop() is loop
    finally:
        asyncio.set_event_loop(None)
        loop.close()


def test_shutdown_sends_the_leftover_within_its_timeout_and_counts_the_rest_dropped(
    monkeypatch: pytest.MonkeyPatch,
):
    """A lane whose sender never ran sends its leftover at shutdown. Against a server
    that never answers, shutdown still returns at its timeout, and every record it
    could not send counts as dropped."""
    from cmpnd_ingest import sender

    async def never(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(60)
        return httpx.Response(200, json={"status": "ok"})

    monkeypatch.setattr(sender.Sender, "attach", lambda self, lane: False)
    exporter = _make_exporter(never)
    exporter.start()
    for _ in range(50):
        exporter.export_span(_make_span(uuid4()))
    started = time.monotonic()
    exporter.shutdown(timeout=0.5)
    assert time.monotonic() - started < 2.0
    health = exporter.health()
    assert health.exported == 0
    assert health.dropped_by_reason.get("shutdown_timeout") == 50


def test_a_leftover_whose_time_ran_out_before_its_send_began_is_never_sent(monkeypatch: pytest.MonkeyPatch):
    """A timeout can pass before the helper thread has created its send. Every record
    counted dropped then stays unsent: none reaches the server afterwards."""
    from cmpnd_ingest import sender

    arrived = threading.Event()

    def handler(request: httpx.Request) -> httpx.Response:
        arrived.set()
        return httpx.Response(200, json={"status": "ok"})

    real_start = sender._start_os_thread

    def late_start(target):
        def late():
            time.sleep(0.2)
            target()

        return real_start(late)

    monkeypatch.setattr(sender, "_start_os_thread", late_start)
    exporter = _make_exporter(handler)
    for _ in range(15):
        exporter.export_span(_make_span(uuid4()))
    leftover = exporter._drain_pending()

    assert exporter._flush_batch(leftover, timeout=0.0) is False

    assert not arrived.wait(1.0), "a record counted dropped reached the server"
    health = exporter.health()
    assert (health.exported, health.dropped_by_reason.get("shutdown_timeout")) == (0, 15)


def test_a_leftover_is_sent_on_the_senders_own_kind_of_loop_not_the_policys(monkeypatch: pytest.MonkeyPatch):
    """An app's event loop policy, such as uvloop's or one gevent installs, never runs the
    SDK's sends: the leftover runs on a loop like the sender's."""
    from cmpnd_ingest import sender

    asked: list[str] = []
    real_new_event_loop = asyncio.new_event_loop

    def policy_loop() -> asyncio.AbstractEventLoop:
        asked.append("policy")
        return real_new_event_loop()

    monkeypatch.setattr(asyncio, "new_event_loop", policy_loop)
    built: list[asyncio.AbstractEventLoop] = []
    real_sender_loop = sender._new_event_loop

    def sender_loop() -> asyncio.AbstractEventLoop:
        built.append(real_sender_loop())
        return built[-1]

    monkeypatch.setattr(sender, "_new_event_loop", sender_loop)
    exporter = _make_exporter()
    exporter.export_span(_make_span(uuid4()))

    assert exporter._flush_batch(exporter._drain_pending(), timeout=5.0)
    assert (asked, len(built)) == ([], 1)


def test_a_sender_loop_that_could_not_be_built_is_collected_quietly(monkeypatch: pytest.MonkeyPatch):
    """With no file descriptor free the loop's constructor fails at its self-pipe. The
    half-built loop's destructor must not print a traceback per start attempt."""
    import gc
    import socket

    from cmpnd_ingest import sender

    def no_descriptors(*args, **kwargs):
        raise OSError(24, "Too many open files")

    unraisable: list[object] = []
    monkeypatch.setattr(sys, "unraisablehook", unraisable.append)
    monkeypatch.setattr(socket, "socketpair", no_descriptors)
    with pytest.raises(OSError):
        sender._new_event_loop()
    gc.collect()

    assert unraisable == []


class TestAFinishedTraceLeavesAtOnce:
    """A finished trace waited out the flush interval, five seconds by default, before
    an idle sender sent it. So every exit that runs no exit hook, a SIGTERM, ``os._exit``,
    ``Pool.terminate()``, lost the last five seconds of traces. A record that settles
    something now wakes the lane, while a start alone still waits for its trace."""

    @staticmethod
    def _recording(delay: float = 0.0):
        sent: list[tuple[float, str, dict]] = []

        async def handler(request: httpx.Request) -> httpx.Response:
            body = json.loads(gzip.decompress(request.content)) if request.content else {}
            sent.append((time.monotonic(), request.url.path, body))
            if delay:
                await asyncio.sleep(delay)
            return httpx.Response(200, json={"status": "ok"})

        return sent, handler

    @staticmethod
    def _wait_for(sent: list, count: int, timeout: float) -> bool:
        deadline = time.monotonic() + timeout
        while len(sent) < count and time.monotonic() < deadline:
            time.sleep(0.01)
        return len(sent) >= count

    def test_a_trace_that_finishes_is_sent_with_its_start_without_waiting_for_the_interval(self, monkeypatch):
        # The start stays held for the whole test, however slowly a loaded machine runs it.
        monkeypatch.setattr(exporter_http, "_START_HELD_SECONDS", 60.0)
        sent, handler = self._recording()
        exporter = _make_exporter(handler, flush_interval_seconds=60.0)
        exporter.start()
        try:
            trace = _make_trace()
            exporter.export_trace_start(start_of(trace))
            time.sleep(0.3)
            assert sent == [], "a start alone waits for its trace, so the two leave in one request"
            began = time.monotonic()
            exporter.export_trace(trace)
            assert self._wait_for(sent, 1, 5.0), "the finished trace waited for the 60 s interval"
            assert sent[0][0] - began < 2.0
            # The start folds into its trace's body: one request, no /start.
            assert [path for _, path, _ in sent] == ["/api/v1/traces"]
        finally:
            exporter.shutdown(timeout=1.0)

    def test_a_streaming_trace_s_finalize_is_sent_at_once(self):
        sent, handler = self._recording()
        exporter = _make_exporter(handler, flush_interval_seconds=60.0)
        exporter.start()
        try:
            trace = _make_trace()
            exporter.export_trace_start(start_of(trace))
            exporter.export_trace_finalize(trace)
            assert self._wait_for(sent, 2, 5.0), "the finalize waited for the 60 s interval"
            assert [path.rsplit("/", 1)[-1] for _, path, _ in sent] == ["start", "finalize"]
        finally:
            exporter.shutdown(timeout=1.0)

    def test_a_finished_trace_does_not_carry_the_starts_of_traces_still_running(self, monkeypatch):
        """Each start sent on its own is a request. A wake on a finished trace that took
        every queued start sent one request per running trace, which under a server's
        concurrency multiplied requests and held up the finished traces behind them."""
        # The running traces' starts stay held for the whole test, however slowly a
        # loaded machine runs it, so only a wake could send them.
        monkeypatch.setattr(exporter_http, "_START_HELD_SECONDS", 60.0)
        sent, handler = self._recording()
        exporter = _make_exporter(handler, flush_interval_seconds=60.0)
        exporter.start()
        try:
            running = [_make_trace() for _ in range(5)]
            for trace in running:
                exporter.export_trace_start(start_of(trace))
            done = _make_trace()
            exporter.export_trace_start(start_of(done))
            exporter.export_trace(done)
            assert self._wait_for(sent, 1, 5.0)
            time.sleep(0.3)
            assert [path for _, path, _ in sent] == ["/api/v1/traces"], "a running trace's start went out"
            assert sent[0][2]["trace_id"] == str(done.trace_id)
        finally:
            exporter.shutdown(timeout=1.0)

    def test_a_start_whose_trace_runs_on_is_sent_so_the_trace_shows_while_it_runs(self, monkeypatch):
        """The held start goes out at its own deadline, not at the next flush interval."""
        monkeypatch.setattr(exporter_http, "_START_HELD_SECONDS", 0.2)
        sent, handler = self._recording()
        exporter = _make_exporter(handler, flush_interval_seconds=60.0)
        exporter.start()
        try:
            # An idle lane's task is asleep for the interval when the start arrives.
            exporter.export_span(_make_span(uuid4()))
            assert exporter.flush(5.0)
            sent.clear()
            trace = _make_trace()
            began = time.monotonic()
            exporter.export_trace_start(start_of(trace))
            assert self._wait_for(sent, 1, 5.0), "a long trace never showed while it ran"
            assert sent[0][1] == f"/api/v1/traces/{trace.trace_id}/start"
            assert sent[0][0] - began < 1.5, "the start waited for the flush interval"
        finally:
            exporter.shutdown(timeout=1.0)

    def test_an_idle_lane_with_a_zero_interval_still_waits_between_turns(self):
        """A zero hold would end every wait at once and spin the sender's shared loop."""
        from cmpnd_ingest import sender

        exporter = _make_exporter(flush_interval_seconds=0)
        ref = weakref.ref(exporter)

        async def waits() -> int:
            count, end = 0, time.monotonic() + 0.2
            while time.monotonic() < end:
                await sender._sleep_until_due(ref, asyncio.Event(), 0.01)
                count += 1
            return count

        assert asyncio.run(waits()) <= 25

    def test_a_flush_waits_for_a_start_another_thread_is_releasing(self):
        """A start between the held map and the queue is in neither, so a flush that
        missed it would report it sent."""
        sent, handler = self._recording()
        exporter = _make_exporter(handler, flush_interval_seconds=60.0)
        exporter.start()
        try:
            trace = _make_trace()
            exporter.export_trace_start(start_of(trace))
            in_transfer, resume = threading.Event(), threading.Event()
            real_put = exporter._lifecycle_queue.put_nowait

            def put_after_a_pause(item):
                in_transfer.set()
                resume.wait(5.0)
                real_put(item)

            exporter._lifecycle_queue.put_nowait = put_after_a_pause  # type: ignore[method-assign]
            releasing = threading.Thread(target=exporter._release_starts, kwargs={"trace_id": str(trace.trace_id)})
            releasing.start()
            assert in_transfer.wait(5.0)
            exporter._lifecycle_queue.put_nowait = real_put  # type: ignore[method-assign]
            flushed: list[bool] = []
            flushing = threading.Thread(target=lambda: flushed.append(exporter.flush(5.0)))
            flushing.start()
            flushing.join(0.3)
            assert not flushed, "a flush returned while a start it covers was in transfer"
            resume.set()
            releasing.join(5.0)
            flushing.join(5.0)
            assert flushed == [True]
            assert [path for _, path, _ in sent] == [f"/api/v1/traces/{trace.trace_id}/start"]
        finally:
            exporter.shutdown(timeout=1.0)

    def test_a_start_held_as_the_lane_shuts_down_is_dropped_not_stranded(self):
        """A start that passed the closed check before a shutdown and is held after it
        would never be sent or dropped, and its bytes would stay held."""
        exporter = _make_exporter()
        real_hold = exporter._budget.hold

        def hold_across_a_shutdown(size: int, limit: int) -> bool:
            exporter.shutdown(timeout=0.1)
            return real_hold(size, limit)

        exporter._budget.hold = hold_across_a_shutdown  # type: ignore[method-assign]
        exporter.export_trace_start(start_of(_make_trace()))

        assert exporter._held_starts == {}
        assert exporter.health().dropped_by_reason == {"shutdown": 1}
        assert exporter.health().queued_bytes == 0

    def test_a_flush_sends_the_starts_it_covers(self):
        sent, handler = self._recording()
        exporter = _make_exporter(handler, flush_interval_seconds=60.0)
        exporter.start()
        try:
            trace = _make_trace()
            exporter.export_trace_start(start_of(trace))
            assert exporter.flush(5.0)
            assert [path for _, path, _ in sent] == [f"/api/v1/traces/{trace.trace_id}/start"]
        finally:
            exporter.shutdown(timeout=1.0)

    def test_a_shutdown_sends_a_start_it_still_holds(self):
        sent, handler = self._recording()
        exporter = _make_exporter(handler, flush_interval_seconds=60.0)
        exporter.start()
        trace = _make_trace()
        exporter.export_trace_start(start_of(trace))
        exporter.shutdown(timeout=2.0)
        assert [path for _, path, _ in sent] == [f"/api/v1/traces/{trace.trace_id}/start"]
        assert exporter.health().queue_depth == 0

    def test_finished_traces_a_partial_take_left_queued_still_leave_without_the_interval(self):
        """A take is bounded by the records already in flight, so it can leave finished
        traces queued below batch_size. They must still leave once the lane is free."""

        async def run() -> BatchExporter:
            entered, release = asyncio.Event(), asyncio.Event()

            async def handler(request: httpx.Request) -> httpx.Response:
                if not entered.is_set():
                    entered.set()
                    await release.wait()
                return httpx.Response(200, json={"status": "ok"})

            exporter = _make_exporter(handler, batch_size=10, max_queue_size=10, flush_interval_seconds=60.0)
            exporter.export_trace(_make_trace())
            turn = asyncio.create_task(exporter._turn(asyncio.Semaphore(10)))
            await entered.wait()
            for _ in range(10):
                exporter.export_trace(_make_trace())
            # As the sender's loop does on an enqueue's wake. The take is bounded to nine
            # records, as one is in flight, and leaves a finished trace queued.
            exporter._wake_task()
            await asyncio.sleep(0.05)
            release.set()
            await asyncio.wait_for(turn, 5.0)
            return exporter

        exporter = asyncio.run(run())
        assert exporter.health().queue_depth == 0, "finished traces waited for the flush interval"
        assert exporter.health().exported == 11

    def test_traces_that_finish_while_a_request_is_in_flight_follow_it_in_one_request(self):
        sent, handler = self._recording(delay=0.3)
        exporter = _make_exporter(handler, flush_interval_seconds=60.0)
        exporter.start()
        try:
            exporter.export_trace(_make_trace())
            assert self._wait_for(sent, 1, 5.0)
            for _ in range(5):
                exporter.export_trace(_make_trace())
            assert self._wait_for(sent, 2, 5.0), "traces that finished mid-request waited for the interval"
            time.sleep(0.5)
            assert len(sent) == 2, "the five traces left in one request once the first returned"
            assert sent[1][1] == "/api/v1/traces" and len(sent[1][2]) == 5
        finally:
            exporter.shutdown(timeout=1.0)


def test_a_lane_the_program_lets_go_of_still_sends_what_it_queued():
    """The sender holds a lane weakly only while it holds no records. A program that drops
    its exporter with records queued still gets them sent, and the lane goes once idle."""
    import gc
    import weakref

    from cmpnd_ingest import sender

    received: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        received.append(request.url.path)
        return httpx.Response(200, json={"status": "ok"})

    def queue_and_let_go() -> weakref.ref[BatchExporter]:
        exporter = _make_exporter(handler, flush_interval_seconds=60.0)
        exporter.start()
        for _ in range(15):
            exporter.export_span(_make_span(uuid4()))
        return weakref.ref(exporter)

    lane = queue_and_let_go()
    gc.collect()

    assert sender.flush(5.0) is True
    assert len([path for path in received if path.endswith("/spans")]) == 15
    deadline = time.monotonic() + 5.0
    while lane() is not None and time.monotonic() < deadline:
        gc.collect()
        time.sleep(0.05)
    assert lane() is None, "an idle lane nobody references stays held"


def test_a_lanes_clients_keep_an_idle_connection_past_the_flush_interval():
    """httpx keeps an idle connection five seconds, the default flush interval, so a
    process recording now and then handshook again on every flush."""
    exporter = _make_exporter()
    for asynchronous in (True, False):
        limits = exporter._client_kwargs(asynchronous=asynchronous)["limits"]
        assert limits.keepalive_expiry > exporter._config.flush_interval_seconds * 2
        assert limits.keepalive_expiry < 120, "serve closes a connection idle for 120 s"


def test_a_sender_backing_off_from_a_failed_start_prepares_nothing(monkeypatch: pytest.MonkeyPatch):
    """While imports fail, the start backs off, and a record in the backoff costs the
    caller no import attempt either."""
    from cmpnd_ingest import sender

    attempts = 0

    def failing() -> None:
        nonlocal attempts
        attempts += 1
        raise OSError(24, "Too many open files")

    monkeypatch.setattr(sender, "_prepared", False)
    monkeypatch.setattr(sender, "_import_what_the_sender_needs", failing)
    process_sender = sender.Sender()
    lane = _make_exporter()
    with pytest.warns(sender.SenderUnavailableWarning):
        assert not process_sender.attach(lane)
    for _ in range(100):
        assert not process_sender.attach(lane)
    assert attempts == 1


def test_a_record_queued_while_the_sender_lets_go_of_its_lane_keeps_the_lane_held():
    """The sender lets go of a lane after it finds no records pending. A record put in
    that window, before the sender clears the lane's flag, read the flag as still set
    and skipped its hold, so the program could drop the lane with the record in it."""
    import threading

    from cmpnd_ingest import sender

    exporter = _make_exporter(flush_interval_seconds=60.0)
    exporter.start()
    # A first record attaches the lane to the sender. Once it is sent the lane is idle.
    exporter.export_span(_make_span(uuid4()))
    assert exporter.flush(5.0) is True
    process_sender = sender.current()
    assert exporter._attached is process_sender
    process_sender.hold(exporter)
    original = exporter._has_pending
    producers: list[threading.Thread] = []

    def pending_then_a_record_arrives() -> bool:
        found = original()
        if not producers:
            producer = threading.Thread(target=exporter.export_span, args=(_make_span(uuid4()),))
            producers.append(producer)
            producer.start()
            producer.join(0.5)
        return found

    exporter._has_pending = pending_then_a_record_arrives  # type: ignore[method-assign]
    process_sender.release_if_idle(exporter)
    producers[0].join(5.0)

    assert exporter._has_pending()
    assert exporter in process_sender._busy, "a lane holding a record is held weakly"
    assert exporter._held_by_sender
    exporter._has_pending = original  # type: ignore[method-assign]
    exporter.shutdown(1.0)


def test_a_lane_attaching_rebuilds_a_stale_tls_context_on_the_callers_thread(monkeypatch: pytest.MonkeyPatch):
    """The sender imports its stack once per process tree, and a forked worker inherits
    that. Its TLS context can still go stale, as when gevent patches ``ssl`` in a worker
    after the master built it. The caller rebuilds it, so the sender thread never loads
    certificates."""
    import ssl
    import threading

    from cmpnd_ingest import network, sender

    first = _make_exporter()
    first.start()
    first.export_span(_make_span(uuid4()))
    assert first.flush(5.0) is True

    class PatchedContext(ssl.SSLContext):
        pass

    monkeypatch.setattr(sender, "_prepared", True)
    monkeypatch.setattr(network, "_context", PatchedContext(ssl.PROTOCOL_TLS_CLIENT))
    monkeypatch.setattr(network, "_context_settings", network.settings())
    built_on: list[int] = []
    original = ssl.create_default_context

    def recording(*args, **kwargs):
        built_on.append(threading.get_ident())
        return original(*args, **kwargs)

    monkeypatch.setattr(ssl, "create_default_context", recording)

    second = _make_exporter()
    second.start()
    second.export_span(_make_span(uuid4()))
    assert second.flush(5.0) is True

    assert built_on, "a stale TLS context was left for the sender thread to rebuild"
    assert set(built_on) == {threading.get_ident()}
    assert type(network._context) is ssl.SSLContext
    first.shutdown(1.0)
    second.shutdown(1.0)


def test_stamping_a_traces_wire_copy_leaves_the_sealed_trace_unchanged():
    """The transport stamps the program into a trace's started fact and each span's top
    level, and sets the spans it sends. The wire copy shares the rest of the sealed
    body, which nothing writes."""
    from cmpnd_ingest.bodies import SealedBody
    from cmpnd_ingest.span_context import ExportContext

    payload = {
        "trace_id": "t",
        "started_fact": {"at": 1},
        "spans": [{"trace_id": "t", "span_id": "s", "inputs": {"x": "y"}}],
    }
    trace = SealedBody(payload)
    wire = trace.wire_dict()
    context = ExportContext(program_name=None)
    context.program_id = "p_stamped"
    context.stamp(wire)
    for span in wire["spans"]:
        context.stamp(span)
    wire["spans"] = [*wire["spans"], {"span_id": "folded"}]

    # A trace carries its program in its started fact alone.
    assert "program_id" not in wire and wire["started_fact"]["program_id"] == "p_stamped"
    assert wire["spans"][0]["program_id"] == "p_stamped"
    assert trace.payload == payload
    assert wire["spans"][0]["inputs"] is trace._payload["spans"][0]["inputs"]


def test_stamping_a_spans_wire_copy_leaves_the_sealed_span_unchanged():
    """The transport stamps the program into a span's top level. The wire copy shares
    the rest of the sealed body, which nothing writes."""
    from cmpnd_ingest.bodies import SealedBody
    from cmpnd_ingest.span_context import ExportContext

    span = SealedBody({"trace_id": "t", "span_id": "s", "inputs": {"x": "y"}})
    wire = span.wire_dict()
    context = ExportContext(program_name=None)
    context.program_id = "p_stamped"
    context.stamp(wire)

    assert wire["program_id"] == "p_stamped"
    assert span.payload == {"trace_id": "t", "span_id": "s", "inputs": {"x": "y"}}
