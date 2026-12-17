"""Read-only cursor, live tailer, and full-file replay for local ``events.jsonl`` logs."""

import asyncio
import contextlib
import math
import os
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Literal

from pydantic import Field, ValidationError

from ...runtime.agents.control_plane import SESSION_UNREADABLE, SessionControlPlaneError
from ...runtime.logging import get_logger
from ...runtime.session.events.completion import TRANSIENT_BATCH_MARKER
from ...runtime.session.replay_cursor import (
    ReplayConflictError,
    ReplayCursorError,
    ReplayCursorExpiredError,
    ReplayEofVerdict,
    ReplayFence,
    SessionEventReplayCursor,
    entry_fingerprint,
)
from .local_record import (
    _INITIAL_EVENT_ID,
    LocalSessionEventCursorError,
    LocalSessionEventCursorExpiredError,
    LockFreeTailPrepareStatus,
    LockFreeTailSource,
    LockFreeTailStepStatus,
    SessionEventLogCursor,
    _event_id,
    _parse_event_id,
)
from .local_store import SavedSessionFence, open_regular_file_readonly, parse_local_event_number
from .models.base import SessionModel
from .models.common import EventId
from .models.events import (
    ClientEvent,
    ClientEventBatch,
    ClientTransportStreamItem,
    TransportStreamEnded,
    TransportStreamStarted,
)
from .models.state import SessionState
from .procedures.session import EventsReadParams
from .state_reducer import reduce_session_event

logger = get_logger(__name__)

# Default poll interval for cross-process read-only file-growth tailing.
_DEFAULT_POLL_INTERVAL_SECONDS = 0.05
# Default max size of a single JSONL line (32 MiB — headroom above 20 MiB embedded file payloads).
_DEFAULT_MAX_LINE_BYTES = 32 * 1024 * 1024
# Default cap on events returned in a single cursor batch.
_DEFAULT_MAX_BATCH_SIZE = 1_000
# Default cap on total serialized bytes materialized in a single read_batch() call (32 MiB).
_DEFAULT_MAX_BATCH_BYTES = 32 * 1024 * 1024
# Default cap on JSONL lines scanned per read_batch() call to bound worker-thread stalls.
_DEFAULT_MAX_LINES_PER_READ = 4_096


@dataclass(frozen=True, slots=True)
class EventLogReadPolicy:
    """Bounds and polling policy for reading and tailing ``events.jsonl``."""

    poll_interval_seconds: float = _DEFAULT_POLL_INTERVAL_SECONDS
    max_line_bytes: int = _DEFAULT_MAX_LINE_BYTES
    max_batch_size: int = _DEFAULT_MAX_BATCH_SIZE
    max_batch_bytes: int = _DEFAULT_MAX_BATCH_BYTES
    max_lines_per_read: int = _DEFAULT_MAX_LINES_PER_READ

    def __post_init__(self) -> None:
        if (
            isinstance(self.poll_interval_seconds, bool)
            or not math.isfinite(self.poll_interval_seconds)
            or self.poll_interval_seconds <= 0
        ):
            raise ValueError("Event log poll_interval_seconds must be finite and positive")
        for name, value in (
            ("max_line_bytes", self.max_line_bytes),
            ("max_batch_size", self.max_batch_size),
            ("max_batch_bytes", self.max_batch_bytes),
            ("max_lines_per_read", self.max_lines_per_read),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"Event log {name} must be an integer of at least 1")


DEFAULT_EVENT_LOG_READ_POLICY = EventLogReadPolicy()


class SessionEventLogStart(SessionModel):
    """The first line: the Session before its first logged event, with its imported history."""

    type: Literal["session_start"] = "session_start"
    state: SessionState


class SessionEventLogEntry(ClientEvent):
    """One later line: one committed event, its batch ID, and previous durable event number."""

    batch_id: str
    previous_event_number: int | None = Field(default=None, exclude_if=lambda value: value is None)


def is_safe_session_id(session_id: str) -> bool:
    return not (
        session_id in {"", ".", ".."}
        or Path(session_id).name != session_id
        or "/" in session_id
        or "\\" in session_id
        or "\x00" in session_id
        or (os.sep and os.sep in session_id)
        or (os.altsep is not None and os.altsep in session_id)
    )


def validate_session_id(session_id: str) -> None:
    if not is_safe_session_id(session_id):
        raise ValueError(f"Session id {session_id!r} cannot name an event log directory")


