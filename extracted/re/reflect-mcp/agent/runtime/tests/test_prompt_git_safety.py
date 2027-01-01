# @scry.entry
# id: code.test-prompt-git-safety~0792209c
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:runtime", "runtime", "topic:prompt", "prompt",
#        "topic:tests", "tests", "topic:git", "git", "git-safety",
#        "shared-index", "build-system-prompt", "pytest"]
# summary: >
#   Tests that the shared wake prompt built by build_system_prompt()
#   (agent/runtime/prompt.py) holds the "Git safety in multi-agent
#   context" section that tells wakes to commit with their paths after
#   `--` (git commit -m "..." -- path ...), so a commit in the shared
#   checkout never takes files another wake staged, and that it no
#   longer tells wakes to unstage a sibling's files. Also: git safety
#   prompt test, commit explicit paths, shared git index, sibling staged
#   files swept into commit, git reset HEAD unstage, prompt section test.
# rationale: >
#   Three plain commits in the shared checkout took files another wake
#   had staged (2026-12-16, 2026-12-18). The rule lived in a lesson; this
#   test keeps it in the prompt every wake reads (architect 4aa0fd56).
# applies: >
#   editing the git safety section of the wake prompt, changing
#   build_system_prompt, moving or removing prompt sections
# seeded_questions:
#   - "Does the wake prompt tell wakes to commit with paths after --?"
#   - "Where is the git safety section of the wake prompt tested?"
#   - "wake prompt git commit explicit paths test"
#   - "shared index sibling staged files prompt rule"
# @scry.entry.end
"""Tests for the "Git safety in multi-agent context" prompt section."""
from __future__ import annotations

from pathlib import Path

import pytest

import agent.runtime.prompt as prompt_mod
from agent.runtime.prompt import build_system_prompt

HEADING = "# Git safety in multi-agent context"
AFTER = "# File-write size limit (standing rule)"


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
    start = prompt.index("\n" + HEADING + "\n") + 1
    end = prompt.index("\n" + AFTER + "\n", start)
    return prompt[start:end]


class TestGitSafetySection:
    def test_heading_is_present_once(self):
        assert build_system_prompt().count("\n" + HEADING + "\n") == 1

    def test_commit_with_paths_rule_is_present(self):
        prompt = build_system_prompt()
        assert "ALWAYS commit with your paths after" in prompt
        assert 'git commit -m "..." -- path/to/file1 path/to/file2' in prompt

    def test_unstage_instruction_is_gone(self):
        assert "unstage them (" not in build_system_prompt()

    def test_section_names_the_repair_lesson(self):
        section = _section(build_system_prompt())
        assert "lesson.git-commit-explicit-paths-shared-index~08cb6d41" in (
            section
        )
        assert "NEVER unstage another wake's files" in section

    def test_first_three_bullets_unchanged(self):
        section = _section(build_system_prompt())
        for line in (
            "- NEVER `git add -A`, `git add .`, `git add --all`, or "
            "`git commit -a`",
            "- NEVER `git add -f` (force-add) on gitignored files",
            "- ALWAYS pass specific paths: `git add path/to/file1 "
            "path/to/file2`",
        ):
            assert line in section

    def test_sandbox_add_all_example_unchanged(self):
        assert (
            "git -C agent/runtime/.sandbox-<wake_id> add -A"
            in build_system_prompt()
        )

    def test_section_is_wrapped(self):
        lines = _section(build_system_prompt()).splitlines()
        assert [ln for ln in lines if len(ln) > 74] == []
