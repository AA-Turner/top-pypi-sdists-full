"""The SDK stores each prompt once and names it everywhere else.

An ``lm_call`` span's prompt is a ``_same_as`` reference to the
``adapter_format`` output it was built from, and the adapter span under an RLM
turn drops the growing trajectory the way the turn's ``Predict`` span does. On
DSPy 3.4 and earlier the prompt is ``inputs.messages``, a list of chat messages
the adapter returns as its ``result``. From DSPy 3.5 the adapter returns a typed
prompt, and the LM call's ``inputs.prompt`` names its ``messages`` and
``system``. Serve returns the references as stored, and clients resolve them.
These tests run real DSPy programs under the real callback and resolve what
they emit with the SDK's resolver, ``cmpnd.resolve_references``; the golden
vectors pin the emitter and the resolver to one shape.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

pytest.importorskip("dspy")

import dspy
from dspy.utils.dummies import DummyLM

from cmpnd import references
from cmpnd import resolve_references as _resolve_refs
from cmpnd.configuration import configure
from cmpnd.context import clear_context
from tests import _span_reference_vectors, _traced_run
from tests.load.rlm_size_report import interpreter_output


def _referenced_spans(lm: dict[str, Any]) -> set[str]:
    """The spans an lm_call's inputs name with ``_same_as``."""
    return {env["_same_as"]["span_id"] for _, env in _resolve_refs.envelopes(lm["inputs"]) if "_same_as" in env}


@pytest.fixture(autouse=True)
def _configured():
    configure(api_key="test_key", endpoint="http://localhost:8000")
    yield
    clear_context()
    import cmpnd.configuration

    cmpnd.configuration._config = None


def _predict(adapter: Any = None, callback: Any = None) -> list[dict[str, Any]]:
    adapter = adapter or dspy.JSONAdapter()
    _, exp = _traced_run.run(
        dspy.Predict("question -> answer"),
        DummyLM([{"answer": "Paris"}], adapter=adapter),
        adapter,
        callback=callback,
        question="What is the capital of France?",
    )
    return exp.wire()


# ---------------------------------------------------------------------------
# Golden vectors shared with serve
# ---------------------------------------------------------------------------


def _vector_cases():
    return [c for c in _span_reference_vectors.load_vectors() if c.get("sdk_emits")]


@pytest.mark.parametrize("case", _vector_cases(), ids=lambda c: c["name"])
def test_the_sdk_emits_every_same_as_in_the_vectors(case):
    """Each ``_same_as`` in a case is what the SDK writes for that location."""
    for span in case["spans"]:
        for field in ("inputs", "outputs"):
            for _, env in _resolve_refs.envelopes(span.get(field)):
                if "_same_as" in env:
                    ref = env["_same_as"]
                    assert references.same_as(ref["span_id"], ref["field"], ref["path"]) == env


@pytest.mark.parametrize("case", _span_reference_vectors.load_vectors(), ids=lambda c: c["name"])
def test_the_resolver_agrees_with_the_vectors(case):
    """The SDK-side resolver the tests below lean on reads the vectors as serve does."""
    got = _resolve_refs.resolved_spans(case["spans"])
    for g, want in zip(got, case["resolved"]):
        assert g["inputs"] == want.get("inputs")
        assert g["outputs"] == want.get("outputs")


# ---------------------------------------------------------------------------
# _same_as on lm_call.inputs.messages
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("adapter_cls", [dspy.ChatAdapter, dspy.JSONAdapter, dspy.XMLAdapter], ids=lambda a: a.__name__)
def test_lm_messages_name_the_adapter_output(adapter_cls):
    wire = _predict(adapter_cls())
    (fmt,) = _traced_run.of_type(wire, "adapter_format")
    (lm,) = _traced_run.of_type(wire, "lm_call")

    if _traced_run.TYPED_PROMPTS:
        for key in ("messages", "system"):
            assert lm["inputs"]["prompt"][key] == {
                "_same_as": {"span_id": fmt["span_id"], "field": "outputs", "path": [key]}
            }
    else:
        assert lm["inputs"]["messages"] == {
            "_same_as": {"span_id": fmt["span_id"], "field": "outputs", "path": ["result"]}
        }
    resolved = _resolve_refs.Resolver(wire).field(lm["span_id"], "inputs")
    assert _traced_run.as_chat(resolved[_traced_run.PROMPT_KEY]) == _traced_run.as_chat(
        _traced_run.rendering(fmt["outputs"])
    )
    assert [m["role"] for m in _traced_run.as_chat(resolved[_traced_run.PROMPT_KEY])] == ["system", "user"]


