"""StatusField, WrittenStatus, QueueStatus: status.json's keys, defined once (writer: `journal/status_file.py`).
Older releases write the file too, so any key can be missing: read with `.get(...)`. Kept out of `journal/`,
whose front door loads every piece, so `maybe_spawn`'s module can import it at no cost."""

from __future__ import annotations

from typing import TypedDict

from probe.foundation.compat.compat import StrEnum


class StatusField(StrEnum):
    """A key of status.json (`_write_status_locked`) or of what `Journal.read_status` folds in.
    Equal to its on-disk spelling (`StatusField.PENDING == "pending"`), so the file is unchanged."""

    # Written by `_write_status_locked`.
    SCHEMA = "schema"
    UPDATED_AT = "updated_at"
    PENDING = "pending"
    PENDING_BYTES = "pending_bytes"
    FAILED = "failed"
    FAILED_RUNS = "failed_runs"
    OLDEST_PENDING = "oldest_pending"
    OLDEST_AWAITED = "oldest_awaited"
    PAUSED = "paused"
    AUTH_BLOCKED_SINCE = "auth_blocked_since"
    REFUSED_FINGERPRINTS = "refused_fingerprints"
    SCOPE_REFUSED_FINGERPRINTS = "scope_refused_fingerprints"
    REFUSED_KEY_VARIABLES = "refused_key_variables"
    HELD = "held"
    CLOSE_HELD = "close_held"
    SCOPE_HELD = "scope_held"
    HELD_AT = "held_at"
    LAST_ERROR = "last_error"
    UNSTAGED_LOW_DISK = "unstaged_low_disk"
    TORN = "torn"
    REPLACED = "replaced"
    REPEATED_CLOSES = "repeated_closes"
    DISCARDED = "discarded"
    DISCARDED_AT = "discarded_at"
    GENERATION = "generation"
    # Added by `read_status`, never on disk.
    BLOCKED_OLDEST_PENDING = "blocked_oldest_pending"
    BLOCKED_REASON = "blocked_reason"
    WAITING = "waiting"
    PAUSED_UNTIL = "paused_until"
    DELIVERY_PENDING = "delivery_pending"
    DELIVERY_FAILED = "delivery_failed"
    DELIVERY_PENDING_BYTES = "delivery_pending_bytes"
    DELIVERY_PAUSED = "delivery_paused"
    DELIVERY_LAST_ERROR = "delivery_last_error"
    LOGGED_ROWS = "logged_rows"
    UNREADABLE_ROW_FILES = "unreadable_row_files"


class FailedRuns(TypedDict):
    """The runs of the failed writes (`journal/failures/failed_runs.py`)."""

    #: A hash of the failed files' names: unchanged, none of them is read again. "": count again.
    names: str
    #: Up to 3 runs, as the writes name them.
    runs: list[str]
    #: How many more runs; None when several queues' counts may overlap (a folded status only).
    more: int | None
    #: Failed writes that name no run, or whose file cannot be read.
    unnamed: int


class WrittenStatus(TypedDict, total=False):
    """status.json as `_write_status_locked` writes it (an older release's file may lack any key)."""

    schema: str
    updated_at: str
    pending: int
    pending_bytes: int
    #: Dead letters in `failed/`.
    failed: int
    #: Whose they are; absent with none, or when an older release wrote the file.
    failed_runs: FailedRuns
    #: The oldest queued write's `enqueued_at`. What alerts reads this one.
    oldest_pending: str | None
    #: The same without after-finish log copies (`is_after_finish`), for what tells a person or an agent the queue is
    #: stalled. Written only when it differs: read it with `get_oldest_awaited`.
    oldest_awaited: str | None
    paused: bool
    #: A release stamping no credential: the queue-wide 401/403 stamp.
    auth_blocked_since: str | None
    #: Credential fingerprint -> when the API last refused it (#2041).
    refused_fingerprints: dict[str, str]
    #: Subset of `refused_fingerprints` whose refusal was a scope/project 403, not a dead credential.
    scope_refused_fingerprints: dict[str, str]
    #: Credential fingerprint of `refused_fingerprints` -> the variables that send what it holds; [] when a sign-in may.
    refused_key_variables: dict[str, list[str]]
    held: int
    #: Of `held`, closes waiting on their run's writes in another queue.
    close_held: int
    #: Of `held`, writes waiting on a scope/project 403 rather than a dead or missing credential.
    scope_held: int
    held_at: str | None
    last_error: str | None
    unstaged_low_disk: int
    torn: int
    #: Older versions of a big file skipped for a newer one (newest wins, D1): a tally, like `torn`.
    replaced: int
    #: Past attempts' closes skipped as repeats of their run's end (T3): a tally, like `replaced`.
    repeated_closes: int
    #: Writes the drains set aside to `discarded/` (refused for good) since a day before `discarded_at`, the last
    #: one; read back as 0 once that day is over (`count_recent_discards`, B-7).
    discarded: int
    discarded_at: str | None
    #: New on every write of this file: a drain that recounted outside the append lock publishes its count only
    #: when nothing wrote since (T20).
    generation: str


class QueueStatus(WrittenStatus, total=False):
    """What `Journal.read_status` returns: the file, folded with its delivery and credential queues."""

    blocked_oldest_pending: str | None
    #: "auth_blocked", "credential_refused" or "held" (`_blocked_marker`).
    blocked_reason: str | None
    #: Uploads in `waiting/`, from a listing.
    waiting: int
    paused_until: str | None
    delivery_pending: int
    delivery_failed: int
    delivery_pending_bytes: int
    delivery_paused: bool
    delivery_last_error: str | None
    #: Rows of `log()` not in `ops/` yet (`journal/row_log`), read from their files; only when there are some.
    logged_rows: int
    #: Row files this release cannot read (a newer one wrote them); only when there are some.
    unreadable_row_files: int


def has_work_to_send(status: QueueStatus) -> bool:
    """Whether a drain has something to do: a queued write, an upload waiting for its scan, a logged row."""
    return any(int(status.get(field) or 0) for field in (StatusField.PENDING, StatusField.WAITING, StatusField.LOGGED_ROWS))


def get_oldest_awaited(status: WrittenStatus) -> str | None:
    """`oldest_awaited`, or `oldest_pending` for a file without it: no copy is queued, or an older release wrote it."""
    return status.get(StatusField.OLDEST_AWAITED, status.get(StatusField.OLDEST_PENDING))
