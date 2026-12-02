"""Unit tests for the writeback module.

Covers: mode validation, execute_writeback routing, direct mode behavior,
pull-request mode behavior (with mocked subprocess calls), no-change
short-circuit, and logging output for each mode.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import MagicMock, call, patch

import pytest

import methodology_framework.writeback as wb
from methodology_framework.writeback import (
    COMMIT_MESSAGE,
    PR_BODY,
    PR_TITLE,
    VALID_MODES,
    WRITEBACK_BRANCH,
    WritebackError,
    _execute_direct,
    _execute_pull_request,
    _has_uncommitted_changes,
    execute_writeback,
    validate_writeback_mode,
)

# ---------------------------------------------------------------------------
# Real-git integration helpers
# ---------------------------------------------------------------------------


def _git(args: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True)
    if check and result.returncode != 0:
        raise AssertionError(f"git {args} failed: {result.stderr}")
    return result


def _build_observed_geometry(tmp_path: Path) -> Path:
    """Build the exact geometry from the METH-34 report.

    - bare ``file://`` remote seeded with ``main``
    - ``flywheel/jira-key-writeback`` on the remote with a prior commit touching
      ``docs/stories/`` (a.md gets ``jira_key: OLD-1``)
    - ``origin/main`` advanced past the branch point with a *non-trivial* change
      to the same file (a.md rewritten) so a rebase would conflict
    - the work repo holds an uncommitted ``jira_key`` edit under ``docs/stories/``
      (b.md gets ``jira_key: NEW-2``)

    Returns the path to the work repo.
    """
    remote = tmp_path / "remote.git"
    work = tmp_path / "work"
    _git(["init", "--bare", str(remote)], cwd=tmp_path)
    _git(["clone", str(remote), str(work)], cwd=tmp_path)
    _git(["config", "user.email", "t@t.com"], cwd=work)
    _git(["config", "user.name", "t"], cwd=work)

    stories = work / "docs" / "stories"
    stories.mkdir(parents=True)
    (stories / "a.md").write_text("---\ntitle: A\n---\n# A\n")
    (stories / "b.md").write_text("---\ntitle: B\n---\n# B\n")
    _git(["add", "-A"], cwd=work)
    _git(["commit", "-m", "init"], cwd=work)
    _git(["branch", "-M", "main"], cwd=work)
    _git(["push", "origin", "main"], cwd=work)
    _git(["remote", "set-head", "origin", "main"], cwd=work)

    # Prior writeback commit on the writeback branch.
    _git(["checkout", "-b", WRITEBACK_BRANCH, "main"], cwd=work)
    (stories / "a.md").write_text("---\ntitle: A\njira_key: OLD-1\n---\n# A\n")
    _git(["add", "-A"], cwd=work)
    _git(["commit", "-m", "prior writeback"], cwd=work)
    _git(["push", "origin", WRITEBACK_BRANCH], cwd=work)

    # Advance main past the branch point with a conflicting change to a.md.
    _git(["checkout", "main"], cwd=work)
    (stories / "a.md").write_text("---\ntitle: A\nnewfield: x\n---\n# A CHANGED\n")
    _git(["add", "-A"], cwd=work)
    _git(["commit", "-m", "advance main"], cwd=work)
    _git(["push", "origin", "main"], cwd=work)
    _git(["fetch", "origin"], cwd=work)

    # Uncommitted writeback edit in the work repo.
    (stories / "b.md").write_text("---\ntitle: B\njira_key: NEW-2\n---\n# B\n")
    return work


# ---------------------------------------------------------------------------
# Tests: validate_writeback_mode
# ---------------------------------------------------------------------------


def _set_jira_oauth_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Wire the only supported Jira auth path (OAuth client credentials)."""
    monkeypatch.setenv("JIRA_BASE_URL", "https://test.atlassian.net")
    monkeypatch.setenv("JIRA_CLOUD_ID", "cloud-123")
    monkeypatch.setenv("JIRA_OAUTH_CLIENT_ID", "client-id")
    monkeypatch.setenv("JIRA_OAUTH_CLIENT_SECRET", "client-secret")
    monkeypatch.setattr(
        "methodology_framework.jira_auth._exchange_jira_oauth_client_credentials",
        lambda client_id, client_secret: "fake-access-token",
    )