def test_the_reference_points_backward_in_end_order():
    """The base ended, and was exported, before the referring span started."""
    wire = _predict()
    (fmt,) = _traced_run.of_type(wire, "adapter_format")
    (lm,) = _traced_run.of_type(wire, "lm_call")
    assert fmt["end_time"] <= lm["start_time"]


def test_other_lm_inputs_stay_inline():
    wire = _predict()
    (lm,) = _traced_run.of_type(wire, "lm_call")
    assert set(lm["inputs"]) - {_traced_run.PROMPT_KEY}, "the non-prompt inputs must still be recorded"
    assert "_same_as" not in json.dumps({k: v for k, v in lm["inputs"].items() if k != _traced_run.PROMPT_KEY})


@pytest.mark.skipif(
    _traced_run.TYPED_PROMPTS,
    reason="DSPy 3.5 removed lm(messages=...); test_lm15_prompt_references.py covers a typed call with no rendering",
)
def test_an_lm_call_with_no_adapter_above_it_keeps_full_messages():
    class Direct(dspy.Module):
        def forward(self, question):
            return dspy.settings.lm(messages=[{"role": "user", "content": question}])

    _, exp = _traced_run.run(Direct(), DummyLM([{"answer": "x"}]), dspy.ChatAdapter(), question="hello there")
    (lm,) = _traced_run.of_type(exp.wire(), "lm_call")
    assert lm["inputs"]["messages"] == [{"role": "user", "content": "hello there"}]


@pytest.mark.skipif(
    not hasattr(dspy.ChatAdapter, "_render_request"), reason="needs the adapter's request-rendering seam"
)
def test_messages_that_differ_from_the_adapter_output_are_copied_in_full():
    class Appending(dspy.ChatAdapter):
        def _render_request(self, lm, lm_kwargs, messages):
            return super()._render_request(lm, lm_kwargs, [*messages, {"role": "user", "content": "One more thing."}])

    adapter = Appending()
    wire = _predict(adapter)
    (lm,) = _traced_run.of_type(wire, "lm_call")
    assert isinstance(lm["inputs"]["messages"], list)
    assert lm["inputs"]["messages"][-1] == {"role": "user", "content": "One more thing."}


def test_no_reference_when_the_adapter_output_was_not_recorded():
    cb = _traced_run.make_callback(capture_outputs=False)
    wire = _predict(callback=cb)
    (lm,) = _traced_run.of_type(wire, "lm_call")
    assert not _resolve_refs.envelopes(lm["inputs"])


def test_no_reference_when_the_adapter_output_was_truncated_whole():
    """A base stored as a list envelope cannot be walked into, so the LM keeps its copy."""
    cb = _traced_run.make_callback(max_output_field_size=300)
    wire = _predict(callback=cb)
    (fmt,) = _traced_run.of_type(wire, "adapter_format")
    (lm,) = _traced_run.of_type(wire, "lm_call")
    assert "result" not in fmt["outputs"]
    assert "_same_as" not in json.dumps(lm["inputs"])


def test_one_reference_per_lm_call_when_a_predict_calls_twice():
    class Twice(dspy.Module):
        def __init__(self):
            super().__init__()
            self.p = dspy.Predict("question -> answer")

        def forward(self, question):
            self.p(question=question)
            return self.p(question=question + " again")

    adapter = dspy.JSONAdapter()
    _, exp = _traced_run.run(
        Twice(), DummyLM([{"answer": "a"}, {"answer": "b"}], adapter=adapter), adapter, question="Q?"
    )
    wire = exp.wire()
    fmts = _traced_run.of_type(wire, "adapter_format")
    lms = _traced_run.of_type(wire, "lm_call")
    assert [_referenced_spans(lm) for lm in lms] == [{f["span_id"]} for f in fmts]


# ---------------------------------------------------------------------------
# The adapter span under an RLM turn drops repl_history
# ---------------------------------------------------------------------------


