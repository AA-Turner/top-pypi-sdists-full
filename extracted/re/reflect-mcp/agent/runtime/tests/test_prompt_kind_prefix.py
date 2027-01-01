# @scry.entry
# id: code.test-prompt-kind-prefix~661c65c6
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:runtime", "runtime", "topic:prompt", "prompt",
#        "topic:tests", "tests", "kind-prefix", "scry-marker",
#        "build_system_prompt", "pytest"]
# summary: >
#   Tests that the wake prompt's scry-marker kind table is correct:
#   kind equals the id prefix, lesson.X uses kind=lesson (not pattern),
#   report.X is in the table, and the old "separate naming convention"
#   wording is gone. Also: kind/prefix mismatch test, lesson pattern
#   regression, prompt kind table, scry marker kind, build_system_prompt.
# rationale: >
#   The old prompt mapped lesson.X -> kind: pattern, causing 158+
#   mismatched markers. This test guards the fix so the wrong mapping
#   cannot re-enter the shared wake prompt.
# applies: >
#   changing build_system_prompt, editing the scry kind table,
#   adding new kinds to the prompt, kind/prefix regression guard
# seeded_questions:
#   - "Does the prompt map lesson.X to kind=lesson?"
#   - "Is the lesson->pattern mapping gone from the prompt?"
#   - "Is report.X in the wake prompt kind table?"
#   - "kind prefix mismatch regression test"
# @scry.entry.end

"""Tests for the scry marker kind/prefix rule in build_system_prompt()."""
from __future__ import annotations

from pathlib import Path

import pytest

import agent.runtime.prompt as prompt_mod
from agent.runtime.prompt import build_system_prompt


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def patch_project_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Point PROJECT_ROOT at a tmp dir with minimal required stubs."""
    (tmp_path / "concept.md").write_text("concept stub\n")
    (tmp_path / "wake.md").write_text("wake stub\n")
    (tmp_path / "agent" / "design").mkdir(parents=True)
    (tmp_path / "agent" / "design" / "reflection.md").write_text(
        "reflection stub\n"
    )
    monkeypatch.setattr(prompt_mod, "PROJECT_ROOT", tmp_path)
    return tmp_path


# ---------------------------------------------------------------------------
# Kind = prefix rule
# ---------------------------------------------------------------------------

class TestKindPrefixRule:
    def test_lesson_maps_to_lesson_not_pattern(self):
        """The prompt must not map lesson.X to kind=pattern."""
        prompt = build_system_prompt()
        # The old wrong mapping must not appear
        assert "lesson.X`    | `pattern`" not in prompt
        assert "lesson.X`  | `pattern`" not in prompt

    def test_lesson_prefix_maps_to_lesson(self):
        """The prompt must map lesson.X to kind=lesson."""
        prompt = build_system_prompt()
        assert "lesson" in prompt
        # lesson prefix -> lesson kind row must appear
        assert "`lesson.X`" in prompt
        # The lesson kind label must follow on the same row
        lines = [l for l in prompt.splitlines() if "`lesson.X`" in l]
        assert lines, "lesson.X row missing from kind table"
        assert "`lesson`" in lines[0], (
            f"lesson.X row does not map to kind=lesson: {lines[0]!r}"
        )

    def test_report_kind_in_table(self):
        """The prompt must include report.X -> report in the kind table."""
        prompt = build_system_prompt()
        assert "`report.X`" in prompt
        lines = [l for l in prompt.splitlines() if "`report.X`" in l]
        assert lines, "report.X row missing from kind table"
        assert "`report`" in lines[0], (
            f"report.X row does not map to kind=report: {lines[0]!r}"
        )

    def test_no_separate_naming_convention_wording(self):
        """The 'separate naming convention' wording must be gone."""
        prompt = build_system_prompt()
        assert "separate naming convention" not in prompt

    def test_kind_equals_prefix_rule_stated(self):
        """The prompt must state that kind equals the id prefix."""
        prompt = build_system_prompt()
        # Some formulation of "kind equals the id's prefix" or similar
        assert "kind" in prompt
        assert "prefix" in prompt
        # The core statement
        assert "kind` equals the id" in prompt or "kind equals the id" in prompt