def open_event_log_readonly(path: Path, *, session_id: str) -> BinaryIO:
    """Open ``path`` read-only without blocking on FIFOs/devices and verify it is regular."""
    try:
        fd, _info = open_regular_file_readonly(path)
    except FileNotFoundError:
        raise
    except OSError as error:
        raise SessionControlPlaneError(
            SESSION_UNREADABLE,
            f"The event log of local Session {session_id!r} cannot be read",
        ) from error
    try:
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def _map_replay_error(error: Exception, session_id: str) -> Exception:
    if isinstance(error, ReplayCursorExpiredError):
        logger.warning(
            "local_session_event_log_cursor_expired",
            session_id=error.session_id,
            cursor=error.cursor,
        )
        return LocalSessionEventCursorExpiredError(error.cursor, error.session_id)
    if isinstance(error, ReplayCursorError):
        return LocalSessionEventCursorError(error.cursor, error.session_id)
    if isinstance(error, ReplayConflictError):
        logger.warning(
            "local_session_event_log_conflict",
            session_id=session_id,
            error_type=type(error).__name__,
        )
        return SessionControlPlaneError(SESSION_UNREADABLE, str(error))
    return error


def _read_bounded_line(
    handle: BinaryIO, *, max_line_bytes: int, session_id: str
) -> tuple[bytes | None, bool, bool]:
    """Read one ``\\n``-terminated line within ``max_line_bytes``; leave torn tails unread."""
    raw = handle.readline(max_line_bytes + 1)
    if not raw:
        return None, True, False
    if len(raw) > max_line_bytes:
        raise SessionControlPlaneError(
            SESSION_UNREADABLE,
            f"Event log line for local Session {session_id!r} exceeds {max_line_bytes} bytes",
        )
    if not raw.endswith(b"\n"):
        # A write in progress or cut short by a crash has no newline yet: leave the cursor at
        # the start of this line so a later append completes or terminates it cleanly.
        return None, True, True
    return raw, False, False


def _parse_log_entry(line: str, session_id: str) -> tuple[int, str, int | None, ClientEvent] | None:
    try:
        entry = SessionEventLogEntry.model_validate_json(line)
    except ValidationError:
        return None
    if entry.session_id != session_id:
        raise ReplayConflictError(
            f"Event log for Session {session_id!r} contains event for foreign Session "
            f"{entry.session_id!r}"
        )
    number = parse_local_event_number(entry.event_id, session_id)
    if number is None:
        raise ReplayConflictError(
            f"Event log for Session {session_id!r} contains invalid event ID {entry.event_id!r}"
        )
    batch_id = entry.batch_id
    previous_event_number = entry.previous_event_number
    fields = dict(entry)
    fields.pop("batch_id", None)
    fields.pop("previous_event_number", None)
    return number, batch_id, previous_event_number, ClientEvent.model_construct(**fields)


async def wait_for_poll_or_signal(timeout_seconds: float, signals: Sequence[asyncio.Event]) -> None:
    if any(signal.is_set() for signal in signals):
        return
    if not signals:
        await asyncio.sleep(timeout_seconds)
        return
    if len(signals) == 1:
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(signals[0].wait(), timeout=timeout_seconds)
        return
    tasks = [asyncio.create_task(signal.wait()) for signal in signals]
    try:
        await asyncio.wait(tasks, timeout=timeout_seconds, return_when=asyncio.FIRST_COMPLETED)
    finally:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