def _rlm_turn_adapter_spans(wire):
    (rlm,) = _traced_run.of_type(wire, "rlm")
    turn_predicts = {
        s["span_id"] for s in _traced_run.of_type(wire, "predict") if s["parent_span_id"] == rlm["span_id"]
    }
    return [s for s in wire if s["span_type"].startswith("adapter_") and s["parent_span_id"] in turn_predicts]


@pytest.mark.parametrize("adapter_cls", [dspy.ChatAdapter, dspy.JSONAdapter], ids=lambda a: a.__name__)
def test_rlm_turn_adapter_spans_are_thinned(adapter_cls):
    _, exp = _traced_run.run_rlm(turns=3, adapter=adapter_cls())
    wire = exp.wire()
    formats = [s for s in _rlm_turn_adapter_spans(wire) if s["span_type"] == "adapter_format"]
    assert len(formats) == 4  # three turns and the extract fallback
    for fmt in formats:
        assert "repl_history" not in fmt["inputs"]["inputs"]
        assert "variables_info" in fmt["inputs"]["inputs"]
        assert fmt["attributes"]["thinned"] == "true"


def test_each_later_rlm_turn_carries_the_previous_turns_output():
    """The notebook fills a step's output from the next turn while a run streams.

    The SDK reads the output from the turn's trajectory input: ``repl_history`` on
    DSPy 3.4 and earlier, and the last ``repl_entry`` of ``history`` from DSPy 3.5.
    """
    _, exp = _traced_run.run_rlm(turns=3, output_size=200)
    wire = exp.wire()
    (rlm,) = _traced_run.of_type(wire, "rlm")
    turns = [s for s in _traced_run.of_type(wire, "predict") if s["parent_span_id"] == rlm["span_id"]][:3]
    assert "rlm.prev_output" not in turns[0]["attributes"]
    for cell, turn in enumerate(turns[1:], start=1):
        assert turn["attributes"]["rlm.prev_output"] == interpreter_output(cell, 200)
    trajectory = json.loads(rlm["attributes"]["repl_history"])
    assert [entry.get("output") for entry in trajectory[:2]] == [interpreter_output(1, 200), interpreter_output(2, 200)]


def test_a_plain_predict_adapter_span_is_not_thinned():
    wire = _predict()
    (fmt,) = _traced_run.of_type(wire, "adapter_format")
    assert "thinned" not in fmt["attributes"]
    assert fmt["inputs"]["inputs"] == {"question": "What is the capital of France?"}


def test_the_rlm_prompt_still_carries_the_history_the_lm_saw():
    """Thinning the adapter's inputs loses nothing: the rendered messages hold the history."""
    _, exp = _traced_run.run_rlm(turns=3)
    wire = exp.wire()
    resolver = _resolve_refs.Resolver(wire)
    last_lm = _traced_run.of_type(wire, "lm_call")[-2]  # the third turn's call
    # DSPy 3.4 renders the history into the last user message, and DSPy 3.5 into a
    # message per earlier turn.
    text = "\n".join(
        m["content"] for m in _traced_run.as_chat(resolver.field(last_lm["span_id"], "inputs")[_traced_run.PROMPT_KEY])
    )
    assert "turn 2: row 0" in text
    assert "turn 1: row 0" in text


# ---------------------------------------------------------------------------
# Where envelopes may appear
# ---------------------------------------------------------------------------


def _assert_envelopes_only_on_lm_and_adapter_spans(wire):
    for span in wire:
        carriers = {field for field in ("inputs", "outputs") if _resolve_refs.envelopes(span.get(field))}
        if span["span_type"] == "lm_call":
            assert carriers <= {"inputs"}
        elif span["span_type"] == "adapter_format":
            assert carriers <= {"outputs"}
        else:
            assert not carriers, (span["span_type"], span["name"])
        if span["parent_span_id"] is None:
            assert not carriers


@pytest.mark.parametrize("program", ["predict", "rlm"])
def test_envelopes_never_reach_predict_or_root_spans(program):
    """The signature examples tab, optimization dataset analysis and valset
    derivation read ``Predict`` and root-span inputs, so no envelope may land
    there. Checked on a plain Predict and on an RLM trace, whose later turns
    carry both envelope kinds."""
    wire = _predict() if program == "predict" else _traced_run.run_rlm(turns=4)[1].wire()
    assert any(_resolve_refs.envelopes(s.get("inputs")) for s in wire), "the trace must carry references"
    _assert_envelopes_only_on_lm_and_adapter_spans(wire)


