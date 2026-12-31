"""RowLander: puts every process's rows in line as ordinary queued ops, in the order they were logged, then marks them
landed. One at a time per outbox (`PROMOTION_LOCK`); a row is put in line once, whatever dies in between."""

from __future__ import annotations

import heapq
import json
import logging
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from probe.foundation.durable.durable import (
    SYNC_FILE, SYNC_FULL, AppendLockBusy, file_lock, fsync_directory, write_text_atomic,
)
from probe.foundation.os_backend.boot import get_boot_id, is_same_boot
from probe.generated.units import BYTES_PER_MIB
from probe.sdk.delivery.journal.row_log import waits
from probe.sdk.delivery.journal.row_log.landed import Cut, LandedMarks
from probe.sdk.delivery.journal.row_log.row_file import (
    ROOT_QUEUE, FrameKind, Row, RowFile, RowHeader, UnreadableRows, is_owned,
)
from probe.sdk.delivery.journal.row_log.row_log import (
    DAMAGED_SUFFIX, PROMOTION_LOCK, STALE_SETUP_S, RowLog, is_landed, is_setup, list_waits,
)
from probe.sdk.delivery.journal.row_log.row_ops import ROWS_KEY, pack_row_points

#: One op holds at most this much, what one merged POST may (`drain/coalesce.py`).
MAX_POINTS = 5_000
MAX_BYTES = 2 * BYTES_PER_MIB
#: Rows of many runs read but not in line yet: past this, all are put there.
MAX_HELD_BYTES = 32 * BYTES_PER_MIB
#: In an envelope: how many seconds the writer lets its rows wait for more (`drain/window.py`). None in it: whoever lands
#: them asks its own settings.
SEND_INTERVAL = "send_interval"
#: What an envelope never says for its rows: each op gets its own.
OWN_FIELDS = frozenset({"op_id", "enqueued_at", "send_after", "attempts", "last_error", "producer_id",
                         "producer_sequence", "queue_filename", ROWS_KEY, waits.AFTER_ROWS_KEY, SEND_INTERVAL})
#: Stands for the points while the op around them is dumped. Made up by each process, so nothing else in an op is it.
_HOLE = uuid.uuid4().hex
_log = logging.getLogger("probe.outbox")


class _NewWait(Exception):
    """An op that must follow rows of the draft was queued since the waits were read."""


@dataclass
class LandReport:
    """One landing: how many ops it put in line, whether it got to the end, and the files it had to leave."""

    landed: int = 0
    is_complete: bool = True
    #: Another landing soon does what this one could not: another process was at it, or an op waits for rows logged
    #: after this one's look.
    is_busy: bool = False
    #: Written by a newer release: kept for its worker.
    newer: list[str] = field(default_factory=list)
    unreadable: list[str] = field(default_factory=list)
    #: Of a process that is gone, damaged (a power cut): put aside under another name, what was whole in it is in line.
    damaged: list[str] = field(default_factory=list)
    #: How far each file is in line now.
    done: dict[str, int] = field(default_factory=dict)

    def describe(self) -> list[str]:
        """What a person should know, one line each."""
        lines = []
        if self.newer:
            lines.append(f"{len(self.newer)} file(s) of logged rows need a newer probe-research to send them; they stay in "
                         f"{Path(self.newer[0]).parent}")
        lines += [f"{path} holds logged rows that cannot be read; it stays there" for path in self.unreadable]
        return lines + [f"some logged rows were damaged on this disk and cannot be sent: {path}" for path in self.damaged]


@dataclass
class _Envelope:
    """An envelope met in a file, and what its op says, for telling two apart by content."""

    op: dict
    start: int
    key: str
    send_interval: float | None


@dataclass
class _Draft:
    """An op being filled."""

    queue: str
    file: str
    envelope: _Envelope
    header: RowHeader
    wait: waits.RowWait | None
    clock: int
    is_owned: bool
    rows: list[tuple[str, Row]] = field(default_factory=list)
    points: int = 0
    size: int = 0

    def add(self, name: str, row: Row) -> None:
        self.rows.append((name, row))
        self.points += row.points
        self.size += len(row.text)

    def has_room_for(self, row: Row) -> bool:
        return self.points + row.points <= MAX_POINTS and self.size + len(row.text) <= MAX_BYTES

    def list_spans(self) -> list[list]:
        spans: list[list] = []
        for name, row in self.rows:
            if spans and spans[-1][0] == name and spans[-1][2] == row.start:
                spans[-1][2] = row.end
            else:
                spans.append([name, row.start, row.end])
        return spans


