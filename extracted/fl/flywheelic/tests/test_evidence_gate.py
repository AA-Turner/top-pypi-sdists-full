"""Regression evidence is read from PR commits, not produced by running tests."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
import requests

from methodology_framework import check_evidence_gate
from methodology_framework.evidence_gate import Decision, evaluate_evidence
from methodology_framework.pr_suite_selector import STORY_PR_TEST_SUITE_CHECK_NAME

TITLE = "Implement fix (EX-123)"
UNIT = "src/test_bug.py"
FEATURE = "scenarios/bug.feature"
SCENARIO = "Keep the original value"
FEATURE_TEXT = f"Feature: store\n  Scenario: {SCENARIO}\n    Then the result is unchanged\n"
BLOCKED = FEATURE_TEXT.replace("  Scenario:", "  @story:fix @REQ-EX-1 @blocked\n  Scenario:")
RUNS = 'regression_evidence:\n  base_run: "test: expected 1, got 0"\n  passing_run: "test: passed"'


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def put(root: Path, path: str, text: str) -> None:
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")


def commit(root: Path) -> str:
    git(root, "add", "-A")
    git(
        root,
        "-c",
        "user.name=Fixture",
        "-c",
        "user.email=fixture@example.test",
        "commit",
        "--allow-empty",
        "-qm",
        "Fixture",
    )
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q")
    return tmp_path


def mode(repo: Path, value: str | None) -> None:
    if value is not None:
        put(
            repo,
            ".flywheel/playbook-bindings.yml",
            f'TEST_STORY_MODE: "{value}"\nTEST_FOLDER: scenarios\n'
            "RUNWAY_SUITE_LANE: example/runway/.github/workflows/suite.yml@v1\n",
        )


def story(
    root: Path,
    *,
    kind: str = "unit",
    path: str = UNIT,
    name: str = "test_bug",
    notes: str | None = RUNS,
    deps: str = "[]",
) -> None:
    put(
        root,
        "docs/stories/fix.md",
        f"---\ntitle: Fix\njira_key: EX-123\ndepends_on: {deps}\n"
        f"regression_test:\n  kind: {kind}\n  path: {path}\n  name: {name}\n---\n"
        "## Files\n\n- `src/fix.py`\n"
        + (f"\n## Post-execution notes\n\n```yaml\n{notes}\n```\n" if notes is not None else ""),
    )


def no_suite(*_args: str) -> str:
    pytest.fail("The suite must not be looked up in this mode")


@pytest.mark.parametrize("test_mode", [None, "off", "rules", "run"])
def test_unit_always_reads_both_runs_and_committed_source(
    repo: Path, test_mode: str | None
) -> None:
    mode(repo, test_mode)
    base = commit(repo)
    story(repo)
    put(repo, UNIT, "raise RuntimeError('Do not import this')\ndef test_bug(): pass\n")
    head = commit(repo)
    put(repo, UNIT, "# dirty workspace is not evidence\n")
    seen = []

    def check(name: str, sha: str) -> str:
        seen.append((name, sha))
        return "success"

    result = evaluate_evidence(repo, "docs/stories", base, head, TITLE, check)
    assert not result.unmet
    assert seen == ([(STORY_PR_TEST_SUITE_CHECK_NAME, head)] if test_mode == "run" else [])
    assert bool(result.notices) == (test_mode == "rules")


@pytest.mark.parametrize(
    "notes",
    [
        None,
        "",
        "regression_evidence: {}",
        "regression_evidence: []",
        "regression_evidence: }",
        'regression_evidence:\n  base_run: " "\n  passing_run: false',
        "regression_evidence:\n  base_run: [fail]\n  passing_run: {summary: pass}",
        "regression_evidence: null\n" + RUNS,
    ],
)
def test_unusable_notes_and_wrong_named_test_are_all_unmet(repo: Path, notes: str | None) -> None:
    base = commit(repo)
    story(repo, notes=notes)
    put(repo, UNIT, "# def test_bug(): pass\ndef test_bug_other(): pass\n")
    head = commit(repo)
    findings = evaluate_evidence(repo, "docs/stories", base, head, TITLE, no_suite).unmet
    assert len(findings) == 3
    assert "base_run" in findings[0]
    assert "passing_run" in findings[1]
    assert "not found" in findings[2]


def test_no_story_or_no_regression_does_not_read_suite(repo: Path) -> None:
    mode(repo, "run")
    put(repo, "docs/stories/fix.md", "---\ntitle: Fix\njira_key: EX-123\n---\n")
    head = commit(repo)
    assert (
        "No active"
        in evaluate_evidence(repo, "docs/stories", head, head, "Unrelated", no_suite).notices[0]
    )
    assert (
        "no regression_test"
        in evaluate_evidence(repo, "docs/stories", head, head, TITLE, no_suite).notices[0]
    )


@pytest.mark.parametrize("test_mode", [None, "off"])
def test_scenario_off_does_not_require_notes_test_folder_or_suite(
    repo: Path, test_mode: str | None
) -> None:
    mode(repo, test_mode)
    base = commit(repo)
    story(repo, kind="scenario", path=FEATURE, name=SCENARIO, notes=None)
    head = commit(repo)
    assert evaluate_evidence(repo, "docs/stories", base, head, TITLE, no_suite) == Decision(
        ("Scenario regression checks are off.",)
    )


@pytest.mark.parametrize(
    ("after", "dep_notes", "extra", "unmet"),
    [
        (BLOCKED.replace(" @blocked", ""), RUNS, False, []),
        (FEATURE_TEXT, RUNS, False, ["outside Exception A"]),
        (BLOCKED, RUNS, False, ["blocked"]),
        (BLOCKED.replace(" @blocked", ""), "", False, ["test-story dependency"]),
        (BLOCKED.replace(" @blocked", ""), RUNS, True, ["outside Exception A"]),
    ],
)
def test_paired_scenario(
    repo: Path, after: str, dep_notes: str, extra: bool, unmet: list[str]
) -> None:
    mode(repo, "rules")
    put(repo, FEATURE, BLOCKED)
    put(
        repo,
        "docs/stories/done/stories/test-story.md",
        f"---\ntitle: Prepare test\n---\n## Files\n- `{FEATURE}`\n"
        f"## Post-execution notes\n```yaml\n{dep_notes}\n```\n",
    )
    base = commit(repo)
    story(repo, kind="scenario", path=FEATURE, name=SCENARIO, deps="[test-story]")
    put(repo, FEATURE, after)
    if extra:
        put(repo, "scenarios/extra.feature", FEATURE_TEXT)
    head = commit(repo)
    result = evaluate_evidence(repo, "docs/stories", base, head, TITLE, no_suite)
    assert result.notices == ("Suite result not required in rules mode.",)
    assert len(result.unmet) == len(unmet)
    assert all(expected in finding for expected, finding in zip(unmet, result.unmet))


@pytest.mark.parametrize("paired", [True, False])
def test_unresolved_dependency_needs_a_resolved_test_story(repo: Path, paired: bool) -> None:
    mode(repo, "rules")
    put(repo, FEATURE, BLOCKED if paired else FEATURE_TEXT)
    if paired:
        put(
            repo,
            "docs/stories/done/stories/test-story.md",
            f"---\ntitle: Prepare test\n---\n## Files\n- `{FEATURE}`\n"
            f"## Post-execution notes\n```yaml\n{RUNS}\n```\n",
        )
    base = commit(repo)
    deps = "[companion-pr, test-story]" if paired else "[companion-pr]"
    story(repo, kind="scenario", path=FEATURE, name=SCENARIO, deps=deps)
    if paired:
        put(repo, FEATURE, BLOCKED.replace(" @blocked", ""))
    result = evaluate_evidence(repo, "docs/stories", base, commit(repo), TITLE, no_suite)
    assert result.unmet == (
        ()
        if paired
        else ("regression_evidence.base_run: cannot resolve dependency 'companion-pr'",)
    )


@pytest.mark.parametrize(("at_base", "expect_met"), [(FEATURE_TEXT, True), ("", False)])
def test_already_red_needs_existing_scenario_at_base(
    repo: Path, at_base: str, expect_met: bool
) -> None:
    mode(repo, "rules")
    put(repo, FEATURE, at_base)
    base = commit(repo)
    story(repo, kind="scenario", path=FEATURE, name=SCENARIO)
    put(repo, FEATURE, FEATURE_TEXT)
    result = evaluate_evidence(repo, "docs/stories", base, commit(repo), TITLE, no_suite)
    if expect_met:
        assert not result.unmet
    else:
        assert len(result.unmet) == 2
        assert any("base_run" in finding for finding in result.unmet)


@pytest.mark.parametrize("suite", [None, "failure", "skipped", "pending", "unevaluable"])
def test_run_requires_fixed_suite_result(repo: Path, suite: str | None) -> None:
    mode(repo, "run")
    base = commit(repo)
    story(repo)
    put(repo, UNIT, "def test_bug(): pass\n")
    head = commit(repo)

    def checked(name: str, sha: str) -> str | None:
        assert name == STORY_PR_TEST_SUITE_CHECK_NAME
        assert sha == head
        return suite

    result = evaluate_evidence(repo, "docs/stories", base, head, TITLE, checked)
    assert len(result.unmet) == 1
    assert STORY_PR_TEST_SUITE_CHECK_NAME in result.unmet[0]
    assert (suite or "no evaluable result") in result.unmet[0]


def test_cli_succeeds_and_reports_all_unmet_checks(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = commit(repo)
    story(repo, notes=None)
    commit(repo)
    args = ["--repo-root", str(repo), "--base-ref", base, "--pr-title", TITLE]
    assert check_evidence_gate.main(args) == 0
    output = capsys.readouterr().out
    assert output.count("Evidence gate (advisory) — unmet:") == 3
    assert "base_run" in output and "passing_run" in output and UNIT in output


def test_invalid_bindings_do_not_suppress_unit_findings(repo: Path) -> None:
    mode(repo, "unsupported")
    base = commit(repo)
    story(repo, notes=None)
    findings = evaluate_evidence(repo, "docs/stories", base, commit(repo), TITLE, no_suite).unmet
    assert len(findings) == 4
    assert "mode could not be evaluated" in findings[0]


@pytest.fixture
def github_context(monkeypatch: pytest.MonkeyPatch) -> None:
    for key, value in {
        "GH_TOKEN": "fixture-token",
        "GITHUB_REPOSITORY": "example/repo",
        "GITHUB_API_URL": "https://api.github.example",
        "PR_NUMBER": "42",
    }.items():
        monkeypatch.setenv(key, value)


def test_suite_reader_uses_exact_pr_head_and_check(
    monkeypatch: pytest.MonkeyPatch, github_context: None
) -> None:
    name = STORY_PR_TEST_SUITE_CHECK_NAME
    check = {
        "name": name,
        "status": "completed",
        "conclusion": "success",
        "head_sha": "fixture-sha",
        "app": {"slug": "github-actions"},
        "pull_requests": [{"number": 42}],
    }
    endpoint = "https://api.github.example/repos/example/repo/commits/fixture-sha/check-runs"
    checks = [
        dict(check, name=f"{name} other", conclusion="failure"),
        dict(check, pull_requests=[{"number": 43}], conclusion="failure"),
        dict(check, head_sha="other", conclusion="failure"),
        check,
    ]

    def get(url: str, *, params: list[tuple[str, object]], **_kwargs: object) -> object:
        assert url == endpoint
        assert dict(params)["check_name"] == name
        return _response(200, checks)

    monkeypatch.setattr(check_evidence_gate.requests, "get", get)
    assert check_evidence_gate._suite_result(name, "fixture-sha") == "success"


def _response(status: int, checks: list[dict[str, object]]) -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps({"check_runs": checks}).encode()
    return response


def test_suite_reader_reports_missing_or_unavailable(
    monkeypatch: pytest.MonkeyPatch, github_context: None
) -> None:
    monkeypatch.setattr(check_evidence_gate, "_SUITE_WAIT_SECONDS", 0)
    name = STORY_PR_TEST_SUITE_CHECK_NAME
    monkeypatch.setattr(check_evidence_gate.requests, "get", lambda *_a, **_kw: _response(200, []))
    assert check_evidence_gate._suite_result(name, "fixture-sha") is None
    monkeypatch.setattr(check_evidence_gate.requests, "get", lambda *_a, **_kw: _response(403, []))
    assert "unavailable" in check_evidence_gate._suite_result(name, "fixture-sha")
