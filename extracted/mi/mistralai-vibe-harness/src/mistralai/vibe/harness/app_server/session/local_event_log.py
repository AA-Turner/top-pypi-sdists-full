"""Append-only JSONL event log for local Sessions, with lock-free replay and live tailing."""

import asyncio
import contextlib
import json
import os
from collections.abc import Awaitable, Callable, Sequence
from pathlib import Path
from typing import BinaryIO

from pydantic import ValidationError

from ...runtime.agents.control_plane import SESSION_UNREADABLE, SessionControlPlaneError
from .local_event_log_reader import (
    DEFAULT_EVENT_LOG_READ_POLICY,
    EventLogReadPolicy,
    EventLogTailSource,
    JsonlEventLogCursor,
    SessionEventLogEntry,
    SessionEventLogReplay,
    SessionEventLogStart,
    is_safe_session_id,
    open_event_log_readonly,
    read_session_event_log,
    validate_session_id,
)
from .local_record import SessionEventLog, SessionEventLogCursor
from .local_store import SavedSessionFence, _parse_event_id
from .models.common import EventId
from .models.events import ClientEvent
from .models.state import SessionState
from .procedures.session import EventsReadParams


class JsonlSessionEventLog(SessionEventLog):
    """Append one JSON line for each committed event; never rewrite a line already written.

    Lines use the Python field names (``batch_id``, ``event_id``, ``emitted_at``, ...). The log
    keeps no state: the record never commits a batch twice in one process, and a batch that a
    crashed process wrote and its journal outbox publishes again is written again, not lost.
    """

    def __init__(
        self,
        path: Path,
        *,
        read_policy: EventLogReadPolicy = DEFAULT_EVENT_LOG_READ_POLICY,
    ) -> None:
        self._path = path
        self._read_policy = read_policy
        self._last_append_rollback: tuple[bool, int] | None = None
        self._has_start_header = False

    @classmethod
    def in_directory(
        cls,
        directory: Path | str,
        *,
        read_policy: EventLogReadPolicy = DEFAULT_EVENT_LOG_READ_POLICY,
    ) -> Callable[[str], "JsonlSessionEventLog"]:
        """Return an event log factory that writes ``directory/<session id>/events.jsonl``."""
        root = Path(directory)

        def event_log(session_id: str) -> JsonlSessionEventLog:
            validate_session_id(session_id)
            return cls(
                root / session_id / "events.jsonl",
                read_policy=read_policy,
            )

        return event_log

    @property
    def path(self) -> Path:
        return self._path

    @property
    def read_policy(self) -> EventLogReadPolicy:
        return self._read_policy

    def remove_sync(self, *, ignore_symlink_parent: bool = False) -> None:
        """Remove this Session's event log file if present.

        When ``ignore_symlink_parent`` is ``True`` (as during tree deletion), a symlinked Session
        folder's target is left untouched so ``remove_saved_files`` removes only the symlink.
        """
        if ignore_symlink_parent and self._path.parent.is_symlink():
            return
        try:
            self._path.unlink()
        except FileNotFoundError:
            return

    async def remove(self, *, ignore_symlink_parent: bool = False) -> None:
        await asyncio.to_thread(self.remove_sync, ignore_symlink_parent=ignore_symlink_parent)

    async def exists(self) -> bool:
        return await asyncio.to_thread(self._exists_sync)

    def _exists_sync(self) -> bool:
        try:
            with open_event_log_readonly(self._path, session_id=self._path.parent.name):
                return True
        except FileNotFoundError:
            return False

    async def append(
        self,
        batch_id: str,
        events: Sequence[ClientEvent],
        *,
        start: SessionState,
        previous_event_number: int | None = None,
    ) -> None:
        self._last_append_rollback = None
        if not events:
            return
        await asyncio.to_thread(self._append_sync, batch_id, events, start, previous_event_number)

    async def rollback_last_append(self) -> None:
        """Truncate the log back to its size before the most recent append."""
        await asyncio.to_thread(self._rollback_last_append_sync)

    async def truncate_after_event_number(self, max_event_number: int) -> None:
        """Remove any uncommitted trailing entries numbered above ``max_event_number``."""
        await asyncio.to_thread(self._truncate_after_event_number_sync, max_event_number)

    async def open_cursor(
        self,
        session_id: str,
        *,
        after_event_id: EventId | None = None,
        known_tip_event_number: int | None = None,
        required_batch_ids: frozenset[str] | None = None,
        expected_created_at: int | None = None,
    ) -> SessionEventLogCursor:
        cursor = JsonlEventLogCursor(
            self._path,
            session_id=session_id,
            after_event_id=after_event_id,
            known_tip_event_number=known_tip_event_number,
            required_batch_ids=required_batch_ids,
            read_policy=self._read_policy,
            expected_created_at=expected_created_at,
        )
        await cursor.seek()
        return cursor

    def open_tail_source(
        self,
        params: EventsReadParams,
        *,
        read_fence: Callable[[], Awaitable[SavedSessionFence | None]] | None = None,
        initial_fence: SavedSessionFence | None = None,
    ) -> EventLogTailSource:
        return EventLogTailSource(
            self._path,
            params,
            read_policy=self._read_policy,
            read_fence=read_fence,
            initial_fence=initial_fence,
        )

    def _append_sync(
        self,
        batch_id: str,
        events: Sequence[ClientEvent],
        start: SessionState,
        previous_event_number: int | None,
    ) -> None:
        max_bytes = self._read_policy.max_line_bytes
        encoded_lines: list[bytes] = []
        running_previous = previous_event_number
        for event in events:
            raw = (
                SessionEventLogEntry.model_construct(
                    batch_id=batch_id,
                    previous_event_number=running_previous,
                    **dict(event),
                )
                .model_dump_json(by_alias=False)
                .encode("utf-8")
                + b"\n"
            )
            if len(raw) > max_bytes:
                raise ValueError(
                    f"Event log line for local Session {event.session_id!r} exceeds "
                    f"{max_bytes} bytes"
                )
            encoded_lines.append(raw)
            _, event_num = _parse_event_id(event.event_id)
            if event_num is not None:
                running_previous = event_num

        start_bytes: bytes | None = None
        if not self._path.exists():
            start_bytes = (
                SessionEventLogStart(state=start).model_dump_json(by_alias=False).encode("utf-8")
                + b"\n"
            )
            if len(start_bytes) > max_bytes:
                raise ValueError(
                    f"Event log start line for local Session {start.session.id!r} exceeds "
                    f"{max_bytes} bytes"
                )

        self._path.parent.mkdir(parents=True, exist_ok=True)
        existed_before = self._path.exists()
        rollback_size: int | None = None
        wrote_all = False
        try:
            with self._path.open("a+b") as handle:
                handle.seek(0, os.SEEK_END)
                size = handle.tell()
                rollback_size = size
                needs_start = size == 0
                needs_leading_newline = False
                if size > 0:
                    handle.seek(size - 1)
                    ends_with_newline = handle.read(1) == b"\n"
                    needs_leading_newline = not ends_with_newline
                    if not self._has_start_header:
                        if _file_needs_start_header(handle, max_line_bytes=max_bytes):
                            needs_start = True
                        else:
                            self._has_start_header = True

                if needs_start and start_bytes is None:
                    start_bytes = (
                        SessionEventLogStart(state=start)
                        .model_dump_json(by_alias=False)
                        .encode("utf-8")
                        + b"\n"
                    )
                    if len(start_bytes) > max_bytes:
                        raise ValueError(
                            f"Event log start line for local Session {start.session.id!r} "
                            f"exceeds {max_bytes} bytes"
                        )

                handle.seek(0, os.SEEK_END)
                if needs_leading_newline:
                    handle.write(b"\n")
                if needs_start and start_bytes is not None:
                    handle.write(start_bytes)
                for raw in encoded_lines:
                    handle.write(raw)
                handle.flush()
                wrote_all = True
                os.fsync(handle.fileno())
                if needs_start:
                    self._has_start_header = True
        except BaseException:
            if rollback_size is not None and not wrote_all:
                try:
                    _rollback_file(self._path, existed_before=existed_before, size=rollback_size)
                except OSError:
                    # Keep the rollback point so `rollback_last_append` retries it if `_save`
                    # fails and marks `event_log_gap_through_event_number` when retry also fails.
                    self._last_append_rollback = (existed_before, rollback_size)
                else:
                    self._last_append_rollback = None
                self._has_start_header = False
            elif rollback_size is not None:
                self._last_append_rollback = (existed_before, rollback_size)
            else:
                self._last_append_rollback = None
            raise
        self._last_append_rollback = (existed_before, rollback_size)

    def _rollback_last_append_sync(self) -> None:
        rollback = self._last_append_rollback
        self._last_append_rollback = None
        if rollback is None:
            return
        self._has_start_header = False
        existed_before, size = rollback
        _rollback_file(self._path, existed_before=existed_before, size=size)

    def _truncate_after_event_number_sync(self, max_event_number: int) -> None:
        if not self._path.exists():
            return
        max_line_bytes = self._read_policy.max_line_bytes
        session_id = self._path.parent.name
        truncate_offset: int | None = None
        with open_event_log_readonly(self._path, session_id=session_id) as handle:
            size = os.fstat(handle.fileno()).st_size
            if size == 0:
                return
            last_line = _read_last_complete_line(handle, size, max_line_bytes=max_line_bytes)
            if last_line is not None:
                last_number = _entry_event_number(last_line)
                if last_number is not None and last_number <= max_event_number:
                    return
            handle.seek(0)
            while True:
                line_start = handle.tell()
                raw = handle.readline(max_line_bytes + 1)
                if not raw:
                    break
                if len(raw) > max_line_bytes:
                    raise SessionControlPlaneError(
                        SESSION_UNREADABLE,
                        f"Event log line for local Session {session_id!r} exceeds "
                        f"{max_line_bytes} bytes",
                    )
                if not raw.endswith(b"\n"):
                    truncate_offset = line_start
                    break
                number = _entry_event_number(raw)
                if number is not None and number > max_event_number:
                    truncate_offset = line_start
                    break
        if truncate_offset is not None:
            self._has_start_header = False
            _truncate_and_fsync(self._path, truncate_offset)


