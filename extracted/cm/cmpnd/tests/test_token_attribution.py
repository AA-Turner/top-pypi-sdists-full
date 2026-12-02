"""Each LM call's tokens land on exactly one span: its own LM call span.

A trace's token total is the sum over its spans, both in the SDK's own trace
roll-up and in serve's trace fold. A module span that also carried the usage of
the LM calls beneath it would count every call once per enclosing module.

These tests run real DSPy modules over the in-process fake provider, with DSPy's
``track_usage`` on so each ``Prediction`` reports its LM usage, and check what
the callback hands the exporter.
"""

from __future__ import annotations

from typing import Any
from unittest import mock

import pytest

dspy = pytest.importorskip("dspy")
litellm = pytest.importorskip("litellm")

from cmpnd import configure, shutdown_exporter  # noqa: E402
from cmpnd.callback import CmpndCallback  # noqa: E402
from cmpnd.context import clear_context  # noqa: E402
from cmpnd.models import SpanType  # noqa: E402
from tests.e2e import fake_lm  # noqa: E402


class _RecordingExporter:
    def __init__(self) -> None:
        self.traces: list[Any] = []

    def export_trace_start(self, trace: Any) -> None:
        pass

    def export_trace_finalize(self, trace: Any) -> None:
        self.traces.append(trace)

    def export_span(self, span: Any) -> None:
        pass

    def export_trace(self, trace: Any) -> None:
        self.traces.append(trace)


@pytest.fixture
def traced():
    """Run a callable under the cmpnd callback and return the exported trace."""
    saved_providers = list(litellm.custom_provider_map)
    fake_lm.register()
    configure(api_key="test_key")
    exporter = _RecordingExporter()

    def run(program: Any, **kwargs: Any) -> Any:
        with (
            mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exporter),
            mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True),
        ):
            callback = CmpndCallback()
            lm = dspy.LM(fake_lm.FAKE_MODEL, cache=False)
            with dspy.context(lm=lm, callbacks=[callback], track_usage=True):
                prediction = program(**kwargs)
        # The fixture only matters if DSPy really reported usage on the Prediction.
        assert prediction.get_lm_usage(), "track_usage did not attach LM usage"
        assert len(exporter.traces) == 1
        return exporter.traces[0]

    yield run

    litellm.custom_provider_map = saved_providers
    clear_context()
    import cmpnd.configuration

    cmpnd.configuration._config = None
    shutdown_exporter()


def _spans(trace: Any) -> list[Any]:
    return list(trace.spans)


def _lm_spans(trace: Any) -> list[Any]:
    return [s for s in _spans(trace) if s.span_type == SpanType.LM_CALL]


def _assert_tokens_only_on_lm_calls(trace: Any) -> None:
    for span in _spans(trace):
        if span.span_type == SpanType.LM_CALL:
            continue
        assert (
            span.detail.prompt_tokens,
            span.detail.completion_tokens,
            span.detail.total_tokens,
            span.detail.cached_prompt_tokens,
        ) == (
            0,
            0,
            0,
            0,
        ), f"{span.span_type} span carries tokens"
        assert span.detail.reasoning_tokens is None
        assert span.detail.cache_write_tokens is None


def test_module_over_one_lm_call_counts_the_call_once(traced):
    trace = traced(dspy.Predict("text -> sentiment"), text="I love it")

    [lm_span] = _lm_spans(trace)
    assert lm_span.detail.prompt_tokens > 0
    assert lm_span.detail.completion_tokens > 0
    _assert_tokens_only_on_lm_calls(trace)
    assert trace.prompt_tokens == lm_span.detail.prompt_tokens
    assert trace.completion_tokens == lm_span.detail.completion_tokens
    assert trace.total_tokens == lm_span.detail.total_tokens


def test_nested_modules_count_each_call_once(traced):
    """ChainOfThought wraps a Predict: two module spans over one LM call."""
    trace = traced(dspy.ChainOfThought("question -> answer"), question="What is 2 + 2?")

    lm_spans = _lm_spans(trace)
    assert len(lm_spans) == 1
    assert len([s for s in _spans(trace) if s.span_type != SpanType.LM_CALL]) >= 2
    _assert_tokens_only_on_lm_calls(trace)
    assert trace.prompt_tokens == sum(s.detail.prompt_tokens for s in lm_spans)
    assert trace.completion_tokens == sum(s.detail.completion_tokens for s in lm_spans)
    assert trace.total_tokens == sum(s.detail.total_tokens for s in lm_spans)
