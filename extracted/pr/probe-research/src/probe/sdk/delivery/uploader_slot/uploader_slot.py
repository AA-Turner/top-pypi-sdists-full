"""UploaderSlot: a process that writes with its run's token outside a run handle (a `probe` upload, an SDK `Client`)
holds an `uploader` slot, so the job's `finish()` leaves the token on until its writes are stored (plan O, D19b).

Opened by the first write, before it is sent or queued; beaten while writes are pending; released `completed` and the
token's use ended at exit, or by the drainer that sends its last queued write (`settle.py`). Never raises.
"""

from __future__ import annotations

import atexit
import os
import threading
import time
import uuid
import weakref
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import replace
from pathlib import Path
from typing import Any, Callable, Iterator

from ... import routes
from ..ops.ops import UPLOADER_SESSION_KEY
from .record import SlotRecord, delete_record, has_unsent_writes, save_record
from .wire import (INTERVAL_SECONDS, OPEN_BUDGET_SECONDS, REQUEST_BUDGET_SECONDS, BeatAnswer, make_identity, send_beat,
                   send_release_and_end)

#: A run's lease and token routes: a slot's own calls, and a run handle's, never open a slot.
_SLOT_PATH_PARTS = ("/writers/", "/tokens/")

#: Set while a drain sends queued writes: those are another process's, never this one's to hold a slot for.
_is_sending_queued: ContextVar[bool] = ContextVar("probe_sending_queued_writes", default=False)
#: Whether a run handle of this run is open in this process (`sdk/run` registers it: delivery never imports the run).
_run_handle_checks: list[Callable[[str], bool]] = []


def set_run_handle_check(check: Callable[[str], bool]) -> None:
    if check not in _run_handle_checks:
        _run_handle_checks.append(check)


@contextmanager
def mark_queued_sends() -> Iterator[None]:
    token = _is_sending_queued.set(True)
    try:
        yield
    finally:
        _is_sending_queued.reset(token)


def make_transport(settings: Any) -> Any:
    """A transport of the slot's own, once every writer's is closed (a CLI command closes its clients)."""
    from ..transport.transport import Transport

    return Transport(settings)


class UploaderSlot:
    """One run's slot in this process: one session, beaten while its writes are pending."""

    def __init__(self, settings: Any, run_id: str, transport: Any) -> None:
        self.settings = settings
        self.identity = make_identity(run_id, str(uuid.uuid4()), None)
        self.is_refused = False
        self._transport = transport
        self._own_transport: Any = None
        #: Queue folder -> its context: where a record of this slot waits for its drainer.
        self._queues: dict[str, dict | None] = {}
        self._last_write_at = time.monotonic()
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._is_closed = False
        #: Set once its opening beat is answered or given up: a second writer waits for it, never the registry lock.
        self.is_opened = threading.Event()
        #: The server took it once: a later 401 not naming the token ended keeps it.
        self._is_live = False
        #: Queues whose record could not be written yet (a full disk): written again at the next write or exit.
        self._unsaved: set[str] = set()
        #: The writer's own queue: where a slot with no queued write keeps its record when its end goes unanswered.
        self._home: tuple[str, dict | None] | None = None

    @property
    def session_id(self) -> str:
        return self.identity.session_id

    def send_beat(self, *, budget: float = REQUEST_BUDGET_SECONDS) -> None:
        answer, epoch = send_beat(self._get_transport(), self.identity, budget=budget, is_open=self._is_live)
        if epoch is not None and self.identity.write_epoch is None:
            self.identity = replace(self.identity, write_epoch=epoch)
        if answer is BeatAnswer.LIVE:
            self._is_live = True
        elif answer is BeatAnswer.REFUSED:
            self._refuse()

    def note_write(self, transport: Any) -> None:
        if transport is not None and not getattr(transport, "is_closed", False):
            self._transport = transport
        self._last_write_at = time.monotonic()
        self._start_beats()

    def note_home(self, journal: Any) -> None:
        if self._home is None and journal is not None:
            self._home = (str(journal.dir), journal.context)

    def note_queued(self, journal: Any) -> None:
        """A write of the slot is queued in ``journal``: a record goes there, for whoever drains it, and every
        record names every queue holding the session's writes (it ends only once all are sent). The queue counts
        for this process's own end even when its record cannot be written."""
        folder = str(journal.dir)
        with self._lock:
            if self.is_refused or (folder in self._queues and not self._unsaved):
                return
            self._queues[folder] = journal.context
            self._save_records()

    def close(self) -> None:
        """At exit: release and end now, or hand the slot to the drainer of its writes still queued."""
        self._is_closed = True
        self._stop.set()
        if self.is_refused:
            return
        if self._has_unsent():
            with self._lock:
                self._save_records(is_handed_off=True)
            if self._has_unsent() or self._unsaved:  # a drain that sent the last one before the hand-off ends it here
                return
        if send_release_and_end(self._get_transport(), self.identity) is not None:
            self._delete_records()
            return
        with self._lock:  # unanswered: a drain of a queue holding its record tries the release and end again
            if not self._queues and self._home is not None:
                self._queues[self._home[0]] = self._home[1]
            self._save_records(is_handed_off=True)

    def stop(self) -> None:
        """Tests: stop beating; nothing sent."""
        self._is_closed = True
        self._stop.set()

    def _refuse(self) -> None:
        self.is_refused = True
        self._stop.set()
        self._delete_records()

    def _start_beats(self) -> None:
        with self._lock:
            if self._is_closed or self.is_refused or (self._thread is not None and self._thread.is_alive()):
                return
            self._thread = threading.Thread(target=self._run_beats, name="probe-uploader-slot", daemon=True)
            self._thread.start()

    def _run_beats(self) -> None:
        while not self._stop.wait(INTERVAL_SECONDS):
            if self.is_refused or not self._is_pending():
                return  # quiet until the next write starts it again
            self.send_beat()

    def _is_pending(self) -> bool:
        return time.monotonic() - self._last_write_at < 2 * INTERVAL_SECONDS or self._has_unsent()

    def _has_unsent(self) -> bool:
        return any(has_unsent_writes(Path(folder), self.session_id) for folder in list(self._queues))

    def _save_records(self, *, is_handed_off: bool = False) -> None:
        for folder, context in list(self._queues.items()):
            try:
                save_record(Path(folder), self._to_record(context, is_handed_off=is_handed_off))
                self._unsaved.discard(folder)
            except OSError:
                self._unsaved.add(folder)

    def _delete_records(self) -> None:
        for folder in list(self._queues):
            delete_record(Path(folder), self.session_id)

    def _to_record(self, context: dict | None, *, is_handed_off: bool = False) -> SlotRecord:
        from ..outbox.drain.holders import _process_started
        from ....foundation.identity import get_pid_namespace

        identity = self.identity
        owner = {"pid": identity.pid, "started": _process_started(identity.pid), "host": identity.host,
                 "pidns": get_pid_namespace()}
        return SlotRecord(identity.run_id, identity.session_id, identity.write_epoch, identity.host, identity.pid,
                          owner, context, is_handed_off, queues=sorted(self._queues))

    def _get_transport(self) -> Any:
        transport = self._transport
        if transport is not None and not getattr(transport, "is_closed", False):
            return transport
        if self._own_transport is None:
            self._own_transport = make_transport(self.settings)
        return self._own_transport