class TestValidateWritebackMode:
    def test_valid_modes(self) -> None:
        assert validate_writeback_mode("none") == "none"
        assert validate_writeback_mode("direct") == "direct"
        assert validate_writeback_mode("pull-request") == "pull-request"

    def test_invalid_mode_raises(self) -> None:
        with pytest.raises(ValueError, match="Invalid writeback mode 'invalid'"):
            validate_writeback_mode("invalid")

    def test_empty_mode_raises(self) -> None:
        with pytest.raises(ValueError, match="Invalid writeback mode ''"):
            validate_writeback_mode("")

    def test_case_sensitive(self) -> None:
        with pytest.raises(ValueError, match="Invalid writeback mode 'Direct'"):
            validate_writeback_mode("Direct")


# ---------------------------------------------------------------------------
# Tests: execute_writeback routing
# ---------------------------------------------------------------------------


class TestExecuteWritebackRouting:
    @patch("methodology_framework.writeback._has_uncommitted_changes", return_value=False)
    def test_none_mode_skips(
        self, mock_changes: MagicMock, caplog: pytest.LogCaptureFixture
    ) -> None:
        import logging

        with caplog.at_level(logging.INFO):
            result = execute_writeback("none", "docs/stories")
        assert result is False
        assert "skipping git commit/push" in caplog.text.lower()
        mock_changes.assert_not_called()

    @patch("methodology_framework.writeback._has_uncommitted_changes", return_value=False)
    def test_no_changes_skips(
        self, mock_changes: MagicMock, caplog: pytest.LogCaptureFixture
    ) -> None:
        import logging

        with caplog.at_level(logging.INFO):
            result = execute_writeback("direct", "docs/stories")
        assert result is False
        assert "no story files changed" in caplog.text.lower()

    @patch("methodology_framework.writeback._has_uncommitted_changes", return_value=True)
    def test_dry_run_skips(
        self, mock_changes: MagicMock, caplog: pytest.LogCaptureFixture
    ) -> None:
        import logging

        with caplog.at_level(logging.INFO):
            result = execute_writeback("direct", "docs/stories", dry_run=True)
        assert result is False
        assert "dry run" in caplog.text.lower()

    @patch("methodology_framework.writeback._execute_direct", return_value=True)
    @patch("methodology_framework.writeback._has_uncommitted_changes", return_value=True)
    def test_direct_mode_delegates(self, mock_changes: MagicMock, mock_direct: MagicMock) -> None:
        result = execute_writeback("direct", "docs/stories")
        assert result is True
        mock_direct.assert_called_once_with("docs/stories", cwd=None)

    @patch("methodology_framework.writeback._execute_pull_request", return_value=True)
    @patch("methodology_framework.writeback._has_uncommitted_changes", return_value=True)
    def test_pull_request_mode_delegates(
        self, mock_changes: MagicMock, mock_pr: MagicMock
    ) -> None:
        result = execute_writeback("pull-request", "docs/stories")
        assert result is True
        mock_pr.assert_called_once_with("docs/stories", cwd=None)


# ---------------------------------------------------------------------------
# Tests: _has_uncommitted_changes
# ---------------------------------------------------------------------------


class TestHasUncommittedChanges:
    @patch("methodology_framework.writeback._run_git")
    def test_no_changes(self, mock_git: MagicMock) -> None:
        mock_git.return_value = MagicMock(returncode=0)
        assert _has_uncommitted_changes("docs/stories") is False
        assert mock_git.call_args_list == [
            call(["diff", "--quiet", "docs/stories"], cwd=None),
            call(["diff", "--cached", "--quiet", "docs/stories"], cwd=None),
        ]

    @patch("methodology_framework.writeback._run_git")
    def test_staged_only_changes_count(self, mock_git: MagicMock) -> None:
        """A ``git mv``-staged epic-marker rename is invisible to an unstaged diff."""
        mock_git.side_effect = [MagicMock(returncode=0), MagicMock(returncode=1)]
        assert _has_uncommitted_changes("docs/stories") is True

    @patch("methodology_framework.writeback._run_git")
    def test_has_changes(self, mock_git: MagicMock) -> None:
        mock_git.return_value = MagicMock(returncode=1)
        assert _has_uncommitted_changes("docs/stories") is True


# ---------------------------------------------------------------------------
# Tests: _execute_direct
# ---------------------------------------------------------------------------


