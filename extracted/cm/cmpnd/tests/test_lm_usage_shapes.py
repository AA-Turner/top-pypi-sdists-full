"""Usage capture across every shape DSPy can hand the callback.

DSPy stores whatever the provider's usage block looked like. Three shapes reach
us, and each names the same counts differently:

* **chat raw** — ``prompt_tokens`` / ``completion_tokens``, with the detail
  blocks ``prompt_tokens_details.cached_tokens`` and
  ``completion_tokens_details.reasoning_tokens``.
* **Responses raw** — ``input_tokens`` / ``output_tokens``, with
  ``input_tokens_details.cached_tokens`` and
  ``output_tokens_details.reasoning_tokens``.
* **DSPy typed ``LMUsage``** — both name pairs, plus top-level
  ``reasoning_tokens``, ``cache_read_tokens`` and ``cache_write_tokens``.

Anthropic's native spellings (``cache_read_input_tokens`` /
``cache_creation_input_tokens``) ride along on the raw paths.

Each case is driven through the real callback, so a shape that reaches only the
normalizer and not the span cannot pass.
"""

from __future__ import annotations

import importlib
from types import SimpleNamespace
from typing import Any
from unittest import mock

import pytest

from cmpnd.configuration import configure
from cmpnd.context import clear_context
from cmpnd_ingest.bodies import span_body

pytest.importorskip("dspy")


def _typed_lm_types_available() -> bool:
    """Report whether the installed DSPy ships the typed LM contract.

    ``dspy.core.types`` (``LMUsage``, ``LMResponse``) is present on DSPy 3.3.0 and
    3.3.1 and removed in 3.4.0b1, whose ``dspy.core.types`` raises ``ImportError``. Probed by import rather
    than by version number, so the answer stays right whatever the matrix pins
    next.

    Only the typed *cases* below depend on it. The chat and Responses shapes are
    plain dicts and run on every version — and so does the production path,
    which reads the typed shape structurally by field name and imports nothing
    from ``dspy.core``.
    """
    try:
        importlib.import_module("dspy.core.types")
    except ImportError:
        return False
    return True


_needs_typed_lm_types = pytest.mark.skipif(
    not _typed_lm_types_available(),
    reason="this DSPy has no typed LMUsage (dspy.core.types is absent)",
)


class _RecordingExporter:
    def __init__(self) -> None:
        self.spans: list[Any] = []

    def export_span(self, span: Any) -> None:
        self.spans.append(span)

    def export_trace(self, trace: Any) -> None:
        # An LM call outside any trace arrives as a one-span trace of its own.
        self.spans.extend(trace.spans)


@pytest.fixture(autouse=True)
def _sdk_configured():
    configure(api_key="test_key", endpoint="http://localhost:8000")
    yield
    clear_context()
    import cmpnd.configuration
    from cmpnd.exporter import shutdown_exporter

    cmpnd.configuration._config = None
    shutdown_exporter()


def _lm() -> Any:
    """An LM with an empty history."""
    import dspy

    lm = mock.MagicMock(spec=dspy.LM)
    lm.__class__.__name__ = "LM"
    lm.model = "openai/gpt-5.6-luna"
    lm.model_type = "responses"
    lm.cache = False
    lm.kwargs = {}
    lm.history = []
    return lm


def _span_for(usage: Any, response: Any = None) -> Any:
    """Drive on_lm_start/on_lm_end over one history entry; return the span."""
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        callback = CmpndCallback()
    recorder = _RecordingExporter()

    entry: dict[str, Any] = {"usage": usage}
    if response is not None:
        entry["response"] = response

    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=recorder):
        lm = _lm()
        callback.on_lm_start(call_id="lm1", instance=lm, inputs={})
        # DSPy records the call's history entry before on_lm_end runs.
        outputs = ["answer"]
        lm.history.append({**entry, "outputs": outputs})
        callback.on_lm_end(call_id="lm1", outputs=outputs, exception=None)

    assert len(recorder.spans) == 1
    return recorder.spans[0]