class JsonlEventLogCursor(SessionEventLogCursor):
    """Offset-based read-only file cursor backed by ``SessionEventReplayCursor``."""

    def __init__(
        self,
        path: Path,
        *,
        session_id: str,
        after_event_id: EventId | None,
        known_tip_event_number: int | None,
        required_batch_ids: frozenset[str] | None,
        read_policy: EventLogReadPolicy,
        expected_created_at: int | None = None,
    ) -> None:
        self._path = path
        self._session_id = session_id
        self._read_policy = read_policy
        if after_event_id is None:
            after_number = 0
            cursor_str = _event_id(session_id, 0)
        else:
            owner, parsed = _parse_event_id(after_event_id)
            if owner is not None and owner != session_id:
                raise LocalSessionEventCursorError(after_event_id, session_id, owner)
            if parsed is None:
                raise LocalSessionEventCursorError(after_event_id, session_id)
            after_number = parsed
            cursor_str = after_event_id
        try:
            self._replay = SessionEventReplayCursor(
                session_id,
                after_event_number=after_number,
                after_event_id=cursor_str,
                known_tip_event_number=known_tip_event_number,
                required_batch_ids=required_batch_ids,
                expected_created_at=expected_created_at,
            )
        except ReplayCursorError as error:
            raise _map_replay_error(error, session_id) from error
        self._offset = 0
        self._file_id: tuple[int, int] | None = None
        self._at_eof = False
        self._file_closed = False
        self._torn_eof_size: int | None = None
        self._next_durable_number: int | None = None
        self._next_durable_previous_number: int | None = None
        self._seek_done = False
        self._seek_extent: int | None = None

    @property
    def seek_done(self) -> bool:
        return self._seek_done

    @property
    def latest_event_id(self) -> EventId:
        return self._replay.latest_event_id

    @property
    def last_event_number(self) -> int:
        return self._replay.last_event_number

    @property
    def last_seen_durable_number(self) -> int:
        return self._replay.last_seen_durable_number

    @property
    def terminated(self) -> bool:
        return self._replay.terminated

    @property
    def at_eof(self) -> bool:
        return self._at_eof

    @property
    def file_closed(self) -> bool:
        return self._file_closed

    def evaluate_eof(self, fence: ReplayFence | None) -> ReplayEofVerdict:
        try:
            return self._replay.evaluate_eof(fence)
        except (ReplayCursorError, ReplayConflictError) as error:
            raise _map_replay_error(error, self._session_id) from error

    def verify_handoff(
        self,
        *,
        fence: ReplayFence,
        required_through: int,
        trimmed_through: int = 0,
        event_log_gap_through: int = 0,
    ) -> None:
        try:
            self._replay.verify_handoff(
                fence=fence,
                required_through=required_through,
                trimmed_through=trimmed_through,
                event_log_gap_through=event_log_gap_through,
                next_durable_number=self._next_durable_number,
                next_durable_previous_number=self._next_durable_previous_number,
            )
        except (ReplayCursorError, ReplayConflictError) as error:
            raise _map_replay_error(error, self._session_id) from error

    def _open_checked(self) -> BinaryIO | None:
        try:
            handle = open_event_log_readonly(self._path, session_id=self._session_id)
        except FileNotFoundError:
            return None
        info = os.fstat(handle.fileno())
        file_id = (info.st_dev, info.st_ino)
        if self._file_id is None:
            self._file_id = file_id
        elif file_id != self._file_id or info.st_size < self._offset:
            handle.close()
            self._file_closed = True
            return None
        return handle

    def _consume_start_lines(
        self,
        handle: BinaryIO,
        *,
        max_lines: int,
        max_bytes: int,
        extent: int | None,
        size: int,
    ) -> tuple[bool, bool, int, int]:
        """Advance past any leading torn fragment until a valid ``session_start`` line is parsed.

        Bounded by ``max_lines``, ``max_bytes``, and ``extent``. Returns
        ``(found_start, reached_eof, lines_scanned, scanned_bytes)``.
        """
        lines_scanned = 0
        scanned_bytes = 0
        while (
            not self._replay.has_start_state
            and lines_scanned < max_lines
            and scanned_bytes < max_bytes
        ):
            line_start = handle.tell()
            if extent is not None and line_start >= extent:
                self._offset = line_start
                return False, True, lines_scanned, scanned_bytes
            raw, eof, is_torn = _read_bounded_line(
                handle, max_line_bytes=self._read_policy.max_line_bytes, session_id=self._session_id
            )
            if eof:
                self._offset = line_start
                if is_torn:
                    self._torn_eof_size = size
                return False, True, lines_scanned, scanned_bytes
            assert raw is not None
            lines_scanned += 1
            scanned_bytes += len(raw)
            self._offset = handle.tell()
            self._torn_eof_size = None
            text = raw.decode("utf-8", errors="replace")
            try:
                start = SessionEventLogStart.model_validate_json(text)
            except ValidationError:
                continue
            try:
                self._replay.set_start_state(start.state)
            except ReplayConflictError as error:
                raise _map_replay_error(error, self._session_id) from error
        return self._replay.has_start_state, False, lines_scanned, scanned_bytes

    def seek_step_sync(self) -> bool:
        """Advance seek by up to one bounded step (lines & bytes) against a fixed file extent.

        Returns ``True`` when seeking is complete, or ``False`` when another step is needed so
        async callers can yield between bounded worker-thread steps.
        """
        if self._seek_done:
            return True
        handle = self._open_checked()
        if handle is None:
            self._at_eof = True
            self._seek_done = True
            try:
                self._replay.finish_seek_at_eof(file_missing=self._file_id is None)
            except (ReplayCursorError, ReplayConflictError) as error:
                raise _map_replay_error(error, self._session_id) from error
            return True
        with handle:
            size = os.fstat(handle.fileno()).st_size
            if self._seek_extent is None:
                self._seek_extent = size
            extent = min(size, self._seek_extent)
            handle.seek(self._offset)
            max_lines = self._read_policy.max_lines_per_read
            max_bytes = self._read_policy.max_batch_bytes
            lines_scanned = 0
            scanned_bytes = 0
            if not self._replay.has_start_state:
                found_start, reached_eof, lines_scanned, scanned_bytes = self._consume_start_lines(
                    handle,
                    max_lines=max_lines,
                    max_bytes=max_bytes,
                    extent=extent,
                    size=size,
                )
                if not found_start:
                    if not reached_eof:
                        return False
                    self._at_eof = self._offset >= size
                    self._seek_done = True
                    try:
                        self._replay.finish_seek_at_eof(
                            file_missing=not self._replay.has_start_state
                        )
                    except (ReplayCursorError, ReplayConflictError) as error:
                        raise _map_replay_error(error, self._session_id) from error
                    return True

            if self._replay.after_event_number == 0:
                self._at_eof = self._offset >= size
                self._seek_done = True
                return True

            while lines_scanned < max_lines and scanned_bytes < max_bytes:
                line_start = handle.tell()
                if line_start >= extent:
                    self._offset = line_start
                    self._at_eof = line_start >= size
                    self._seek_done = True
                    try:
                        self._replay.finish_seek_at_eof(file_missing=False)
                    except (ReplayCursorError, ReplayConflictError) as error:
                        raise _map_replay_error(error, self._session_id) from error
                    return True
                raw, eof, is_torn = _read_bounded_line(
                    handle,
                    max_line_bytes=self._read_policy.max_line_bytes,
                    session_id=self._session_id,
                )
                if eof:
                    self._offset = line_start
                    self._at_eof = True
                    self._seek_done = True
                    if is_torn:
                        self._torn_eof_size = size
                    try:
                        self._replay.finish_seek_at_eof(file_missing=False)
                    except (ReplayCursorError, ReplayConflictError) as error:
                        raise _map_replay_error(error, self._session_id) from error
                    return True
                assert raw is not None
                lines_scanned += 1
                scanned_bytes += len(raw)
                self._torn_eof_size = None
                try:
                    parsed = _parse_log_entry(
                        raw.decode("utf-8", errors="replace"), self._session_id
                    )
                except ReplayConflictError as error:
                    raise _map_replay_error(error, self._session_id) from error
                if parsed is None:
                    self._offset = handle.tell()
                    continue
                number, batch_id, prev_num, event = parsed
                if number > self._replay.after_event_number:
                    self._offset = line_start
                    self._at_eof = False
                    self._next_durable_number = number
                    self._next_durable_previous_number = prev_num
                    self._seek_done = True
                    return True
                try:
                    self._replay.observe(
                        event=event,
                        event_number=number,
                        batch_id=batch_id,
                        previous_event_number=prev_num,
                        fingerprint=entry_fingerprint(raw),
                    )
                except (ReplayCursorError, ReplayConflictError) as error:
                    raise _map_replay_error(error, self._session_id) from error
                self._offset = handle.tell()
                if number == self._replay.after_event_number:
                    self._at_eof = self._offset >= size
                    self._seek_done = True
                    return True
            return False

    async def seek(self, *, should_stop: Callable[[], bool] | None = None) -> bool:
        while not self._seek_done:
            if should_stop is not None and should_stop():
                return False
            await asyncio.to_thread(self.seek_step_sync)
        return True

    async def read_batch(
        self,
        *,
        limit: int,
        max_event_number: int | None = None,
    ) -> tuple[list[ClientEvent], bool]:
        if limit < 1:
            raise ValueError("limit must be at least 1")
        capped_limit = min(limit, self._read_policy.max_batch_size)
        return await asyncio.to_thread(self._read_batch_sync, capped_limit, max_event_number)

    def _read_batch_sync(
        self, limit: int, max_event_number: int | None
    ) -> tuple[list[ClientEvent], bool]:
        events: list[ClientEvent] = []
        scanned_bytes = 0
        max_batch_bytes = self._read_policy.max_batch_bytes
        self._next_durable_number = None
        self._next_durable_previous_number = None

        handle = self._open_checked()
        if handle is None:
            if self._file_id is not None:
                self._file_closed = True
            self._at_eof = True
            return events, True

        with handle:
            size = os.fstat(handle.fileno()).st_size
            if self._torn_eof_size is not None and size == self._torn_eof_size:
                self._at_eof = True
                return events, True
            if self._offset >= size:
                self._at_eof = True
                return events, True

            handle.seek(self._offset)
            lines_scanned = 0
            if not self._replay.has_start_state:
                found_start, reached_eof, lines_scanned, scanned_bytes = self._consume_start_lines(
                    handle,
                    max_lines=self._read_policy.max_lines_per_read,
                    max_bytes=max_batch_bytes,
                    extent=None,
                    size=size,
                )
                if not found_start:
                    self._at_eof = reached_eof or self._offset >= size
                    return events, self._at_eof

            while (
                len(events) < limit
                and lines_scanned < self._read_policy.max_lines_per_read
                and scanned_bytes < max_batch_bytes
            ):
                line_start = handle.tell()
                raw, eof, is_torn = _read_bounded_line(
                    handle,
                    max_line_bytes=self._read_policy.max_line_bytes,
                    session_id=self._session_id,
                )
                if eof:
                    self._offset = line_start
                    self._at_eof = True
                    if is_torn:
                        self._torn_eof_size = size
                    return events, True
                assert raw is not None
                if events and scanned_bytes + len(raw) > max_batch_bytes:
                    self._offset = line_start
                    self._at_eof = False
                    return events, False
                lines_scanned += 1
                scanned_bytes += len(raw)
                self._torn_eof_size = None
                try:
                    parsed = _parse_log_entry(
                        raw.decode("utf-8", errors="replace"), self._session_id
                    )
                except ReplayConflictError as error:
                    raise _map_replay_error(error, self._session_id) from error
                if parsed is None:
                    self._offset = handle.tell()
                    continue
                number, batch_id, prev_num, event = parsed
                if max_event_number is not None and number > max_event_number:
                    # Do not consume or advance past the committed fence yet; remember the
                    # peeked chain link so handoff can verify unlogged transient deltas.
                    self._offset = line_start
                    self._at_eof = False
                    self._next_durable_number = number
                    self._next_durable_previous_number = prev_num
                    return events, True
                try:
                    emitted = self._replay.observe(
                        event=event,
                        event_number=number,
                        batch_id=batch_id,
                        previous_event_number=prev_num,
                        fingerprint=entry_fingerprint(raw),
                    )
                except (ReplayCursorError, ReplayConflictError) as error:
                    raise _map_replay_error(error, self._session_id) from error
                self._offset = handle.tell()
                if emitted is None:
                    continue
                events.append(emitted)
                if scanned_bytes >= max_batch_bytes:
                    self._at_eof = False
                    return events, False
            self._at_eof = self._offset >= size
            return events, self._at_eof


