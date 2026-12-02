"""Every skill Flywheel ships conforms to the Agent Skills specification."""

from __future__ import annotations

from pathlib import Path

import pytest

from methodology_framework.skill_spec import skill_violations

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOTS = (
    "src/methodology_framework/templates/claude_skills",
    "src/methodology_framework/templates/agents_skills",
    ".claude/skills",
    ".agents/skills",
)
REQUIRED_SKILLS = {
    "flywheel-story-author",
    "flywheel-pr-review",
    "flywheel-retro-draft",
    "flywheel-story-set-author",
}


def _collect_skill_files() -> list[Path]:
    return sorted(path for root in SKILL_ROOTS for path in (REPO_ROOT / root).glob("**/SKILL.md"))


SKILL_FILES = _collect_skill_files()


def test_collected_skills_include_the_shipped_ones() -> None:
    names = {path.parent.name for path in SKILL_FILES}
    assert REQUIRED_SKILLS <= names, f"missing from collection: {REQUIRED_SKILLS - names}"


@pytest.mark.parametrize(
    "skill_file", SKILL_FILES, ids=[str(p.relative_to(REPO_ROOT)) for p in SKILL_FILES]
)
def test_repo_skill_conforms_to_the_specification(skill_file: Path) -> None:
    assert skill_violations(skill_file) == []


def _write_skill(tmp_path: Path, text: str, directory: str = "demo-skill") -> Path:
    skill_dir = tmp_path / directory
    skill_dir.mkdir()
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_bytes(text.encode("utf-8"))
    return skill_file


def _skill(frontmatter: str, body: str = "# Demo\n\nBody text.\n") -> str:
    return f"---\n{frontmatter}---\n{body}"


VALID_FRONTMATTER = "name: demo-skill\ndescription: Does a demo.\n"


def test_conforming_skill_has_no_violations(tmp_path: Path) -> None:
    frontmatter = (
        VALID_FRONTMATTER + "license: MIT\ncompatibility: Python 3.12\n"
        "metadata:\n  owner: flywheel\nallowed-tools: Read Grep\n"
    )
    assert skill_violations(_write_skill(tmp_path, _skill(frontmatter))) == []


def test_crlf_skill_has_no_violations(tmp_path: Path) -> None:
    text = _skill(VALID_FRONTMATTER).replace("\n", "\r\n")
    assert skill_violations(_write_skill(tmp_path, text)) == []


def test_upper_case_name(tmp_path: Path) -> None:
    text = _skill("name: Demo-Skill\ndescription: Does a demo.\n")
    violations = skill_violations(_write_skill(tmp_path, text, directory="Demo-Skill"))
    assert violations == [r"name pattern: 'Demo-Skill' does not match ^[a-z0-9]+(-[a-z0-9]+)*$"]


def test_name_with_double_hyphen(tmp_path: Path) -> None:
    text = _skill("name: demo--skill\ndescription: Does a demo.\n")
    violations = skill_violations(_write_skill(tmp_path, text, directory="demo--skill"))
    assert violations == [r"name pattern: 'demo--skill' does not match ^[a-z0-9]+(-[a-z0-9]+)*$"]


def test_name_longer_than_64_characters(tmp_path: Path) -> None:
    name = "a" * 65
    text = _skill(f"name: {name}\ndescription: Does a demo.\n")
    violations = skill_violations(_write_skill(tmp_path, text, directory=name))
    assert violations == [f"name length: {name!r} is 65 characters, more than 64"]


def test_name_differs_from_folder(tmp_path: Path) -> None:
    text = _skill("name: other-skill\ndescription: Does a demo.\n")
    violations = skill_violations(_write_skill(tmp_path, text))
    assert violations == [
        "name directory: 'other-skill' does not equal directory name 'demo-skill'"
    ]


def test_missing_description(tmp_path: Path) -> None:
    violations = skill_violations(_write_skill(tmp_path, _skill("name: demo-skill\n")))
    assert violations == ["description missing: frontmatter has no 'description' key"]


def test_description_of_1025_characters(tmp_path: Path) -> None:
    text = _skill(f"name: demo-skill\ndescription: {'d' * 1025}\n")
    violations = skill_violations(_write_skill(tmp_path, text))
    assert len(violations) == 1
    assert violations[0].startswith("description length: 'dddd")
    assert violations[0].endswith("is 1025 characters, more than 1024")


def test_triggers_key(tmp_path: Path) -> None:
    text = _skill(VALID_FRONTMATTER + "triggers:\n  - user\n")
    violations = skill_violations(_write_skill(tmp_path, text))
    assert violations == [
        "frontmatter key: 'triggers' is not one of "
        "name, description, license, compatibility, metadata, allowed-tools"
    ]


def test_metadata_value_that_is_a_number(tmp_path: Path) -> None:
    text = _skill(VALID_FRONTMATTER + "metadata:\n  version: 3\n")
    violations = skill_violations(_write_skill(tmp_path, text))
    assert violations == ["metadata value: 'version' has 3 (int), not a string"]


def test_compatibility_longer_than_500_characters(tmp_path: Path) -> None:
    text = _skill(VALID_FRONTMATTER + f"compatibility: {'c' * 501}\n")
    violations = skill_violations(_write_skill(tmp_path, text))
    assert len(violations) == 1
    assert violations[0].startswith("compatibility length: 'cccc")
    assert violations[0].endswith("is 501 characters, more than 500")


def test_body_of_501_lines(tmp_path: Path) -> None:
    text = _skill(VALID_FRONTMATTER, body="line\n" * 501)
    violations = skill_violations(_write_skill(tmp_path, text))
    assert violations == ["body length: 501 lines, more than 500"]


def test_body_of_500_lines_conforms(tmp_path: Path) -> None:
    text = _skill(VALID_FRONTMATTER, body="line\n" * 500)
    assert skill_violations(_write_skill(tmp_path, text)) == []


def test_file_with_no_frontmatter(tmp_path: Path) -> None:
    violations = skill_violations(_write_skill(tmp_path, "# Demo\n\nNo frontmatter here.\n"))
    assert violations == ["frontmatter missing: file opens with '# Demo', not a '---' block"]


def test_frontmatter_that_is_not_a_mapping(tmp_path: Path) -> None:
    violations = skill_violations(_write_skill(tmp_path, _skill("- just\n- a list\n")))
    assert violations == ["frontmatter not a mapping: ['just', 'a list'] (list)"]
