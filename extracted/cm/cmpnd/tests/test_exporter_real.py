"""Tests for the batch exporter using real objects and httpx.MockTransport.

No MagicMock on internal SDK objects — tests exercise the full pipeline:
the lifecycle makes real trace records → exporter serializes → HTTP request sent.
"""

from __future__ import annotations

import threading
from collections.abc import Sequence
from typing import Any
from uuid import UUID, uuid4

import httpx

from cmpnd.configuration import Config
from cmpnd.exporter import BatchExporter
from cmpnd.models import SpanType
from cmpnd.trace_lifecycle import OpenSpan, TraceDraft
from cmpnd_ingest import sender as process_sender
from cmpnd_ingest.trace_records import CompletedTrace
from tests._exporter_helpers import decode_body, decode_records
from tests._lifecycle import lone_span, start_of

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
        """Parse all request bodies as JSON."""
        return [decode_body(r) for r in self.requests]

    def requests_to(self, path: str) -> list[httpx.Request]:
        """Filter requests by URL path."""
        return [r for r in self.requests if r.url.path == path]

    def payloads_to(self, path: str) -> list[dict]:
        """Parse request bodies for a specific path, each trace of a ``/traces/batch`` list on its own."""
        return [record for r in self.requests_to(path) for record in decode_records(r)]


def _make_config(**overrides) -> Config:
    defaults = dict(api_key="test-key", endpoint="http://test-backend")
    defaults.update(overrides)
    return Config(**defaults)


def _make_exporter(capture: RequestCapture, **config_overrides) -> BatchExporter:
    """Create a BatchExporter with a MockTransport client injected."""
    config = _make_config(**config_overrides)
    exporter = BatchExporter(config, transport=httpx.MockTransport(capture.handler))
    return exporter


def _make_trace(trace_id: UUID | None = None, spans: Sequence[OpenSpan] = (), **fields: Any) -> CompletedTrace:
    draft = TraceDraft(module_class="TestProgram", signature_name="question -> answer", **fields)
    if trace_id is not None:
        draft.trace_id = trace_id
    return draft.start().end([span.close() for span in spans])


def _make_span(trace_id: UUID | None = None, name: str = "predict", span_type: SpanType = SpanType.PREDICT) -> OpenSpan:
    return lone_span(
        name, span_type, trace_id=trace_id or uuid4(), prompt_tokens=80, completion_tokens=20, total_tokens=100
    )


# ---------------------------------------------------------------------------
# Tests: Single trace export
# ---------------------------------------------------------------------------


class TestSingleTraceExport:
    """Test exporting a single trace with real objects."""

    def test_single_trace_posts_to_traces_endpoint(self):
        capture = RequestCapture()
        exporter = _make_exporter(capture)
        trace = _make_trace()

        exporter.export_trace(trace)
        exporter._flush_batch(exporter._peek_pending())

        assert len(capture.requests_to("/api/v1/traces")) == 1

    def test_single_trace_payload_contains_real_fields(self):
        capture = RequestCapture()
        exporter = _make_exporter(capture)
        trace = _make_trace()

        exporter.export_trace(trace)
        exporter._flush_batch(exporter._peek_pending())

        payload = capture.payloads_to("/api/v1/traces")[0]
        assert payload["metadata_facts"][0]["labels"]["set"]["dspy.module_class"] == "TestProgram"
        assert "module_class" not in payload
        assert payload["started_fact"]["signature_name"] == "question -> answer"
        assert "program_signature_hash" not in payload
        assert payload["completion_fact"]["status"] == "ok"
        assert payload["trace_id"] is not None

    def test_trace_with_batch_spans_includes_serialized_spans(self):
        capture = RequestCapture()
        exporter = _make_exporter(capture)
        tid = uuid4()
        span = _make_span(trace_id=tid, name="lm_call", span_type=SpanType.LM_CALL)
        trace = _make_trace(trace_id=tid, spans=[span])

        exporter.export_trace(trace)
        exporter._flush_batch(exporter._peek_pending())

        payload = capture.payloads_to("/api/v1/traces")[0]
        assert len(payload["spans"]) >= 1
        assert payload["spans"][0]["name"] == "lm_call"
        assert payload["spans"][0]["span_type"] == "lm_call"

    def test_api_key_sent_in_header(self):
        capture = RequestCapture()
        exporter = _make_exporter(capture, api_key="ct_secret123")
        trace = _make_trace()

        exporter.export_trace(trace)
        exporter._flush_batch(exporter._peek_pending())

        req = capture.requests[0]
        assert req.headers["x-api-key"] == "ct_secret123"


# ---------------------------------------------------------------------------
# Tests: Batch trace export
# ---------------------------------------------------------------------------


