"""Repro tests for two bugs found during ReActV2 investigation.

Bug 1: Exporter._export_loop doesn't drain the queue on shutdown.
        After `_shutdown` is set the while-loop exits and only items already
        in the local `batch` list are flushed — items still in `self._queue`
        are silently dropped.

Bug 2: on_tool_end never adds tool spans to _trace_spans, so tool spans are
        missing from batch (non-streaming) trace payloads.
"""

import threading
import time
from unittest import mock

import httpx
import pytest

from cmpnd.configuration import Config, configure
from cmpnd.context import clear_context
from cmpnd.exporter import BatchExporter
from cmpnd.models import SpanType
from tests._exporter_helpers import decode_body
from tests._lifecycle import completed_trace

pytest.importorskip("dspy")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class RequestCapture:
    def __init__(self):
        self.requests: list[httpx.Request] = []
        self._lock = threading.Lock()

    def handler(self, request: httpx.Request) -> httpx.Response:
        with self._lock:
            self.requests.append(request)
        return httpx.Response(200, json={"status": "ok"})

    def payloads_to(self, path: str) -> list[dict]:
        return [decode_body(r) for r in self.requests if r.url.path == path]


# ---------------------------------------------------------------------------
# Bug 1: exporter drops queued items on shutdown
# ---------------------------------------------------------------------------


class TestExporterQueueDrainOnShutdown:
    """The export loop must drain self._queue before exiting, not just
    flush the local `batch` list."""

    def test_items_queued_right_before_shutdown_are_exported(self):
        """Simulates the ReActV2 scenario: items are enqueued then the
        process exits almost immediately.  All items must be sent."""
        capture = RequestCapture()
        config = Config(
            api_key="test",
            endpoint="http://localhost:9999",
            flush_interval_seconds=60.0,  # very long — no timer flush
            batch_size=1000,  # very large — no size flush
        )
        exporter = BatchExporter(config, transport=httpx.MockTransport(capture.handler))
        exporter.start()

        # Let the background thread enter its loop
        time.sleep(0.15)

        # Two records on different endpoints, and two traces: a start coalesces
        # into a full trace queued in the same flush, so one trace could not show
        # that both records survived the drain.
        trace = completed_trace((), module_class="Test")
        streaming = completed_trace((), module_class="Test", streaming=True)
        exporter.export_trace(trace)
        exporter.export_trace_finalize(streaming)

        # Shutdown immediately — this is the race the real script hits
        exporter.shutdown(timeout=5.0)

        traces = capture.payloads_to("/api/v1/traces")
        finalizes = capture.payloads_to(f"/api/v1/traces/{streaming.trace_id}/finalize")

        assert len(traces) == 1, f"trace was not exported (got {len(traces)})"
        assert len(finalizes) == 1, f"trace_finalize was not exported (got {len(finalizes)})"


# ---------------------------------------------------------------------------
# Bug 2: tool spans missing from batch traces
# ---------------------------------------------------------------------------


class TestToolSpansInBatchTrace:
    """on_tool_end must add tool spans to _trace_spans so they appear in the
    batch trace payload (trace.spans)."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_tool_span_included_in_batch_trace(self):
        """A tool called inside a batch (non-streaming) root module must
        appear in the exported trace's spans."""
        import dspy

        from cmpnd.callback import CmpndCallback

        exported_traces = []

        class MockExporter:
            def export_trace_start(self, trace):
                # CMP-257: every root trace now emits an in_progress start,
                # including this batch (ReAct) trace.
                pass

            def export_trace(self, trace):
                exported_traces.append(trace)

            def export_span(self, span):
                pass

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        # -- root module start (Predict, batch path) --
        mock_predict = mock.MagicMock(spec=dspy.Predict)
        mock_predict.__class__.__name__ = "Predict"
        mock_predict.signature = None
        mock_predict.demos = None

        with mock.patch("cmpnd.exporter.get_exporter", return_value=MockExporter()):
            callback.on_module_start(
                call_id="root",
                instance=mock_predict,
                inputs={"question": "test?"},
            )

            # -- tool call inside the root module --
            mock_tool = mock.MagicMock()
            mock_tool.name = "get_weather"
            mock_tool.desc = "Get the weather"

            callback.on_tool_start(
                call_id="tool_1",
                instance=mock_tool,
                inputs={"kwargs": {"city": "Berlin"}},
            )
            callback.on_tool_end(
                call_id="tool_1",
                outputs="Sunny",
            )

            # -- root module end --
            mock_output = mock.MagicMock(spec=dspy.Prediction)
            mock_output.toDict.return_value = {"answer": "It's sunny"}

            callback.on_module_end(
                call_id="root",
                outputs=mock_output,
            )

        assert len(exported_traces) == 1
        trace = exported_traces[0]
        span_types = [s.span_type for s in trace.spans]

        assert SpanType.TOOL in span_types, f"Tool span missing from batch trace. Got types: {span_types}"