def queue_rows(journal: Any, *, lock_timeout: float = 0.0) -> LandReport:
    """Put in line every whole row logged in ``journal``'s outbox before now, each in its own credential's queue. Waits
    at most ``lock_timeout`` for another process doing it. One failed listing when there are none. Never raises: what
    could not land (a full disk, a busy lock) is `LandReport.is_complete` False and stays for the next landing."""
    return RowLander(journal).run(lock_timeout=lock_timeout)


class RowLander:
    """Lands the rows of one outbox, any number of times."""

    def __init__(self, journal: Any) -> None:
        self._log = RowLog(journal.outbox_root)
        self._journal = journal
        self._queues: dict[tuple[str, str | None], Any] = {}

    def run(self, *, lock_timeout: float = 0.0) -> LandReport:
        report = LandReport()
        try:
            if not self._log.has_files():
                return report
            with file_lock(self._log.folder / PROMOTION_LOCK, timeout=lock_timeout, should_make_parent=False):
                _Landing(self._log, self._get_queue, report).run()
        except FileNotFoundError:
            pass  # the folder went meanwhile
        except AppendLockBusy:
            report.is_complete, report.is_busy = False, True
        except Exception as exc:  # noqa: BLE001 -- the rows stay in their files for the next landing
            _log.warning("outbox: rows stay in %s for now: %s: %s", self._log.folder, type(exc).__name__, exc)
            report.is_complete = False
        return report

    def _get_queue(self, queue: str, producer_id: str | None = None, role: str | None = None) -> Any:
        """The queue a row file names, stamping ops with the writer's own producer. Kept: a new one lists the queue."""
        found = self._queues.get((queue, producer_id))
        if found is None:
            root = self._log.root
            found = type(self._journal)(root if queue == ROOT_QUEUE else root / queue)
            found.window_cap = self._journal.window_cap
            found._producer_id, found._producer_role = producer_id, role
            self._queues[queue, producer_id] = found
        found.op_ceiling = self._journal.op_ceiling  # a landing with waiting ops lifts it for itself (`_append`)
        return found


