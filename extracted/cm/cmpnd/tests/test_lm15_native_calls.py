"""LM calls DSPy answers through its lm15 engines, driven end to end.

DSPy 3.4 runs an LM call through an engine that returns an lm15 ``Response``,
and the history entry the callback reads holds that ``Response`` rather than a
provider's chat or Responses object. The ``Response`` is a slots dataclass with
a top-level ``finish_reason`` in lm15's own vocabulary, and a DSPy cache hit on
this path leaves the entry's ``usage`` empty with nothing on the entry or the
``Response`` saying it was a hit.

These drive a real ``dspy.Predict`` over DSPy's own ``DummyLM``, which on 3.4
answers through ``DummyEngine`` and so takes the same native path a provider
call does. No shape is hand-built: if DSPy changes what the entry holds, these
see it.
"""

from __future__ import annotations

from typing import Any
from unittest import mock

import pytest

from cmpnd.configuration import configure
from cmpnd.context import clear_context

dspy = pytest.importorskip("dspy")

try:
    from dspy.clients.engines.dummy_engine import DummyEngine
    from dspy.lm15 import Response
except ImportError:  # DSPy < 3.4 answers DummyLM without an lm15 engine.
    pytest.skip("needs DSPy>=3.4 (lm15 engines)", allow_module_level=True)

from dspy.utils.dummies import DummyLM  # noqa: E402

from cmpnd_ingest.bodies import span_body  # noqa: E402
from tests.test_eval_trace_grouping import RecordingExporter  # noqa: E402


class QA(dspy.Signature):
    """Answer the question."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


@pytest.fixture(autouse=True)
def _sdk_configured():
    configure(api_key="test_key", endpoint="http://localhost:8000")
    yield
    clear_context()
    import cmpnd.configuration
    from cmpnd.exporter import shutdown_exporter

    cmpnd.configuration._config = None
    shutdown_exporter()


@pytest.fixture
def memory_cache():
    """DSPy's cache in memory only, empty, and restored afterwards."""
    from dspy.clients import configure_cache

    saved = dspy.cache
    configure_cache(enable_disk_cache=False, enable_memory_cache=True)
    yield
    dspy.cache = saved


class _FinishingEngine(DummyEngine):
    """``DummyEngine`` answering with a chosen lm15 finish reason."""

    def __init__(self, owner: Any, finish_reason: str) -> None:
        super().__init__(owner)
        self._finish_reason = finish_reason

    def _complete_messages(self, messages: list[dict[str, Any]]) -> Response:
        response = super()._complete_messages(messages)
        return Response(
            id=response.id,
            model=response.model,
            message=response.message,
            finish_reason=self._finish_reason,
            usage=response.usage,
        )


def _lm_spans(lm: Any, calls: int = 1) -> list[Any]:
    """Run ``Predict(QA)`` ``calls`` times on ``lm``; return every LM span, in order."""
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        callback = CmpndCallback()
    recorder = RecordingExporter()

    with (
        mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=recorder),
        dspy.context(lm=lm, callbacks=[callback]),
    ):
        for _ in range(calls):
            dspy.Predict(QA)(question="What is the capital of France?")

    spans = [s for t in recorder.traces for s in t.spans] + recorder.spans
    lm_spans = [s for s in spans if s.span_type == "lm_call"]
    assert len(lm_spans) == calls, f"expected {calls} LM spans, got {[s.name for s in spans]}"
    return sorted(lm_spans, key=lambda s: s.start_time)


def test_history_holds_an_lm15_response():
    """The premise: DummyLM's history entry carries the native ``Response``."""
    lm = DummyLM([{"answer": "Paris"}])
    _lm_spans(lm)
    assert isinstance(lm.history[-1]["response"], Response)


@pytest.mark.parametrize(
    ("native", "recorded"),
    [
        ("stop", "stop"),
        ("length", "length"),
        # lm15 names a tool-call stop in the singular; serve reads the chat word.
        ("tool_call", "tool_calls"),
        ("content_filter", "content_filter"),
    ],
)
def test_finish_reason_on_a_native_call(native: str, recorded: str):
    lm = DummyLM([{"answer": "Paris"}])
    lm._engine_spec = _FinishingEngine(lm, native)

    (span,) = _lm_spans(lm)
    assert span.detail.attributes.get("lm.finish_reason") == recorded


def test_a_dspy_cache_hit_reports_no_usage(memory_cache: None):
    """A repeated identical call is answered from DSPy's cache.

    The provider was not called, so there is no usage to report. The hit's
    usage is unreported rather than zero, and the observation says DSPy's
    cache answered.
    """
    lm = DummyLM({"capital of France": {"answer": "Paris"}})
    # DummyLM opts out of DSPy's cache so a scripted list is consumed in order.
    # This test is about the cache, so it opts back in.
    lm._cache_responses = True

    first, second = _lm_spans(lm, calls=2)

    assert lm.history[-1]["usage"] == {}, "premise: DSPy answered the second call from its cache"
    fresh = span_body(first)["lm_usage"]
    hit = span_body(second)["lm_usage"]
    assert fresh["usage_reported"] is True
    assert fresh["dspy_client_cache_hit"] is None
    assert hit["usage_reported"] is False
    assert hit["usage_raw"] is None
    assert hit["prompt_tokens"] is None
    assert hit["dspy_client_cache_hit"] is True
    # The cached answer still says why the model stopped.
    assert second.detail.attributes.get("lm.finish_reason") == "stop"
