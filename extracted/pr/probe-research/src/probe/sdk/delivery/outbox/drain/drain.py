"""Drain: one drain pass over a queue and its namespaces, FIFO within each run, settling each op."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
from typing import Any, Callable, TYPE_CHECKING

from .....foundation.os_backend import os_backend as oscompat
from .....foundation.compose.compose import fold_parts
from .....foundation.durable.durable import (
    file_lock,
    now_iso)
from probe.sdk.delivery.status_fields import StatusField
from ...ops.awaited import skip_held_slug_checks_in
from ...uploader_slot import mark_queued_sends, settle_slots


#: The report's error when another drain kept the drain lock past the wait (`DrainReport.lock_busy`).
LOCK_BUSY = "another drain holds the lock"
#: How long a run's own pass waits for another process that is putting logged rows in line.
LAND_WAIT_SECONDS = 2.0


@skip_held_slug_checks_in  # it binds and settles held creates itself
def drain(
    journal: Journal,
    *,
    run_ref: str | None = None,
    client_factory: Callable[[dict | None], Any] | None = None,
    wait_for_lock: bool = True,
    lock_timeout: float | None = None,
    promote_timeout: float | None = None,
    on_error: Callable[[Exception], None] | None = None,
    on_delivered: Callable[[str | None], None] | None = None,
    skip_runs: "set | frozenset | None" = None,
    credential_queues: bool = True,
    long_ops: bool = True,
    only_ops: "set | frozenset | None" = None,
    window: "CollectWindow | None" = None,
    priority_runs: "set | frozenset | None" = None,
    set_best_effort_aside: bool = False,
    senders: "SenderClients | None" = None,
    should_take_unreported: bool = False,
    should_use_kept_keys: bool = False,
    limits: "DrainLimits | None" = None,
    should_stop: Callable[[], bool] | None = None,
    _include_receipts: bool = True,
) -> DrainReport:
    """Deliver queued ops, FIFO within each run and runs round-robin (plan 1.6); one pass per
    namespace. Foreground and background drains share it; the worker wraps it in backoff.

    ``run_ref``: a run's barrier, only its ops (no multipart). ``only_ops``: those op ids only.
    ``skip_runs``: runs the caller is backing off. ``lock_timeout`` / ``promote_timeout``: bounded
    waits (None: ``wait_for_lock`` decides / no bound). ``long_ops=False``: no multipart slice.
    ``window`` (a drainer's `CollectWindow`, plan T2): hold a run's telemetry until its
    `send_after`; other callers pass none and send what is queued now.
    ``priority_runs``: runs a `finish()` is waiting on (R2): their lanes go first.
    ``set_best_effort_aside``: the worker's passes only (it lets held writes out again): a failing
    best-effort write leaves its run's line at once instead of holding it (`outbox/held`).
    ``should_take_unreported``: the worker's passes only (D1): count and clear the waiting room's and torn
    files' dead letters, since only the worker sends `outbox.drained`. ``should_use_kept_keys``: `probe outbox drain`
    only: a credential queue's writes go with the key it keeps (D6.2, `get_kept_env`), never put in `os.environ`.
    ``limits``: that command's too: what it may still start, and the keys refused since it began.
    ``should_stop``: a `finish()`'s, asked between two ops on the draining thread; True ends the pass there.
    ``senders``: the worker's `SenderClients`, kept across passes (I13); without one a pass builds
    its own and closes them at its end. ``client_factory``: tests. ``on_error`` may raise to keep
    the op as it was; ``on_delivered`` runs after a delivery is durable and cannot fail it.
    DESIGN.md has the full contract."""
    if _include_receipts and not journal.receipt_enabled:
        namespaces = journal.namespaces()
        if len(namespaces) > 1:
            combined = _drain_namespaces(
                namespaces,
                run_ref=run_ref,
                client_factory=client_factory,
                wait_for_lock=wait_for_lock,
                lock_timeout=lock_timeout,
                promote_timeout=promote_timeout,
                on_error=on_error,
                on_delivered=on_delivered,
                skip_runs=skip_runs,
                credential_queues=credential_queues,
                long_ops=long_ops,
                only_ops=only_ops,
                window=window,
                priority_runs=priority_runs,
                set_best_effort_aside=set_best_effort_aside,
                senders=senders,
                should_take_unreported=should_take_unreported,
                should_use_kept_keys=should_use_kept_keys,
                limits=limits,
                should_stop=should_stop,
            )
            _drop_sent_records(journal)
            return combined
    options = DrainOptions(
        run_ref=run_ref,
        client_factory=client_factory,
        wait_for_lock=wait_for_lock,
        lock_timeout=lock_timeout,
        promote_timeout=promote_timeout,
        on_error=on_error,
        on_delivered=on_delivered,
        skip_runs=skip_runs,
        long_ops=long_ops,
        only_ops=only_ops,
        window=window,
        priority_runs=priority_runs,
        set_best_effort_aside=set_best_effort_aside,
        senders=senders,
        should_take_unreported=should_take_unreported,
        should_use_kept_keys=should_use_kept_keys,
        limits=limits,
        should_stop=should_stop,
    )
    report = DrainPass(journal, options).run()
    kept = KeptKey.find(journal.dir) if not report.remaining else None
    if kept is not None:
        kept.clear_if_empty()  # a credential queue's key leaves the disk with its last write, receipt ones too (D6.2)
    if _include_receipts:
        _drop_sent_records(journal)
    return report


def _drop_sent_records(journal: Journal) -> None:
    """The records of the runs that ended before their files were sent (`left_records/`). One look when there are none."""
    from ..left_records import LeftRecords

    left = LeftRecords(journal.outbox_root)
    if not left.path.is_dir():
        return
    from ....capture.outputs.liveness.left_windows import drop_left_window
    from ...sink import get_state_folder, run_on_home

    left.drop_sent(lambda entry: run_on_home(lambda: drop_left_window(entry), False, get_state_folder()))


def _drain_namespaces(
    namespaces: list,
    *,
    run_ref,
    client_factory,
    wait_for_lock,
    lock_timeout,
    promote_timeout,
    on_error,
    on_delivered,
    skip_runs,
    credential_queues,
    long_ops,
    only_ops,
    window,
    priority_runs=None,
    set_best_effort_aside=False,
    senders=None,
    should_take_unreported=False,
    should_use_kept_keys=False,
    limits=None,
    should_stop=None,
) -> DrainReport:
    """One pass per namespace (the root queue and its credential queues), reports summed."""
    combined = DrainReport()
    own = namespaces[0].dir  # `Journal.namespaces` lists the drained queue first
    for queue in namespaces:
        credential_dir = _get_credential_queue(queue.dir)
        if not credential_queues and credential_dir not in (None, own):
            # The root's detached worker: each credential queue has its own,
            # started by a writer holding that credential (#2041 round 3). This one
            # could only hold their writes, and keep its lease doing it. A credential
            # queue's own worker still sends it and its receipt namespace (batch B #2).
            continue
        if queue.dir.parent.name == CREDENTIAL_NAMESPACE and _queue_is_empty(queue.dir):
            # An idle credential queue: nothing to lock, scan or rewrite status for
            # (#2041 round 3: hundreds of them made every pass slow). A key still kept goes (D6.2).
            KeptKey(queue.dir).clear_if_empty()
            continue
        part = drain(
            queue,
            run_ref=run_ref,
            client_factory=client_factory,
            wait_for_lock=wait_for_lock,
            lock_timeout=lock_timeout,
            promote_timeout=promote_timeout,
            on_error=on_error,
            on_delivered=on_delivered,
            skip_runs=skip_runs,
            long_ops=long_ops,
            only_ops=only_ops,
            window=window,
            priority_runs=priority_runs,
            set_best_effort_aside=set_best_effort_aside,
            senders=senders,
            should_take_unreported=should_take_unreported,
            should_use_kept_keys=should_use_kept_keys,
            limits=limits,
            should_stop=should_stop,
            _include_receipts=False,
        )
        _add_part_report(combined, part)
    return combined


def _get_credential_queue(directory: Path) -> Path | None:
    """The credential queue ``directory`` is, or holds as its receipt namespace; None for the root's."""
    for folder in (directory, directory.parent):
        if folder.parent.name == CREDENTIAL_NAMESPACE:
            return folder
    return None


def _add_part_report(combined: DrainReport, part: DrainReport) -> None:
    """Fold one namespace's report into the pass total."""
    combined.delivered += part.delivered
    combined.dead_lettered += part.dead_lettered
    combined.remaining += part.remaining
    combined.spilled += part.spilled
    if part.auth_blocked and not combined.auth_blocked:
        combined.auth_status = part.auth_status
        combined.auth_message = part.auth_message
        combined.auth_context = part.auth_context
    combined.auth_blocked |= part.auth_blocked
    combined.queue_auth_stopped |= part.queue_auth_stopped
    combined.credential_refused += part.credential_refused
    combined.close_held += part.close_held
    combined.permanently_held += part.permanently_held
    combined.auth_refusals.extend(part.auth_refusals)
    combined.held_reasons.extend(
        r for r in part.held_reasons if r not in combined.held_reasons
    )
    combined.stopped_transient |= part.stopped_transient
    combined.held_back += part.held_back
    combined.credential_held += part.credential_held
    combined.errors.extend([error for error in part.errors if error not in combined.errors])  # each queue says `wal/`'s
    combined.deadline_reached |= part.deadline_reached
    combined.lock_busy |= part.lock_busy
    combined.unreachable |= part.unreachable
    combined.retired_here = combined.retired_here or part.retired_here
    if part.queued_runs is not None:
        combined.queued_runs = (combined.queued_runs or set()) | part.queued_runs
    combined.unknown_kinds += part.unknown_kinds
    combined.in_progress += part.in_progress
    combined.replaced += part.replaced
    combined.repeated_closes += part.repeated_closes
    combined.coalesced += part.coalesced
    combined.skipped += part.skipped
    combined.dead_letter_records.extend(part.dead_letter_records)
    combined.retried_letter_records.extend(part.retried_letter_records)
    combined.progressed_runs |= part.progressed_runs
    combined.busy_runs |= part.busy_runs
    for reason, counts in part.set_aside.items():
        combined.set_aside.setdefault(reason, DiscardCounts()).merge(counts)
    combined.set_aside_refs |= part.set_aside_refs
    for lane, stall in part.stalled_runs.items():
        combined.stalled_runs.setdefault(lane, stall)
    if part.retry_after is not None:
        combined.retry_after = max(combined.retry_after or 0.0, part.retry_after)
    combined.deferred += part.deferred
    if part.send_in is not None:
        combined.send_in = (
            part.send_in if combined.send_in is None else min(combined.send_in, part.send_in)
        )
    combined.deferred_loads.update(part.deferred_loads)
    for ref, count in part.delivered_by_run.items():
        combined.delivered_by_run[ref] = combined.delivered_by_run.get(ref, 0) + count
    combined.progressed_refs |= part.progressed_refs
    combined.lane_refs.update(part.lane_refs)
    combined.held_again += part.held_again
    combined.lane_held += part.lane_held
    combined.chat_held += part.chat_held
    combined.chat_lanes.update(part.chat_lanes)
    combined.chat_homes.update(part.chat_homes)
    combined.answered_servers |= part.answered_servers
    combined.failing_servers |= part.failing_servers
    combined.server_storing.update(part.server_storing)
    combined.delivered_ops |= part.delivered_ops


@dataclass(frozen=True)
class DrainOptions:
    """What the caller asked of one pass (see `drain`)."""

    run_ref: str | None = None
    client_factory: Callable[[dict | None], Any] | None = None
    wait_for_lock: bool = True
    lock_timeout: float | None = None
    promote_timeout: float | None = None
    on_error: Callable[[Exception], None] | None = None
    on_delivered: Callable[[str | None], None] | None = None
    skip_runs: "set | frozenset | None" = None
    long_ops: bool = True
    only_ops: "set | frozenset | None" = None
    window: "CollectWindow | None" = None
    priority_runs: "set | frozenset | None" = None
    set_best_effort_aside: bool = False
    senders: "SenderClients | None" = None
    should_take_unreported: bool = False
    should_use_kept_keys: bool = False
    limits: "DrainLimits | None" = None
    should_stop: Callable[[], bool] | None = None


if TYPE_CHECKING:
    from probe.sdk.delivery.outbox.drain.run_drain import DrainLimits
    from probe.sdk.delivery.outbox.drain.window import CollectWindow
    from probe.sdk.delivery.outbox.drain.settle import DrainSettleMixin
    from probe.sdk.delivery.outbox.drain.senders import DrainSendersMixin
    from probe.sdk.delivery.outbox.drain.lanes import DrainLanesMixin

    class _DrainPassParts(
        DrainSettleMixin,
        DrainSendersMixin,
        DrainLanesMixin,
    ):
        """DrainPass's parts as bases, for editors and type checkers; at runtime fold_parts() copies them in."""
else:
    _DrainPassParts = object


class DrainPass(_DrainPassParts):
    """One drain pass over one queue: its state, and the stages `drain` runs in order."""

    def __init__(self, journal: Journal, options: DrainOptions):
        self.journal = journal
        self.options = options
        self.report = DrainReport()
        # Whether an upload LEFT the queue this pass (delivered or dead-lettered): only then can a
        # blob have lost its last reference. `gc_blobs` re-reads the whole queue under the append
        # lock; after a pass that merely TRIED an upload (head of the queue during an outage, every
        # pass) it blocked `log()` ~1 s per pass at 20k ops (review of #2038).
        self.settled_upload = False
        # Petname -> uuid, for this drain only. See _resolved_run_id.
        self.run_ids: dict[str, str] = {}
        # What the closing status recount may reuse instead of re-parsing under the append lock
        # (plan 1.9); filled by the one scan below.
        self.known: dict[str, tuple[int, str | None, bool]] = {}
        self.held_note: str | None = None
        # Per run: queued-at of each blocking op in the outbox's OTHER queues. Read once, only
        # when this pass meets a run's close.
        self.elsewhere: dict | None = None

    def run(self) -> DrainReport:
        """Prepare the queue, take the drain lock, deliver, then settle the status file."""
        if not self._prepare_queue():
            return self.report
        self._start_senders()
        if not self._take_lock():
            return self.report
        try:
            with mark_queued_sends():
                self._deliver_queue()
            settle_slots(self)
        finally:
            self._finish_pass()
        return self.report

    # -- before the lock ----------------------------------------------------------------------
    def _prepare_queue(self) -> bool:
        """Layout, stale temps and waiting uploads; False when the outbox is paused."""
        journal = self.journal
        journal._ensure()
        if journal.receipt_enabled:
            journal._receipt_dirs()
        try:
            journal.sweep_stale_temps()
            journal.prune_producers()  # closed, settled one-run producers over 7 days old (T3)
        except Exception:  # noqa: BLE001 -- hygiene is best-effort
            pass
        if not journal.receipt_enabled:
            # Writes a busy lock spilled in a process that is gone join the queue first (T20).
            move_orphans(journal)
            # Then every process's logged rows, in the order they were logged (T12). A run's own pass waits a little
            # for another process doing it; any other goes on, and the next finds them in line.
            timeout = LAND_WAIT_SECONDS if self.options.run_ref is not None else 0.0
            landing = queue_rows(journal, lock_timeout=timeout)
            self.report.errors += landing.describe()
            if landing.is_busy and self.options.limits is not None:
                self.options.limits.is_landing_busy = True
        if journal.paused:
            self.report.spilled = _count_not_in_line(journal)  # before the folder it moves to
            self.report.remaining = self._count_waiting()
            return False
        if os.path.lexists(journal.paused_file):
            # A copied pause whose source resumed (`copy_pause_from`): writers go by the marker alone, so the
            # drain, which read the source just now, removes it. A rank or job queue has no other sweeper.
            journal.lift_stale_pause(wait=False)
        if not journal.receipt_enabled:
            # Uploads queued before their credential scan become ops first: every new-version drain
            # (worker, barrier, `probe outbox drain`) is a promoter. An item another process holds
            # is left to it.
            try:
                # The lease says "someone is promoting", so a kick meanwhile forks no promote-only
                # worker; items have their own locks, so this promotes with or without the lease.
                with _try_lock(journal.promote_lease):
                    journal.promote_waiting(run_ref=self.options.run_ref, timeout=self.options.promote_timeout)
            except Exception:  # noqa: BLE001 -- items stay waiting; the next pass retries
                pass
        return True

    def _count_waiting(self) -> int:
        """What a pass that never read the queue leaves in it, the large files in their own queue too."""
        parts = 0 if self.journal.receipt_enabled else _multipart_pending_count(self.journal)
        return self.journal._count_dir(self.journal.ops_dir)[0] + parts

    def _take_lock(self) -> bool:
        """The drain lock, or a `lock_busy` report when another drain keeps it past the wait."""
        journal = self.journal
        self.lock_handle = journal.drain_lock.open("a+")
        # A run's close (its barrier, or the uploads it must see through) says it is waiting, so a
        # pass holding the lock gives it up at its next op (#3618).
        urgent = self.options.run_ref is not None or self.options.only_ops is not None
        if not _take_drain_lock(
            self.lock_handle,
            wait_for_lock=self.options.wait_for_lock,
            timeout=self.options.lock_timeout,
            want=journal.drain_want if urgent and not journal.receipt_enabled else None,
        ):
            self.lock_handle.close()
            self.report.spilled = _count_not_in_line(journal)  # before the folder it moves to
            self.report.remaining = self._count_waiting()
            self.report.lock_busy = True
            self.report.errors.append(LOCK_BUSY)
            return False
        self.drain_hold = _DrainHold(journal, self.lock_handle, urgent=urgent, limits=self.options.limits)
        return True

    # -- the queue ------------------------------------------------------------------------------
    def _deliver_queue(self) -> None:
        """Every op of the queue, in lane order, until the pass ends."""
        journal = self.journal
        if journal.receipt_enabled:
            journal.recover_intents()
        # 2.3: a close a dead relaunch held aside goes back in the queue, so this pass delivers
        # it (a stat when nothing is held).
        try:
            restore_abandoned_holds(journal)
        except Exception:  # noqa: BLE001 -- a hold left in place is the old behaviour
            pass
        self._read_queue()
        for position, (path, op) in enumerate(self.queued):
            if not self._handle_op(position, path, op):
                break

    def _handle_op(self, position: int, path: Path, op: dict) -> bool:
        """One queued op: pass over it, hold it, or send it (alone, or with the metric and step
        ops queued behind it: `_partition`). False ends the pass."""
        if path in self.consumed:
            return True  # delivered inside an earlier op's batch
        if self.options.should_stop is not None and self.options.should_stop():
            self.report.deadline_reached = True
            return False
        if self.parallel and path not in self.prefetched and self.cursor <= position:
            if not self._send_upload_window(position):
                return False
        if self._is_not_for_this_pass(path, op):
            return True
        lane = _lane_of(op)
        if self._is_held_for_its_run(path, lane) or self._is_in_collect_window(path, lane):
            return True
        # Between two ops: a close waiting for the drain lock gets it now
        # (#3618). Whatever another drain did meanwhile is on disk.
        try:
            self.drain_hold.between_ops()
        except _LockNotBack:
            self.report.deadline_reached = True
            return False
        if not self.drain_hold.fresh(path, op):
            self.consumed.add(path)
            return True  # another drain sent it, or set it aside, while this pass was away
        if self.drain_hold.busy(lane):
            self.mark_run_busy(lane)
            return True
        if (
            self._needs_newer_sdk(op, lane)
            or self._is_close_held(op, lane)
            or self._is_close_behind_an_upload(op, lane)
            or self._is_behind_a_close(op, lane)
        ):
            return True
        self.journal._scan_forget(path.name)  # attempted: read it fresh next pass
        metric_ops, step_ops = (
            ([], [])
            if self.journal.receipt_enabled
            else _partition(
                self.lanes.get(lane) or [],
                self.lane_index.get(path, 0),
                self.held_back.get(lane),
                still_queued=self.is_still_queued if self.drain_hold.let_go else self.is_unsent,
            )
        )
        sample_ops = (
            []
            if self.journal.receipt_enabled or metric_ops or step_ops
            else _collect_sample_batch(
                self.lanes.get(lane) or [],
                self.lane_index.get(path, 0),
                self.held_back.get(lane),
                still_queued=self.is_still_queued if self.drain_hold.let_go else self.is_unsent,
            )
        )
        batch = [*metric_ops, *step_ops, *sample_ops]
        for item_path, _ in batch:
            self.journal._scan_forget(item_path.name)

        if batch:
            return self._send_batch(path, op, lane, metric_ops, step_ops, sample_ops)
        return self._send_one(path, op, lane)

    # -- after the pass -------------------------------------------------------------------------
    def _finish_pass(self) -> None:
        """Close what the pass opened, gc blobs, write status.json, release the drain lock."""
        journal = self.journal
        report = self.report
        if self.should_close_senders:  # the worker's own outlive the pass (I13)
            self.sender_clients.close()
        if self.settled_upload:  # no upload left the queue: no blob can be unreferenced
            try:
                journal.gc_blobs()
            except Exception:  # noqa: BLE001
                pass
        self._write_status()
        if not journal.receipt_enabled:
            # Plan (g): an upload still in its own queue is still work, so a worker does not
            # exit with one half-sent (status.json's count, which older releases read, stays
            # the shared queue's).
            report.remaining += _multipart_pending_count(journal)
        self.drain_hold.close()
        oscompat.flock(self.lock_handle.fileno(), oscompat.LOCK_UN)
        self.lock_handle.close()
        if report.set_aside:
            # Set aside, not lost by us: a newer attempt owns those runs (T24). Every drain says
            # so (a `finish()`'s, a flush's, the worker's), as a dead letter used to reach
            # `probe outbox status`.
            try:
                from ..... import analytics as _telemetry

                for reason, counts in report.set_aside.items():
                    # A worker's surface in a worker; `sdk` in a script's or a command's own drain.
                    _telemetry.emit_outbox_discarded(
                        counts, reason=reason, surface=_telemetry.get_worker_surface(),
                    )
            except Exception:  # noqa: BLE001 -- telemetry never stops delivery
                pass

    def _write_status(self) -> None:
        """status.json, recounted before the append lock and merged with what is on disk now under it. The lock is
        held only to publish (T20: a 168 s pass's recount under it made an old SDK drop a write): the recount is
        kept when status.json's `generation` is still the one read before it, else redone under the lock, parsing
        only ops newer than it."""
        journal = self.journal
        report = self.report
        journal._ensure()
        before, marks = _read_generation(journal), _read_queue_marks(journal)
        journal.failed_run_finder.read_new_letters(journal.status_file)
        recounted = journal._count_queue(self.known)  # fills `known`, so a recount under the lock parses only new ops
        with file_lock(journal.append_lock):
            # Merged with what is on disk NOW, under the append lock: a `probe login` during
            # this pass cleared the list (clear_auth_block) and writing back the one read at
            # the start undid it (#2041 re-review).
            previous = Journal.read_status(journal.dir, include_receipts=False, keep_idle_refusals=True) or {}
            # D1: the waiting room's and torn files' dead letters (any process) join the report
            # of the worker's pass, the one that sends `outbox.drained`; taken under this lock so
            # each counts once. Any other drain leaves them flagged for it.
            if self.options.should_take_unreported:
                unreported = journal.take_unreported_dead_letters()
                report.dead_lettered += len(unreported)
                report.dead_letter_records.extend(unreported)
            on_disk = previous.get(StatusField.REFUSED_FINGERPRINTS) or {}
            if not isinstance(on_disk, dict):
                on_disk = {}
            scope_on_disk = previous.get(StatusField.SCOPE_REFUSED_FINGERPRINTS) or {}
            if not isinstance(scope_on_disk, dict):
                scope_on_disk = {}
            # A held run the caller backs off is skipped next pass; not recounting its holds
            # wrote `held: 0` while they still waited and the stuck signal flickered. The last
            # count stands for the ops this pass did not look at.
            carried = min(_status_count(previous.get(StatusField.HELD)), report.skipped)
            carried_close = min(_status_count(previous.get(StatusField.CLOSE_HELD)), carried)
            carried_scope = min(_status_count(previous.get(StatusField.SCOPE_HELD)), carried)
            cleared = set(self.cooling) - set(on_disk)
            if before is None or previous.get(StatusField.GENERATION) != before or _read_queue_marks(journal) != marks:
                recounted = None  # written since the recount (an append): it may be missing; recount under the lock
            report.spilled = _count_not_in_line(journal)
            refused_fingerprints = {
                **{fp: at for fp, at in on_disk.items() if fp not in self.delivered_fps},
                **{fp: at for fp, at in self.refused_now.items() if fp not in cleared},
            }
            scope_refused_fingerprints = {
                **{
                    fp: at
                    for fp, at in scope_on_disk.items()
                    if fp in refused_fingerprints and fp not in self.credential_refused_now
                },
                **{
                    fp: at
                    for fp, at in self.scope_refused_now.items()
                    if fp in refused_fingerprints and fp not in cleared and fp not in self.credential_refused_now
                },
            }
            variables_on_disk = previous.get(StatusField.REFUSED_KEY_VARIABLES) or {}
            refused_key_variables = {
                fp: variables
                for fp, variables in {**variables_on_disk, **self.refused_key_variables}.items()
                if fp in refused_fingerprints
            }
            report.remaining = journal._write_status_locked(
                known=self.known,
                recounted=recounted,
                auth_blocked_since=(now_iso() if report.queue_auth_stopped else None),
                held=report.credential_held + report.credential_refused + report.close_held + carried,
                close_held=report.close_held + carried_close,
                scope_held=self.scope_held_count + carried_scope,
                held_at=now_iso(),
                refused_fingerprints=refused_fingerprints,
                scope_refused_fingerprints=scope_refused_fingerprints,
                refused_key_variables=refused_key_variables,
                last_error=_get_last_error(report) or self.held_note,
                new_dead_letters=report.dead_letter_records + report.retried_letter_records,
                discarded_delta=_count_refused_writes(report),
                replaced_delta=report.replaced,
                repeated_closes_delta=report.repeated_closes,
            )


def _count_not_in_line(journal: Journal) -> int:
    """Writes spilled past a busy lock and logged rows not in the queue yet: not delivered, and no pass's to send."""
    return count_spilled(journal.dir) + count_unlanded_rows(journal.dir)


def _count_refused_writes(report: DrainReport) -> int:
    """The writes this pass set aside that the banner names as refused for good: not a finished run's log copy no key
    here can send, which nobody refused (B2), nor a debug log the person's own No stopped."""
    from ..... import analytics as _telemetry

    own = (_telemetry.DiscardReason.AFTER_FINISH_NO_KEY, _telemetry.DiscardReason.FEEDBACK_OFF)
    return sum(counts.writes for reason, counts in report.set_aside.items() if reason not in own)


def _get_last_error(report: DrainReport) -> str | None:
    """The pass's last error for status.json, never a run's wait for its chat's project (`is_waiting_for_chat`):
    that run waits by design, so `probe outbox status` must not read it as something wrong (12-15 smoke)."""
    waits = {stall.error for stall in report.stalled_runs.values() if getattr(stall, "is_waiting_for_chat", False)}
    return next((error for error in reversed(report.errors) if error not in waits), None)


def _read_queue_marks(journal: Journal) -> tuple:
    """What a write to the queue changes besides status.json's `generation`: `.seq` (bumped before an op is
    published, so a writer that died before its status rewrite still shows, Codex on #6809) and `ops/`'s time."""
    try:
        seq = (journal.dir / ".seq").read_text()
    except OSError:
        seq = None
    try:
        ops_changed = journal.ops_dir.stat().st_mtime_ns
    except OSError:
        ops_changed = None
    return seq, ops_changed


def _read_generation(journal: Journal) -> str | None:
    """status.json's `generation` now (no lock: the file is replaced atomically), None without one."""
    try:
        value = json.loads(journal.status_file.read_text()).get(StatusField.GENERATION)
    except (OSError, ValueError, AttributeError):
        return None
    return value if isinstance(value, str) and value else None


from probe.sdk.delivery.journal.spill.spill import count_spilled, move_orphans  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.row_log.landing import queue_rows  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.row_log.row_log import count_unlanded_rows  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.item_locks import _try_lock  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.journal import Journal  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.discards import DiscardCounts  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.paths import _queue_is_empty  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.status_file import _status_count  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    CREDENTIAL_NAMESPACE,
    _lane_of,
)
from probe.sdk.delivery.outbox.drain.coalesce import _partition, _collect_sample_batch  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.holds import restore_abandoned_holds  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.lanes import _multipart_pending_count  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.lock import _DrainHold, _LockNotBack, _take_drain_lock  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.report import DrainReport  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.settle import DrainSettleMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.senders import DrainSendersMixin, SenderClients  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.lanes import DrainLanesMixin  # noqa: E402 -- pieces need each other; the front door loads this one first

# DrainPass's parts read it back at import time, so they load after it and are folded in here.
fold_parts(DrainPass, DrainSettleMixin, DrainSendersMixin, DrainLanesMixin)
from probe.sdk.delivery.outbox.kept_key import KeptKey  # noqa: E402 -- pieces need each other; the front door loads this one first