class _Landing:
    """One landing, under the promotion lock."""

    def __init__(self, log: RowLog, get_queue: Any, report: LandReport) -> None:
        self.folder = log.folder
        self.log, self.get_queue, self.report = log, get_queue, report
        self.marks = LandedMarks.load(self.folder)
        self.files: dict[str, RowFile] = {}
        self.envelopes: dict[tuple[str, int], _Envelope] = {}
        self.waits: list[waits.RowWait] = []
        #: Rows of live processes logged after this stay for the next landing (`_open_files`).
        self.cutoff = 0
        self.limited: set[str] = set()
        #: Files with rows left in them on purpose, or by an error that may pass: never deleted or put aside.
        self.kept: set[str] = set()
        self.damaged: set[str] = set()
        #: Files a disk error hid from this landing: an op that follows their rows waits for one that reads them.
        self.unread: set[str] = set()

    def run(self) -> None:
        try:
            self._open_files()
            self.waits = list_waits(self.log)
            self._finish_cut()
            while True:
                try:
                    self._queue_all()
                    break
                except _NewWait:  # the rows in line so far are marked; the rest go again, around the new op
                    self.waits = list_waits(self.log)
            self._remove_landed()
        finally:
            self.report.done = {name: mark.done for name, mark in self.marks.files.items()}
            for file in self.files.values():
                file.close()

    def _open_files(self) -> None:
        """Open every file: those of gone processes first, then read the clock, then every other one there is by now. A
        row a live process logged up to that clock is in what is read here, and so is each row logged before it, in any
        file."""
        gone = [path for path in self.log.list_files() if not is_owned(path)]
        self._open(gone)
        self.cutoff = time.monotonic_ns()
        self.limited = self._open([path for path in self.log.list_files() if path not in gone])
        # Marks of files that are gone go with the next save.
        kept = self.files.keys() | {Path(path).name for path in [*self.report.newer, *self.report.unreadable]}
        self.marks.files = {name: mark for name, mark in self.marks.files.items() if name in kept}

    def _open(self, paths: list[Path]) -> set[str]:
        """Open the files that can be read here; their names."""
        opened: set[str] = set()
        for path in paths:
            try:
                file = RowFile(path)
            except FileNotFoundError:
                continue
            except OSError as exc:
                self.report.unreadable.append(str(path))
                if not isinstance(exc, PermissionError):
                    self.unread.add(path.name)
                continue
            except UnreadableRows:
                if is_owned(path):
                    self.report.unreadable.append(str(path))
                else:
                    self._put_aside(path)
                continue
            if file.is_newer:
                file.close()
                self.report.newer.append(str(path))
                continue
            self.files[file.name] = file
            opened.add(file.name)
        return opened

    # -- a landing that died -----------------------------------------------------------------------
    def _finish_cut(self) -> None:
        """Put in line the op a landing was putting there when it died: the same op, or it is there already."""
        cut = Cut.load(self.folder)
        if cut is None:
            return
        if cut.op_id == self.marks.last_op or any(name not in self.files for name, *_ in cut.spans):
            Cut.clear(self.folder)
            return
        name, start = cut.envelope
        header = self.files[name].header
        try:
            envelope = self._read_envelope(self.files[name], start)[1]
            rows = self._read_cut_rows(cut)
        except UnreadableRows as exc:  # a power cut took bytes it had read: what is whole goes the ordinary way
            _log.warning("outbox: the last landing in %s cannot be finished: %s", self.folder, exc)
            Cut.clear(self.folder)
            return
        queue = self.get_queue(cut.queue, header.producer_id, header.producer_role)
        if not any((folder / cut.queue_filename).exists() for folder in (queue.ops_dir, queue.failed_dir)):
            op, text = self._build_op(envelope, header, rows, cut.op_id)
            op["queue_filename"] = cut.queue_filename
            if cut.producer_id is not None:
                op["producer_id"], op["producer_sequence"] = cut.producer_id, cut.producer_sequence
            self._append(queue, op, text)
        self._mark_landed(cut)

    def _read_cut_rows(self, cut: Cut) -> list[tuple[str, Row]]:
        """The rows of ``cut``. Its envelopes are noted on the way: later rows may use them, and the marks skip them."""
        rows = []
        for name, start, end in cut.spans:
            file = self.files[name]
            for frame in file.read_frames(start, end):
                if frame.kind == FrameKind.ROW:
                    rows.append((name, file.read_row(frame, start)))
                    start = frame.end
                elif frame.kind == FrameKind.ENVELOPE:
                    self.marks.get_mark(name, file.begin).envelopes[file.read_envelope(frame.start)[0]] = frame.start
            if start != end:
                raise UnreadableRows(f"{name} lost rows of it")
        return rows

    # -- the rows ----------------------------------------------------------------------------------
    def _queue_all(self) -> None:
        drafts: dict[tuple, _Draft] = {}
        held = 0
        for name, row, order in self._merge_by_clock():
            file = self.files[name]
            envelope = self.envelopes[name, row.envelope]
            stream = (file.header.queue, envelope.op.get("run_ref"), envelope.op.get("path"))
            wait = self._find_wait(file.header.queue, name, row, order)
            draft = drafts.get(stream)
            if draft is not None and (draft.envelope.key != envelope.key or draft.wait is not wait or not draft.has_room_for(row)):
                self._queue_op(drafts.pop(stream))
                held -= draft.size
                draft = None
            if draft is None:
                draft = drafts[stream] = _Draft(file.header.queue, name, envelope, file.header, wait, row.clock, file.is_owned)
            draft.add(name, row)
            held += len(row.text)
            if held > MAX_HELD_BYTES:
                for stream in list(drafts):
                    self._queue_op(drafts.pop(stream))
                held = 0
        for draft in drafts.values():
            self._queue_op(draft)

    def _merge_by_clock(self) -> Iterator[tuple[str, Row, tuple]]:
        """Every file's rows not in line yet, in the order they were logged: an older boot's first, then by clock."""
        ranks = self._rank_boots()

        def read(name: str, file: RowFile) -> Iterator[tuple[tuple, str, Row]]:
            try:
                for row in self._read_rows(file):
                    yield (*ranks[name], row.clock), name, row
            except (OSError, UnreadableRows) as exc:  # this file's rows from here on stay; every other file's land
                _log.warning("outbox: rows in %s cannot be read: %s", file.path, exc)
                self.report.unreadable.append(str(file.path))
                # A disk error may pass, damage does not.
                if isinstance(exc, UnreadableRows):
                    self.damaged.add(name)
                else:
                    self.kept.add(name)
                    self.unread.add(name)

        streams = [read(name, file) for name, file in self.files.items()]
        for order, name, row in heapq.merge(*streams, key=lambda item: item[:2]):
            yield name, row, order

    def _rank_boots(self) -> dict[str, tuple[int, float]]:
        """File name -> its boot's place: this boot (or one nobody knows) last, others by their first wall clock."""
        current = get_boot_id() if self.files or self.waits else None
        ranks: dict[str, tuple[int, float]] = {}
        older: list[tuple[str | None, float]] = []
        self.boots = older
        for name, file in sorted(self.files.items(), key=lambda item: item[1].header.wall):
            header = file.header
            if is_same_boot(header.boot, current) is not False:
                ranks[name] = (1, 0.0)
                continue
            first = next((wall for boot, wall in older if is_same_boot(boot, header.boot)), None)
            if first is None:
                first = header.wall
                older.append((header.boot, first))
            ranks[name] = (0, first)
        self.current_boot = current
        return ranks

    def _read_rows(self, file: RowFile) -> Iterator[Row]:
        """The file's rows not in line yet, and on the way its envelopes. Ends at a row still being written; after a
        kill or a power cut, that is where the file ends."""
        mark = self.marks.get_mark(file.name, file.begin)
        for number, start in mark.envelopes.items():
            self.envelopes[file.name, number] = self._read_envelope(file, start)[1]
        start = mark.done
        for held_start, held_end in [*[list(span) for span in mark.spans], [None, None]]:
            for frame in file.read_frames(start, held_start):
                if frame.kind == FrameKind.ENVELOPE:
                    number, envelope = self._read_envelope(file, frame.start)
                    self.envelopes[file.name, number] = envelope
                    mark.envelopes[number] = frame.start
                elif frame.kind == FrameKind.ROW:
                    row = file.read_row(frame, start)
                    if file.name in self.limited and row.clock > self.cutoff:
                        self.kept.add(file.name)
                        return
                    if (file.name, row.envelope) not in self.envelopes:
                        # Its envelope was in a lost block: nobody can say whose it is. In no op's span, or a landing
                        # that finishes this one's cut would give it to that op's run.
                        file.has_damage = mark.is_damaged = True
                        mark.add(start, frame.end)
                        start = frame.end
                        continue
                    yield row
                    start = frame.end
            start = held_end

    def _read_envelope(self, file: RowFile, start: int) -> tuple[int, _Envelope]:
        number, op = file.read_envelope(start)
        interval = op.get(SEND_INTERVAL)
        op = {key: value for key, value in op.items() if key not in OWN_FIELDS}
        return number, _Envelope(op, start, json.dumps([op, interval], sort_keys=True), interval)

    def _find_wait(self, queue: str, name: str, row: Row, order: tuple) -> waits.RowWait | None:
        """The first op in ``queue`` that must follow the row: it counts the row's file that far, or it was made later."""
        for wait in self.waits:
            if wait.queue == queue and (row.start < wait.files.get(name, 0) or order <= self._get_order(wait)):
                return wait
        return None

    def _get_order(self, wait: waits.RowWait) -> tuple:
        """The wait's place among the rows, as `_merge_by_clock` orders them."""
        if is_same_boot(wait.boot, self.current_boot) is not False:
            return (1, 0.0, wait.clock)
        first = next((wall for boot, wall in self.boots if is_same_boot(boot, wait.boot)), None)
        return (0, first, wait.clock) if first is not None else (0, float("-inf"), wait.clock)

    # -- one op ------------------------------------------------------------------------------------
    def _queue_op(self, draft: _Draft) -> None:
        """Save the cut, put the op in line, then mark its rows landed. A failure ends the landing with the rows as
        they were."""
        header = draft.header
        queue = self.get_queue(draft.queue, header.producer_id, header.producer_role)
        op, text = self._build_op(draft.envelope, header, draft.rows, uuid.uuid4().hex)
        if draft.is_owned:  # a live writer may wait for more; a gone one's rows go at once
            from probe.sdk.delivery.outbox.drain.window import stamp_send_after

            interval = draft.envelope.send_interval
            stamp_send_after(op, interval, cap=queue.window_cap if interval is None else None)
        if draft.wait is not None:
            op["queue_filename"] = draft.wait.make_name_ahead(op["op_id"], self.marks.count)
        cut = Cut(op["op_id"], draft.queue, "", [draft.file, draft.envelope.start], draft.list_spans())

        def save_cut() -> None:
            # Under the append lock, once the op has its producer number and before its file is there. A draft in front
            # of one wait is in front of every later one: asking then too would start over as long as writes come.
            if draft.wait is None and self._has_new_wait(draft.queue):
                raise _NewWait
            if "queue_filename" not in op:
                op["queue_filename"] = queue._op_filename(op["op_id"], sync=SYNC_FILE)
            cut.queue_filename = op["queue_filename"]
            cut.producer_id, cut.producer_sequence = op.get("producer_id"), op.get("producer_sequence")
            cut.save(self.folder)

        try:
            self._append(queue, op, text, before_write=save_cut)
        except BaseException:
            if not cut.queue_filename or not (queue.ops_dir / cut.queue_filename).exists():
                Cut.clear(self.folder)  # its producer number was given back: the next try takes its own
            raise
        self._mark_landed(cut)

    def _has_new_wait(self, queue: str) -> bool:
        """Whether an op that must follow rows came into ``queue`` since the waits were read. Asked under its append
        lock, where such an op is queued, so none can come between the answer and the draft's place in line."""
        known = {wait.path.name for wait in self.waits}
        new = [path for path in self.log.list_files(waits.SUFFIX) if path.name not in known]
        return any((wait := waits.RowWait.load(path)) is not None and wait.queue == queue for path in new)

    def _build_op(self, envelope: _Envelope, header: RowHeader, rows: list[tuple[str, Row]], op_id: str) -> tuple[dict, bytes]:
        """(the op of ``rows`` holding the first of its points, the text of all of them). One stands for the rest where an
        op is asked if it may wait for others (`is_collectable`): `log()` stamps every row with its clock."""
        at = datetime.fromtimestamp(header.get_wall_time(rows[0][1].clock), timezone.utc)
        texts, counts = self._read_points(rows)
        files: dict[str, list[int]] = {}
        for name, row in rows:
            first, last = files.get(name, (row.start, row.end))
            files[name] = [min(first, row.start), max(last, row.end)]
        first = [json.JSONDecoder().raw_decode(texts[0].decode())[0]] if texts else []
        op = {**envelope.op, "op_id": op_id, "enqueued_at": at.isoformat(), "attempts": 0, "last_error": None,
              "body": {**envelope.op["body"], "points": first},
              ROWS_KEY: {"points": pack_row_points(counts), "files": files}}
        return op, b",".join(texts)

    def _read_points(self, rows: list[tuple[str, Row]]) -> tuple[list[bytes], list[int]]:
        """(the points of ``rows`` as they were logged, a text a row; how many each row holds). A live process's row
        is taken at its checksum's word: this may be that process, and parsing 1,000 points keeps the interpreter from
        its `log()` for 1 ms, dumping them again for another. A gone one's is parsed; one that is not JSON is left
        out, and said."""
        texts, counts = [], []
        for name, row in rows:
            count = row.points if self.files[name].is_owned else _count_points(row.text)
            if count is None:
                _log.warning("outbox: %s: the row at %d is not JSON and is left out", name, row.start)
            else:
                texts.append(row.text)
            counts.append(count or 0)
        return texts, counts

    def _append(self, queue: Any, op: dict, text: bytes, *, before_write: Any = None) -> None:
        """Rows with no point left in them (none was JSON) make no op. The op file is fsynced before its rows are
        marked; the bounded lock, so a landing never waits on the backlog.
        A refusal for room is no loss: the rows stay. The free-space floor is for new writes (`log()` asks it, through its
        promoter): these are on the disk already, and only once in line can they leave it. Nor does the op ceiling count
        while an op waits for rows."""
        if not text:
            return
        if self.waits:
            queue.op_ceiling = 0  # a queue full of ops that wait for these rows has nothing else to send

        def write_op(path: Path, stamped: dict) -> None:
            shell = {**stamped, "body": {**stamped["body"], "points": [_HOLE]}}
            before, after = json.dumps(shell, separators=(",", ":")).split(f'"{_HOLE}"')
            write_text_atomic(path, f"{before}{text.decode()}{after}\n", mode=0o600, sync=SYNC_FULL)

        queue._append(op, before_write=before_write, write_op=write_op, sync=SYNC_FILE, should_bound_lock=True,
                      is_loss_owned=True, headroom_checked=True)

    def _mark_landed(self, cut: Cut) -> None:
        for name, start, end in cut.spans:
            mark = self.marks.get_mark(name, self.files[name].begin)
            mark.add(start, end)
            mark.is_damaged |= self.files[name].has_damage
        self.marks.last_op = cut.op_id
        self.marks.count += 1
        self.marks.save(self.folder)
        self.report.landed += 1

    # -- after ---------------------------------------------------------------------------------------
    def _remove_landed(self) -> None:
        """Delete each file whose process is gone and whose rows are all in line, the waits that are over, and what a
        crash left half made. The marks go later: a file that came back after a power cut must not land twice."""
        is_any_gone = False
        for file in self.files.values():
            if file.is_owned or file.name in self.kept:
                continue
            # Read to its end above: every whole row of it is in line.
            end = self._find_end(file)
            tail = file.size - end
            # A kill leaves the start of one frame. Anything else, or a tail from before a reboot, may hide whole rows.
            is_only_torn = file.is_torn_at(end) and is_same_boot(file.header.boot, self.current_boot) is not False
            has_damage = file.has_damage or self.marks.get_mark(file.name, file.begin).is_damaged
            if file.name in self.damaged or has_damage or (tail and not is_only_torn):
                if str(file.path) in self.report.unreadable:
                    self.report.unreadable.remove(str(file.path))
                file.close()  # Windows renames no open file
                self._put_aside(file.path)
                continue
            if tail:
                _log.warning("outbox: %s ended in the middle of a row; its last %d byte(s) were never whole", file.path, tail)
            file.close()
            file.path.unlink(missing_ok=True)
            is_any_gone = True
        present = {path.name for path in self.log.list_files()}
        for wait in self.waits:
            if not is_landed(self.marks, present, wait.files) or self._has_hidden_rows(wait, present):
                continue
            # Without boot ids (Windows) a clock past now is an earlier boot's.
            is_this_boot = is_same_boot(wait.boot, self.current_boot) is not False and wait.clock <= time.monotonic_ns()
            if is_this_boot and wait.clock > self.cutoff:
                self.report.is_busy = True  # another process may have logged a row between this look and the op
                continue
            wait.path.unlink(missing_ok=True)
        for path in self.folder.iterdir():
            if is_setup(path.name) and time.time() - path.stat().st_mtime > STALE_SETUP_S:
                path.unlink(missing_ok=True)
        if is_any_gone:
            fsync_directory(self.folder)

    def _has_hidden_rows(self, wait: waits.RowWait, present: set[str]) -> bool:
        """Whether a disk error hid a file from this landing whose rows may go ahead of the op."""
        return bool(self.unread & present) and (waits.UNLISTED in wait.files or not self.unread.isdisjoint(wait.files))

    def _put_aside(self, path: Path) -> None:
        """A damaged file nobody writes any more keeps its bytes for a person, under a name no reader takes."""
        aside = path.with_name(path.name + DAMAGED_SUFFIX)
        path.rename(aside)
        self.report.damaged.append(str(aside))
        _log.warning("outbox: %s is damaged and was put aside as %s", path, aside.name)

    def _find_end(self, file: RowFile) -> int:
        """Where the file's last whole frame ends."""
        end = self.marks.get_done(file.name, file.begin)
        for frame in file.read_frames(end):
            end = frame.end
        return end


def _count_points(text: bytes) -> int | None:
    """How many points a row's text holds; None when it is not JSON."""
    try:
        return len(json.loads(b"[" + text + b"]"))
    except ValueError:
        return None
