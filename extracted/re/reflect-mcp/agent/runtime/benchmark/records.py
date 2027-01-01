# <!-- @scry.entry
# id: code.benchmark-records-fold~d2611824
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:event-log"
#   - "event-log"
#   - "topic:deliverable-records"
#   - "deliverable-records"
# summary: >
#   Records: the one reader of deliverable and task records. It folds the
#   benchmark ledgers in memory and keeps the result in the process, so no
#   reader runs SQL for them. Unchanged ledgers are reused, appended lines
#   are folded into what is held, and a shrunk, replaced or edited ledger is
#   folded again. It is also the one writer: write() takes records.lock
#   (LockBusy after a timeout) and gives insert and update, which append
#   ledger lines and nothing else. A ledger is one file a month
#   (ledger_months): the default readers fold three months, get reads an
#   older one, the first write of a month rolls the files and carries the
#   open rows, and a change to an older record writes it whole again.
#   Also: Records.open, for_db, get, carry line,
#   deliverables, tasks, tasks_of, stamp, files_stamp, records.lock,
#   in-memory fold, ledger cache, units U2 and U4 of
#   design.event-log-in-scry.
# rationale: >
#   Scry held a copy of these records that only direct SQL writes kept up
#   (stopped by question 1165), and two restores lost 88 of them. The
#   ledgers are the record, and this is how they are read.
# applies: >
#   reading a deliverable or task record, listing the deliverables of a
#   track, finding the tasks of a deliverable, adding or changing a record,
#   caching something built from records, debugging a record that reads
#   stale or a LockBusy
# seeded_questions:
#   - "How do I read a deliverable or task record?"
#   - "Where does the Benchmarks page get its records?"
#   - "Records fold ledger cache invalidation"
#   - "Why is an old deliverable missing from the Benchmarks page?"
#   - "records.lock write"
#   - "How do I write a deliverable or task record?"
# implements:
#   - "design.event-log-in-scry~171ba0ab"
# @scry.entry.end -->
"""The one reader of deliverable and task records: the ledgers, folded.

``Records.open(project_root)`` gives the process's copy for a project. A
record is a plain dict with the columns of scry's ``scry__doc`` table and
``extras`` already parsed. Every call first looks at the ledger files:

* unchanged (same inode, size and time): reuse;
* grown, same inode, same last 256 bytes: fold only the new whole lines;
* anything else (shrunk, replaced by git, rolled, edited): fold again.

A ledger is one file a month (ledger_months). The default readers fold
the current month and the two before it; ``get`` reads older months for a
record those do not hold.

Each call returns fresh copies, so a caller may change what it gets.
"""
# @scry.bind records-fold-impl~180189df design.event-log-in-scry~171ba0ab#3
from __future__ import annotations

import fcntl
import hashlib
import json
import mmap
import os
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterator

from agent.runtime.benchmark import ledger_months
from agent.runtime.benchmark.record_ledger import (
    DocState,
    LedgerError,
    all_ledgers,
    append_lines,
    fold,
    ledger_file,
    now_iso,
    row_patch,
    tracks_root_for,
)

# What scry's table gives a column that no line sets.
_DEFAULTS: dict[str, Any] = {
    "kind": "internal", "summary": "", "rationale": None, "applies": None,
    "status": "active", "weight": 0.5, "current_path": None,
    "content_hash": None, "ephemeral": 0, "missing_since": None,
    "created_at": None, "updated_at": None,
}
_TAIL = 256
# The event and writer of the line that copies a row into a newer file.
CARRY_EVENT = "carry"
CARRY_BY = "ledger-roll"

Where = Callable[[dict[str, Any]], Any]


class LockBusy(LedgerError):
    """Another writer held records.lock for longer than the caller waits."""


def _take_lock(fh: Any, path: Path, timeout: float) -> None:
    deadline = time.monotonic() + timeout
    while True:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            if time.monotonic() >= deadline:
                raise LockBusy(
                    f"{path} is held by another writer after {timeout:g} s") from None
            time.sleep(0.02)


def _stamp_of(seen: list[tuple]) -> str:
    return hashlib.sha256(repr(seen).encode()).hexdigest()[:16]


