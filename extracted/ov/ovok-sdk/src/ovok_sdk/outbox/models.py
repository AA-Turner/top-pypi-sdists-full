"""What the outbox keeps, lists and reports."""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from typing import Any, Literal

from ovok_sdk.resources.measurement_entries import is_observation

Resource = dict[str, Any]
BundleEntry = dict[str, Any]

OutboxKind = Literal["measurement", "series", "segment", "delete"]
"""What an item holds: a whole reading, a growing series, one piece of a long recording, or a deletion."""

OutboxState = Literal["pending", "rejected"]
"""Whether an item is still being sent, or the server refused it and it waits for `resend` or `discard`."""

OUTBOX_KINDS: tuple[OutboxKind, ...] = ("measurement", "series", "segment", "delete")


@dataclass(frozen=True, kw_only=True)
class OutboxFailure:
    """Why the last attempt to send an item failed. It never holds a message or a value.

    Attributes:
        name: Error class name.
        code: Error code, when the error had one.
        status: HTTP status, when the failure was a response.
    """

    name: str
    code: str | None = None
    status: int | None = None


@dataclass(frozen=True, kw_only=True)
class OutboxItemSummary:
    """An outbox item without its entries: what the outbox lists and counts.

    Attributes:
        id: Unique ID; a newer version of a series, a segment or a reading written over by its
            identifiers keeps the ID of the one it replaces.
        owner_key: Account that owns the item; only that account's session sends it.
        kind: What the item holds.
        state: Whether the item is still being sent.
        attempts: Attempts that failed for a reason of the item itself.
        next_attempt_at: Earliest time to try again, in epoch milliseconds.
        created_at: When the item entered the outbox, in epoch milliseconds.
        recorded_at: When the reading was taken, in epoch milliseconds; the newest goes first.
        group: Recording the item belongs to, for the pieces of a long recording and the group
            that closes it.
        seq: Position in the group; the group's own item comes after its last segment.
        last_failure: The last failure, when there was one.
    """

    id: str
    owner_key: str
    kind: OutboxKind
    state: OutboxState
    attempts: int
    next_attempt_at: int
    created_at: int
    recorded_at: int
    group: str | None = None
    seq: int | None = None
    last_failure: OutboxFailure | None = None


@dataclass(frozen=True, kw_only=True)
class OutboxItem(OutboxItemSummary):
    """One unit of sending: the Bundle entries that save a reading, a piece of one, or a deletion.

    Items are never changed in place; a new version is stored under the same ID.

    Attributes:
        entries: The Bundle entries to send.
    """

    entries: list[BundleEntry]


@dataclass(frozen=True, kw_only=True)
class OutboxSentItem:
    """An item the outbox has sent and removed.

    Attributes:
        id: The item's ID.
        kind: What the item held.
        recorded_at: When the reading was taken, in epoch milliseconds.
        sent_at: When the server accepted it, in epoch milliseconds.
        group: The recording the item belonged to.
        seq: The position in the recording.
        code: What the reading is: its main Observation's `code`; a deletion has none.
    """

    id: str
    kind: OutboxKind
    recorded_at: int
    sent_at: int
    group: str | None = None
    seq: int | None = None
    code: Resource | None = None


@dataclass(frozen=True, kw_only=True)
class OutboxGroupProgress:
    """How far a long recording has got.

    Attributes:
        id: The recording's ID.
        segments_sent: Segments the server has accepted.
        segments_total: Segments the recording has.
    """

    id: str
    segments_sent: int
    segments_total: int


@dataclass(frozen=True, kw_only=True)
class OutboxSnapshot:
    """What the outbox holds and what it is doing now, for the signed-in account.

    Attributes:
        pending: Items not yet saved and not refused, including those being sent.
        sending: Items in the request being sent now.
        rejected: Items the server refused; they wait for `resend` or `discard`.
        offline: Whether the last request could not reach the server.
        paused_until: When sending resumes after a pause the server asked for, in epoch
            milliseconds.
        oldest_pending_at: When the oldest pending item entered the outbox, in epoch milliseconds.
        last_error: The most recent failure since an item last went through.
        by_kind: Pending items by kind.
        groups: Progress of each long recording that is not yet saved.
        held: Readings kept until `assign` names who was measured; never sent before that.
    """

    pending: int
    sending: int
    rejected: int
    offline: bool
    paused_until: int | None
    oldest_pending_at: int | None
    last_error: OutboxFailure | None
    by_kind: dict[OutboxKind, int]
    groups: list[OutboxGroupProgress]
    held: int


@dataclass(frozen=True, kw_only=True)
class OutboxHeldItem:
    """A reading kept on the device until `assign` names who was measured.

    Attributes:
        id: The item's ID.
        created_at: When the reading entered the outbox, in epoch milliseconds.
        observations: The reading's Observations, naming a placeholder subject.
    """

    id: str
    created_at: int
    observations: list[Resource]


@dataclass(frozen=True, kw_only=True)
class OutboxFlushResult:
    """Counts from one flush.

    Attributes:
        sent: Items the server accepted.
        rejected: Items the server refused.
        pending: Items still waiting.
    """

    sent: int
    rejected: int
    pending: int


@dataclass(frozen=True, kw_only=True)
class OutboxDeleteTarget:
    """The Observations to delete, found by their identifier.

    Attributes:
        system: Identifier system.
        value: Identifier value.
        patient_id: Patient the Observations belong to; defaults to the signed-in profile.
    """

    system: str
    value: str
    patient_id: str | None = None


@dataclass
class FlushReport:
    """What one flush did, with the responses and errors of the items it settled, by item ID.

    Attributes:
        attempted: Items sent in a request.
        sent: Items the server accepted.
        rejected: Items the server refused.
        responses: The response Bundle of each item sent.
        errors: The error of each item refused.
    """

    attempted: int = 0
    sent: int = 0
    rejected: int = 0
    responses: dict[str, Resource] = field(default_factory=dict)
    errors: dict[str, Exception] = field(default_factory=dict)


_SUMMARY_FIELDS = tuple(item.name for item in fields(OutboxItemSummary))


def summary_of(item: OutboxItem) -> OutboxItemSummary:
    """Return an item without its entries.

    Args:
        item: The item.

    Returns:
        Its summary.
    """
    return OutboxItemSummary(**{name: getattr(item, name) for name in _SUMMARY_FIELDS})


def observations_of(item: OutboxItem) -> list[Resource]:
    """Return the Observations an item would save; a deletion has none.

    Args:
        item: The item.

    Returns:
        The Observations, in entry order.
    """
    return [entry["resource"] for entry in item.entries if is_observation(entry.get("resource"))]


def is_due_for(summary: OutboxItemSummary, owner_key: str, now: int) -> bool:
    """Return whether an item is the owner's, pending and due by `now`.

    Args:
        summary: An item or its summary.
        owner_key: The owner.
        now: The current time, in epoch milliseconds.

    Returns:
        Whether it may be sent now.
    """
    return summary.owner_key == owner_key and summary.state == "pending" and summary.next_attempt_at <= now


def newest_first(summary: OutboxItemSummary) -> tuple[int, int, str]:
    """Sort key: newest recorded first, then by position in a recording, then by ID.

    Args:
        summary: An item or its summary.

    Returns:
        The key for `sorted`.
    """
    return (-summary.recorded_at, summary.seq or 0, summary.id)
