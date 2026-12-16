"""The SDK stores an lm15 typed prompt once and names it everywhere else.

DSPy with lm15 prompts renders a typed ``Prompt`` (``outputs.system`` and
``outputs.messages``) and calls the LM with a ``Request`` whose ``prompt.system``
and ``prompt.messages`` hold the same values. No DSPy in the test matrix renders
that shape, so these tests drive the callback hooks with the serialized values
such a DSPy hands them, in the shapes ``tests/lm15_prompts/`` recorded. The SDK
serializes every hook value before it compares or stores it, so a dict here is
what the SDK sees from the dataclasses.

Every stored body is resolved with the SDK's resolver,
``cmpnd.resolve_references``.
"""

from __future__ import annotations

import dataclasses
import json
import typing
from unittest import mock

import pytest

pytest.importorskip("dspy")

import dspy
from dspy.utils import dummies

from cmpnd import configuration, context, models, references
from cmpnd import resolve_references as _resolve_refs
from tests import _traced_run


@pytest.fixture(autouse=True)
def _configured():
    configuration.configure(api_key="test_key", endpoint="http://localhost:8000")
    yield
    context.clear_context()
    configuration._config = None


SYSTEM = "Your input fields are:\n1. `question` (str)\n2. `history` (str)\n" + "Write code, one step a turn. " * 50
HEAD = "<question>\nHow many rows?\n</question>\n<history>\n"


def _step(i: int) -> str:
    return f"=== Step {i} ===\n" + "rows = load(); print(len(rows))\n" * 40


def _history(turn: int) -> str:
    return HEAD + "".join(_step(i) for i in range(turn))


def _message(text: str) -> dict[str, typing.Any]:
    return {"role": "user", "parts": [{"text": text, "type": "text"}]}


def _prompt(turn: int, system: typing.Any = SYSTEM) -> dict[str, typing.Any]:
    """A typed ``Prompt`` as an adapter's ``format`` hook returns it, serialized without null or empty fields."""
    return {"messages": [_message(_history(turn))], "system": system}


def _request(rendered: dict[str, typing.Any], **options: typing.Any) -> dict[str, typing.Any]:
    """An LM call's hook inputs for an lm15 ``Request`` built from ``rendered``, serialized."""
    prompt = {
        "model": "openai/gpt-4o-mini",
        "messages": rendered["messages"],
        "system": rendered["system"],
        "tools": [],
        "config": {"max_tokens": 1000, "temperature": 0.0},
    }
    return {"prompt": prompt, "options": options, "cache": None, "rollout_id": None}


def _run(
    turns: list[tuple[dict[str, typing.Any], list[dict[str, typing.Any]]]], **callback_kwargs: typing.Any
) -> list[dict[str, typing.Any]]:
    """Drive one trace: a root module, then per turn one predictor call that renders
    ``rendered`` and makes an LM call for each entry of its request list."""
    callback = _traced_run.make_callback(**callback_kwargs)
    exp = _traced_run.CaptureExporter()
    predictor = dspy.Predict("question, history -> code")
    adapter = dspy.ChatAdapter()
    lm = dummies.DummyLM([])
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exp):
        callback.on_module_start(call_id="root", instance=dspy.Module(), inputs={"question": "How many rows?"})
        for t, (rendered, requests) in enumerate(turns):
            callback.on_module_start(call_id=f"predict-{t}", instance=predictor, inputs={"question": "How many rows?"})
            callback.on_adapter_format_start(
                call_id=f"format-{t}", instance=adapter, inputs={"signature": "question, history -> code", "demos": []}
            )
            callback.on_adapter_format_end(call_id=f"format-{t}", outputs=rendered, exception=None)
            for c, request in enumerate(requests):
                callback.on_lm_start(call_id=f"lm-{t}-{c}", instance=lm, inputs=request)
                callback.on_lm_end(call_id=f"lm-{t}-{c}", outputs={"message": _message("print(42)")}, exception=None)
            callback.on_module_end(call_id=f"predict-{t}", outputs={"code": "print(42)"}, exception=None)
        callback.on_module_end(call_id="root", outputs={"code": "print(42)"}, exception=None)
    return exp.wire()


def _same_as(span: dict[str, typing.Any], key: str) -> dict[str, typing.Any]:
    return references.same_as(span["span_id"], "outputs", [key])


# ---------------------------------------------------------------------------
# The LM call names the adapter's output
# ---------------------------------------------------------------------------


def test_a_typed_lm_call_names_the_adapter_system_and_messages():
    rendered = _prompt(1)
    wire = _run([(rendered, [_request(rendered)])])
    (fmt,) = _traced_run.of_type(wire, "adapter_format")
    (lm,) = _traced_run.of_type(wire, "lm_call")

    assert fmt["outputs"] == rendered
    assert lm["inputs"]["prompt"]["system"] == _same_as(fmt, "system")
    assert lm["inputs"]["prompt"]["messages"] == _same_as(fmt, "messages")
    assert lm["inputs"]["prompt"]["model"] == "openai/gpt-4o-mini"
    assert lm["inputs"]["prompt"]["config"] == {"max_tokens": 1000, "temperature": 0.0}
    assert _resolve_refs.Resolver(wire).field(lm["span_id"], "inputs") == _request(rendered)


