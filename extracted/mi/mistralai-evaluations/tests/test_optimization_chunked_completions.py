"""Chat completions whose content is a list of chunks (reasoning models) in the optimizer."""

import json
from typing import Any

import httpx
import pytest
import structlog
from mistralai.client.models import TextChunk, ThinkChunk

from mistralai.evaluations import Mistral
from mistralai.evaluations.optimization._completion import answer_text
from mistralai.evaluations.optimization.describe import _complete as describe_complete
from mistralai.evaluations.optimization.describe import _metadata_response_format
from mistralai.evaluations.optimization.reflection import LLMMutator, parse_proposal
from mistralai.evaluations.optimization.search_space import Scalar, Tunable, coerce
from mistralai.evaluations.optimization.types import Candidate, MutationRequest

_MODEL = "mistral-small-latest"
_TUNABLES = {"instruction": Tunable(seed="seed")}
_PARENT: dict[str, Scalar] = {"instruction": "parent"}


def _text(text: str) -> dict[str, Any]:
    return {"type": "text", "text": text}


def _thinking(text: str) -> dict[str, Any]:
    return {"type": "thinking", "thinking": [_text(text)]}


def _completion_body(content: str | list[dict[str, Any]] | None) -> dict[str, Any]:
    return {
        "id": "cmpl-1",
        "object": "chat.completion",
        "created": 1700000000,
        "model": _MODEL,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
    }


def _client(*contents: str | list[dict[str, Any]] | None) -> Mistral:
    """A real client whose successive chat completions return ``contents`` in order."""
    replies = iter(contents)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_completion_body(next(replies)))

    return Mistral(api_key="test-key", async_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))


def _request() -> MutationRequest:
    parent = Candidate(overrides=dict(_PARENT), gen="1", parent_id=None, aggregate=0.5)
    return MutationRequest(parent=parent, tunables=_TUNABLES)


def test_answer_text_keeps_a_plain_string() -> None:
    assert answer_text("hello") == "hello"


@pytest.mark.parametrize("content", [None, "", []])
def test_answer_text_is_empty_without_content(content: Any) -> None:
    assert answer_text(content) == ""


def test_answer_text_reads_a_text_only_list() -> None:
    assert answer_text([TextChunk(text="hello")]) == "hello"


def test_answer_text_drops_thinking() -> None:
    content = [ThinkChunk(thinking=[TextChunk(text="let me think")]), TextChunk(text="the answer")]
    assert answer_text(content) == "the answer"


def test_answer_text_joins_text_parts_in_order() -> None:
    content = [TextChunk(text='{"a": '), ThinkChunk(thinking=[TextChunk(text="hm")]), TextChunk(text="1}")]
    assert answer_text(content) == '{"a": 1}'


async def test_complete_reads_chunked_diagnosis_text() -> None:
    client = _client([_thinking("reasoning"), _text("the diagnosis")])
    mutator = LLMMutator(client, _MODEL, _MODEL)

    assert await mutator._complete(_MODEL, "system", "user") == "the diagnosis"


async def test_complete_keeps_a_plain_string_reply() -> None:
    mutator = LLMMutator(_client("plain"), _MODEL, _MODEL)

    assert await mutator._complete(_MODEL, "system", "user") == "plain"


async def test_complete_is_empty_without_content() -> None:
    mutator = LLMMutator(_client(None), _MODEL, _MODEL)

    assert await mutator._complete(_MODEL, "system", "user") == ""


async def test_chunked_proposal_changes_overrides_and_keeps_hypothesis() -> None:
    proposal = json.dumps({"hypothesis": "be more explicit", "instruction": "new"})
    client = _client(
        [_thinking("diagnose"), _text("diagnosis")],
        [_thinking("rewrite"), _text(proposal[:10]), _text(proposal[10:])],
    )
    mutator = LLMMutator(client, _MODEL, _MODEL)

    result = await mutator(_request())

    assert result.overrides == {"instruction": "new"}
    assert result.hypothesis == "be more explicit"


def test_malformed_proposal_keeps_parent_and_warns_without_leaking_content() -> None:
    reply = "secret user data, not json"

    with structlog.testing.capture_logs() as logs:
        result = parse_proposal(reply, _TUNABLES, _PARENT)

    assert result.overrides == _PARENT
    assert result.hypothesis is None
    [log] = [entry for entry in logs if entry["log_level"] == "warning"]
    assert log["reply_length"] == len(reply)
    assert "secret" not in str(log)


