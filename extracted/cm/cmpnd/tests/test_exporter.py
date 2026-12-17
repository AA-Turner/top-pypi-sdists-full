"""Tests for the batch exporter using real objects and httpx.MockTransport.

Migrated from MagicMock-based tests to use real lifecycle records
objects with httpx.MockTransport, following the pattern in test_exporter_real.py.
"""

import asyncio
import dataclasses
import gzip
import logging
import threading
import time
from collections.abc import Sequence
from typing import Any
from unittest.mock import patch
from uuid import UUID, uuid4

import httpx
import pytest

from cmpnd import retry
from cmpnd.configuration import Config
from cmpnd.exporter import BatchExporter, ExportItem
from cmpnd.models import LMUsageObservationV1, SpanType
from cmpnd.optimizers.tracker import IterationData, OptimizationTracker
from cmpnd.trace_lifecycle import TraceDraft
from cmpnd_ingest import endpoints, exporter_http
from cmpnd_ingest import sender as process_sender
from cmpnd_ingest.bodies import SealedBody, completed_trace_body, span_body, trace_finalize_body, trace_start_body
from cmpnd_ingest.endpoints import Endpoints
from cmpnd_ingest.trace_records import ClosedSpan, CompletedTrace
from tests._exporter_helpers import decode_body, send_now
from tests._lifecycle import T0, lone_span, start_of

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class RequestCapture:
    """Captures HTTP requests made by the exporter."""

    def __init__(self, status_code: int = 200):
        self.requests: list[httpx.Request] = []
        self.status_code = status_code
        self._lock = threading.Lock()

    def handler(self, request: httpx.Request) -> httpx.Response:
        with self._lock:
            self.requests.append(request)
        return httpx.Response(self.status_code, json={"status": "ok"})

    @property
    def payloads(self) -> list[dict]:
        return [decode_body(r) for r in self.requests]

    def requests_to(self, path: str) -> list[httpx.Request]:
        return [r for r in self.requests if r.url.path == path]

    def payloads_to(self, path: str) -> list[dict]:
        return [decode_body(r) for r in self.requests_to(path)]

    def traces_posted(self) -> list[dict]:
        """Every whole trace posted to ``/api/v1/traces``, alone or in a list."""
        return [
            trace
            for body in self.payloads_to("/api/v1/traces")
            for trace in (body if isinstance(body, list) else [body])
        ]


def _make_config() -> Config:
    return Config(api_key="test", endpoint="http://localhost:9999")


def _make_exporter(capture: RequestCapture) -> BatchExporter:
    config = _make_config()
    exporter = BatchExporter(config, transport=httpx.MockTransport(capture.handler))
    return exporter


def _make_trace(trace_id: UUID | None = None, spans: Sequence[ClosedSpan] = ()) -> CompletedTrace:
    """A finished trace, as the callback leaves one."""
    started = TraceDraft(trace_id=trace_id or uuid4(), module_class="TestProgram").start(at=T0)
    return started.end(spans, at=T0)


def _make_span(trace_id: UUID | None = None, span_id: UUID | None = None, **fields: Any) -> ClosedSpan:
    span = lone_span(
        "predict",
        SpanType.PREDICT,
        trace_id=trace_id or uuid4(),
        prompt_tokens=10,
        completion_tokens=5,
        total_tokens=15,
        **fields,
    )
    if span_id is not None:
        span.span_id = span_id
    return span.close(at=T0)


def _item(item_type: str, record: CompletedTrace | ClosedSpan) -> ExportItem:
    """The queue entry the exporter's ``export_*`` method makes of ``record``."""
    if isinstance(record, ClosedSpan):
        return ExportItem(item_type, SealedBody(span_body(record)), 0.0, record.export_context)
    body = {
        "trace": completed_trace_body,
        "trace_finalize": trace_finalize_body,
        "trace_start": lambda trace: trace_start_body(start_of(trace)),
    }[item_type](record)
    return ExportItem(item_type, SealedBody(body), 0.0, record.export_context)


# ---------------------------------------------------------------------------
# Initial state
# ---------------------------------------------------------------------------


def test_exporter_initial_counts():
    """Verify the counter fields exist and start at zero."""
    config = _make_config()
    exporter = BatchExporter(config)
    assert exporter._dropped_count == 0
    assert exporter._error_count == 0
    assert exporter._exported_count == 0


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------


def test_exporter_handles_429_gracefully(caplog):
    """429 should increment dropped count, not error count."""
    capture = RequestCapture(status_code=429)
    exporter = _make_exporter(capture)

    trace = _make_trace()
    batch = [_item("trace", trace)]

    with caplog.at_level(logging.WARNING):
        exporter._flush_batch(batch)

    assert exporter._dropped_count == 1
    assert exporter._error_count == 0
    assert "server_shed=1" in caplog.text
    assert "shedding load" in caplog.text


def test_exporter_handles_other_http_errors(caplog):
    """Non-429 HTTP errors should increment error count, not dropped count."""
    capture = RequestCapture(status_code=500)
    exporter = _make_exporter(capture)

    trace = _make_trace()
    batch = [_item("trace", trace)]

    with caplog.at_level(logging.ERROR):
        exporter._flush_batch(batch)

    assert exporter._error_count == 1
    assert exporter._dropped_count == 0
    assert "Failed to export traces batch" in caplog.text


def test_exporter_handles_connection_errors(caplog):
    """Connection errors should increment error count."""

    def failing_handler(request):
        raise ConnectionError("connection refused")

    config = _make_config()
    exporter = BatchExporter(config, transport=httpx.MockTransport(failing_handler))

    trace = _make_trace()
    batch = [_item("trace", trace)]

    with caplog.at_level(logging.ERROR):
        exporter._flush_batch(batch)

    assert exporter._error_count == 1
    assert exporter._dropped_count == 0
    assert "Failed to export traces batch" in caplog.text


# ---------------------------------------------------------------------------
# Streaming path: trace_start → spans → trace_finalize
# ---------------------------------------------------------------------------


def test_exporter_sends_trace_start():
    """trace_start items should POST to /api/v1/traces/:id/start."""
    capture = RequestCapture()
    exporter = _make_exporter(capture)

    trace = _make_trace()
    tid = str(trace.trace_id)
    batch = [_item("trace_start", trace)]
    exporter._flush_batch(batch)

    reqs = capture.requests_to(f"/api/v1/traces/{tid}/start")
    assert len(reqs) == 1
    payload = decode_body(reqs[0])
    assert "start_time" in payload["started_fact"]
    assert "start_time" not in payload
    assert "module_class" not in payload
    assert "program_signature_hash" not in payload


def test_the_exporter_sends_to_the_ingest_address():
    """The hosted platform's traces go to its ingest host, another platform's to the ingest address it states."""
    for config, host in [
        (Config(api_key="test", endpoint="https://platform.cmpnd.ai"), "ingest.cmpnd.ai"),
        (Config(api_key="test", endpoint="http://localhost:9999"), "localhost"),
    ]:
        capture = RequestCapture()
        BatchExporter(config, transport=httpx.MockTransport(capture.handler))._flush_batch(
            [_item("trace_start", _make_trace())]
        )
        assert [r.url.host for r in capture.requests] == [host]


_MOVED_INGEST = endpoints.Addresses(
    app="https://platform.cmpnd.ai", api="https://api-eu.cmpnd.test", ingest="https://ingest-eu.cmpnd.test"
)


def test_the_hosted_exporter_starts_on_the_built_in_address_and_moves_when_the_platform_answers(monkeypatch):
    """Nothing waits for the platform: the first batch goes out on the built-in address,
    and batches after the platform's answer go to the ingest host it states."""
    capture = RequestCapture()
    exporter = BatchExporter(
        Config(api_key="ck_eu", endpoint="https://platform.cmpnd.ai", flush_interval_seconds=0.05),
        transport=httpx.MockTransport(capture.handler),
    )
    exporter.start()
    try:
        exporter.export_trace_start(_make_trace())
        assert exporter.flush(5.0)
        monkeypatch.setattr(endpoints, "_discover", lambda app, api_key: _MOVED_INGEST)
        assert Endpoints("https://platform.cmpnd.ai", "ck_eu").refresh() == _MOVED_INGEST
        exporter.export_trace_start(_make_trace())
        assert exporter.flush(5.0)
    finally:
        exporter.shutdown()
    assert [r.url.host for r in capture.requests] == ["ingest.cmpnd.ai", "ingest-eu.cmpnd.test"]


