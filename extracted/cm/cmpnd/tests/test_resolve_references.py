"""The shipped resolver for span-body references (``cmpnd.resolve_references``).

The golden vectors and the thirty-turn fixture hold it to every case
(``test_span_references.py``). These tests hold what a client needs on a whole
trace: a long ``_extends`` chain resolves without deep recursion and without
copying every earlier turn, and a capped memo still gives the same answers.
"""

from __future__ import annotations

import uuid
from typing import Any

from cmpnd import resolve_references

STEP = "x" * 64


def _chain(turns: int) -> list[dict[str, Any]]:
    """An RLM-shaped chain: each adapter rendering extends the previous one by
    one step, and each lm_call names its rendering with ``_same_as``."""
    spans: list[dict[str, Any]] = []
    prev: str | None = None
    for turn in range(turns):
        fmt = str(uuid.uuid4())
        if prev is None:
            content: Any = STEP
        else:
            content = {
                "_extends": {"span_id": prev, "field": "outputs", "path": ["result", 0, "content"]},
                "_prefix_chars": turn * len(STEP),
                "_suffix": STEP,
            }
        spans.append({"span_id": fmt, "inputs": {}, "outputs": {"result": [{"role": "user", "content": content}]}})
        spans.append(
            {
                "span_id": str(uuid.uuid4()),
                "inputs": {"messages": {"_same_as": {"span_id": fmt, "field": "outputs", "path": ["result"]}}},
                "outputs": {"result": "ok"},
            }
        )
        prev = fmt
    return spans


def test_a_long_chain_resolves_its_last_turn_cold():
    turns = 3000  # far past the interpreter's recursion limit, one frame per hop
    spans = _chain(turns)
    resolver = resolve_references.Resolver(spans)
    last_lm = spans[-1]
    messages = resolver.field(last_lm["span_id"], "inputs")["messages"]
    assert messages == [{"role": "user", "content": STEP * turns}]


def test_resolved_spans_expand_every_turn_in_order():
    spans = _chain(50)
    resolved = resolve_references.resolved_spans(spans)
    for turn in range(50):
        assert resolved[2 * turn]["outputs"]["result"][0]["content"] == STEP * (turn + 1)
        assert resolved[2 * turn + 1]["inputs"]["messages"][0]["content"] == STEP * (turn + 1)


def test_a_capped_memo_gives_the_same_answers():
    spans = _chain(40)
    small = resolve_references.Resolver(spans, memo_chars=len(STEP) * 3)
    full = resolve_references.Resolver(spans)
    for span in reversed(spans):
        for field in ("inputs", "outputs"):
            assert small.field(span["span_id"], field) == full.field(span["span_id"], field)
    assert small.memo_chars() <= len(STEP) * 3


def test_a_cycle_resolves_to_a_band():
    a, b = str(uuid.uuid4()), str(uuid.uuid4())
    spans = [
        {"span_id": a, "outputs": {"_same_as": {"span_id": b, "field": "outputs", "path": []}}},
        {"span_id": b, "outputs": {"_same_as": {"span_id": a, "field": "outputs", "path": []}}},
    ]
    value = resolve_references.Resolver(spans).field(a, "outputs")
    assert value["_truncated"] is True and value["_type"] == "reference"


def _doubling(levels: int) -> list[dict[str, Any]]:
    """Each span's outputs name the previous span's outputs twice, so the
    resolved value of the last one shares one object 2**levels times while the
    stored trace stays a few kilobytes."""
    spans: list[dict[str, Any]] = [{"span_id": str(uuid.uuid4()), "inputs": {}, "outputs": {"v": "seed"}}]
    for _ in range(levels):
        prev = spans[-1]["span_id"]
        ref: dict[str, Any] = {"_same_as": {"span_id": prev, "field": "outputs", "path": []}}
        spans.append({"span_id": str(uuid.uuid4()), "inputs": {}, "outputs": {"a": ref, "b": ref}})
    return spans


def test_measuring_shared_values_is_linear(monkeypatch):
    """The memo measures what it keeps. A value that names an earlier one twice
    shares it, so measuring counts each shared object once: forty doublings
    cost a few thousand steps, not 2**40."""
    steps = 0
    measure = resolve_references._chars

    def counted(value: Any, *rest: Any) -> int:
        nonlocal steps
        steps += 1
        return measure(value, *rest)

    monkeypatch.setattr(resolve_references, "_chars", counted)
    spans = _doubling(40)
    resolver = resolve_references.Resolver(spans)
    for span in spans:
        resolver.field(span["span_id"], "outputs")
    assert steps < 20_000
    last = resolver.field(spans[-1]["span_id"], "outputs")
    assert last["a"] is last["b"]


def test_message_chain_resolves_cold_and_rejects_a_missing_prefix():
    spans: list[dict[str, Any]] = [{"span_id": "0", "outputs": {"messages": [0]}}]
    for i in range(1, 2000):
        messages = {
            "_extends": {"span_id": str(i - 1), "field": "outputs", "path": ["messages"]},
            "_prefix_items": i,
            "_items": [i],
        }
        spans.append({"span_id": str(i), "outputs": {"messages": messages}})
    assert resolve_references.Resolver(spans).field("1999", "outputs")["messages"] == list(range(2000))
    for base in ([], "wrong type", messages):
        spans[0]["outputs"]["messages"] = base
        assert resolve_references.Resolver(spans).field("1999", "outputs")["messages"]["_type"] == "reference"


def test_a_truncated_message_suffix_keeps_its_surviving_preview():
    base = {"span_id": "a", "outputs": {"messages": ["first"]}}
    suffix = {"_truncated": True, "_type": "list", "_total_items": 3, "_shown_items": 1, "_preview": ["second"]}
    envelope = {
        "_extends": {"span_id": "a", "field": "outputs", "path": ["messages"]},
        "_prefix_items": 1,
        "_items": suffix,
    }
    assert resolve_references.Resolver([base]).value(envelope) == {
        "_truncated": True,
        "_type": "list",
        "_total_items": 4,
        "_shown_items": 2,
        "_preview": ["first", "second"],
    }


def test_text_inside_a_message_suffix_resolves_cold_across_many_turns():
    spans: list[dict[str, Any]] = [{"span_id": "0", "outputs": {"messages": ["intro", "x"]}}]
    for i in range(1, 2000):
        base = {"span_id": str(i - 1), "field": "outputs"}
        messages = {
            "_extends": {**base, "path": ["messages"]},
            "_prefix_items": 1,
            "_items": [{"_extends": {**base, "path": ["messages", 1]}, "_prefix_chars": i, "_suffix": "x"}],
        }
        spans.append({"span_id": str(i), "outputs": {"messages": messages}})
    resolver = resolve_references.Resolver(spans, memo_chars=0)
    assert resolver.field("1999", "outputs")["messages"] == ["intro", "x" * 2000]
