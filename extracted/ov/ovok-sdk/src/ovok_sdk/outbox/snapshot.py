"""Counts what the outbox holds for one account."""

from __future__ import annotations

from ovok_sdk.outbox.models import (
    OUTBOX_KINDS,
    OutboxGroupProgress,
    OutboxItemSummary,
    OutboxSnapshot,
)
from ovok_sdk.outbox.runner_state import RunnerView


def build_snapshot(stored: list[OutboxItemSummary], view: RunnerView, held: int) -> OutboxSnapshot:
    """Return the snapshot of an account's items and what the runner is doing.

    Args:
        stored: Every item of the account.
        view: What the runner is doing.
        held: How many readings the account holds.

    Returns:
        The snapshot.
    """
    pending = [item for item in stored if item.state == "pending"]
    return OutboxSnapshot(
        pending=len(pending),
        sending=view.sending,
        rejected=len(stored) - len(pending),
        offline=view.offline,
        paused_until=view.paused_until,
        oldest_pending_at=min((item.created_at for item in pending), default=None),
        last_error=view.last_error,
        by_kind={kind: sum(1 for item in pending if item.kind == kind) for kind in OUTBOX_KINDS},
        groups=_group_progress(stored),
        held=held,
    )


def _group_progress(stored: list[OutboxItemSummary]) -> list[OutboxGroupProgress]:
    by_group: dict[str, list[OutboxItemSummary]] = {}
    for item in stored:
        if item.group is not None:
            by_group.setdefault(item.group, []).append(item)
    return [_progress_of(group, items) for group, items in by_group.items()]


def _progress_of(group: str, items: list[OutboxItemSummary]) -> OutboxGroupProgress:
    segments = [item for item in items if item.kind == "segment"]
    last_seq = max((item.seq or 0 for item in segments), default=-1)
    total = next(
        (item.seq for item in items if item.kind != "segment" and item.seq is not None),
        last_seq + 1,
    )
    return OutboxGroupProgress(id=group, segments_sent=total - len(segments), segments_total=total)
