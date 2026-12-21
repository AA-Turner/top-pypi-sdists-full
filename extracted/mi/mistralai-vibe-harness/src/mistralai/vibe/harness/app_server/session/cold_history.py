"""The history entries, and the Turns, a reopened Session leaves in its saved read model.

With a resident history budget (``LocalSessionResidencyPolicy.resident_history_bytes``), a
reopen parses only the newest history entries of ``<stem>.record.json`` that fit the budget.
The older entries stay in the file: their byte spans, IDs and indexes are kept, a page that
reaches them reads them back, and a save copies their bytes from the previous file instead of
encoding them again. The Turns whose entries all stay in the file stay there too, the same
way. A reopen of a Session whose saved Turn still runs reads its whole history; a request's read of
one (``check_cold``) serves it as saved, from the same resident entries.
"""

import json
import mmap
import os
import re
import sys
import threading
import time
from collections import OrderedDict
from collections.abc import Callable, Iterable
from contextlib import AbstractContextManager, nullcontext
from contextvars import ContextVar
from io import BufferedReader
from itertools import pairwise
from pathlib import Path
from typing import IO

from pydantic import BaseModel, ValidationError

from ...runtime.hosts.local.journal import replace_file_with
from ...runtime.logging import get_logger
from ...runtime.model import JSON_STRING_PATTERN, validate_saved_state
from .models.events import (
    HistoryEntryAddedEvent,
    HistoryEntryCompletedEvent,
    HistoryEntryPatchedEncryptedEvent,
    HistoryEntryPatchedEvent,
    HistoryRewoundEvent,
    SessionEvent,
    SessionUsageUpdatedEvent,
    TurnStartedEvent,
    TurnTerminatedEvent,
    TurnUpdatedEvent,
)
from .models.history import HistoryEntry, HistoryEntryAdapter
from .models.state import TurnState

logger = get_logger(__name__)

_TOKEN = re.compile(JSON_STRING_PATTERN + rb"|[\[\]{}]")
_HISTORY_PATH = (None, b'"state"', b'"history"', b'"items"')
_TURNS_PATH = (None, b'"state"', b'"turns"', b'"items"')
# The fast path for the kinds that save ``id`` and ``index`` first.
_ENTRY_HEAD = re.compile(rb'\{"id":(' + JSON_STRING_PATTERN + rb'),"index":(\d+)(?=[,}])')
_ID_VALUE = re.compile(rb":(" + JSON_STRING_PATTERN + rb")")
_INDEX_VALUE = re.compile(rb":(\d+)(?=[,}])")
_COPY_CHUNK = 1 << 20

type _Spans = tuple[int, int, tuple[tuple[int, int], ...]]
type _FileVersion = tuple[int, int, int, int, int]

# How long after a change a read model file's version may still be shared by a newer save: on a
# coarse clock, a newer save may look the same.
SETTLE_NS = 2_000_000_000
# The index of each read model's history that a read made, by the version of the file it
# indexes, so the reads of one open (the app server's summary read and the reopen itself) scan
# the file once. It holds one pair of offsets per history entry (about 0.3 MiB for a 94 MB file,
# 0.5 MiB for a 146 MB one), never the file.
_INDEX_CACHE_SIZE = 2
_index_cache: OrderedDict[_FileVersion, _Spans] = OrderedDict()
_index_cache_lock = threading.Lock()
# The versions of a file whose cold entries a read decoded without finding one it cannot read,
# with how many it decoded (the oldest ones): a later read of the same version, as every request of
# a saved Session is, decodes none again. A file found damaged is never in it. One small entry per
# version, so it holds more of them than the index cache.
_CHECKED_CACHE_SIZE = 32
_checked_cache: OrderedDict[_FileVersion, int] = OrderedDict()
_quiet: ContextVar[bool] = ContextVar("cold_history_quiet", default=False)


class ColdHistoryUnreadableError(OSError):
    """The saved bytes of a cold entry are not a history entry. An ``OSError`` on purpose: a read
    of the file that fails in either way is refused as unreadable by the same handlers."""


class ColdHistoryRetiredError(Exception):
    """The cold entries were read back into memory: the file no longer holds them where their
    spans say."""


