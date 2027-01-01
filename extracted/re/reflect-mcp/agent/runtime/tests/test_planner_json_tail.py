# @scry.entry
# id: code.test-planner-json-tail~d5786c89
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:planning-pass", "planning-pass", "scope:runtime", "runtime",
#        "topic:tests", "tests", "bmk9", "non-JSON", "raw_decode"]
# summary: >
#   Tests for _parse_judgment_json in bmk9_planning_pass: the planner reply
#   is decoded from its first JSON object, so a trailing "**Reasoning:**"
#   paragraph, leading prose, or a fenced block no longer fails the pass.
#   Replies with no object, a broken object, or a non-object still raise
#   "returned non-JSON". Also: planner non-JSON, planning pass parse,
#   JSON followed by prose, trailing reasoning, attach_open parse failure,
#   _judge_item, raw_decode, haiku planner reply.
# rationale: >
#   23 of 73 planning passes in the 2026-12-16 dispatcher log failed
#   because the model put prose after valid JSON; these tests keep the
#   lenient parse from regressing back to strict json.loads.
# applies: >
#   changing the planning pass parser, changing the planner prompt,
#   debugging "Planning pass model returned non-JSON" in reflect-dispatch.log
# seeded_questions:
#   - "Why does the planning pass say the model returned non-JSON?"
#   - "planner JSON followed by reasoning prose"
#   - "Planning pass model returned non-JSON"
# @scry.entry.end
"""The planner reply is decoded from its first JSON object."""

from __future__ import annotations

import pytest

from agent.runtime.benchmark.bmk9_planning_pass import (
    InboxItemRef,
    _judge_item,
    _parse_judgment_json,
)

# Reply shape copied from /tmp/reflect-dispatch.log, 2026-12-16.
_TRAILING_REASONING = (
    '{\n  "action": "attach_open",\n'
    '  "attach_to_id": "deliverable.design-reflect-mobil~902bb60b"\n}\n\n'
    "**Reasoning:** This message is a clarification on the existing "
    "design deliverable {not new work}."
)


def test_trailing_reasoning_is_ignored() -> None:
    data = _parse_judgment_json(_TRAILING_REASONING)
    assert data == {
        "action": "attach_open",
        "attach_to_id": "deliverable.design-reflect-mobil~902bb60b",
    }


def test_leading_prose_is_ignored() -> None:
    data = _parse_judgment_json('Here is my answer: {"action": "open_new"}')
    assert data == {"action": "open_new"}


def test_plain_json_still_parses() -> None:
    assert _parse_judgment_json('{"action": "open_new"}') == {
        "action": "open_new"
    }


@pytest.mark.parametrize(
    "reply",
    ["no json here", '{"action": "open_new"', '["open_new"]', ""],
)
def test_unusable_replies_still_raise(reply: str) -> None:
    with pytest.raises(ValueError, match="returned non-JSON"):
        _parse_judgment_json(reply)


def test_judge_item_accepts_trailing_reasoning() -> None:
    item = InboxItemRef(path="inbox/x.md", msg_at="2026-12-16T00:00:00Z",
                        text="bottom bar only")
    judgment = _judge_item(item, [], lambda _p: (_TRAILING_REASONING, 0.0))
    assert judgment.action == "attach_open"
    assert judgment.attach_to_id == "deliverable.design-reflect-mobil~902bb60b"


# The planner's answer to reflect-worker's "fired schedules keep their
# comments" report, which asked for nothing (2026-12-25).
_PUBLISH_ANSWER = (
    '{"action": "open_new", "summary": "Publish 0.10.1053", '
    '"category": "ops", "acceptance_check": "pip install succeeds", '
    '"tasks": [{"summary": "Publish to PyPI", "category": "ops", '
    '"acceptance_check": "pip install succeeds"}]}'
)


def _judge(frontmatter: str):
    from agent.runtime.benchmark import bmk9_planning_pass as pp

    item = pp.InboxItemRef(
        path="m.md", msg_at="", text=f"---\n{frontmatter}\n---\n\nbody\n"
    )
    return pp._judge_item(item, [], lambda prompt: (_PUBLISH_ANSWER, 0.0))


def test_peer_report_is_planned_as_a_review_of_it():
    j = _judge(
        'from: reflect-worker\nkind: report\n'
        'subject: "Schedules keep \\"comments\\""'
    )
    title = 'Review: Schedules keep "comments" (report from reflect-worker)'
    assert (j.action, j.category, j.summary) == ("open_new", "review", title)
    assert [(t.summary, t.category) for t in j.task_plans] == [(title, "review")]
    assert "pip" not in j.acceptance_check + j.task_plans[0].acceptance_check


@pytest.mark.parametrize("frontmatter", [
    "from: originator\nkind: report",
    "from: main\nkind: report",
    "from: architect\nkind: request",
    "kind: report",
])
def test_other_messages_keep_the_model_plan(frontmatter):
    j = _judge(frontmatter)
    assert j.summary == "Publish 0.10.1053"
    assert [t.summary for t in j.task_plans] == ["Publish to PyPI"]


def test_planning_section_says_the_message_is_what_to_do():
    from agent.runtime.benchmark import bmk9_planning_pass as pp

    section = pp.render_planning_section(["### Deliverable: deliverable.x~1"])
    assert section.index(pp.PLAN_IS_A_GUESS) < section.index(
        pp.NO_ANCHORING_DIRECTIVE
    )