def test_a_batch_in_flight_finishes_where_it_was_sent(monkeypatch):
    """A batch that started on the old address finishes there, and the next batch goes to the new one."""
    sent: list[str] = []
    release = threading.Event()

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.host)
        if len(sent) == 1:
            # The platform moves this key while the first batch is on the wire.
            monkeypatch.setattr(endpoints, "_discover", lambda app, api_key: _MOVED_INGEST)
            Endpoints("https://platform.cmpnd.ai", "ck_eu").refresh()
            release.set()
        return httpx.Response(200, json={"status": "ok"})

    exporter = BatchExporter(
        Config(api_key="ck_eu", endpoint="https://platform.cmpnd.ai", flush_interval_seconds=0.05),
        transport=httpx.MockTransport(handler),
    )
    exporter.start()
    try:
        exporter.export_trace_start(_make_trace())
        assert exporter.flush(5.0)
        assert release.wait(5.0)
        exporter.export_trace_start(_make_trace())
        assert exporter.flush(5.0)
    finally:
        exporter.shutdown()
    assert sent == ["ingest.cmpnd.ai", "ingest-eu.cmpnd.test"]


def test_another_platform_that_cannot_be_asked_keeps_the_records_queued(monkeypatch):
    """A failed lookup sends nothing and drops nothing; the lane asks again at its next turn."""
    answers: list[object] = [endpoints.PlatformAddressesUnavailable("down")]

    def discover(app, api_key):
        answer = answers.pop(0) if answers else endpoints.Addresses(app=app, api=app, ingest="http://ingest.test")
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(endpoints, "_discover", discover)
    capture = RequestCapture()
    exporter = BatchExporter(
        Config(api_key="k", endpoint="http://cmpnd.test", flush_interval_seconds=0.05),
        transport=httpx.MockTransport(capture.handler),
    )
    exporter.start()
    try:
        exporter.export_trace_start(_make_trace())
        assert exporter.flush(5.0)
    finally:
        exporter.shutdown()
    assert answers == []
    assert [r.url.host for r in capture.requests] == ["ingest.test"]


def _slow_platform(monkeypatch, slow_app: str) -> tuple[threading.Event, threading.Event]:
    """``slow_app`` answers the address lookup only once released; every other platform at once."""
    asked, release = threading.Event(), threading.Event()

    def discover(app, api_key):
        if app == slow_app:
            asked.set()
            release.wait(10)
        return endpoints.Addresses(app=app, api=app, ingest=app)

    monkeypatch.setattr(endpoints, "_discover", discover)
    return asked, release


def test_a_slow_first_lookup_does_not_delay_another_lanes_send(monkeypatch):
    """The sender's loop serves every lane, so one platform's lookup runs off it."""
    asked, release = _slow_platform(monkeypatch, "http://slow.test")
    Endpoints("http://fast.test", "k").addresses()
    capture = RequestCapture()
    slow = BatchExporter(
        Config(api_key="k", endpoint="http://slow.test", flush_interval_seconds=0.05),
        transport=httpx.MockTransport(capture.handler),
    )
    fast = BatchExporter(
        Config(api_key="k", endpoint="http://fast.test", flush_interval_seconds=0.05),
        transport=httpx.MockTransport(capture.handler),
    )
    slow.start()
    fast.start()
    try:
        slow.export_trace_start(_make_trace())
        assert asked.wait(5)
        fast.export_trace_start(_make_trace())
        began = time.monotonic()
        assert fast.flush(5.0)
        assert time.monotonic() - began < 2.0
        assert [r.url.host for r in capture.requests] == ["fast.test"]
        release.set()
        assert slow.flush(5.0)
    finally:
        release.set()
        slow.shutdown()
        fast.shutdown()
    assert [r.url.host for r in capture.requests] == ["fast.test", "slow.test"]


def test_a_slow_lookup_after_a_refused_connection_does_not_delay_another_lanes_send(monkeypatch):
    """A lane asking again after its address refused a connection holds up no other lane."""
    Endpoints("http://moving.test", "k").addresses()
    Endpoints("http://fast.test", "k").addresses()
    asked, release = threading.Event(), threading.Event()

    def discover(app, api_key):
        if app == "http://moving.test":
            asked.set()
            release.wait(10)
            return endpoints.Addresses(app=app, api=app, ingest="http://moved.test")
        return endpoints.Addresses(app=app, api=app, ingest=app)

    monkeypatch.setattr(endpoints, "_discover", discover)
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "moving.test":
            raise httpx.ConnectError("refused", request=request)
        hosts.append(request.url.host)
        return httpx.Response(200, json={"status": "ok"})

    moving = BatchExporter(
        Config(api_key="k", endpoint="http://moving.test", flush_interval_seconds=0.05),
        transport=httpx.MockTransport(handler),
    )
    fast = BatchExporter(
        Config(api_key="k", endpoint="http://fast.test", flush_interval_seconds=0.05),
        transport=httpx.MockTransport(handler),
    )
    moving.start()
    fast.start()
    try:
        moving.export_trace_start(_make_trace())
        assert asked.wait(5)
        fast.export_trace_start(_make_trace())
        began = time.monotonic()
        assert fast.flush(5.0)
        assert time.monotonic() - began < 2.0
        assert hosts == ["fast.test"]
        release.set()
        assert moving.flush(5.0)
    finally:
        release.set()
        moving.shutdown()
        fast.shutdown()
    assert hosts == ["fast.test", "moved.test"]


@pytest.mark.parametrize(
    "missing_route",
    [
        pytest.param(lambda: httpx.Response(404, text="404 page not found\n"), id="a load balancer's 404"),
        pytest.param(
            lambda: httpx.Response(404, json={"error": "no route", "error_code": "route_not_found"}),
            id="serve's 404",
        ),
    ],
)
def test_a_batch_refused_by_an_address_another_thread_already_left_moves_too(monkeypatch, missing_route):
    """The address moves while a batch is on the wire to the old one, and a refresh keeps the
    new one before the old answers that the route is missing. The batch still moves: what
    decides is the address that failed, not whether the kept answer changed."""
    old = endpoints.Addresses(app="http://moving.test", api="http://moving.test", ingest="http://old-ingest.test")
    new = endpoints.Addresses(app="http://moving.test", api="http://moving.test", ingest="http://new-ingest.test")
    monkeypatch.setattr(endpoints, "_discover", lambda app, api_key: old)
    Endpoints("http://moving.test", "k").addresses()
    sent: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.host)
        if request.url.host == "old-ingest.test":
            monkeypatch.setattr(endpoints, "_discover", lambda app, api_key: new)
            Endpoints("http://moving.test", "k").refresh()
            return missing_route()
        return httpx.Response(200, json={"status": "ok"})

    exporter = BatchExporter(
        Config(api_key="k", endpoint="http://moving.test", flush_interval_seconds=0.05),
        transport=httpx.MockTransport(handler),
    )
    exporter.start()
    try:
        exporter.export_trace_start(_make_trace())
        assert exporter.flush(5.0)
    finally:
        exporter.shutdown()
    assert sent == ["old-ingest.test", "new-ingest.test"]
    assert exporter._dropped_count == 0
    assert exporter._error_count == 0


def test_coalesces_trace_start_with_batch_in_same_flush():
    """CMP-257: when a trace's start AND its full batch trace are in the same
    flush, the redundant /start POST is dropped — the batch upserts the row to
    its final status directly. A fast trace pays one insert, not two."""
    capture = RequestCapture()
    exporter = _make_exporter(capture)

    trace = _make_trace()
    tid = str(trace.trace_id)
    batch = [
        _item("trace_start", trace),
        _item("trace", trace),
    ]
    exporter._flush_batch(batch)

    assert capture.requests_to(f"/api/v1/traces/{tid}/start") == []
    # The batch trace still lands (single-item batch → POST /api/v1/traces).
    assert len(capture.requests_to("/api/v1/traces")) == 1


def test_a_trace_that_finishes_within_the_flush_interval_sends_no_separate_start():
    """The sender waits out the flush interval before a lane's first send, as it does
    between sends, so a trace that finishes in that window is coalesced with its
    start. Sending the first record the moment the lane attached would post the
    start alone, and the full trace after it."""
    capture = RequestCapture()
    exporter = BatchExporter(
        Config(api_key="test", endpoint="http://localhost:9999", flush_interval_seconds=5.0),
        transport=httpx.MockTransport(capture.handler),
    )
    exporter.start()
    try:
        trace = _make_trace()
        exporter.export_trace_start(trace)
        time.sleep(0.3)  # the sender's thread is running, and the trace is still in progress
        exporter.export_trace(trace)
        assert exporter.flush(5.0)
    finally:
        exporter.shutdown()

    assert capture.requests_to(f"/api/v1/traces/{trace.trace_id}/start") == []
    assert len(capture.requests_to("/api/v1/traces")) == 1