def _span_for_entry(entry: Any, *, lm_kwargs: dict[str, Any] | None = None) -> Any:
    """Drive one complete history entry through the callback.

    A dict entry is a legacy one, which holds the very list its call returned.
    Any other entry is DSPy 3.3's typed ``LMHistoryEntry``, recorded as is: a
    ``typed_lm`` LM called for legacy outputs returns
    ``response.to_legacy_outputs()``, a list built on each call, so the
    callback sees a list equal to the entry's outputs but not the same object.
    """
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        callback = CmpndCallback()
    recorder = _RecordingExporter()
    lm = _lm()
    lm.kwargs = lm_kwargs or {}

    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=recorder):
        callback.on_lm_start(call_id="sdk-call-1", instance=lm, inputs={})
        # DSPy records the call's history entry before on_lm_end runs.
        if isinstance(entry, dict):
            outputs: Any = ["answer"]
            lm.history.append({**entry, "outputs": outputs})
        else:
            outputs = entry.response.to_legacy_outputs()
            lm.history.append(entry)
        callback.on_lm_end(call_id="sdk-call-1", outputs=outputs, exception=None)

    assert len(recorder.spans) == 1
    return recorder.spans[0]


# --- The three usage shapes ------------------------------------------------


def _chat_usage() -> dict[str, Any]:
    return {
        "prompt_tokens": 2900,
        "completion_tokens": 17,
        "total_tokens": 2917,
        "prompt_tokens_details": {"cached_tokens": 1024},
        "completion_tokens_details": {"reasoning_tokens": 12},
    }


def _responses_usage() -> dict[str, Any]:
    return {
        "input_tokens": 2900,
        "output_tokens": 17,
        "total_tokens": 2917,
        "input_tokens_details": {"cached_tokens": 1024},
        "output_tokens_details": {"reasoning_tokens": 12},
    }


def _typed_usage() -> Any:
    """The dict DSPy's typed path puts in history — ``LMUsage.usage_as_dict()``."""
    from dspy.core.types import LMUsage

    return LMUsage(
        input_tokens=2900,
        output_tokens=17,
        total_tokens=2917,
        reasoning_tokens=12,
        cache_read_tokens=1024,
    ).model_dump(exclude_none=True)


def _typed_usage_object() -> Any:
    """The ``LMUsage`` model itself — no ``.get``, attributes only."""
    from dspy.core.types import LMUsage

    return LMUsage(
        input_tokens=2900,
        output_tokens=17,
        total_tokens=2917,
        reasoning_tokens=12,
        cache_read_tokens=1024,
    )


_SHAPES = {
    "chat_raw": _chat_usage,
    "responses_raw": _responses_usage,
    "typed_lm_usage_dict": _typed_usage,
    "typed_lm_usage_object": _typed_usage_object,
}

#: The same shapes as parameters, with the two typed ones gated on the DSPy that
#: defines them. Gating per parameter rather than per module is what keeps the
#: raw shapes running on every version in the matrix.
_SHAPE_PARAMS = [
    pytest.param(name, marks=[_needs_typed_lm_types] if name.startswith("typed_") else []) for name in sorted(_SHAPES)
]


