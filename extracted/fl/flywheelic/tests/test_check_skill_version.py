from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
import yaml

SKILL_PATH = ".agents/skills/demo-skill/SKILL.md"
BASE_TEXT = "# Demo skill\n\nOriginal instructions.\n"


def _git(repo: Path, *args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", "user.name", "Tester")
    _git(tmp_path, "config", "user.email", "test@example.com")
    return tmp_path


def _commit(repo: Path) -> str:
    _git(repo, "add", "--all")
    _git(repo, "commit", "-qm", "fixture", "--allow-empty")
    return _git(repo, "rev-parse", "HEAD")


def _write_skill(
    repo: Path, version: str | None, body: str = BASE_TEXT, path: str = SKILL_PATH
) -> None:
    metadata = f'metadata:\n  flywheel-skill-version: "{version}"\n' if version is not None else ""
    skill = repo / path
    skill.parent.mkdir(parents=True, exist_ok=True)
    skill.write_text(
        f"---\nname: demo-skill\ndescription: A test skill.\n{metadata}---\n{body}",
        encoding="utf-8",
    )


def _check(repo: Path, base: str, head: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "methodology_framework.check_skill_version",
            "--base-ref",
            base,
            "--head-ref",
            head,
        ],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(
    "path",
    [
        SKILL_PATH,
        ".claude/skills/demo-skill/SKILL.md",
        "src/methodology_framework/templates/agents_skills/demo-skill/SKILL.md",
        "src/methodology_framework/templates/claude_skills/demo-skill/SKILL.md",
    ],
)
def test_changed_text_without_version_bump_fails(repo: Path, path: str) -> None:
    _write_skill(repo, "0.9.0", path=path)
    base = _commit(repo)
    _write_skill(repo, "0.9.0", "New instructions.\n", path=path)
    head = _commit(repo)
    _write_skill(repo, "0.10.0", path=path)

    result = _check(repo, base, head)
    assert result.returncode == 1
    assert path in result.stderr
    assert "must increase from 0.9.0 (found 0.9.0)" in result.stderr


def test_changed_text_with_numeric_version_bump_passes(repo: Path) -> None:
    _write_skill(repo, "0.9.0")
    base = _commit(repo)
    _write_skill(repo, "0.10.0", "New instructions.\n")

    result = _check(repo, base, _commit(repo))
    assert result.returncode == 0, result.stderr


def test_unchanged_text_passes(repo: Path) -> None:
    _write_skill(repo, "0.9.0")
    base = _commit(repo)

    result = _check(repo, base, _commit(repo))
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    ("head_version", "diagnostic"),
    [
        ("0.9.0", "must increase from 0.10.0 (found 0.9.0)"),
        (None, "must increase from 0.10.0 (found no version)"),
        ("latest", "must be a dotted-integer version"),
    ],
    ids=["lowered", "removed", "malformed"],
)
def test_version_must_increase(repo: Path, head_version: str | None, diagnostic: str) -> None:
    _write_skill(repo, "0.10.0")
    base = _commit(repo)
    _write_skill(repo, head_version)

    result = _check(repo, base, _commit(repo))
    assert result.returncode == 1
    assert SKILL_PATH in result.stderr
    assert diagnostic in result.stderr


def test_new_skill_passes(repo: Path) -> None:
    base = _commit(repo)
    _write_skill(repo, "0.1.0")

    result = _check(repo, base, _commit(repo))
    assert result.returncode == 0, result.stderr


def test_removed_skill_passes(repo: Path) -> None:
    _write_skill(repo, "0.9.0")
    base = _commit(repo)
    (repo / SKILL_PATH).unlink()

    result = _check(repo, base, _commit(repo))
    assert result.returncode == 0, result.stderr


def test_unversioned_skill_is_ignored(repo: Path) -> None:
    _write_skill(repo, None)
    base = _commit(repo)
    _write_skill(repo, None, "New instructions.\n")

    result = _check(repo, base, _commit(repo))
    assert result.returncode == 0, result.stderr


def test_versioned_non_shipped_skill_is_ignored(repo: Path) -> None:
    path = "examples/demo-skill/SKILL.md"
    _write_skill(repo, "0.9.0", path=path)
    base = _commit(repo)
    _write_skill(repo, "0.9.0", "New instructions.\n", path=path)

    result = _check(repo, base, _commit(repo))
    assert result.returncode == 0, result.stderr


def test_rendered_shared_block_change_requires_a_bump(repo: Path) -> None:
    body = (
        BASE_TEXT + "\n<!-- flywheel-shared-authoring-rules: begin -->\n"
        "Original shared rules.\n"
        "<!-- flywheel-shared-authoring-rules: end -->\n"
    )
    _write_skill(repo, "0.9.0", body)
    base = _commit(repo)
    _write_skill(repo, "0.9.0", body.replace("Original shared rules.", "New shared rules."))

    result = _check(repo, base, _commit(repo))
    assert result.returncode == 1
    assert SKILL_PATH in result.stderr


def test_branch_behind_main_uses_merge_base(repo: Path) -> None:
    _write_skill(repo, "0.9.0")
    _commit(repo)
    _git(repo, "switch", "-qc", "feature")
    (repo / "feature.txt").write_text("Feature work.\n", encoding="utf-8")
    head = _commit(repo)
    _git(repo, "switch", "-q", "main")
    _write_skill(repo, "0.10.0", "Main-only instructions.\n")
    base = _commit(repo)

    result = _check(repo, base, head)
    assert result.returncode == 0, result.stderr


def test_unreadable_base_fails(repo: Path) -> None:
    head = _commit(repo)

    result = _check(repo, "missing-base", head)
    assert result.returncode == 1
    assert "missing-base" in result.stderr


def test_missing_merge_base_fails(repo: Path) -> None:
    _write_skill(repo, "0.9.0")
    base = _commit(repo)
    _git(repo, "switch", "-q", "--orphan", "unrelated")
    head = _commit(repo)

    result = _check(repo, base, head)
    assert result.returncode == 1
    assert "merge-base" in result.stderr


def test_ci_runs_guard_for_pull_requests_in_existing_job() -> None:
    workflow = Path(__file__).resolve().parents[1] / ".github/workflows/ci.yml"
    steps = yaml.safe_load(workflow.read_text(encoding="utf-8"))["jobs"]["lint-typecheck-test"][
        "steps"
    ]
    guard = next(
        (
            step
            for step in steps
            if "python -m methodology_framework.check_skill_version" in step.get("run", "")
        ),
        None,
    )
    assert guard is not None, "lint-typecheck-test must run the skill version guard"
    assert guard["if"] == "github.event_name == 'pull_request'"
    assert guard["env"]["BASE_SHA"] == "${{ github.event.pull_request.base.sha }}"
    assert guard["env"]["HEAD_SHA"] == "${{ github.event.pull_request.head.sha }}"
    assert '--base-ref="$BASE_SHA"' in guard["run"]
    assert '--head-ref="$HEAD_SHA"' in guard["run"]
    checkout = next(step for step in steps if step.get("uses", "").startswith("actions/checkout@"))
    assert checkout["with"]["fetch-depth"] == 0
    assert steps.index(checkout) < steps.index(guard)
