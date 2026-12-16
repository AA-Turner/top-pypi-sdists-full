"""Tests for DSPy callback — core handlers, helpers, and optimization linkage."""

import json
from typing import Any
from unittest import mock
from uuid import uuid4

import pytest

from cmpnd import configuration
from cmpnd.configuration import configure
from cmpnd.context import (
    clear_context,
    get_current_span,
    get_current_trace,
    pop_span,
    push_span,
    set_current_optimization_run_id,
    set_current_trace,
)
from cmpnd.exporter_http import BatchExporter
from cmpnd.helpers import get_metric_name, infer_provider
from cmpnd.models import EvalRunBuilder, SpanType
from cmpnd.trace_lifecycle import TraceDraft
from cmpnd_ingest.bodies import span_body, span_start_body
from tests._lifecycle import lone_span, module_class
from tests.ingest_conformance import CapturingTransport

# Skip all tests if dspy is not installed
pytest.importorskip("dspy")


class TestCmpndCallback:
    """Tests for CmpndCallback."""

    def setup_method(self):
        """Configure SDK before each test."""
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_callback_creation(self):
        """Test callback can be created."""
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        assert callback._capture_inputs is True
        assert callback._capture_outputs is True
        assert callback._capture_prompts is True

    def test_callback_with_options(self):
        """Test callback with custom options."""
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback(
                capture_inputs=False,
                capture_outputs=False,
                capture_prompts=False,
            )

        assert callback._capture_inputs is False
        assert callback._capture_outputs is False
        assert callback._capture_prompts is False


class TestCallbackModuleHandlers:
    """Tests for module callback handlers."""

    def setup_method(self):
        """Configure SDK before each test."""
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_on_module_start_creates_trace_for_root(self):
        """Test on_module_start creates trace for root call."""
        import dspy

        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        # Create a mock Predict instance
        mock_instance = mock.MagicMock(spec=dspy.Predict)
        mock_instance.__class__.__name__ = "Predict"
        mock_instance.signature = None
        mock_instance.demos = None

        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
            callback.on_module_start(
                call_id="test_call_1",
                instance=mock_instance,
                inputs={"question": "test?"},
            )

        # Should have created a trace (root call)
        assert get_current_trace() is not None
        assert module_class(get_current_trace()) == "Predict"

        # Should have created a span
        assert get_current_span() is not None
        assert get_current_span().span_type == SpanType.PREDICT

    def test_on_module_start_emits_trace_start_for_non_rlm_root(self):
        """CMP-257: a non-RLM root (Predict) emits an in_progress trace_start at
        start by default, so the trace is visible while running — not only at
        finalize (the pre-CMP-257 RLM-only behavior)."""
        import dspy

        from cmpnd.callback import CmpndCallback

        starts = []

        class CaptureExporter:
            def export_trace_start(self, trace):
                starts.append(trace)

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()  # default: stream_trace_starts on

        mock_instance = mock.MagicMock(spec=dspy.Predict)
        mock_instance.__class__.__name__ = "Predict"
        mock_instance.signature = None
        mock_instance.demos = None

        with mock.patch("cmpnd.exporter.get_exporter", return_value=CaptureExporter()):
            callback.on_module_start(call_id="c1", instance=mock_instance, inputs={"q": "x?"})

        assert len(starts) == 1
        # Carries the root module type so serve classifies it at start (CMP-537).
        assert starts[0].started.root_span_type == SpanType.PREDICT.value
        # A plain Predict is NOT a streaming trace — start emission is decoupled
        # from per-span streaming.
        assert starts[0].started.root_span_type != SpanType.RLM.value

    def test_stream_trace_starts_false_suppresses_start(self):
        """CMP-257 opt-out: stream_trace_starts=False falls back to no start for
        a non-RLM trace (it reappears only at finalize)."""
        import dspy

        from cmpnd.callback import CmpndCallback

        starts = []

        class CaptureExporter:
            def export_trace_start(self, trace):
                starts.append(trace)

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback(stream_trace_starts=False)

        mock_instance = mock.MagicMock(spec=dspy.Predict)
        mock_instance.__class__.__name__ = "Predict"
        mock_instance.signature = None
        mock_instance.demos = None

        with mock.patch("cmpnd.exporter.get_exporter", return_value=CaptureExporter()):
            callback.on_module_start(call_id="c1", instance=mock_instance, inputs={"q": "x?"})

        assert starts == []

    def test_on_module_end_completes_span(self):
        """Test on_module_end completes span (Predict uses batch path)."""
        import dspy

        from cmpnd.callback import CmpndCallback

        exported_items = []

        class MockExporter:
            def export_span(self, span):
                exported_items.append(("span", span))

            def export_trace_start(self, trace):
                exported_items.append(("trace_start", trace))

            def export_trace_finalize(self, trace):
                exported_items.append(("trace_finalize", trace))

            def export_trace(self, trace):
                exported_items.append(("trace", trace))

        mock_exporter = MockExporter()

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        mock_instance = mock.MagicMock(spec=dspy.Predict)
        mock_instance.__class__.__name__ = "Predict"
        mock_instance.signature = None
        mock_instance.demos = None

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_module_start(
                call_id="test_call",
                instance=mock_instance,
                inputs={"question": "test?"},
            )

            # Create mock Prediction output
            mock_output = mock.MagicMock(spec=dspy.Prediction)
            mock_output.toDict.return_value = {"answer": "test answer"}

            callback.on_module_end(
                call_id="test_call",
                outputs=mock_output,
                exception=None,
            )

        # Predict now emits an in_progress trace_start at start (CMP-257 — all
        # root traces, not just RLM), then batches the full trace at finalize.
        # Still no trace_finalize (that's the RLM streaming path) and no
        # individual span export.
        types = [item[0] for item in exported_items]
        assert "trace_start" in types
        assert "trace_finalize" not in types
        assert "trace" in types
        trace_item = next(item for item in exported_items if item[0] == "trace")
        assert trace_item[1].completion.status == "ok"

    def test_on_module_end_with_exception(self):
        """Test on_module_end handles exception (batch path for Predict)."""
        import dspy

        from cmpnd.callback import CmpndCallback

        exported_items = []

        class MockExporter:
            def export_span(self, span):
                exported_items.append(("span", span))

            def export_trace_start(self, trace):
                exported_items.append(("trace_start", trace))

            def export_trace_finalize(self, trace):
                exported_items.append(("trace_finalize", trace))

            def export_trace(self, trace):
                exported_items.append(("trace", trace))

        mock_exporter = MockExporter()

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        mock_instance = mock.MagicMock(spec=dspy.Predict)
        mock_instance.__class__.__name__ = "Predict"
        mock_instance.signature = None
        mock_instance.demos = None

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_module_start(
                call_id="test_call",
                instance=mock_instance,
                inputs={"question": "test?"},
            )

            callback.on_module_end(
                call_id="test_call",
                outputs=None,
                exception=ValueError("something failed"),
            )

        # Batch path: trace is exported via export_trace (not export_trace_finalize)
        trace_item = next(item for item in exported_items if item[0] == "trace")
        assert trace_item[1].completion.status == "error"


class TestStreamingTraceLifecycle:
    """Tests that callback uses correct export path based on span type.

    RLM traces use streaming: trace_start -> spans -> trace_finalize
    Everything else uses batch: trace_start -> export_trace (with spans attached)
    """

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def _make_callback(self):
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            return CmpndCallback()

    def _make_mock_predict(self):
        import dspy

        inst = mock.MagicMock(spec=dspy.Predict)
        inst.__class__.__name__ = "Predict"
        inst.signature = None
        inst.demos = None
        return inst

    def test_predict_root_calls_trace_start(self):
        """Predict root emits export_trace_start (CMP-257: in_progress start for
        all root traces, not just RLM) while staying a non-streaming batch
        trace — the start emission is decoupled from per-span streaming."""
        callback = self._make_callback()
        mock_exporter = mock.MagicMock()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_module_start(
                call_id="root_1",
                instance=self._make_mock_predict(),
                inputs={"question": "test?"},
            )

        mock_exporter.export_trace_start.assert_called_once()
        # Trace should still be created and NOT be a streaming trace.
        assert get_current_trace() is not None
        assert get_current_trace().streaming is False

    def test_root_module_start_no_exporter_no_crash(self):
        """When exporter is None on module start, no crash occurs."""
        callback = self._make_callback()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
            callback.on_module_start(
                call_id="root_2",
                instance=self._make_mock_predict(),
                inputs={"question": "test?"},
            )

        # Should have created a trace without error
        assert get_current_trace() is not None

    def test_predict_root_end_calls_export_trace(self):
        """Predict root uses batch path: export_trace (not export_trace_finalize)."""
        import dspy

        callback = self._make_callback()
        mock_exporter = mock.MagicMock()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_module_start(
                call_id="root_3",
                instance=self._make_mock_predict(),
                inputs={"question": "test?"},
            )

            mock_output = mock.MagicMock(spec=dspy.Prediction)
            mock_output.toDict.return_value = {"answer": "yes"}

            callback.on_module_end(
                call_id="root_3",
                outputs=mock_output,
                exception=None,
            )

        # Batch path: export_trace called, NOT export_trace_finalize
        mock_exporter.export_trace.assert_called_once()
        mock_exporter.export_trace_finalize.assert_not_called()

    def test_batch_lifecycle_order(self):
        """Verify batch lifecycle: trace_start -> trace. The in-progress start
        is exported first so a trace is visible while it runs; individual spans
        are still not exported one by one."""
        import dspy

        callback = self._make_callback()
        call_order = []

        class OrderTrackingExporter:
            def export_trace_start(self, trace):
                call_order.append("trace_start")

            def export_span(self, span):
                call_order.append("span")

            def export_trace_finalize(self, trace):
                call_order.append("trace_finalize")

            def export_trace(self, trace):
                call_order.append("trace")

        with mock.patch("cmpnd.exporter.get_exporter", return_value=OrderTrackingExporter()):
            callback.on_module_start(
                call_id="root_4",
                instance=self._make_mock_predict(),
                inputs={"question": "test?"},
            )

            mock_output = mock.MagicMock(spec=dspy.Prediction)
            mock_output.toDict.return_value = {"answer": "yes"}

            callback.on_module_end(
                call_id="root_4",
                outputs=mock_output,
                exception=None,
            )

        assert call_order == ["trace_start", "trace"]


