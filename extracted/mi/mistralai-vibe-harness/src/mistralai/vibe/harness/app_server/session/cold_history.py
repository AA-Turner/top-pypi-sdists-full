"""The history entries a reopened Session leaves in its saved read model.

With a resident history budget (``LocalSessionResidencyPolicy.resident_history_bytes``), a
reopen parses only the newest history entries of ``<stem>.record.json`` that fit the budget.
The older entries stay in the file: their byte spans, IDs and indexes are kept, a page that
reaches them reads them back, and a save copies their bytes from the previous file instead of
encoding them again. A Session whose saved Turn still runs reads its whole history.
"""

import json
import mmap
import os
import re
import sys
import threading
import time
from collections import OrderedDict
from collections.abc import Iterable
from contextvars import ContextVar
from io import BufferedReader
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
)
from .models.history import HistoryEntry, HistoryEntryAdapter

logger = get_logger(__name__)

_TOKEN = re.compile(JSON_STRING_PATTERN + rb"|[\[\]{}]")
_HISTORY_PATH = (None, b'"state"', b'"history"', b'"items"')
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


class ColdHistory:
    """The oldest history entries of a saved read model, left in its file.

    The spans index the current ``<stem>.record.json``. A save that splices them into a new
    file moves the spans with it, under the same lock as the reads, so a read never meets a
    file its spans do not index.
    """

    def __init__(
        self, path: Path, spans: list[tuple[int, int]], ids: list[str], indexes: list[int]
    ) -> None:
        self._lock = threading.Lock()
        self._retired = False
        self._path = path
        self._spans = spans
        self.ids = frozenset(ids)
        self._positions = frozenset(zip(ids, indexes, strict=True))
        self.last_index = indexes[-1]

    @property
    def count(self) -> int:
        return len(self._spans)

    def holds(self, entry_id: str, index: int) -> bool:
        """Whether an entry with this ID sits at this index among the cold entries."""
        return (entry_id, index) in self._positions

    def retire(self) -> None:
        """Stop serving reads, once the reads under way are done. Blocking."""
        with self._lock:
            self._retired = True

    def _require_current(self) -> None:
        if self._retired:
            raise ColdHistoryRetiredError

    def entries(
        self, start: int = 0, stop: int | None = None, *, keep_unknown_fields: bool = False
    ) -> list[HistoryEntry]:
        """The cold entries from ``start`` to ``stop``, oldest first. Blocking."""
        with self._lock, self._open() as handle:
            entries: list[HistoryEntry] = []
            for begin, end in self._spans[start:stop]:
                handle.seek(begin)
                entries.append(
                    _decode(handle.read(end - begin), keep_unknown_fields=keep_unknown_fields)
                )
            return entries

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

    def _open(self) -> IO[bytes]:
        self._require_current()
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
                    if from_index <= self.last_index:
                        return True
                case _:
                    pass
        return False

    def save_with(self, path: Path, record_json: bytes, *, fsync: bool = True) -> None:
        """Replace ``path`` with ``record_json``, the cold entries first in its history.

        ``record_json`` holds the resident entries only. The cold entries are copied from the
        current file, which is closed before the replace, as Windows requires.
        """
        at = _history_items_start(record_json)
        if at is None:
            raise ValueError("The read model has no history to keep the cold entries in")
        separator = b"" if record_json[at : at + 1] == b"]" else b","
        with self._lock:
            first, last = self._spans[0][0], self._spans[-1][1]

            def write(handle: IO[bytes]) -> None:
                handle.write(record_json[:at])
                with self._path.open("rb") as source:
                    source.seek(first)
                    _copy_bytes(source, handle, last - first)
                handle.write(separator)
                handle.write(record_json[at:])

            replace_file_with(path, write, fsync=fsync)
            shift = at - first
            self._spans = [(begin + shift, end + shift) for begin, end in self._spans]
            self._path = path


def _copy_bytes(source: BufferedReader, handle: IO[bytes], count: int) -> None:
    """Copy the next ``count`` bytes of ``source`` to ``handle`` through one buffer: a read of a
    new megabyte per chunk, once per commit, churns the allocator by the size of the file."""
    buffer = bytearray(min(_COPY_CHUNK, count) or 1)
    view = memoryview(buffer)
    remaining = count
    while remaining:
        filled = source.readinto(view[: min(len(buffer), remaining)])
        if not filled:
            raise ValueError("The saved read model changed under its writer")
        handle.write(view[:filled])
        remaining -= filled