class TestExecuteDirect:
    @patch("methodology_framework.writeback._run_git")
    def test_success(self, mock_git: MagicMock, caplog: pytest.LogCaptureFixture) -> None:
        import logging

        mock_git.return_value = MagicMock(returncode=0, stderr="", stdout="")
        with caplog.at_level(logging.INFO):
            result = _execute_direct("docs/stories")
        assert result is True
        assert "direct" in caplog.text.lower()

        # Verify git commands were called in order
        calls = mock_git.call_args_list
        assert any("config" in str(c) and "user.name" in str(c) for c in calls)
        assert any("add" in str(c) and "docs/stories" in str(c) for c in calls)
        assert any("commit" in str(c) for c in calls)
        assert any("push" in str(c) for c in calls)

    def test_epic_marker_rename_is_committed_as_a_rename(self, tmp_path: Path) -> None:
        """METH-69 — direct mode carries the git-mv'd marker rename into its commit."""
        work = _build_observed_geometry(tmp_path)
        stories = work / "docs" / "stories"
        (stories / "billing").mkdir(parents=True)
        (stories / "billing" / "epic.md").write_text(
            "---\ntitle: Billing\nstatus: open\njira_key: null\n---\n# Billing\n"
        )
        _git(["add", "-A"], cwd=work)
        _git(["commit", "-m", "add epic"], cwd=work)
        _git(["push", "origin", "main"], cwd=work)
        _git(["branch", "--set-upstream-to=origin/main", "main"], cwd=work)
        base = _git(["rev-parse", "HEAD"], cwd=work).stdout.strip()
        _git(["mv", "docs/stories/billing/epic.md", "docs/stories/billing/METH-200.md"], cwd=work)

        assert execute_writeback("direct", "docs/stories", cwd=work) is True

        status = _git(["diff", "--name-status", "-M", base, "HEAD"], cwd=work).stdout
        assert status.startswith("R")
        assert "docs/stories/billing/epic.md" in status
        assert "docs/stories/billing/METH-200.md" in status

    @patch("methodology_framework.writeback._run_git")
    def test_push_failure_raises(self, mock_git: MagicMock) -> None:
        def side_effect(args: list[str], cwd: Path | None = None) -> MagicMock:
            result = MagicMock()
            if args[0] == "push":
                result.returncode = 1
                result.stderr = "push rejected"
            else:
                result.returncode = 0
                result.stderr = ""
                result.stdout = ""
            return result

        mock_git.side_effect = side_effect
        with pytest.raises(WritebackError, match="git push failed: push rejected"):
            _execute_direct("docs/stories")


# ---------------------------------------------------------------------------
# Tests: _execute_pull_request
# ---------------------------------------------------------------------------


class TestReproduction:
    """Pin the pre-fix root cause against a real repo (AC: reproduction first).

    Runs the *old* stash/rebase/stash-pop choreography by hand to demonstrate
    that, in the observed geometry, the rebase halts on a conflict (leaving
    ``.git/rebase-merge`` and a conflicted index) and the subsequent stash pop
    fails — losing the writeback. This documents the defect the fix removes.
    """

    def test_pre_fix_stash_across_rebase_loses_writeback(self, tmp_path: Path) -> None:
        work = _build_observed_geometry(tmp_path)

        # Old sequence: stash the story edit, checkout writeback, rebase onto
        # advanced main, then try to pop the stash.
        _git(["stash", "push", "--", "docs/stories"], cwd=work)
        _git(["fetch", "origin", WRITEBACK_BRANCH], cwd=work)
        _git(["checkout", WRITEBACK_BRANCH], cwd=work)
        rebase = _git(["rebase", "origin/main"], cwd=work, check=False)
        pop = _git(["stash", "pop"], cwd=work, check=False)

        # Root cause: the rebase halts (conflict), leaving rebase state behind,
        # and the stash pop cannot complete against the conflicted index.
        assert rebase.returncode != 0
        assert (work / ".git" / "rebase-merge").exists()
        assert pop.returncode != 0
        # The NEW-2 writeback never landed on the working tree.
        assert "jira_key: NEW-2" not in (work / "docs" / "stories" / "b.md").read_text()