class TestCallbackLMHandlers:
    """Tests for LM callback handlers."""

    def setup_method(self):
        """Configure SDK before each test."""
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_on_lm_start_records_only_allow_listed_lm_kwargs(self):
        """A provider credential set on the LM never reaches the span.

        The span ships to serve, where every org member can read it, so its
        ``lm.*`` attributes name what is known to be safe rather than filtering
        out what is known to be secret.
        """
        import json

        import dspy

        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
            callback = CmpndCallback()
        lm = dspy.LM(
            "bedrock/anthropic.claude-3-haiku",
            temperature=0.2,
            max_tokens=64,
            api_key="secret-api-key",
            api_base="https://secret-host.invalid",
            aws_access_key_id="secret-access-key-id",
            aws_secret_access_key="secret-access-key",
            aws_session_token="secret-session-token",
            azure_ad_token="secret-azure-token",
            vertex_credentials='{"private_key": "secret-vertex"}',
            extra_headers={"Authorization": "Bearer secret-header"},
            unknown_future_kwarg="secret-unknown",
        )

        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=None):
            callback.on_lm_start(call_id="lm_call_1", instance=lm, inputs={"messages": []})

        span = get_current_span()
        assert span is not None
        assert span.attributes["lm.temperature"] == "0.2"
        assert span.attributes["lm.max_tokens"] == "64"
        assert "secret" not in json.dumps(span_start_body(span.content()), default=str)

    def test_safe_lm_kwargs_cover_the_sampling_an_optimization_forwards(self):
        """A sampling key an optimization may forward to a provider is one a span may show."""
        from cmpnd import helpers, optimization

        assert set(optimization.SAMPLING_KEYS) <= helpers.SAFE_LM_KWARGS

    @pytest.mark.parametrize("optimization_source", [None, "context", "callback"])
    def test_on_lm_start_creates_span(self, optimization_source):
        """Test on_lm_start creates LM_CALL span."""
        import dspy

        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        if optimization_source == "context":
            set_current_optimization_run_id("op_context")
        elif optimization_source == "callback":
            callback._active_optimization_run_id = "op_callback"

        # Create mock LM instance
        mock_lm = mock.MagicMock(spec=dspy.LM)
        mock_lm.__class__.__name__ = "LM"
        mock_lm.model = "gpt-4o-mini"
        mock_lm.model_type = "chat"
        mock_lm.cache = False
        mock_lm.kwargs = {"temperature": 0.7}

        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
            callback.on_lm_start(
                call_id="lm_call_1",
                instance=mock_lm,
                inputs={"messages": [{"role": "user", "content": "Hello"}]},
            )

        span = get_current_span()
        assert span is not None
        assert span.span_type == SpanType.LM_CALL
        assert span.model_name == "gpt-4o-mini"
        # The call has no trace in its context, so during an optimization it is the
        # optimizer's own reflection call rather than a rollout's.
        expected_role = "reflection" if optimization_source else None
        assert span_start_body(span.content())["attributes"].get("optimization.role") == expected_role

    def test_on_lm_end_captures_usage(self):
        """Test on_lm_end captures token usage."""
        import dspy

        from cmpnd.callback import CmpndCallback

        exported_spans = []

        class MockExporter:
            def export_span(self, span):
                exported_spans.append(span)

            def export_trace(self, trace):
                exported_spans.extend(trace.spans)

        mock_exporter = MockExporter()

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        mock_lm = mock.MagicMock(spec=dspy.LM)
        mock_lm.__class__.__name__ = "LM"
        mock_lm.model = "gpt-4"
        mock_lm.model_type = "chat"
        mock_lm.cache = False
        mock_lm.kwargs = {}

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_lm_start(
                call_id="lm_call",
                instance=mock_lm,
                inputs={},
            )

            callback.on_lm_end(
                call_id="lm_call",
                outputs={
                    "choices": [{"message": {"content": "Hello!"}}],
                    "usage": {
                        "prompt_tokens": 10,
                        "completion_tokens": 5,
                        "total_tokens": 15,
                    },
                },
                exception=None,
            )

        assert len(exported_spans) == 1
        span = exported_spans[0]
        assert span.detail.prompt_tokens == 10
        assert span.detail.completion_tokens == 5
        assert span.detail.total_tokens == 15
        # No cache accounting in this usage dict -> 0, not None.
        assert span.detail.cached_prompt_tokens == 0

    def _run_lm_end_with_usage(self, usage):
        """Drive on_lm_start/on_lm_end with a usage dict, return the exported span."""
        import dspy

        from cmpnd.callback import CmpndCallback

        exported_spans = []

        class MockExporter:
            def export_span(self, span):
                exported_spans.append(span)

            def export_trace(self, trace):
                exported_spans.extend(trace.spans)

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        mock_lm = mock.MagicMock(spec=dspy.LM)
        mock_lm.__class__.__name__ = "LM"
        mock_lm.model = "gpt-4"
        mock_lm.model_type = "chat"
        mock_lm.cache = False
        mock_lm.kwargs = {}
        mock_lm.history = []

        with mock.patch("cmpnd.exporter.get_exporter", return_value=MockExporter()):
            callback.on_lm_start(call_id="lm_call", instance=mock_lm, inputs={})
            outputs = ["answer"]
            mock_lm.history.append({"outputs": outputs, "usage": usage})
            callback.on_lm_end(call_id="lm_call", outputs=outputs, exception=None)

        assert len(exported_spans) == 1
        return exported_spans[0]

    def test_on_lm_end_captures_cached_tokens_openai_style(self):
        """OpenAI/LiteLLM report cache reads under prompt_tokens_details.cached_tokens."""
        span = self._run_lm_end_with_usage(
            {
                "prompt_tokens": 1000,
                "completion_tokens": 20,
                "total_tokens": 1020,
                "prompt_tokens_details": {"cached_tokens": 768},
            }
        )
        assert span.detail.prompt_tokens == 1000
        assert span.detail.cached_prompt_tokens == 768
        # Convention: cached reads are a subset of the prompt side.
        assert span.detail.cached_prompt_tokens <= span.detail.prompt_tokens

    def test_on_lm_end_captures_cached_tokens_anthropic_style(self):
        """Anthropic surfaces cache reads as cache_read_input_tokens."""
        span = self._run_lm_end_with_usage(
            {
                "prompt_tokens": 1200,
                "completion_tokens": 30,
                "total_tokens": 1230,
                "cache_read_input_tokens": 900,
            }
        )
        assert span.detail.cached_prompt_tokens == 900
        assert span.detail.cached_prompt_tokens <= span.detail.prompt_tokens

    def test_on_lm_end_cached_tokens_absent_is_zero(self):
        """A usage dict with no cache accounting yields 0."""
        span = self._run_lm_end_with_usage({"prompt_tokens": 50, "completion_tokens": 10, "total_tokens": 60})
        assert span.detail.cached_prompt_tokens == 0

    def test_cached_tokens_reach_wire_payload(self):
        """cached_prompt_tokens must serialize onto the ingest payload."""
        span = self._run_lm_end_with_usage(
            {
                "prompt_tokens": 1000,
                "completion_tokens": 20,
                "total_tokens": 1020,
                "prompt_tokens_details": {"cached_tokens": 768},
            }
        )
        assert span_body(span)["cached_prompt_tokens"] == 768


