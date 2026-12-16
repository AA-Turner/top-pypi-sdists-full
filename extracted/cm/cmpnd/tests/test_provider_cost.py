"""The cost a provider reported for an LM call, captured on its usage observation.

OpenRouter states each call's cost in USD credits as ``usage.cost`` in its chat
completions response. The SDK records that amount, and only that amount:
LiteLLM's ``response_cost`` and DSPy's own ``cost`` are catalog arithmetic, and
a DSPy cache hit spent nothing.

The DSPy >= 3.4 tests drive a real ``dspy.LM`` on DSPy's LiteLLM engine with
``litellm.completion`` answering a recorded OpenRouter response, so the
history entry and the lm15 ``Response`` are DSPy's own. The DSPy 3.3 test
hands the callback the entry that version writes: LiteLLM's ``ModelResponse``
and the usage copied from it.
"""

from __future__ import annotations

import contextvars
import math
import threading
from types import SimpleNamespace
from typing import Any
from unittest import mock

import pytest

from cmpnd.configuration import configure
from cmpnd.context import clear_context
from cmpnd_ingest.bodies import span_body

dspy = pytest.importorskip("dspy")
litellm = pytest.importorskip("litellm")

from tests.test_eval_trace_grouping import RecordingExporter  # noqa: E402

OPENROUTER_MODEL = "openrouter/anthropic/claude-haiku-4.5"

#: An OpenRouter chat completions response, as its API documents it. The cost
#: parses to the float 3.15e-05, which Python prints in exponent form.
OPENROUTER_BODY: dict[str, Any] = {
    "id": "gen-1765800000-5Fq2Zr0bTn3uWk",
    "object": "chat.completion",
    "created": 1765800000,
    "model": "anthropic/claude-haiku-4.5",
    "provider": "Anthropic",
    "choices": [
        {
            "index": 0,
            "finish_reason": "stop",
            "native_finish_reason": "end_turn",
            "message": {"role": "assistant", "content": "Paris."},
        }
    ],
    "usage": {
        "prompt_tokens": 14,
        "completion_tokens": 3,
        "total_tokens": 17,
        "cost": 0.0000315,
        "is_byok": False,
        "prompt_tokens_details": {"cached_tokens": 0},
        "cost_details": {"upstream_inference_cost": None},
        "completion_tokens_details": {"reasoning_tokens": 0},
    },
}


def _model_response(body: dict[str, Any], provider: str, response_cost: float | None = None) -> Any:
    """The ``ModelResponse`` LiteLLM returns for ``body`` from ``provider``."""
    response = litellm.ModelResponse(**body)
    hidden: dict[str, Any] = {"custom_llm_provider": provider}
    if response_cost is not None:
        hidden["response_cost"] = response_cost
    response._hidden_params = hidden
    return response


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


def _observations(lm: Any, answer: Any, calls: int = 1) -> list[dict[str, Any]]:
    """Call ``lm`` ``calls`` times with ``litellm.completion`` answering ``answer``."""
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        callback = CmpndCallback()
    recorder = RecordingExporter()
    with (
        mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=recorder),
        mock.patch.object(litellm, "completion", autospec=True, side_effect=lambda **_: answer()),
        dspy.context(callbacks=[callback]),
    ):
        for _ in range(calls):
            lm("What is the capital of France?")
    spans = [s for t in recorder.traces for s in t.spans] + recorder.spans
    lm_spans = sorted((s for s in spans if s.span_type == "lm_call"), key=lambda s: s.start_time)
    assert len(lm_spans) == calls
    return [span_body(s)["lm_usage"] for s in lm_spans]


def _litellm_lm(model: str, *, cache: bool = False) -> Any:
    try:
        return dspy.LM(model, engine="litellm", model_type="chat", cache=cache)
    except TypeError:
        pytest.skip("needs DSPy>=3.4 (engines)")


def test_an_openrouter_call_records_the_cost_openrouter_reported():
    lm = _litellm_lm(OPENROUTER_MODEL)

    (observation,) = _observations(lm, lambda: _model_response(OPENROUTER_BODY, "openrouter", 0.0000315))

    response = lm.history[-1]["response"]
    provider_usage = (getattr(response, "provider_data", None) or {}).get("usage") or {}
    carried = provider_usage.get("cost", getattr(getattr(response, "usage", None), "cost", None))
    assert carried == 0.0000315, "premise: DSPy hands the SDK OpenRouter's cost, in provider_data or in LiteLLM's usage"
    assert observation["provider_cost"] == "0.0000315"
    assert observation["provider_cost_currency"] == "USD"


