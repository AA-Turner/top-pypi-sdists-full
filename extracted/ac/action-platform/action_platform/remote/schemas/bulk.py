"""What several apps answered to one action."""

from __future__ import annotations

from action_platform.remote.schemas.base import Open


class BulkItem(Open):
    """`status` is planned, queued, waiting_approval or refused; `error` says why it was refused."""

    app: str
    app_id: str | None = None
    name: str | None = None
    status: str
    job: str | None = None
    approval: str | None = None
    error: str | None = None
    code: int | None = None
    reason: str | None = None


class BulkAnswer(Open):
    """`job` runs every dry run of the call; without `dry_run` each item has its own."""

    action: str
    dry_run: bool
    job: str | None = None
    items: list[BulkItem]