class UploaderSlots:
    """This process's slots, one per server and run."""

    def __init__(self) -> None:
        self._slots: dict[tuple[str, str], UploaderSlot] = {}
        self._lock = threading.Lock()
        self._is_exit_hooked = False

    def get_slot(self, settings: Any, transport: Any, run_ref: object) -> UploaderSlot | None:
        """The slot a write to ``run_ref`` goes under, opened now when it is the first; None for no slot: not a run
        token (a login or key never opens one), another run, a drain's send, a run handle here, or a refused slot."""
        try:
            run_id = settings.get_bearer_run_id()
        except Exception:  # noqa: BLE001
            return None
        if not run_id or not run_ref or routes.is_foreign_run(run_id, run_ref) or _is_sending_queued.get():
            return None
        if any(check(run_id) for check in list(_run_handle_checks)):
            return None
        key = (str(settings.base_url), str(run_id).lower())
        with self._lock:  # never across a request: a fork meanwhile would leave the child's lock held
            slot = self._slots.get(key)
            is_opener = slot is None
            if is_opener:
                slot = self._slots[key] = UploaderSlot(settings, str(run_id), transport)
                if not self._is_exit_hooked:
                    self._is_exit_hooked = True
                    atexit.register(self.close_all)
        if is_opener:
            try:
                slot.send_beat(budget=OPEN_BUDGET_SECONDS)  # on the write's path: short
            finally:
                slot.is_opened.set()
        else:
            slot.is_opened.wait(OPEN_BUDGET_SECONDS + 1.0)
        if slot.is_refused:
            return None
        slot.note_write(transport)
        return slot

    def close_all(self) -> None:
        with self._lock:
            slots = list(self._slots.values())
        for slot in slots:
            try:
                slot.close()
            except Exception:  # noqa: BLE001 -- the server's 24 h rule ends what this missed
                pass

    def forget_after_fork(self) -> None:
        """In a forked child: its parent's slots are the parent's to end, never the child's (it opens its own)."""
        self._slots = {}
        self._lock = threading.Lock()

    def reset(self) -> None:
        """Tests: forget every slot, sending nothing."""
        with self._lock:
            slots, self._slots = list(self._slots.values()), {}
        for slot in slots:
            slot.stop()


SLOTS = UploaderSlots()
if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=SLOTS.forget_after_fork)


class ClientSlots:
    """A client's door to the slots. Off for a run handle's client (it holds a lease already) and a drainer's."""

    def __init__(self, client: Any) -> None:
        #: Weak: the client's transport and journal hold this door, and a dropped client is freed at once.
        self._client = weakref.ref(client)
        self.is_enabled = True

    def note_write(self, run_ref: object) -> UploaderSlot | None:
        client = self._client()
        if not self.is_enabled or client is None:
            return None
        try:
            slot = SLOTS.get_slot(client.settings, client.transport, run_ref)
            if slot is not None:
                slot.note_home(getattr(client, "journal", None))
            return slot
        except Exception:  # noqa: BLE001 -- a write never fails over its slot
            return None

    def note_sent_path(self, path: str) -> None:
        """The transport's hook (`Transport.write_watch`): a write about to be sent. A slot's own lease and token
        calls are not writes."""
        if self.is_enabled and not any(part in path for part in _SLOT_PATH_PARTS):
            self.note_write(routes.run_ref_of(path))

    def stamp_op(self, journal: Any, op: dict, run_ref: str | None) -> None:
        """The journal's hook (`Journal.uploader_slot`): a queued write carries its slot's session."""
        slot = self.note_write(run_ref)
        if slot is None:
            return
        op[UPLOADER_SESSION_KEY] = slot.session_id  # first: the write is the slot's whether or not its record is
        try:
            slot.note_queued(journal)
        except Exception:  # noqa: BLE001
            pass
