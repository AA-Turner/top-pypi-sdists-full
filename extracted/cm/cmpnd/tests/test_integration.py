"""Integration tests for the cmpnd SDK with DSPy.

These tests require DSPy to be installed and verify end-to-end functionality.
"""

import gzip
import json
from unittest import mock

import httpx
import pytest

# Skip all tests if dspy is not installed
dspy = pytest.importorskip("dspy")

from cmpnd import auto_instrument, configure, shutdown_exporter  # noqa: E402
from cmpnd.callback import CmpndCallback  # noqa: E402
from cmpnd.context import clear_context  # noqa: E402
from cmpnd.models import SpanType  # noqa: E402


class TestAutoInstrument:
    """Tests for auto_instrument function."""

    def teardown_method(self):
        """Clean up after each test."""
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        shutdown_exporter()
        # Reset dspy callbacks
        dspy.configure(callbacks=[])

    def test_auto_instrument_registers_callback(self):
        """Test auto_instrument registers callback with dspy."""
        configure(api_key="test_key")
        callback = auto_instrument()

        assert isinstance(callback, CmpndCallback)

        # Check callback is registered
        callbacks = dspy.settings.get("callbacks", [])
        assert any(isinstance(cb, CmpndCallback) for cb in callbacks)

    def test_auto_instrument_requires_configure(self):
        """Test auto_instrument raises if not configured."""
        with pytest.raises(RuntimeError, match="not configured"):
            auto_instrument()

    def test_auto_instrument_avoids_duplicates(self):
        """Test auto_instrument doesn't register duplicate callbacks."""
        configure(api_key="test_key")
        auto_instrument()
        auto_instrument()
        auto_instrument()

        callbacks = dspy.settings.get("callbacks", [])
        cmpnd_callbacks = [cb for cb in callbacks if isinstance(cb, CmpndCallback)]
        assert len(cmpnd_callbacks) == 1


