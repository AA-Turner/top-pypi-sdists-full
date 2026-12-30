"""Tests for the single closer: tickets close by head branch, never by title."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import requests
import yaml

from methodology_framework import jira_close_on_merge as closer
from methodology_framework.jira_close_on_merge import CloseDecision, decide, epic_key_lookup

REPO_ROOT = Path(__file__).resolve().parents[1]
REUSABLE = REPO_ROOT / ".github" / "workflows" / "jira-close-on-merge.yml"
CALLER = REPO_ROOT / ".github" / "workflows" / "close-on-merge.yml"

BINDINGS: dict[str, Any] = {
    "playbook_bindings": {"PROJECT_KEY": "RWY"},
    "AGENT_COMMIT_IDENTITIES": ["devin-ai-integration\\[bot\\]", "flywheel-loop\\[bot\\]"],
}


def _pr(
    head: str = "RWY-38/one-closer",
    *,
    merged: bool = True,
    base: str = "main",
    default_branch: str = "main",
    login: str = "devin-ai-integration[bot]",
    title: str = "feat: one closer (RWY-38)",
) -> dict[str, Any]:
    return {
        "merged": merged,
        "title": title,
        "body": "Implements RWY-99 and closes METH-1",
        "head": {"ref": head},
        "base": {"ref": base, "repo": {"default_branch": default_branch}},
        "user": {"login": login},
    }


def _no_epic(slug: str) -> str | None:
    return None


# ---------------------------------------------------------------------------
# decide
# ---------------------------------------------------------------------------


class TestDecide:
    def test_story_branch_closes_its_key(self) -> None:
        assert decide(_pr(), BINDINGS, _no_epic) == CloseDecision(
            "RWY-38", "story", "story_branch"
        )

    def test_epic_branch_closes_the_marker_key(self) -> None:
        decision = decide(_pr("fb/dev-pipeline"), BINDINGS, {"dev-pipeline": "RWY-4"}.get)
        assert decision == CloseDecision("RWY-4", "epic", "feature_branch")

    def test_epic_branch_without_marker_is_none(self) -> None:
        decision = decide(_pr("fb/dev-pipeline"), BINDINGS, _no_epic)
        assert decision == CloseDecision(None, "none", "epic_marker_not_synced")

    @pytest.mark.parametrize(
        "head", ["chore/smoke", "feature/RWY-38", "fb/a/b", "RWY-38", "METH-5/x", "rwy-38/x"]
    )
    def test_non_router_branch_is_none(self, head: str) -> None:
        decision = decide(_pr(head), BINDINGS, _no_epic)
        assert decision == CloseDecision(None, "none", "head_not_a_router_branch")

    def test_lowercase_branch_is_none(self) -> None:
        assert decide(_pr("rwy-38/x"), BINDINGS, _no_epic).kind == "none"

    def test_non_agent_author_is_none(self) -> None:
        decision = decide(_pr(login="octocat"), BINDINGS, _no_epic)
        assert decision == CloseDecision(None, "none", "author_not_an_agent")

    def test_identity_regex_is_fullmatched_not_searched(self) -> None:
        decision = decide(_pr(login="devin-ai-integration[bot]-fork"), BINDINGS, _no_epic)
        assert decision.reason == "author_not_an_agent"

    def test_absent_identities_never_close(self) -> None:
        bindings = {"playbook_bindings": {"PROJECT_KEY": "RWY"}}
        assert decide(_pr(), bindings, _no_epic).reason == "author_not_an_agent"

    def test_base_not_default_is_none(self) -> None:
        decision = decide(_pr(base="fb/dev-pipeline"), BINDINGS, _no_epic)
        assert decision == CloseDecision(None, "none", "base_not_default_branch")

    def test_unmerged_is_none(self) -> None:
        assert decide(_pr(merged=False), BINDINGS, _no_epic) == CloseDecision(
            None, "none", "pr_not_merged"
        )

    def test_title_with_a_different_key_is_ignored(self) -> None:
        decision = decide(_pr(title="fix: RWY-99 (METH-1)"), BINDINGS, _no_epic)
        assert decision.key == "RWY-38"

    def test_keyed_title_on_a_non_router_branch_closes_nothing(self) -> None:
        decision = decide(_pr("chore/x", title="RWY-38"), BINDINGS, _no_epic)
        assert decision.kind == "none"

    def test_title_and_body_are_never_read(self) -> None:
        class Guarded(dict[str, Any]):
            def __getitem__(self, key: str) -> Any:
                assert key not in ("title", "body"), f"decide read pr[{key!r}]"
                return super().__getitem__(key)

            def get(self, key: str, default: Any = None) -> Any:
                assert key not in ("title", "body"), f"decide read pr[{key!r}]"
                return super().get(key, default)

        assert decide(Guarded(_pr()), BINDINGS, _no_epic).key == "RWY-38"


class TestEpicKeyLookup:
    def test_reads_the_keyed_marker_stem(self, tmp_path: Path) -> None:
        (tmp_path / "dev-pipeline").mkdir()
        (tmp_path / "dev-pipeline" / "RWY-4.md").write_text("---\n---\n")
        (tmp_path / "dev-pipeline" / "some-story.md").write_text("x")
        assert epic_key_lookup(tmp_path)("dev-pipeline") == "RWY-4"

    def test_unsynced_epic_md_marker_is_none(self, tmp_path: Path) -> None:
        (tmp_path / "dev-pipeline").mkdir()
        (tmp_path / "dev-pipeline" / "epic.md").write_text("x")
        assert epic_key_lookup(tmp_path)("dev-pipeline") is None

    def test_missing_directory_is_none(self, tmp_path: Path) -> None:
        assert epic_key_lookup(tmp_path)("nope") is None


# ---------------------------------------------------------------------------
# main: status guard and transition
# ---------------------------------------------------------------------------


class FakeClient:
    def __init__(self, status: str, transitions: list[dict[str, Any]] | None = None) -> None:
        self.status = status
        self.transitions = (
            transitions
            if transitions is not None
            else [
                {"id": "21", "name": "In Progress", "to": {"name": "In Progress"}},
                {"id": "41", "name": "Close it", "to": {"name": "Done"}},
            ]
        )
        self.transitioned: list[tuple[str, str]] = []

    def get_issue_status_name(self, key: str) -> str:
        return self.status

    def get_transitions(self, key: str) -> list[dict[str, Any]]:
        return self.transitions

    def transition_issue(self, key: str, transition_id: str) -> None:
        self.transitioned.append((key, transition_id))


@pytest.fixture()
def run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    bindings = tmp_path / "bindings.yml"
    bindings.write_text(yaml.safe_dump(BINDINGS), encoding="utf-8")
    stories = tmp_path / "stories"
    (stories / "dev-pipeline").mkdir(parents=True)
    (stories / "dev-pipeline" / "RWY-4.md").write_text("x")

    def _run(pr: dict[str, Any], client: FakeClient | None, bindings_path: Path = bindings) -> int:
        event = tmp_path / "event.json"
        event.write_text(json.dumps({"action": "closed", "pull_request": pr}), encoding="utf-8")

        def build(project_key: str) -> FakeClient:
            if client is None:
                raise AssertionError("no Jira client for a none decision")
            return client

        monkeypatch.setattr(closer, "_build_client", build)
        return closer.main(
            [
                "--event",
                str(event),
                "--bindings",
                str(bindings_path),
                "--stories-dir",
                str(stories),
            ]
        )

    return _run


class TestStatusGuard:
    def test_in_review_story_transitions_once_with_the_done_id(
        self, run: Any, capsys: pytest.CaptureFixture[str]
    ) -> None:
        client = FakeClient("In Review")
        assert run(_pr(), client) == 0
        assert client.transitioned == [("RWY-38", "41")]
        assert "transitioned RWY-38 In Review → Done (head RWY-38/one-closer)" in (
            capsys.readouterr().out
        )

    def test_blocked_story_is_transitioned_to_done(self, run: Any) -> None:
        client = FakeClient("Blocked")
        assert run(_pr(), client) == 0
        assert client.transitioned == [("RWY-38", "41")]

    def test_in_progress_story_is_transitioned_to_done(
        self, run: Any, capsys: pytest.CaptureFixture[str]
    ) -> None:
        client = FakeClient("In Progress")
        assert run(_pr(), client) == 0
        assert client.transitioned == [("RWY-38", "41")]
        assert "transitioned RWY-38 In Progress → Done" in capsys.readouterr().out

    def test_replayed_done_event_is_skipped_without_a_transition_call(self, run: Any) -> None:
        client = FakeClient("Done")
        client.get_transitions = None  # type: ignore[assignment,method-assign]
        assert run(_pr(), client) == 0
        assert run(_pr(), client) == 0
        assert client.transitioned == []

    @pytest.mark.parametrize("status", ["Waiting", "To Do", "Ready for AI agent", "Won't do"])
    def test_unexpected_story_status_is_a_hard_error(
        self, run: Any, capsys: pytest.CaptureFixture[str], status: str
    ) -> None:
        client = FakeClient(status)
        client.get_transitions = None  # type: ignore[assignment,method-assign]
        assert run(_pr(), client) == 1
        assert f"::error::RWY-38 cannot close from {status}" in capsys.readouterr().out
        assert client.transitioned == []

    def test_epic_closes_from_any_non_terminal_status(self, run: Any) -> None:
        client = FakeClient("In Progress")
        assert run(_pr("fb/dev-pipeline"), client) == 0
        assert client.transitioned == [("RWY-4", "41")]

    @pytest.mark.parametrize("status", ["Done", "Won't do"])
    def test_terminal_epic_is_skipped(self, run: Any, status: str) -> None:
        client = FakeClient(status)
        assert run(_pr("fb/dev-pipeline"), client) == 0
        assert client.transitioned == []

    def test_transition_is_chosen_by_destination_not_id(self, run: Any) -> None:
        client = FakeClient("In Review", [{"id": "777", "name": "Ship", "to": {"name": "Done"}}])
        assert run(_pr(), client) == 0
        assert client.transitioned == [("RWY-38", "777")]

    def test_missing_done_transition_is_a_hard_error(
        self, run: Any, capsys: pytest.CaptureFixture[str]
    ) -> None:
        client = FakeClient("In Review", [{"id": "3", "name": "Block", "to": {"name": "Blocked"}}])
        assert run(_pr(), client) == 1
        out = capsys.readouterr().out
        assert "RWY-38" in out and "Block → Blocked" in out
        assert "::error::RWY-38 has no transition to Done from In Review; available:" in out
        assert client.transitioned == []

    def test_no_offered_transitions_is_a_hard_error(
        self, run: Any, capsys: pytest.CaptureFixture[str]
    ) -> None:
        client = FakeClient("Blocked", [])
        assert run(_pr(), client) == 1
        assert (
            "::error::RWY-38 has no transition to Done from Blocked; available: none"
            in capsys.readouterr().out
        )
        assert client.transitioned == []

    @pytest.mark.parametrize(
        "pr",
        [
            _pr("chore/x", title="chore: smoke"),
            _pr(merged=False),
            _pr(login="octocat"),
            _pr(base="develop"),
        ],
    )
    def test_none_decision_never_builds_a_client(self, run: Any, pr: dict[str, Any]) -> None:
        assert run(pr, None) == 0

    def test_out_of_order_merges_close_each_their_own_key(self, run: Any) -> None:
        client = FakeClient("In Review")
        run(_pr("RWY-40/second"), client)
        run(_pr("RWY-39/first"), client)
        assert client.transitioned == [("RWY-40", "41"), ("RWY-39", "41")]

    def test_absent_identities_warn_naming_the_binding(
        self, run: Any, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        bare = tmp_path / "bare.yml"
        bare.write_text(yaml.safe_dump({"playbook_bindings": {"PROJECT_KEY": "RWY"}}))
        client = FakeClient("In Review")
        assert run(_pr(), client, bare) == 0
        out = capsys.readouterr().out
        assert "AGENT_COMMIT_IDENTITIES" in out and "author_not_an_agent" in out
        assert client.transitioned == []


# ---------------------------------------------------------------------------
# Reusable workflow and Flywheel's own caller
# ---------------------------------------------------------------------------


def _workflow(path: Path) -> dict[Any, Any]:
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


class TestReusableWorkflow:
    def test_is_workflow_call_with_the_contract_inputs_and_secrets(self) -> None:
        call = _workflow(REUSABLE)[True]["workflow_call"]
        assert call["inputs"]["project_key"]["required"] is True
        assert call["inputs"]["stories_dir"]["default"] == "docs/stories"
        assert "jira_base_url" in call["inputs"]
        assert set(call["secrets"]) == {"JIRA_OAUTH_CLIENT_ID", "JIRA_OAUTH_CLIENT_SECRET"}

    def test_runs_the_module_with_the_documented_arguments(self) -> None:
        steps = _workflow(REUSABLE)["jobs"]["close"]["steps"]
        run_step = steps[-1]
        assert (
            'python -m methodology_framework.jira_close_on_merge --event "$GITHUB_EVENT_PATH" '
            '--bindings .flywheel/playbook-bindings.yml --stories-dir "$STORIES_DIR"'
        ) in run_step["run"]
        assert run_step["env"]["STORIES_DIR"] == "${{ inputs.stories_dir }}"
        assert run_step["env"]["JIRA_CLOUD_ID"] == "${{ inputs.jira_cloud_id }}"

    def test_permissions_are_read_only(self) -> None:
        workflow = _workflow(REUSABLE)
        assert workflow["permissions"] == {"contents": "read"}
        assert workflow["jobs"]["close"]["permissions"] == {"contents": "read"}

    def test_flywheel_caller_uses_the_local_reusable_from_head(self) -> None:
        caller = _workflow(CALLER)
        assert caller[True] == {"pull_request": {"types": ["closed"]}}
        job = caller["jobs"]["close"]
        assert job["uses"] == "./.github/workflows/jira-close-on-merge.yml"
        assert job["with"]["project_key"] == "METH"
        assert job["with"]["install_from_local"] is True
        assert job["with"]["jira_cloud_id"] == "${{ vars.JIRA_CLOUD_ID }}"


# ---------------------------------------------------------------------------
# could-not-tell exits 1 (METH-195)
# ---------------------------------------------------------------------------


def _http_error(status: int) -> requests.HTTPError:
    response = requests.Response()
    response.status_code = status
    return requests.HTTPError(f"{status} error", response=response)


class FailingClient(FakeClient):
    def __init__(self, failing: str, error: Exception) -> None:
        super().__init__("In Review")
        self.failing, self.error = failing, error

    def get_issue_status_name(self, key: str) -> str:
        if self.failing == "get_issue_status_name":
            raise self.error
        return super().get_issue_status_name(key)

    def get_transitions(self, key: str) -> list[dict[str, Any]]:
        if self.failing == "get_transitions":
            raise self.error
        return super().get_transitions(key)

    def transition_issue(self, key: str, transition_id: str) -> None:
        if self.failing == "transition_issue":
            raise self.error
        super().transition_issue(key, transition_id)


class TestCouldNotTell:
    @pytest.mark.parametrize(
        "call", ["get_issue_status_name", "get_transitions", "transition_issue"]
    )
    def test_http_failure_names_key_and_call(
        self, run: Any, capsys: pytest.CaptureFixture[str], call: str
    ) -> None:
        assert run(_pr(), FailingClient(call, _http_error(503))) == 1
        assert f"::error::RWY-38: {call} failed: HTTP 503" in capsys.readouterr().out

    @pytest.mark.parametrize(
        "call", ["get_issue_status_name", "get_transitions", "transition_issue"]
    )
    def test_transport_failure_names_key_and_call(
        self, run: Any, capsys: pytest.CaptureFixture[str], call: str
    ) -> None:
        assert run(_pr(), FailingClient(call, requests.ConnectionError("refused"))) == 1
        assert f"::error::RWY-38: {call} failed: refused" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# misbranched story PR — a keyed agent PR on a non-router head is red
# ---------------------------------------------------------------------------


class TestMisbranchedStoryPr:
    def test_keyed_title_on_a_non_router_branch_is_red(
        self, run: Any, capsys: pytest.CaptureFixture[str]
    ) -> None:
        head = "devin/1794485939-retire-post-deploy-approval-docs"
        assert run(_pr(head), None) == 1
        out = capsys.readouterr().out
        assert "::error::RWY-38: merged agent PR" in out
        assert head in out
        assert "RWY-<n>/<slug>" in out

    def test_red_line_is_exactly_one_line_naming_key_number_and_head(
        self, run: Any, capsys: pytest.CaptureFixture[str]
    ) -> None:
        pr = {**_pr("devin/1-x", title="docs: x (RWY-38) and RWY-40"), "number": 780}
        assert run(pr, None) == 1
        assert capsys.readouterr().out.splitlines() == [
            "::error::RWY-38: merged agent PR #780 has head 'devin/1-x', not a router branch "
            "(RWY-<n>/<slug>) — RWY-38 was not closed; close it by hand"
        ]

    def test_project_key_fallback_env_applies(
        self,
        run: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        keyless = tmp_path / "keyless.yml"
        keyless.write_text(
            yaml.safe_dump({"AGENT_COMMIT_IDENTITIES": BINDINGS["AGENT_COMMIT_IDENTITIES"]}),
            encoding="utf-8",
        )
        monkeypatch.setenv("FLYWHEEL_PROJECT_KEY", "RWY")
        assert run(_pr("devin/x"), None, keyless) == 1
        assert "::error::RWY-38: merged agent PR #? has head 'devin/x'" in capsys.readouterr().out

    @pytest.mark.parametrize(
        "pr",
        [
            pytest.param(_pr("chore/x", title="chore: smoke"), id="keyless_title"),
            pytest.param(_pr("devin/x", title="docs: cite METH-1"), id="other_project_key"),
            pytest.param(_pr("devin/x", title="fix: rwy-38"), id="lower_case_key"),
            pytest.param(_pr("devin/x", login="octocat"), id="author_not_an_agent"),
            pytest.param(_pr("devin/x", merged=False), id="unmerged"),
            pytest.param(_pr("devin/x", base="develop"), id="base_not_default_branch"),
        ],
    )
    def test_green_cases_stay_green(
        self, run: Any, capsys: pytest.CaptureFixture[str], pr: dict[str, Any]
    ) -> None:
        assert run(pr, None) == 0
        assert "::error::" not in capsys.readouterr().out
