"""RowWriter: one process's row file, being written: one `os.write` a row, cut back when it falls short."""

from __future__ import annotations

import contextlib
import errno
import os
import time
import uuid
import weakref
from pathlib import Path
from typing import Any

from probe.foundation.durable.durable import fsync_directory
from probe.foundation.os_backend import os_backend as oscompat
from probe.foundation.os_backend.boot import get_boot_id
from probe.sdk.delivery.journal.hung_mount import claim_write
from probe.sdk.delivery.journal.row_log.row_file import SUFFIX, RowHeader, pack_envelope, pack_row, pack_start
from probe.sdk.delivery.journal.row_log.row_log import find_row_log
from probe.sdk.delivery.journal.spill.spill import SpillFolder

#: This process's open files: a forked child closes its copies, or a file would look owned for as long as the child lives.
_OPEN: "weakref.WeakSet[RowWriter]" = weakref.WeakSet()


class KeyNotKept(OSError):
    """The queue's key could not be saved: rows a killed process left could never be sent."""


class RowWriter:
    """An open row file. Its caller lets one thread in at a time. Holds a folder in the queue's `spill/` too: a worker
    from before row files then never reads the queue as spent while this process has rows for it."""

    def __init__(self, path: Path, descriptor: int, end: int, spill: SpillFolder) -> None:
        self.path = path
        self._descriptor = descriptor
        self._spill = spill
        #: Where the last whole row ends, and the header.
        self.end = self.begin = end
        #: A short write could not be cut back: nothing may follow it in this file.
        self.is_broken = False
        #: Each envelope in the file (its op as JSON) and its number.
        self._envelopes: dict[bytes, int] = {}
        _OPEN.add(self)

    @classmethod
    def open(cls, journal: Any) -> "RowWriter":
        """A new file for ``journal``'s rows, made under its append lock with its key kept: whoever deletes a key or a
        spent queue looks under that lock. Raises OSError, `KeyNotKept` among them."""
        found = find_row_log(journal.dir)
        if found is None:
            raise ValueError(f"{journal.dir} takes no rows")
        log, queue = found
        path = log.folder / f"{os.getpid()}-{uuid.uuid4().hex[:8]}{SUFFIX}"

        def make() -> tuple[int, int]:
            with journal._lock_append_bounded():
                if journal.key_keeper is not None:
                    journal.key_keeper()
                    _check_key_kept(journal)
                log.folder.mkdir(mode=0o700, exist_ok=True)
                header = RowHeader(queue, get_boot_id(), time.monotonic_ns(), time.time(),
                                   journal._producer_id, journal._producer_role)
                return _make_file(path, pack_start(header))

        journal._ensure()
        descriptor, end = journal._retry_if_folder_gone(make)
        try:
            _save_name(path, descriptor)
            writer = cls(path, descriptor, end, SpillFolder(journal.dir))
        except BaseException:
            _opening.discard(descriptor)  # first: once closed, its number may be another file's
            os.close(descriptor)
            raise
        _opening.discard(descriptor)  # `_OPEN` has its writer by now
        return writer

    def write(self, op: bytes, points: int, text: bytes) -> None:
        """One row: ``points`` points as ``text``, going in ``op`` (`RowSink`'s envelope), which is written ahead of its
        first row, in the same call. All of it is in the file, or nothing is and an OSError says why."""
        number = self._envelopes.get(op)
        envelope = b""
        if number is None:
            number = len(self._envelopes) + 1
            envelope = pack_envelope(number, op)
        data = envelope + pack_row(number, time.monotonic_ns(), points, text)
        claim_write()  # a `log()` whose caller already dropped it writes nothing from here
        self._append(data)
        self._envelopes[op] = number

    def _append(self, data: bytes) -> None:
        end = self.end
        try:
            written = os.write(self._descriptor, data)
            if written != len(data):
                raise OSError(errno.ENOSPC, "the row was cut short", str(self.path))
            self.end = end + written
        except BaseException:  # Ctrl-C right after the write too: the row is in the file and counted, or in neither
            self._cut_back()
            raise

    def _cut_back(self) -> None:
        try:
            os.ftruncate(self._descriptor, self.end)
        except OSError:
            self.is_broken = True

    def sync(self) -> None:
        os.fsync(self._descriptor)

    def is_in_place(self) -> bool:
        """Whether the file is still under its name: a deleted outbox takes the name, not this process's descriptor."""
        try:
            return os.stat(self.path).st_ino == os.fstat(self._descriptor).st_ino
        except FileNotFoundError:
            return False

    def copy_rows(self, other: "RowWriter", start: int) -> None:
        """``other``'s rows from ``start`` on, and every envelope they may name: its file is gone from the disk."""
        envelopes = b"".join(pack_envelope(number, op) for op, number in other._envelopes.items())
        self._append(envelopes + other._read(start, other.end))
        self._envelopes = dict(other._envelopes)

    def _read(self, start: int, end: int) -> bytes:
        parts = []
        while start < end:
            part = os.pread(self._descriptor, end - start, start)
            if not part:
                raise OSError(errno.EIO, "the row file is shorter than what was written", str(self.path))
            parts.append(part)
            start += len(part)
        return b"".join(parts)

    def close(self) -> None:
        """Let the file go: from here it is a gone process's, and whoever lands its last row deletes it."""
        _OPEN.discard(self)
        self._spill.release()
        os.close(self._descriptor)