def test_trace_start_without_batch_in_flush_still_sends():
    """A start whose finalize hasn't landed yet (in-progress trace, or its
    finalize in a later flush) must still POST — that visibility is the point."""
    capture = RequestCapture()
    exporter = _make_exporter(capture)

    start_only = _make_trace()
    batched = _make_trace()  # a different trace whose batch is in this flush
    batch = [
        _item("trace_start", start_only),
        _item("trace", batched),
    ]
    exporter._flush_batch(batch)

    # start_only has no batch trace here → its /start POST survives.
    assert len(capture.requests_to(f"/api/v1/traces/{start_only.trace_id}/start")) == 1


def test_exporter_sends_spans_directly():
    """Spans should be sent to /api/v1/traces/:id/spans grouped by trace_id."""
    capture = RequestCapture()
    exporter = _make_exporter(capture)

    tid = uuid4()
    span1 = _make_span(trace_id=tid)
    span2 = _make_span(trace_id=tid)
    batch = [
        _item("span", span1),
        _item("span", span2),
    ]
    exporter._flush_batch(batch)

    reqs = capture.requests_to(f"/api/v1/traces/{tid}/spans")
    assert len(reqs) == 1
    payload = decode_body(reqs[0])
    assert len(payload["spans"]) == 2


def test_exporter_preserves_lm_usage_on_direct_span_route():
    capture = RequestCapture()
    exporter = _make_exporter(capture)
    trace_id = uuid4()
    span = _make_span(
        trace_id=trace_id,
        lm_usage=LMUsageObservationV1(
            source_observation_id="sdk-observation-1",
            observed_at=T0,
            usage_reported=True,
            usage_raw={"prompt_tokens": 0, "future": {"kept": True}},
            prompt_tokens=0,
        ),
    )

    exporter._flush_batch([_item("span", span)])

    payload = capture.payloads_to(f"/api/v1/traces/{trace_id}/spans")[0]
    assert payload["spans"][0]["lm_usage"]["usage_raw"] == {
        "prompt_tokens": 0,
        "future": {"kept": True},
    }
    assert payload["spans"][0]["lm_usage"]["prompt_tokens"] == 0


def test_exporter_preserves_lm_usage_inside_full_trace_route():
    capture = RequestCapture()
    exporter = _make_exporter(capture)
    tid = uuid4()
    span = _make_span(
        trace_id=tid,
        lm_usage=LMUsageObservationV1(source_observation_id="sdk-observation-2", observed_at=T0, usage_reported=False),
    )
    trace = _make_trace(tid, [span])

    exporter._flush_batch([_item("trace", trace)])

    (payload,) = capture.traces_posted()
    assert payload["spans"][0]["lm_usage"]["source_observation_id"] == "sdk-observation-2"
    assert payload["spans"][0]["lm_usage"]["prompt_tokens"] is None


def test_exporter_preserves_lm_usage_inside_trace_batch_route():
    capture = RequestCapture()
    exporter = _make_exporter(capture)
    traces = []
    for index in range(2):
        tid = uuid4()
        span = _make_span(
            trace_id=tid,
            lm_usage=LMUsageObservationV1(
                source_observation_id=f"sdk-batch-{index}",
                observed_at=T0,
                usage_reported=True,
                usage_raw={"prompt_tokens": index},
                prompt_tokens=index,
            ),
        )
        traces.append(_make_trace(tid, [span]))

    exporter._flush_batch([_item("trace", trace) for trace in traces])

    (payload,) = capture.payloads_to("/api/v1/traces")
    assert [trace["spans"][0]["lm_usage"]["source_observation_id"] for trace in payload] == [
        "sdk-batch-0",
        "sdk-batch-1",
    ]


def test_exporter_sends_trace_finalize():
    """trace_finalize items should POST to /api/v1/traces/:id/finalize."""
    capture = RequestCapture()
    exporter = _make_exporter(capture)

    trace = _make_trace()
    tid = str(trace.trace_id)
    batch = [_item("trace_finalize", trace)]
    exporter._flush_batch(batch)

    reqs = capture.requests_to(f"/api/v1/traces/{tid}/finalize")
    assert len(reqs) == 1
    payload = decode_body(reqs[0])
    assert payload["completion_fact"]["status"] == "ok"
    assert "status" not in payload
    assert "total_tokens" not in payload


# ---------------------------------------------------------------------------
# A span is sent exactly once
# ---------------------------------------------------------------------------


def test_span_rides_its_trace_body_and_skips_the_spans_route():
    """A span flushed alongside its own trace ships in that trace's body, and the
    spans route is not called for it — the two server paths write the same trace,
    so one span must not arrive on both at once."""
    capture = RequestCapture()
    exporter = _make_exporter(capture)

    tid = uuid4()
    trace = _make_trace(trace_id=tid)
    span = _make_span(trace_id=tid)
    batch = [
        _item("trace", trace),
        _item("span", span),
    ]
    exporter._flush_batch(batch)

    assert capture.requests_to(f"/api/v1/traces/{tid}/spans") == []
    assert len(capture.requests_to("/api/v1/traces")) == 1
    (payload,) = capture.traces_posted()
    assert [s["span_id"] for s in payload["spans"]] == [str(span.span_id)]


def test_span_without_its_trace_in_the_flush_goes_to_the_spans_route_once():
    """No trace item for the span's trace means the spans route is the only way
    it reaches the server — and it goes there exactly once."""
    capture = RequestCapture()
    exporter = _make_exporter(capture)

    tid = uuid4()
    span = _make_span(trace_id=tid)
    other = _make_trace()
    batch = [
        _item("span", span),
        _item("trace", other),
    ]
    exporter._flush_batch(batch)

    reqs = capture.requests_to(f"/api/v1/traces/{tid}/spans")
    assert len(reqs) == 1
    payload = decode_body(reqs[0])
    assert [s["span_id"] for s in payload["spans"]] == [str(span.span_id)]
    # The unrelated trace ships with an empty body, not with someone else's span.
    assert capture.traces_posted()[0]["spans"] == []


def test_span_already_in_the_trace_body_is_not_appended_twice():
    """A trace carries its own spans by construction. A span item naming one of
    them adds nothing — the body keeps a single copy."""
    capture = RequestCapture()
    exporter = _make_exporter(capture)

    tid = uuid4()
    span = _make_span(trace_id=tid)
    trace = _make_trace(tid, [span])
    batch = [
        _item("trace", trace),
        _item("span", span),
    ]
    exporter._flush_batch(batch)

    assert capture.requests_to(f"/api/v1/traces/{tid}/spans") == []
    (payload,) = capture.traces_posted()
    assert [s["span_id"] for s in payload["spans"]] == [str(span.span_id)]


def test_span_of_an_earlier_flush_is_not_re_attached_to_a_later_trace():
    """A span dispatched on the spans route in one flush is delivered. A later
    flush carrying its trace must not send it a second time in the body."""
    capture = RequestCapture()
    exporter = _make_exporter(capture)

    tid = uuid4()
    span = _make_span(trace_id=tid)
    exporter._flush_batch([_item("span", span)])
    assert len(capture.requests_to(f"/api/v1/traces/{tid}/spans")) == 1

    exporter._flush_batch([_item("trace", _make_trace(trace_id=tid))])
    (payload,) = capture.traces_posted()
    assert payload["spans"] == []


# ---------------------------------------------------------------------------
# Gzip wire encoding (CMP-314)
# ---------------------------------------------------------------------------


def test_exporter_gzips_payloads():
    """Every exporter body ships gzipped with Content-Encoding: gzip, and the
    bytes inflate back to the same JSON the server would parse."""
    capture = RequestCapture()
    exporter = _make_exporter(capture)

    tid = uuid4()
    trace = _make_trace(trace_id=tid)
    span = _make_span(trace_id=tid)
    batch = [
        _item("trace", trace),
        _item("span", span),
    ]
    exporter._flush_batch(batch)

    assert capture.requests, "expected at least one request"
    for req in capture.requests:
        assert req.headers.get("content-encoding") == "gzip", f"{req.url.path} not gzipped"
        # Raw bytes must be gzip (magic 0x1f 0x8b), not plain JSON.
        assert req.content[:2] == b"\x1f\x8b", f"{req.url.path} body is not gzip-framed"
        # And they inflate to valid JSON.
        gzip.decompress(req.content)

    # Spot-check the decoded payload is intact end-to-end.
    (trace_payload,) = capture.traces_posted()
    assert trace_payload["started_fact"]["signature_name"] == trace.started.signature_name