def test_a_changed_message_keeps_its_copy_and_the_system_stays_a_reference():
    rendered = _prompt(1)
    changed = {**rendered, "messages": [*rendered["messages"], _message("One more thing.")]}
    wire = _run([(rendered, [_request(changed)])])
    (fmt,) = _traced_run.of_type(wire, "adapter_format")
    (lm,) = _traced_run.of_type(wire, "lm_call")

    assert lm["inputs"]["prompt"]["system"] == _same_as(fmt, "system")
    assert lm["inputs"]["prompt"]["messages"] == changed["messages"]


def test_a_prompt_unlike_the_rendering_is_copied_in_full():
    rendered = _prompt(1)
    other = _prompt(2, system="Another system prompt.")
    wire = _run([(rendered, [_request(other)])])
    (lm,) = _traced_run.of_type(wire, "lm_call")

    assert lm["inputs"] == _request(other)


def test_each_lm_call_from_one_rendering_gets_references():
    rendered = _prompt(1)
    wire = _run([(rendered, [_request(rendered), _request(rendered)])])
    (fmt,) = _traced_run.of_type(wire, "adapter_format")
    lms = _traced_run.of_type(wire, "lm_call")

    assert len(lms) == 2
    for lm in lms:
        assert lm["inputs"]["prompt"]["messages"] == _same_as(fmt, "messages")


def test_an_lm_call_without_a_rendering_keeps_its_prompt():
    """An LM call no adapter rendered for, such as an RLM ``llm_query``, stores its prompt."""
    rendered = _prompt(1)
    wire = _run([({"result": "not a prompt"}, [_request(rendered)])])
    (lm,) = _traced_run.of_type(wire, "lm_call")

    assert lm["inputs"] == _request(rendered)


def test_a_truncated_rendering_keeps_the_lm_calls_copy():
    rendered = _prompt(1)
    wire = _run([(rendered, [_request(rendered)])], max_output_field_size=600)
    (lm,) = _traced_run.of_type(wire, "lm_call")

    assert "_same_as" not in json.dumps(lm["inputs"]["prompt"]["messages"])


# ---------------------------------------------------------------------------
# Each turn stores only its new text
# ---------------------------------------------------------------------------


def _turns(n: int) -> list[tuple[dict[str, typing.Any], list[dict[str, typing.Any]]]]:
    return [(_prompt(t), [_request(_prompt(t))]) for t in range(1, n + 1)]


def test_the_system_and_history_extend_the_previous_turn():
    wire = _run(_turns(3))
    fmts = _traced_run.of_type(wire, "adapter_format")

    for previous, fmt in zip(fmts, fmts[1:]):
        system = fmt["outputs"]["system"]
        assert system == references.extends(SYSTEM, SYSTEM, references.ref(previous["span_id"], "outputs", ["system"]))
        assert system["_suffix"] == ""
        text = fmt["outputs"]["messages"][0]["parts"][0]["text"]
        assert text["_extends"] == references.ref(previous["span_id"], "outputs", ["messages", 0, "parts", 0, "text"])
    resolver = _resolve_refs.Resolver(wire)
    for t, fmt in enumerate(fmts, start=1):
        assert resolver.field(fmt["span_id"], "outputs") == _prompt(t)


def test_a_typed_trace_grows_linearly_with_its_turns():
    wire = _run(_turns(10))
    fmts = _traced_run.of_type(wire, "adapter_format")
    late = [_traced_run.wire_bytes(fmt) for fmt in fmts[3:]]

    assert max(late) - min(late) < 200
    assert max(late) < len(_history(10)) / 4


def test_a_cut_text_is_never_a_base():
    """A turn whose new text overflows the budget is cut, and no later turn extends it."""
    turns = _turns(4)
    huge = HEAD + _step(0) + "x" * 20_000
    turns[1] = (_prompt(1) | {"messages": [_message(huge)]}, [_request(_prompt(1) | {"messages": [_message(huge)]})])
    wire = _run(turns, max_output_field_size=12_000)
    fmts = _traced_run.of_type(wire, "adapter_format")

    for fmt in fmts:
        for _, env in _resolve_refs.envelopes(fmt["outputs"]):
            if "_extends" in env:
                assert env["_extends"]["span_id"] != fmts[1]["span_id"] or env["_extends"]["path"] == ["system"]
    resolver = _resolve_refs.Resolver(wire)
    for t, fmt in ((3, fmts[2]), (4, fmts[3])):
        assert resolver.field(fmt["span_id"], "outputs") == _prompt(t)