class TestCallbackFinishReason:
    """Tests for finish_reason capture from LM responses."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def _make_callback_and_exporter(self):
        from cmpnd.callback import CmpndCallback

        exported_spans = []

        class MockExporter:
            def export_span(self, span):
                exported_spans.append(span)

            def export_trace(self, trace):
                exported_spans.extend(trace.spans)

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()
        return callback, MockExporter(), exported_spans

    def _make_mock_lm(self):
        """An LM with an empty history. A test appends the call's entry between
        on_lm_start and on_lm_end, where DSPy records it."""
        import dspy

        mock_lm = mock.MagicMock(spec=dspy.LM)
        mock_lm.__class__.__name__ = "LM"
        mock_lm.model = "gpt-4"
        mock_lm.model_type = "chat"
        mock_lm.cache = False
        mock_lm.kwargs = {}
        mock_lm.history = []
        return mock_lm

    def test_finish_reason_captured_from_history(self):
        """finish_reason from LM history is stored as lm.finish_reason attribute."""
        callback, exporter, exported = self._make_callback_and_exporter()

        mock_response = mock.MagicMock()
        mock_response.choices = [mock.MagicMock(finish_reason="stop")]
        mock_lm = self._make_mock_lm()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=exporter):
            callback.on_lm_start(call_id="lm1", instance=mock_lm, inputs={})
            outputs = ["answer"]
            mock_lm.history.append(
                {
                    "outputs": outputs,
                    "response": mock_response,
                    "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
                }
            )
            callback.on_lm_end(call_id="lm1", outputs=outputs, exception=None)

        assert len(exported) == 1
        assert exported[0].detail.attributes.get("lm.finish_reason") == "stop"

    def test_finish_reason_length_captured(self):
        """finish_reason='length' (truncation) is captured."""
        callback, exporter, exported = self._make_callback_and_exporter()

        mock_response = mock.MagicMock()
        mock_response.choices = [mock.MagicMock(finish_reason="length")]
        mock_lm = self._make_mock_lm()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=exporter):
            callback.on_lm_start(call_id="lm1", instance=mock_lm, inputs={})
            outputs = ["answer"]
            mock_lm.history.append(
                {
                    "outputs": outputs,
                    "response": mock_response,
                    "usage": {"prompt_tokens": 10, "completion_tokens": 500, "total_tokens": 510},
                }
            )
            callback.on_lm_end(call_id="lm1", outputs=outputs, exception=None)

        assert exported[0].detail.attributes.get("lm.finish_reason") == "length"

    def test_finish_reason_missing_gracefully(self):
        """No crash when history has no response or choices."""
        callback, exporter, exported = self._make_callback_and_exporter()

        mock_lm = self._make_mock_lm()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=exporter):
            callback.on_lm_start(call_id="lm1", instance=mock_lm, inputs={})
            outputs = ["answer"]
            mock_lm.history.append(
                {
                    "outputs": outputs,
                    "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
                }
            )
            callback.on_lm_end(call_id="lm1", outputs=outputs, exception=None)

        assert len(exported) == 1
        assert "lm.finish_reason" not in exported[0].detail.attributes

    def test_finish_reason_not_set_on_exception(self):
        """finish_reason not extracted when LM call raises."""
        callback, exporter, exported = self._make_callback_and_exporter()

        mock_response = mock.MagicMock()
        mock_response.choices = [mock.MagicMock(finish_reason="stop")]
        mock_lm = self._make_mock_lm()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=exporter):
            callback.on_lm_start(call_id="lm1", instance=mock_lm, inputs={})
            mock_lm.history.append(
                {
                    "response": mock_response,
                    "usage": {},
                }
            )
            callback.on_lm_end(call_id="lm1", outputs=None, exception=RuntimeError("timeout"))

        assert len(exported) == 1
        assert "lm.finish_reason" not in exported[0].detail.attributes


class TestCallbackToolHandlers:
    """Tests for tool callback handlers."""

    def setup_method(self):
        """Configure SDK before each test."""
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_on_tool_start_skips_finish_tool(self):
        """Test on_tool_start skips the special 'finish' tool."""
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        mock_tool = mock.MagicMock()
        mock_tool.name = "finish"

        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
            callback.on_tool_start(
                call_id="tool_call",
                instance=mock_tool,
                inputs={},
            )

        # Should not have created a span
        assert get_current_span() is None

    def test_on_tool_start_creates_span(self):
        """Test on_tool_start creates TOOL span."""
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        mock_tool = mock.MagicMock()
        mock_tool.name = "search"
        mock_tool.desc = "Search the web"
        set_current_trace(TraceDraft().start())

        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
            callback.on_tool_start(
                call_id="tool_call",
                instance=mock_tool,
                inputs={"kwargs": {"query": "test query"}},
            )

        span = get_current_span()
        assert span is not None
        assert span.span_type == SpanType.TOOL
        assert span.name == "Tool.search"
        assert span.attributes["tool.name"] == "search"


class TestSpanTypeMapping:
    """Tests for span type mapping from DSPy instances."""

    def setup_method(self):
        """Configure SDK before each test."""
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_predict_maps_to_predict_type(self):
        """Test Predict instance maps to PREDICT span type."""
        import dspy

        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        mock_instance = mock.MagicMock(spec=dspy.Predict)

        span_type = callback._get_span_type_for_module(mock_instance, dspy)
        assert span_type == SpanType.PREDICT

    def test_chain_of_thought_maps_to_cot_type(self):
        """Test ChainOfThought instance maps to CHAIN_OF_THOUGHT span type."""
        import dspy

        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        mock_instance = mock.MagicMock(spec=dspy.ChainOfThought)

        span_type = callback._get_span_type_for_module(mock_instance, dspy)
        assert span_type == SpanType.CHAIN_OF_THOUGHT

    def test_react_maps_to_react_type(self):
        """Test ReAct instance maps to REACT span type."""
        import dspy

        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        mock_instance = mock.MagicMock(spec=dspy.ReAct)

        span_type = callback._get_span_type_for_module(mock_instance, dspy)
        assert span_type == SpanType.REACT

    def test_retrieve_maps_to_retrieve_type(self):
        """Test Retrieve instance maps to RETRIEVE span type."""
        import dspy

        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        mock_instance = mock.MagicMock(spec=dspy.Retrieve)

        span_type = callback._get_span_type_for_module(mock_instance, dspy)
        assert span_type == SpanType.RETRIEVE


class TestOrphanedLMUsage:
    """Pin how LM calls without a trace context behave.

    Such a call roots a one-span trace of its own. A GEPA optimizer LM call
    (reflection proposal, or an LLM-judge metric) runs outside any module
    forward(), so it is emitted as its own "GEPA" trace linked to the
    optimization run (CMP-485), not reduced to an aggregate _orphaned_lm_usage
    token count. The phase (reflection vs metric) is carried on `gepa.phase`,
    discriminated by whether an eval run is active.
    """

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def _make_callback(self):
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            return CmpndCallback()

    def _make_mock_lm(self, model="gpt-4o-mini"):
        """An LM with an empty history. A test appends the call's entry between
        on_lm_start and on_lm_end, where DSPy records it."""
        import dspy

        lm = mock.MagicMock(spec=dspy.LM)
        lm.__class__.__name__ = "LM"
        lm.model = model
        lm.model_type = "chat"
        lm.cache = False
        lm.kwargs = {}
        lm.history = []
        return lm

    def test_reflection_call_emitted_as_trace(self):
        """An untraced LM call during optimization, with no eval active, is
        emitted as a "GEPA" trace tagged phase=reflection (CMP-485)."""
        callback = self._make_callback()
        exported_traces = []
        exporter = mock.MagicMock()
        exporter.export_trace = lambda t: exported_traces.append(t)

        run_id = "op_reflection01"
        callback._active_optimization_run_id = run_id
        # No eval run active → this is a reflection (propose) call.
        callback._active_eval_run = None

        lm = self._make_mock_lm("groq/llama-3.3-70b-versatile")

        with mock.patch("cmpnd.exporter.get_exporter", return_value=exporter):
            callback.on_lm_start(call_id="reflect_1", instance=lm, inputs={})
            outputs = ["answer"]
            lm.history.append(
                {"outputs": outputs, "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150}}
            )
            callback.on_lm_end(call_id="reflect_1", outputs=outputs)

        # No orphaned accumulation — the call is now a real trace.
        assert callback._orphaned_lm_usage == {}

        # A single "GEPA" trace, linked to the run, phase=reflection, whose one
        # span carries the reflection model + token usage.
        assert len(exported_traces) == 1
        trace = exported_traces[0]
        assert str(trace.started.optimization_run_id) == str(run_id)
        assert module_class(trace) == "GEPA"
        assert trace.labels.get("cmpnd.optimization.phase") == "reflection"
        assert len(trace.spans) == 1
        span = trace.spans[0]
        assert span.detail.model_name == "groq/llama-3.3-70b-versatile"
        assert span.detail.attributes.get("gepa.phase") == "reflection"
        assert span.detail.attributes.get("optimization.role") == "reflection"
        assert span_body(span)["attributes"]["optimization.role"] == "reflection"
        assert span.detail.prompt_tokens == 100
        assert span.detail.completion_tokens == 50

    def test_metric_call_labeled_metric_phase(self):
        """An untraced LM call during optimization WHILE an eval run is active is
        an LLM-judge metric call — labeled phase=metric, not reflection (CMP-485).
        This is the case the committee example can't produce (its metric is pure
        string comparison)."""
        callback = self._make_callback()
        exported_traces = []
        exporter = mock.MagicMock()
        exporter.export_trace = lambda t: exported_traces.append(t)

        callback._active_optimization_run_id = "op_0123456789Ab"
        # An eval run is in flight → an untraced LM call here is a judge/metric.
        callback._active_eval_run = EvalRunBuilder(eval_run_id="ev_01arz3ndektsv4rrffq69g5fav")

        lm = self._make_mock_lm("openai/gpt-5-nano")

        with mock.patch("cmpnd.exporter.get_exporter", return_value=exporter):
            callback.on_lm_start(call_id="judge_1", instance=lm, inputs={})
            outputs = ["answer"]
            lm.history.append(
                {"outputs": outputs, "usage": {"prompt_tokens": 800, "completion_tokens": 42, "total_tokens": 842}}
            )
            callback.on_lm_end(call_id="judge_1", outputs=outputs)

        assert len(exported_traces) == 1
        trace = exported_traces[0]
        assert module_class(trace) == "GEPA"
        assert trace.labels.get("cmpnd.optimization.phase") == "metric"
        span = trace.spans[0]
        assert span.detail.model_name == "openai/gpt-5-nano"
        assert span.detail.attributes.get("gepa.phase") == "metric"
        assert span.detail.attributes.get("optimization.role") == "rollout"
        assert span_body(span)["attributes"]["optimization.role"] == "rollout"
        assert span_body(span)["eval_run_id"] == callback._active_eval_run.eval_run_id
        assert trace.started.eval_run_id == callback._active_eval_run.eval_run_id

    def test_metric_call_roots_its_own_trace_despite_parent_on_stack(self):
        """A metric-phase call can start while DSPy's Evaluate span is still on the
        context stack, so create_child_span stamps the LM span with a parent_span_id
        for a span not included in the standalone one-span "GEPA" trace. The emitted
        span must still be that trace's root — parentless and pinned to the trace's
        id — so tree/root reconstruction works (CMP-485, Greptile P1)."""
        callback = self._make_callback()
        exported_traces = []
        exporter = mock.MagicMock()
        exporter.export_trace = lambda t: exported_traces.append(t)

        callback._active_optimization_run_id = "op_0123456789Ab"
        # An eval run is in flight → an untraced LM call here is a judge/metric.
        callback._active_eval_run = EvalRunBuilder(eval_run_id="ev_01arz3ndektsv4rrffq69g5fav")

        # Simulate DSPy's Evaluate span still on the stack when the LM call starts,
        # so create_child_span assigns the LM span a parent_span_id.
        push_span(lone_span("Evaluate"))

        lm = self._make_mock_lm("openai/gpt-5-nano")

        with mock.patch("cmpnd.exporter.get_exporter", return_value=exporter):
            callback.on_lm_start(call_id="judge_1", instance=lm, inputs={})
            outputs = ["answer"]
            lm.history.append(
                {"outputs": outputs, "usage": {"prompt_tokens": 800, "completion_tokens": 42, "total_tokens": 842}}
            )
            callback.on_lm_end(call_id="judge_1", outputs=outputs)

        pop_span()

        assert len(exported_traces) == 1
        trace = exported_traces[0]
        assert len(trace.spans) == 1
        span = trace.spans[0]
        # The single span is the trace's root, despite a parent span on the stack.
        assert span.parent_span_id is None
        assert span.trace_id == trace.trace_id
        assert span_body(span)["eval_run_id"] == callback._active_eval_run.eval_run_id
        assert trace.started.eval_run_id == callback._active_eval_run.eval_run_id

    def test_reflection_calls_emit_separate_traces(self):
        """Each reflection call becomes its own "GEPA" trace (CMP-485)."""
        callback = self._make_callback()
        callback._active_optimization_run_id = "op_0123456789Ab"
        callback._active_eval_run = None
        exported_traces = []

        for i in range(3):
            lm = self._make_mock_lm("groq/llama-3.3-70b-versatile")
            exporter = mock.MagicMock()
            exporter.export_trace = lambda t: exported_traces.append(t)
            with mock.patch("cmpnd.exporter.get_exporter", return_value=exporter):
                callback.on_lm_start(call_id=f"reflect_{i}", instance=lm, inputs={})
                outputs = ["answer"]
                lm.history.append(
                    {"outputs": outputs, "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150}}
                )
                callback.on_lm_end(call_id=f"reflect_{i}", outputs=outputs)

        assert callback._orphaned_lm_usage == {}
        assert len(exported_traces) == 3
        assert all(module_class(t) == "GEPA" for t in exported_traces)
        assert all(t.labels.get("cmpnd.optimization.phase") == "reflection" for t in exported_traces)
        # Distinct trace ids, one span each.
        assert len({str(t.trace_id) for t in exported_traces}) == 3
        assert all(len(t.spans) == 1 for t in exported_traces)

    def test_untraced_call_outside_optimization_is_its_own_trace(self):
        """An LM call with no trace in context outside an optimization roots a trace of its own.

        It is named for the LM's class and carries no phase, and its one span is the
        trace's root with the call's usage rolled up, so no span reaches serve
        under a trace that never starts.
        """
        callback = self._make_callback()

        exported_spans = []
        exported_traces = []
        exporter = mock.create_autospec(BatchExporter, instance=True)
        exporter.export_span.side_effect = exported_spans.append
        exporter.export_trace.side_effect = exported_traces.append

        # NOT in optimization
        callback._active_optimization_run_id = None

        lm = self._make_mock_lm("gpt-4o-mini")

        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exporter):
            callback.on_lm_start(call_id="normal_lm", instance=lm, inputs={})
            outputs = ["answer"]
            lm.history.append(
                {
                    "outputs": outputs,
                    "usage": {"prompt_tokens": 50, "completion_tokens": 25, "total_tokens": 75},
                }
            )
            callback.on_lm_end(call_id="normal_lm", outputs=outputs)

        assert len(callback._orphaned_lm_usage) == 0
        assert exported_spans == []
        assert len(exported_traces) == 1
        trace = exported_traces[0]
        assert module_class(trace) == "LM"
        assert "cmpnd.optimization.phase" not in trace.labels
        assert trace.started.optimization_run_id is None
        assert trace.total_tokens == 75
        assert len(trace.spans) == 1
        (span,) = trace.spans
        assert span.parent_span_id is None
        assert span.trace_id == trace.trace_id
        assert "gepa.phase" not in span.detail.attributes
        assert get_current_trace() is None


class TestCallbackOptimizationRunLinkage:
    """Test that callback sets optimization_run_id on traces."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_trace_gets_optimization_run_id_from_active_run(self):
        """When an optimization is active on the callback, traces should get it."""
        import dspy

        from cmpnd.callback import CmpndCallback

        exported_traces = []

        mock_exporter = mock.MagicMock()
        mock_exporter.export_trace = lambda t: exported_traces.append(t)

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        # Simulates being inside TrackedGEPA.compile, which sets this field
        # directly (see gepa_callback.py's on_optimization_start).
        opt_run_id = "op_trackedgepa1"
        callback._active_optimization_run_id = opt_run_id

        mock_instance = mock.MagicMock(spec=dspy.Predict)
        mock_instance.__class__.__name__ = "Predict"
        mock_instance.signature = None
        mock_instance.demos = None

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_module_start(
                call_id="test_opt_trace",
                instance=mock_instance,
                inputs={"question": "test?"},
            )
            callback.on_module_end(
                call_id="test_opt_trace",
                outputs={"answer": "yes"},
            )

        assert len(exported_traces) == 1
        assert exported_traces[0].started.optimization_run_id == opt_run_id

    def test_trace_no_optimization_run_id_outside_optimization(self):
        """Without an active optimization, traces should have None."""
        import dspy

        from cmpnd.callback import CmpndCallback

        exported_traces = []

        mock_exporter = mock.MagicMock()
        mock_exporter.export_trace = lambda t: exported_traces.append(t)

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        mock_instance = mock.MagicMock(spec=dspy.Predict)
        mock_instance.__class__.__name__ = "Predict"
        mock_instance.signature = None
        mock_instance.demos = None

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_module_start(
                call_id="test_no_opt",
                instance=mock_instance,
                inputs={"question": "test?"},
            )
            callback.on_module_end(
                call_id="test_no_opt",
                outputs={"answer": "yes"},
            )

        assert len(exported_traces) == 1
        assert exported_traces[0].started.optimization_run_id is None

    def test_trace_gets_optimization_run_id_from_context_when_gepa_has_no_callbacks(self):
        """When the installed gepa has no callbacks support, _gepa_patch.py's
        _run_tracked_compile records the run ONLY in the cmpnd.context
        contextvar — gepa_callback.py's on_optimization_start (gepa's own
        callback protocol) never fires, so this callback's
        _active_optimization_run_id instance field is never set. The start
        row must still carry the id, from the contextvar fallback."""
        import dspy

        from cmpnd.callback import CmpndCallback

        exported_traces = []

        mock_exporter = mock.MagicMock()
        mock_exporter.export_trace = lambda t: exported_traces.append(t)

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        opt_run_id = "op_no_callbacks"
        set_current_optimization_run_id(opt_run_id)
        # Deliberately NOT setting callback._active_optimization_run_id —
        # the no-callbacks GEPA path never does.

        mock_instance = mock.MagicMock(spec=dspy.Predict)
        mock_instance.__class__.__name__ = "Predict"
        mock_instance.signature = None
        mock_instance.demos = None

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_module_start(
                call_id="test_no_callbacks_opt",
                instance=mock_instance,
                inputs={"question": "test?"},
            )
            callback.on_module_end(
                call_id="test_no_callbacks_opt",
                outputs={"answer": "yes"},
            )

        assert len(exported_traces) == 1
        assert exported_traces[0].started.optimization_run_id == opt_run_id

    def _autospec_exporter(self):
        """An exporter double built from BatchExporter's real method
        signatures (python-sdk/AGENTS.md's testing guide): a typo'd method
        name or a wrong-arity call fails here instead of silently no-oping."""
        return mock.create_autospec(BatchExporter, instance=True)

    def _real_exporter(self):
        """A real BatchExporter over a capturing transport, so a wire-shape
        assertion is against actual sent request bytes rather than an
        in-memory builder — the same pattern tests/ingest_conformance.py uses
        for the ingest-protocol conformance gate."""
        cfg = configuration.Config(
            api_key="test_key",
            endpoint="https://ingest.invalid",
            flush_interval_seconds=0.05,
        )
        transport = CapturingTransport()
        exp = BatchExporter(cfg, transport=transport)
        exp.start()
        return exp, transport

    def _mock_predict_instance(self):
        import dspy

        instance = mock.MagicMock(spec=dspy.Predict)
        instance.__class__.__name__ = "Predict"
        instance.signature = None
        instance.demos = None
        return instance

    def test_start_row_carries_both_run_ids(self):
        """The wire body a trace start sends carries both ids from the first
        send — both are known at trace start (`_create_trace`), so it should
        not have to wait for finalize to be attributed."""
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        opt_run_id = "op_test123"
        callback._active_optimization_run_id = opt_run_id
        callback._active_eval_run = EvalRunBuilder(eval_run_id="ev_test456")

        real_exporter, transport = self._real_exporter()
        mock_instance = self._mock_predict_instance()

        try:
            with mock.patch("cmpnd.exporter.get_exporter", return_value=real_exporter):
                callback.on_module_start(
                    call_id="test_start_row",
                    instance=mock_instance,
                    inputs={"question": "test?"},
                )
                # Flushed on its own, before any batch trace exists for this
                # id, so the coalescing that drops a same-flush start doesn't
                # swallow it (see BatchExporter._flush_batch).
                assert real_exporter.flush(timeout=10)
        finally:
            real_exporter.shutdown(timeout=10)
            # Clean up the span/root-call state on_module_start pushed, so
            # teardown_method's clear_context doesn't leave a dangling span.
            pop_span()

        start_requests = [r for r in transport.requests if r.method == "POST" and r.path.endswith("/start")]
        assert len(start_requests) == 1
        started = start_requests[0].body["started_fact"]
        assert started["optimization_run_id"] == opt_run_id
        assert started["eval_run_id"] == "ev_test456"

    def test_trace_outside_any_run_carries_neither_id(self):
        """A trace started with no optimization or eval run active sends
        neither id on the wire, at start or at finalize."""
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        callback._active_eval_run = None

        real_exporter, transport = self._real_exporter()
        mock_instance = self._mock_predict_instance()

        try:
            with mock.patch("cmpnd.exporter.get_exporter", return_value=real_exporter):
                callback.on_module_start(
                    call_id="test_no_run",
                    instance=mock_instance,
                    inputs={"question": "test?"},
                )
                assert real_exporter.flush(timeout=10)  # ships /start on its own

                callback.on_module_end(
                    call_id="test_no_run",
                    outputs={"answer": "yes"},
                )
                assert real_exporter.flush(timeout=10)  # ships the batch trace
        finally:
            real_exporter.shutdown(timeout=10)

        start_requests = [r for r in transport.requests if r.method == "POST" and r.path.endswith("/start")]
        assert len(start_requests) == 1
        assert start_requests[0].body["started_fact"]["optimization_run_id"] is None
        assert start_requests[0].body["started_fact"]["eval_run_id"] is None

        trace_requests = [r for r in transport.requests if r.method == "POST" and r.path == "/api/v1/traces"]
        assert len(trace_requests) == 1
        trace_body = trace_requests[0].body
        assert trace_body["started_fact"]["optimization_run_id"] is None
        assert trace_body["started_fact"]["eval_run_id"] is None

    def test_trace_finalizing_after_its_run_ended_keeps_the_ids_it_started_with(self):
        """A trace whose module call outlives its optimization/eval run does
        not finalize with the ids cleared — it keeps what it started with,
        because on_module_end no longer re-reads this callback's (by-then-
        cleared) active-run fields."""
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        opt_run_id = "op_test789"
        callback._active_optimization_run_id = opt_run_id
        callback._active_eval_run = EvalRunBuilder(eval_run_id="ev_test789")

        exported_traces = []
        mock_exporter = self._autospec_exporter()
        mock_exporter.export_trace.side_effect = lambda t: exported_traces.append(t)

        mock_instance = self._mock_predict_instance()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_module_start(
                call_id="test_outlives_run",
                instance=mock_instance,
                inputs={"question": "test?"},
            )

            # The run ends — e.g. the optimization/eval finished — before this
            # module call (and its trace) does.
            callback._active_optimization_run_id = None
            callback._active_eval_run = None

            callback.on_module_end(
                call_id="test_outlives_run",
                outputs={"answer": "yes"},
            )

        assert len(exported_traces) == 1
        assert exported_traces[0].started.optimization_run_id == opt_run_id
        assert exported_traces[0].started.eval_run_id == "ev_test789"