#: Descriptors of files being made: no writer has them yet.
_opening: set[int] = set()
_fork_count = 0


def _open_new(path: Path) -> int:
    """A new file's descriptor that no forked child holds unknown to `_close_open_in_child`: a child's copy would keep the
    lock taken on it later, and with it the rows of this process once it is gone. A fork meanwhile: another try."""
    while True:
        forks = _fork_count
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_APPEND, 0o600)
        _opening.add(descriptor)
        if forks == _fork_count:
            return descriptor
        _close_unused(path, descriptor)


def _close_unused(path: Path, descriptor: int) -> None:
    _opening.discard(descriptor)
    os.close(descriptor)
    path.unlink(missing_ok=True)


def _count_fork() -> None:
    global _fork_count
    _fork_count += 1


def _close_open_in_child() -> None:
    """Closed, never unlocked: an unlock here would free the parent's lock too."""
    writers = list(_OPEN)
    for descriptor in _opening - {writer._descriptor for writer in writers}:
        with contextlib.suppress(OSError):  # the parent was closing it
            os.close(descriptor)
    for writer in writers:
        writer.close()
    _opening.clear()
    _OPEN.clear()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(before=_count_fork, after_in_child=_close_open_in_child)


def _check_key_kept(journal: Any) -> None:
    from probe.sdk.delivery.outbox.kept_key.kept_key import KeptKey

    kept = KeptKey.find(journal.dir)
    if kept is None or kept.load() is None:
        raise KeyNotKept(errno.EACCES, "the queue's key could not be saved", str(journal.dir))


def _save_name(path: Path, descriptor: int) -> None:
    """The file, its name and its folder's on the disk for good, before a row is in it: a row's own fsync saves its bytes
    only (`PROBE_OUTBOX_FSYNC=each`). Once a file, on the promoter's thread, not under the append lock."""
    os.fsync(descriptor)
    fsync_directory(path.parent)
    fsync_directory(path.parent.parent)


def _make_file(path: Path, start: bytes) -> tuple[int, int]:
    """(the descriptor, the length) of a new file that holds ``start``, locked by this process before it has its name."""
    setup = path.with_name(f".{path.name}.new")
    descriptor = _open_new(setup)
    try:
        oscompat.flock(descriptor, oscompat.LOCK_EX | oscompat.LOCK_NB)
        if os.write(descriptor, start) != len(start):
            raise OSError(errno.ENOSPC, "the row file's header was cut short", str(path))
        os.rename(setup, path)
    except BaseException:
        _close_unused(setup, descriptor)
        raise
    return descriptor, len(start)