# ---------------------------------------------------------------------------
# Parallel dispatch
# ---------------------------------------------------------------------------


def test_parallel_dispatch_sends_all_types():
    """A mixed batch should hit all relevant endpoints."""
    capture = RequestCapture()
    exporter = _make_exporter(capture)

    tid1 = uuid4()
    tid2 = uuid4()
    tid3 = uuid4()
    batch = [
        _item("trace", _make_trace(trace_id=tid1)),
        _item("trace_finalize", _make_trace(trace_id=tid3)),
        _item("span", _make_span(trace_id=tid2)),
        _item("trace_start", _make_trace()),
    ]
    exporter._flush_batch(batch)

    # Each type should have hit its endpoint
    assert len(capture.requests_to("/api/v1/traces")) == 1
    assert len(capture.requests_to(f"/api/v1/traces/{tid3}/finalize")) == 1
    assert len(capture.requests_to(f"/api/v1/traces/{tid2}/spans")) == 1
    # trace_start goes to /api/v1/traces/<id>/start
    start_reqs = [r for r in capture.requests if r.url.path.endswith("/start")]
    assert len(start_reqs) == 1


def test_parallel_dispatch_partial_failure():
    """A 500 on one endpoint shouldn't prevent others from succeeding."""

    def selective_handler(request):
        if request.url.path == "/api/v1/traces":
            return httpx.Response(500, json={"error": "boom"})
        return httpx.Response(200, json={"status": "ok"})

    config = _make_config()
    exporter = BatchExporter(config, transport=httpx.MockTransport(selective_handler))

    batch = [
        _item("trace", _make_trace()),
        _item("trace_finalize", _make_trace()),
    ]
    exporter._flush_batch(batch)

    # Traces failed, the finalize succeeded
    assert exporter._error_count == 1
    assert exporter._exported_count >= 1  # finalize exported


def test_parallel_dispatch_counter_thread_safety():
    """Counters should be consistent after many parallel increments."""
    import time

    def slow_handler(request):
        time.sleep(0.01)
        return httpx.Response(200, json={"status": "ok"})

    config = _make_config()
    exporter = BatchExporter(config, transport=httpx.MockTransport(slow_handler))

    # Create a batch with many different trace_starts (each is a separate HTTP call)
    batch = []
    for _ in range(20):
        batch.append(_item("trace_start", _make_trace()))
    # Add some finalizes to exercise multiple send methods concurrently
    for _ in range(5):
        batch.append(_item("trace_finalize", _make_trace()))

    exporter._flush_batch(batch)

    # 20 trace_starts + 5 trace_finalizes = 25 exported
    assert exporter._exported_count == 25
    assert exporter._error_count == 0
    assert exporter._dropped_count == 0


def test_flush_batch_still_works_with_single_item_type():
    """Regression: a batch with only one item type should work fine."""
    capture = RequestCapture()
    exporter = _make_exporter(capture)

    batch = [
        _item("trace", _make_trace()),
        _item("trace", _make_trace()),
    ]
    exporter._flush_batch(batch)

    assert len(capture.requests_to("/api/v1/traces")) == 1
    assert len(capture.traces_posted()) == 2
    assert exporter._exported_count >= 2


def test_parallel_dispatch_faster_than_sequential():
    """Parallel fan-out should be faster than sequential when endpoints have latency."""

    async def slow_handler(request):
        # Async, as network latency is: the sender's requests share one event loop.
        await asyncio.sleep(0.1)  # Simulate 100ms network latency
        return httpx.Response(200, json={"status": "ok"})

    config = _make_config()
    exporter = BatchExporter(config, transport=httpx.MockTransport(slow_handler))

    # Build batch with 4 different item types -> 4 HTTP calls to different endpoints
    batch = [
        _item("trace", _make_trace()),
        _item("trace_finalize", _make_trace()),
        _item("span", _make_span(trace_id=uuid4())),
        _item("trace_start", _make_trace()),
    ]

    start = time.monotonic()
    exporter._flush_batch(batch)
    elapsed = time.monotonic() - start

    # 4 endpoints x 0.1s each:
    # Sequential: ~0.4s+
    # Parallel (4 workers): ~0.1-0.2s
    assert elapsed < 0.35, f"Took {elapsed:.2f}s -- dispatch may not be parallel"
    assert exporter._error_count == 0


def test_parallel_dispatch_with_path_specific_errors():
    """A slow 500 on /traces shouldn't delay other endpoints."""

    async def selective_slow_handler(request):
        if request.url.path == "/api/v1/traces":
            await asyncio.sleep(0.1)
            return httpx.Response(500, json={"error": "boom"})
        await asyncio.sleep(0.1)
        return httpx.Response(200, json={"status": "ok"})

    config = _make_config()
    exporter = BatchExporter(config, transport=httpx.MockTransport(selective_slow_handler))

    batch = [
        _item("trace", _make_trace()),
        _item("trace_finalize", _make_trace()),
        _item("span", _make_span(trace_id=uuid4())),
    ]

    start = time.monotonic()
    exporter._flush_batch(batch)
    elapsed = time.monotonic() - start

    # All 3 run in parallel (~0.1s), not sequential (~0.3s)
    assert elapsed < 0.25, f"Took {elapsed:.2f}s -- slow failure may be blocking others"
    assert exporter._error_count == 1  # only the traces call failed
    assert exporter._exported_count >= 1  # stats and spans succeeded


# ---------------------------------------------------------------------------
# Non-destructive flush (CMP-291 slice 2)
# ---------------------------------------------------------------------------


def _make_started_exporter(capture: RequestCapture) -> BatchExporter:
    """A BatchExporter with its background loop running against a MockTransport,
    so flush() exercises the real drain path (not _flush_batch directly)."""
    config = _make_config()
    exporter = BatchExporter(config, transport=httpx.MockTransport(capture.handler))
    exporter.start()
    return exporter


def test_flush_publishes_queued_items_and_keeps_running():
    """flush() drains the queue synchronously and the exporter stays alive."""
    capture = RequestCapture()
    exporter = _make_started_exporter(capture)
    try:
        tid = uuid4()
        exporter.export_span(_make_span(trace_id=tid))

        assert exporter.flush(timeout=5.0) is True
        assert len(capture.requests_to(f"/api/v1/traces/{tid}/spans")) == 1

        # Still running: a subsequent export also publishes after another flush.
        tid2 = uuid4()
        exporter.export_span(_make_span(trace_id=tid2))
        assert exporter.flush(timeout=5.0) is True
        assert len(capture.requests_to(f"/api/v1/traces/{tid2}/spans")) == 1
    finally:
        exporter.shutdown()


def test_flush_returns_false_when_not_running():
    """flush() on an unstarted exporter reports no live thread."""
    config = _make_config()
    exporter = BatchExporter(config)
    assert exporter.flush(timeout=0.5) is False


def test_flush_retry_after_timeout_waits_for_its_own_drain():
    """A flush that times out while a drain is in flight must NOT let a later
    flush() return True before items enqueued after the first drain are actually
    published (Greptile P1: flush generations). When the second flush returns
    True its own span must already have been POSTed."""
    gate = threading.Event()  # holds the first POST open so flush #1 times out
    first_post = threading.Event()  # signals the first POST has arrived
    lock = threading.Lock()
    seen: list[str] = []
    blocked = {"used": False}

    def handler(request: httpx.Request) -> httpx.Response:
        with lock:
            seen.append(request.url.path)
            do_block = not blocked["used"]
            blocked["used"] = True
        if do_block:
            first_post.set()
            gate.wait(timeout=5.0)
        return httpx.Response(200, json={"status": "ok"})

    config = _make_config()
    exporter = BatchExporter(config, transport=httpx.MockTransport(handler))
    exporter.start()
    try:
        ta = uuid4()
        exporter.export_span(_make_span(trace_id=ta))
        # Flush #1 drains span_A; its POST blocks on the gate, so #1 times out.
        assert exporter.flush(timeout=0.3) is False
        assert first_post.is_set(), "first POST should be in flight"

        # A NEW span queued after the first drain began.
        tb = uuid4()
        exporter.export_span(_make_span(trace_id=tb))

        result: dict[str, bool] = {}

        def run_second():
            result["ok"] = exporter.flush(timeout=3.0)

        second = threading.Thread(target=run_second)
        second.start()
        time.sleep(0.2)  # let flush #2 register its request and start waiting
        gate.set()  # release the first POST → first drain completes
        second.join(timeout=5.0)

        assert result.get("ok") is True
        # The decisive check: when flush #2 returned True, span_B was published.
        assert f"/api/v1/traces/{tb}/spans" in seen, seen
    finally:
        gate.set()
        exporter.shutdown()


