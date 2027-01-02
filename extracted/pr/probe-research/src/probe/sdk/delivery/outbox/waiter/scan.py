"""The waiter's views of one run across every queue of the outbox: the workers' progress
records (each poll) and one full count of the folders (before it says "delivered", R10)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from probe.foundation.signal_safe import keep_handlers_out
from probe.sdk.delivery.ops.ops import is_past_attempt
from probe.sdk.delivery.outbox.progress import DeliveryErrorKind, QueueTally, load_progress
from probe.sdk.delivery.status_fields import StatusField


#: How long a count waits for another process that is putting logged rows in line.
_LAND_WAIT_SECONDS = 1.0


@dataclass
class RunView:
    """One run summed over the outbox's queues."""

    pending: int = 0
    pending_bytes: int = 0
    held: int = 0
    failed: int = 0
    #: Of ``failed``: kept unsent, as they may already be in Probe (`RunCount.unsent`; counted from the folders only).
    unsent: int = 0
    discarded: int = 0
    #: Writes the server refused for good, dead letters or in discarded/ (counted from the folders only).
    set_aside: int = 0
    #: Every dead letter, best-effort ones too, which ``failed`` leaves out (counted from the folders only).
    dead_letters: int = 0
    #: Best-effort writes still in line: waited for, never a reason to raise.
    best_effort: int = 0
    #: Those set aside after a failure: waited for by nothing (counted from the folders only).
    best_effort_aside: int = 0
    #: The finished run's log copies still here (`RunCount.after_finish`; counted from the folders only).
    after_finish: int = 0
    #: Its big captured outputs still here (`RunCount.after_close`; counted from the folders only).
    after_close: int = 0
    delivered_total: int = 0
    last_progress_at: float | None = None
    unreachable_since: float | None = None
    #: `ProgressRecord.retired_here`, of a queue that still holds this run.
    retired_here: str | None = None
    retry_after_until: float | None = None
    error_kinds: set = field(default_factory=set)
    #: Of the queues whose record still has writes of the run in line: those it says wait for a sign-in, and the others.
    login_refused_queues: set[str] = field(default_factory=set)
    moving_queues: set[str] = field(default_factory=set)
    last_error: str | None = None
    #: Other writes the workers send before this run's, run-less ones included ("N other writes ahead of yours").
    ahead: int = 0
    #: Queue dir -> the record's worker pid, and whether that worker said it exited.
    workers: dict = field(default_factory=dict)
    #: Queue dir -> when that queue's record was last written (epoch seconds).
    worker_updated_at: dict[str, float] = field(default_factory=dict)
    #: When the newest record was written (epoch seconds), None with no record.
    updated_at: float | None = None
    #: I15d: the server holds the run's close until its queued data is stored: the points it
    #: last said were pending, and when (epoch seconds).
    server_pending_points: int | None = None
    server_storing_at: float | None = None

    @property
    def to_send(self) -> int:
        """The run's writes still to send, in line or set aside, whether anything waits for them or not. Not its big
        captured outputs: the run already shows where each is."""
        return self.pending + self.held + self.best_effort + self.best_effort_aside


def worker_queues(journal: Any) -> list:
    """Every queue of ``journal``'s outbox that has a worker of its own: the root and each
    credential queue (a receipt namespace rides its parent's worker)."""
    from probe.sdk.delivery.journal.journal import Journal

    root = Journal(journal.outbox_root, context=journal.context, attribution=journal.attribution, surface=journal.surface)
    return [queue for queue in root.namespaces() if not queue.receipt_enabled]


