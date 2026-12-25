"""RowLog: an outbox's row files (`<outbox>/wal/`), read: which queue's rows are not in line yet, and whose key they need.
With no such folder every question costs one failed listing."""

from __future__ import annotations

import os
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from probe.sdk.delivery.journal.row_log import row_file, waits
from probe.sdk.delivery.journal.row_log.landed import LandedMarks
from probe.sdk.delivery.journal.row_log.row_file import FrameKind, RowFile, UnreadableRows, get_queue_name

FOLDER = "wal"
#: Its own lock, never the uploads' (`Journal.promote_lease`). Taken before the append lock, never while holding it.
PROMOTION_LOCK = ".promote.lock"
#: What a damaged file nobody writes any more is renamed to: kept for a person, no reader takes it.
DAMAGED_SUFFIX = ".damaged"
#: A file still being set up (`.<name>.new`) this long after a crash holds nothing.
STALE_SETUP_S = 3600.0


@dataclass
class UnlandedRows:
    """Rows of one file that share an envelope and are not in line yet."""

    path: Path
    #: The op they go in, with no points.
    op: dict
    count: int
    #: When the first was logged (epoch seconds).
    since: float
    #: Where in the file the first starts and the last ends.
    start: int = 0
    end: int = 0


class RowLog:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.folder = self.root / FOLDER

    def list_files(self, suffix: str = row_file.SUFFIX) -> list[Path]:
        """The row files (or the waits), by name. Raises OSError for a folder that is there and cannot be listed."""
        try:
            names = os.listdir(self.folder)
        except FileNotFoundError:
            return []
        return [self.folder / name for name in sorted(names) if name.endswith(suffix) and not name.startswith(".")]

    def has_files(self) -> bool:
        """Whether there is a row file, or an op waiting for one: one listing."""
        try:
            names = os.listdir(self.folder)
        except FileNotFoundError:
            return False
        return any(name.endswith((row_file.SUFFIX, waits.SUFFIX)) and not name.startswith(".") for name in names)

    def has_setup(self) -> bool:
        """Whether a process is making its row file now: it may be any queue's."""
        try:
            with os.scandir(self.folder) as entries:
                return any(is_setup(entry.name) and time.time() - entry.stat().st_mtime <= STALE_SETUP_S for entry in entries)
        except FileNotFoundError:
            return False


def is_setup(name: str) -> bool:
    return name.startswith(".") and name.endswith(row_file.SUFFIX + ".new")


def find_row_log(queue_dir: str | Path) -> tuple[RowLog, str] | None:
    """The row log that may hold rows of the queue at ``queue_dir``, and how a row file names that queue. None for a
    receipt namespace, whose writes are never rows."""
    from probe.sdk.delivery.ops.ops import CREDENTIAL_NAMESPACE, DELIVERY_NAMESPACE

    path = Path(queue_dir)
    if path.name == DELIVERY_NAMESPACE:
        return None
    root = path.parent.parent if path.parent.name == CREDENTIAL_NAMESPACE else path
    return RowLog(root), get_queue_name(path, root)


def follow_rows(
    journal: Any, op: dict, before_write: Callable[[], None] | None = None, *, is_bounded: bool,
) -> Callable[[], None] | None:
    """What ``journal`` runs under its append lock before ``op``'s file is there, so the op lands behind every row logged
    before it (`following.py`, loaded only here: the service never queues). ``before_write`` alone with no row file."""
    found = find_row_log(journal.dir)
    try:
        if found is None or not found[0].list_files():
            return before_write
    except PermissionError:
        return before_write  # not this machine user's: no landing here puts one behind the op either
    except OSError:
        pass  # an error that may pass: the rows this process knows of still go first
    from probe.sdk.delivery.journal.row_log.following import place_behind_rows

    return place_behind_rows(journal, op, before_write, is_bounded=is_bounded)


def holds_row_file(queue_dir: str | Path) -> bool:
    """Whether the queue still needs its key and its folder for rows: a file of a live process, even empty, rows not in
    line yet, or a file that cannot be read here (a newer release's, no permission). Never raises."""
    found = find_row_log(queue_dir)
    if found is None:
        return False
    log, queue = found
    try:
        paths = log.list_files()
        if not paths:
            return log.has_setup()
        marks = LandedMarks.load(log.folder)
        return any(_is_held_by(path, queue, marks) for path in paths) or log.has_setup()
    except OSError:
        return True


def list_damaged_files(queue_dir: str | Path) -> list[Path]:
    """The damaged row files put aside in the outbox at ``queue_dir`` (none in a credential queue)."""
    try:
        return RowLog(queue_dir).list_files(DAMAGED_SUFFIX)
    except OSError:
        return []


def _is_held_by(path: Path, queue: str, marks: LandedMarks) -> bool:
    try:
        with RowFile(path) as file:
            is_mine = queue in (file.header.queue, row_file.ROOT_QUEUE)  # the outbox's own folder holds every file
            return is_mine and (file.is_owned or file.is_newer or has_unlanded_row(file, marks))
    except FileNotFoundError:
        return False  # landed and deleted meanwhile
    except UnreadableRows:
        return queue == row_file.ROOT_QUEUE  # no key could send it


def has_unlanded_row(file: RowFile, marks: LandedMarks) -> bool:
    return next(_read_unlanded_frames(file, marks), None) is not None


def _read_unlanded_frames(file: RowFile, marks: LandedMarks) -> "Iterator[row_file.Frame]":
    mark = marks.files.get(file.name)
    start = marks.get_done(file.name, file.begin)
    for held_start, held_end in [*(mark.spans if mark is not None else []), [None, None]]:
        for frame in file.read_frames(start, held_start, should_check=False):
            if frame.kind == FrameKind.ROW:
                yield frame
        start = held_end