def files_stamp(tracks_root: Path) -> str:
    """What ``Records.stamp()`` gives for the ledgers as they are now, from
    their inode, size and time only: no ledger is read."""
    seen = []
    for path in all_ledgers(Path(tracks_root).absolute()):
        now = _stat(path)
        older = _older_key(ledger_months.split(path)[1])
        if now is None and not older:
            continue
        seen.append((str(path), now, older))
    return _stamp_of(seen)


def _copy(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _copy(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_copy(v) for v in value]
    return value


def _stat(path: Path) -> tuple[int, int, int] | None:
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (st.st_ino, st.st_size, st.st_mtime_ns)


def _older_key(recent: list[Path]) -> tuple:
    return tuple((p.name, _stat(p)) for p in recent)


def _parse(data: bytes) -> tuple[list[dict[str, Any]], int]:
    """The lines of ``data``, and how many could not be read as JSON."""
    lines: list[dict[str, Any]] = []
    bad = 0
    for raw in data.split(b"\n"):
        if not raw.strip():
            continue
        try:
            obj = json.loads(raw)
        except ValueError:
            bad += 1
            continue
        if isinstance(obj, dict):
            lines.append(obj)
        else:
            bad += 1
    return lines, bad


@dataclass
class _Ledger:
    """What one ledger's recent files folded to, and where reading stopped."""

    stat: tuple[int, int, int] | None  # current file: inode, size, mtime_ns
    older: tuple = ()  # the finished months folded before it
    offset: int = 0  # end of the last whole line folded
    tail: bytes = b""  # the bytes just before offset
    states: dict[str, DocState] = field(default_factory=dict)
    local: set[str] = field(default_factory=set)  # whole in the current file
    bad: int = 0

    def take(self, data: bytes) -> None:
        """Fold the whole lines of ``data``, which starts at ``offset``."""
        end = data.rfind(b"\n") + 1
        if not end:
            return
        lines, bad = _parse(data[:end])
        self.bad += bad
        fold(lines, states=self.states, verify=False)
        self.local.update(
            line["doc"] for line in lines
            if line.get("op") in ("insert", "snapshot") and isinstance(line.get("doc"), str))
        self.offset += end
        self.tail = (self.tail + data[:end])[-_TAIL:]


def _read(path: Path, held: _Ledger | None) -> _Ledger | None:
    """``held`` brought up to date with the ledger of ``path``; None when
    it has no file."""
    while True:
        try:
            fh = open(path, "rb")
        except (FileNotFoundError, NotADirectoryError):
            fh = None
        if fh is None:
            recent = ledger_months.split(path)[1]
            return _whole(None, recent, b"") if recent else None
        with fh:
            # While this shared lock is held no roll can move the file, so
            # the month files listed below go with these bytes.
            fcntl.flock(fh.fileno(), fcntl.LOCK_SH)
            try:
                if not ledger_months.names(path, fh):
                    continue
                st = os.fstat(fh.fileno())
                now = (st.st_ino, st.st_size, st.st_mtime_ns)
                recent = ledger_months.split(path)[1]
                if (held is not None and held.stat is not None
                        and held.older == _older_key(recent)
                        and held.stat[0] == now[0] and now[1] > held.stat[1]):
                    fh.seek(held.offset - len(held.tail))
                    if fh.read(len(held.tail)) == held.tail:
                        held.take(fh.read())
                        held.stat = now
                        return held
                    fh.seek(0)
                return _whole(now, recent, fh.read())
            finally:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def _whole(
    now: tuple[int, int, int] | None, recent: list[Path], data: bytes,
) -> _Ledger:
    fresh = _Ledger(stat=now, older=_older_key(recent))
    for part in recent:
        try:
            lines, bad = _parse(part.read_bytes())
        except OSError:
            continue
        fresh.bad += bad
        fold(lines, states=fresh.states, verify=False)
    fresh.take(data)
    return fresh


def _lines_naming(path: Path, tokens: list[bytes]) -> list[dict[str, Any]]:
    """The lines of one file that hold any of ``tokens``."""
    lines: list[dict[str, Any]] = []
    try:
        with open(path, "rb") as fh, mmap.mmap(
                fh.fileno(), 0, access=mmap.ACCESS_READ) as data:
            if any(data.find(t) >= 0 for t in tokens):
                for raw in iter(data.readline, b""):
                    if any(t in raw for t in tokens):
                        lines += _parse(raw)[0]
    except (OSError, ValueError):  # gone, or empty
        pass
    return lines


def _is_open(st: DocState, open_deliverables: set[str]) -> bool:
    """True for a row the next month's file starts with: an open
    deliverable, its tasks, and an open task that has no deliverable."""
    extras = st.extras or {}
    if st.kind == "task":
        parent = extras.get("deliverable_id")
        if isinstance(parent, str) and parent:
            return parent in open_deliverables
        return (st.cols.get("status") != "closed"
                and extras.get("task_lifecycle_status") != "done")
    return st.doc in open_deliverables


def _wins(st: DocState, have: DocState | None, path: Path) -> bool:
    """True when the state of ``path``'s ledger replaces ``have``: it is
    later, or as late and the ledger of the record's own track."""
    if have is None:
        return True
    mine, theirs = st.updated_at or "", have.updated_at or ""
    return mine > theirs or (
        mine == theirs
        and (st.extras or {}).get("owning_track") == path.parent.parent.name)


def _open_deliverables(docs: dict[str, DocState]) -> set[str]:
    return {doc for doc, st in docs.items()
            if st.kind == "deliverable" and st.cols.get("status") != "closed"
            and (st.extras or {}).get("lifecycle_status") != "accepted"}


def _carry_line(st: DocState, track: str | None) -> dict[str, Any]:
    cols = {k: v for k, v in st.cols.items() if k in _DEFAULTS}
    return {"event": CARRY_EVENT, "op": "snapshot", "doc": st.doc, "kind": st.kind,
            "track": track, "by": CARRY_BY, "at": now_iso(),
            "row": {**cols, "extras": st.extras}}


class Records:
    """Deliverable and task records of one tracks directory."""

    _shared: dict[str, "Records"] = {}
    _shared_lock = threading.Lock()

    def __init__(self, tracks_root: Path) -> None:
        self.tracks_root = Path(tracks_root)
        self._lock = threading.RLock()
        self._ledgers: dict[Path, _Ledger] = {}
        self._docs: dict[str, DocState] = {}
        self._order: dict[str, list[DocState]] = {}
        self._tasks_of: dict[str, list[DocState]] = {}
        self._found: dict[str, DocState | None] = {}  # older months, by id
        self._stamp = ""

    # -- which records --------------------------------------------------

    @classmethod
    def at(cls, tracks_root: Path) -> "Records":
        """The process's copy for a tracks directory."""
        key = str(Path(tracks_root).absolute())
        with cls._shared_lock:
            found = cls._shared.get(key)
            if found is None:
                found = cls._shared[key] = cls(Path(key))
        return found

    @classmethod
    def open(cls, project_root: Path) -> "Records":
        return cls.at(Path(project_root) / "agent" / "runtime" / "tracks")

    @classmethod
    def for_db(cls, db_path: Path) -> "Records":
        """For a caller that holds a scry database path, not a project."""
        return cls.at(tracks_root_for(Path(db_path)))

    # -- reading ---------------------------------------------------------

    def refresh(self) -> None:
        with self._lock:
            changed = False
            paths = all_ledgers(self.tracks_root)
            for gone in set(self._ledgers) - set(paths):
                del self._ledgers[gone]
                changed = True
            for path in paths:
                held = self._ledgers.get(path)
                if (held is not None and held.stat == _stat(path)
                        and held.older == _older_key(ledger_months.split(path)[1])):
                    continue
                got = _read(path, held)
                changed = True
                if got is None:
                    self._ledgers.pop(path, None)
                else:
                    self._ledgers[path] = got
            if changed:
                self._index(paths)

    def _index(self, paths: list[Path]) -> None:
        """One state per record; a record in two ledgers keeps the later."""
        docs: dict[str, DocState] = {}
        for path in paths:
            ledger = self._ledgers.get(path)
            if ledger is None:
                continue
            for doc, st in ledger.states.items():
                if not st.baseline:
                    continue  # only patched: the record is a file, not a row
                if _wins(st, docs.get(doc), path):
                    docs[doc] = st
        order: dict[str, list[DocState]] = {}
        tasks_of: dict[str, list[DocState]] = {}
        for st in sorted(docs.values(), key=lambda s: (s.cols.get("created_at") or "", s.doc)):
            order.setdefault(st.kind or "", []).append(st)
            parent = (st.extras or {}).get("deliverable_id")
            if st.kind == "task" and isinstance(parent, str):
                tasks_of.setdefault(parent, []).append(st)
        self._docs, self._order, self._tasks_of = docs, order, tasks_of
        self._found = {}
        self._stamp = _stamp_of([
            (str(p), self._ledgers[p].stat, self._ledgers[p].older)
            for p in paths if p in self._ledgers])

    def stamp(self) -> str:
        """Changes when any record may have changed: made from the ledger
        files' inode, size and time, so it means the same in two processes."""
        with self._lock:
            self.refresh()
            return self._stamp

    def unreadable_lines(self) -> int:
        with self._lock:
            self.refresh()
            return sum(ledger.bad for ledger in self._ledgers.values())

    @staticmethod
    def _row(st: DocState) -> dict[str, Any]:
        row = {**_DEFAULTS, **st.cols, "id": st.doc}
        row["extras"] = _copy(st.extras) if st.extras is not None else None
        return row

    def _rows(self, states: list[DocState], where: Where | None) -> list[dict[str, Any]]:
        # ``where`` sees the held extras, so it must not change them; only
        # the records it keeps are copied.
        return [self._row(st) for st in states
                if where is None or where(st.extras or {})]

    def get(self, doc_id: str) -> dict[str, Any] | None:
        with self._lock:
            self.refresh()
            st = self._docs.get(doc_id) or self._older(doc_id)
            return None if st is None else self._row(st)

    def _history(self, ids: set[str]) -> dict[str, DocState]:
        """The states of ``ids`` from every month of every ledger; nothing
        when no ledger has a month older than those held."""
        ledgers = [(path, ledger_months.split(path))
                   for path in all_ledgers(self.tracks_root)]
        if not any(older for _, (older, _) in ledgers):
            return {}
        tokens = [json.dumps(i).encode() for i in ids]
        found: dict[str, DocState] = {}
        for path, (older, recent) in ledgers:
            lines: list[dict[str, Any]] = []
            for part in [*older, *recent, path]:
                lines += _lines_naming(part, tokens)
            for doc, st in fold(lines, verify=False).items():
                if st.baseline and _wins(st, found.get(doc), path):
                    found[doc] = st
        return found

    def _older(self, doc_id: str) -> DocState | None:
        """A record only the months before the window hold."""
        if doc_id not in self._found:
            self._found[doc_id] = self._history({doc_id}).get(doc_id)
        return self._found[doc_id]

    def extras(self, doc_id: str, kind: str = "deliverable") -> dict[str, Any] | None:
        """A record's extras when it exists with that kind and has them."""
        row = self.get(doc_id)
        return row["extras"] if row and row["kind"] == kind else None

    def deliverables(self, where: Where | None = None) -> list[dict[str, Any]]:
        """Oldest first."""
        with self._lock:
            self.refresh()
            return self._rows(self._order.get("deliverable", []), where)

    def tasks(self, where: Where | None = None) -> list[dict[str, Any]]:
        """Oldest first."""
        with self._lock:
            self.refresh()
            return self._rows(self._order.get("task", []), where)

    def tasks_of(self, deliverable_id: str) -> list[dict[str, Any]]:
        with self._lock:
            self.refresh()
            return self._rows(self._tasks_of.get(deliverable_id, []), None)

    # -- writing ---------------------------------------------------------

    @contextmanager
    def write(self, timeout: float = 30.0) -> Iterator["_Writer"]:
        """One file lock over read, decide and append, refreshed first.

        Raises LockBusy when another writer holds it for ``timeout``
        seconds. It is not reentrant: a second write() inside it, in the
        same process, waits and raises too.
        """
        lock = self.tracks_root.parent / "state" / "records.lock"
        lock.parent.mkdir(parents=True, exist_ok=True)
        with open(lock, "ab") as fh:
            _take_lock(fh, lock, timeout)
            try:
                self.refresh()
                self._roll()
                yield _Writer(self)
            finally:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


    def _roll(self) -> None:
        """At the first write of a month, move each ledger's finished month
        aside; the new file starts with the rows still open. The caller
        holds records.lock."""
        with self._lock:
            month = ledger_months.this_month()
            due = [p for p in all_ledgers(self.tracks_root)
                   if ledger_months.due(p, month)]
            if not due:
                return
            open_ids = _open_deliverables(self._docs)
            winners = {doc: st.updated_at or "" for doc, st in self._docs.items()}
            for path in due:
                before = ledger_months.split(path, ledger_months.months_back(month, 1))[1]

                def carried(data: bytes, path: Path = path,
                            before: list[Path] = before) -> list[dict[str, Any]]:
                    states = _whole(None, before, data).states
                    # A record that moved to another ledger is carried there.
                    keep = [st for doc, st in states.items()
                            if st.baseline and _is_open(st, open_ids)
                            and (st.updated_at or "") >= winners.get(doc, "")]
                    keep.sort(key=lambda s: (s.cols.get("created_at") or "", s.doc))
                    return [_carry_line(st, st.track) for st in keep]

                ledger_months.roll(path, carried, month)
            self.refresh()


class _Writer:
    """Appends ledger lines; only inside ``Records.write()``."""

    def __init__(self, records: Records) -> None:
        self.records = records

    def _track(self, kind: str, extras: dict[str, Any]) -> str | None:
        """The track whose ledger holds a record's lines."""
        track = extras.get("owning_track")
        if not track and kind == "task" and extras.get("deliverable_id"):
            parent = self.records.get(extras["deliverable_id"])
            track = ((parent or {}).get("extras") or {}).get("owning_track")
        return track if isinstance(track, str) and track else None

    def carry(self, doc_id: str, track: str | None) -> None:
        """Before a change is written to a ledger whose current file does
        not hold the record whole, write the record there. Every month
        file then reads on its own, and a record from before the window
        comes back into it, with its tasks."""
        records = self.records
        path = ledger_file(records.tracks_root, track)

        def held_there(doc: str) -> bool:
            held = records._ledgers.get(path)
            return held is not None and doc in held.local

        if held_there(doc_id):
            return
        st = records._docs.get(doc_id)
        found = {doc_id: st} if st is not None else {}
        if st is None:
            st = records._older(doc_id)
            if st is None:
                return
            found = {doc_id: st}
            if st.kind == "deliverable":
                tasks = {d for d, s in records._history({doc_id}).items()
                         if s.kind == "task"
                         and (s.extras or {}).get("deliverable_id") == doc_id}
                if tasks:  # their later lines do not name the deliverable
                    found.update({d: s for d, s in records._history(tasks).items()
                                  if d in tasks and d not in records._docs})
        append_lines(path, [_carry_line(s, track) for d, s in found.items()
                            if not held_there(d)])
        records.refresh()

    def _append(self, track: str | None, line: dict[str, Any]) -> None:
        append_lines(ledger_file(self.records.tracks_root, track), [line])
        self.records.refresh()

    def insert(self, row: dict[str, Any], event: str, by: str) -> bool:
        """False when the id has a record."""
        if self.records.get(row["id"]) is not None:
            return False
        doc, kind, extras = row["id"], row["kind"], row.get("extras") or {}
        now = now_iso()
        cols = {k: row[k] for k in _DEFAULTS if k in row}
        cols.setdefault("created_at", now)
        cols.setdefault("updated_at", now)
        track = self._track(kind, extras)
        self._append(track, {
            "event": event, "op": "insert", "doc": doc, "kind": kind, "track": track,
            "by": by, "at": now, "row": {**cols, "extras": extras},
        })
        return True

    def update(
        self, doc_id: str, new_extras: dict[str, Any], event: str, by: str,
        note: dict[str, Any] | None = None,
    ) -> bool:
        """False when nothing changes. KeyError when there is no record."""
        row = self.records.get(doc_id)
        if row is None:
            raise KeyError(doc_id)
        old, kind = row["extras"] or {}, row["kind"]
        now = now_iso()
        patch = row_patch(old, new_extras, now)
        if patch is None:
            return False
        track = self._track(kind, new_extras) or self._track(kind, old)
        self.carry(doc_id, track)
        line = {"event": event, "op": "patch", "doc": doc_id, "kind": kind,
                "track": track, "by": by, "at": now, **patch}
        for key, value in (note or {}).items():
            line.setdefault(key, value)
        self._append(track, line)
        return True