def read_records(queues: list, run_ref: str) -> RunView:
    """This run as the workers' progress records last said (nothing else is read)."""
    view = RunView()
    for queue in queues:
        record = load_progress(queue.dir)
        if record is None:
            continue
        view.workers[str(queue.dir)] = (record.pid, record.exited)
        view.worker_updated_at[str(queue.dir)] = record.updated_at
        view.updated_at = _latest(view.updated_at, record.updated_at)
        run = record.run(run_ref)
        if run is None:
            continue
        view.pending += run.pending
        view.pending_bytes += run.pending_bytes
        view.held += run.held
        view.failed += run.failed
        view.discarded += run.discarded
        view.best_effort += run.best_effort
        view.delivered_total += run.delivered_total
        view.last_progress_at = _latest(view.last_progress_at, run.last_progress_at)
        if run.pending and run.unreachable_since is not None:
            view.unreachable_since = _earliest(view.unreachable_since, run.unreachable_since)
        if run.pending:
            view.retired_here = view.retired_here or record.retired_here
        view.retry_after_until = _latest(view.retry_after_until, run.retry_after_until)
        if run.last_error_kind:
            view.error_kinds.add(run.last_error_kind)
            view.last_error = run.last_error or view.last_error
        if run.pending or run.best_effort:
            is_refused = run.last_error_kind == DeliveryErrorKind.LOGIN_REFUSED
            (view.login_refused_queues if is_refused else view.moving_queues).add(str(queue.dir))
        view.ahead += _writes_ahead(record, run_ref, run.pending + run.best_effort)
        if run.server_storing_at is not None and (view.server_storing_at or 0.0) < run.server_storing_at:
            view.server_storing_at, view.server_pending_points = run.server_storing_at, run.server_pending_points
    return view


@keep_handlers_out
def count_run(
    queues: list,
    run_ref: str,
    tallies: dict | None = None,
    *,
    min_epoch: int | None = None,
    lock_timeout: float | None = None,
) -> RunView:
    """This run counted from the folders themselves: the one full check (R10). Each queue under
    its append lock, the lock `outbox/held` moves writes under, so a write let out of held/
    between two listings is never read as gone. ``tallies``: kept across counts (each file parsed
    once). ``min_epoch``: leave out an older attempt's writes (the server refuses them). ``lock_timeout``: raise
    `AppendLockBusy` past it instead of waiting on a held append lock. Logged rows are put in line first, before any
    append lock; those that could not be (another process is at it) count as pending."""
    from probe.foundation.durable.durable import file_lock
    from probe.sdk.delivery.journal.row_log.landing import queue_rows
    from probe.sdk.delivery.journal.row_log.row_log import list_unlanded_ops

    view = RunView()
    tallies = {} if tallies is None else tallies
    if queues:
        queue_rows(queues[0], lock_timeout=_LAND_WAIT_SECONDS if lock_timeout is None else min(lock_timeout, _LAND_WAIT_SECONDS))
    for queue in queues:
        # Before the folders: rows landing in between are in `ops/` by then.
        view.pending += sum(not is_past_attempt(op, min_epoch) for _, op in list_unlanded_ops(queue.dir, run_ref))
        tally = tallies.setdefault(str(queue.dir), QueueTally(queue))
        with file_lock(queue.append_lock, timeout=lock_timeout):
            counts, _ = tally.count({run_ref: min_epoch} if min_epoch is not None else None)
        run = counts.get(run_ref)
        if run is None:
            continue
        view.pending += run.pending
        view.pending_bytes += run.pending_bytes
        view.held += run.held
        view.failed += run.failed
        view.unsent += run.unsent
        view.discarded += run.discarded
        view.set_aside += run.set_aside
        view.dead_letters += run.dead_letters
        view.best_effort += run.best_effort
        view.best_effort_aside += run.best_effort_aside
        view.after_finish += run.after_finish
        view.after_close += run.after_close
    return view


def has_nothing_left(journal: Any, run_ref: str, *, min_epoch: int | None = None, lock_timeout: float = 1.0) -> bool:
    """Whether this machine's outbox holds nothing of the run (`count_run`): nothing to send, held, refused or set
    aside. What lets a job end its run token (audit 12-13 T3b): a retry or a drain would send with it. A queue lock
    held past ``lock_timeout`` raises `AppendLockBusy` (the caller then does not end the token)."""
    from probe.sdk.delivery.journal.row_log.row_log import read_unlanded_rows

    queues = worker_queues(journal)
    left = count_run(queues, run_ref, min_epoch=min_epoch, lock_timeout=lock_timeout)
    if any(read_unlanded_rows(queue.dir)[1] for queue in queues):
        return False  # logged rows only a newer release can read: they may be this run's
    return not (left.pending or left.held or left.best_effort or left.best_effort_aside or left.after_finish
                or left.after_close or left.failed or left.set_aside)