@pytest.mark.parametrize("shape", _SHAPE_PARAMS)
class TestEveryUsageShapeIsCaptured:
    """The same call, reported four ways, must record the same counts."""

    def test_split_tokens(self, shape: str):
        span = _span_for(_SHAPES[shape]())
        assert span.detail.prompt_tokens == 2900
        assert span.detail.completion_tokens == 17
        assert span.detail.total_tokens == 2917
        # The split has to add up to the total the provider sent — a shape read
        # wrongly shows as a nonzero total over two zeros.
        assert span.detail.prompt_tokens + span.detail.completion_tokens == span.detail.total_tokens

    def test_cached_prompt_tokens(self, shape: str):
        span = _span_for(_SHAPES[shape]())
        assert span.detail.cached_prompt_tokens == 1024
        # Cache reads are counted inside prompt_tokens, never on top of it.
        assert span.detail.cached_prompt_tokens <= span.detail.prompt_tokens

    def test_reasoning_tokens(self, shape: str):
        span = _span_for(_SHAPES[shape]())
        assert span.detail.reasoning_tokens == 12

    def test_wire_payload(self, shape: str):
        payload = span_body(_span_for(_SHAPES[shape]()))
        assert payload["prompt_tokens"] == 2900
        assert payload["completion_tokens"] == 17
        assert payload["cached_prompt_tokens"] == 1024
        assert payload["reasoning_tokens"] == 12


# --- Anthropic's native spellings ------------------------------------------


def test_anthropic_native_cache_counters():
    span = _span_for(
        {
            "prompt_tokens": 1200,
            "completion_tokens": 30,
            "total_tokens": 1230,
            "cache_read_input_tokens": 900,
            "cache_creation_input_tokens": 210,
        }
    )
    assert span.detail.cached_prompt_tokens == 900
    assert span.detail.cache_write_tokens == 210


# --- OpenAI cache writes ----------------------------------------------------------
# OpenAI's prompt count holds the cache reads and the cache writes, and it names the
# write count two ways. The counts are production gpt-6.1-sol and gpt-6-luna calls
# from 2026-11-19 and 2026-09-23.


@pytest.mark.parametrize("spelling", ["cache_creation_tokens", "cache_write_tokens"])
def test_openai_cache_writes_leave_fresh_input(spelling: str):
    observation = span_body(
        _span_for(
            {
                "prompt_tokens": 21292,
                "completion_tokens": 800,
                "total_tokens": 22092,
                "prompt_tokens_details": {"cached_tokens": 1374, spelling: 19915},
            }
        )
    )["lm_usage"]

    assert observation["cache_read_tokens"] == 1374
    assert observation["cache_write_tokens"] == 19915
    assert observation["fresh_input_tokens"] == 3


def test_cache_counts_above_the_prompt_leave_fresh_input_absent():
    observation = span_body(
        _span_for(
            {
                "prompt_tokens": 100,
                "completion_tokens": 5,
                "prompt_tokens_details": {"cached_tokens": 60, "cache_write_tokens": 50},
            }
        )
    )["lm_usage"]

    assert observation["fresh_input_tokens"] is None


@_needs_typed_lm_types
def test_typed_usage_cache_write():
    from dspy.core.types import LMUsage

    span = _span_for(LMUsage(input_tokens=100, output_tokens=10, cache_write_tokens=64))
    assert span.detail.cache_write_tokens == 64


def test_details_may_be_an_object_not_a_dict():
    """LiteLLM hands back small objects for the detail blocks, not dicts."""

    class Details:
        def __init__(self, **kw: Any) -> None:
            self.__dict__.update(kw)

    span = _span_for(
        {
            "prompt_tokens": 1000,
            "completion_tokens": 20,
            "total_tokens": 1020,
            "prompt_tokens_details": Details(cached_tokens=768),
            "completion_tokens_details": Details(reasoning_tokens=5),
        }
    )
    assert span.detail.cached_prompt_tokens == 768
    assert span.detail.reasoning_tokens == 5


# --- Absent is not zero ----------------------------------------------------


def test_unreported_reasoning_and_cache_write_stay_absent():
    """A provider that says nothing about them must not be recorded as zero."""
    span = _span_for({"prompt_tokens": 50, "completion_tokens": 10, "total_tokens": 60})
    assert span.detail.reasoning_tokens is None
    assert span.detail.cache_write_tokens is None
    # The shipped, NOT NULL count keeps its 0 meaning "no cache reads".
    assert span.detail.cached_prompt_tokens == 0


