"""A tokenless Ray worker's note in Ray's KV (outbox T9.9, E9): its machine, outbox folder and how many writes it
leaves there. The write path only counts; every KV read and write runs on the worker's look-out thread (#6859 R3-S1)."""

from __future__ import annotations

import contextlib
import json
import logging
import os
import socket
import threading
import uuid
from typing import Any, Iterator

from . import ray_kv

logger = logging.getLogger(__name__)


def get_process() -> tuple[int, str | None]:
    """This process's pid and kernel start time: a note names its process by both, since pids are reused."""
    from probe.foundation.service_api import procid

    pid = os.getpid()
    return pid, procid.start_time(pid)


def get_machine_prefix(launch_id: str, host: str, node_id: str | None) -> str:
    """Where the notes of ``launch_id``'s workers on one machine are: its host and Ray node id lead the key."""
    return f"{ray_kv.get_left_prefix(launch_id)}{host}:{node_id or '-'}:"


class WorkerNote:
    """A tokenless worker's note of one run, `host:node:pid:<producer id>` under its launch: the look-out puts it at
    attach (count 0), brings its count up to date on each look, and deletes it once all the worker's writes moved
    to the run's token with none queued meanwhile (`settle`). The driver's release names whatever is left."""

    def __init__(self, launch_id: str, ref: str, root: Any) -> None:
        from probe.foundation.service_api import procid

        self.launch_id, self.ref, self.root = launch_id, ref, root
        self.producer_id: str | None = getattr(root, "_producer_id", None)
        self.host = socket.gethostname() or "this machine"
        self.pid, self.started = get_process()
        #: The machine exactly: its Ray node id and this process's pid namespace (None: unreadable, never adopted).
        # Two containers on one host share a hostname under `--net=host`, never a pid namespace (#6859 R4-M2).
        self.node_id, self.pid_namespace = ray_kv.get_node_id(), procid.get_pid_namespace()
        self.key = (f"{get_machine_prefix(launch_id, self.host, self.node_id)}{self.pid}:"
                    f"{self.producer_id or uuid.uuid4().hex}")
        #: Under `_lock`, which the write path takes and no KV call ever holds: this worker's writes of the run in
        #: root as counted here, how many of them no move takes (big-file uploads), the writes being queued now, and
        #: how many landed in all (a move settles the note only if neither of the last two changed).
        self.queued = self.unmovable = self.in_flight = self.landed = 0
        self.is_settled = False
        self._lock = threading.Lock()
        #: Under `_io_lock`, held only by KV calls (one at a time): the note as the KV holds it, None while it is not.
        self.stored: dict | None = None
        self._io_lock = threading.Lock()

    @contextlib.contextmanager
    def count(self, op: dict) -> Iterator[None]:
        """One write of this worker's run as root queues it: counted, with no I/O. An op stamped already (a waiting
        upload being promoted) was counted when it was queued."""
        is_own = op.get("run_ref") == self.ref and "producer_id" not in op
        if is_own:
            with self._lock:
                self.in_flight += 1
        is_queued = False
        try:
            yield
            is_queued = True
        finally:
            if is_own:
                with self._lock:
                    self.in_flight -= 1
                    if is_queued:
                        self.landed, self.queued, self.is_settled = self.landed + 1, self.queued + 1, False

    def is_synced(self) -> bool:
        """Whether the KV holds the note as it should be (the look-out keeps its 5 s cadence until it does)."""
        with self._lock:
            body = None if self.is_settled else self._make_body_locked()
        return body is None or body == self.stored

    def refresh(self) -> None:
        """On the look-out: the KV's note catches up with this worker's count (the first put at attach, a put that
        failed, a new count, a write after a settle). Never raises."""
        with self._io_lock:
            with self._lock:
                body = None if self.is_settled else self._make_body_locked()
            if body is None or body == self.stored:
                return
            try:
                if ray_kv.STORE.put(self.key, json.dumps(body).encode()):
                    self.stored = body
            except Exception as exc:  # noqa: BLE001 -- the next look puts it again
                logger.debug("probe: this worker's note was not left for its launcher (%s)", type(exc).__name__)

    def set_count(self, left: int, unmovable: int, *, since: int) -> None:
        """What a count of root found (`count_left`), plus what landed after ``since`` (`landed` before the count)."""
        with self._lock:
            self.queued, self.unmovable = left + max(self.landed - since, 0), unmovable
            self.is_settled = False
        self.refresh()

    def get_mark(self) -> int | None:
        """Before a move: how many writes landed so far; None while one is being queued (it may land unmoved)."""
        with self._lock:
            return None if self.in_flight else self.landed

    def settle(self, mark: int | None) -> bool:
        """After a move that left none of this worker's writes in root: delete the note, unless a write began or
        landed since ``mark`` (it may be in root, unmoved). Whether it is gone. Raises when the KV does."""
        with self._io_lock:
            with self._lock:
                if mark is None or self.in_flight or self.landed != mark:
                    return False
                self.queued = self.unmovable = 0
                self.is_settled = True
            try:
                ray_kv.STORE.delete(self.key)
            except Exception:
                with self._lock:
                    self.is_settled = False
                raise
            self.stored = None
        with self._lock:
            return self.is_settled and not self.in_flight  # a write since the check: the next look puts it back

    def _make_body_locked(self) -> dict:
        return {"v": ray_kv.ANSWER_VERSION, "launch_id": self.launch_id, "host": self.host, "node_id": self.node_id,
                "pid_namespace": self.pid_namespace, "pid": self.pid, "started": self.started,
                "outbox": str(self.root.dir), "producer_id": self.producer_id,
                "queued": self.queued, "unmovable": self.unmovable}