def load_resident_snapshot[SnapshotT: BaseModel](
    model: type[SnapshotT], path: Path, budget: int, *, check_cold: bool = False
) -> tuple[SnapshotT, ColdHistory] | None:
    """The read model at ``path`` with only its newest history entries within ``budget`` bytes,
    and the entries left in the file; ``None`` when it should be read whole.

    It is read whole when its history fits the budget, when its saved Turn still runs, or when
    its layout is not the one this build writes (compact JSON, each history entry an object with
    an ``id`` and an ``index`` of its own, indexes in order). Each fallback is logged with its
    reason, except in a read with ``check_cold``, which serves a request rather than an open and
    logs none. With ``check_cold``, each cold entry is also decoded, one at a time and kept by
    none, from the file this read mapped, so that a file with an entry that cannot be read is
    refused as a read of the whole file refuses it (a ``ColdHistoryUnreadableError``). Blocking:
    call it from a worker thread.
    """
    token = _quiet.set(check_cold)
    try:
        return _load_resident_snapshot(model, path, budget, check_cold)
    finally:
        _quiet.reset(token)


def _load_resident_snapshot[SnapshotT: BaseModel](
    model: type[SnapshotT], path: Path, budget: int, check_cold: bool
) -> tuple[SnapshotT, ColdHistory] | None:
    with (
        path.open("rb") as handle,
        mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ) as data,
    ):
        found = _indexed_history(os.fstat(handle.fileno()), data)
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
        if indexes != list(range(indexes[0], indexes[0] + len(indexes))):
            _warn("cold_history_indexes_not_consecutive", path=str(path))
            return None
        resident = data[:start] + data[spans[keep][0] : end] + data[end:]
        snapshot = validate_saved_state(model, resident)
        state = getattr(snapshot, "state", None)
        if state is None or state.active_turn_id is not None or state.history is None:
            return None
        if state.history.items[0].id != ids[keep]:
            _warn("cold_history_resident_start_mismatch", path=str(path))
            return None
        if check_cold:
            for begin, finish in spans[:keep]:
                _decode(data[begin:finish])
    return snapshot, ColdHistory(path, list(spans[:keep]), ids[:keep], indexes[:keep])


def _indexed_history(stat: os.stat_result, data: mmap.mmap) -> _Spans | None:
    """``_history_spans`` of ``data``, the file ``stat`` describes, scanned once per version of
    that file. A file with no inode number (some filesystems assign none) has no version, as in
    ``load_fresh_summary``."""
    version = (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
    # Where the change time is the creation time (Windows), a rewrite in place does not move it.
    settled = (
        sys.platform != "win32"
        and stat.st_ino != 0
        and time.time_ns() - stat.st_mtime_ns >= SETTLE_NS
    )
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


def _history_items_start(data: bytes | mmap.mmap) -> int | None:
    """The offset after the ``[`` of ``state.history.items`` in the read model, or ``None``.

    Found by position in the JSON, not by its text: a look-alike in the Session's definition
    (a tool schema, a completion option) is not the history. The definition comes first, so
    the walk reads it token by token: about 1 ms for the 130 KB a real Session's definition
    takes, against 0.03 ms for a text search.
    """
    path: list[bytes | None] = []
    key: bytes | None = None
    for token in _TOKEN.finditer(data):
        char = data[token.start()]
        if char == ord('"'):
            if data[token.end() : token.end() + 1] == b":":
                key = data[token.start() : token.end()]
            continue
        if char in (ord("{"), ord("[")):
            path.append(key)
            key = None
            if char == ord("[") and tuple(path) == _HISTORY_PATH:
                return token.end()
            continue
        if path:
            path.pop()
        key = None
    return None


def _history_spans(data: mmap.mmap) -> tuple[int, int, list[tuple[int, int]]] | None:
    """The start and end of the read model's history items, and each item's span; ``None`` when
    the history is not a compact array of objects or arrays, or not there at all."""
    start = _history_items_start(data)
    if start is None:
        return None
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


def _foreign_layout(reason: str) -> None:
    _warn("cold_history_layout_not_read", reason=reason)


def _warn(event: str, **fields: object) -> None:
    if not _quiet.get():
        logger.warning(event, **fields)


__all__ = ["ColdHistory", "ColdHistoryRetiredError", "load_resident_snapshot"]
