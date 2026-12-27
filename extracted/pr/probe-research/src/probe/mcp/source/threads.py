"""research-thread reads, as `client.threads` answers them."""

from __future__ import annotations

from typing import Any


class ThreadReadsMixin:
    """Part of ResearchOSSource: its methods run with `self` the ResearchOSSource; compose() folds them into ResearchOSSource."""

    def fetch_threads(self, project: str | None = None, **filters: Any) -> dict[str, Any]:
        """A project's board, or with no `project` every project's: `{columns: [{status, total, next_cursor, threads}]}`."""
        threads = self.client.threads
        return threads.list_all(**filters) if project is None else threads.list_project(project, **filters)

    def fetch_thread(self, ref: str) -> dict[str, Any]:
        """One thread by its id or `PROJECT#12`, with its newest history."""
        return dict(self.client.threads.get(ref).get("thread") or {})

    def fetch_thread_activity(self, thread_id: str, *, cursor: str | None = None) -> dict[str, Any]:
        """A page of its history: `{events, detached_links, earlier_cursor}`."""
        return self.client.threads.list_activity(thread_id, cursor=cursor)