def test_module_level_flush_exporter_uses_global():
    """flush_exporter() flushes the global exporter, returns the drain result,
    and leaves it running."""
    import cmpnd.exporter

    capture = RequestCapture()
    exporter = _make_started_exporter(capture)
    cmpnd.exporter._exporter = exporter
    try:
        tid = uuid4()
        exporter.export_span(_make_span(trace_id=tid))
        assert cmpnd.exporter.flush_exporter(timeout=5.0) is True
        assert len(capture.requests_to(f"/api/v1/traces/{tid}/spans")) == 1
        # Global exporter still present and running.
        assert cmpnd.exporter.get_exporter() is exporter
        assert process_sender.health().running
    finally:
        exporter.shutdown()
        cmpnd.exporter._exporter = None


def test_module_level_flush_exporter_false_when_no_exporter():
    """flush_exporter() returns False when no exporter is running, so a caller
    doesn't read a trace believing it was published (Greptile P1)."""
    import cmpnd.exporter

    saved = cmpnd.exporter._exporter
    cmpnd.exporter._exporter = None
    try:
        assert cmpnd.exporter.flush_exporter(timeout=0.5) is False
    finally:
        cmpnd.exporter._exporter = saved


# ---------------------------------------------------------------------------
# Default-verbosity ingestion confirmation (CMP-291 slice 3)
# ---------------------------------------------------------------------------


def _published_lines(caplog):
    return [r.getMessage() for r in caplog.records if r.getMessage().startswith("cmpnd: published")]


def test_flush_logs_ingestion_confirmation_at_info(caplog):
    """A successful flush emits one INFO line counting only records the server
    accepted (a 2xx incremented _exported_count): 2 spans + 1 trace_start = 3."""
    capture = RequestCapture()
    exporter = _make_exporter(capture)

    tid = uuid4()
    batch = [
        _item("span", _make_span(trace_id=tid)),
        _item("span", _make_span(trace_id=tid)),
        _item("trace_start", _make_trace()),
    ]
    with caplog.at_level(logging.INFO, logger="cmpnd.exporter"):
        exporter._flush_batch(batch)

    published = _published_lines(caplog)
    assert len(published) == 1, published
    assert "published 3 records" in published[0]
    assert "dropped=0, errors=0" in published[0]


def test_empty_flush_emits_no_info_line(caplog):
    """An empty batch must not spam the INFO log."""
    capture = RequestCapture()
    exporter = _make_exporter(capture)

    with caplog.at_level(logging.INFO, logger="cmpnd.exporter"):
        exporter._flush_batch([])

    assert _published_lines(caplog) == []


def test_full_trace_spans_counted_in_confirmation(caplog):
    """A full trace plus its spans count as the records the server accepted: the
    trace + 1 attached span = 2."""
    capture = RequestCapture()
    exporter = _make_exporter(capture)

    tid = uuid4()
    trace = _make_trace(trace_id=tid)
    batch = [
        _item("trace", trace),
        _item("span", _make_span(trace_id=tid)),
    ]

    with caplog.at_level(logging.INFO, logger="cmpnd.exporter"):
        exporter._flush_batch(batch)

    published = _published_lines(caplog)
    assert len(published) == 1
    assert "published 2 records" in published[0]


def test_failed_flush_does_not_claim_false_publish(caplog):
    """A trace the server rejects (500) must NOT be reported as published — the
    line reflects only accepted records, plus the error count (Greptile P1)."""
    capture = RequestCapture(status_code=500)
    exporter = _make_exporter(capture)

    batch = [_item("trace", _make_trace())]
    with caplog.at_level(logging.INFO, logger="cmpnd.exporter"):
        exporter._flush_batch(batch)

    published = _published_lines(caplog)
    assert len(published) == 1
    assert "published 0 records" in published[0]
    assert "errors=1" in published[0]


def test_dropped_flush_reported_not_published(caplog):
    """A 429 drop is reported as dropped, not published."""
    capture = RequestCapture(status_code=429)
    exporter = _make_exporter(capture)

    batch = [_item("trace", _make_trace())]
    with caplog.at_level(logging.INFO, logger="cmpnd.exporter"):
        exporter._flush_batch(batch)

    published = _published_lines(caplog)
    assert len(published) == 1
    assert "published 0 records" in published[0]
    assert "dropped=1" in published[0]


# ---------------------------------------------------------------------------
# Optimization progress: delivery-acknowledged high-water (CMP-555)
# ---------------------------------------------------------------------------


def _make_progress_tracker() -> "OptimizationTracker":
    trk = OptimizationTracker(optimizer_type="GEPA", program_name="P")
    for number, score in ((0, 0.5), (1, 0.9)):
        trk.follow(IterationData(iteration=number, eval_scores=[score], eval_mean_score=score))
    return trk


def test_progress_high_water_advances_on_2xx():
    """A successful PATCH acks delivery, so the next emit ships no stale points."""
    capture = RequestCapture(status_code=200)
    exporter = _make_exporter(capture)
    trk = _make_progress_tracker()

    batch = [ExportItem(item_type="optimization_progress", data=trk, timestamp=0.0)]
    exporter._flush_batch(batch)

    assert len(capture.requests_to(f"/api/v1/optimizations/{trk.optimization_run_id}/progress")) == 1
    # High-water advanced past both delivered iterations → empty delta now.
    assert trk.to_progress_dict()["iteration_points"] == []


def test_progress_high_water_holds_on_failure():
    """A non-2xx PATCH must not ack, so the points re-ship on the next emit."""
    capture = RequestCapture(status_code=500)
    exporter = _make_exporter(capture)
    trk = _make_progress_tracker()

    batch = [ExportItem(item_type="optimization_progress", data=trk, timestamp=0.0)]
    exporter._flush_batch(batch)

    assert exporter._error_count == 1
    # High-water did NOT advance → the same points are re-included.
    assert [p["iteration_number"] for p in trk.to_progress_dict()["iteration_points"]] == [0, 1]


# ---------------------------------------------------------------------------
# Transient-retry on the data send path (bulk POSTs retry 502/503/504 + transport)
# ---------------------------------------------------------------------------


class SequenceCapture:
    """Returns a scripted sequence of responses (last repeats), counting calls.

    A step is a bare status code, or a (status, body, headers) triple when the
    test needs to script the server's `retryable` flag or its `Retry-After`
    header rather than just the status.
    """

    def __init__(self, statuses: list[int | tuple[int, Any, dict[str, str]]]):
        self.statuses = statuses
        self.requests: list[httpx.Request] = []
        self._lock = threading.Lock()

    def handler(self, request: httpx.Request) -> httpx.Response:
        with self._lock:
            i = len(self.requests)
            self.requests.append(request)
        step = self.statuses[min(i, len(self.statuses) - 1)]
        if isinstance(step, tuple):
            code, body, headers = step
            return httpx.Response(code, json=body, headers=headers)
        return httpx.Response(step, json={"status": "ok"})


class ContractCapture:
    """Scripted (status, body, headers) answers — the shape the server's
    retryable-error contract puts on the wire. The last answer repeats."""

    def __init__(self, answers: list[tuple[int, dict, dict]]):
        self.answers = answers
        self.requests: list[httpx.Request] = []
        self._lock = threading.Lock()

    def handler(self, request: httpx.Request) -> httpx.Response:
        with self._lock:
            i = len(self.requests)
            self.requests.append(request)
        status, body, headers = self.answers[min(i, len(self.answers) - 1)]
        return httpx.Response(status, json={"status": "ok", **body}, headers=headers)


def _transient_answer(status: int = 503, *, retry_after: int | None = None) -> tuple[int, dict, dict]:
    body: dict = {"error": "insert failed", "retryable": True}
    headers: dict = {}
    if retry_after is not None:
        body["retry_after"] = retry_after
        headers["Retry-After"] = str(retry_after)
    return (status, body, headers)


_OK_ANSWER = (200, {}, {})