# ---------------------------------------------------------------------------
# Helper methods: _get_metric_name
# ---------------------------------------------------------------------------


class TestGetMetricName:
    """Pin _get_metric_name behavior for the extraction to callback_helpers.py."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def _make_callback(self):
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            return CmpndCallback()

    def test_regular_function(self):
        self._make_callback()

        def exact_match(example, prediction, trace=None):
            return example.answer == prediction.answer

        assert get_metric_name(exact_match) == "exact_match"

    def test_lambda(self):
        self._make_callback()

        metric = lambda ex, pred: ex.answer == pred.answer  # noqa: E731

        assert get_metric_name(metric) == "<lambda>"

    def test_callable_class(self):
        self._make_callback()

        class MyMetric:
            def __call__(self, example, prediction):
                return True

        assert get_metric_name(MyMetric()) == "MyMetric"

    def test_functools_wrapped(self):
        """Unwraps functools.wraps decorated functions."""
        import functools

        self._make_callback()

        def original_metric(ex, pred):
            return True

        @functools.wraps(original_metric)
        def wrapper(ex, pred):
            return original_metric(ex, pred)

        assert get_metric_name(wrapper) == "original_metric"

    def test_dspy_style_wrapper(self):
        """Unwraps DSPy's wrapped_metric pattern via closure inspection."""
        self._make_callback()

        def my_scorer(ex, pred):
            return True

        # Simulate DSPy's wrapping pattern
        def wrapped_metric(ex, pred, trace=None):
            return my_scorer(ex, pred)

        assert get_metric_name(wrapped_metric) == "my_scorer"

    def test_nested_wrapper(self):
        """Handles wrapper wrapping another wrapper name."""
        self._make_callback()

        def real_metric(ex, pred):
            return True

        def inner(ex, pred):
            return real_metric(ex, pred)

        def wrapper(ex, pred):
            return inner(ex, pred)

        name = get_metric_name(wrapper)
        # Accept either — the important thing is it doesn't crash
        assert name in ("real_metric", "wrapper")


