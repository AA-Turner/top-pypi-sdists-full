# @scry.entry
# id: code.test-prompt-waiting-rule~11f8f107
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:runtime", "runtime", "topic:prompt", "prompt",
#        "topic:tests", "tests", "topic:wake-lifecycle", "wake-lifecycle",
#        "waiting-rule", "standing-rule", "build-system-prompt", "pytest"]
# summary: >
#   Tests that the shared wake prompt built by build_system_prompt()
#   (agent/runtime/prompt.py) holds the section "# Waiting (standing
#   rule)": never end a turn to wait for a background command, a test
#   run or a lock, because the wake's tool channel closes and the
#   reflect tools fail with "Stream closed". Checks the heading, the
#   rule's first sentence, the example loop, the 270-second limit, the
#   lesson id, the section's place between "File-write size limit" and
#   "Auto-rollback escape hatch", and its length and line width. Also:
#   waiting rule test, never end a turn to wait, background Bash,
#   run_in_background, Stream closed, prompt section order test.
# rationale: >
#   The rule was a lesson only, shown to a wake when retrieval matched.
#   Every wake runs commands, so it is in the prompt every wake reads;
#   this test keeps it there and in the place architect named.
# applies: >
#   editing the standing rules of the shared wake prompt, moving prompt
#   sections, changing build_system_prompt, removing the waiting rule
# seeded_questions:
#   - "Is the never-end-a-turn-to-wait rule in the wake prompt?"
#   - "Where is the Waiting standing rule in prompt.py tested?"
#   - "wake prompt waiting rule test"
#   - "Stream closed background bash prompt rule"
# @scry.entry.end
"""Tests for the "Waiting (standing rule)" section of the wake prompt."""
from __future__ import annotations

from pathlib import Path

import pytest

import agent.runtime.prompt as prompt_mod
from agent.runtime.prompt import build_system_prompt

HEADING = "# Waiting (standing rule)"
BEFORE = "# File-write size limit (standing rule)"
AFTER = "# Auto-rollback escape hatch"
LESSON_ID = (
    "lesson.wake-turn-end-with-background-bash-closes-sdk-input~84c42db4"
)
FIRST_SENTENCE = (
    "In a wake, never end a turn to wait for anything: not for a "
    "background command, not for a test run, not for a lock."
)


@pytest.fixture(autouse=True)
def patch_project_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Point PROJECT_ROOT at a tmp dir with the files the builder needs."""
    (tmp_path / "concept.md").write_text("concept stub\n")
    (tmp_path / "wake.md").write_text("wake stub\n")
    (tmp_path / "agent" / "design").mkdir(parents=True)
    (tmp_path / "agent" / "design" / "reflection.md").write_text(
        "reflection stub\n"
    )
    monkeypatch.setattr(prompt_mod, "PROJECT_ROOT", tmp_path)
    return tmp_path


def _section(prompt: str) -> str:
    """The text from the Waiting heading up to the next heading."""
    start = prompt.index("\n" + HEADING + "\n") + 1
    end = prompt.index("\n" + AFTER + "\n", start)
    return prompt[start:end]


def _one_line(text: str) -> str:
    return " ".join(text.split())


class TestWaitingRuleSection:
    def test_heading_is_present_once(self):
        prompt = build_system_prompt()
        assert prompt.count("\n" + HEADING + "\n") == 1

    def test_section_sits_between_the_two_named_sections(self):
        """Directly after File-write size limit, directly before
        Auto-rollback escape hatch: no other heading between them."""
        prompt = build_system_prompt()
        before = prompt.index("\n" + BEFORE + "\n")
        here = prompt.index("\n" + HEADING + "\n")
        after = prompt.index("\n" + AFTER + "\n")
        assert before < here < after
        between = prompt[before:after].splitlines()
        headings = [ln for ln in between if ln.startswith("# ")]
        assert headings == [BEFORE, HEADING]

    def test_first_sentence_states_the_rule(self):
        section = _one_line(_section(build_system_prompt()))
        assert FIRST_SENTENCE in section
        assert (
            "Ending a turn means replying with text and no tool call."
            in section
        )

    def test_section_says_why(self):
        section = _one_line(_section(build_system_prompt()))
        assert "the wake's tool channel closes" in section
        assert '"Stream closed"' in section
        for tool in ("`track send`", "`followup`", "`set_focus`",
                     "`budget`", "`sleep`"):
            assert tool in section

    def test_section_says_what_to_do_instead(self):
        section = _section(build_system_prompt())
        assert "under 270 seconds" in _one_line(section)
        assert (
            "for i in $(seq 1 53); do [ -f /tmp/run/DONE ] && break; "
            "sleep 5; done"
        ) in section

    def test_section_says_what_still_works_and_names_the_lesson(self):
        section = _section(build_system_prompt())
        assert "`reflect track send`" in section
        assert "`reflect followup close`" in section
        assert LESSON_ID in section

    def test_section_is_short_and_wrapped(self):
        lines = _section(build_system_prompt()).rstrip("\n").splitlines()
        assert len(lines) < 20
        assert [ln for ln in lines if len(ln) > 74] == []
