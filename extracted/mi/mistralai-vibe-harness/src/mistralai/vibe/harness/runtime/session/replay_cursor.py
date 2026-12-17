"""Host-agnostic Session event replay cursor: dedupe, gap checks, expiry, and state reduction."""

import hashlib
from collections import OrderedDict
from dataclasses import dataclass
from typing import Literal

from ...app_server.session.models.events import ClientEvent
from ...app_server.session.models.state import SessionState
from ...app_server.session.state_reducer import reduce_session_event

# Bounded window of recent event numbers kept for crash-retry dedupe and conflicting-row
# detection: 256 spans more than an entire durable Turn's committed events while keeping
# per-cursor memory O(1) on long Sessions.
_RECENT_ENTRY_CAP = 256

type ReplayEofVerdict = Literal["caught_up", "terminated", "owed"]


class ReplayCursorError(ValueError):
    """Raised when an event stream cursor is malformed or beyond the known Session tip."""

    def __init__(self, cursor: str, session_id: str, message: str | None = None) -> None:
        self.cursor = cursor
        self.session_id = session_id
        super().__init__(message or f"Unknown event cursor {cursor!r} for Session {session_id!r}")


class ReplayCursorExpiredError(ReplayCursorError):
    """Raised when an event stream cursor points before durable events that cannot be replayed."""

    def __init__(self, cursor: str, session_id: str, message: str | None = None) -> None:
        super().__init__(
            cursor,
            session_id,
            message
            or (
                f"Event cursor {cursor!r} for Session {session_id!r} is older than the "
                "replayable durable history; read the Session snapshot and resume from "
                "last_event_id"
            ),
        )


class ReplayConflictError(ValueError):
    """Raised when a durable event log contains conflicting or malformed entries."""


@dataclass(frozen=True, slots=True)
class ReplayFence:
    """Committed Session tip metadata bounding replay and live-tail reads."""

    event_count: int
    last_durable_event_number: int | None
    terminated: bool
    accepted_batch_ids: frozenset[str] | None = None
    event_log_gap_through: int = 0


def entry_fingerprint(raw: bytes) -> bytes:
    """Compute a fixed-size digest of a serialized log entry for bounded conflict detection."""
    return hashlib.blake2b(raw, digest_size=16).digest()


