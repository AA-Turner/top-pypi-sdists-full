"""Pause and resume GitHub Actions runs from the Agent runs page.

GitHub has no pause for a workflow run. Pausing here cancels the run and keeps a
row in ``ci_paused_runs`` so the page, the CLI and the agent can offer Resume.
Resuming asks GitHub to run again the jobs that failed or were cancelled; jobs
that already passed keep their result. A paused run that should stay stopped is
dismissed, which forgets the row and leaves GitHub's cancelled run as it is.

``CiSource`` stays read-only: every write to GitHub goes through
``GitHubClient`` (``machines/github.py``), the same client that registers
runners. No LLM, deterministic.
"""

from __future__ import annotations

import logging
from typing import Any

from agntspace.agent_runs.ci_source import slim_run
from agntspace.machines.github import GitHubError, check_repo

log = logging.getLogger(__name__)


class CiControlError(Exception):
    """A pause, resume or dismiss that cannot go ahead; ``code`` says why in one word."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class CiControl:
    def __init__(self, github: Any, store: Any, source: Any = None) -> None:
        self._github = github
        self._store = store
        self._source = source

    def _ready(self) -> None:
        if self._store is None:
            raise CiControlError("service_unavailable", "The CI store is not available in this process.")

    def _wake(self) -> None:
        wake = getattr(self._source, "wake", None)
        if callable(wake):
            wake()

    async def paused(self) -> list[dict]:
        if self._store is None:
            return []
        return await self._store.paused_runs()

    async def pause(self, repo: str, run_id: int) -> dict:
        """Cancel a queued or running run on GitHub and remember it so it can be resumed."""
        self._ready()
        repo = check_repo(repo)
        if self._source and hasattr(self._source, "enabled") and not self._source.enabled(repo, "actions"):
            raise CiControlError("github_forbidden", "Enable pause and resume in Settings > Integrations > GitHub.")
        run = await self._github.get_run(repo, run_id)
        if not run:
            raise CiControlError("unknown_run", f"GitHub has no run {run_id} in {repo}.")
        if run.get("status") == "completed":
            raise CiControlError(
                "run_finished", f"Run {run_id} in {repo} has already finished, so there is nothing to pause.",
            )
        try:
            await self._github.cancel_run(repo, run_id)
        except GitHubError as exc:
            if exc.code == "github_conflict":
                raise CiControlError(
                    "run_finished", f"Run {run_id} in {repo} finished before it could be paused.",
                ) from exc
            raise
        row = await self._store.record_pause(repo, slim_run(run))
        self._wake()
        return row

    async def resume(self, repo: str, run_id: int) -> dict:
        """Run again the jobs a paused run did not finish."""
        self._ready()
        repo = check_repo(repo)
        if self._source and hasattr(self._source, "enabled") and not self._source.enabled(repo, "actions"):
            raise CiControlError("github_forbidden", "Enable pause and resume in Settings > Integrations > GitHub.")
        row = await self._store.paused_run(repo, run_id)
        if row is None:
            raise CiControlError(
                "not_paused", f"Run {run_id} in {repo} was not paused from this page, so there is nothing to resume.",
            )
        run = await self._github.get_run(repo, run_id)
        if run and run.get("status") != "completed":
            raise CiControlError(
                "still_stopping", f"GitHub is still stopping run {run_id} in {repo}. Resume it again in a moment.",
            )
        await self._github.rerun_unfinished_jobs(repo, run_id)
        await self._store.forget_pause(repo, run_id)
        self._wake()
        return row

    async def dismiss(self, repo: str, run_id: int) -> dict:
        """Forget a paused run without running it again; GitHub keeps it as cancelled."""
        self._ready()
        repo = check_repo(repo)
        row = await self._store.paused_run(repo, run_id)
        if row is None:
            raise CiControlError("not_paused", f"Run {run_id} in {repo} is not in the paused list.")
        await self._store.forget_pause(repo, run_id)
        return row