# ---------------------------------------------------------------------------
# _extends: each turn's prompt as an extension of the previous one
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("case", _vector_cases(), ids=lambda c: c["name"])
def test_the_sdk_emits_every_extends_in_the_vectors(case):
    """Re-derive each ``_extends`` from the full values it stands for."""
    resolver = _resolve_refs.Resolver(case["resolved"])
    by_id = {_resolve_refs.canonical(s["span_id"]): s for s in case["resolved"]}
    for span in case["spans"]:
        for field in ("inputs", "outputs"):
            for path, env in _resolve_refs.envelopes(span.get(field)):
                if "_extends" not in env:
                    continue
                ref = env["_extends"]
                base = resolver.target(ref)
                value = _resolve_refs.walk(by_id[_resolve_refs.canonical(span["span_id"])][field], list(path))
                if "_items" in env:
                    assert references.extend_messages(base, value, ref) == env
                    continue
                assert isinstance(base, str) and isinstance(value, str)
                assert references.extends(base, value, ref) == env


def test_prefix_chars_count_code_points():
    base = "é日🙂" * 600 + "tail of the base"
    value = "é日🙂" * 600 + "ü and more 🙂"
    env = references.extends(base, value, references.ref("s", "outputs", ["result", 1, "content"]))
    assert env is not None
    assert env["_prefix_chars"] == 1800
    assert env["_suffix"] == "ü and more 🙂"
    assert base[: env["_prefix_chars"]] + env["_suffix"] == value


@pytest.mark.parametrize(
    ("base", "value"),
    [
        ("a" * 1023 + "x", "a" * 1023 + "y"),  # prefix under 1 KiB
        ("a" * 2000 + "x", "a" * 2000 + "y" * 2001),  # prefix under half the value
        ("x" + "a" * 5000, "y" + "a" * 5000),  # nothing shared at the start
    ],
    ids=["short-prefix", "under-half", "no-prefix"],
)
def test_too_little_shared_is_stored_in_full(base, value):
    assert references.extends(base, value, references.ref("s", "outputs", ["result", 1, "content"])) is None


def test_common_prefix_chars():
    assert references.common_prefix_chars("", "abc") == 0
    assert references.common_prefix_chars("abc", "abc") == 3
    assert references.common_prefix_chars("abcd", "abce") == 3
    assert references.common_prefix_chars("日本語", "日本人") == 2


def _turn_prompts(exp) -> list[list[dict[str, Any]]]:
    """The messages the LM received for each call, from DummyLM's own history."""
    return [entry["messages"] for entry in exp.lm.history]


def _resolved_lm_messages(wire) -> list[Any]:
    resolver = _resolve_refs.Resolver(wire)
    return [
        _traced_run.as_chat(resolver.field(lm["span_id"], "inputs")[_traced_run.PROMPT_KEY])
        for lm in _traced_run.of_type(wire, "lm_call")
    ]


@pytest.mark.skipif(_traced_run.TYPED_PROMPTS, reason="DSPy 3.4 renders the trajectory into one user message")
def test_each_rlm_turn_extends_the_previous_one():
    _, exp = _traced_run.run_rlm(turns=4)
    wire = exp.wire()
    turn_formats = [s for s in _rlm_turn_adapter_spans(wire) if s["span_type"] == "adapter_format"][:4]
    # Turn 1 has no predecessor. Turn 2 shares only the static prompt with it,
    # less than half of turn 2 once a 7 KB step is added, so it is stored whole.
    assert all(isinstance(f["outputs"]["result"][1]["content"], str) for f in turn_formats[:2])
    for prev, cur in zip(turn_formats[1:], turn_formats[2:]):
        env = cur["outputs"]["result"][1]["content"]
        assert set(env) == {"_extends", "_prefix_chars", "_suffix"}
        assert env["_extends"] == {"span_id": prev["span_id"], "field": "outputs", "path": ["result", 1, "content"]}
    assert _resolved_lm_messages(wire) == _turn_prompts(exp)