def test_non_object_proposal_keeps_parent_and_warns() -> None:
    with structlog.testing.capture_logs() as logs:
        result = parse_proposal("[1, 2]", _TUNABLES, _PARENT)

    assert result.overrides == _PARENT
    assert [entry["log_level"] for entry in logs] == ["warning"]


def test_empty_proposal_keeps_parent_and_warns() -> None:
    with structlog.testing.capture_logs() as logs:
        result = parse_proposal("", _TUNABLES, _PARENT)

    assert result.overrides == _PARENT
    assert [entry["log_level"] for entry in logs] == ["warning"]


def test_valid_proposal_does_not_warn() -> None:
    with structlog.testing.capture_logs() as logs:
        parse_proposal(json.dumps({"instruction": "new"}), _TUNABLES, _PARENT)

    assert logs == []


_TWO_SLOTS = {"x": Tunable(seed=1, bounds=(0, 10)), "instruction": Tunable(seed="seed")}
_TWO_SLOTS_PARENT: dict[str, Scalar] = {"x": 4, "instruction": "parent"}


_FLOAT_SLOTS = {"x": Tunable(seed=0.5, bounds=(0.0, 1.0)), "instruction": Tunable(seed="seed")}
_FLOAT_SLOTS_PARENT: dict[str, Scalar] = {"x": 0.25, "instruction": "parent"}


@pytest.mark.parametrize("bad_value", ["not-a-number", [1, 2]])
def test_wrong_typed_slot_keeps_parent_for_that_slot_and_warns_without_the_value(bad_value: Any) -> None:
    reply = json.dumps({"x": bad_value, "instruction": "new"})

    with structlog.testing.capture_logs() as logs:
        result = parse_proposal(reply, _TWO_SLOTS, _TWO_SLOTS_PARENT)

    assert result.overrides == {"x": 4, "instruction": "new"}
    [log] = [entry for entry in logs if entry["log_level"] == "warning"]
    assert log["slots"] == ["x"]
    assert "not-a-number" not in str(log)


@pytest.mark.parametrize("slot", [Tunable(seed=0.5), Tunable(seed=0.5, bounds=(0.0, 1.0)), Tunable(seed=5)])
@pytest.mark.parametrize("value", ["nan", "inf", "-inf", float("nan"), float("inf")])
def test_coerce_rejects_non_finite_numeric_values(slot: Tunable, value: Any) -> None:
    with pytest.raises(ValueError, match="not a finite number"):
        coerce(slot, value)


def test_non_finite_slot_value_keeps_parent_for_that_slot_and_warns() -> None:
    reply = '{"x": NaN, "instruction": "new"}'

    with structlog.testing.capture_logs() as logs:
        result = parse_proposal(reply, _FLOAT_SLOTS, _FLOAT_SLOTS_PARENT)

    assert result.overrides == {"x": 0.25, "instruction": "new"}
    [log] = [entry for entry in logs if entry["log_level"] == "warning"]
    assert log["slots"] == ["x"]


def test_proposal_without_tunable_value_keeps_parent_and_warns() -> None:
    with structlog.testing.capture_logs() as logs:
        result = parse_proposal(json.dumps({"hypothesis": "h"}), _TWO_SLOTS, _TWO_SLOTS_PARENT)

    assert result.overrides == _TWO_SLOTS_PARENT
    assert result.hypothesis == "h"
    [log] = [entry for entry in logs if entry["log_level"] == "warning"]
    assert "no tunable value" in log["event"]
    assert log["expected_slots"] == ["x", "instruction"]
    assert log["received_keys"] == 1


def test_proposal_with_only_null_tunables_warns() -> None:
    with structlog.testing.capture_logs() as logs:
        parse_proposal(json.dumps({"x": None}), _TWO_SLOTS, _TWO_SLOTS_PARENT)

    assert ["no tunable value" in entry["event"] for entry in logs] == [True]


def test_partial_proposal_does_not_warn() -> None:
    with structlog.testing.capture_logs() as logs:
        result = parse_proposal(json.dumps({"x": 8}), _TWO_SLOTS, _TWO_SLOTS_PARENT)

    assert result.overrides == {"x": 8, "instruction": "parent"}
    assert logs == []


async def test_describe_complete_parses_chunked_json() -> None:
    body = json.dumps({"name": "Sharper prompt", "description": "Tightens the instruction"})
    client = _client([_thinking("reasoning"), _text(body)])

    raw = await describe_complete(client, _MODEL, "system", "user", _metadata_response_format())

    assert raw == {"name": "Sharper prompt", "description": "Tightens the instruction"}