class TestExecutePullRequestIntegration:
    """Real-git integration tests for the fixed worktree choreography."""

    def test_lands_in_observed_geometry_with_invariants(self, tmp_path: Path) -> None:
        work = _build_observed_geometry(tmp_path)
        original_branch = _git(["rev-parse", "--abbrev-ref", "HEAD"], cwd=work).stdout.strip()

        with patch.object(wb, "_create_writeback_pr", return_value=None):
            result = _execute_pull_request("docs/stories", cwd=work)

        assert result is True

        # Post-fix invariants on the main working tree.
        assert _git(["rev-parse", "--abbrev-ref", "HEAD"], cwd=work).stdout.strip() == (
            original_branch
        )
        assert _git(["status", "--porcelain"], cwd=work).stdout.strip() == ""
        assert _git(["stash", "list"], cwd=work).stdout.strip() == ""
        assert not (work / ".git" / "rebase-merge").exists()
        assert not (work / ".git" / "rebase-apply").exists()

        # The writeback commit landed on the remote writeback branch, containing
        # exactly the docs/stories change (b.md), rebuilt on top of advanced main.
        _git(["fetch", "origin", WRITEBACK_BRANCH], cwd=work)
        changed = _git(
            ["diff", "--name-only", "origin/main", f"origin/{WRITEBACK_BRANCH}"], cwd=work
        ).stdout.strip()
        assert changed == "docs/stories/b.md"
        b_on_wb = _git(["show", f"origin/{WRITEBACK_BRANCH}:docs/stories/b.md"], cwd=work).stdout
        assert "jira_key: NEW-2" in b_on_wb
        # a.md on the writeback branch reflects the latest main, not the stale
        # OLD-1 prior-writeback content.
        a_on_wb = _git(["show", f"origin/{WRITEBACK_BRANCH}:docs/stories/a.md"], cwd=work).stdout
        assert "A CHANGED" in a_on_wb
        assert "OLD-1" not in a_on_wb

    def test_epic_marker_rename_lands_as_a_rename(self, tmp_path: Path) -> None:
        """METH-69 — a git-mv'd epic marker reaches the writeback branch as a rename."""
        work = _build_observed_geometry(tmp_path)
        stories = work / "docs" / "stories"
        # Commit an epic.md on main, then rename it the way sync_epics does.
        (stories / "billing").mkdir(parents=True)
        (stories / "billing" / "epic.md").write_text(
            "---\ntitle: Billing\nstatus: open\njira_key: null\n---\n# Billing\n"
        )
        _git(["add", "-A"], cwd=work)
        _git(["commit", "-m", "add epic"], cwd=work)
        _git(["push", "origin", "main"], cwd=work)
        (stories / "billing" / "epic.md").write_text(
            "---\ntitle: Billing\nstatus: open\njira_key: METH-200\n---\n# Billing\n"
        )
        _git(["mv", "docs/stories/billing/epic.md", "docs/stories/billing/METH-200.md"], cwd=work)

        with patch.object(wb, "_create_writeback_pr", return_value=None):
            result = _execute_pull_request("docs/stories", cwd=work)

        assert result is True
        _git(["fetch", "origin", WRITEBACK_BRANCH], cwd=work)
        status = _git(
            ["diff", "--name-status", "-M", "origin/main", f"origin/{WRITEBACK_BRANCH}"],
            cwd=work,
        ).stdout
        assert "docs/stories/billing/epic.md" in status
        assert "docs/stories/billing/METH-200.md" in status
        # The old marker is gone on the writeback branch — two markers in one
        # epic directory is a fail-loud condition for discovery.
        show = _git(
            ["show", f"origin/{WRITEBACK_BRANCH}:docs/stories/billing/epic.md"],
            cwd=work,
            check=False,
        )
        assert show.returncode != 0

    def test_creates_new_pr_when_none_exists(self, tmp_path: Path) -> None:
        work = _build_observed_geometry(tmp_path)
        with patch.object(wb, "_create_writeback_pr") as mock_create:
            result = _execute_pull_request("docs/stories", cwd=work)
        assert result is True
        mock_create.assert_called_once()

    def test_detached_head_runner(self, tmp_path: Path) -> None:
        """actions/checkout can leave a detached HEAD; writeback must still land."""
        work = _build_observed_geometry(tmp_path)
        head_sha = _git(["rev-parse", "HEAD"], cwd=work).stdout.strip()
        _git(["checkout", head_sha], cwd=work)  # detach
        assert _git(["rev-parse", "--abbrev-ref", "HEAD"], cwd=work).stdout.strip() == "HEAD"

        with patch.object(wb, "_create_writeback_pr", return_value=None):
            result = _execute_pull_request("docs/stories", cwd=work)

        assert result is True
        assert _git(["status", "--porcelain"], cwd=work).stdout.strip() == ""
        assert _git(["stash", "list"], cwd=work).stdout.strip() == ""

    def test_already_up_to_date_is_benign_noop(self, tmp_path: Path) -> None:
        """If the default branch already contains the change, no commit is made."""
        work = _build_observed_geometry(tmp_path)
        # Land the change on main so the writeback would be a no-op.
        stories = work / "docs" / "stories"
        _git(["add", "-A"], cwd=work)
        _git(["commit", "-m", "land b on main"], cwd=work)
        _git(["push", "origin", "main"], cwd=work)
        _git(["fetch", "origin"], cwd=work)
        # Re-dirty with the identical content (already on main).
        (stories / "b.md").write_text("---\ntitle: B\njira_key: NEW-2\n---\n# B\n")

        with patch.object(wb, "_create_writeback_pr") as mock_create:
            result = _execute_pull_request("docs/stories", cwd=work)

        assert result is False
        mock_create.assert_not_called()

    def test_push_failure_raises_writeback_error(self, tmp_path: Path) -> None:
        work = _build_observed_geometry(tmp_path)
        # Make the remote unwritable by pointing origin at a bogus URL after fetch
        # is done — simplest: patch _run_git_checked to fail on push.
        real = wb._run_git_checked

        def failing(args: list[str], cwd: Path | None = None) -> object:
            if args and args[0] == "push":
                raise WritebackError("git push failed: remote rejected")
            return real(args, cwd=cwd)

        with (
            patch.object(wb, "_create_writeback_pr", return_value=None),
            patch.object(wb, "_run_git_checked", side_effect=failing),
        ):
            with pytest.raises(WritebackError, match="git push failed"):
                _execute_pull_request("docs/stories", cwd=work)


