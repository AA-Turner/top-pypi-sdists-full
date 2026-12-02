"""Tests for the writeback merge (writeback-prs-merge-as-the-loop-app-after-verified-checks)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from methodology_framework import writeback_merge as wm
from methodology_framework.story_model import JsonValue
from methodology_framework.writeback import SQUASH_MERGE_SUBJECT, WRITEBACK_BRANCH

SLUG = "org/repo"
BINDINGS = {"AGENT_COMMIT_IDENTITIES": ["devin-ai-integration\\[bot\\]", "flywheel-loop\\[bot\\]"]}
REQUIRED = frozenset({"story-post-exec-gate / post-exec-gate", "story-lint / story-lint"})
HEAD = "abc123"


def _pr(**overrides: Any) -> dict[str, Any]:
    pr: dict[str, Any] = {
        "number": 7,
        "state": "open",
        "merged": False,
        "draft": False,
        "labels": [{"name": "writeback"}],
        "user": {"login": "flywheel-loop[bot]"},
        "base": {"ref": "main", "repo": {"default_branch": "main"}},
        "head": {"ref": "automated/populate-acus", "sha": HEAD},
        "body": "Automated.",
    }
    pr.update(overrides)
    return pr


def _run(name: str, conclusion: str | None, run_id: int = 1) -> dict[str, Any]:
    status = "completed" if conclusion else "in_progress"
    return {"id": run_id, "name": name, "status": status, "conclusion": conclusion}


GREEN = [_run("post-exec-gate", "success", 1), _run("story-lint", "success", 2)]


def _ruleset_routes() -> dict[str, JsonValue]:
    return {
        f"repos/{SLUG}/rulesets": [{"id": 1, "enforcement": "active", "target": "branch"}],
        f"repos/{SLUG}/rulesets/1": {
            "enforcement": "active",
            "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
            "rules": [
                {
                    "type": "required_status_checks",
                    "parameters": {
                        "required_status_checks": [{"context": ctx} for ctx in sorted(REQUIRED)]
                    },
                }
            ],
        },
    }


class FakeApi:
    def __init__(
        self,
        routes: dict[str, JsonValue],
        merge_response: tuple[int, str] = (200, "Pull Request successfully merged"),
    ) -> None:
        self.routes = routes
        self.merge_response = merge_response
        self.merges: list[tuple[str, int, dict[str, Any]]] = []

    def get(self, path: str) -> JsonValue | None:
        return self.routes.get(path)

    def merge(self, slug: str, number: int, body: dict[str, Any]) -> tuple[int, str]:
        self.merges.append((slug, number, body))
        return self.merge_response


def _api(
    pr: dict[str, Any] | None = None,
    runs: list[dict[str, Any]] | None = None,
    *,
    rulesets: bool = True,
    extra: dict[str, JsonValue] | None = None,
    merge_response: tuple[int, str] = (200, "merged"),
) -> FakeApi:
    pr = pr if pr is not None else _pr()
    routes: dict[str, JsonValue] = {
        f"repos/{SLUG}/pulls/{pr['number']}": pr,
        f"repos/{SLUG}/commits/{HEAD}/check-runs": {
            "check_runs": runs if runs is not None else GREEN
        },
    }
    if rulesets:
        routes.update(_ruleset_routes())
    routes.update(extra or {})
    return FakeApi(routes, merge_response)


# --- evaluate ---------------------------------------------------------------


def test_no_label_never_merges() -> None:
    decision = wm.evaluate(_pr(labels=[{"name": "automated"}]), GREEN, REQUIRED, None, BINDINGS)
    assert decision == wm.MergeDecision(False, "not_labelled_writeback")


def test_non_agent_author_never_merges() -> None:
    decision = wm.evaluate(_pr(user={"login": "octocat"}), GREEN, REQUIRED, None, BINDINGS)
    assert decision == wm.MergeDecision(False, "author_not_an_agent")


def test_absent_agent_identities_never_merge() -> None:
    assert wm.evaluate(_pr(), GREEN, REQUIRED, None, {}).reason == "author_not_an_agent"


def test_base_other_than_default_branch_never_merges() -> None:
    pr = _pr(base={"ref": "fb/epic", "repo": {"default_branch": "main"}})
    assert wm.evaluate(pr, GREEN, REQUIRED, None, BINDINGS).reason == "base_not_default_branch"


def test_draft_never_merges() -> None:
    assert wm.evaluate(_pr(draft=True), GREEN, REQUIRED, None, BINDINGS).reason == "draft"


def test_a_required_check_pending_waits() -> None:
    runs = [_run("post-exec-gate", "success", 1), _run("story-lint", None, 2)]
    assert wm.evaluate(_pr(), runs, REQUIRED, None, BINDINGS).reason == "checks_pending"


def test_a_required_check_missing_waits() -> None:
    runs = [_run("post-exec-gate", "success", 1)]
    assert wm.evaluate(_pr(), runs, REQUIRED, None, BINDINGS).reason == "checks_pending"


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "timed_out"])
def test_one_failed_check_blocks(conclusion: str) -> None:
    runs = [_run("post-exec-gate", conclusion, 1), _run("story-lint", None, 2)]
    assert wm.evaluate(_pr(), runs, REQUIRED, None, BINDINGS).reason == "checks_failed"


def test_a_rerun_supersedes_the_failed_run() -> None:
    runs = [*GREEN, _run("story-lint", "failure", 0)]
    assert wm.evaluate(_pr(), runs, REQUIRED, None, BINDINGS).merge is True


def test_all_green_without_implementation_line_merges() -> None:
    decision = wm.evaluate(_pr(), GREEN, REQUIRED, None, BINDINGS)
    assert decision == wm.MergeDecision(True, "2 required checks success")


def test_all_green_with_unmerged_implementation_waits() -> None:
    decision = wm.evaluate(_pr(), GREEN, REQUIRED, False, BINDINGS)
    assert decision == wm.MergeDecision(False, "implementation_unmerged")


def test_all_green_with_merged_implementation_merges() -> None:
    assert wm.evaluate(_pr(), GREEN, REQUIRED, True, BINDINGS).merge is True


# --- main / run -------------------------------------------------------------


def _write(tmp_path: Path, event: dict[str, Any]) -> tuple[Path, Path]:
    event_path = tmp_path / "event.json"
    event_path.write_text(json.dumps(event), encoding="utf-8")
    bindings_path = tmp_path / "bindings.yml"
    bindings_path.write_text(
        'AGENT_COMMIT_IDENTITIES: ["devin-ai-integration\\\\[bot\\\\]", '
        '"flywheel-loop\\\\[bot\\\\]"]\n',
        encoding="utf-8",
    )
    return event_path, bindings_path


def _main(tmp_path: Path, event: dict[str, Any], api: FakeApi, *extra: str) -> int:
    event_path, bindings_path = _write(tmp_path, event)
    argv = ["--event", str(event_path), "--bindings", str(bindings_path), "--repo", SLUG, *extra]
    return wm.main(argv, api=api)


CHECK_SUITE = {"check_suite": {"head_sha": HEAD, "pull_requests": [{"number": 7}]}}


def test_check_suite_event_merges_squash_as_app(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    api = _api()
    assert _main(tmp_path, CHECK_SUITE, api) == 0
    assert api.merges == [(SLUG, 7, {"merge_method": "squash", "sha": HEAD})]
    assert "merged #7 as the loop app: 2 required checks success" in capsys.readouterr().out


def test_sync_writeback_merges_with_the_skip_ci_subject(tmp_path: Path) -> None:
    api = _api(_pr(head={"ref": WRITEBACK_BRANCH, "sha": HEAD}))
    assert _main(tmp_path, CHECK_SUITE, api) == 0
    assert api.merges[0][2]["commit_title"] == SQUASH_MERGE_SUBJECT


def test_empty_pull_requests_is_not_ours(tmp_path: Path) -> None:
    api = _api()
    event = {"check_suite": {"head_sha": HEAD, "pull_requests": []}}
    assert _main(tmp_path, event, api) == 0
    assert api.merges == []


def test_required_none_fails_loud_and_never_merges(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    api = _api(rulesets=False)
    assert _main(tmp_path, CHECK_SUITE, api) == 1
    out = capsys.readouterr().out
    assert "::error::" in out
    assert "administration: read" in out
    assert "2.6a" in out
    assert api.merges == []


def test_unlabelled_pr_exits_before_reading_rulesets(tmp_path: Path) -> None:
    api = _api(_pr(labels=[]), rulesets=False)
    assert _main(tmp_path, CHECK_SUITE, api) == 0
    assert api.merges == []


def test_concurrent_merge_405_exits_zero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    api = _api(merge_response=(405, "Pull Request is already merged"))
    assert _main(tmp_path, CHECK_SUITE, api) == 0
    assert "already merged by a concurrent run" in capsys.readouterr().out


def test_409_with_live_merged_flag_exits_zero(tmp_path: Path) -> None:
    api = _api(merge_response=(409, "Pull Request is not mergeable"))
    real_get = api.get
    calls = {"n": 0}

    def get(path: str) -> JsonValue | None:
        if path == f"repos/{SLUG}/pulls/7":
            calls["n"] += 1
            if calls["n"] > 1:
                return _pr(state="closed", merged=True)
        return real_get(path)

    api.get = get  # type: ignore[method-assign]
    assert _main(tmp_path, CHECK_SUITE, api) == 0


def test_other_merge_failure_is_a_hard_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    api = _api(merge_response=(403, "Resource not accessible by integration"))
    assert _main(tmp_path, CHECK_SUITE, api) == 1
    assert "::error::merge of #7 failed: HTTP 403" in capsys.readouterr().out


def test_stale_check_suite_finds_runs_missing_on_the_current_head(tmp_path: Path) -> None:
    api = _api(_pr(head={"ref": "x", "sha": "newer"}))
    api.routes[f"repos/{SLUG}/commits/newer/check-runs"] = {"check_runs": []}
    event = {"check_suite": {"head_sha": HEAD, "pull_requests": [{"number": 7}]}}
    assert _main(tmp_path, event, api) == 0
    assert api.merges == []


def test_implementation_line_gates_the_merge(tmp_path: Path) -> None:
    body = "Notes.\n\nImplementation PR: https://github.com/org/repo/pull/3\n"
    api = _api(_pr(body=body), extra={f"repos/{SLUG}/pulls/3": {"number": 3, "merged": False}})
    assert _main(tmp_path, CHECK_SUITE, api) == 0
    assert api.merges == []
    api.routes[f"repos/{SLUG}/pulls/3"] = {"number": 3, "merged": True}
    assert _main(tmp_path, CHECK_SUITE, api) == 0
    assert len(api.merges) == 1


def test_merged_implementation_pr_releases_its_writeback(tmp_path: Path) -> None:
    body = "Implementation PR: https://github.com/org/repo/pull/3\n"
    api = _api(_pr(body=body), extra={f"repos/{SLUG}/pulls/3": {"number": 3, "merged": True}})
    event = {
        "pull_request": {
            "number": 3,
            "merged": True,
            "body": "Fix.\n\nWriteback PR: https://github.com/org/repo/pull/7\n",
        }
    }
    assert _main(tmp_path, event, api) == 0
    assert [number for _, number, _ in api.merges] == [7]


def test_closed_unmerged_implementation_pr_is_a_noop(tmp_path: Path) -> None:
    api = _api()
    event = {"pull_request": {"number": 3, "merged": False, "body": "Writeback PR: #7"}}
    assert _main(tmp_path, event, api) == 0
    assert api.merges == []


def test_dispatch_pr_input_and_pr_flag(tmp_path: Path) -> None:
    api = _api()
    assert _main(tmp_path, {"inputs": {"pr": "7"}}, api) == 0
    assert _main(tmp_path, {}, api, "--pr", "7") == 0
    assert len(api.merges) == 2


def test_workflow_run_event_names_its_pull_requests(tmp_path: Path) -> None:
    api = _api()
    event = {"workflow_run": {"head_sha": HEAD, "pull_requests": [{"number": 7}]}}
    assert _main(tmp_path, event, api) == 0
    assert len(api.merges) == 1


def test_pr_line_parsing() -> None:
    assert wm.writeback_pr_ref("**Writeback PR:** #12", SLUG) == (SLUG, 12)
    assert wm.implementation_pr_ref("Implementation PR: https://github.com/a/b/pull/4", SLUG) == (
        "a/b",
        4,
    )
    assert wm.implementation_pr_ref("no line here", SLUG) is None


# --- sweep ------------------------------------------------------------------

SCHEDULE = {"schedule": "7,22,37,52 * * * *"}
OPEN_PRS_PATH = "/repos/o/r/pulls?state=open&per_page=100"


def test_candidate_prs_schedule_event_lists_open_writeback_prs() -> None:
    api = FakeApi(
        {
            OPEN_PRS_PATH: [
                {"number": 2, "labels": [{"name": "writeback"}, {"name": "automated"}]},
                {"number": 3, "labels": []},
                {"number": 1, "labels": [{"name": "writeback"}]},
            ]
        }
    )
    assert wm.candidate_prs(SCHEDULE, "o/r", None, api=api) == [1, 2]


def test_dispatch_without_pr_is_a_sweep() -> None:
    api = FakeApi({OPEN_PRS_PATH: [{"number": 4, "labels": [{"name": "writeback"}]}]})
    assert wm.candidate_prs({"inputs": {"pr": ""}}, "o/r", None, api=api) == [4]
    assert wm.candidate_prs({"inputs": {}}, "o/r", None, api=api) == [4]


def test_sweep_without_api_and_non_sweep_events_ignore_the_list() -> None:
    api = FakeApi({OPEN_PRS_PATH: [{"number": 4, "labels": [{"name": "writeback"}]}]})
    assert wm.candidate_prs(SCHEDULE, "o/r", None) == []
    assert wm.candidate_prs(SCHEDULE, "o/r", 9, api=api) == [9]
    assert wm.candidate_prs(CHECK_SUITE, "o/r", None, api=api) == [7]
    assert wm.candidate_prs({}, "o/r", None, api=api) == []


SWEEP_PATH = f"/repos/{SLUG}/pulls?state=open&per_page=100"


def test_sweep_with_no_writeback_pr_is_a_noop(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    api = _api(extra={SWEEP_PATH: [{"number": 3, "labels": []}]})
    assert _main(tmp_path, SCHEDULE, api) == 0
    assert "no-op: sweep found no open writeback PR" in capsys.readouterr().out
    assert api.merges == []


def test_unreadable_sweep_list_fails_loud(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    api = _api()
    assert _main(tmp_path, SCHEDULE, api) == 1
    assert f"::error::could not list open PRs of {SLUG}" in capsys.readouterr().out
    assert api.merges == []


def test_sweep_merges_the_green_writeback_pr(tmp_path: Path) -> None:
    api = _api(extra={SWEEP_PATH: [_pr()]})
    assert _main(tmp_path, SCHEDULE, api) == 0
    assert [number for _, number, _ in api.merges] == [7]


# --- check state details and the job summary --------------------------------


def test_check_state_names_the_contexts_not_success() -> None:
    lint = "story-lint / story-lint"
    gate = "story-post-exec-gate / post-exec-gate"
    assert wm._check_state(GREEN, REQUIRED) == (None, [])
    assert wm._check_state(GREEN[:1], REQUIRED) == ("checks_pending", [lint])
    assert wm._check_state([], REQUIRED) == ("checks_pending", [lint, gate])
    failed = [_run("post-exec-gate", "failure", 1), _run("story-lint", None, 2)]
    assert wm._check_state(failed, REQUIRED) == ("checks_failed", [lint, gate])
    decision = wm.evaluate(_pr(), GREEN[:1], REQUIRED, None, BINDINGS)
    assert decision.details == (lint,)
    assert wm.MergeDecision(merge=True, reason="x").details == ()


def _summary(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "summary.md"
    path.write_text("# earlier step\n", encoding="utf-8")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(path))
    return path


def test_pending_verdict_names_the_waiting_checks_in_the_summary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    summary = _summary(tmp_path, monkeypatch)
    api = _api(runs=[_run("post-exec-gate", "success", 1), _run("story-lint", None, 2)])
    assert _main(tmp_path, CHECK_SUITE, api) == 0
    line = "- #7: no-op checks_pending — waiting on: story-lint / story-lint"
    assert summary.read_text(encoding="utf-8") == f"# earlier step\n{line}\n"
    assert line in capsys.readouterr().out


def test_merged_verdict_is_appended_to_the_summary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    summary = _summary(tmp_path, monkeypatch)
    api = _api()
    assert _main(tmp_path, CHECK_SUITE, api) == 0
    line = "- #7: merged as the loop app (2 required checks success)"
    assert summary.read_text(encoding="utf-8") == f"# earlier step\n{line}\n"
    assert line in capsys.readouterr().out


def test_failed_other_and_error_verdict_lines(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    summary = _summary(tmp_path, monkeypatch)
    failed = [_run("post-exec-gate", "failure", 1), _run("story-lint", "success", 2)]
    assert _main(tmp_path, CHECK_SUITE, _api(runs=failed)) == 0
    assert _main(tmp_path, CHECK_SUITE, _api(_pr(draft=True))) == 0
    assert _main(tmp_path, CHECK_SUITE, _api(merge_response=(403, "nope"))) == 1
    assert summary.read_text(encoding="utf-8").splitlines()[1:] == [
        "- #7: no-op checks_failed — failed: story-post-exec-gate / post-exec-gate",
        "- #7: no-op draft",
        "- #7: error merge of #7 failed: HTTP 403: nope",
    ]


def test_no_summary_variable_prints_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    assert _main(tmp_path, CHECK_SUITE, _api(_pr(draft=True))) == 0
    assert "- #7: no-op draft" in capsys.readouterr().out