class TestEndToEndTracing:
    """End-to-end tests for tracing DSPy programs."""

    def teardown_method(self):
        """Clean up after each test."""
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        shutdown_exporter()
        dspy.configure(callbacks=[])

    def test_trace_predict_module(self):
        """Test tracing a simple Predict module."""
        exported_traces = []
        exported_spans = []

        class MockExporter:
            def export_trace_start(self, trace):
                pass

            def export_trace_finalize(self, trace):
                exported_traces.append(trace)

            def export_span(self, span):
                exported_spans.append(span)

            def export_trace(self, trace):
                exported_traces.append(trace)

        configure(api_key="test_key")

        with mock.patch("cmpnd.exporter.get_exporter", return_value=MockExporter()):
            with mock.patch("cmpnd.exporter.ensure_exporter_started"):
                callback = CmpndCallback()
                dspy.configure(callbacks=[callback])

                # Create a mock LM that returns a fixed response
                mock_lm = mock.MagicMock()
                mock_lm.return_value = {
                    "choices": [{"message": {"content": "Paris is the capital of France."}}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
                }

                # Simulate module call by directly invoking callbacks
                predict_instance = mock.MagicMock(spec=dspy.Predict)
                predict_instance.__class__.__name__ = "Predict"
                predict_instance.signature = None
                predict_instance.demos = None

                # Start module
                callback.on_module_start(
                    call_id="predict_1",
                    instance=predict_instance,
                    inputs={"kwargs": {"question": "What is the capital of France?"}},
                )

                # End module with output
                mock_output = mock.MagicMock(spec=dspy.Prediction)
                mock_output.toDict.return_value = {"answer": "Paris"}

                callback.on_module_end(
                    call_id="predict_1",
                    outputs=mock_output,
                )

        # Verify trace was created (batch path for Predict)
        assert len(exported_traces) == 1
        trace = exported_traces[0]
        assert trace.completion.status == "ok"

        # Batch path: spans are NOT individually exported, they're attached to the trace
        assert len(exported_spans) == 0
        assert len(trace.spans) == 1
        span = trace.spans[0]
        assert span.span_type == SpanType.PREDICT
        assert span.outcome == "ok"

    def test_trace_nested_modules(self):
        """Test tracing nested module calls."""
        exported_traces = []
        exported_spans = []

        class MockExporter:
            def export_trace_start(self, trace):
                pass

            def export_trace_finalize(self, trace):
                exported_traces.append(trace)

            def export_span(self, span):
                exported_spans.append(span)

            def export_trace(self, trace):
                exported_traces.append(trace)

        configure(api_key="test_key")

        with mock.patch("cmpnd.exporter.get_exporter", return_value=MockExporter()):
            with mock.patch("cmpnd.exporter.ensure_exporter_started"):
                callback = CmpndCallback()

                # Create mock instances
                outer_instance = mock.MagicMock(spec=dspy.Module)
                outer_instance.__class__.__name__ = "Pipeline"
                outer_instance.signature = None
                outer_instance.demos = None

                inner_instance = mock.MagicMock(spec=dspy.Predict)
                inner_instance.__class__.__name__ = "Predict"
                inner_instance.signature = None
                inner_instance.demos = None

                # Start outer module (root)
                callback.on_module_start(
                    call_id="outer_1",
                    instance=outer_instance,
                    inputs={"kwargs": {"query": "test"}},
                )

                # Start inner module (nested)
                callback.on_module_start(
                    call_id="inner_1",
                    instance=inner_instance,
                    inputs={"kwargs": {"question": "nested"}},
                )

                # End inner module
                mock_inner_output = mock.MagicMock(spec=dspy.Prediction)
                mock_inner_output.toDict.return_value = {"answer": "inner result"}
                callback.on_module_end(call_id="inner_1", outputs=mock_inner_output)

                # End outer module
                mock_outer_output = mock.MagicMock(spec=dspy.Prediction)
                mock_outer_output.toDict.return_value = {"result": "outer result"}
                callback.on_module_end(call_id="outer_1", outputs=mock_outer_output)

        # Should have 1 trace; batch path attaches spans to trace
        assert len(exported_traces) == 1
        assert len(exported_spans) == 0  # Batch path: no individual span export
        batch_spans = exported_traces[0].spans
        assert len(batch_spans) == 2

        # Inner span should have outer span as parent
        outer_span = next(s for s in batch_spans if s.name == "Pipeline.forward")
        inner_span = next(s for s in batch_spans if s.name == "Predict.forward")

        assert inner_span.parent_span_id == outer_span.span_id
        assert inner_span.trace_id == outer_span.trace_id

    def test_trace_with_lm_calls(self):
        """Test tracing module with LM calls."""
        exported_traces = []

        class MockExporter:
            def export_trace_start(self, trace):
                pass

            def export_trace_finalize(self, trace):
                exported_traces.append(trace)

            def export_span(self, span):
                pass

            def export_trace(self, trace):
                exported_traces.append(trace)

        configure(api_key="test_key")

        with mock.patch("cmpnd.exporter.get_exporter", return_value=MockExporter()):
            with mock.patch("cmpnd.exporter.ensure_exporter_started"):
                callback = CmpndCallback()

                # Module instance
                module_instance = mock.MagicMock(spec=dspy.Predict)
                module_instance.__class__.__name__ = "Predict"
                module_instance.signature = None
                module_instance.demos = None

                # LM instance
                lm_instance = mock.MagicMock(spec=dspy.LM)
                lm_instance.__class__.__name__ = "LM"
                lm_instance.model = "gpt-4o-mini"
                lm_instance.model_type = "chat"
                lm_instance.cache = False
                lm_instance.kwargs = {}

                # Start module
                callback.on_module_start(
                    call_id="mod_1",
                    instance=module_instance,
                    inputs={"kwargs": {"question": "test"}},
                )

                # Start LM call (nested in module)
                callback.on_lm_start(
                    call_id="lm_1",
                    instance=lm_instance,
                    inputs={"messages": []},
                )

                # End LM call
                callback.on_lm_end(
                    call_id="lm_1",
                    outputs={
                        "choices": [{"message": {"content": "response"}}],
                        "usage": {"prompt_tokens": 50, "completion_tokens": 25, "total_tokens": 75},
                    },
                )

                # End module
                mock_output = mock.MagicMock(spec=dspy.Prediction)
                mock_output.toDict.return_value = {"answer": "test"}
                callback.on_module_end(call_id="mod_1", outputs=mock_output)

        # Batch path: spans are attached to trace, not individually exported
        assert len(exported_traces) == 1
        batch_spans = exported_traces[0].spans
        assert len(batch_spans) == 2

        module_span = next(s for s in batch_spans if s.span_type == SpanType.PREDICT)
        lm_span = next(s for s in batch_spans if s.span_type == SpanType.LM_CALL)

        # LM span should be child of module span
        assert lm_span.parent_span_id == module_span.span_id

        # LM span should have token usage
        assert lm_span.detail.prompt_tokens == 50
        assert lm_span.detail.completion_tokens == 25
        assert lm_span.detail.total_tokens == 75
        assert lm_span.detail.model_name == "gpt-4o-mini"


class TestExporterIntegration:
    """Tests for exporter integration."""

    def teardown_method(self):
        """Clean up after each test."""
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        shutdown_exporter()
        dspy.configure(callbacks=[])

    def test_spans_ride_the_trace_they_are_flushed_with(self):
        """A span whose trace is in the same flush ships inside that trace's body,
        and the per-trace spans route is not called for it: the two server paths
        write the same trace's rows, so one span must not travel both at once.
        """

        from cmpnd.exporter import BatchExporter
        from cmpnd.trace_lifecycle import TraceDraft

        config = mock.MagicMock()
        config.endpoint = "http://localhost:8000"
        config.api_key = "test_key"
        config.batch_size = 100
        config.flush_interval_seconds = 5.0
        config.max_queue_size = 1000
        config.max_export_workers = 4

        sent: list[httpx.Request] = []

        def answer(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(200, json={"status": "ok"})

        exporter = BatchExporter(config, transport=httpx.MockTransport(answer))

        # Close two spans of a trace, and queue them before the trace
        started = TraceDraft(module_class="Test").start()
        trace_id = started.trace_id
        span1 = started.open_span("span1").close()
        span2 = started.open_span("span2").close()
        exporter.export_span(span1)
        exporter.export_span(span2)
        exporter.export_trace(started.end([span1, span2]))

        # Manually flush to test batching behavior
        # Get items from queue
        items = exporter._drain_pending()

        exporter._flush_batch(items)

        # One POST carries the whole trace. Bodies ship gzipped, so decode them.
        assert len(sent) == 1
        calls_by_url = {request.url.path: json.loads(gzip.decompress(request.content)) for request in sent}
        assert f"/api/v1/traces/{trace_id}/spans" not in calls_by_url
        trace_data = calls_by_url["/api/v1/traces"]
        assert len(trace_data["spans"]) == 2