class TestBatchTraceExport:
    """Test exporting multiple traces shares one request."""

    def test_multiple_traces_share_one_request(self):
        capture = RequestCapture()
        exporter = _make_exporter(capture)

        exporter.export_trace(_make_trace())
        exporter.export_trace(_make_trace())
        exporter._flush_batch(exporter._peek_pending())

        assert len(capture.requests_to("/api/v1/traces/batch")) == 1
        assert len(capture.payloads_to("/api/v1/traces/batch")) == 2


# ---------------------------------------------------------------------------
# Tests: Streaming path (trace_start → spans → trace_finalize)
# ---------------------------------------------------------------------------


class TestStreamingExport:
    """Test the streaming export path with real objects."""

    def test_trace_start_posts_to_start_endpoint(self):
        capture = RequestCapture()
        exporter = _make_exporter(capture)
        trace = _make_trace()
        tid = str(trace.trace_id)

        exporter.export_trace_start(start_of(trace))
        exporter._flush_batch(exporter._peek_pending())

        assert len(capture.requests_to(f"/api/v1/traces/{tid}/start")) == 1
        payload = capture.payloads_to(f"/api/v1/traces/{tid}/start")[0]
        assert "program_signature_hash" not in payload
        assert payload["metadata_facts"][0]["labels"]["set"]["dspy.module_class"] == "TestProgram"
        assert "module_class" not in payload

    def test_spans_post_to_spans_endpoint(self):
        capture = RequestCapture()
        exporter = _make_exporter(capture)
        tid = uuid4()
        span1 = _make_span(trace_id=tid, name="predict")
        span2 = _make_span(trace_id=tid, name="lm_call", span_type=SpanType.LM_CALL)

        exporter.export_span(span1.close())
        exporter.export_span(span2.close())
        exporter._flush_batch(exporter._peek_pending())

        reqs = capture.requests_to(f"/api/v1/traces/{tid}/spans")
        assert len(reqs) == 1
        payload = capture.payloads_to(f"/api/v1/traces/{tid}/spans")[0]
        assert len(payload["spans"]) == 2

    def test_trace_finalize_posts_to_finalize_endpoint(self):
        capture = RequestCapture()
        exporter = _make_exporter(capture)
        trace = _make_trace()
        tid = str(trace.trace_id)

        exporter.export_trace_finalize(trace)
        exporter._flush_batch(exporter._peek_pending())

        assert len(capture.requests_to(f"/api/v1/traces/{tid}/finalize")) == 1
        payload = capture.payloads_to(f"/api/v1/traces/{tid}/finalize")[0]
        assert "total_tokens" not in payload
        assert payload["completion_fact"]["status"] == "ok"

    def test_full_streaming_lifecycle(self):
        """Start → spans → finalize all in one batch."""
        capture = RequestCapture()
        exporter = _make_exporter(capture)
        tid = uuid4()
        trace = _make_trace(trace_id=tid)
        span = _make_span(trace_id=tid)

        exporter.export_trace_start(start_of(trace))
        exporter.export_span(span.close())
        exporter.export_trace_finalize(trace)
        exporter._flush_batch(exporter._peek_pending())

        assert len(capture.requests_to(f"/api/v1/traces/{tid}/start")) == 1
        assert len(capture.requests_to(f"/api/v1/traces/{tid}/spans")) == 1
        assert len(capture.requests_to(f"/api/v1/traces/{tid}/finalize")) == 1


# ---------------------------------------------------------------------------
# Tests: Error handling
# ---------------------------------------------------------------------------


class TestErrorHandling:
    """Test exporter error handling with real transport responses."""

    def test_429_increments_dropped_count(self):
        capture = RequestCapture(status_code=429)
        exporter = _make_exporter(capture)
        trace = _make_trace()

        exporter.export_trace(trace)
        exporter._flush_batch(exporter._peek_pending())

        assert exporter._dropped_count == 1
        assert exporter._error_count == 0

    def test_500_increments_error_count(self):
        capture = RequestCapture(status_code=500)
        exporter = _make_exporter(capture)
        trace = _make_trace()

        exporter.export_trace(trace)
        exporter._flush_batch(exporter._peek_pending())

        assert exporter._error_count == 1
        assert exporter._dropped_count == 0

    def test_queue_overflow_drops_items(self):
        capture = RequestCapture()
        exporter = _make_exporter(capture, max_queue_size=2)

        # Fill beyond capacity
        for _ in range(5):
            exporter.export_trace(_make_trace())

        assert exporter._dropped_count == 3

    def test_exported_count_tracks_successful_exports(self):
        capture = RequestCapture()
        exporter = _make_exporter(capture)
        trace = _make_trace()

        exporter.export_trace(trace)
        exporter._flush_batch(exporter._peek_pending())

        assert exporter._exported_count >= 1


# ---------------------------------------------------------------------------
# Tests: Span buffering (spans arrive before their trace)
# ---------------------------------------------------------------------------