async def tail_lock_free_events(
    source: LockFreeTailSource,
    params: EventsReadParams,
    *,
    attachment_closed: Callable[[], bool] = lambda: False,
    manager_closed: Callable[[], bool] = lambda: False,
    wake_signals: Sequence[asyncio.Event] = (),
    next_wake_signal: Callable[[], asyncio.Event] | None = None,
    emit_started: bool = True,
    stop_for_handoff: Callable[[], bool] = lambda: False,
) -> AsyncIterator[ClientTransportStreamItem]:
    """Shared lock-free replay and live-tail loop for both saved-event and ``events.jsonl`` stores.

    Owns cursor parsing, ``TransportStreamStarted``, close/handoff checks, signal-backed polling,
    and a single ``TransportStreamEnded`` exit.
    """
    session_id = params.session_id
    validate_session_id(session_id)
    cursor_str = params.after_event_id or _INITIAL_EVENT_ID
    owner, after = _parse_event_id(cursor_str)
    if owner is not None and owner != session_id:
        raise LocalSessionEventCursorError(cursor_str, session_id, owner)
    if after is None:
        raise LocalSessionEventCursorError(cursor_str, session_id)

    status = await source.prepare(
        after,
        cursor_str,
        should_stop=lambda: attachment_closed() or manager_closed() or stop_for_handoff(),
    )
    if status == "stopped":
        if stop_for_handoff() and not (attachment_closed() or manager_closed()):
            return
        if not emit_started:
            return
        yield TransportStreamStarted()
        yield TransportStreamEnded(
            reason="client_closed" if attachment_closed() else "server_closed",
            latest_event_id=source.latest_event_id,
        )
        return
    if emit_started:
        yield TransportStreamStarted()
    if status != "ended":
        while True:
            if attachment_closed() or manager_closed():
                break
            if stop_for_handoff():
                return
            dynamic_wake = next_wake_signal() if next_wake_signal is not None else None
            events, step = await source.read_next(params.batch_size)
            if events:
                yield ClientEventBatch(events=events)
            if attachment_closed() or manager_closed():
                break
            if stop_for_handoff():
                return
            if step == "ended":
                break
            if step == "wait":
                all_signals = (
                    wake_signals if dynamic_wake is None else (*wake_signals, dynamic_wake)
                )
                await wait_for_poll_or_signal(source.poll_interval_seconds, all_signals)
    yield TransportStreamEnded(
        reason="client_closed" if attachment_closed() else "server_closed",
        latest_event_id=source.latest_event_id,
    )