# ---------------------------------------------------------------------------
# Helper methods: _infer_provider
# ---------------------------------------------------------------------------


class TestInferProvider:
    """Pin _infer_provider behavior for extraction to callback_helpers.py."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def _infer(self, model_name):
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            CmpndCallback()
        instance = mock.MagicMock()
        instance.model = model_name
        return infer_provider(instance)

    def test_openai_models(self):
        assert self._infer("gpt-4o") == "openai"
        assert self._infer("gpt-4o-mini") == "openai"
        assert self._infer("gpt-3.5-turbo") == "openai"
        assert self._infer("openai/gpt-4o") == "openai"

    def test_anthropic_models(self):
        assert self._infer("claude-3-5-sonnet-20241022") == "anthropic"
        assert self._infer("claude-sonnet-4-20250514") == "anthropic"
        assert self._infer("anthropic/claude-3-opus") == "anthropic"

    def test_google_models(self):
        assert self._infer("gemini-pro") == "google"
        assert self._infer("gemini-1.5-flash") == "google"

    def test_together_models(self):
        assert self._infer("llama-3-70b") == "together"
        assert self._infer("mistral-7b") == "together"

    def test_unknown_model(self):
        assert self._infer("some-custom-model") == "unknown"
        assert self._infer("") == "unknown"


# ---------------------------------------------------------------------------
# RLM repl_history population
# ---------------------------------------------------------------------------


class TestReplHistory:
    """Tests for repl_history population on RLM parent spans."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def _make_callback(self):
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            return CmpndCallback()

    def _make_mock_rlm(self):
        import dspy

        inst = mock.MagicMock(spec=dspy.RLM)
        inst.__class__.__name__ = "RLM"
        inst.signature = None
        inst.demos = None
        return inst

    def _make_mock_predict(self):
        import dspy

        inst = mock.MagicMock(spec=dspy.Predict)
        inst.__class__.__name__ = "Predict"
        inst.signature = None
        inst.demos = None
        return inst

    def _make_prediction(self, fields):
        import dspy

        pred = mock.MagicMock(spec=dspy.Prediction)
        pred.toDict.return_value = fields
        return pred

    def test_two_turn_rlm_populates_repl_history(self):
        """A 2-turn RLM flow populates repl_history with reasoning, code, and output."""
        from dspy.predict.rlm import REPLHistory

        callback = self._make_callback()
        exported_spans = []

        class MockExporter:
            def export_span(self, span):
                exported_spans.append(span)

            def export_trace_start(self, trace):
                pass

            def export_trace_finalize(self, trace):
                pass

        # Build REPLHistory objects as DSPy would pass them
        empty_history = REPLHistory()
        history_after_step0 = empty_history.append(
            reasoning="I should look up the weather data",
            code="weather = get_weather('today')\nprint(weather)",
            output="Sunny, 72F",
        )
        final_history = history_after_step0.append(
            reasoning="Now I have the data, submit the answer",
            code="SUBMIT('Sunny, 72F')",
            output="FINAL: {'answer': 'Sunny, 72F'}",
        )

        with mock.patch("cmpnd.exporter.get_exporter", return_value=MockExporter()):
            # 1. Start the RLM root module
            callback.on_module_start(
                call_id="rlm_root",
                instance=self._make_mock_rlm(),
                inputs={"question": "What is the weather?"},
            )

            # 2. Turn 0: PREDICT child (empty repl_history)
            callback.on_module_start(
                call_id="predict_0",
                instance=self._make_mock_predict(),
                inputs={"repl_history": empty_history},
            )
            callback.on_module_end(
                call_id="predict_0",
                outputs=self._make_prediction(
                    {
                        "reasoning": "I should look up the weather data",
                        "code": "weather = get_weather('today')\nprint(weather)",
                    }
                ),
            )

            # 3. Turn 1: PREDICT child (repl_history carries step 0's output)
            callback.on_module_start(
                call_id="predict_1",
                instance=self._make_mock_predict(),
                inputs={"repl_history": history_after_step0},
            )
            callback.on_module_end(
                call_id="predict_1",
                outputs=self._make_prediction(
                    {
                        "reasoning": "Now I have the data, submit the answer",
                        "code": "SUBMIT('Sunny, 72F')",
                    }
                ),
            )

            # 4. End the RLM root module (trajectory has all outputs)
            rlm_output = self._make_prediction({"answer": "Sunny, 72F"})
            rlm_output.trajectory = final_history
            callback.on_module_end(
                call_id="rlm_root",
                outputs=rlm_output,
            )

        # Find the RLM parent span
        rlm_spans = [s for s in exported_spans if s.span_type == SpanType.RLM]
        assert len(rlm_spans) == 1
        rlm_span = rlm_spans[0]

        # Should have 2 turns in repl_history
        history = json.loads(rlm_span.detail.attributes["repl_history"])
        assert len(history) == 2

        # Turn 0: output extracted from PREDICT 1's repl_history input
        assert history[0]["turn"] == 0
        assert history[0]["reasoning"] == "I should look up the weather data"
        assert "get_weather" in history[0]["code"]
        assert history[0]["output"] == "Sunny, 72F"

        # Turn 1: FINAL output is filtered out (it contains the entire RLM
        # result dict and would crash the notebook view)
        assert history[1]["turn"] == 1
        assert history[1]["reasoning"] == "Now I have the data, submit the answer"
        assert "SUBMIT" in history[1]["code"]
        assert "output" not in history[1]

    def test_rlm_predict_carries_previous_turn_output(self):
        """Each RLM turn's PREDICT span carries the PRIOR turn's code output as
        the rlm.prev_output attribute, so a streaming reader can fill in the
        earlier notebook cells' output mid-run instead of waiting for the whole
        trajectory at finalize (CMP-537). The first turn has no predecessor, so
        it carries none; the final turn's output resolves at finalize."""
        from dspy.predict.rlm import REPLHistory

        callback = self._make_callback()
        exported_spans = []

        class MockExporter:
            def export_span(self, span):
                exported_spans.append(span)

            def export_trace_start(self, trace):
                pass

            def export_trace_finalize(self, trace):
                pass

        empty_history = REPLHistory()
        history_after_step0 = empty_history.append(
            reasoning="look at the data",
            code="print(context)",
            output="Sunny, 72F",
        )

        with mock.patch("cmpnd.exporter.get_exporter", return_value=MockExporter()):
            callback.on_module_start(
                call_id="rlm_root",
                instance=self._make_mock_rlm(),
                inputs={"question": "What is the weather?"},
            )
            callback.on_module_start(
                call_id="predict_0",
                instance=self._make_mock_predict(),
                inputs={"repl_history": empty_history},
            )
            callback.on_module_end(
                call_id="predict_0",
                outputs=self._make_prediction({"reasoning": "look at the data", "code": "print(context)"}),
            )
            callback.on_module_start(
                call_id="predict_1",
                instance=self._make_mock_predict(),
                inputs={"repl_history": history_after_step0},
            )
            callback.on_module_end(
                call_id="predict_1",
                outputs=self._make_prediction({"reasoning": "submit now", "code": "SUBMIT('Sunny, 72F')"}),
            )

        predict_spans = [s for s in exported_spans if s.span_type == SpanType.PREDICT]
        assert len(predict_spans) == 2
        turn0, turn1 = predict_spans[0], predict_spans[1]
        # Turn 0 has no predecessor → no prev_output.
        assert "rlm.prev_output" not in turn0.detail.attributes
        # Turn 1 carries turn 0's code output.
        assert turn1.detail.attributes.get("rlm.prev_output") == "Sunny, 72F"

    def test_repl_history_empty_for_non_rlm_modules(self):
        """Non-RLM modules should not have repl_history populated."""
        callback = self._make_callback()
        exported_traces = []

        class MockExporter:
            def export_span(self, span):
                pass

            def export_trace_start(self, trace):
                pass

            def export_trace_finalize(self, trace):
                pass

            def export_trace(self, trace):
                exported_traces.append(trace)

        with mock.patch("cmpnd.exporter.get_exporter", return_value=MockExporter()):
            callback.on_module_start(
                call_id="predict_root",
                instance=self._make_mock_predict(),
                inputs={"question": "test"},
            )
            callback.on_module_end(
                call_id="predict_root",
                outputs=self._make_prediction({"answer": "yes"}),
            )

        # Predict uses batch path — spans are in trace.spans
        assert len(exported_traces) == 1
        predict_spans = [s for s in exported_traces[0].spans if s.span_type == SpanType.PREDICT]
        assert len(predict_spans) == 1
        assert "repl_history" not in predict_spans[0].detail.attributes

    def test_repl_history_serialized_in_attributes(self):
        """repl_history is serialized into the span's attributes dict."""
        import json

        callback = self._make_callback()
        exported_spans = []

        class MockExporter:
            def export_span(self, span):
                exported_spans.append(span)

            def export_trace_start(self, trace):
                pass

            def export_trace_finalize(self, trace):
                pass

        with mock.patch("cmpnd.exporter.get_exporter", return_value=MockExporter()):
            # Start RLM
            callback.on_module_start(
                call_id="rlm_root",
                instance=self._make_mock_rlm(),
                inputs={"question": "test"},
            )

            # One PREDICT turn
            callback.on_module_start(
                call_id="predict_0",
                instance=self._make_mock_predict(),
                inputs={},
            )
            callback.on_module_end(
                call_id="predict_0",
                outputs=self._make_prediction(
                    {
                        "reasoning": "think about it",
                        "code": "result = search('test')",
                    }
                ),
            )

            # End RLM
            callback.on_module_end(
                call_id="rlm_root",
                outputs=self._make_prediction({"answer": "result"}),
            )

        rlm_spans = [s for s in exported_spans if s.span_type == SpanType.RLM]
        assert len(rlm_spans) == 1

        api_dict = span_body(rlm_spans[0])
        attrs = api_dict["attributes"]
        assert "repl_history" in attrs
        history = json.loads(attrs["repl_history"])
        assert len(history) == 1
        assert history[0]["reasoning"] == "think about it"
        assert history[0]["code"] == "result = search('test')"

    def test_rlm_parent_cleaned_up_after_rlm_ends(self):
        """_rlm_parent_spans is cleaned up when the RLM module ends."""
        callback = self._make_callback()

        class MockExporter:
            def export_span(self, span):
                pass

            def export_trace_start(self, trace):
                pass

            def export_trace_finalize(self, trace):
                pass

        with mock.patch("cmpnd.exporter.get_exporter", return_value=MockExporter()):
            callback.on_module_start(
                call_id="rlm_root",
                instance=self._make_mock_rlm(),
                inputs={"question": "test"},
            )

            # RLM parent should be tracked
            assert len(callback._rlm_parent_spans) == 1

            callback.on_module_end(
                call_id="rlm_root",
                outputs=self._make_prediction({"answer": "done"}),
            )

        # Should be cleaned up
        assert len(callback._rlm_parent_spans) == 0

    def test_predict_without_reasoning_code_ignored(self):
        """PREDICT outputs without reasoning/code fields don't create repl_history entries."""
        callback = self._make_callback()
        exported_spans = []

        class MockExporter:
            def export_span(self, span):
                exported_spans.append(span)

            def export_trace_start(self, trace):
                pass

            def export_trace_finalize(self, trace):
                pass

        with mock.patch("cmpnd.exporter.get_exporter", return_value=MockExporter()):
            callback.on_module_start(
                call_id="rlm_root",
                instance=self._make_mock_rlm(),
                inputs={"question": "test"},
            )

            # PREDICT with non-RLM outputs (e.g. a plain answer)
            callback.on_module_start(
                call_id="predict_0",
                instance=self._make_mock_predict(),
                inputs={},
            )
            callback.on_module_end(
                call_id="predict_0",
                outputs=self._make_prediction({"answer": "42"}),
            )

            callback.on_module_end(
                call_id="rlm_root",
                outputs=self._make_prediction({"answer": "42"}),
            )

        rlm_spans = [s for s in exported_spans if s.span_type == SpanType.RLM]
        assert len(rlm_spans) == 1
        assert "repl_history" not in rlm_spans[0].detail.attributes

    def test_rlm_predict_inputs_thinned(self):
        """RLM PREDICT spans have repl_history stripped from inputs (O(N) not O(N²))."""
        from dspy.predict.rlm import REPLHistory

        callback = self._make_callback()
        exported_spans = []

        class MockExporter:
            def export_span(self, span):
                exported_spans.append(span)

            def export_trace_start(self, trace):
                pass

            def export_trace_finalize(self, trace):
                pass

        # Build growing REPLHistory objects
        empty_history = REPLHistory()
        history_after_step0 = empty_history.append(
            reasoning="Step 0 reasoning",
            code="x = 1",
            output="1",
        )

        with mock.patch("cmpnd.exporter.get_exporter", return_value=MockExporter()):
            callback.on_module_start(
                call_id="rlm_root",
                instance=self._make_mock_rlm(),
                inputs={"question": "test"},
            )

            # Turn 0: empty repl_history
            callback.on_module_start(
                call_id="predict_0",
                instance=self._make_mock_predict(),
                inputs={"repl_history": empty_history},
            )
            callback.on_module_end(
                call_id="predict_0",
                outputs=self._make_prediction(
                    {
                        "reasoning": "Step 0 reasoning",
                        "code": "x = 1",
                    }
                ),
            )

            # Turn 1: carries step 0's history (this is the O(N²) source)
            callback.on_module_start(
                call_id="predict_1",
                instance=self._make_mock_predict(),
                inputs={"repl_history": history_after_step0},
            )
            callback.on_module_end(
                call_id="predict_1",
                outputs=self._make_prediction(
                    {
                        "reasoning": "Step 1 reasoning",
                        "code": "y = 2",
                    }
                ),
            )

            callback.on_module_end(
                call_id="rlm_root",
                outputs=self._make_prediction({"answer": "done"}),
            )

        # PREDICT spans should have repl_history stripped
        predict_spans = [s for s in exported_spans if s.span_type == SpanType.PREDICT]
        for ps in predict_spans:
            if ps.detail.inputs:
                assert "repl_history" not in ps.detail.inputs, (
                    f"repl_history should be thinned from PREDICT inputs but found: {list(ps.detail.inputs.keys())}"
                )
            assert "rlm.subcall" not in ps.detail.attributes, "PREDICT spans are trajectory steps, not subcalls"
            assert ps.detail.attributes.get("thinned") == "true"

        # RLM parent should still have full repl_history
        rlm_spans = [s for s in exported_spans if s.span_type == SpanType.RLM]
        assert len(rlm_spans) == 1
        assert len(json.loads(rlm_spans[0].detail.attributes["repl_history"])) == 2