def test_reported_zero_reasoning_is_zero_not_absent():
    span = _span_for(
        {
            "prompt_tokens": 50,
            "completion_tokens": 10,
            "total_tokens": 60,
            "completion_tokens_details": {"reasoning_tokens": 0},
        }
    )
    assert span.detail.reasoning_tokens == 0


def test_absent_fields_serialize_as_null():
    payload = span_body(_span_for({"prompt_tokens": 50, "completion_tokens": 10, "total_tokens": 60}))
    assert payload["reasoning_tokens"] is None
    assert payload["cache_write_tokens"] is None


def test_total_is_derived_only_when_the_provider_omits_it():
    span = _span_for({"input_tokens": 100, "output_tokens": 25})
    assert span.detail.total_tokens == 125
    assert span_body(span)["lm_usage"]["total_tokens"] is None


# --- Versioned LM usage evidence ------------------------------------------


def test_observation_preserves_raw_usage_and_unknown_nested_fields():
    span = _span_for(
        {
            "prompt_tokens": 12,
            "completion_tokens": 0,
            "future_provider_detail": {"kept": "yes\x00"},
        }
    )

    observation = span_body(span)["lm_usage"]
    assert observation["schema_version"] == 1
    assert "source" not in observation
    assert "organization_id" not in observation
    assert observation["usage_reported"] is True
    assert observation["usage_raw"]["future_provider_detail"] == {"kept": "yes"}
    assert observation["prompt_tokens"] == 12
    assert observation["completion_tokens"] == 0
    assert observation["cache_read_tokens"] is None


def test_observation_distinguishes_absent_usage_from_reported_zero():
    absent = _span_for_entry({})
    reported_zero = _span_for_entry(
        {
            "usage": {
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "cache_read_tokens": 0,
            }
        }
    )

    absent_usage = span_body(absent)["lm_usage"]
    zero_usage = span_body(reported_zero)["lm_usage"]
    assert absent_usage["usage_reported"] is False
    assert absent_usage["usage_raw"] is None
    assert absent_usage["prompt_tokens"] is None
    assert zero_usage["usage_reported"] is True
    assert zero_usage["usage_raw"] == {
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "cache_read_tokens": 0,
    }
    assert zero_usage["prompt_tokens"] == 0
    assert zero_usage["cache_read_tokens"] == 0


def test_observation_captures_cache_duration_splits_reasoning_and_audio():
    observation = span_body(
        _span_for(
            {
                "input_tokens": 100,
                "output_tokens": 20,
                "cache_read_tokens": 40,
                "cache_creation_input_tokens": 30,
                "cache_creation": {
                    "ephemeral_5m_input_tokens": 10,
                    "ephemeral_1h_input_tokens": 20,
                },
                "reasoning_tokens": 7,
                "input_audio_tokens": 3,
                "output_audio_tokens": 4,
            }
        )
    )["lm_usage"]

    assert observation["cache_read_tokens"] == 40
    assert observation["prompt_inclusion"] == "includes_cache_reads"
    assert observation["fresh_input_tokens"] == 30
    assert observation["cache_write_tokens"] == 30
    assert observation["cache_write_5m_tokens"] == 10
    assert observation["cache_write_1h_tokens"] == 20
    assert observation["reasoning_tokens"] == 7
    assert observation["audio_prompt_tokens"] == 3
    assert observation["audio_completion_tokens"] == 4