def test_a_dspy_cache_hit_records_no_provider_cost(memory_cache: None):
    lm = _litellm_lm(OPENROUTER_MODEL, cache=True)

    fresh, hit = _observations(lm, lambda: _model_response(OPENROUTER_BODY, "openrouter", 0.0000315), calls=2)

    assert hit["dspy_client_cache_hit"] is True, "premise: DSPy answered the second call from its cache"
    assert fresh["provider_cost"] == "0.0000315"
    assert hit["provider_cost"] is None
    assert hit["provider_cost_currency"] is None


def test_litellms_calculated_cost_is_not_a_provider_cost():
    """OpenAI reports no cost. LiteLLM prices the call from its catalog, and DSPy
    copies that price onto the history entry; neither is what the provider
    reported."""
    body = {**OPENROUTER_BODY, "model": "gpt-4o-mini", "usage": {"prompt_tokens": 14, "completion_tokens": 3}}
    lm = _litellm_lm("openai/gpt-4o-mini")

    (observation,) = _observations(lm, lambda: _model_response(body, "openai", 0.0000039))

    assert lm.history[-1]["cost"] is not None, "premise: DSPy recorded LiteLLM's calculated cost"
    assert observation["provider_cost"] is None
    assert observation["provider_cost_currency"] is None


def test_a_cost_from_a_provider_other_than_openrouter_is_not_recorded():
    """Only OpenRouter's ``usage.cost`` is known to be a USD amount."""
    lm = _litellm_lm("openai/gpt-4o-mini")

    (observation,) = _observations(lm, lambda: _model_response(OPENROUTER_BODY, "openai"))

    assert observation["provider_cost"] is None
    assert observation["provider_cost_currency"] is None


def _costed(cost: float) -> Any:
    """An OpenRouter response that reports ``cost``."""
    body = {**OPENROUTER_BODY, "usage": {**OPENROUTER_BODY["usage"], "cost": cost}}
    return _model_response(body, "openrouter", cost)


class _ProviderTimeout(Exception):
    """The provider gave up before answering."""


def _observations_of(lm: Any, answers: list[Any]) -> list[dict[str, Any]]:
    """Call ``lm`` once per answer; an exception answer makes that call fail."""
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        callback = CmpndCallback()
    recorder = RecordingExporter()
    pending = iter(answers)

    def answer(**_: Any) -> Any:
        result = next(pending)
        if isinstance(result, Exception):
            raise result
        return result

    with (
        mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=recorder),
        mock.patch.object(litellm, "completion", autospec=True, side_effect=answer),
        dspy.context(callbacks=[callback]),
    ):
        for expected in answers:
            if isinstance(expected, Exception):
                # DSPy wraps the provider's error in its own.
                with pytest.raises(Exception, match=str(expected)):
                    lm("What is the capital of France?")
            else:
                lm("What is the capital of France?")
    spans = [s for t in recorder.traces for s in t.spans] + recorder.spans
    lm_spans = sorted((s for s in spans if s.span_type == "lm_call"), key=lambda s: s.start_time)
    assert len(lm_spans) == len(answers)
    return [span_body(s)["lm_usage"] for s in lm_spans]


def test_a_failed_call_repeats_nothing_from_the_previous_call():
    """DSPy writes no history entry for a call that raised, so the newest entry
    belongs to the call before it."""
    lm = _litellm_lm(OPENROUTER_MODEL)

    succeeded, failed = _observations_of(lm, [_costed(0.0000315), _ProviderTimeout("timed out")])

    assert len(lm.history) == 1, "premise: DSPy recorded only the call that succeeded"
    assert succeeded["provider_cost"] == "0.0000315"
    assert failed["provider_cost"] is None
    assert failed["provider_cost_currency"] is None
    assert failed["usage_reported"] is False
    assert failed["prompt_tokens"] is None
    assert failed["provider_response_id"] is None


def test_each_call_at_the_history_cap_reports_its_own_cost():
    """At ``max_history_size`` DSPy drops the oldest entry as it adds one, so the
    history's length stops changing while its entries still do."""
    lm = _litellm_lm(OPENROUTER_MODEL)

    with dspy.context(max_history_size=2):
        observations = _observations_of(
            lm, [_costed(0.25), _costed(0.5), _ProviderTimeout("timed out"), _costed(0.75), _costed(1.0)]
        )

    assert len(lm.history) == 2, "premise: the history stayed at its cap"
    assert [o["provider_cost"] for o in observations] == ["0.25", "0.5", None, "0.75", "1.0"]