# ---------------------------------------------------------------------------
# Export routing: RLM streams, everything else batches
# ---------------------------------------------------------------------------


class TestExportRouting:
    """Verify that RLM traces use streaming export while other traces use batch."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def _make_callback(self):
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            return CmpndCallback()

    def _make_mock_predict(self):
        import dspy

        inst = mock.MagicMock(spec=dspy.Predict)
        inst.__class__.__name__ = "Predict"
        inst.signature = None
        inst.demos = None
        return inst

    def test_rlm_trace_is_streaming(self):
        """RLM root creates a trace with streaming=True."""
        import dspy

        if not hasattr(dspy, "RLM"):
            pytest.skip("dspy.RLM not available in this dspy version")

        callback = self._make_callback()
        mock_exporter = mock.MagicMock()

        mock_rlm = mock.MagicMock(spec=dspy.RLM)
        mock_rlm.__class__.__name__ = "RLM"
        mock_rlm.signature = None
        mock_rlm.demos = None

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_module_start(
                call_id="rlm_root",
                instance=mock_rlm,
                inputs={"question": "solve this"},
            )

        trace = get_current_trace()
        assert trace is not None
        assert trace.streaming is True
        mock_exporter.export_trace_start.assert_called_once()

    def test_predict_trace_is_not_streaming(self):
        """Predict root creates a trace with streaming=False."""
        callback = self._make_callback()
        mock_exporter = mock.MagicMock()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_module_start(
                call_id="pred_root",
                instance=self._make_mock_predict(),
                inputs={"question": "test?"},
            )

        trace = get_current_trace()
        assert trace is not None
        assert trace.streaming is False

    def test_predict_trace_emits_trace_start(self):
        """export_trace_start IS called for Predict root traces now (CMP-257 —
        every root trace, not just RLM), even though the trace is non-streaming
        and batches its spans."""
        callback = self._make_callback()
        mock_exporter = mock.MagicMock()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_module_start(
                call_id="pred_root",
                instance=self._make_mock_predict(),
                inputs={"question": "test?"},
            )

        mock_exporter.export_trace_start.assert_called_once()

    def test_predict_trace_does_not_stream_spans(self):
        """export_span is NOT called for spans in non-streaming (Predict) traces."""
        import dspy

        callback = self._make_callback()
        mock_exporter = mock.MagicMock()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_module_start(
                call_id="pred_root",
                instance=self._make_mock_predict(),
                inputs={"question": "test?"},
            )

            mock_output = mock.MagicMock(spec=dspy.Prediction)
            mock_output.toDict.return_value = {"answer": "yes"}

            callback.on_module_end(
                call_id="pred_root",
                outputs=mock_output,
            )

        # No individual span export for batch traces
        mock_exporter.export_span.assert_not_called()

    def test_predict_trace_exports_complete_trace(self):
        """Non-streaming traces call export_trace (not export_trace_finalize)."""
        import dspy

        callback = self._make_callback()
        mock_exporter = mock.MagicMock()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_module_start(
                call_id="pred_root",
                instance=self._make_mock_predict(),
                inputs={"question": "test?"},
            )

            mock_output = mock.MagicMock(spec=dspy.Prediction)
            mock_output.toDict.return_value = {"answer": "yes"}

            callback.on_module_end(
                call_id="pred_root",
                outputs=mock_output,
            )

        mock_exporter.export_trace.assert_called_once()
        mock_exporter.export_trace_finalize.assert_not_called()

        # The exported trace carries its spans
        trace = mock_exporter.export_trace.call_args[0][0]
        assert len(trace.spans) == 1  # The root Predict span

    def test_rlm_trace_uses_streaming_path(self):
        """RLM traces should use streaming: trace_start, export_span, trace_finalize."""
        import dspy

        RLM = getattr(dspy, "RLM", None)
        if RLM is None:
            pytest.skip("dspy.RLM not available")

        callback = self._make_callback()
        mock_exporter = mock.MagicMock()

        instance = mock.MagicMock(spec=RLM)
        instance.__class__.__name__ = "RLM"
        instance.signature = None
        instance.demos = None

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_module_start(
                call_id="call-rlm",
                instance=instance,
                inputs={"question": "solve this"},
            )
            callback.on_module_end(
                call_id="call-rlm",
                outputs=None,
            )

        # Should have used streaming path
        mock_exporter.export_trace_start.assert_called_once()
        mock_exporter.export_trace_finalize.assert_called_once()
        # Should NOT have used batch path
        mock_exporter.export_trace.assert_not_called()

    def test_streaming_traces_cleaned_up(self):
        """_streaming_traces dict is cleaned up after trace finalization."""
        import dspy

        callback = self._make_callback()
        mock_exporter = mock.MagicMock()

        instance = self._make_mock_predict()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_module_start(
                call_id="call-1",
                instance=instance,
                inputs={"question": "test?"},
            )

            # Should have an entry during execution
            assert len(callback._streaming_traces) == 1

            mock_output = mock.MagicMock(spec=dspy.Prediction)
            mock_output.toDict.return_value = {"answer": "yes"}

            callback.on_module_end(
                call_id="call-1",
                outputs=mock_output,
            )

        # Should be cleaned up after finalization
        assert len(callback._streaming_traces) == 0


def _assert_structural_name(trace: Any, instance: Any) -> None:
    """The trace's program is the one its structure names: its generated name carries a
    real signature hash, not the all-zero suffix of a module the reflector could not read."""
    from cmpnd import program_naming

    assert trace.generated_name == program_naming.generated_program_name(instance)
    assert not trace.generated_name.endswith("-000000000000")
    assert not hasattr(trace, "program_signature_hash")


class TestCompositeModuleIdentity:
    def test_custom_module_gets_a_structural_generated_name(self):
        """A custom dspy.Module with Predict children gets a generated name from its structure."""
        import dspy

        from cmpnd.callback import CmpndCallback

        class ArticleWriter(dspy.Module):
            def __init__(self):
                super().__init__()
                self.bodyWriter = dspy.Predict("headline:str -> article:str")
                self.detailWriter = dspy.Predict("headline:str, article:str -> summary:str")

            def forward(self, headline: str):
                return dspy.Prediction(article="test", summary="test")

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            import cmpnd

            cmpnd.configure(api_key="test_key")
            cb = CmpndCallback()
            instance = ArticleWriter()
            trace = cb._create_trace(instance)

        _assert_structural_name(trace, instance)
        assert trace.signature_name == "ArticleWriter"
        assert len(trace.component_signatures) == 2
        names = [c["name"] for c in trace.component_signatures]
        assert "bodyWriter" in names
        assert "detailWriter" in names

    def test_custom_module_component_signatures_have_fields(self):
        """Component signatures should contain input/output field info."""
        import dspy

        from cmpnd.callback import CmpndCallback

        class MyModule(dspy.Module):
            def __init__(self):
                super().__init__()
                self.writer = dspy.Predict("topic:str -> essay:str")

            def forward(self, topic: str):
                return dspy.Prediction(essay="test")

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            import cmpnd

            cmpnd.configure(api_key="test_key")
            cb = CmpndCallback()
            instance = MyModule()
            trace = cb._create_trace(instance)

        assert len(trace.component_signatures) == 1
        comp = trace.component_signatures[0]
        assert comp["name"] == "writer"
        assert comp["inputs"] == [{"field": "topic", "type": "str"}]
        assert comp["outputs"] == [{"field": "essay", "type": "str"}]

    def test_single_signature_module_unchanged(self):
        """Predict (single signature) should still work as before — no component_signatures."""
        import dspy

        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            import cmpnd

            cmpnd.configure(api_key="test_key")
            cb = CmpndCallback()
            instance = dspy.Predict("question -> answer")
            trace = cb._create_trace(instance)

        _assert_structural_name(trace, instance)
        assert trace.component_signatures == []

    def test_custom_module_with_chain_of_thought_children(self):
        """A custom Module whose Predicts live inside ChainOfThought submodules
        (not as direct dspy.Predict attributes) should still get a structural
        generated name and component_signatures via named_predictors().

        Originally from #148 (Drew Breunig) — names the HaikuEnsemble failure
        shape called out in the bug catalog under §3 of the IR plan doc.
        """
        import dspy

        from cmpnd.callback import CmpndCallback

        class HaikuEnsemble(dspy.Module):
            def __init__(self):
                super().__init__()
                self.first = dspy.ChainOfThought("topic:str -> haiku:str")
                self.second = dspy.ChainOfThought("topic:str -> haiku:str")

            def forward(self, topic: str):
                return dspy.Prediction(haiku="test")

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            import cmpnd

            cmpnd.configure(api_key="test_key")
            cb = CmpndCallback()
            instance = HaikuEnsemble()
            trace = cb._create_trace(instance)

        _assert_structural_name(trace, instance)
        assert trace.signature_name == "HaikuEnsemble"
        assert len(trace.component_signatures) >= 2

    def test_custom_module_with_predictor_list(self):
        """A custom Module that stores Predicts in a list (ensemble pattern) should
        still get a structural generated name via named_predictors().

        Originally from #148 (Drew Breunig) — names the list-stored predictors
        failure shape from the bug catalog.
        """
        import dspy

        from cmpnd.callback import CmpndCallback

        class ListEnsemble(dspy.Module):
            def __init__(self):
                super().__init__()
                self.predictors = [
                    dspy.Predict("topic:str -> haiku:str"),
                    dspy.Predict("topic:str -> haiku:str"),
                ]

            def forward(self, topic: str):
                return dspy.Prediction(haiku="test")

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            import cmpnd

            cmpnd.configure(api_key="test_key")
            cb = CmpndCallback()
            instance = ListEnsemble()
            trace = cb._create_trace(instance)

        _assert_structural_name(trace, instance)
        assert trace.signature_name == "ListEnsemble"
        assert len(trace.component_signatures) >= 2


class TestTraceIdCorrelation:
    """CMP-291 slice 1: the root Prediction carries its trace id via
    `cmpnd.trace_id(pred)`, stamped on the plain `_cmpnd_trace_id` attribute
    so it never leaks into the dspy field store."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None

    def _make_callback(self):
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            return CmpndCallback()

    def _make_predict(self):
        import dspy

        inst = mock.MagicMock(spec=dspy.Predict)
        inst.__class__.__name__ = "Predict"
        inst.signature = None
        inst.demos = None
        return inst

    def test_root_prediction_carries_trace_id(self):
        """cmpnd.trace_id(pred) returns the root trace's id; it is NOT a field."""
        import dspy

        import cmpnd

        callback = self._make_callback()
        instance = self._make_predict()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
            callback.on_module_start(
                call_id="root",
                instance=instance,
                inputs={"question": "2+2?"},
            )
            trace = get_current_trace()
            expected_id = str(trace.trace_id)

            pred = dspy.Prediction(answer="4")
            callback.on_module_end(call_id="root", outputs=pred, exception=None)

        assert cmpnd.trace_id(pred) == expected_id
        assert pred._cmpnd_trace_id == expected_id
        # Must not leak into the dspy field store.
        assert dict(pred) == {"answer": "4"}
        assert "_cmpnd_trace_id" not in list(pred.keys())

    def test_trace_id_none_for_unstamped_prediction(self):
        """cmpnd.trace_id returns None when nothing stamped the prediction."""
        import dspy

        import cmpnd

        pred = dspy.Prediction(answer="4")
        assert cmpnd.trace_id(pred) is None

    def test_none_output_does_not_crash(self):
        """A None / exception return path must not raise when stamping."""
        callback = self._make_callback()
        instance = self._make_predict()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
            callback.on_module_start(
                call_id="root",
                instance=instance,
                inputs={"question": "fail?"},
            )
            callback.on_module_end(
                call_id="root",
                outputs=None,
                exception=ValueError("boom"),
            )

    def test_nested_module_output_not_stamped(self):
        """Only the root call stamps; a non-root child output is left alone."""
        import dspy

        import cmpnd

        callback = self._make_callback()
        root = self._make_predict()
        child = self._make_predict()

        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
            callback.on_module_start(call_id="root", instance=root, inputs={"q": "1"})
            callback.on_module_start(call_id="child", instance=child, inputs={"q": "2"})

            child_pred = dspy.Prediction(answer="child")
            callback.on_module_end(call_id="child", outputs=child_pred, exception=None)

            root_pred = dspy.Prediction(answer="root")
            callback.on_module_end(call_id="root", outputs=root_pred, exception=None)

        assert cmpnd.trace_id(child_pred) is None
        assert cmpnd.trace_id(root_pred) is not None