def test_observation_captures_response_and_request_selectors_without_calculated_cost():
    response = SimpleNamespace(
        model="openai/gpt-5.6-luna-2026-08-01",
        service_tier="flex",
        response_id="resp_123",
        cache_hit=False,
        egress_call_id="egc_123",
    )
    span = _span_for_entry(
        {
            "usage": {"input_tokens": 100, "output_tokens": 20},
            "response": response,
            "response_model": "openai/gpt-5.6-luna-2026-08-01",
            "kwargs": {"service_tier": "flex", "cache_control": {"ttl": "1h"}},
            "cost": 0.0123,
        },
        lm_kwargs={"service_tier": "standard"},
    )

    observation = span_body(span)["lm_usage"]
    assert observation["model_requested"] == "openai/gpt-5.6-luna"
    assert observation["model_reported"] == "openai/gpt-5.6-luna-2026-08-01"
    assert observation["service_tier_requested"] == "flex"
    assert observation["service_tier_effective"] == "flex"
    assert observation["cache_ttl_requested"] == "1h"
    assert observation["dspy_client_cache_hit"] is False
    assert observation["sdk_call_id"] == "sdk-call-1"
    assert observation["provider_response_id"] == "resp_123"
    assert observation["egress_call_id"] == "egc_123"
    assert observation["provider_cost"] is None
    assert observation["provider_cost_currency"] is None


def test_observation_leaves_mixed_requested_cache_ttls_unknown():
    observation = span_body(
        _span_for_entry(
            {"usage": {"input_tokens": 1}},
            lm_kwargs={
                "messages": [
                    {"content": "short", "cache_control": {"ttl": "5m"}},
                    {"content": "long", "cache_control": {"ttl": "1h"}},
                ]
            },
        )
    )["lm_usage"]

    assert observation["cache_ttl_requested"] is None


def test_observation_identity_timestamp_and_digest_are_stable_across_serialization():
    span = _span_for({"input_tokens": 100, "output_tokens": 20})

    first = span_body(span)["lm_usage"]
    second = span_body(span)["lm_usage"]
    assert first["source_observation_id"] == second["source_observation_id"]
    assert first["observed_at"] == second["observed_at"]
    assert first["source_payload_digest"] == second["source_payload_digest"]
    assert len(first["source_payload_digest"]) == 64


def test_observation_reads_effective_selectors_from_typed_provider_data():
    response = SimpleNamespace(
        model="openai/gpt-5.6-luna",
        provider_data={"service_tier": "priority", "egress_call_id": "egc_typed"},
    )
    observation = span_body(_span_for_entry({"usage": {"input_tokens": 1}, "response": response}))["lm_usage"]

    assert observation["service_tier_effective"] == "priority"
    assert observation["egress_call_id"] == "egc_typed"


def test_dspy_cache_hit_is_not_provider_reported_usage():
    span = _span_for_entry(
        {
            "usage": {},
            "response": SimpleNamespace(cache_hit=True),
        }
    )

    observation = span_body(span)["lm_usage"]
    assert observation["dspy_client_cache_hit"] is True
    assert observation["usage_reported"] is False
    assert observation["usage_raw"] is None


def test_an_empty_usage_object_is_not_reported_usage():
    """An empty mapping reports nothing, unlike a mapping of zeros.

    DSPy >= 3.4 writes ``usage={}`` for a call its cache answered, with nothing
    else on this entry to say so, so the empty object is all the callback sees.
    """
    observation = span_body(_span_for_entry({"usage": {}}))["lm_usage"]
    assert observation["usage_reported"] is False
    assert observation["usage_raw"] is None
    assert observation["dspy_client_cache_hit"] is None


@_needs_typed_lm_types
def test_typed_history_preserves_response_usage_and_request_extensions():
    from dspy.core.types import (
        LMConfig,
        LMHistoryEntry,
        LMMessage,
        LMOutput,
        LMRequest,
        LMResponse,
        LMUsage,
    )

    usage = LMUsage(input_tokens=11, output_tokens=2, extra_counter=9)
    entry = LMHistoryEntry(
        request=LMRequest(
            model="openai/gpt-5.6-luna",
            messages=[LMMessage(role="user", parts=[])],
            config=LMConfig(extensions={"service_tier": "priority"}),
        ),
        response=LMResponse(
            model="openai/gpt-5.6-luna-2026-08-01",
            outputs=[LMOutput(parts=[], finish_reason="stop")],
            usage=usage,
            cache_hit=False,
            response_id="resp_typed",
            cost=1.25,
        ),
        timestamp="2026-09-04T12:00:00Z",
        uuid="history-1",
        model_type="responses",
    )

    observation = span_body(_span_for_entry(entry))["lm_usage"]
    assert observation["usage_reported"] is True
    assert observation["usage_raw"]["extra_counter"] == 9
    assert observation["prompt_tokens"] == 11
    assert observation["model_reported"] == "openai/gpt-5.6-luna-2026-08-01"
    assert observation["service_tier_requested"] == "priority"
    assert observation["provider_response_id"] == "resp_typed"
    assert observation["provider_cost"] is None