def _stub_retry_wait(exporter: BatchExporter) -> list[float]:
    """Record the backoff waits instead of sleeping them, so a budget spanning a
    minute of wall clock costs a test nothing."""
    waited: list[float] = []

    def _record(seconds: float) -> bool:
        waited.append(seconds)
        return not exporter._shutdown.is_set()

    async def _record_async(seconds: float) -> bool:
        return _record(seconds)

    exporter._wait_before_retry = _record
    exporter._wait_before_retry_async = _record_async
    return waited


def _make_seq_exporter(capture) -> BatchExporter:
    config = _make_config()
    exporter = BatchExporter(config, transport=httpx.MockTransport(capture.handler))
    _stub_retry_wait(exporter)
    return exporter


def test_data_send_retries_transient_then_succeeds():
    """A 503 twice then 200 retries to success — no error counted."""
    capture = SequenceCapture([503, 503, 200])
    exporter = _make_seq_exporter(capture)

    exporter._flush_batch([_item("trace", _make_trace())])

    assert len(capture.requests) == 3  # 503, 503, then 200
    assert exporter._error_count == 0
    assert exporter._dropped_count == 0
    assert exporter._exported_count > 0


def test_data_send_retry_exhausted_counts_error():
    """A persistent 503 exhausts the retry budget, then counts one error."""
    capture = SequenceCapture([503])
    exporter = _make_seq_exporter(capture)

    exporter._flush_batch([_item("trace", _make_trace())])

    assert len(capture.requests) == retry.MAX_ATTEMPTS  # retried the full budget
    assert exporter._error_count == 1
    assert exporter._dropped_count == 0


@pytest.mark.parametrize("status", [422, 500])
def test_data_send_does_not_retry_permanent_error(status: int):
    """The exporter counts a permanent failure once and does not retry it.

    A 4xx is a rejection, so it counts as a drop with the ``rejected`` reason. A
    plain 500 is the server's fault and counts as an error.
    """
    capture = SequenceCapture([status])
    exporter = _make_seq_exporter(capture)

    exporter._flush_batch([_item("trace", _make_trace())])

    assert len(capture.requests) == 1  # no retry
    if status == 422:
        assert exporter.health().dropped_by_reason == {"rejected": 1}
        assert exporter._error_count == 0
    else:
        assert exporter._error_count == 1
        assert exporter._dropped_count == 0


def test_data_send_resends_a_body_the_connection_cut_short():
    """Serve answers a body the connection cut short with 400 body_incomplete and
    the retry signal, so the exporter sends it again."""
    cut_short = (
        400,
        {"error": "unexpected EOF", "error_code": "body_incomplete", "retryable": True, "retry_after": 1},
        {"Retry-After": "1"},
    )
    capture = ContractCapture([cut_short, _OK_ANSWER])
    exporter = _make_seq_exporter(capture)
    waited = _stub_retry_wait(exporter)

    exporter._flush_batch([_item("trace", _make_trace())])

    assert len(capture.requests) == 2
    assert waited == [1.0]
    assert exporter._error_count == 0
    assert exporter._dropped_count == 0


@pytest.mark.parametrize(
    "status,code",
    [(413, "body_too_large"), (400, "body_undecodable"), (400, "body_incomplete")],
)
def test_data_send_rejects_a_body_refusal_without_the_signal(status: int, code: str):
    """A body over the limit, one that does not decode, and one serve could not
    read for another reason send no retry signal, so each is a rejection."""
    capture = ContractCapture([(status, {"error": "refused", "error_code": code}, {})])
    exporter = _make_seq_exporter(capture)

    exporter._flush_batch([_item("trace", _make_trace())])

    assert len(capture.requests) == 1
    assert exporter.health().dropped_by_reason == {"rejected": 1}
    assert exporter._error_count == 0


def _trace_throttle(seconds: int) -> tuple[int, dict, dict]:
    return (
        429,
        {"error_code": "trace_rate_limit", "retryable": True, "retry_after": seconds},
        {"Retry-After": str(seconds)},
    )


def test_trace_throttle_retries_only_the_refused_upload():
    # Free replenishes a 512 KiB shortfall in 32 seconds, beyond the normal backoff cap.
    capture = SequenceCapture([200, _trace_throttle(32), 200])
    exporter = _make_seq_exporter(capture)
    waited = _stub_retry_wait(exporter)
    exporter._flush_batch([_item("trace", _make_trace()), _item("span", _make_span())])

    assert waited == [32]
    accepted, refused, retried = capture.requests
    assert accepted.url != refused.url
    assert (retried.url, retried.content) == (refused.url, refused.content)
    assert exporter._exported_count == 2
    assert exporter._error_count == exporter._dropped_count == 0


@pytest.mark.parametrize(("seconds", "attempts"), [(1, retry.MAX_ATTEMPTS), (32, 3), (1600, 1)])
def test_trace_throttle_stops_at_export_budget(seconds, attempts, caplog):
    capture = SequenceCapture([_trace_throttle(seconds)])
    exporter = _make_seq_exporter(capture)
    waited = _stub_retry_wait(exporter)
    # Two 32-second waits leave 26 seconds. A third would exceed the budget.
    with patch.object(exporter_http, "time", autospec=True) as clock:
        clock.monotonic.side_effect = lambda: 100.0 + sum(waited)
        exporter._flush_batch([_item("trace", _make_trace())])

    assert len(capture.requests) == attempts
    assert len(waited) == attempts - 1
    assert exporter._error_count == 1
    assert exporter._exported_count == exporter._dropped_count == 0
    assert "trace_rate_limit" in caplog.text


def test_data_send_does_not_retry_429_still_dropped():
    """A 429 is backpressure — recorded as dropped, once, not retried."""
    capture = SequenceCapture([429])
    exporter = _make_seq_exporter(capture)

    exporter._flush_batch([_item("trace", _make_trace())])

    assert len(capture.requests) == 1  # no retry
    assert exporter._dropped_count == 1
    assert exporter._error_count == 0


# ---------------------------------------------------------------------------
# The retryable-error contract on the export path
# ---------------------------------------------------------------------------


def test_data_send_honours_retryable_true_on_an_unexpected_status():
    """The body field is the primary signal: a status the client has no opinion
    about is still retried when the server says the write is worth re-sending."""
    capture = ContractCapture([_transient_answer(500), _OK_ANSWER])
    exporter = _make_seq_exporter(capture)

    exporter._flush_batch([_item("trace", _make_trace())])

    assert len(capture.requests) == 2
    assert exporter._error_count == 0
    assert exporter._exported_count > 0


@pytest.mark.parametrize(
    "body",
    [{"retryable": True}, {"error_code": "run_key_budget", "retryable": True}, {"error_code": "trace_rate_limit"}],
)
def test_data_send_requires_both_trace_throttle_signals_to_retry_429(body):
    capture = ContractCapture([(429, body, {"Retry-After": "1"})])
    exporter = _make_seq_exporter(capture)

    exporter._flush_batch([_item("trace", _make_trace())])

    assert len(capture.requests) == 1  # no retry
    assert exporter._dropped_count == 1
    assert exporter._error_count == 0


def test_data_send_ignores_retryable_false():
    capture = ContractCapture([(500, {"error": "boom", "retryable": False}, {}), _OK_ANSWER])
    exporter = _make_seq_exporter(capture)

    exporter._flush_batch([_item("trace", _make_trace())])

    assert len(capture.requests) == 1
    assert exporter._error_count == 1


def test_data_send_budget_spans_the_measured_window():
    """The budget has to cover the longest transient window we've measured, or
    it cannot ride through the worst case it exists for."""
    capture = ContractCapture([_transient_answer()])
    exporter = _make_seq_exporter(capture)
    waited = _stub_retry_wait(exporter)

    exporter._flush_batch([_item("trace", _make_trace())])

    assert sum(waited) >= 60.0, waited


def test_data_send_honours_retry_after_and_caps_it():
    capture = ContractCapture([_transient_answer(retry_after=5), _OK_ANSWER])
    exporter = _make_seq_exporter(capture)
    waited = _stub_retry_wait(exporter)
    exporter._flush_batch([_item("trace", _make_trace())])
    assert waited == [5.0]

    # A server (or a proxy) must not be able to park the exporter for an hour.
    capture = ContractCapture([_transient_answer(retry_after=3600), _OK_ANSWER])
    exporter = _make_seq_exporter(capture)
    waited = _stub_retry_wait(exporter)
    exporter._flush_batch([_item("trace", _make_trace())])
    assert waited == [retry.MAX_DELAY_SECONDS]