class TestDspyHookCoverage:
    """Every callback hook DSPy dispatches must resolve on ``CmpndCallback``.

    DSPy looks a handler up with a bare ``getattr(callback, "on_…")``. A hook we
    do not define therefore raises ``AttributeError`` on every dispatch, which
    DSPy catches and logs as a warning — the symptom a DSPy release that adds
    hooks produces for anyone running the SDK. These tests are written against
    whatever DSPy is installed, so they hold for the versions we support today
    and fail on the next release that adds a hook.
    """

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    @staticmethod
    def _hook_names() -> list[str]:
        from dspy.utils.callback import BaseCallback

        return sorted(n for n in dir(BaseCallback) if n.startswith("on_") and callable(getattr(BaseCallback, n)))

    def test_every_hook_resolves_and_is_callable(self):
        """Resolve and invoke each hook the way DSPy's dispatcher does."""
        from cmpnd.callback import CmpndCallback

        callback = CmpndCallback()
        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
            for name in self._hook_names():
                handler = getattr(callback, name)
                if name.endswith("_start"):
                    handler(call_id=uuid4().hex, instance=object(), inputs={})
                else:
                    handler(call_id=uuid4().hex, outputs=None, exception=None)

    def test_hooks_dspy_does_not_declare_still_raise(self):
        """The fallback is scoped to DSPy's own hooks, so typos stay errors."""
        from cmpnd.callback import CmpndCallback

        callback = CmpndCallback()
        for name in ("on_not_a_dspy_hook_start", "on_module_startt", "_captur_inputs"):
            with pytest.raises(AttributeError):
                getattr(callback, name)

    def test_dspy_dispatch_logs_no_warning(self, caplog):
        """The user-visible symptom: DSPy warns once per dispatch it cannot resolve."""
        import dspy
        from dspy.utils.callback import BaseCallback

        if not hasattr(BaseCallback, "on_compile_start"):
            pytest.skip("this DSPy has no optimizer compile hooks")

        from cmpnd.callback import CmpndCallback

        class _NoopOptimizer(dspy.teleprompt.Teleprompter):
            def compile(self, student, **kwargs):
                return student

        callback = CmpndCallback()
        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=None),
            dspy.context(callbacks=[callback]),
            caplog.at_level("WARNING", logger="dspy.utils.callback"),
        ):
            _NoopOptimizer().compile(dspy.Predict("q -> a"))

        assert caplog.records == []