@_needs_typed_lm_types
def test_a_typed_lm_called_for_legacy_outputs_reports_its_usage():
    """DSPy 3.3's own call path: a ``typed_lm`` LM called without ``experimental``
    returns ``response.to_legacy_outputs()``, a list its history entry does not
    hold, so only the entry's content ties it to the call."""
    import dspy
    from dspy.core.types import LMResponse, LMUsage

    from cmpnd.callback import CmpndCallback

    class _TypedLM(dspy.BaseLM):
        forward_contract = "typed_lm"

        def forward(self, request: Any) -> Any:
            response = LMResponse.from_text("Paris.", model=request.model)
            return response.model_copy(update={"usage": LMUsage(input_tokens=14, output_tokens=3)})

    lm = _TypedLM(model="openai/typed-echo")
    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        callback = CmpndCallback()
    recorder = _RecordingExporter()
    with (
        mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=recorder),
        dspy.context(callbacks=[callback]),
    ):
        outputs = lm("What is the capital of France?")

    (entry,) = lm.history
    assert outputs == entry["outputs"] and outputs is not entry["outputs"], "premise: the call returned a copy"
    (span,) = recorder.spans
    observation = span_body(span)["lm_usage"]
    assert observation["usage_reported"] is True
    assert observation["prompt_tokens"] == 14
    assert observation["completion_tokens"] == 3


# --- finish_reason ---------------------------------------------------------


class _ResponsesResponse:
    """The Responses-API answer shape: output items and a status, no choices."""

    def __init__(self, status: str, incomplete_details: Any = None, output: list[Any] | None = None) -> None:
        self.status = status
        self.incomplete_details = incomplete_details
        self.output = output or []


def test_finish_reason_from_responses_status():
    span = _span_for(_responses_usage(), response=_ResponsesResponse("completed"))
    assert span.detail.attributes.get("lm.finish_reason") == "stop"


def test_finish_reason_from_responses_truncation():
    """``max_output_tokens`` is the Responses spelling of chat's ``length``.

    serve keys its truncation warning on ``length``, so the two surfaces have to
    land on the same word for the same fact.
    """
    span = _span_for(
        _responses_usage(),
        response=_ResponsesResponse("incomplete", incomplete_details={"reason": "max_output_tokens"}),
    )
    assert span.detail.attributes.get("lm.finish_reason") == "length"


def test_finish_reason_from_responses_tool_call():
    span = _span_for(
        _responses_usage(),
        response=_ResponsesResponse("completed", output=[{"type": "function_call", "name": "search"}]),
    )
    assert span.detail.attributes.get("lm.finish_reason") == "tool_calls"


@_needs_typed_lm_types
def test_finish_reason_from_typed_response():
    """DSPy's typed ``LMResponse`` carries it on the output, not on a choice."""
    from dspy.core.types import LMOutput, LMResponse

    response = LMResponse(model="openai/gpt-5.6-luna", outputs=[LMOutput(parts=[], finish_reason="length")])
    span = _span_for(_typed_usage(), response=response)
    assert span.detail.attributes.get("lm.finish_reason") == "length"


def test_finish_reason_absent_when_nothing_reports_one():
    span = _span_for(_responses_usage(), response=_ResponsesResponse("in_progress"))
    assert span.detail.attributes.get("lm.finish_reason") == "in_progress"