def has_orphan_rows(queue_dir: str | Path) -> bool:
    """Whether a process that is gone left rows of the queue that are not in line: work a drain must start for, and can
    do (a newer release's file is not). Never raises."""
    found = find_row_log(queue_dir)
    if found is None:
        return False
    log, queue = found
    try:
        paths = log.list_files()
        marks = LandedMarks.load(log.folder) if paths else None
    except OSError:
        return False
    for path in paths:
        try:
            with RowFile(path) as file:
                if file.header.queue == queue and not file.is_owned and not file.is_newer and has_unlanded_row(file, marks):
                    return True
        except (OSError, UnreadableRows):
            continue
    return False


def read_unlanded_rows(
    queue_dir: str | Path, run_ref: str | None = None, *, is_every_queue: bool = False,
) -> tuple[list[UnlandedRows], list[str]]:
    """(the queue's rows not in line yet, its process alive or gone, with ``run_ref`` that run's alone; the files that
    cannot be read here, of any run). ``is_every_queue``: the whole outbox's. Never raises."""
    rows: list[UnlandedRows] = []
    unreadable: list[str] = []
    found = find_row_log(queue_dir)
    if found is None:
        return rows, unreadable
    log, queue = found
    try:
        paths = log.list_files()
    except OSError:
        return rows, [str(log.folder)]
    marks = LandedMarks.load(log.folder) if paths else None
    for path in paths:
        try:
            with RowFile(path) as file:
                if file.header.queue != queue and not is_every_queue:
                    continue
                if file.is_newer:
                    unreadable.append(str(path))
                    continue
                rows += _count_by_envelope(file, marks)
        except FileNotFoundError:
            continue
        except (OSError, UnreadableRows):
            unreadable.append(str(path))
    return [one for one in rows if run_ref is None or one.op.get("run_ref") == run_ref], unreadable


def list_unlanded_ops(queue_dir: str | Path, run_ref: str | None = None) -> list[tuple[Path, dict]]:
    """(its file, the op it goes in without its points) of each row not in line yet, as `Journal.pending` lists ops."""
    return [(one.path, one.op) for one in read_unlanded_rows(queue_dir, run_ref)[0] for _ in range(one.count)]


def _count_by_envelope(file: RowFile, marks: LandedMarks) -> list[UnlandedRows]:
    by_number: dict[int, UnlandedRows] = {}
    offsets: dict[int, int] | None = None
    for frame in _read_unlanded_frames(file, marks):
        number, clock = file.read_row_facts(frame)
        known = by_number.get(number)
        if known is None:
            offsets = offsets if offsets is not None else find_envelopes(file, marks)
            if number not in offsets:
                raise UnreadableRows(f"a row names envelope {number}, which is not there")
            op = file.read_envelope(offsets[number])[1]
            known = by_number[number] = UnlandedRows(file.path, op, 0, file.header.get_wall_time(clock), frame.start)
        known.count += 1
        known.end = frame.end
    return list(by_number.values())


def find_envelopes(file: RowFile, marks: LandedMarks) -> dict[int, int]:
    """Envelope number -> where it is: those a landing already met, then the ones after."""
    mark = marks.files.get(file.name)
    offsets = dict(mark.envelopes) if mark is not None else {}
    for frame in file.read_frames(marks.get_done(file.name, file.begin), should_check=False):
        if frame.kind == FrameKind.ENVELOPE:
            offsets[file.read_envelope(frame.start)[0]] = frame.start
    return offsets


def count_unlanded_rows(queue_dir: str | Path, run_ref: str | None = None) -> int:
    """How many rows of the queue (``run_ref``'s alone) are not in line yet; a file that cannot be read here counts as
    one. Never raises."""
    rows, unreadable = read_unlanded_rows(queue_dir, run_ref)
    return sum(one.count for one in rows) + len(unreadable)


def is_landed(marks: LandedMarks, present: set[str], files: dict[str, int]) -> bool:
    """Whether each row file in ``files`` is in line up to its position: one not in ``present`` any more is, all of it."""
    return all(marks.get_done(name, 0) >= end or name not in present for name, end in files.items())


def get_landed_check(journal: Any) -> Callable[[Path, dict], bool]:
    """Whether the op at a path in ``journal``'s queue may go: the rows it follows are in line, its own process's
    (`is_landed`) and, once a landing took its marker away, any other's from before it. Against the row files, the
    markers and the queue as they are now, read before the caller reads its queue: rows landed later are in nothing the
    caller saw, so an op queued since waits for the next look."""
    log = RowLog(journal.outbox_root)
    try:
        has_folder = os.path.isdir(log.folder)
        queued = {path.name for path in journal.ops_dir.iterdir()} if has_folder else set()
        waiting = {wait.path.name for wait in list_waits(log)} if has_folder else set()
        present = {path.name for path in log.list_files()} if has_folder else set()
    except OSError:
        return lambda path, op: not waits.get_awaited_rows(op)  # nobody knows: it waits
    marks = LandedMarks.load(log.folder) if present else LandedMarks()

    def check(path: Path, op: dict) -> bool:
        files = waits.get_awaited_rows(op)
        if not files:
            return True
        if not has_folder:
            return not os.path.isdir(log.folder)
        marker = log.folder / f"{op.get('op_id')}{waits.SUFFIX}"
        return (path.name in queued and marker.name not in waiting and waits.RowWait.load(marker) is None
                and is_landed(marks, present, files))

    return check


def list_waits(log: RowLog) -> list[waits.RowWait]:
    """The ops waiting for rows, first in line first."""
    found = [wait for path in log.list_files(waits.SUFFIX) if (wait := waits.RowWait.load(path)) is not None]
    return sorted(found, key=lambda wait: wait.queue_filename)
