"""The export queue's byte budget: what a process may hold in records it has not sent.

A count cap alone let a lane hold tens of thousands of records whatever their size, so a
flood of large spans against a server that does not answer could hold gigabytes. The
budget bounds the bytes instead, once for the whole process, and sheds as the count cap
does: spans first, the records that start and end traces last.

Each test gets a fresh process budget, so a lane another test left queued holds none of
it. The fresh-interpreter scenarios in ``test_sender_scenarios.py`` cover the process's
own budget against a server that hangs and then recovers.
"""

from __future__ import annotations

import gc
import logging
import threading
from uuid import UUID, uuid4

import httpx
import pytest

import cmpnd
from cmpnd import configuration
from cmpnd.configuration import Config
from cmpnd.exporter import BatchExporter
from cmpnd.models import SpanType
from cmpnd_ingest import exporter_http, queue_budget
from cmpnd_ingest import sender as process_sender
from cmpnd_ingest.trace_records import ClosedSpan, CompletedTrace
from tests._lifecycle import closed_span, completed_trace, lone_span, start_of, started_trace
from tests.test_exporter_queue import _make_exporter, _make_trace, _OptimizationRun

LIMIT = 1_000_000
# Spans may use all of the budget but the share kept for the records that start and end traces.
SPAN_LIMIT = LIMIT - LIMIT // 8


@pytest.fixture(autouse=True)
def _fresh_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queue_budget, "_budget", None)


# Past any input the tests send, so a span's body holds all of it.
_UNCAPPED = 10_000_000


def _Span(trace_id: UUID, size: int) -> ClosedSpan:
    """A span whose body holds ``size`` characters of input."""
    return lone_span(
        "predict", SpanType.PREDICT, trace_id=trace_id, inputs="x" * size, max_input_size=_UNCAPPED
    ).close()


def _held() -> int:
    return queue_budget.current().held


def test_the_default_budget_bridges_two_minutes_of_large_spans():
    """120 s of outage at 50 spans a second, of about 20 KB each, is 120 MB."""
    assert Config(api_key="k").max_queue_bytes == 128 * 1024 * 1024
    assert exporter_http.DEFAULT_MAX_QUEUE_BYTES == Config(api_key="k").max_queue_bytes