class EventLogTailSource:
    """``LockFreeTailSource`` backed by an opt-in ``events.jsonl`` file cursor."""

    def __init__(
        self,
        path: Path,
        params: EventsReadParams,
        *,
        read_policy: EventLogReadPolicy,
        read_fence: Callable[[], Awaitable[SavedSessionFence | None]] | None = None,
        initial_fence: SavedSessionFence | None = None,
    ) -> None:
        self._path = path
        self._params = params
        self._session_id = params.session_id
        self._read_policy = read_policy
        self._read_fence = read_fence
        self._fence = initial_fence
        self._pinned_created_at: int | None = None
        self._cursor: JsonlEventLogCursor | None = None
        self._latest_event_id: EventId = params.after_event_id or _event_id(self._session_id, 0)

    @property
    def poll_interval_seconds(self) -> float:
        return self._read_policy.poll_interval_seconds

    @property
    def latest_event_id(self) -> EventId:
        if self._cursor is not None:
            return self._cursor.latest_event_id
        return self._latest_event_id

    async def prepare(
        self,
        after: int,
        cursor_str: str,
        *,
        should_stop: Callable[[], bool],
    ) -> LockFreeTailPrepareStatus:
        self._latest_event_id = _event_id(self._session_id, after)
        fence = self._fence
        if fence is None and self._read_fence is not None:
            fence = await self._read_fence()
            self._fence = fence
        if fence is not None and after > fence.event_count:
            raise LocalSessionEventCursorError(cursor_str, self._session_id)
        if fence is not None and after < fence.event_log_gap_through:
            logger.warning(
                "local_session_event_log_cursor_expired",
                session_id=self._session_id,
                cursor=cursor_str,
                reason="gap_floor",
            )
            raise LocalSessionEventCursorExpiredError(cursor_str, self._session_id)
        self._pinned_created_at = fence.created_at if fence is not None else None
        cursor = JsonlEventLogCursor(
            self._path,
            session_id=self._session_id,
            after_event_id=self._params.after_event_id,
            known_tip_event_number=fence.event_count if fence is not None else None,
            required_batch_ids=fence.accepted_batch_ids if fence is not None else None,
            read_policy=self._read_policy,
            expected_created_at=self._pinned_created_at,
        )
        self._cursor = cursor
        seek_completed = await cursor.seek(should_stop=should_stop)
        if not seek_completed:
            return "stopped"
        return "ready"

    async def read_next(self, batch_size: int) -> tuple[list[ClientEvent], LockFreeTailStepStatus]:
        assert self._cursor is not None
        cursor = self._cursor
        fence = self._fence
        if self._read_fence is not None:
            fence = await self._read_fence()
            self._fence = fence
            if fence is None:
                return [], "ended"
            if self._pinned_created_at is not None and fence.created_at != self._pinned_created_at:
                return [], "ended"
        if fence is not None and cursor.last_event_number < fence.event_log_gap_through:
            logger.warning(
                "local_session_event_log_cursor_expired",
                session_id=self._session_id,
                cursor=cursor.latest_event_id,
                reason="gap_floor",
            )
            raise LocalSessionEventCursorExpiredError(cursor.latest_event_id, self._session_id)
        max_event_number = (
            fence.last_durable_event_number
            if fence is not None and fence.last_durable_event_number is not None
            else (fence.event_count if fence is not None else None)
        )
        events, reached_eof = await cursor.read_batch(
            limit=batch_size, max_event_number=max_event_number
        )
        if not reached_eof:
            return events, "more"
        if cursor.file_closed:
            return events, "ended"
        verdict = cursor.evaluate_eof(fence)
        if verdict == "terminated":
            return events, "ended"
        if verdict == "owed":
            retry_events, _ = await cursor.read_batch(
                limit=batch_size, max_event_number=max_event_number
            )
            if retry_events:
                return [*events, *retry_events], "more"
            verdict = cursor.evaluate_eof(fence)
            if verdict == "terminated":
                return events, "ended"
            if verdict == "owed":
                logger.warning(
                    "local_session_event_log_cursor_expired",
                    session_id=self._session_id,
                    cursor=cursor.latest_event_id,
                    reason="missing_owed_events",
                )
                raise LocalSessionEventCursorExpiredError(cursor.latest_event_id, self._session_id)
        return events, "wait"