class TestCreateWritebackPr:
    """gh pr create / reuse behavior — unchanged from prior versions."""

    @patch("subprocess.run")
    @patch("methodology_framework.writeback._existing_writeback_pr", return_value=None)
    def test_creates_new_pr(
        self,
        mock_existing: MagicMock,
        mock_subprocess: MagicMock,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        import logging

        mock_subprocess.return_value = MagicMock(
            returncode=0, stdout="https://github.com/org/repo/pull/1", stderr=""
        )
        with caplog.at_level(logging.INFO):
            wb._create_writeback_pr("main")
        # An idempotent `gh label create writeback --force`, then one labelled `gh pr create`.
        calls = [c.args[0] for c in mock_subprocess.call_args_list]
        assert len(calls) == 2
        assert calls[0][:4] == ["gh", "label", "create", "writeback"]
        assert "--force" in calls[0]
        assert calls[1][:3] == ["gh", "pr", "create"]
        label_at = calls[1].index("--label")
        assert calls[1][label_at + 1] == "writeback"
        assert "writeback pr created" in caplog.text.lower()

    @patch("subprocess.run")
    @patch(
        "methodology_framework.writeback._existing_writeback_pr",
        return_value="https://github.com/org/repo/pull/5",
    )
    def test_reuses_existing_pr(
        self,
        mock_existing: MagicMock,
        mock_subprocess: MagicMock,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        import logging

        mock_subprocess.return_value = MagicMock(returncode=0, stdout="", stderr="")
        with caplog.at_level(logging.INFO):
            wb._create_writeback_pr("main")
        assert "existing writeback pr found" in caplog.text.lower()
        # No `gh pr create` on the reuse path; the open PR gains the label if missing.
        calls = [c.args[0] for c in mock_subprocess.call_args_list]
        assert calls[0][:4] == ["gh", "label", "create", "writeback"]
        assert calls[1] == [
            "gh",
            "pr",
            "edit",
            "https://github.com/org/repo/pull/5",
            "--add-label",
            "writeback",
        ]
        assert len(calls) == 2

    @patch("subprocess.run")
    @patch("methodology_framework.writeback._existing_writeback_pr", return_value=None)
    def test_create_failure_raises(
        self, mock_existing: MagicMock, mock_subprocess: MagicMock
    ) -> None:
        mock_subprocess.return_value = MagicMock(returncode=1, stdout="", stderr="gh boom")
        with pytest.raises(WritebackError, match="gh pr create failed: gh boom"):
            wb._create_writeback_pr("main")


class TestNoAutoMerge:
    """PR-mode writeback never merges or arms auto-merge; writeback-merge lands the PR."""

    def test_request_auto_merge_is_gone(self) -> None:
        assert not hasattr(wb, "_request_auto_merge")

    @pytest.mark.parametrize("existing", [None, "https://github.com/org/repo/pull/9"])
    def test_gh_pr_merge_is_never_invoked(self, existing: str | None) -> None:
        with (
            patch("methodology_framework.writeback._existing_writeback_pr", return_value=existing),
            patch("subprocess.run") as mock_subprocess,
        ):
            mock_subprocess.return_value = MagicMock(
                returncode=0, stdout="https://github.com/org/repo/pull/9", stderr=""
            )
            wb._create_writeback_pr("main")
        for invoked in mock_subprocess.call_args_list:
            assert invoked.args[0][:3] != ["gh", "pr", "merge"]
            assert "--auto" not in invoked.args[0]

    @patch("subprocess.run")
    @patch("methodology_framework.writeback._existing_writeback_pr", return_value=None)
    def test_label_create_failure_does_not_fail_writeback(
        self,
        mock_existing: MagicMock,
        mock_subprocess: MagicMock,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        import logging

        def _run(cmd: list[str], **kwargs: object) -> MagicMock:
            if cmd[:3] == ["gh", "label", "create"]:
                return MagicMock(returncode=1, stdout="", stderr="permission denied")
            return MagicMock(returncode=0, stdout="https://github.com/org/repo/pull/9", stderr="")

        mock_subprocess.side_effect = _run
        with caplog.at_level(logging.WARNING):
            wb._create_writeback_pr("main")  # must not raise
        assert "could not ensure the 'writeback' label" in caplog.text.lower()


# ---------------------------------------------------------------------------
# Tests: mode constants
# ---------------------------------------------------------------------------


class TestConstants:
    def test_valid_modes_tuple(self) -> None:
        assert VALID_MODES == ("none", "direct", "pull-request")

    def test_writeback_branch_is_deterministic(self) -> None:
        assert WRITEBACK_BRANCH == "flywheel/jira-key-writeback"

    def test_commit_message(self) -> None:
        # Direct mode pushes straight to the default branch: [skip ci] avoids
        # the redundant self-triggered sync run.
        assert "[skip ci]" in COMMIT_MESSAGE

    def test_direct_push_commit_messages_all_skip_ci(self) -> None:
        # METH-81: the direct-mode push now authenticates as the loop's GitHub
        # App, and app-token pushes DO trigger push workflows (GITHUB_TOKEN
        # pushes do not). [skip ci] stops being a nicety and becomes the loop's
        # only self-trigger guard, so every message that lands on the default
        # branch must carry it.
        assert "[skip ci]" in COMMIT_MESSAGE
        assert "[skip ci]" in wb.SQUASH_MERGE_SUBJECT

    def test_pr_mode_commit_message_never_skips_ci(self) -> None:
        # [skip ci] on a PR head commit suppresses workflow creation entirely,
        # so required checks never report and branch protection blocks the
        # merge — the reason RepoFactory's writeback PRs could not auto-merge
        # (2026-07-30). Job-level skips satisfy required checks; absent ones
        # do not.
        assert "[skip ci]" not in wb.COMMIT_MESSAGE_PR

    def test_squash_merge_subject_skips_ci_on_main(self) -> None:
        # The [skip ci] moves to the squash-merge commit so the default branch
        # stays quiet after the writeback lands.
        assert "[skip ci]" in wb.SQUASH_MERGE_SUBJECT

    def test_pr_title(self) -> None:
        assert "jira_key" in PR_TITLE

    def test_pr_body_mentions_permissions(self) -> None:
        assert "frontmatter" in PR_BODY


# ---------------------------------------------------------------------------
# Tests: CLI integration (--writeback-mode arg)
# ---------------------------------------------------------------------------


class TestCLIIntegration:
    _DUMMY_STORY = (
        "---\n"
        "title: Dummy\n"
        "type: task\n"
        "labels: [test]\n"
        "requirements: [REQ-1]\n"
        "depends_on: []\n"
        "parent: null\n"
        "tasks: []\n"
        "estimate: 1h\n"
        "jira_key: TEST-1\n"
        "---\n\n"
        "# Dummy\n"
    )

    @patch("methodology_framework.sync_stories_to_jira.execute_writeback")
    @patch(
        "methodology_framework.sync_stories_to_jira._resolve_repo_url",
        return_value="https://github.com/org/repo",
    )
    def test_writeback_mode_from_cli(
        self,
        mock_repo_url: MagicMock,
        mock_execute: MagicMock,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """Verify --writeback-mode CLI arg reaches execute_writeback."""
        from methodology_framework.sync_stories_to_jira import main

        stories_dir = tmp_path / "docs" / "stories"
        stories_dir.mkdir(parents=True)
        (stories_dir / "dummy.md").write_text(self._DUMMY_STORY)

        _set_jira_oauth_env(monkeypatch)
        monkeypatch.chdir(tmp_path)

        result = main(
            [
                "--project-key",
                "TEST",
                "--all",
                "--dry-run",
                "--writeback-mode",
                "pull-request",
                "--stories-dir",
                "docs/stories",
            ]
        )

        assert result == 0
        mock_execute.assert_called_once()
        call_kwargs = mock_execute.call_args
        assert call_kwargs[1]["mode"] == "pull-request" or call_kwargs[0][0] == "pull-request"

    @patch("methodology_framework.sync_stories_to_jira.execute_writeback")
    @patch(
        "methodology_framework.sync_stories_to_jira._resolve_repo_url",
        return_value="https://github.com/org/repo",
    )
    def test_writeback_mode_from_env(
        self,
        mock_repo_url: MagicMock,
        mock_execute: MagicMock,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """Verify WRITEBACK_MODE env var is used as fallback."""
        from methodology_framework.sync_stories_to_jira import main

        stories_dir = tmp_path / "docs" / "stories"
        stories_dir.mkdir(parents=True)
        (stories_dir / "dummy.md").write_text(self._DUMMY_STORY)

        _set_jira_oauth_env(monkeypatch)
        monkeypatch.setenv("WRITEBACK_MODE", "none")
        monkeypatch.chdir(tmp_path)

        result = main(
            [
                "--project-key",
                "TEST",
                "--all",
                "--dry-run",
                "--stories-dir",
                "docs/stories",
            ]
        )

        assert result == 0
        mock_execute.assert_called_once()
        call_kwargs = mock_execute.call_args
        assert call_kwargs[1]["mode"] == "none" or call_kwargs[0][0] == "none"

    @patch("methodology_framework.sync_stories_to_jira.execute_writeback")
    @patch(
        "methodology_framework.sync_stories_to_jira._resolve_repo_url",
        return_value="https://github.com/org/repo",
    )
    def test_writeback_error_makes_main_return_1(
        self,
        mock_repo_url: MagicMock,
        mock_execute: MagicMock,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """A WritebackError from execute_writeback must fail the job loudly (exit 1)."""
        import logging

        from methodology_framework.sync_stories_to_jira import main

        mock_execute.side_effect = WritebackError("git push failed: remote rejected")

        stories_dir = tmp_path / "docs" / "stories"
        stories_dir.mkdir(parents=True)
        (stories_dir / "dummy.md").write_text(self._DUMMY_STORY)

        _set_jira_oauth_env(monkeypatch)
        monkeypatch.chdir(tmp_path)

        with caplog.at_level(logging.ERROR):
            result = main(
                [
                    "--project-key",
                    "TEST",
                    "--all",
                    "--dry-run",
                    "--writeback-mode",
                    "pull-request",
                    "--stories-dir",
                    "docs/stories",
                ]
            )

        assert result == 1
        mock_execute.assert_called_once()
        assert "writeback failed" in caplog.text.lower()

    def test_invalid_writeback_mode_returns_error(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Verify invalid --writeback-mode returns error code."""
        from methodology_framework.sync_stories_to_jira import main

        stories_dir = tmp_path / "docs" / "stories"
        stories_dir.mkdir(parents=True)

        _set_jira_oauth_env(monkeypatch)
        monkeypatch.chdir(tmp_path)

        result = main(
            [
                "--project-key",
                "TEST",
                "--all",
                "--dry-run",
                "--writeback-mode",
                "invalid",
                "--stories-dir",
                "docs/stories",
            ]
        )

        assert result == 1