@dataclass
class UnsentRun:
    """What of one run is still to deliver on this machine (`find_unsent`): its writes, by the counts' own rules
    (`QueueTally`), the queue files no count could read (any run's: they may be this one's), and whether a queue was
    being written as it was counted (count again)."""

    writes: list = field(default_factory=list)
    unreadable: list[str] = field(default_factory=list)
    is_busy: bool = False


def find_unsent(
    roots: list, run: dict, *, base_url: str | None, fingerprint: str | None, tallies: dict | None = None,
    lock_timeout: float = 1.0,
) -> UnsentRun:
    """Run ``run``'s writes still to deliver in the outboxes ``roots`` (each with its receipt namespace and
    credential queues; a missing one holds nothing). A write is the run's when its ref or upload anchor names it as
    delivery reads them: the id in any spelling, a deferred run's `local:<key>` this machine mapped to it
    (`read_local_run`, from the queue holding the write), or the run's petname queued to the same service
    (`is_same_service`) by the same team, or with no team recorded the same credential: petnames are unique per team
    only. ``tallies``: kept across calls (each file parsed once)."""
    from contextlib import ExitStack

    from probe.foundation.durable.durable import AppendLockBusy, file_lock
    from probe.sdk.delivery.journal.journal import Journal
    from probe.sdk.delivery.outbox.progress import QueueTally

    found = UnsentRun()
    tallies = {} if tallies is None else tallies
    names_run = _RunMatcher(run, base_url=base_url, fingerprint=fingerprint)
    for root in roots:
        if not os.path.isdir(root):
            continue  # no outbox here: nothing queued
        for queue in worker_queues(Journal(str(root))):
            if not os.path.isdir(queue.dir):
                continue
            tally = tallies.setdefault(str(queue.dir), QueueTally(queue))
            writes: list = []
            try:
                # Every folder the count lists moves its writes under its own append lock (a receipt namespace has
                # one of its own): each is held, the queue's first, as `count_run` holds the queue's.
                with ExitStack() as locks:
                    for space in queue.own_namespaces():
                        locks.enter_context(file_lock(space.append_lock, timeout=lock_timeout))
                    tally.count(writes=writes)
            except AppendLockBusy:
                found.is_busy = True
                continue
            found.unreadable += tally.unreadable
            found.writes += [write for write in writes if names_run(write, Path(root))]
    return found


class _RunMatcher:
    """Whether an `UnsentWrite` is the run's (`find_unsent`); each `local:` key is looked up once per call."""

    def __init__(self, run: dict, *, base_url: str | None, fingerprint: str | None) -> None:
        self._id = str(run["id"])
        self._slug = run.get("slug") or None
        self._team = str(run["customer_id"]) if run.get("customer_id") else None
        self._base_url = base_url
        self._fingerprint = fingerprint
        self._local: dict[tuple[str, str], bool] = {}

    def __call__(self, write: Any, root: Path) -> bool:
        facts = write.facts
        return any(isinstance(ref, str) and self._is_run_ref(ref, facts, write.queue_dir, root)
                   for ref in (facts.run_ref, facts.anchor))

    def _is_run_ref(self, ref: str, facts: Any, queue_dir: str, root: Path) -> bool:
        from probe.sdk.delivery.offline.offline import LOCAL_PREFIX
        from probe.sdk.delivery.offline.queue import read_local_run
        from probe.sdk.routes import is_same_run
        from probe.sdk.settings.hosted import is_same_service

        if is_same_run(ref.removeprefix("id:"), self._id):
            return True
        if ref.startswith(LOCAL_PREFIX):
            key = (queue_dir, ref[len(LOCAL_PREFIX):])
            if key not in self._local:
                entry = read_local_run(queue_dir, root, key[1], own_run=self._id) or {}
                self._local[key] = bool(entry.get("id")) and is_same_run(str(entry["id"]), self._id)
            return self._local[key]
        if ref != self._slug or facts.service is None:
            return False
        server, team, fingerprint = facts.service
        if not is_same_service(server, self._base_url):
            return False
        return team == self._team if team and self._team else bool(fingerprint) and fingerprint == self._fingerprint