class NoteWatch:
    """The root queue's `append_watch`: each op goes to its own run's note, so a second deferred run in this process
    never stops the first one's count."""

    def __init__(self) -> None:
        self.notes: dict[str, WorkerNote] = {}

    def __call__(self, op: dict) -> Any:
        note = self.notes.get(op.get("run_ref"))
        return note.count(op) if note is not None else contextlib.nullcontext()


def get_note(root: Any, launch_id: str, ref: str) -> WorkerNote:
    """The note of run ``ref`` on the queue ``root``, made and watched once: a second handle of the run shares it."""
    watch = root.append_watch
    if not isinstance(watch, NoteWatch):
        watch = root.append_watch = NoteWatch()
    note = watch.notes.get(ref)
    if note is None or note.launch_id != launch_id:
        note = watch.notes[ref] = WorkerNote(launch_id, ref, root)
    return note


def count_left(root: Any, ref: str, producer_id: str | None) -> tuple[int, int]:
    """``producer_id``'s writes of run ``ref`` still in ``root``: queued ops, uploads in its waiting room and its
    big-file (multipart) uploads; and how many of them are the last, which no move takes (DESIGN.md E9)."""
    from ...artifact.storage_handlers import multipart

    queued = sum(1 for _, op in root.pending()
                 if op.get("run_ref") == ref and op.get("producer_id") == producer_id
                 and not (op.get("context") or {}).get("principal"))
    waiting = len(root.waiting(run_ref=ref, producer_id=producer_id))
    big = sum(1 for _, op in multipart.pending(root)
              if op.get("run_ref") == ref and op.get("queued_by") == producer_id)
    return queued + waiting + big, big


def adopt_gone_notes(note: WorkerNote, queue: Any, move: Any = None) -> bool:
    """With the run's token: move the writes of each worker of this launch that queued in this same outbox on this
    same machine (Ray node and pid namespace) and whose process is gone (a worker Ray restarted: its pid is not
    alive, or names a process started at another time), then delete its note, or keep it with what is left. Only
    this machine's notes are read (#6859 R4-M3); none when its node or namespace is unreadable. True once each such
    note was dealt with. ``move(producer_id)`` moves one gone worker's writes (default: `move_lane` to ``queue``);
    None when it did not move them now (root's lock kept by a drain, or the worker is closing)."""
    from ..outbox.drain.adoption import move_lane

    if move is None:
        def move(producer_id: str) -> int | None:
            return move_lane(note.root, note.ref, queue, producer_id=producer_id)

    if not note.node_id or note.pid_namespace is None:
        return True  # this machine cannot be told apart from a neighbour container's: nothing is adopted
    is_done = True
    for key in ray_kv.STORE.list_keys(get_machine_prefix(note.launch_id, note.host, note.node_id)):
        raw = ray_kv.STORE.get(key) if key != note.key else None
        body = json.loads(raw) if raw else None
        if not _is_gone_neighbour(note, body):
            continue
        if move(body["producer_id"]) is None:
            is_done = False  # a drain kept root's lock, or the worker is closing: the next look (if any) tries again
            continue
        left, unmovable = count_left(note.root, note.ref, body["producer_id"])
        if left == 0:
            ray_kv.STORE.delete(key)
        elif (left, unmovable) != (body.get("queued"), body.get("unmovable")):
            ray_kv.STORE.put(key, json.dumps({**body, "queued": left, "unmovable": unmovable}).encode())
    return is_done


def _is_gone_neighbour(note: WorkerNote, body: Any) -> bool:
    """Whether ``body`` is the note of another worker on this machine (host, Ray node and pid namespace, each read on
    both sides) and outbox whose process has ended."""
    from probe.foundation.service_api import procid

    if not isinstance(body, dict) or body.get("host") != note.host or body.get("outbox") != str(note.root.dir):
        return False
    if not note.node_id or note.pid_namespace is None or (body.get("node_id"), body.get("pid_namespace")) != (
            note.node_id, note.pid_namespace):
        return False  # another container on this hostname, or one that could not say: its pids are not ours
    producer_id, pid, started = body.get("producer_id"), body.get("pid"), body.get("started")
    if not producer_id or producer_id == note.producer_id or not isinstance(pid, int) or not started:
        return False
    return procid.alive(pid, str(started)) is False