@pytest.mark.skipif(_traced_run.TYPED_PROMPTS, reason="DSPy 3.4 renders the trajectory into one user message")
def test_a_thirty_turn_rlm_trace_grows_linearly_and_keeps_every_prompt():
    """Before, a prompt past about 64 KiB was cut to a preview; now each turn adds one suffix."""
    _, exp = _traced_run.run_rlm(turns=30)
    wire = exp.wire()

    prompts = _turn_prompts(exp)
    assert len(json.dumps(prompts[29])) > 200_000, "the last turn's prompt must be well past the 64 KiB budget"
    resolved = _resolved_lm_messages(wire)
    assert resolved[:30] == prompts[:30], "every turn resolves to the prompt the LM received"

    formats = [s for s in _rlm_turn_adapter_spans(wire) if s["span_type"] == "adapter_format"]
    assert "_truncated" not in json.dumps([s["outputs"] for s in formats[:30]])
    # The extract fallback that ends a run at max_iters is a different predictor
    # with no rendering of its own before it, so its one prompt is stored whole
    # and, at this size, truncated like any oversized value.
    assert len(formats) == 31
    assert formats[30]["outputs"]["_type"] == "list"

    formats = formats[:30]
    sizes = [_traced_run.wire_bytes(s) for s in formats]
    # Linear: every turn after the first stores about one turn's worth, not the
    # whole history. The first turn carries the static prompt in full.
    assert max(sizes[1:]) < 2 * min(sizes[1:]), sizes
    assert sum(sizes) < 30 * max(sizes[1:]) + sizes[0], sizes


@pytest.mark.skipif(not _traced_run.TYPED_PROMPTS, reason="DSPy 3.5 renders a message per earlier turn")
def test_each_typed_rlm_turn_extends_the_previous_turns_messages():
    _, exp = _traced_run.run_rlm(turns=4)
    wire = exp.wire()
    turn_formats = [s for s in _rlm_turn_adapter_spans(wire) if s["span_type"] == "adapter_format"][:4]
    for prev, cur in zip(turn_formats[1:], turn_formats[2:]):
        extended = {
            env["_extends"]["span_id"] for _, env in _resolve_refs.envelopes(cur["outputs"]) if "_extends" in env
        }
        assert extended == {prev["span_id"]}
    assert _resolved_lm_messages(wire) == _turn_prompts(exp)


@pytest.mark.skipif(not _traced_run.TYPED_PROMPTS, reason="DSPy 3.5 renders a message per earlier turn")
def test_a_thirty_turn_typed_rlm_trace_keeps_every_prompt_in_under_half_its_size():
    """Each earlier turn's large output is a reference, so the trace stores well under the prompts' size.

    The adapter stores each turn's new messages and names the shared prefix.
    """
    _, exp = _traced_run.run_rlm(turns=30)
    wire = exp.wire()

    prompts = _turn_prompts(exp)
    resolver = _resolve_refs.Resolver(wire)
    # The extract fallback that ends the run is stored whole and, at this size, truncated.
    resolved = [
        _traced_run.as_chat(resolver.field(lm["span_id"], "inputs")[_traced_run.PROMPT_KEY])
        for lm in _traced_run.of_type(wire, "lm_call")[:30]
    ]
    assert resolved == prompts[:30], "every turn resolves to the prompt the LM received"
    assert "_truncated" not in json.dumps(
        [s["outputs"] for s in _rlm_turn_adapter_spans(wire) if s["span_type"] == "adapter_format"][:30]
    )
    stored = sum(_traced_run.wire_bytes(s) for s in wire)
    assert stored < len(json.dumps(prompts)) / 2


def test_the_committed_thirty_turn_fixture_is_what_the_sdk_emits():
    """serve's Postgres test ingests this file, so it must be the SDK's current output.

    The rendered prompts are DSPy's text, so the comparison holds only on the
    DSPy the default dependency group pins; the CI matrix's other versions skip it.
    """
    from tests import span_reference_fixture

    if dspy.__version__ != span_reference_fixture.default_dspy_version():
        pytest.skip(f"the fixture was rendered by the default group's DSPy, not {dspy.__version__}")
    fresh = span_reference_fixture.render(span_reference_fixture.build())
    span_reference_fixture.assert_current(span_reference_fixture.read_committed(), fresh)


