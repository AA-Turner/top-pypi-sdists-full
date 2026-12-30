"""Tests for rendering the router as a repo Agent Skill."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from methodology_framework.build_playbook import extract_bindings, extract_version, substitute
from methodology_framework.router_skill import (
    main,
    render_router_skill,
    skill_name,
    skill_paths,
    stale_router_skill_paths,
    write_router_skill,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
BODY_PATH = REPO_ROOT / "src" / "methodology_framework" / "playbooks" / "router-base.body.md"
BINDINGS_PATH = REPO_ROOT / ".flywheel" / "playbook-bindings.yml"
BODY = BODY_PATH.read_text(encoding="utf-8")
BINDINGS = extract_bindings(BINDINGS_PATH.read_text(encoding="utf-8"))
VERSION = extract_version(BODY)
SKILL_PATH, CHANGELOG_PATH = skill_paths(BINDINGS["REPO"])


@pytest.fixture(scope="module")
def rendered() -> dict[str, str]:
    return render_router_skill(BODY, BINDINGS)


def _split(skill: str) -> tuple[dict[str, object], str]:
    _, frontmatter, body = skill.split("---\n", 2)
    return yaml.safe_load(frontmatter), body


class TestSkillName:
    @pytest.mark.parametrize(
        ("repo", "expected"),
        [
            ("invoice-cloud/Flywheel", "flywheel-router-flywheel"),
            ("invoice-cloud/runway-db", "flywheel-router-runway-db"),
            ("org/My_Repo.v2", "flywheel-router-my-repo-v2"),
        ],
    )
    def test_normalizes_the_repo_basename(self, repo: str, expected: str) -> None:
        assert skill_name(repo) == expected

    def test_empty_normalized_name_raises_naming_the_repo(self) -> None:
        with pytest.raises(ValueError, match="org/___"):
            skill_name("org/___")

    def test_overlong_name_raises_naming_the_repo(self) -> None:
        repo = "org/" + "a" * 49
        assert len("flywheel-router-" + "a" * 49) == 65
        with pytest.raises(ValueError, match=repo):
            skill_name(repo)

    def test_name_at_the_limit_is_accepted(self) -> None:
        assert len(skill_name("org/" + "a" * 48)) == 64

    def test_paths(self) -> None:
        assert skill_paths("invoice-cloud/Flywheel") == (
            ".agents/skills/flywheel-router-flywheel/SKILL.md",
            ".agents/skills/flywheel-router-flywheel/references/CHANGELOG.md",
        )


class TestRender:
    def test_returns_exactly_the_two_files(self, rendered: dict[str, str]) -> None:
        assert list(rendered) == [SKILL_PATH, CHANGELOG_PATH]

    def test_frontmatter_keys_and_order(self, rendered: dict[str, str]) -> None:
        frontmatter, _ = _split(rendered[SKILL_PATH])
        assert list(frontmatter) == ["name", "description", "metadata"]
        assert frontmatter["name"] == "flywheel-router-flywheel"
        assert frontmatter["metadata"] == {
            "flywheel-playbook-id": BINDINGS["PLAYBOOK_ID"],
            "flywheel-router-version": VERSION,
        }
        assert "triggers" not in rendered[SKILL_PATH].split("---\n", 2)[1]

    def test_description(self, rendered: dict[str, str]) -> None:
        frontmatter, _ = _split(rendered[SKILL_PATH])
        assert frontmatter["description"] == (
            "Flywheel router for invoice-cloud/Flywheel (Jira project METH). Picks up a "
            "ticket that reached Ready for AI agent, scopes it against its story file and "
            "implements it through to a pull request. Use when a pickup automation or a "
            "prompt tells you to invoke this skill, or names a METH ticket to pick up."
        )

    def test_body_starts_at_the_router_heading(self, rendered: dict[str, str]) -> None:
        _, body = _split(rendered[SKILL_PATH])
        first = next(line for line in body.splitlines() if line.strip())
        assert first == "# METH ticket pickup (router)"

    def test_build_only_sections_are_dropped(self, rendered: dict[str, str]) -> None:
        skill = rendered[SKILL_PATH]
        assert "## Versioning" not in skill
        assert "## Variables required" not in skill

    def test_banner_carries_the_version(self, rendered: dict[str, str]) -> None:
        assert f"Playbook: meth-router@{VERSION}" in rendered[SKILL_PATH]

    def test_no_unreplaced_tokens(self, rendered: dict[str, str]) -> None:
        for content in rendered.values():
            assert "{{" not in content

    def test_changelog(self, rendered: dict[str, str]) -> None:
        changelog = rendered[CHANGELOG_PATH]
        lines = changelog.splitlines()
        assert lines[0] == "# flywheel-router-flywheel changelog"
        assert "Reference only" in changelog
        bullets = [line for line in lines if line.startswith("- ")]
        rendered_body = substitute(BODY, {**BINDINGS, "VERSION": VERSION})
        entries = yaml.safe_load(rendered_body.split("---\n", 2)[1])["changelog"]
        assert len(bullets) == len(entries)
        assert bullets[0].startswith(f"- {VERSION} ")

    def test_line_endings(self, rendered: dict[str, str]) -> None:
        for content in rendered.values():
            assert "\r" not in content
            assert content.endswith("\n")
            assert not content.endswith("\n\n")

    def test_crlf_body_renders_identically(self, rendered: dict[str, str]) -> None:
        assert render_router_skill(BODY.replace("\n", "\r\n"), BINDINGS) == rendered

    def test_other_bindings(self) -> None:
        bindings = {**BINDINGS, "REPO": "org/runway-db", "PROJECT_KEY": "RWY"}
        files = render_router_skill(BODY, bindings)
        skill = files[".agents/skills/flywheel-router-runway-db/SKILL.md"]
        assert "# RWY ticket pickup (router)" in skill
        assert "Jira project RWY" in skill

    def test_bindings_are_not_mutated(self) -> None:
        bindings = dict(BINDINGS)
        render_router_skill(BODY, bindings)
        assert bindings == BINDINGS

    def test_missing_binding_raises(self) -> None:
        bindings = {k: v for k, v in BINDINGS.items() if k != "PROJECT_KEY"}
        with pytest.raises(ValueError, match="PROJECT_KEY"):
            render_router_skill(BODY, bindings)

    def test_unknown_token_raises(self) -> None:
        with pytest.raises(ValueError, match="NOT_BOUND"):
            render_router_skill(BODY + "\n{{NOT_BOUND}}\n", BINDINGS)


class TestPathContainment:
    @pytest.mark.parametrize(
        "rel",
        [
            "/etc/passwd",
            ".agents/skills/flywheel-router-x/../../../escape.md",
            "docs/elsewhere.md",
        ],
    )
    def test_paths_outside_the_skills_folder_are_refused(self, tmp_path: Path, rel: str) -> None:
        with pytest.raises(ValueError, match="not inside"):
            write_router_skill({rel: "x\n"}, tmp_path)
        with pytest.raises(ValueError, match="not inside"):
            stale_router_skill_paths({rel: "x\n"}, tmp_path)
        assert list(tmp_path.iterdir()) == []


def _cli(repo_root: Path, *extra: str) -> int:
    return main(
        [
            "--body",
            str(BODY_PATH),
            "--bindings",
            str(BINDINGS_PATH),
            "--repo-root",
            str(repo_root),
            *extra,
        ]
    )


class TestCli:
    def test_write_then_check(self, tmp_path: Path) -> None:
        assert _cli(tmp_path) == 0
        assert (tmp_path / SKILL_PATH).is_file()
        assert (tmp_path / CHANGELOG_PATH).is_file()
        assert _cli(tmp_path, "--check") == 0

    def test_check_names_every_missing_path_and_writes_nothing(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert _cli(tmp_path, "--check") == 1
        err = capsys.readouterr().err
        assert f"missing: {SKILL_PATH}" in err
        assert f"missing: {CHANGELOG_PATH}" in err
        assert not (tmp_path / ".agents").exists()

    def test_check_names_a_differing_path(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _cli(tmp_path)
        (tmp_path / CHANGELOG_PATH).write_text("edited\n", encoding="utf-8")
        capsys.readouterr()
        assert _cli(tmp_path, "--check") == 1
        err = capsys.readouterr().err
        assert f"differs from a fresh render: {CHANGELOG_PATH}" in err
        assert SKILL_PATH not in err
        assert (tmp_path / CHANGELOG_PATH).read_text(encoding="utf-8") == "edited\n"

    def test_check_passes_on_a_crlf_copy(self, tmp_path: Path) -> None:
        _cli(tmp_path)
        for rel in (SKILL_PATH, CHANGELOG_PATH):
            path = tmp_path / rel
            path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        assert _cli(tmp_path, "--check") == 0

    def test_check_names_a_real_difference_on_a_crlf_copy(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _cli(tmp_path)
        for rel in (SKILL_PATH, CHANGELOG_PATH):
            path = tmp_path / rel
            path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        skill = tmp_path / SKILL_PATH
        skill.write_bytes(skill.read_bytes().replace(b"Overview", b"Summary", 1))
        capsys.readouterr()
        assert _cli(tmp_path, "--check") == 1
        err = capsys.readouterr().err
        assert f"differs from a fresh render: {SKILL_PATH}" in err
        assert CHANGELOG_PATH not in err


def test_generated_router_carries_regression_evidence_and_suite_mode(
    rendered: dict[str, str],
) -> None:
    skill = rendered[SKILL_PATH]
    rules = next(line for line in skill.splitlines() if line.startswith("    - **`rules`:**"))
    run = next(line for line in skill.splitlines() if line.startswith("    - **`run`:**"))
    assert "Do not require a managed PR suite result." in rules
    assert "require a passing managed PR suite result" in run
    assert "regression_evidence.base_run" in skill
    paired_evidence = (
        "record `base_run` in the test story and `passing_run` in the dependent code story"
    )
    changelog_entry = "1.26.0 (2026-12-24): Record base and passing regression runs"
    assert paired_evidence in skill
    assert changelog_entry in rendered[CHANGELOG_PATH]


def test_flywheel_carries_a_fresh_render(capsys: pytest.CaptureFixture[str]) -> None:
    rc = _cli(REPO_ROOT, "--check")
    assert rc == 0, (
        "the committed router skill differs from a fresh render; regenerate it with "
        "python -m methodology_framework.router_skill --body "
        "src/methodology_framework/playbooks/router-base.body.md "
        "--bindings .flywheel/playbook-bindings.yml --repo-root .\n" + capsys.readouterr().err
    )