def test_a_system_made_of_parts_is_named_but_not_extended():
    parts = [{"text": SYSTEM, "type": "text"}]
    turns = [(_prompt(t, system=parts), [_request(_prompt(t, system=parts))]) for t in (1, 2)]
    wire = _run(turns)
    fmts = _traced_run.of_type(wire, "adapter_format")
    lms = _traced_run.of_type(wire, "lm_call")

    assert fmts[1]["outputs"]["system"] == parts
    assert lms[1]["inputs"]["prompt"]["system"] == _same_as(fmts[1], "system")


# ---------------------------------------------------------------------------
# lm15 objects serialize without their null and empty fields
# ---------------------------------------------------------------------------


def _lm15() -> typing.Any:
    try:
        from dspy import lm15
    except ImportError:  # DSPy < 3.4 has no lm15 types.
        pytest.skip("needs DSPy>=3.4 (dspy.lm15)")
    return lm15


def test_an_lm15_request_drops_its_null_and_empty_fields():
    lm15 = _lm15()
    request = lm15.Request(
        model="openai/gpt-4o-mini",
        messages=(lm15.Message.user("How many rows?"),),
        system="Answer.",
        config=lm15.Config(max_tokens=1000, temperature=0.0, seed=0, store=False),
    )

    assert models._safe_serialize(request) == {
        "model": "openai/gpt-4o-mini",
        "messages": [{"role": "user", "parts": [{"text": "How many rows?", "type": "text"}]}],
        "system": "Answer.",
        "config": {"max_tokens": 1000, "temperature": 0.0, "seed": 0, "store": False},
    }


def test_an_lm15_response_keeps_its_provider_data():
    lm15 = _lm15()
    response = lm15.Response(
        id=None,
        model="openai/gpt-4o-mini",
        message=lm15.Message.assistant("print(42)"),
        finish_reason="stop",
        usage=lm15.Usage(input_tokens=12, output_tokens=3),
        provider_data={"system_fingerprint": None, "object": "chat.completion"},
    )
    stored = models._safe_serialize(response)

    assert stored["usage"] == {"input_tokens": 12, "output_tokens": 3, "total_tokens": 15}
    assert stored["provider_data"] == {"system_fingerprint": None, "object": "chat.completion"}
    assert "id" not in stored and "logprobs" not in stored and "adaptations" not in stored


def test_other_dataclasses_keep_their_null_fields():
    @dataclasses.dataclass
    class Row:
        name: str
        note: str | None = None
        tags: list[str] = dataclasses.field(default_factory=list)

    assert models._safe_serialize(Row("a")) == {"name": "a", "note": None, "tags": []}


def test_real_lm15_messages_on_both_sides_still_match():
    """The adapter's messages and the Request's serialize alike, so the LM call names them."""
    lm15 = _lm15()
    messages = (lm15.Message.user(_history(1)),)
    rendered = {"system": SYSTEM, "messages": messages}
    request = {
        "prompt": lm15.Request(model="openai/gpt-4o-mini", messages=messages, system=SYSTEM),
        "options": {},
        "cache": None,
        "rollout_id": None,
    }
    wire = _run([(rendered, [request])])
    (fmt,) = _traced_run.of_type(wire, "adapter_format")
    (lm,) = _traced_run.of_type(wire, "lm_call")

    assert "continuation" not in json.dumps(fmt["outputs"])
    assert lm["inputs"]["prompt"] == {
        "model": "openai/gpt-4o-mini",
        "messages": _same_as(fmt, "messages"),
        "system": _same_as(fmt, "system"),
    }


@pytest.mark.parametrize("key", ["messages", "system"])
def test_typed_prompt_references_preserve_json_scalar_types(key):
    rendered = _prompt(1)
    rendered[key] = [{"value": True}]
    changed = {**rendered, key: [{"value": 1}]}
    wire = _run([(rendered, [_request(changed)])])
    (lm,) = _traced_run.of_type(wire, "lm_call")
    assert type(lm["inputs"]["prompt"][key][0]["value"]) is int


@pytest.mark.parametrize("append_first", [False, True])
def test_growing_text_after_shared_messages_fits_the_field_budget(append_first: bool):
    first = _message("intro" * 80)
    prompts = [{"messages": [first, _message("x" * n)], "system": "short"} for n in (1400, 2100, 2800, 3500)]
    if append_first:
        prompts.insert(0, {"messages": [first], "system": "short"})
    wire = _run(
        [(prompt, [_request(prompt)]) for prompt in prompts], max_output_field_size=2200, max_input_field_size=2200
    )
    formats = _traced_run.of_type(wire, "adapter_format")
    lms = _traced_run.of_type(wire, "lm_call")
    resolver = _resolve_refs.Resolver(wire, memo_chars=0)
    for prompt, fmt, lm in zip(prompts, formats, lms, strict=True):
        assert resolver.field(fmt["span_id"], "outputs") == prompt
        assert resolver.field(lm["span_id"], "inputs") == _request(prompt)
    messages = formats[-1]["outputs"]["messages"]
    assert messages["_prefix_items"] == 1
    assert messages["_items"][0]["parts"][0]["text"]["_prefix_chars"] == 2800