# serve's answer when its ingest byte budget is full
# (serve/internal/platform/ingestadmit, Budget.refuse): a retryable 503, never a
# 429, so the exporter waits and re-sends rather than dropping the record.
_INGEST_BUDGET_FULL = (
    503,
    {
        "error": (
            "the server is receiving more data than it can hold at once; send this again after retry_after seconds"
        ),
        "error_code": "temporarily_unavailable",
        "retryable": True,
        "retry_after": 2,
        "request_id": "req_test",
    },
    {"Retry-After": "2"},
)


def test_data_send_retries_a_full_ingest_budget_without_dropping():
    capture = ContractCapture([_INGEST_BUDGET_FULL, _INGEST_BUDGET_FULL, _OK_ANSWER])
    exporter = _make_seq_exporter(capture)
    waited = _stub_retry_wait(exporter)

    exporter._flush_batch([_item("trace", _make_trace())])

    assert len(capture.requests) == 3
    assert waited == [2.0, 2.0]
    assert exporter._dropped_count == 0
    assert exporter._error_count == 0
    assert exporter._exported_count > 0


def test_data_send_reads_retry_after_from_the_body_when_headers_are_stripped():
    answer = (503, {"error": "insert failed", "retryable": True, "retry_after": 5}, {})
    capture = ContractCapture([answer, _OK_ANSWER])
    exporter = _make_seq_exporter(capture)
    waited = _stub_retry_wait(exporter)

    exporter._flush_batch([_item("trace", _make_trace())])

    assert waited == [5.0]


def test_data_send_backoff_is_interruptible_by_shutdown():
    """The backoff runs on the exporter's own threads, so a shutdown must cut it
    short instead of holding the process open for the length of the budget."""
    capture = ContractCapture([_transient_answer()])
    config = _make_config()
    exporter = BatchExporter(config, transport=httpx.MockTransport(capture.handler))
    exporter._shutdown.set()

    started = time.monotonic()
    exporter._flush_batch([_item("trace", _make_trace())])
    elapsed = time.monotonic() - started

    assert elapsed < 1.0, elapsed
    assert len(capture.requests) == 1  # abandoned rather than backed off
    assert exporter._error_count == 1


def test_exhausted_budget_names_the_count_and_the_window(caplog):
    capture = ContractCapture([_transient_answer()])
    exporter = _make_seq_exporter(capture)

    with caplog.at_level(logging.ERROR, logger="cmpnd.exporter"):
        exporter._flush_batch([_item("trace", _make_trace())])

    assert f"{retry.MAX_ATTEMPTS} transient responses over" in caplog.text
    assert "503=" in caplog.text


def test_a_survived_blip_is_logged(caplog):
    """A run that rode through blips must not look like one that never hit any."""
    capture = ContractCapture([_transient_answer(), _transient_answer(), _OK_ANSWER])
    exporter = _make_seq_exporter(capture)

    with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
        exporter._flush_batch([_item("trace", _make_trace())])

    assert "2 transient responses" in caplog.text
    assert exporter._error_count == 0


def _first_attempt_of_each_path_is_transient(requests: list[str]):
    """A handler whose first request to each path answers 503 and every later one 200,
    as an outage that ends while several requests wait to retry."""
    seen: set[str] = set()

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request.url.path)
        if request.url.path not in seen:
            seen.add(request.url.path)
            return httpx.Response(503, json={"error": "failing over", "retryable": True})
        return httpx.Response(200, json={"status": "ok"})

    return handler


def _rode_through_lines(caplog) -> list[str]:
    return [record.getMessage() for record in caplog.records if "rode through" in record.getMessage()]


def test_sends_that_recover_together_log_one_line(caplog):
    """An outage that ends with many requests waiting to retry logged a line for each.
    One line now says what the batch's sends rode through."""
    requests: list[str] = []
    exporter = BatchExporter(
        _make_config(), transport=httpx.MockTransport(_first_attempt_of_each_path_is_transient(requests))
    )
    _stub_retry_wait(exporter)
    batch = [_item("span", _make_span(trace_id=uuid4())) for _ in range(6)]

    with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
        exporter._flush_batch(batch)

    assert len(requests) == 12
    (line,) = _rode_through_lines(caplog)
    assert "6 requests rode through 6 transient responses" in line
    assert "503=6" in line
    assert "POST /api/v1/traces/{id}/spans" in line
    assert exporter._error_count == 0


def test_a_lanes_turn_logs_its_recoveries_once(caplog):
    requests: list[str] = []
    exporter = BatchExporter(
        _make_config(), transport=httpx.MockTransport(_first_attempt_of_each_path_is_transient(requests))
    )
    _stub_retry_wait(exporter)
    exporter.start()
    try:
        with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
            for _ in range(4):
                exporter.export_span(_make_span(trace_id=uuid4()))
            assert exporter.flush(timeout=10)
    finally:
        exporter.shutdown(timeout=1)

    (line,) = _rode_through_lines(caplog)
    assert "4 requests rode through 4 transient responses" in line


def test_a_recovered_multi_trace_upload_names_the_traces_route(caplog):
    requests: list[str] = []
    exporter = BatchExporter(
        _make_config(), transport=httpx.MockTransport(_first_attempt_of_each_path_is_transient(requests))
    )
    _stub_retry_wait(exporter)
    batch = [_item("trace", _make_trace()) for _ in range(2)]

    with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
        exporter._flush_batch(batch)

    assert requests == ["/api/v1/traces", "/api/v1/traces"]
    (line,) = _rode_through_lines(caplog)
    assert line.endswith("to POST /api/v1/traces")


def test_a_recovery_line_spans_the_outage_not_the_wait_to_report_it():
    from cmpnd_ingest import retry

    tally = retry.TransientTally()
    tally.record("503", at=100.0)
    tally.record("503", at=101.0)
    recoveries = retry.Recoveries()
    recoveries.add(tally, retry.snapshot(retry.TransientTally()), "POST", "/api/v1/traces/t-1/spans", at=103.0)

    assert recoveries.describe() == (
        "1 request rode through 2 transient responses over 3.0s (503=2) to POST /api/v1/traces/{id}/spans"
    )


def test_a_busy_lane_reports_a_recovery_while_other_batches_send(caplog, monkeypatch):
    """A lane whose batches never all settle at once would hold its recoveries until it
    went idle. A batch that finishes reports those older than the reporting interval."""
    monkeypatch.setattr(exporter_http, "_RECOVERY_LOG_SECONDS", 0.0)

    async def run() -> list[str]:
        held, release = asyncio.Event(), asyncio.Event()
        transient_sent: set[str] = set()

        held_trace = uuid4()

        async def handler(request: httpx.Request) -> httpx.Response:
            if str(held_trace) in request.url.path:
                held.set()
                await release.wait()
            elif request.url.path not in transient_sent:
                transient_sent.add(request.url.path)
                return httpx.Response(503, json={"error": "failing over", "retryable": True})
            return httpx.Response(200, json={"status": "ok"})

        # One record a batch, so the second span starts a batch beside the held one.
        config = dataclasses.replace(_make_config(), batch_size=1)
        exporter = BatchExporter(config, transport=httpx.MockTransport(handler))
        _stub_retry_wait(exporter)
        exporter.export_span(_make_span(held_trace))
        turn = asyncio.create_task(exporter._turn(asyncio.Semaphore(10)))
        await held.wait()
        exporter.export_span(_make_span())
        exporter._wake_task()
        for _ in range(100):
            if _rode_through_lines(caplog):
                break
            await asyncio.sleep(0.01)
        reported = _rode_through_lines(caplog)
        release.set()
        await asyncio.wait_for(turn, 5.0)
        return reported

    with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
        reported = asyncio.run(run())
    assert len(reported) == 1, "a recovery waited for the lane's other batch"


def test_failure_summary_reports_status_distribution_and_a_sample_body():
    capture = ContractCapture([_transient_answer(), (500, {"error": "no such column"}, {})])
    exporter = _make_seq_exporter(capture)

    exporter._flush_batch([_item("trace", _make_trace())])

    summary = exporter.failure_summary()
    assert "503=1" in summary
    assert "500=1" in summary
    assert "no such column" in summary


def test_failure_summary_is_quiet_when_nothing_failed():
    capture = ContractCapture([_OK_ANSWER])
    exporter = _make_seq_exporter(capture)

    exporter._flush_batch([_item("trace", _make_trace())])

    assert "no non-2xx" in exporter.failure_summary()


