from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from methodology_framework.check_test_folder_pr import CHECK_OFF, main
from methodology_framework.pr_story_guard import (
    is_exception_a_removal,
    path_is_within,
    resolve_pr_story,
)

FEATURE = "e2eTests/login.feature"
SCENARIO = "Locked account"
BEFORE = (
    "Feature: Login\n"
    "  @blocked @story:login @REQ-1\n"
    "  Scenario: Locked account\n"
    "    Given a locked account\n"
    "  @story:other @blocked\n"
    "  Scenario: Other account\n"
    "    Given another account\n"
)
AFTER = BEFORE.replace("@blocked ", "", 1)


def _git(repo: Path, *args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


def _write(repo: Path, relative: str, value: str) -> Path:
    path = repo / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")
    return path


def _commit(repo: Path) -> str:
    _git(repo, "add", "--all")
    _git(repo, "commit", "-qm", "fixture")
    return _git(repo, "rev-parse", "HEAD")


def _bindings(repo: Path, mode: str) -> None:
    _write(
        repo,
        ".flywheel/playbook-bindings.yml",
        f'TEST_STORY_MODE: "{mode}"\n'
        'TEST_FOLDER: "./e2eTests/"\n'
        'RUNWAY_SUITE_LANE: "org/repo/.github/workflows/suite.yml@v1"\n',
    )


def _story(repo: Path, files: list[str], *, kind: str | None = None) -> Path:
    regression = (
        f"regression_test:\n  kind: {kind}\n  path: {FEATURE}\n  name: {SCENARIO}\n"
        if kind is not None
        else ""
    )
    return _write(
        repo,
        "docs/stories/stories/login.md",
        f"---\ntitle: Login\njira_key: METH-123\n{regression}---\n"
        "# Login\n\n## Files\n\n" + "".join(f"- `{path}` — modified\n" for path in files),
    )


def _args(repo: Path, base: str, title: str = "fix: login (METH-123)") -> list[str]:
    return ["--repo-root", str(repo), "--base-ref", base, "--pr-title", title]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.name", "Tester")
    _git(tmp_path, "config", "user.email", "test@example.com")
    return tmp_path


def test_resolve_pr_story(tmp_path: Path) -> None:
    story = _story(tmp_path, [])
    root = tmp_path / "docs/stories"
    for title in ("fix: login (METH-123)", "METH-123 Make login work"):
        assert resolve_pr_story(title, root) == story
    for title in ("fix: login", "fix: login (METH-999)", "fix: login (METH-1234)"):
        assert resolve_pr_story(title, root) is None
    story.rename(story.with_name("_login.md"))
    assert resolve_pr_story("METH-123", root) is None
    (root / "done").mkdir()
    story.with_name("_login.md").rename(root / "done/login.md")
    assert resolve_pr_story("METH-123", root) is None


@pytest.mark.parametrize(
    ("path", "directory", "expected"),
    [
        ("e2eTests", "./e2eTests/ ", False),
        ("e2eTests", "./e2eTests/", True),
        ("e2eTests/sub/login.feature", "e2eTests", True),
        ("e2eTests/sub/login.feature", "e2eTests/sub/", True),
        ("e2eTests/login.feature", "e2eTests/login.feature", True),
        ("e2eTests2/login.feature", "e2eTests", False),
        ("e2eTests/../e2eTests/login.feature", "e2eTests", False),
        ("e2eTests/login.feature", "src/../e2eTests", False),
        ("/e2eTests/login.feature", "e2eTests", False),
        ("e2eTests/login.feature", "/e2eTests", False),
        ("", "e2eTests", False),
    ],
)
def test_path_membership(path: str, directory: str, expected: bool) -> None:
    assert path_is_within(path, directory) is expected


@pytest.mark.parametrize("bindings", [None, "playbook_bindings: {}\n", 'TEST_STORY_MODE: "off"\n'])
def test_off_without_a_git_repo(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], bindings: str | None
) -> None:
    if bindings is not None:
        _write(tmp_path, ".flywheel/playbook-bindings.yml", bindings)
    assert main(_args(tmp_path, "not-a-ref")) == 0
    assert capsys.readouterr() == (CHECK_OFF + "\n", "")


@pytest.mark.parametrize("mode", ["rules", "run"])
def test_pr_lists_undeclared_added_changed_renamed_and_deleted_paths(
    repo: Path, capsys: pytest.CaptureFixture[str], mode: str
) -> None:
    _bindings(repo, mode)
    _story(repo, ["e2eTests/declared/", "e2eTests/one.feature"])
    _write(repo, "e2eTests/changed.feature", "change me")
    _write(repo, "e2eTests/old.feature", "rename me")
    _write(repo, "e2eTests/deleted.feature", "delete me")
    _write(repo, "outside.feature", "rename from outside")
    base = _commit(repo)
    _write(repo, "e2eTests/changed.feature", "changed")
    _write(repo, "e2eTests/new\tfeature", "new")
    _write(repo, "e2eTests/declared/index.md", "declared")
    _write(repo, "e2eTests/one.feature", "declared exactly")
    _write(repo, "docs/stories/untracked.txt", "ignored")
    _git(repo, "mv", "e2eTests/old.feature", "e2eTests/renamed.feature")
    _git(repo, "mv", "outside.feature", "e2eTests/from-outside.feature")
    (repo / "e2eTests/deleted.feature").unlink()
    _commit(repo)

    assert main(_args(repo, base)) == 1
    error = capsys.readouterr().err
    for path in (
        "changed.feature",
        "new\\tfeature",
        "old.feature",
        "renamed.feature",
        "deleted.feature",
        "from-outside.feature",
    ):
        assert f"'e2eTests/{path}': not declared" in error
    assert "declared/index.md': not declared" not in error
    assert "one.feature': not declared" not in error
    assert "untracked.txt" not in error
    assert "PR mixes paths inside and outside" in error