class _SavedEntry(BaseModel):
    entry: HistoryEntry


def _decode(data: bytes, *, keep_unknown_fields: bool = False) -> HistoryEntry:
    """A saved entry. ``keep_unknown_fields`` keeps the fields a newer build saved in it, for an
    entry that is written back (ADR 0050); a read for display has no use for them."""
    try:
        if keep_unknown_fields:
            return validate_saved_state(_SavedEntry, b'{"entry":' + data + b"}").entry
        return HistoryEntryAdapter.validate_json(data)
    except ValidationError as error:
        raise ColdHistoryUnreadableError("A saved history entry cannot be decoded") from error


def _decode_turn(data: bytes, *, keep_unknown_fields: bool = False) -> TurnState:
    """A saved Turn, as ``_decode`` reads an entry."""
    try:
        if keep_unknown_fields:
            return validate_saved_state(TurnState, data)
        return TurnState.model_validate_json(data)
    except ValidationError as error:
        raise ColdHistoryUnreadableError("A saved Turn cannot be decoded") from error


class ColdHistory:
    """The oldest history entries, and the oldest Turns, of a saved read model, left in its file.

    The spans index the current ``<stem>.record.json``. A save that splices them into a new
    file moves the spans with it, under the same lock as the reads, so a read never meets a
    file its spans do not index.

    A Turn is left in the file only when every entry it lists is one of the cold entries, so
    a rewind that leaves the cold entries alone leaves the cold Turns alone too.

    With ``source``, the spans index that open file instead of the path: reads use it, the
    instance cannot be saved, and ``retire`` closes it.
    """

    def __init__(
        self,
        path: Path,
        spans: list[tuple[int, int]],
        ids: list[str],
        indexes: list[int],
        *,
        turn_spans: list[tuple[int, int]] | None = None,
        turn_ids: list[str] | None = None,
        source: IO[bytes] | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._retired = False
        self._source = source
        self._path = path
        self._spans = spans
        self.ids = frozenset(ids)
        self._positions = frozenset(zip(ids, indexes, strict=True))
        self._indexes = indexes
        self.last_index = indexes[-1]
        self._turn_spans = turn_spans or []
        self._turn_positions = {turn_id: n for n, turn_id in enumerate(turn_ids or [])}

    @property
    def count(self) -> int:
        return len(self._spans)

    @property
    def turn_count(self) -> int:
        return len(self._turn_spans)

    def index_at(self, offset: int) -> int:
        """The index of the cold entry ``offset`` places from the oldest."""
        return self._indexes[offset]

    def holds(self, entry_id: str, index: int) -> bool:
        """Whether an entry with this ID sits at this index among the cold entries."""
        return (entry_id, index) in self._positions

    def retire(self) -> None:
        """Stop serving reads, once the reads under way are done, and close the file they read,
        if this holds one. Blocking."""
        with self._lock:
            self._retired = True
            if self._source is not None:
                self._source.close()

    def _require_current(self) -> None:
        if self._retired:
            raise ColdHistoryRetiredError

    def entries(
        self, start: int = 0, stop: int | None = None, *, keep_unknown_fields: bool = False
    ) -> list[HistoryEntry]:
        """The cold entries from ``start`` to ``stop``, oldest first. Blocking."""
        return self._read(lambda: self._spans, _decode, start, stop, keep_unknown_fields)

    def turns(
        self, start: int = 0, stop: int | None = None, *, keep_unknown_fields: bool = False
    ) -> list[TurnState]:
        """The cold Turns from ``start`` to ``stop``, oldest first. Blocking."""
        return self._read(lambda: self._turn_spans, _decode_turn, start, stop, keep_unknown_fields)

    def _read[ItemT](
        self,
        spans_of: Callable[[], list[tuple[int, int]]],
        decode: Callable[..., ItemT],
        start: int,
        stop: int | None,
        keep_unknown_fields: bool,
    ) -> list[ItemT]:
        """The items from ``start`` to ``stop``: ``spans_of`` is called under the lock, so the
        spans are those of the file the read opens."""
        with self._lock, self._open() as handle:
            items: list[ItemT] = []
            for begin, end in spans_of()[start:stop]:
                handle.seek(begin)
                items.append(
                    decode(handle.read(end - begin), keep_unknown_fields=keep_unknown_fields)
                )
            return items

    def turn(self, turn_id: str) -> TurnState | None:
        """The cold Turn with this ID, if there is one. Blocking."""
        position = self._turn_positions.get(turn_id)
        return None if position is None else self.turns(position, position + 1)[0]

    def matching(self, needle: bytes) -> list[HistoryEntry]:
        """The cold entries whose saved JSON contains ``needle``, oldest first. Blocking."""
        with self._lock, self._open() as handle:
            entries: list[HistoryEntry] = []
            for begin, end in self._spans:
                handle.seek(begin)
                data = handle.read(end - begin)
                if needle in data:
                    entries.append(_decode(data))
            return entries

    def _open(self) -> AbstractContextManager[IO[bytes]]:
        self._require_current()
        if self._source is not None:
            return nullcontext(self._source)
        return self._path.open("rb")

    def touched_by(self, events: Iterable[SessionEvent]) -> bool:
        """Whether applying ``events`` needs the cold entries: one changes or rewinds them."""
        for event in events:
            match event:
                case HistoryEntryAddedEvent(entry=entry) | HistoryEntryCompletedEvent(entry=entry):
                    if entry.id in self.ids:
                        return True
                case (
                    HistoryEntryPatchedEvent(entry_id=entry_id)
                    | HistoryEntryPatchedEncryptedEvent(entry_id=entry_id)
                ):
                    if entry_id in self.ids:
                        return True
                case HistoryRewoundEvent(from_index=from_index):
                    # A rewind that removes a cold Turn starts at or before one of the Turn's
                    # entries, which are all cold.
                    if from_index <= self.last_index:
                        return True
                case (
                    TurnStartedEvent(turn=turn)
                    | TurnUpdatedEvent(turn=turn)
                    | TurnTerminatedEvent(turn=turn)
                    | SessionUsageUpdatedEvent(turn=turn)
                ):
                    if turn is not None and turn.id in self._turn_positions:
                        return True
                case _:
                    pass
        return False

    def save_with(self, path: Path, record_json: bytes, *, fsync: bool = True) -> None:
        """Replace ``path`` with ``record_json``, the cold entries first in its history and the
        cold Turns first among its Turns.

        Refused for a read-only instance (one that holds the file its spans index open): the
        file at its path may no longer be that file.

        ``record_json`` holds the resident ones only. The cold ones are copied from the
        current file, which is closed before the replace, as Windows requires.
        """
        if self._source is not None:
            raise ValueError("The cold entries of a read-only read cannot be saved")
        history_at = _items_start(record_json, _HISTORY_PATH)
        if history_at is None:
            raise ValueError("The read model has no history to keep the cold entries in")
        regions = [(history_at, self._spans)]
        if self._turn_spans:
            turns_at = _items_start(record_json, _TURNS_PATH)
            if turns_at is None or turns_at < history_at:
                raise ValueError("The read model has no Turns to keep the cold Turns in")
            regions.append((turns_at, self._turn_spans))
        with self._lock:

            def write(handle: IO[bytes]) -> None:
                done = 0
                with self._path.open("rb") as source:
                    for at, spans in regions:
                        handle.write(record_json[done:at])
                        done = at
                        _copy_range(source, handle, spans[0][0], spans[-1][1])
                        handle.write(_separator(record_json, at))
                handle.write(record_json[done:])

            replace_file_with(path, write, fsync=fsync)
            moved = 0
            moved_spans: list[list[tuple[int, int]]] = []
            for at, spans in regions:
                shift = at + moved - spans[0][0]
                moved_spans.append([(begin + shift, end + shift) for begin, end in spans])
                moved += spans[-1][1] - spans[0][0] + len(_separator(record_json, at))
            self._spans = moved_spans[0]
            if len(moved_spans) > 1:
                self._turn_spans = moved_spans[1]
            self._path = path


def _separator(record_json: bytes, at: int) -> bytes:
    """What follows the cold items spliced at ``at``: a comma unless no resident item does."""
    return b"" if record_json[at : at + 1] == b"]" else b","


def _copy_range(source: BufferedReader, handle: IO[bytes], first: int, last: int) -> None:
    source.seek(first)
    _copy_bytes(source, handle, last - first)


def _copy_bytes(source: BufferedReader, handle: IO[bytes], count: int) -> None:
    """Copy the next ``count`` bytes of ``source`` to ``handle`` through one buffer: a read of a
    new megabyte per chunk, once per commit, churns the allocator by the size of the file."""
    buffer = bytearray(min(_COPY_CHUNK, count))
    view = memoryview(buffer)
    remaining = count
    while remaining:
        filled = source.readinto(view[: min(len(buffer), remaining)])
        if not filled:
            raise ValueError("The saved read model changed under its writer")
        handle.write(view[:filled])
        remaining -= filled


def load_resident_snapshot[SnapshotT: BaseModel](
    model: type[SnapshotT],
    path: Path,
    budget: int,
    *,
    check_cold: bool = False,
    pin: bool = False,
) -> tuple[SnapshotT, ColdHistory] | None:
    """The read model at ``path`` with only its newest history entries within ``budget`` bytes,
    the Turns from the first one that has not ended, lists a resident entry, or is the newest, and
    what was left in the file (the oldest Turns before that one, which ended and list only
    entries left there); ``None`` when it should be read whole.

    It is read whole when its history fits the budget, when its saved Turn still runs (except in
    a read with ``check_cold``, which serves the Session as saved), when a Turn on disk is also in
    memory (or its ``turns`` key is written twice), or when its layout is not the one this build
    writes (compact JSON, each history entry an object with an ``id`` and an ``index`` of its own,
    indexes in order). Each fallback is logged with its reason, except in a read with
    ``check_cold``, which serves a request rather than an open and logs none. With
    ``check_cold``, each cold entry is also decoded, one at a time and kept by none, from the file
    this read mapped, so that a file with an entry that cannot be read is refused as a read of the
    whole file refuses it (a ``ColdHistoryUnreadableError``). With
    ``pin``, the cold entries are read from the file this read mapped, kept open until their
    ``retire``, so a save by another process that replaces the file does not change what they
    read. Blocking: call it from a worker thread.
    """
    token = _quiet.set(check_cold)
    try:
        return _load_resident_snapshot(model, path, budget, check_cold, pin)
    finally:
        _quiet.reset(token)


def _load_resident_snapshot[SnapshotT: BaseModel](
    model: type[SnapshotT], path: Path, budget: int, check_cold: bool, pin: bool
) -> tuple[SnapshotT, ColdHistory] | None:
    with (
        path.open("rb") as handle,
        mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ) as data,
    ):
        stat = os.fstat(handle.fileno())
        found = _indexed_history(stat, data)
        if found is None:
            return None
        start, end, spans = found
        if end - start <= budget:
            return None
        keep = len(spans)
        kept_bytes = 0
        while keep > 0 and kept_bytes + spans[keep - 1][1] - spans[keep - 1][0] <= budget:
            keep -= 1
            kept_bytes += spans[keep][1] - spans[keep][0]
        if keep == len(spans):
            # The newest entry alone exceeds the budget: it stays resident, the rest are cold.
            keep -= 1
        if keep == 0:
            return None
        identities = [_entry_identity(data, begin, end) for begin, end in spans[: keep + 1]]
        missing = next((n for n, identity in enumerate(identities) if identity is None), None)
        if missing is not None:
            _warn("cold_history_entry_identity_not_found", path=str(path), position=missing)
            return None
        ids = [identity[0] for identity in identities if identity is not None]
        indexes = [identity[1] for identity in identities if identity is not None]
        if any(previous >= current for previous, current in pairwise(indexes)):
            _warn("cold_history_indexes_not_increasing", path=str(path))
            return None
        resident = data[:start] + data[spans[keep][0] : end]
        left = cold_turns_of(data, end, frozenset(ids[:keep]))
        if left is None:
            resident += data[end:]
            turn_spans: list[tuple[int, int]] = []
            turn_ids: list[str] = []
            turns_end = 0
        else:
            turns_start, turns_end, turn_spans, turn_ids = left
            # The next Turn follows the last cold one and its comma.
            resident += data[end:turns_start] + data[turn_spans[-1][1] + 1 : turns_end]
            resident += data[turns_end:]
        snapshot = validate_saved_state(model, resident)
        state = getattr(snapshot, "state", None)
        # A request's read serves the Session as saved, a Turn still running or not.
        running = state is not None and state.active_turn_id is not None and not check_cold
        if state is None or running or state.history is None:
            return None
        if state.history.items[0].id != ids[keep]:
            _warn("cold_history_resident_start_mismatch", path=str(path))
            return None
        # A record with its "turns" key twice reads as the last one, which is not the Turns the
        # cut was made on.
        if turn_ids and (
            state.turns is None
            or not {turn.id for turn in state.turns.items}.isdisjoint(turn_ids)
            or _turns_key_repeats(data, turns_end)
        ):
            _warn("cold_history_resident_turns_mismatch", path=str(path))
            return None
        if check_cold and not _checked(stat, keep):
            for begin, finish in spans[:keep]:
                _decode(data[begin:finish])
            for begin, finish in turn_spans:
                _decode_turn(data[begin:finish])
            _remember_checked(stat, keep)
        source = os.fdopen(os.dup(handle.fileno()), "rb") if pin else None
    return snapshot, ColdHistory(
        path,
        list(spans[:keep]),
        ids[:keep],
        indexes[:keep],
        turn_spans=turn_spans,
        turn_ids=turn_ids,
        source=source,
    )