def queues_holding(queues: list, run_ref: str, *, min_epoch: int | None = None) -> list:
    """The queues with writes of this run still to send (a full count, at the start)."""
    from probe.sdk.delivery.journal.row_log.row_log import list_unlanded_ops

    holding = []
    for queue in queues:
        has_rows = any(not is_past_attempt(op, min_epoch) for _, op in list_unlanded_ops(queue.dir, run_ref))
        counts, _ = QueueTally(queue).count({run_ref: min_epoch} if min_epoch is not None else None)
        run = counts.get(run_ref)
        if has_rows or (run is not None and (run.pending or run.best_effort)):
            holding.append(queue)
    return holding


def find_queued_runs(journal: Any) -> list[str]:
    """The runs with writes still to send anywhere in ``journal``'s outbox, set-aside ones included (they are tried
    again). Counted as `count_run` counts one: logged rows put in line first, each queue under its append lock."""
    from probe.foundation.durable.durable import file_lock
    from probe.sdk.delivery.journal.row_log.landing import queue_rows
    from probe.sdk.delivery.journal.row_log.row_log import list_unlanded_ops

    runs: dict[str, None] = {}
    queues = worker_queues(journal)
    queue_rows(queues[0], lock_timeout=_LAND_WAIT_SECONDS)
    for queue in queues:
        if not queue.dir.is_dir():
            continue
        runs.update(dict.fromkeys(op["run_ref"] for _, op in list_unlanded_ops(queue.dir) if op.get("run_ref")))
        with file_lock(queue.append_lock):
            counts, _ = QueueTally(queue).count()
        runs.update(dict.fromkeys(ref for ref, run in counts.items()
                                  if ref and (run.pending or run.best_effort or run.held)))
    return list(runs)


def _writes_ahead(record: Any, run_ref: str, mine: int) -> int:
    """Writes the workers send before this run's: the waited-for runs ahead of it, or, with the run not among them,
    every write queued but ``mine`` (the run's own, best-effort ones included: `queue_pending` counts them)."""
    if run_ref in record.priority:
        before = record.priority[: record.priority.index(run_ref)]
        return sum((record.run(ref).pending + record.run(ref).best_effort if record.run(ref) else 0) for ref in before)
    return max(0, record.queue_pending - mine)


def _latest(a: float | None, b: float | None) -> float | None:
    return b if a is None else a if b is None else max(a, b)


def _earliest(a: float | None, b: float | None) -> float | None:
    return b if a is None else a if b is None else min(a, b)


#: The server's bound on every age it takes in a beat body (10 years, in seconds).
_AGE_CAP_SECONDS = 315_360_000.0
#: When a run shows several error kinds, the one a person must act on first names it.
_KIND_ORDER = ("login_refused", "refused", "stalled", "unreachable", "transient", "held_elsewhere")


def delivery_summary(journal: Any, run_ref: str) -> dict | None:
    """The beat's ``delivery`` body (R13): this run's backlog as the workers' records last said,
    or None when no worker of this release has a record here. Ages are seconds, finite, capped."""
    import math
    import time

    queues = worker_queues(journal)
    view = read_records(queues, run_ref)
    if not view.workers:
        return None
    now = time.time()
    kinds = [kind for kind in _KIND_ORDER if kind in view.error_kinds]
    body: dict = {
        "pending": view.pending,
        "pending_bytes": view.pending_bytes,
        "held": view.held,
        "failed": view.failed,
        "worker_alive": any(queue.worker_alive() for queue in queues),
        "last_error_kind": kinds[0] if kinds else None,
    }
    oldest = _oldest_pending_at(queues) if view.pending else None
    for key, since in (("oldest_pending_age_s", oldest), ("last_progress_age_s", view.last_progress_at)):
        if since is not None and math.isfinite(now - since):
            body[key] = round(min(max(now - since, 0.0), _AGE_CAP_SECONDS), 3)
    return body


def _oldest_pending_at(queues: list) -> float | None:
    """Epoch seconds of the oldest write still queued in these queues (status.json's banner)."""
    from datetime import datetime

    from probe.sdk.delivery.journal.journal import Journal

    stamps = []
    for queue in queues:
        status = Journal.read_status(queue.dir, include_receipts=False, credential_queues=False) or {}
        try:
            stamps.append(datetime.fromisoformat(str(status[StatusField.OLDEST_PENDING])).timestamp())
        except (KeyError, TypeError, ValueError):
            continue
    return min(stamps) if stamps else None