class SessionEventReplayCursor:
    """Host-agnostic protocol state machine for replaying and tailing committed Session events.

    Owns cursor validation, crash-retry deduplication, conflicting-row detection, durable gap
    detection via ``previous_event_number`` (with legacy fallback for logs without it), and
    active-turn / session-termination tracking derived from ``reduce_session_event``.
    """

    def __init__(
        self,
        session_id: str,
        *,
        after_event_number: int = 0,
        after_event_id: str = "",
        known_tip_event_number: int | None = None,
        required_batch_ids: frozenset[str] | None = None,
        expected_created_at: int | None = None,
    ) -> None:
        if after_event_number < 0:
            raise ReplayCursorError(after_event_id or str(after_event_number), session_id)
        self._session_id = session_id
        self._after_event_id = after_event_id or None
        self._after_event_number = after_event_number
        self._cursor_str = after_event_id
        self._known_tip_event_number = known_tip_event_number
        self._expected_created_at = expected_created_at

        self._state: SessionState | None = None
        self._last_seen_durable_number = 0
        self._last_emitted_number = after_event_number
        self._latest_event_id = self._cursor_str
        self._saw_cursor_exact = after_event_number == 0
        self._saw_beyond_cursor = False
        self._had_legacy_gap_after_cursor = False
        self._recent_entries: OrderedDict[int, tuple[str, bytes]] = OrderedDict()
        self._missing_required_batch_ids: set[str] = (
            set(required_batch_ids) if required_batch_ids else set()
        )

    @property
    def session_id(self) -> str:
        return self._session_id

    @property
    def after_event_id(self) -> str | None:
        return self._after_event_id

    @property
    def after_event_number(self) -> int:
        return self._after_event_number

    @property
    def latest_event_id(self) -> str:
        return self._latest_event_id

    @property
    def last_event_number(self) -> int:
        return self._last_emitted_number

    @property
    def last_seen_durable_number(self) -> int:
        return self._last_seen_durable_number

    @property
    def has_start_state(self) -> bool:
        return self._state is not None

    @property
    def in_active_turn(self) -> bool:
        return self._state is not None and self._state.active_turn_id is not None

    @property
    def terminated(self) -> bool:
        return self._state is not None and self._state.session.status == "terminated"

    @property
    def missing_required_batch_ids(self) -> frozenset[str]:
        return frozenset(self._missing_required_batch_ids)

    def set_start_state(self, start: SessionState) -> None:
        """Install the initial Session state; drops history/turns so reduction stays O(1)."""
        if start.session.id != self._session_id:
            raise ReplayConflictError(
                f"Event log header belongs to Session {start.session.id!r}, "
                f"expected {self._session_id!r}"
            )
        if (
            self._expected_created_at is not None
            and start.session.created_at != self._expected_created_at
        ):
            raise ReplayConflictError(
                f"Event log header for Session {self._session_id!r} belongs to incarnation "
                f"created_at={start.session.created_at}, expected {self._expected_created_at}"
            )
        self._state = start.model_copy(update={"history": None, "turns": None})

    def _check_contiguity(self, number: int, previous_event_number: int | None) -> None:
        if previous_event_number is not None:
            if previous_event_number < 0 or previous_event_number >= number:
                raise ReplayConflictError(
                    f"Event log entry {number} for Session {self._session_id!r} has invalid "
                    f"previous_event_number {previous_event_number}"
                )
            if (
                previous_event_number > self._last_seen_durable_number
                and previous_event_number > self._after_event_number
            ):
                raise ReplayCursorExpiredError(self._cursor_str, self._session_id)
        elif number > self._after_event_number and number > self._last_seen_durable_number + 1:
            if (
                not self.in_active_turn
                and number > max(self._last_seen_durable_number, self._after_event_number) + 1
            ):
                raise ReplayCursorExpiredError(self._cursor_str, self._session_id)
            if (
                self._last_seen_durable_number >= self._after_event_number
                and not self.in_active_turn
            ):
                raise ReplayCursorExpiredError(self._cursor_str, self._session_id)
            self._had_legacy_gap_after_cursor = True

    def observe(
        self,
        *,
        event: ClientEvent,
        event_number: int,
        batch_id: str,
        previous_event_number: int | None,
        fingerprint: bytes,
    ) -> ClientEvent | None:
        """Feed one committed log entry; returns ``event`` if it should be emitted, else ``None``.

        Raises ``ReplayConflictError`` for conflicting rows at the same event number or wrong
        Session IDs, and ``ReplayCursorExpiredError`` immediately upon crossing a durable gap.
        """
        if event.session_id != self._session_id:
            raise ReplayConflictError(
                f"Event log entry belongs to Session {event.session_id!r}, "
                f"expected {self._session_id!r}"
            )
        number = event_number
        if number < 1:
            raise ReplayConflictError(
                f"Event log entry has invalid event_id {event.event_id!r} "
                f"for Session {self._session_id!r}"
            )

        existing = self._recent_entries.get(number)
        if existing is not None:
            if existing != (batch_id, fingerprint):
                raise ReplayConflictError(
                    f"Conflicting event log rows for Session {self._session_id!r} "
                    f"at event number {number}"
                )
            self._record_batch_seen(batch_id)
            return None

        if number <= self._last_seen_durable_number:
            self._record_batch_seen(batch_id)
            return None

        self._record_entry(number, batch_id, fingerprint)
        self._record_batch_seen(batch_id)

        # Check durable contiguity BEFORE advancing or emitting this event.
        self._check_contiguity(number, previous_event_number)

        previous_event_id = self._latest_event_id if self._last_seen_durable_number > 0 else None
        if self._state is not None:
            self._state = reduce_session_event(
                self._state, event, previous_event_id=previous_event_id
            )
        self._last_seen_durable_number = number

        if number < self._after_event_number:
            return None
        if number == self._after_event_number:
            self._saw_cursor_exact = True
            self._latest_event_id = event.event_id
            return None

        self._saw_beyond_cursor = True
        self._last_emitted_number = number
        self._latest_event_id = event.event_id
        return event

    def finish_seek_at_eof(self, *, file_missing: bool = False) -> None:
        """Validate the initial cursor once seek scans to the end of the current log."""
        if self._after_event_number == 0:
            if (
                file_missing
                and self._known_tip_event_number is not None
                and self._known_tip_event_number > 0
            ):
                raise ReplayCursorExpiredError(self._cursor_str, self._session_id)
            return

        if self._saw_cursor_exact or self._saw_beyond_cursor:
            return

        tip = self._known_tip_event_number
        if tip is None:
            if file_missing or self._after_event_number > self._last_seen_durable_number:
                raise ReplayCursorError(self._cursor_str, self._session_id)
            return

        if self._after_event_number > tip:
            raise ReplayCursorError(self._cursor_str, self._session_id)
        if self._after_event_number == tip:
            # Caller already holds the committed snapshot tip (`read_session().last_event_id`).
            return
        if not file_missing and self.in_active_turn and not self._missing_required_batch_ids:
            # Mid-turn cursor pointing at an unlogged transient delta strictly before tip.
            return
        raise ReplayCursorExpiredError(self._cursor_str, self._session_id)

    def evaluate_eof(self, fence: ReplayFence | None) -> ReplayEofVerdict:
        """Decide at EOF whether replay is caught up, terminated, or missing owed durable events."""
        if self.terminated:
            return "terminated"
        if fence is None:
            return "caught_up"
        if self._after_event_number > fence.event_count:
            raise ReplayCursorError(self._cursor_str, self._session_id)

        cursor_pos = max(self._last_seen_durable_number, self._last_emitted_number)
        if fence.last_durable_event_number is not None:
            if fence.last_durable_event_number > cursor_pos:
                return "owed"
            if fence.terminated and cursor_pos >= fence.last_durable_event_number:
                return "terminated"
            return "caught_up"

        # Legacy fence written by an older build without `last_durable_event_number`.
        if fence.terminated and self._last_emitted_number >= fence.event_count:
            return "terminated"
        missing_legacy_batches = bool(self._missing_required_batch_ids)
        if (
            self._last_emitted_number < fence.event_count
            and (missing_legacy_batches or fence.terminated or not self.in_active_turn)
        ) or (self._had_legacy_gap_after_cursor and missing_legacy_batches):
            return "owed"
        return "caught_up"

    def verify_handoff(
        self,
        *,
        fence: ReplayFence,
        required_through: int,
        trimmed_through: int = 0,
        event_log_gap_through: int = 0,
        next_durable_number: int | None = None,
        next_durable_previous_number: int | None = None,
    ) -> None:
        """Verify no durable events are missing before handing off to the in-memory event ring."""
        cursor_pos = max(self._last_seen_durable_number, self._last_emitted_number)
        if self._after_event_number < event_log_gap_through <= max(cursor_pos, required_through):
            raise ReplayCursorExpiredError(self._cursor_str, self._session_id)
        if cursor_pos >= required_through:
            if self._had_legacy_gap_after_cursor and self._missing_required_batch_ids:
                raise ReplayCursorExpiredError(self._cursor_str, self._session_id)
            return
        # If the log's next durable entry strictly above the handoff boundary chains directly
        # back to cursor_pos via previous_event_number, every number in (cursor_pos, boundary]
        # was an unlogged transient delta rather than a missing durable event.
        boundary = max(trimmed_through, required_through)
        if (
            next_durable_number is not None
            and next_durable_number > boundary
            and next_durable_previous_number is not None
            and next_durable_previous_number <= cursor_pos
        ):
            if self._had_legacy_gap_after_cursor and self._missing_required_batch_ids:
                raise ReplayCursorExpiredError(self._cursor_str, self._session_id)
            return
        if cursor_pos < trimmed_through:
            raise ReplayCursorExpiredError(self._cursor_str, self._session_id)
        if self.evaluate_eof(fence) == "owed":
            raise ReplayCursorExpiredError(self._cursor_str, self._session_id)

    def _record_entry(self, number: int, batch_id: str, fingerprint: bytes) -> None:
        self._recent_entries[number] = (batch_id, fingerprint)
        while len(self._recent_entries) > _RECENT_ENTRY_CAP:
            self._recent_entries.popitem(last=False)

    def _record_batch_seen(self, batch_id: str) -> None:
        self._missing_required_batch_ids.discard(batch_id)


__all__ = [
    "ReplayConflictError",
    "ReplayCursorError",
    "ReplayCursorExpiredError",
    "ReplayEofVerdict",
    "ReplayFence",
    "SessionEventReplayCursor",
    "entry_fingerprint",
]
