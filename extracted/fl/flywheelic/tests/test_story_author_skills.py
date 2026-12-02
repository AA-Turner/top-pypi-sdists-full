"""Tests for rendering the shared story-authoring rules into both authoring skills."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from methodology_framework.story_author_skills import (
    BEGIN_MARKER,
    END_MARKER,
    RULES_PATH,
    SKILL_COPIES,
    TEMPLATES_ROOT,
    main,
    render_skill,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
RULES = RULES_PATH.read_bytes().decode("utf-8")


def _fresh_render(template: str) -> bytes:
    text = (TEMPLATES_ROOT / template).read_bytes().decode("utf-8")
    return render_skill(text, RULES).encode("utf-8")


def _checkout_eol(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def _with_eol(text: str, eol: str) -> str:
    return text.replace("\r\n", "\n").replace("\n", eol)


def _block(text: str) -> str:
    eol = _checkout_eol(text)
    start = text.index(BEGIN_MARKER + eol) + len(BEGIN_MARKER + eol)
    return text[start : text.index(END_MARKER + eol)]


def test_skill_copies_map_each_template_to_its_in_repo_path() -> None:
    assert SKILL_COPIES == {
        "agents_skills/flywheel-story-set-author/SKILL.md": (
            ".agents/skills/flywheel-story-set-author/SKILL.md"
        ),
        "claude_skills/flywheel-story-author/SKILL.md": (
            ".claude/skills/flywheel-story-author/SKILL.md"
        ),
    }


@pytest.mark.parametrize("template", sorted(SKILL_COPIES))
def test_packaged_skills_match_a_fresh_render(template: str) -> None:
    assert (TEMPLATES_ROOT / template).read_bytes() == _fresh_render(template), (
        f"{template} differs from a fresh render of {RULES_PATH.name}; run "
        "`python -m methodology_framework.story_author_skills --repo-root .`"
    )


@pytest.mark.parametrize("template", sorted(SKILL_COPIES))
def test_in_repo_skills_match_a_fresh_render(template: str) -> None:
    copy = REPO_ROOT / SKILL_COPIES[template]
    assert copy.read_bytes() == _fresh_render(template), (
        f"{SKILL_COPIES[template]} differs from a fresh render of {template}; run "
        "`python -m methodology_framework.story_author_skills --repo-root .`"
    )


def test_render_replaces_only_the_marked_block() -> None:
    before = "---\nname: x\n---\n\n# Title\n\nIntro.\n"
    after = "\n## Later\n\n- kept\n"
    skill = f"{before}{BEGIN_MARKER}\n- stale rule\n- another\n{END_MARKER}\n{after}"
    rendered = render_skill(skill, "- fresh rule\n")
    assert rendered == f"{before}{BEGIN_MARKER}\n- fresh rule\n{END_MARKER}\n{after}"
    assert render_skill(rendered, "- fresh rule\n") == rendered


@pytest.mark.parametrize(
    ("skill", "marker"),
    [
        pytest.param(f"intro\n{END_MARKER}\n", BEGIN_MARKER, id="begin-missing"),
        pytest.param(f"intro\n{BEGIN_MARKER}\n", END_MARKER, id="end-missing"),
        pytest.param(
            f"{BEGIN_MARKER}\n{BEGIN_MARKER}\n{END_MARKER}\n", BEGIN_MARKER, id="begin-twice"
        ),
        pytest.param(f"{BEGIN_MARKER}\n{END_MARKER}\n{END_MARKER}\n", END_MARKER, id="end-twice"),
        pytest.param(f"{END_MARKER}\n- rule\n{BEGIN_MARKER}\n", END_MARKER, id="end-first"),
    ],
)
def test_render_refuses_a_skill_without_markers(skill: str, marker: str) -> None:
    with pytest.raises(ValueError, match=marker):
        render_skill(skill, "- rule\n")


@pytest.mark.parametrize("template", sorted(SKILL_COPIES))
def test_both_skills_carry_the_same_rules(template: str) -> None:
    text = (TEMPLATES_ROOT / template).read_bytes().decode("utf-8")
    lines = text.splitlines()
    assert lines.count(BEGIN_MARKER) == 1
    assert lines.count(END_MARKER) == 1
    assert lines.index(BEGIN_MARKER) < lines.index(END_MARKER)
    assert _block(text) == _with_eol(RULES, _checkout_eol(text))


def test_rules_source_has_no_heading_or_frontmatter() -> None:
    assert RULES.startswith("- **Requirements are the only door.**")
    assert not any(line.startswith(("#", "---")) for line in RULES.splitlines())


def _copy_in_repo_skills(root: Path) -> None:
    for rel in SKILL_COPIES.values():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / rel, root / rel)


def test_check_mode_reports_a_stale_copy(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    _copy_in_repo_skills(tmp_path)
    stale = tmp_path / SKILL_COPIES["claude_skills/flywheel-story-author/SKILL.md"]
    edited = stale.read_bytes().replace(b"Requirements are the only door.", b"Requirements.")
    stale.write_bytes(edited)

    assert main(["--repo-root", str(tmp_path), "--check"]) == 1
    out = capsys.readouterr()
    printed = (out.out + out.err).splitlines()
    assert printed == [str(stale)]
    assert stale.read_bytes() == edited, "--check writes nothing"


def test_check_mode_is_silent_on_fresh_copies(
    tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    _copy_in_repo_skills(tmp_path)
    assert main(["--repo-root", str(tmp_path), "--check"]) == 0
    out = capsys.readouterr()
    assert out.out + out.err == ""


def test_write_mode_repairs_a_stale_copy(tmp_path: Path) -> None:
    _copy_in_repo_skills(tmp_path)
    rel = SKILL_COPIES["agents_skills/flywheel-story-set-author/SKILL.md"]
    (tmp_path / rel).write_text("stale\n", encoding="utf-8")

    assert main(["--repo-root", str(tmp_path)]) == 0
    assert (tmp_path / rel).read_bytes() == (REPO_ROOT / rel).read_bytes()
    assert main(["--repo-root", str(tmp_path), "--check"]) == 0