def test_configure_reads_the_budget_from_its_environment_variable(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(configuration, "_config", None)
    monkeypatch.setenv("CMPND_MAX_QUEUE_BYTES", "4194304")
    config = cmpnd.configure(api_key="ck_budget", endpoint="http://budget.test")
    assert config is not None and config.max_queue_bytes == 4 * 1024 * 1024
    config = cmpnd.configure(api_key="ck_budget", endpoint="http://budget.test", max_queue_bytes=1234)
    assert config is not None and config.max_queue_bytes == 1234


def test_large_spans_shed_by_bytes_while_small_ones_still_fit():
    exporter = _make_exporter(max_queue_bytes=LIMIT)
    trace_id = uuid4()
    for _ in range(30):
        exporter.export_span(_Span(trace_id, 100_000))
    large_kept = exporter.health().detail_depth
    assert 0 < large_kept < 30
    # A small span is about a twentieth of a large one, so the room the large spans
    # left holds all five.
    for _ in range(5):
        exporter.export_span(_Span(trace_id, 1_000))

    health = exporter.health()
    assert health.detail_depth > large_kept, "a small span fits where a large one did not"
    assert health.dropped_by_reason == {"queue_bytes_full": 30 - large_kept}
    assert health.dropped_by_type == {"span": 30 - large_kept}
    assert 0 < health.queued_bytes <= SPAN_LIMIT
    assert health.queued_bytes == _held()


def test_the_records_that_start_and_end_traces_keep_a_share_spans_cannot_use():
    exporter = _make_exporter(max_queue_bytes=LIMIT)
    trace = _make_trace()
    for _ in range(30):
        exporter.export_span(_Span(trace.trace_id, 100_000))
    assert exporter.health().dropped_by_type["span"] > 0

    exporter.export_trace_start(start_of(trace))
    exporter.export_trace_finalize(trace)

    health = exporter.health()
    assert "trace_finalize" not in health.dropped_by_type
    assert health.lifecycle_depth == 2


def _large_trace() -> CompletedTrace:
    """A finished trace whose body, spans included, is far past what the tests leave free."""
    trace = started_trace(module_class="TestProgram")
    return trace.end([closed_span(trace, inputs={"x": "y" * 20_000}, max_input_size=_UNCAPPED) for _ in range(10)])


class TestATraceIsShedWhole:
    """Over the budget, a trace's start fit and its finished body did not, and the trace
    sat in progress with no spans until the server gave up on it. A trace whose start the
    lane took now always settles: a body that no longer fits is replaced by its finalize,
    which carries the outcome without the spans."""

    def test_a_finished_trace_that_no_longer_fits_settles_the_start_it_had(self):
        exporter = _make_exporter(max_queue_bytes=LIMIT)
        trace = _large_trace()
        exporter.export_trace_start(start_of(trace))
        # Another lane of the process fills the rest of the budget.
        assert queue_budget.current().hold(LIMIT - _held() - 1_000, LIMIT)

        exporter.export_trace(trace)

        queued = list(exporter._lifecycle_queue.queue)
        assert [item.item_type for item in queued] == ["trace_start", "trace_finalize"]
        finalize = queued[1].data.payload
        assert finalize["trace_id"] == str(trace.trace_id) and finalize["completion_fact"]["status"] == "ok"
        assert "spans" not in finalize
        health = exporter.health()
        assert health.dropped_by_type == {"trace": 1} and health.dropped_by_reason == {"queue_bytes_full": 1}

    def test_a_streaming_trace_s_finalize_is_kept_once_its_start_was(self):
        exporter = _make_exporter(max_queue_bytes=LIMIT)
        trace = _make_trace()
        exporter.export_trace_start(start_of(trace))
        assert queue_budget.current().hold(LIMIT - _held(), LIMIT)

        exporter.export_trace_finalize(trace)

        assert [item.item_type for item in exporter._lifecycle_queue.queue] == ["trace_start", "trace_finalize"]
        assert exporter.health().dropped == 0

    def test_a_trace_whose_start_was_shed_is_shed_whole(self):
        """Nothing of it reached the server, so nothing needs settling, and a long outage
        never grows the queue past its budget one finalize at a time."""
        exporter = _make_exporter(max_queue_bytes=LIMIT)
        assert queue_budget.current().hold(LIMIT, LIMIT)
        trace = _large_trace()

        exporter.export_trace_start(start_of(trace))
        exporter.export_trace(trace)

        assert exporter._lifecycle_queue.qsize() == 0
        assert exporter.health().dropped_by_type == {"trace_start": 1, "trace": 1}

    def test_a_settled_trace_is_forgotten(self):
        """The lane remembers a start only until its trace settles, so the starts it
        remembers are bounded by the traces running at once."""
        exporter = _make_exporter(max_queue_bytes=LIMIT)
        for _ in range(50):
            trace = _make_trace()
            exporter.export_trace_start(start_of(trace))
            exporter.export_trace(trace)
        assert exporter._open_starts == set()


def test_lifecycle_records_shed_by_bytes_once_the_whole_budget_is_full():
    exporter = _make_exporter(max_queue_bytes=LIMIT)
    for _ in range(30):
        trace = started_trace()
        exporter.export_trace(trace.end([closed_span(trace, inputs="x" * 100_000, max_input_size=_UNCAPPED)]))

    health = exporter.health()
    assert health.dropped_by_reason == {"queue_bytes_full": 30 - health.lifecycle_depth}
    assert SPAN_LIMIT < health.queued_bytes <= LIMIT


def test_every_lane_of_the_process_shares_one_budget():
    """An app that sends under several keys gets one budget, not one per key."""
    first = BatchExporter(Config(api_key="key-one", endpoint="http://one.test", max_queue_bytes=LIMIT))
    second = BatchExporter(Config(api_key="key-two", endpoint="http://two.test", max_queue_bytes=LIMIT))
    for _ in range(30):
        first.export_span(_Span(uuid4(), 100_000))
    second.export_span(_Span(uuid4(), 100_000))

    assert second.health().dropped_by_reason == {"queue_bytes_full": 1}
    assert first.health().queued_bytes + second.health().queued_bytes == _held() <= SPAN_LIMIT


def test_health_reports_queued_and_in_flight_bytes_against_the_capacity():
    exporter = _make_exporter(max_queue_bytes=LIMIT)
    trace_id = uuid4()
    for _ in range(3):
        exporter.export_span(_Span(trace_id, 10_000))
    queued = exporter.health().queued_bytes
    assert queued > 30_000

    exporter._take(2)

    health = exporter.health()
    assert health.queue_bytes_capacity == LIMIT
    assert 20_000 < health.in_flight_bytes < queued
    assert health.queued_bytes == queued - health.in_flight_bytes
    assert _held() == queued


def test_records_count_until_the_server_takes_them_even_while_they_retry():
    """A record waiting out a backoff still holds its memory."""
    refuse = threading.Event()
    refuse.set()
    answered = threading.Event()

    def handler(request: httpx.Request) -> httpx.Response:
        if refuse.is_set():
            answered.set()
            return httpx.Response(503)
        return httpx.Response(200, json={"status": "ok"})

    exporter = _make_exporter(handler, max_queue_bytes=LIMIT)
    exporter.start()
    try:
        exporter.export_span(_Span(uuid4(), 50_000))
        exporter.flush(0.0)
        assert answered.wait(5.0)
        lane = exporter.health()
        assert lane.in_flight_bytes > 50_000
        assert lane.queued_bytes == 0
        sender = cmpnd.sender_health()
        assert sender.in_flight_bytes >= lane.in_flight_bytes
        assert sender.held_bytes == _held() >= lane.in_flight_bytes
        assert sender.queue_bytes_capacity >= LIMIT

        refuse.clear()
        assert exporter.flush(30.0)
        assert exporter.health().in_flight_bytes == 0
        assert _held() == 0
    finally:
        exporter.shutdown(1.0)


def test_shutdown_releases_what_it_could_not_send():
    exporter = _make_exporter(max_queue_bytes=LIMIT)
    exporter.export_span(_Span(uuid4(), 10_000))
    assert _held() > 10_000

    exporter.shutdown(0.1)

    assert _held() == 0


def test_a_lane_the_program_lets_go_of_releases_its_bytes():
    exporter = _make_exporter(max_queue_bytes=LIMIT)
    exporter.export_span(_Span(uuid4(), 10_000))
    assert _held() > 10_000

    del exporter
    gc.collect()

    assert _held() == 0


@pytest.mark.parametrize(
    ("overrides", "record_size", "setting"),
    [({"max_queue_bytes": 50_000}, 40_000, "max_queue_bytes"), ({"max_queue_size": 1}, 10, "max_queue_size")],
)
def test_the_drop_warning_names_the_limit_it_hit_and_the_setting_that_raises_it(
    caplog: pytest.LogCaptureFixture, overrides: dict[str, int], record_size: int, setting: str
):
    exporter = _make_exporter(**overrides)
    with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
        for _ in range(3):
            exporter.export_span(_Span(uuid4(), record_size))

    message = " ".join(record.getMessage() for record in caplog.records)
    assert setting in message
    other = "max_queue_size" if setting == "max_queue_bytes" else "max_queue_bytes"
    assert other not in message


def test_the_sender_reports_the_budget_with_no_lane():
    health = process_sender.health()
    assert health.held_bytes == 0
    assert health.queued_bytes == 0
    assert health.in_flight_bytes == 0


def test_a_flush_after_the_lane_shed_records_reports_them_unsent():
    """A record shed at enqueue never reaches a queue, so a flush that counted only
    queued records returned True right after the lane dropped most of a burst. The
    next flush, with nothing shed since, is True again."""
    exporter = _make_exporter(max_queue_bytes=LIMIT)
    exporter.start()
    trace_id = uuid4()
    for _ in range(30):
        exporter.export_span(_Span(trace_id, 100_000))
    assert exporter.health().dropped_by_reason.get("queue_bytes_full", 0) > 0

    assert exporter.flush(5.0) is False
    exporter.export_span(_Span(trace_id, 1_000))
    assert exporter.flush(5.0) is True
    exporter.shutdown(1.0)


def test_a_lane_that_was_shut_down_drops_what_it_is_given():
    """A record given to a shut-down lane used to queue, attach the lane to the sender
    again and hold budget there for good, so every later process flush returned False."""
    exporter = _make_exporter(max_queue_bytes=LIMIT)
    exporter.start()
    trace_id = uuid4()
    exporter.export_span(_Span(trace_id, 1_000))
    exporter.shutdown(1.0)

    exporter.export_span(_Span(trace_id, 1_000))

    health = exporter.health()
    assert health.dropped_by_reason == {"shutdown": 1}
    assert health.detail_depth == 0
    assert _held() == 0
    sender = process_sender.existing()
    assert sender is None or exporter not in sender._busy
    assert process_sender.flush(1.0) is True


def test_a_shutdown_counts_the_records_still_in_flight_when_it_returns():
    """A send the shutdown's timeout overtook used to finish later, as an error with
    an ERROR line, after the caller had read the lane's counts and the budget."""
    import asyncio
    import time

    answering = threading.Event()

    async def never_answers(request: httpx.Request) -> httpx.Response:
        answering.set()
        await asyncio.sleep(30)
        return httpx.Response(200, json={"status": "ok"})

    exporter = _make_exporter(never_answers, max_queue_bytes=LIMIT, flush_interval_seconds=0.05)
    exporter.start()
    exporter.export_span(_Span(uuid4(), 1_000))
    assert answering.wait(5.0), "the span never went out"

    started = time.monotonic()
    exporter.shutdown(0.3)

    assert time.monotonic() - started < 1.0
    health = exporter.health()
    assert health.dropped_by_reason == {"shutdown_timeout": 1}
    assert health.errored == 0
    assert health.in_flight_bytes == 0
    assert _held() == 0


@pytest.mark.parametrize(
    ("value", "expected"),
    [("4194304", 4 * 1024 * 1024), ("4MiB", 4 * 1024 * 1024), ("512 KiB", 512 * 1024), ("1GiB", 1024**3)],
)
def test_the_budget_variable_takes_bytes_or_a_binary_unit(monkeypatch: pytest.MonkeyPatch, value: str, expected: int):
    monkeypatch.setattr(configuration, "_config", None)
    monkeypatch.setenv("CMPND_MAX_QUEUE_BYTES", value)
    config = cmpnd.configure(api_key="ck_budget", endpoint="http://budget.test")
    assert config is not None and config.max_queue_bytes == expected
    client = cmpnd.Client(api_key="ck_budget", endpoint="http://budget.test")
    assert client._config.max_queue_bytes == expected


def test_a_budget_variable_that_is_not_a_size_warns_and_keeps_the_default(monkeypatch: pytest.MonkeyPatch):
    """configure() raised ValueError from int() on a value such as 128MB."""
    monkeypatch.setattr(configuration, "_config", None)
    monkeypatch.setenv("CMPND_MAX_QUEUE_BYTES", "128MB")
    for build in (
        lambda: cmpnd.configure(api_key="ck_budget", endpoint="http://budget.test"),
        lambda: cmpnd.Client(api_key="ck_budget", endpoint="http://budget.test")._config,
    ):
        with pytest.warns(configuration.SendingSettingsWarning, match="CMPND_MAX_QUEUE_BYTES"):
            config = build()
        assert config is not None and config.max_queue_bytes == exporter_http.DEFAULT_MAX_QUEUE_BYTES


def test_a_shutdown_counts_a_span_left_behind_a_full_trace_that_went_out():
    """A full trace with three spans publishes four records from one queue entry. The
    shutdown subtracted published records from queue entries, so the span still in
    flight beside it went uncounted."""
    import asyncio

    answering = threading.Event()

    async def spans_never_answer(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/spans"):
            answering.set()
            await asyncio.sleep(30)
        return httpx.Response(200, json={"status": "ok"})

    exporter = _make_exporter(spans_never_answer, max_queue_bytes=LIMIT, flush_interval_seconds=60.0)
    exporter.start()
    exporter.export_trace(completed_trace(()))
    assert exporter.flush(5.0)
    exporter.export_trace(completed_trace(["predict"] * 3))
    exporter.export_span(_Span(uuid4(), 1_000))

    exporter.shutdown(0.5)

    assert answering.is_set()
    health = exporter.health()
    assert health.exported == 1 + 4
    assert health.dropped_by_reason == {"shutdown_timeout": 1}
    assert _held() == 0


def test_a_record_queued_as_its_lane_shuts_down_is_dropped_not_stranded():
    """A recording thread can pass the shut-down check and only then queue its record,
    after the shutdown's final drain. Nothing drained the record afterwards, so it was
    neither sent nor counted, and its bytes held the shared budget for good."""
    exporter = _make_exporter(max_queue_bytes=LIMIT)
    exporter.start()
    real_put = exporter._detail_queue.put_nowait

    def shut_down_then_put(item):
        exporter.shutdown(1.0)
        real_put(item)

    exporter._detail_queue.put_nowait = shut_down_then_put  # type: ignore[method-assign]
    exporter.export_span(_Span(uuid4(), 1_000))

    health = exporter.health()
    assert health.detail_depth == 0, "the record was left in a queue nothing drains"
    assert health.dropped_by_reason == {"shutdown": 1}
    assert _held() == 0


def test_a_shutdown_does_not_count_a_start_its_full_trace_carried():
    """A batch that holds a trace's start and its full body sends only the body, which
    carries the start. The start's queue entry was never settled, so a shutdown that cut
    another request short counted the delivered start as unsent."""
    import asyncio

    answering = threading.Event()

    async def spans_never_answer(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/spans"):
            answering.set()
            await asyncio.sleep(30)
        return httpx.Response(200, json={"status": "ok"})

    exporter = _make_exporter(spans_never_answer, max_queue_bytes=LIMIT, flush_interval_seconds=60.0)
    exporter.start()
    exporter.export_trace(completed_trace(()))
    assert exporter.flush(5.0)
    full = completed_trace(())
    exporter.export_trace_start(start_of(full))
    exporter.export_trace(full)
    exporter.export_span(_Span(uuid4(), 1_000))

    exporter.shutdown(0.5)

    assert answering.is_set()
    assert exporter.health().dropped_by_reason == {"shutdown_timeout": 1}
    assert _held() == 0


class TestARunsClosingRecordBypassesTheQueue:
    """A run's closing record that waited in the queue was dropped once the budget
    filled, and the run read ``running`` on serve for good. It is now written before
    ``export_optimization_complete`` returns, whatever the queue holds."""

    def test_it_reaches_serve_while_the_budget_is_full(self):
        sent: list[tuple[str, str]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            sent.append((request.method, request.url.path))
            return httpx.Response(200, json={"status": "ok"})

        exporter = _make_exporter(handler, max_queue_bytes=LIMIT)
        assert queue_budget.current().hold(LIMIT, LIMIT)

        exporter.export_optimization_complete(_OptimizationRun("op_closing", 3))

        assert sent == [("PUT", "/api/v1/optimizations/op_closing")]
        assert exporter.health().dropped == 0

    def test_a_refused_write_raises(self):
        exporter = _make_exporter(lambda request: httpx.Response(422, json={"error": "no"}))

        with pytest.raises(RuntimeError, match="op_closing"):
            exporter.export_optimization_complete(_OptimizationRun("op_closing", 3))


def test_records_still_queued_when_the_exit_flush_runs_out_are_counted_and_reported(caplog):
    exporter = _make_exporter(max_queue_bytes=LIMIT)
    trace_id = uuid4()
    for _ in range(3):
        exporter.export_span(_Span(trace_id, 100_000))

    with caplog.at_level(logging.WARNING, logger="cmpnd"):
        exporter.report_unsent_at_exit(5.0)

    health = exporter.health()
    assert health.dropped_by_reason == {"unsent_at_exit": 3}
    assert health.queue_depth == 0 and _held() == 0
    assert "the exit flush ran out of time after 5s. 3 records (0.3 MB) were still queued and were not sent" in (
        caplog.text
    )

    caplog.clear()
    exporter.export_span(_Span(trace_id, 100_000))
    with caplog.at_level(logging.WARNING, logger="cmpnd"):
        exporter.report_unsent_at_exit(5.0)
    assert caplog.text == "", "a second exit hook repeated the report"


def test_an_empty_lane_reports_nothing_at_exit(caplog):
    exporter = _make_exporter(max_queue_bytes=LIMIT)
    with caplog.at_level(logging.WARNING, logger="cmpnd"):
        exporter.report_unsent_at_exit(5.0)
    assert caplog.text == ""
    assert exporter.health().dropped == 0