def _version_of(stat: os.stat_result) -> tuple[_FileVersion, bool]:
    """The version of the file ``stat`` describes, and whether it is settled: old enough that a
    newer save cannot look the same. A file with no inode number (some filesystems assign none)
    has no version, as in ``load_fresh_summary``."""
    version = (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
    # Where the change time is the creation time (Windows), a rewrite in place does not move it.
    settled = (
        sys.platform != "win32"
        and stat.st_ino != 0
        and time.time_ns() - stat.st_mtime_ns >= SETTLE_NS
    )
    return version, settled


def _checked(stat: os.stat_result, count: int) -> bool:
    version, _settled = _version_of(stat)
    with _index_cache_lock:
        if _checked_cache.get(version, -1) < count:
            return False
        _checked_cache.move_to_end(version)
        return True


def _remember_checked(stat: os.stat_result, count: int) -> None:
    version, settled = _version_of(stat)
    if not settled:
        return
    with _index_cache_lock:
        _checked_cache[version] = max(count, _checked_cache.get(version, 0))
        _checked_cache.move_to_end(version)
        while len(_checked_cache) > _CHECKED_CACHE_SIZE:
            _checked_cache.popitem(last=False)


def _indexed_history(stat: os.stat_result, data: mmap.mmap) -> _Spans | None:
    """``_history_spans`` of ``data``, the file ``stat`` describes, scanned once per version of
    that file."""
    version, settled = _version_of(stat)
    if settled:
        with _index_cache_lock:
            cached = _index_cache.get(version)
            if cached is not None:
                _index_cache.move_to_end(version)
                return cached
    found = _history_spans(data)
    if found is None:
        return None
    start, end, spans = found
    indexed = (start, end, tuple(spans))
    if settled:
        with _index_cache_lock:
            _index_cache[version] = indexed
            while len(_index_cache) > _INDEX_CACHE_SIZE:
                _index_cache.popitem(last=False)
    return indexed


def _entry_identity(data: bytes | mmap.mmap, begin: int, end: int) -> tuple[str, int] | None:
    """The ``id`` and ``index`` of the history entry saved from ``begin`` to ``end``, whatever
    the order of its fields: most kinds save them first, a few save others before them. The
    first of each wins."""
    head = _ENTRY_HEAD.match(data, begin)
    if head is not None:
        return json.loads(head.group(1)), int(head.group(2))
    depth = 0
    entry_id: str | None = None
    index: int | None = None
    for token in _TOKEN.finditer(data, begin, end):
        char = data[token.start()]
        if char == ord('"'):
            if depth != 1 or data[token.end() : token.end() + 1] != b":":
                continue
            if token.group() == b'"id"':
                value = _ID_VALUE.match(data, token.end())
                if value is not None and entry_id is None:
                    entry_id = json.loads(value.group(1))
            elif token.group() == b'"index"':
                value = _INDEX_VALUE.match(data, token.end())
                if value is not None and index is None:
                    index = int(value.group(1))
            if entry_id is not None and index is not None:
                return entry_id, index
        elif char in (ord("{"), ord("[")):
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                return None
    return None


def _items_start(
    data: bytes | mmap.mmap,
    path_to_items: tuple[bytes | None, ...],
    *,
    begin: int = 0,
    inside: tuple[bytes | None, ...] = (),
) -> int | None:
    """The offset after the ``[`` of the array at ``path_to_items`` in the read model, or
    ``None``. The walk starts at ``begin``, which is inside the objects ``inside`` names.

    Found by position in the JSON, not by its text: a look-alike in the Session's definition
    (a tool schema, a completion option) is not the history. The definition comes first, so
    the walk reads it token by token: about 1 ms for the 130 KB a real Session's definition
    takes, against 0.03 ms for a text search.
    """
    path: list[bytes | None] = list(inside)
    key: bytes | None = None
    for token in _TOKEN.finditer(data, begin):
        char = data[token.start()]
        if char == ord('"'):
            if data[token.end() : token.end() + 1] == b":":
                key = data[token.start() : token.end()]
            continue
        if char in (ord("{"), ord("[")):
            path.append(key)
            key = None
            if char == ord("[") and tuple(path) == path_to_items:
                return token.end()
            continue
        if path:
            path.pop()
        key = None
    return None


def _history_items_start(data: bytes | mmap.mmap) -> int | None:
    """The offset after the ``[`` of ``state.history.items`` in the read model, or ``None``."""
    return _items_start(data, _HISTORY_PATH)


def _history_spans(data: mmap.mmap) -> tuple[int, int, list[tuple[int, int]]] | None:
    """The start and end of the read model's history items, and each item's span; ``None`` when
    the history is not a compact array of objects or arrays, or not there at all."""
    start = _history_items_start(data)
    return None if start is None else _array_spans(data, start)


def cold_turns_of(
    data: mmap.mmap, history_end: int, cold_ids: frozenset[str]
) -> tuple[int, int, list[tuple[int, int]], list[str]] | None:
    """The start and end of the read model's Turn items, and the spans and IDs of the oldest
    Turns to leave in the file: the ones, in order, that ended and list only entries in
    ``cold_ids``, each with an ID of its own. The newest Turn always stays resident. ``None``
    when there is none to leave.

    A Turn is read to tell, so the walk stops at the first one that has a resident entry.
    """
    start = _items_start(data, _TURNS_PATH, begin=history_end, inside=_HISTORY_PATH)
    found = None if start is None else _array_spans(data, start)
    if found is None:
        return None
    start, end, spans = found
    ids: list[str] = []
    seen: set[str] = set()
    for begin, stop in spans[:-1]:
        try:
            turn = json.loads(data[begin:stop])
            turn_id = turn["id"]
            entry_ids = turn["historyEntryIds"]
            if (
                not isinstance(turn_id, str)
                or turn_id in seen
                or turn["status"] != "terminated"
                or not cold_ids.issuperset(entry_ids)
            ):
                break
        except (KeyError, TypeError, ValueError):
            break
        ids.append(turn_id)
        seen.add(turn_id)
    return (start, end, spans[: len(ids)], ids) if ids else None


def _turns_key_repeats(data: mmap.mmap, items_end: int) -> bool:
    """Whether ``state`` has a second ``turns`` key, or its Turns a second ``items`` key, after the
    items array whose ``]`` is at ``items_end``. The walk ends with ``state``. Keys are read as
    the compact JSON this build writes, as the layout this loader accepts is."""
    depth, in_turns = 2, True  # inside state.turns
    for token in _TOKEN.finditer(data, items_end + 1):
        char = data[token.start()]
        if char == ord('"'):
            if data[token.end() : token.end() + 1] == b":" and (
                (depth == 1 and token.group() == b'"turns"')
                or (in_turns and depth == 2 and token.group() == b'"items"')
            ):
                return True
            continue
        depth += 1 if char in b"{[" else -1
        if depth == 1:
            in_turns = False
        if depth == 0:
            return False
    return False


def _array_spans(data: mmap.mmap, start: int) -> tuple[int, int, list[tuple[int, int]]] | None:
    depth = 0
    spans: list[tuple[int, int]] = []
    item_start = start
    # Where the last item ended: only its separator may lie between it and the next token. A
    # scalar item (``null``, a number, a boolean) is no token and would lie there.
    cursor = start
    for token in _TOKEN.finditer(data, start):
        char = data[token.start()]
        if char == ord('"'):
            if depth == 0:
                return _foreign_layout("a string item")
            continue
        if char in (ord("{"), ord("[")):
            if depth == 0:
                if data[cursor : token.start()] != (b"," if spans else b""):
                    return _foreign_layout("a scalar item")
                item_start = token.start()
            depth += 1
            continue
        if depth == 0:
            if data[cursor : token.start()] != b"":
                return _foreign_layout("a scalar item")
            return start, token.start(), spans
        depth -= 1
        if depth == 0:
            spans.append((item_start, token.end()))
            cursor = token.end()
    return None


def strip_history_items(data: bytes | mmap.mmap, *, max_bytes: int | None = None) -> bytes | None:
    """Return ``data`` with ``state.history.items`` emptied to ``[]``, or ``None`` if absent.

    Built on ``_history_items_start`` and a plain bracket-depth scan so arbitrarily large history
    arrays are skipped even during active Turns. Raises ``ValueError`` before slicing when
    ``max_bytes`` is set and the non-history bytes would exceed it.
    """
    start = _history_items_start(data)
    if start is None:
        return None
    depth = 0
    for token in _TOKEN.finditer(data, start):
        char = data[token.start()]
        if char == ord('"'):
            continue
        if char in (ord("{"), ord("[")):
            depth += 1
        elif depth == 0:
            if char != ord("]"):
                return None
            end = token.start()
            if max_bytes is not None and start + (len(data) - end) > max_bytes:
                raise ValueError("Non-history snapshot metadata exceeds max_bytes")
            return data[:start] + data[end:]
        else:
            depth -= 1
    return None


_STREAM_JSON_OUTSIDE = re.compile(rb'["\[\]{}]')
_STREAM_JSON_IN_STRING = re.compile(rb'["\\]')


def strip_history_items_from_fd(
    fd: int,
    *,
    max_bytes: int | None = None,
    chunk_size: int = _COPY_CHUNK,
) -> bytes | None:
    """Stream-read ``fd`` from offset 0 with ``state.history.items`` emptied to ``[]``.

    Reads in bounded chunks without ``mmap`` so Windows readers neither map the file (blocking
    concurrent atomic replacement) nor allocate memory for arbitrarily large history arrays.
    Raises ``ValueError`` as soon as non-history bytes exceed ``max_bytes`` when set. Returns
    ``None`` when ``state.history.items`` is absent or malformed.
    """
    head_step = min(_HEAD_CHUNK, chunk_size)
    head = bytearray()
    start: int | None = None
    while True:
        to_read = min(head_step, max_bytes - len(head) + 1) if max_bytes is not None else head_step
        chunk = os.read(fd, max(1, to_read))
        if not chunk:
            break
        head.extend(chunk)
        start = _history_items_start(bytes(head))
        if start is not None:
            break
        if max_bytes is not None and len(head) > max_bytes:
            raise ValueError("Non-history snapshot metadata exceeds max_bytes")
        head_step *= _HEAD_GROWTH
    if start is None:
        return None
    if max_bytes is not None and start > max_bytes:
        raise ValueError("Non-history snapshot metadata exceeds max_bytes")

    prefix = bytes(head[:start])
    chunk = bytes(head[start:])
    depth = 0
    in_string = False
    escaped = False
    end_tail: bytearray | None = None

    while True:
        pos = 0
        chunk_len = len(chunk)
        while pos < chunk_len:
            if in_string:
                if escaped:
                    escaped = False
                    pos += 1
                    continue
                match = _STREAM_JSON_IN_STRING.search(chunk, pos)
                if match is None:
                    break
                if chunk[match.start()] == ord("\\"):
                    escaped = True
                else:
                    in_string = False
                pos = match.start() + 1
            else:
                match = _STREAM_JSON_OUTSIDE.search(chunk, pos)
                if match is None:
                    break
                byte = chunk[match.start()]
                if byte == ord('"'):
                    in_string = True
                    pos = match.start() + 1
                elif byte in (ord("{"), ord("[")):
                    depth += 1
                    pos = match.start() + 1
                elif depth == 0:
                    if byte != ord("]"):
                        return None
                    end_tail = bytearray(chunk[match.start() :])
                    break
                else:
                    depth -= 1
                    pos = match.start() + 1
        if end_tail is not None:
            break
        chunk = os.read(fd, chunk_size)
        if not chunk:
            return None

    if max_bytes is not None and len(prefix) + len(end_tail) > max_bytes:
        raise ValueError("Non-history snapshot metadata exceeds max_bytes")
    while more := os.read(fd, chunk_size):
        end_tail.extend(more)
        if max_bytes is not None and len(prefix) + len(end_tail) > max_bytes:
            raise ValueError("Non-history snapshot metadata exceeds max_bytes")
    return prefix + bytes(end_tail)


_HEAD_CHUNK = 1 << 16
_HEAD_GROWTH = 4
_HEAD_LIMIT = 16 << 20
_TAIL = 64
_JSON_SPACE = b" \t\r\n"


def read_session_head(path: Path) -> tuple[str, bytes] | None:
    """The ``sessionId`` and the JSON text of ``state.session`` of the read model at ``path``,
    from the head of the file alone; ``None`` when they are not found there.

    This build saves the Session before the history, so the head up to the start of the history
    items holds it: the walk reads the first 64 KiB, and more (four times as much each time, up
    to 16 MiB) until it finds where the history items begin, then parses that head closed after
    an empty history, as the whole read does, so a key repeated before the history resolves as it
    resolves it (the last one wins; a key repeated after the history is not seen). It
    is ``None`` when the file cannot be read, does not begin with ``{`` or end with ``}`` (almost
    every cut, zero-filled or prefixed file), comes back shorter than asked for before the
    history items are found (a file truncated while it is read, or without a history), is not in
    that layout or holds no history items in its first 16 MiB: the caller then reads the whole
    file, which says what is wrong with it. The history is found by position in the JSON, not by
    its text, so a look-alike in the Session's definition is not the history. Nothing after the
    start of the history is read but the file's last bytes: damage inside the history is not
    seen. The history is never parsed, scanned or mapped. Blocking.
    """
    try:
        with path.open("rb") as handle:
            size = os.fstat(handle.fileno()).st_size
            handle.seek(max(size - _TAIL, 0))
            if not handle.read().rstrip(_JSON_SPACE).endswith(b"}"):
                return None
            length = _HEAD_CHUNK
            while True:
                handle.seek(0)
                data = handle.read(length)
                if not data.lstrip(_JSON_SPACE).startswith(b"{"):
                    return None
                start = _history_items_start(data)
                if start is not None:
                    break
                if len(data) < length or len(data) >= _HEAD_LIMIT:
                    return None
                length *= _HEAD_GROWTH
    except OSError:
        return None
    try:
        head = json.loads(data[:start] + b"]}}}")
        session_id = head["sessionId"]
        session = head["state"]["session"]
        text = json.dumps(session).encode()
    except (ValueError, KeyError, TypeError, RecursionError):
        return None
    return (session_id, text) if isinstance(session_id, str) else None


def _foreign_layout(reason: str) -> None:
    _warn("cold_history_layout_not_read", reason=reason)


def _warn(event: str, **fields: object) -> None:
    if not _quiet.get():
        logger.warning(event, **fields)


__all__ = [
    "ColdHistory",
    "ColdHistoryRetiredError",
    "load_resident_snapshot",
    "read_session_head",
    "strip_history_items",
    "strip_history_items_from_fd",
]
