"""An append-only `events.jsonl` audit log of the events that a local Session commits."""

import asyncio
import os
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import ValidationError

from ...runtime.session.events.completion import TRANSIENT_BATCH_MARKER
from .local_record import _INITIAL_EVENT_ID, SessionEventLog, _event_id, _parse_event_id
from .models.base import SessionModel
from .models.common import EventId
from .models.events import ClientEvent
from .models.state import SessionState
from .state_reducer import reduce_session_event


class SessionEventLogStart(SessionModel):
    """The first line: the Session before its first logged event, with its imported history."""

    type: Literal["session_start"] = "session_start"
    state: SessionState


class SessionEventLogEntry(ClientEvent):
    """One later line: one committed event, with the ID of the batch that carried it."""

    batch_id: str


class JsonlSessionEventLog(SessionEventLog):
    """Append one JSON line for each committed event; never rewrite a line already written.

    Lines use the Python field names (``batch_id``, ``event_id``, ``emitted_at``, ...). The log
    keeps no state: the record never commits a batch twice in one process, and a batch that a
    crashed process wrote and its journal outbox publishes again is written again, not lost.
    """

    def __init__(self, path: Path) -> None:
        self._path = path

    @classmethod
    def in_directory(cls, directory: Path | str) -> Callable[[str], "JsonlSessionEventLog"]:
        """Return an event log factory that writes ``directory/<session id>/events.jsonl``."""
        root = Path(directory)

        def event_log(session_id: str) -> JsonlSessionEventLog:
            # The Session id names a directory, so it must not leave ``root``.
            if session_id in {"", ".", ".."} or Path(session_id).name != session_id:
                raise ValueError(f"Session id {session_id!r} cannot name an event log directory")
            return cls(root / session_id / "events.jsonl")

        return event_log

    @property
    def path(self) -> Path:
        return self._path

    async def append(
        self, batch_id: str, events: Sequence[ClientEvent], *, start: SessionState
    ) -> None:
        await asyncio.to_thread(self._append_sync, batch_id, events, start)

    def _append_sync(
        self, batch_id: str, events: Sequence[ClientEvent], start: SessionState
    ) -> None:
        lines = [
            SessionEventLogEntry.model_construct(batch_id=batch_id, **dict(event)).model_dump_json(
                by_alias=False
            )
            for event in events
        ]
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a+b") as handle:
            if handle.tell() == 0:
                lines.insert(0, SessionEventLogStart(state=start).model_dump_json(by_alias=False))
            text = "".join(f"{line}\n" for line in lines)
            if handle.tell() > 0:
                handle.seek(-1, os.SEEK_END)
                # A write cut short left a broken line; end it, so this batch starts a new line.
                if handle.read(1) != b"\n":
                    text = f"\n{text}"
            handle.write(text.encode("utf-8"))
            handle.flush()
            # The Runtime drops the batch from its journal outbox once this returns.
            os.fsync(handle.fileno())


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
        del fields["batch_id"]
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
    # A cut multibyte character breaks only its own line.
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
            # A crash or a disk error during a write leaves a broken line; the others stay readable.
            continue
    return start, entries


__all__ = [
    "JsonlSessionEventLog",
    "SessionEventLogEntry",
    "SessionEventLogReplay",
    "SessionEventLogStart",
    "read_session_event_log",
]