def test_the_prompt_fixture_preserves_valid_deterministic_lm_evidence():
    import hashlib

    from tests import span_reference_fixture

    trace = json.loads(span_reference_fixture.read_committed())["trace"]
    for span in trace["spans"]:
        if span["span_type"] != "lm_call":
            continue
        usage = dict(span["lm_usage"])
        digest = usage.pop("source_payload_digest")
        assert usage["schema_version"] == 1
        assert isinstance(usage["usage_reported"], bool)
        assert usage["observed_at"] == span["end_time"]
        canonical = json.dumps(usage, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        assert digest == hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _big_fixture_text(last_value: str) -> str:
    spans: list[dict[str, Any]] = [{"name": f"span-{i}", "attributes": {"body": "x" * 4000}} for i in range(200)]
    spans[-1]["attributes"]["body"] = last_value
    return json.dumps({"trace": {"spans": spans}}, sort_keys=True) + "\n"


def test_a_stale_fixture_fails_fast_and_names_the_first_differing_span(monkeypatch):
    """pytest's string diff takes minutes on these sizes, past a CI leg's timeout."""
    import difflib
    import time

    from tests import span_reference_fixture

    def no_difflib(*_a: Any, **_k: Any) -> Any:
        raise AssertionError("difflib must not run")

    for name in ("ndiff", "unified_diff", "context_diff", "SequenceMatcher"):
        monkeypatch.setattr(difflib, name, no_difflib)

    committed = _big_fixture_text("a" * 4000)
    fresh = _big_fixture_text("a" * 3999 + "b")
    assert len(committed) > 500_000
    started = time.monotonic()
    with pytest.raises(AssertionError) as raised:
        span_reference_fixture.assert_current(committed, fresh)
    assert time.monotonic() - started < 5
    message = str(raised.value)
    assert "rlm-30-turns.json.gz" in message
    assert "span 199" in message
    assert "attributes" in message
    assert "uv run python -m tests.span_reference_fixture" in message


def test_an_identical_fixture_passes_the_staleness_check():
    from tests import span_reference_fixture

    text = _big_fixture_text("same")
    span_reference_fixture.assert_current(text, text)


def test_a_fixture_that_differs_outside_the_spans_names_the_offset():
    from tests import span_reference_fixture

    with pytest.raises(AssertionError, match=r"uv run python -m tests.*outside the spans"):
        span_reference_fixture.assert_current('{"a":1,"trace":{"spans":[]}}\n', '{"a":2,"trace":{"spans":[]}}\n')


def test_a_span_field_added_with_a_null_value_is_named():
    from tests import span_reference_fixture

    old = '{"trace":{"spans":[{"id":1}]}}\n'
    new = '{"trace":{"spans":[{"id":1,"parent":null}]}}\n'
    with pytest.raises(AssertionError, match=r"differing keys: \['parent'\]"):
        span_reference_fixture.assert_current(old, new)


def test_the_thirty_turn_fixture_resolves_to_every_prompt():
    from tests import span_reference_fixture

    doc = json.loads(span_reference_fixture.read_committed())
    resolver = _resolve_refs.Resolver(doc["trace"]["spans"])
    for call in doc["lm_calls"][:30]:
        messages = _received_messages(resolver.field(call["span_id"], "inputs"))
        assert [
            {"role": role, "content_sha256": span_reference_fixture._digest(content)} for role, content in messages
        ] == call["messages"]


def _received_messages(inputs: dict[str, Any]) -> list[tuple[str, str]]:
    """The role and text of each message an lm_call's inputs hold: a list of chat
    messages, or an lm15 ``Request`` whose prompt holds the system text and messages of
    text parts."""
    prompt = inputs.get("prompt")
    if prompt is None:
        return [(m["role"], m["content"]) for m in inputs["messages"]]
    system = [("system", prompt["system"])] if prompt.get("system") is not None else []
    return system + [(m["role"], "".join(part["text"] for part in m["parts"])) for m in prompt["messages"]]


def test_only_a_suffix_that_overflows_is_cut_and_later_turns_still_resolve():
    """A suffix larger than the budget is truncated; the next turn extends the last
    message serve can rebuild in full, so no reference is left dangling."""
    cb = _traced_run.make_callback(max_output_field_size=5_000, max_input_field_size=5_000)
    _, exp = _traced_run.run_rlm(turns=6, callback=cb, output_size=6_000)
    wire = exp.wire()
    resolved = json.dumps(_resolve_refs.resolved_spans(wire))
    assert '"_type": "reference"' not in resolved


def test_a_small_budget_no_longer_cuts_late_turns_to_a_preview():
    """With a 20 KB output budget the prompts outgrow it by turn four, and every
    turn still resolves in full because each stores only its suffix."""
    cb = _traced_run.make_callback(max_output_field_size=20_000, max_input_field_size=20_000)
    _, exp = _traced_run.run_rlm(turns=10, callback=cb)
    wire = exp.wire()
    prompts = _turn_prompts(exp)
    assert len(json.dumps(prompts[9])) > 60_000
    resolver = _resolve_refs.Resolver(wire)
    formats = [s for s in _rlm_turn_adapter_spans(wire) if s["span_type"] == "adapter_format"][:10]
    for fmt, prompt in zip(formats, prompts):
        assert _traced_run.as_chat(_traced_run.rendering(resolver.field(fmt["span_id"], "outputs"))) == prompt


@pytest.mark.skipif(not _traced_run.TYPED_PROMPTS, reason="DSPy 3.5 renders typed messages")
def test_small_rlm_turns_store_only_new_messages():
    _, exp = _traced_run.run_rlm(turns=20, output_size=800)
    wire = exp.wire()
    formats = _traced_run.of_type(wire, "adapter_format")[:20]
    assert _resolved_lm_messages(wire)[:20] == _turn_prompts(exp)[:20]
    for previous, current in zip(formats[1:], formats[2:]):
        messages = current["outputs"]["messages"]
        assert messages["_extends"] == references.ref(previous["span_id"], "outputs", ["messages"])
        assert len(messages["_items"]) == 3
    assert sum(map(_traced_run.wire_bytes, formats[10:])) < 1.25 * sum(map(_traced_run.wire_bytes, formats[:10]))


@pytest.mark.skipif(not _traced_run.TYPED_PROMPTS, reason="DSPy 3.5 uses structured history")
def test_react_snapshots_both_inputs_before_the_next_tool_call():
    def lookup() -> str:
        return "x" * 800

    adapter = dspy.ChatAdapter(use_native_function_calling=False)
    answers = [
        {"next_thought": "search", "tool_calls": dspy.ToolCalls.from_dict_list([{"name": "lookup", "args": {}}])}
        for _ in range(5)
    ]
    submit = dspy.ToolCalls.from_dict_list([{"name": "submit", "args": {"answer": "ok"}}])
    answers.append({"next_thought": "done", "tool_calls": submit})
    result, exp = _traced_run.run(
        dspy.ReAct("question -> answer", tools=[lookup], max_iters=8),
        DummyLM(answers, adapter=adapter),
        adapter,
        question="test",
    )
    wire = exp.wire()
    resolver = _resolve_refs.Resolver(wire)
    messages = result.history.model_dump(mode="json")["messages"]
    predictions = _traced_run.of_type(wire, "predict")
    formats = _traced_run.of_type(wire, "adapter_format")
    assert len(predictions) == len(formats) == 6
    for i, (prediction, fmt) in enumerate(zip(predictions, formats)):
        # An optimization example contains the Predict inputs alone. Readers
        # must recover the turn without any other span from the trace.
        assert prediction["inputs"]["history"]["messages"] == messages[:i]
        if i >= 2:
            assert fmt["inputs"]["inputs"]["history"]["messages"]["_prefix_items"] == i - 1
        assert resolver.field(fmt["span_id"], "inputs")["inputs"]["history"]["messages"] == messages[:i]


def test_message_prefix_preserves_json_types_and_ignores_key_order():
    ref = references.ref("a", "outputs", ["messages"])
    base = [{"text": "x" * 300, "value": 1}]
    assert references.extend_messages(base, [{"value": True, "text": "x" * 300}], ref) is None
    assert references.extend_messages(base, [{"value": 1, "text": "x" * 300}], ref) == {
        "_extends": ref,
        "_prefix_items": 1,
        "_items": [],
    }