class TestSpanRouting:
    """A span takes one route to the server, decided by the flush it lands in."""

    def test_span_flushed_before_its_trace_is_not_sent_again_with_it(self):
        """The spans route already delivered it, so the trace that follows carries
        only the spans of its own body."""
        capture = RequestCapture()
        exporter = _make_exporter(capture)
        tid = uuid4()

        exporter.export_span(_make_span(trace_id=tid).close())
        exporter._flush_batch(exporter._drain_pending())
        assert len(capture.payloads_to(f"/api/v1/traces/{tid}/spans")) == 1

        exporter.export_trace(_make_trace(trace_id=tid))
        exporter._flush_batch(exporter._drain_pending())

        trace_payloads = capture.payloads_to("/api/v1/traces")
        assert len(trace_payloads) == 1
        assert trace_payloads[0]["spans"] == []

    def test_span_flushed_with_its_trace_rides_the_trace_body(self):
        capture = RequestCapture()
        exporter = _make_exporter(capture)
        tid = uuid4()

        exporter.export_span(_make_span(trace_id=tid).close())
        exporter.export_trace(_make_trace(trace_id=tid))
        exporter._flush_batch(exporter._drain_pending())

        assert capture.payloads_to(f"/api/v1/traces/{tid}/spans") == []
        trace_payloads = capture.payloads_to("/api/v1/traces")
        assert len(trace_payloads) == 1
        assert len(trace_payloads[0]["spans"]) == 1


# ---------------------------------------------------------------------------
# Tests: Background thread lifecycle
# ---------------------------------------------------------------------------


class TestBackgroundThread:
    """Test the exporter's background thread with real transport."""

    def test_start_and_shutdown(self):
        capture = RequestCapture()
        config = _make_config()
        transport = httpx.MockTransport(capture.handler)
        exporter = BatchExporter(config, transport=transport)
        exporter.start()

        exporter.export_trace(_make_trace())
        exporter.shutdown(timeout=5.0)

        # The lane sent its record and left the process's sender.
        assert len(capture.requests) == 1
        assert exporter not in process_sender.current()._lanes

    def test_background_thread_flushes_on_shutdown(self):
        """The background thread should flush pending items on shutdown.

        This requires the exporter to accept a transport so the background
        thread uses the mock transport instead of creating a real HTTP client.
        """
        capture = RequestCapture()
        config = _make_config()
        transport = httpx.MockTransport(capture.handler)
        exporter = BatchExporter(config, transport=transport)
        exporter.start()

        exporter.export_trace(_make_trace())
        exporter.shutdown(timeout=5.0)

        # The trace should have been flushed during shutdown
        assert len(capture.requests) > 0


# ---------------------------------------------------------------------------
# Tests: Real serialization
# ---------------------------------------------------------------------------


class TestRealSerialization:
    """Verify that real trace records serialize correctly through the exporter."""

    def test_span_with_inputs_outputs_serializes(self):
        capture = RequestCapture()
        exporter = _make_exporter(capture)
        tid = uuid4()

        span = _make_span(trace_id=tid)
        span.set_inputs({"question": "What is DSPy?"})
        span.set_outputs({"answer": "A framework for programming LMs"})

        exporter.export_span(span.close())
        exporter._flush_batch(exporter._peek_pending())

        payload = capture.payloads_to(f"/api/v1/traces/{tid}/spans")[0]
        exported_span = payload["spans"][0]
        assert exported_span["inputs"]["question"] == "What is DSPy?"
        assert exported_span["outputs"]["answer"] == "A framework for programming LMs"

    def test_span_with_error_serializes(self):
        capture = RequestCapture()
        exporter = _make_exporter(capture)
        tid = uuid4()

        span = _make_span(trace_id=tid)
        span.set_error(ValueError("bad input"))

        exporter.export_span(span.close())
        exporter._flush_batch(exporter._peek_pending())

        payload = capture.payloads_to(f"/api/v1/traces/{tid}/spans")[0]
        exported_span = payload["spans"][0]
        assert exported_span["status"] == "error"
        assert exported_span["error_message"] == "bad input"
        assert exported_span["error_type"] == "ValueError"

    def test_trace_tags_and_metadata_travel_as_labels(self):
        capture = RequestCapture()
        exporter = _make_exporter(capture)
        trace = _make_trace(tags={"env": "test", "version": "0.0.1"}, metadata={"run_id": "abc"})

        exporter.export_trace(trace)
        exporter._flush_batch(exporter._peek_pending())

        payload = capture.payloads_to("/api/v1/traces")[0]
        labels = payload["metadata_facts"][0]["labels"]["set"]
        assert {key: labels[key] for key in ("env", "version", "run_id")} == {
            "env": "test",
            "version": "0.0.1",
            "run_id": "abc",
        }
        assert "tags" not in payload
        assert "metadata" not in payload