@pytest.mark.parametrize(
    "kind,count",
    [("trace", 1), ("trace", 2), ("trace_start", 1), ("span", 2), ("trace_finalize", 1)],
)
def test_trace_rejection_logs_server_guidance_and_delivery_loss(kind, count, caplog):
    body = {
        "error": "schema_version must be 1",
        "error_code": "trace_submission_contract",
        "field": "schema_version",
        "upgrade": "Upgrade with uv add cmpnd --upgrade",
        "retryable": False,
        "unrelated": "private response detail",
    }
    capture = ContractCapture([(422, body, {})])
    exporter = _make_seq_exporter(capture)
    tid = uuid4()
    batch = []
    for _ in range(count):
        data = _make_span(trace_id=tid) if kind == "span" else _make_trace()
        batch.append(_item(kind, data))
    try:
        with caplog.at_level(logging.ERROR, logger="cmpnd.exporter"):
            exporter._flush_batch(batch)
        assert len(capture.requests) == 1
        assert exporter._error_count == 0
        assert exporter.health().dropped_by_reason == {"rejected": count}
        assert exporter._exported_count == 0
        assert "422" in caplog.text
        assert "schema_version must be 1" in caplog.text
        assert "trace_submission_contract" in caplog.text
        assert "Upgrade with uv add cmpnd --upgrade" in caplog.text
        assert f"dropped {count} record" in caplog.text
        assert "without a resend" in caplog.text
        assert "private response detail" not in caplog.text
    finally:
        exporter.shutdown()


@pytest.mark.parametrize(
    "body", [[], {"error": {"secret": "private response detail"}}, {"error": "bad\nforged log\r\x1b[31m" + "x" * 5000}]
)
def test_trace_rejection_handles_unexpected_or_long_error_bodies(body, caplog):
    requests = []

    def handle(request):
        requests.append(request)
        return httpx.Response(400, json=body)

    exporter = BatchExporter(_make_config(), transport=httpx.MockTransport(handle))
    try:
        with caplog.at_level(logging.ERROR, logger="cmpnd.exporter"):
            exporter._flush_batch([_item("trace", _make_trace())])
        messages = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]
        assert len(requests) == 1
        assert len(messages) == 1
        assert "400" in messages[0]
        assert "dropped 1 record" in messages[0]
        assert len(messages[0]) < 2000
        assert "private response detail" not in messages[0]
        assert "\nforged log" not in messages[0]
        assert "\x1b" not in messages[0]
    finally:
        exporter.shutdown()


def test_trace_rejection_handles_non_json_response(caplog):
    exporter = BatchExporter(
        _make_config(),
        transport=httpx.MockTransport(lambda _: httpx.Response(413, text="<html>private response detail</html>")),
    )
    try:
        with caplog.at_level(logging.ERROR, logger="cmpnd.exporter"):
            exporter._flush_batch([_item("trace", _make_trace())])
        assert "413" in caplog.text
        assert "dropped 1 record" in caplog.text
        assert "private response detail" not in caplog.text
    finally:
        exporter.shutdown()


def test_retry_exhaustion_logs_last_server_message(caplog):
    capture = ContractCapture([(503, {"error": "database temporarily unavailable", "retryable": True}, {})])
    exporter = _make_seq_exporter(capture)
    try:
        with caplog.at_level(logging.ERROR, logger="cmpnd.exporter"):
            exporter._flush_batch([_item("trace", _make_trace())])
        assert len(capture.requests) == retry.MAX_ATTEMPTS
        assert "database temporarily unavailable" in caplog.text
        assert "transient responses over" in caplog.text
        assert "count=1" in caplog.text
    finally:
        exporter.shutdown()


def test_rejected_full_trace_logs_embedded_span_loss(caplog):
    capture = ContractCapture([(422, {"error": "invalid span", "retryable": False}, {})])
    exporter = _make_seq_exporter(capture)
    tid = uuid4()
    payload = completed_trace_body(_make_trace(tid, [_make_span(tid), _make_span(tid)]))
    try:
        with caplog.at_level(logging.ERROR, logger="cmpnd.exporter"):
            send_now(exporter, "_send_traces", [payload], [1])
        assert "dropped 3 records (1 trace, 2 spans)" in caplog.text
        assert exporter.health().dropped_by_type == {"trace": 1, "span": 2}
        assert exporter._exported_count == 0
        assert len(capture.requests) == 1
    finally:
        exporter.shutdown()


def test_a_blocking_send_on_a_retired_client_moves_and_ends(monkeypatch):
    """A blocking send holds the client it started with. When another thread has
    already retired that client for a newer ingest address, the send's move repoints
    the client it holds, so the retry reaches the new address instead of asking the
    old one forever."""
    old = endpoints.Addresses(app="http://moving.test", api="http://moving.test", ingest="http://old-ingest.test")
    new = endpoints.Addresses(app="http://moving.test", api="http://moving.test", ingest="http://new-ingest.test")
    monkeypatch.setattr(endpoints, "_discover", lambda app, api_key: old)
    Endpoints("http://moving.test", "k").addresses()
    sent: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.host)
        if request.url.host == "old-ingest.test":
            return httpx.Response(404, json={"error": "no route", "error_code": "route_not_found"})
        return httpx.Response(200, json={"status": "ok"})

    exporter = BatchExporter(
        Config(api_key="k", endpoint="http://moving.test", flush_interval_seconds=0.05),
        transport=httpx.MockTransport(handler),
    )
    try:
        held = exporter._sync_http_client()
        monkeypatch.setattr(endpoints, "_discover", lambda app, api_key: new)
        Endpoints("http://moving.test", "k").refresh()
        assert exporter._sync_http_client() is not held  # another caller retired it
        response = exporter._send_json_retrying(held, "PUT", "/api/v1/programs/by-name/p", {})
    finally:
        exporter.shutdown()
    assert response.status_code == 200
    assert sent == ["old-ingest.test", "new-ingest.test"]


def test_a_send_on_an_address_that_keeps_moving_ends_on_its_budget(monkeypatch):
    """An address that keeps moving cannot hold a send in free retries: the first move
    is free, every later one spends the budget, and the send ends once it is spent."""
    hops = iter(range(10_000))

    def discover(app: str, api_key: str | None) -> endpoints.Addresses:
        ingest = f"http://ingest-{next(hops)}.test"
        return endpoints.Addresses(app="http://moving.test", api="http://moving.test", ingest=ingest)

    monkeypatch.setattr(endpoints, "_discover", discover)
    Endpoints("http://moving.test", "k").addresses()

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"error": "no route", "error_code": "route_not_found"})

    exporter = BatchExporter(
        Config(api_key="k", endpoint="http://moving.test", flush_interval_seconds=0.05),
        transport=httpx.MockTransport(handler),
    )
    waited = _stub_retry_wait(exporter)
    try:
        with pytest.raises(exporter_http.ExportRetriesExhausted):
            exporter._send_json_retrying(exporter._sync_http_client(), "PUT", "/api/v1/programs/by-name/p", {})
    finally:
        exporter.shutdown()
    assert waited  # every move after the first waited on the budget


def test_a_missing_route_the_platform_cannot_explain_yet_is_retried(monkeypatch):
    """Ingest moved while the platform's addresses route is briefly unreachable: the old
    address answers that the route is missing and no new address is known yet. The send
    keeps the batch on its budget, and moves once the platform answers again."""
    old = endpoints.Addresses(app="http://moving.test", api="http://moving.test", ingest="http://old-ingest.test")
    new = endpoints.Addresses(app="http://moving.test", api="http://moving.test", ingest="http://new-ingest.test")
    monkeypatch.setattr(endpoints, "_discover", lambda app, api_key: old)
    Endpoints("http://moving.test", "k").addresses()
    answers = iter([None, None, new])

    def discover(app: str, api_key: str | None) -> endpoints.Addresses:
        answer = next(answers)
        if answer is None:
            raise endpoints.PlatformAddressesUnavailable("down")
        return answer

    monkeypatch.setattr(endpoints, "_discover", discover)
    sent: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.host)
        if request.url.host == "old-ingest.test":
            return httpx.Response(404, json={"error": "no route", "error_code": "route_not_found"})
        return httpx.Response(200, json={"status": "ok"})

    exporter = BatchExporter(
        Config(api_key="k", endpoint="http://moving.test", flush_interval_seconds=0.05),
        transport=httpx.MockTransport(handler),
    )
    _stub_retry_wait(exporter)
    try:
        response = exporter._send_json_retrying(exporter._sync_http_client(), "PUT", "/api/v1/programs/by-name/p", {})
    finally:
        exporter.shutdown()
    assert response.status_code == 200
    assert sent == ["old-ingest.test", "old-ingest.test", "old-ingest.test", "new-ingest.test"]