@dataclass(frozen=True, slots=True)
class SessionEventLogReplay:
    """The retained read model of a local Session, built again from its event log."""

    state: SessionState
    events: list[ClientEvent]
    event_indexes: dict[EventId, int]
    accepted_batch_ids: set[str]


def _first_previous_event_id(event: ClientEvent) -> EventId:
    """The ID before the log's first event, as the live Session gave it: it names the Session."""
    owner, number = _parse_event_id(event.event_id)
    if owner is None or not number:
        return _INITIAL_EVENT_ID
    return _event_id(owner, number - 1)


def read_session_event_log(path: Path) -> SessionEventLogReplay:
    """Build the Session state, events, cursors and accepted batch IDs from ``events.jsonl``.

    The log omits the streaming deltas after the one that adds an entry, so ``event_indexes`` map
    each logged event ID to its position in ``events``. ``accepted_batch_ids`` hold the logged
    batches but the streaming ones, whose IDs a new process numbers from 0 again.
    """
    start, entries = _read_lines(path)
    if start is None:
        raise ValueError(f"{path} holds no Session event log")
    state = start.state
    events: list[ClientEvent] = []
    event_indexes: dict[EventId, int] = {_INITIAL_EVENT_ID: 0}
    for entry in entries:
        fields = dict(entry)
        fields.pop("batch_id", None)
        fields.pop("previous_event_number", None)
        event = ClientEvent.model_construct(**fields)
        previous_event_id = events[-1].event_id if events else _first_previous_event_id(event)
        state = reduce_session_event(state, event, previous_event_id=previous_event_id)
        events.append(event)
        event_indexes[event.event_id] = len(events)
    return SessionEventLogReplay(
        state=state,
        events=events,
        event_indexes=event_indexes,
        accepted_batch_ids={
            entry.batch_id for entry in entries if TRANSIENT_BATCH_MARKER not in entry.batch_id
        },
    )


def _read_lines(path: Path) -> tuple[SessionEventLogStart | None, list[SessionEventLogEntry]]:
    text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
    start: SessionEventLogStart | None = None
    entries: list[SessionEventLogEntry] = []
    for line in text.splitlines():
        try:
            if start is None:
                start = SessionEventLogStart.model_validate_json(line)
            else:
                entries.append(SessionEventLogEntry.model_validate_json(line))
        except ValidationError:
            continue
    return start, entries


__all__ = [
    "DEFAULT_EVENT_LOG_READ_POLICY",
    "EventLogReadPolicy",
    "EventLogTailSource",
    "JsonlEventLogCursor",
    "SessionEventLogEntry",
    "SessionEventLogReplay",
    "SessionEventLogStart",
    "is_safe_session_id",
    "open_event_log_readonly",
    "read_session_event_log",
    "tail_lock_free_events",
    "validate_session_id",
    "wait_for_poll_or_signal",
]