class _Gate(dspy.utils.callback.BaseCallback):
    """Holds the first LM call's end callbacks until the second call has ended.

    Listed before the SDK's callback, it lets the second call record its history
    entry and end while the first call has recorded its own but not yet ended.
    """

    def __init__(self) -> None:
        self.first_call_id: str | None = None
        self.first_recorded = threading.Event()
        self.second_ended = threading.Event()

    def on_lm_start(self, call_id: str, instance: Any, inputs: dict[str, Any]) -> None:
        if self.first_call_id is None:
            self.first_call_id = call_id

    def on_lm_end(self, call_id: str, outputs: Any, exception: Exception | None = None) -> None:
        if call_id == self.first_call_id:
            self.first_recorded.set()
            assert self.second_ended.wait(10), "the second call never ended"


def _overlapping_observations(lm: Any, first: Any, second: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run two calls on ``lm`` that overlap, the second ending inside the first.

    The first call starts on its own thread. The second starts once the first
    has reached ``litellm.completion`` and has ended before the first ends. A
    ``first`` that is an exception fails the first call after the second ended;
    otherwise the first call records its history entry before the second call
    records its own, and ends after it. This is the interleaving DSPy's threaded
    ``Evaluate`` and ``dspy.Parallel`` produce on one shared LM.
    """
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        callback = CmpndCallback()
    recorder = RecordingExporter()
    gate = _Gate()
    first_answering = threading.Event()
    errors: list[BaseException] = []

    def answer(**request: Any) -> Any:
        if request["messages"][-1]["content"] == "first":
            first_answering.set()
            if isinstance(first, Exception):
                assert gate.second_ended.wait(10), "the second call never ended"
                raise first
            return first
        return second

    def run_first() -> None:
        try:
            lm("first")
        except Exception as exc:
            errors.append(exc)

    with (
        mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=recorder),
        mock.patch.object(litellm, "completion", autospec=True, side_effect=answer),
        dspy.context(callbacks=[gate, callback]),
    ):
        # DSPy's settings live in context variables, which a new thread does not inherit.
        first_thread = threading.Thread(target=contextvars.copy_context().run, args=(run_first,))
        first_thread.start()
        assert first_answering.wait(10), "the first call never reached the provider"
        if not isinstance(first, Exception):
            assert gate.first_recorded.wait(10), "the first call never recorded its entry"
        lm("second")
        gate.second_ended.set()
        first_thread.join(10)
    assert not first_thread.is_alive()
    # DSPy wraps the provider's error in its own.
    assert [str(first) in str(e) for e in errors] == ([True] if isinstance(first, Exception) else [])
    spans = [s for t in recorder.traces for s in t.spans] + recorder.spans
    first_span, second_span = sorted((s for s in spans if s.span_type == "lm_call"), key=lambda s: s.start_time)
    return span_body(first_span)["lm_usage"], span_body(second_span)["lm_usage"]


def test_a_call_that_fails_while_another_succeeds_reports_no_cost():
    """Calls on one shared LM overlap, so the newest history entry can belong to
    another call."""
    lm = _litellm_lm(OPENROUTER_MODEL)

    failed, succeeded = _overlapping_observations(lm, _ProviderTimeout("timed out"), _costed(0.5))

    assert len(lm.history) == 1, "premise: DSPy recorded only the call that succeeded"
    assert succeeded["provider_cost"] == "0.5"
    assert failed["provider_cost"] is None
    assert failed["provider_cost_currency"] is None
    assert failed["usage_reported"] is False
    assert failed["prompt_tokens"] is None
    assert failed["provider_response_id"] is None


def test_overlapping_calls_that_end_out_of_order_each_report_their_own_cost():
    lm = _litellm_lm(OPENROUTER_MODEL)

    first, second = _overlapping_observations(lm, _costed(0.25), _costed(0.5))

    assert [entry["outputs"] for entry in lm.history] == [["Paris."], ["Paris."]]
    assert [first["provider_cost"], second["provider_cost"]] == ["0.25", "0.5"]


def _dspy_33_observation(response: Any, model: str = OPENROUTER_MODEL) -> dict[str, Any]:
    """The observation for the history entry DSPy 3.3 writes for ``response``."""
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        callback = CmpndCallback()
    recorder = RecordingExporter()
    lm = mock.MagicMock(spec=dspy.LM)
    lm.__class__.__name__ = "LM"
    lm.model = model
    lm.model_type = "chat"
    lm.cache = False
    lm.kwargs = {}
    lm.history = []
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=recorder):
        callback.on_lm_start(call_id="lm1", instance=lm, inputs={})
        outputs = ["answer"]
        lm.history.append({"outputs": outputs, "model": model, "response": response, "usage": dict(response.usage)})
        callback.on_lm_end(call_id="lm1", outputs=outputs, exception=None)
    (span,) = [s for t in recorder.traces for s in t.spans] + recorder.spans
    return span_body(span)["lm_usage"]


def test_dspy_33_reads_the_cost_from_litellms_usage():
    observation = _dspy_33_observation(_model_response(OPENROUTER_BODY, "openrouter", 0.0000315))

    assert observation["provider_cost"] == "0.0000315"
    assert observation["provider_cost_currency"] == "USD"


@pytest.mark.parametrize("end_order", [("lm1", "lm2"), ("lm2", "lm1")], ids=["in_order", "out_of_order"])
def test_overlapping_calls_that_return_copies_of_equal_content_each_read_a_distinct_entry(end_order: tuple[str, str]):
    """Some clients return a copy of what their history entry holds, as DSPy's
    ``TypeSafe`` decision client and a DSPy 3.3 ``typed_lm`` LM do, so only the
    entry's content ties it to its call. Two overlapping calls that returned
    equal content each read one entry, and no entry is read twice."""
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        callback = CmpndCallback()
    recorder = RecordingExporter()
    lm = mock.MagicMock(spec=dspy.LM)
    lm.__class__.__name__ = "LM"
    lm.model = OPENROUTER_MODEL
    lm.model_type = "chat"
    lm.cache = False
    lm.kwargs = {}
    lm.history = []
    # Each call runs in a context of its own, as on its own thread.
    contexts = {call_id: contextvars.copy_context() for call_id in ("lm1", "lm2")}
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=recorder):
        for call_id, call_context in contexts.items():
            call_context.run(callback.on_lm_start, call_id=call_id, instance=lm, inputs={})
        for cost in (0.25, 0.5):
            response = _costed(cost)
            lm.history.append({"outputs": ["Paris."], "response": response, "usage": dict(response.usage)})
        for call_id in end_order:
            contexts[call_id].run(callback.on_lm_end, call_id=call_id, outputs=["Paris."], exception=None)
    spans = [s for t in recorder.traces for s in t.spans] + recorder.spans
    costs = sorted(span_body(s)["lm_usage"]["provider_cost"] for s in spans)

    assert costs == ["0.25", "0.5"]


@pytest.mark.parametrize(
    ("cost", "recorded"),
    [
        (0, "0"),
        (0.0, "0.0"),
        (1.25, "1.25"),
        (2e-05, "0.00002"),
        # Beyond the thirty fractional digits serve accepts.
        (1e-35, None),
        (-0.5, None),
        (math.nan, None),
        (math.inf, None),
        (True, None),
        ("0.0000315", None),
    ],
)
def test_only_a_finite_non_negative_number_is_recorded(cost: Any, recorded: str | None):
    body = {**OPENROUTER_BODY, "usage": {**OPENROUTER_BODY["usage"], "cost": cost}}
    response = SimpleNamespace(provider_data=body, usage=SimpleNamespace(input_tokens=14, output_tokens=3))
    from cmpnd.callback import _openrouter_cost

    lm = SimpleNamespace(model=OPENROUTER_MODEL, kwargs={})
    assert _openrouter_cost(lm, response, None) == recorded


def test_a_forked_child_claims_history_although_a_parent_thread_held_the_claims():
    """A fork keeps only the forking thread, so a claim another thread held then is never released in the child."""
    import os

    from cmpnd.callback import _HistoryClaims

    claims = _HistoryClaims()
    entry = {"outputs": ["Paris."]}
    lm = SimpleNamespace(history=[entry])
    # Hold the claims as the parent's other thread did at the fork, and mark the
    # lock as built by the parent (as test_process_local does).
    held = claims._lock._owned[1]
    held.acquire()
    claims._lock._owned = (os.getpid() - 1, held)

    got: list[Any] = []
    child = threading.Thread(target=lambda: got.append(claims.claim(lm, None, entry["outputs"])), daemon=True)
    child.start()
    child.join(timeout=2.0)
    assert not child.is_alive(), "the child's claim waited on a lock its parent's thread held at the fork"
    assert got == [entry]


def test_a_dropped_claims_store_frees_its_claims_while_the_lm_lives():
    """Each client's callback keeps its own claims, and an LM can outlive many clients.
    An entry a dropped store claimed is freed once it leaves the LM's history."""
    import gc
    import weakref

    from cmpnd.callback import _HistoryClaims

    class Entry:
        def __init__(self, outputs: list[str]) -> None:
            self.outputs = outputs

    class LM:
        def __init__(self) -> None:
            self.history: list[Entry] = []

    lm = LM()
    entry = Entry(["Paris."])
    lm.history.append(entry)
    claims = _HistoryClaims()
    assert claims.claim(lm, None, entry.outputs) is entry
    freed = weakref.ref(entry)
    lm.history.clear()
    del entry, claims
    gc.collect()
    assert freed() is None, "the LM's finalizer keeps a dropped store's claimed entries alive"