def _read_last_complete_line(handle: BinaryIO, size: int, *, max_line_bytes: int) -> bytes | None:
    """Return the final newline-terminated line if within ``max_line_bytes``, else ``None``."""
    if size <= 0:
        return None
    handle.seek(size - 1)
    if handle.read(1) != b"\n":
        return None
    line_end = size - 1
    pos = line_end
    chunk_size = 65_536
    scanned = 0
    while pos > 0 and scanned < max_line_bytes:
        step = min(chunk_size, pos, max_line_bytes - scanned)
        pos -= step
        handle.seek(pos)
        chunk = handle.read(step)
        nl = chunk.rfind(b"\n")
        if nl != -1:
            line_start = pos + nl + 1
            handle.seek(line_start)
            return handle.read(line_end - line_start)
        scanned += step
        chunk_size = min(chunk_size * 2, 1_048_576)
    if pos == 0:
        handle.seek(0)
        return handle.read(line_end)
    return None


def _rollback_file(path: Path, *, existed_before: bool, size: int) -> None:
    if not existed_before:
        with contextlib.suppress(FileNotFoundError):
            path.unlink()
        return
    _truncate_and_fsync(path, size)


def _truncate_and_fsync(path: Path, size: int) -> None:
    fd = os.open(path, os.O_RDWR)
    try:
        os.ftruncate(fd, size)
        os.fsync(fd)
    finally:
        os.close(fd)


def _entry_event_number(raw: bytes) -> int | None:
    try:
        payload = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    event_id = payload.get("event_id")
    if not isinstance(event_id, str):
        return None
    _, number = _parse_event_id(event_id)
    return number


def _file_needs_start_header(handle: BinaryIO, *, max_line_bytes: int) -> bool:
    """Return whether ``handle`` has neither a complete ``session_start`` nor any event line."""
    handle.seek(0)
    while True:
        raw = handle.readline(max_line_bytes + 1)
        if not raw:
            return True
        if len(raw) > max_line_bytes:
            return False
        if not raw.endswith(b"\n"):
            return True
        if _entry_event_number(raw) is not None:
            return False
        try:
            SessionEventLogStart.model_validate_json(raw)
        except ValidationError:
            continue
        return False


__all__ = [
    "DEFAULT_EVENT_LOG_READ_POLICY",
    "EventLogReadPolicy",
    "JsonlSessionEventLog",
    "SessionEventLogEntry",
    "SessionEventLogReplay",
    "SessionEventLogStart",
    "is_safe_session_id",
    "read_session_event_log",
]