def test_empty_story_only_and_sibling_prefix_diffs_pass(repo: Path) -> None:
    _bindings(repo, "rules")
    base = _commit(repo)
    assert main(_args(repo, base)) == 0
    _write(repo, "docs/stories/nested/non-story.txt", "ignored")
    _commit(repo)
    assert main(_args(repo, base)) == 0
    _write(repo, "e2eTests2/sibling.feature", "outside")
    _commit(repo)
    assert main(_args(repo, base)) == 0


def test_cli_declared_test_folder_and_missing_story(repo: Path) -> None:
    _bindings(repo, "rules")
    _story(repo, ["./e2eTests/"])
    base = _commit(repo)
    _write(repo, FEATURE, BEFORE)
    _write(repo, "docs/stories/non-story.txt", "ignored")
    _commit(repo)
    result = subprocess.run(
        [sys.executable, "-m", "methodology_framework.check_test_folder_pr", *_args(repo, base)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "methodology_framework.check_test_folder_pr",
            *_args(repo, base, "unkeyed"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert f"'{FEATURE}': no active story" in result.stderr


def test_custom_stories_root(repo: Path) -> None:
    _bindings(repo, "rules")
    _story(repo, ["e2eTests"]).parent.parent.rename(repo / "work")
    base = _commit(repo)
    _write(repo, "work/nested/ignored.json", "{}")
    _write(repo, FEATURE, AFTER)
    _commit(repo)
    assert main([*_args(repo, base), "--stories-dir", "work/"]) == 0


def test_invalid_git_diff_fails(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _bindings(repo, "rules")
    _commit(repo)
    assert main(_args(repo, "no-such-base")) == 1
    assert "no-such-base" in capsys.readouterr().err


def test_escaping_test_folder_fails(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _bindings(repo, "rules")
    (repo / "e2eTests").symlink_to(repo.parent, target_is_directory=True)
    assert main(_args(repo, "not-a-ref")) == 1
    assert "TEST_FOLDER must resolve to a directory inside" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("before", "after", "name", "slug", "expected"),
    [
        (BEFORE, AFTER, SCENARIO, "login", True),
        (BEFORE, AFTER, SCENARIO, "other", False),
        (BEFORE, AFTER, "Other account", "other", False),
        (BEFORE, AFTER.replace("Given", "When", 1), SCENARIO, "login", False),
        (BEFORE, AFTER.replace("@REQ-1", "@REQ-2", 1), SCENARIO, "login", False),
        (BEFORE, BEFORE, SCENARIO, "login", False),
        (BEFORE.replace("@blocked ", "@blocked:reason ", 1), AFTER, SCENARIO, "login", False),
        (
            BEFORE.replace("@blocked ", "@blocked\r\n  # comment\r\n  ", 1),
            AFTER.replace("  @story:login", "  # comment\r\n  @story:login", 1),
            SCENARIO,
            "login",
            True,
        ),
        (
            BEFORE.replace("@blocked @story:login", "@story:login @blocked"),
            AFTER,
            SCENARIO,
            "login",
            True,
        ),
        (BEFORE + BEFORE, AFTER + BEFORE, SCENARIO, "login", False),
        (
            'Feature: Docstrings\n  Scenario: Real\n    Given text\n      """\n'
            + BEFORE
            + '      """\n',
            'Feature: Docstrings\n  Scenario: Real\n    Given text\n      """\n'
            + AFTER
            + '      """\n',
            SCENARIO,
            "login",
            False,
        ),
    ],
)
def test_exception_a_comparison(
    before: str, after: str, name: str, slug: str, expected: bool
) -> None:
    assert is_exception_a_removal(before, after, scenario_name=name, story_slug=slug) is expected


@pytest.mark.parametrize(
    ("kind", "files", "after", "other_test_edit", "expected"),
    [
        ("scenario", ["src/login.py"], AFTER, False, 0),
        ("scenario", ["src/login.py"], AFTER, True, 1),
        ("scenario", ["src/login.py"], AFTER.replace("Given", "When", 1), False, 1),
        ("unit", ["src/login.py"], AFTER, False, 1),
        (None, ["e2eTests"], AFTER, False, 1),
    ],
)
def test_mixed_pr_requires_only_exception_a(
    repo: Path,
    capsys: pytest.CaptureFixture[str],
    kind: str | None,
    files: list[str],
    after: str,
    other_test_edit: bool,
    expected: int,
) -> None:
    _bindings(repo, "rules")
    _story(repo, files, kind=kind)
    _write(repo, FEATURE, BEFORE)
    base = _commit(repo)
    _write(repo, FEATURE, after)
    _write(repo, "src/login.py", "changed")
    if other_test_edit:
        _write(repo, "e2eTests/additional.feature", "additional")
    _commit(repo)
    assert main(_args(repo, base)) == expected
    error = capsys.readouterr().err
    assert (f"'{FEATURE}': PR mixes" in error) is bool(expected)
    assert ("'e2eTests/additional.feature': PR mixes" in error) is other_test_edit
