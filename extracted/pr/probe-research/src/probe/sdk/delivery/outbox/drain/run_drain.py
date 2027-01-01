"""`probe outbox drain`: send what is queued and wait for it, also while another process of Probe is sending it, and what
a killed job never got to queue. With `--run RUN`, everything one run left in this outbox: its large files and the writes
set aside for a later retry too."""

from __future__ import annotations

import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from probe.foundation.durable.durable import now_iso
from probe.foundation.retired_mark import get_off_here_notice
from probe.sdk.delivery.journal.failures.discards import DiscardCounts
from probe.sdk.delivery.journal.journal import Journal
from probe.sdk.delivery.ops.ops import _lane_of
from probe.sdk.delivery.outbox.drain.report import DrainReport, QueueSnapshot, WaitingWrite
from probe.sdk.delivery.outbox.drain.server_check import ServerCheck
from probe.sdk.delivery.outbox.held import (
    HELD_CAUSE, HeldCause, held_ops, lane_holds, release_all_sent, release_held, release_sweep_ends,
)

if TYPE_CHECKING:
    from probe.sdk.capture.outputs.orphans import CaptureWait, Orphan

#: How long `--run` goes on with none of its writes moving, once its run is over: on the server (a large file it
#: verifies, a close behind data it stores) or on another process that has the writes.
WAIT_SECONDS = 600.0
#: How long the command goes on in all when the run is still going, or no run is named: a live run's own sender delivers
#: what is left, and a coding agent cuts a command after about two minutes.
SHORT_WAIT_SECONDS = 30.0
#: How often it says what it does.
SAY_SECONDS = 15.0
#: The most it sleeps between two looks, and the longest one round of passes waits for the drain locks; the first round
#: gives up on them sooner, so the wait is said when it starts.
_POLL_SECONDS = 10.0
_FIRST_LOCK_SECONDS = 1.0
#: How long an answer that a run is going, or is over, is good for.
_GOING_SECONDS = 1.0
#: How soon it looks again at writes another process has, or at files that are being picked up.
_HELD_POLL_SECONDS = 1.0
#: How soon it asks again a server that could not be reached, and sends again a write set aside after a failed send.
_FAILED_POLL_SECONDS = 5.0


def drain_outboxes(
    journals: list[Journal], run_ref: str | None = None, *, snapshots: list[QueueSnapshot] | None = None,
    say: Callable[[str], None] | None = None, run_id: str | None = None, started: float | None = None,
) -> list[DrainReport]:
    """One report per outbox. A pass over each, then more while a write queued at the start (``snapshots``) can still
    move and `DrainLimits` allows. ``run_ref``: that run's writes alone. ``say``: told what it does meanwhile.
    ``run_id``: its id, when ``run_ref`` is its slug. ``started``: when the command did, if this is not its first."""
    limits = DrainLimits(run_ref, run_id, started)
    snapshots = snapshots or [QueueSnapshot.take(journal, run_ref) for journal in journals]
    outboxes = waiting = [_Outbox(journal, snapshot, limits, _wait_for_captures(journals, journal, run_ref))
                          for journal, snapshot in zip(journals, snapshots)]
    voice = _Voice(limits, outboxes, say or (lambda _line: None))
    with voice.keep_saying():
        while True:
            lock_timeout = _FIRST_LOCK_SECONDS if limits.waiting_since is None else _POLL_SECONDS / len(waiting)
            for outbox in waiting:
                outbox.drain_once(lock_timeout)
            waiting = [outbox for outbox in waiting if outbox.wait is not None]
            if not waiting or limits.get_seconds_left() <= 0:
                break
            wait = min(outbox.wait for outbox in waiting)
            if wait:
                limits.note_waiting()
                voice.say_waiting(waiting)
                time.sleep(max(0.0, min(wait, _POLL_SECONDS, limits.get_seconds_left())))
    reports = [outbox.get_report() for outbox in outboxes]
    _say_newer(outboxes, reports)
    return reports


class DrainLimits:
    """What bounds one `probe outbox drain`: one clock from its start for all its passes, its own sending and every
    outbox, and the keys Probe refused meanwhile, which it does not ask again."""

    def __init__(self, run_ref: str | None = None, run_id: str | None = None, started: float | None = None) -> None:
        self.run_ref = run_ref
        self._run_id = run_id
        self.moved_at = time.monotonic()
        self.started = self.moved_at if started is None else started
        self.waiting_since: float | None = None
        #: Fingerprint -> when it was refused.
        self.refused_keys: dict[str, str] = {}
        #: Whether the pass under way got as far as a write of its own to send.
        self.is_sending = False
        #: Whether the last pass left logged rows to another process, or an op to the next look at them
        #: (`LandReport.is_busy`): another pass soon is worth it.
        self.is_landing_busy = False
        #: Run -> (when it was looked up, whether it is going): asked for every write of a pass.
        self._going: dict[str, tuple[float, bool]] = {}

    def is_run_going(self, run_ref: object) -> bool:
        from probe.foundation.durable.run_lock import is_run_held

        if not isinstance(run_ref, str):
            return False
        if run_ref == self.run_ref:
            run_ref = self._run_id or run_ref  # a run's lock is named after its id
        now = time.monotonic()
        if run_ref not in self._going or now - self._going[run_ref][0] >= _GOING_SECONDS:
            self._going[run_ref] = now, is_run_held(run_ref)
        return self._going[run_ref][1]

    def is_for_a_run_that_is_over(self) -> bool:
        return self.run_ref is not None and not self.is_run_going(self.run_ref)

    def get_deadline(self) -> float:
        if self.is_for_a_run_that_is_over():
            return self.moved_at + WAIT_SECONDS
        return self.started + SHORT_WAIT_SECONDS

    def get_seconds_left(self) -> float:
        return self.get_deadline() - time.monotonic()

    def can_start(self, op: dict) -> bool:
        """Whether the command may still begin to send ``op``. Past the deadline: no large file, nor a write of a run
        still going, which has a sender of its own. The small writes of a pass under way have nobody else."""
        from probe.sdk.artifact.storage_handlers.multipart import KIND

        self.is_sending = self.get_seconds_left() > 0 or (
            op.get("kind") != KIND and not self.is_run_going(op.get("run_ref")))
        return self.is_sending

    def note_moved(self) -> None:
        """A write of the snapshot moved. Only such a one: a newer write never gives the command more time."""
        self.moved_at = time.monotonic()

    def note_waiting(self) -> None:
        self.waiting_since = self.waiting_since or time.monotonic()

    def note_refused(self, report: DrainReport) -> None:
        for refusal in report.auth_refusals:
            if refusal.get("fingerprint"):
                self.refused_keys.setdefault(refusal["fingerprint"], now_iso())


class _Outbox:
    """One outbox of the command: its passes so far as one report, what of its snapshot is left, and whether that can
    still move. ``captures``: the dead jobs whose files come here once they are picked up."""

    def __init__(self, journal: Journal, snapshot: QueueSnapshot, limits: DrainLimits, captures: CaptureWait) -> None:
        self.journal, self.snapshot, self.limits, self.run_ref = journal, snapshot, limits, limits.run_ref
        self.captures = captures
        self.queues = [queue for queue in journal.namespaces() if not queue.receipt_enabled]
        self.report: DrainReport | None = None
        #: Seconds until another pass is worth it, None when nothing of the snapshot can move.
        self.wait: float | None = 0.0
        #: Whether another process had some of the writes in the last pass, and which runs' (None: any).
        self.is_held = False
        self.held_refs: set | None = None
        self.is_server_missed = False
        self._server_check = ServerCheck()
        self.released_at = limits.started
        if self.run_ref is not None:
            for queue in self.queues:
                release_held(queue.dir, due_only=False, run_ref=self.run_ref)
        self._look()  # before the first pass, which drops the key a recovery needs once the queue is empty
        self.worker_mark = self._read_worker_mark()

    def _look(self, *, should_start: bool = True) -> bool:
        """What is left here, in the outbox and in the folders of dead jobs: what a recovery queued since counts as left
        at the start. Whether such a job's files moved."""
        has_moved = self.captures.look(time.monotonic(), should_start=should_start)
        self.look = self.snapshot.look(self.run_ref)
        for op_id in [op_id for op_id, write in self.look.newer.items() if write.run_ref in self.captures.run_ids]:
            self.look.left[op_id] = self.look.newer.pop(op_id)
            self.snapshot.queued.add(op_id)
        self.snapshot.add_refused(self.captures.run_ids)
        return has_moved

    def drain_once(self, lock_timeout: float) -> None:
        self.limits.is_landing_busy = False
        self._release_set_aside()
        latest = self._send(lock_timeout)
        released = sum(release_sweep_ends(queue) + release_all_sent(queue) for queue in self.queues)
        self.report = latest if self.report is None else _add_counts(self.report, latest)
        before = self.look
        if self._look():
            self.limits.note_moved()
        released += bool(self.look.left.keys() - before.left.keys())
        server_wait = _get_server_wait(latest, {left.run_ref for left in self._list_movable()})
        gone = before.left.keys() - self.look.left.keys()
        is_in_progress = bool(latest.in_progress) and server_wait is None
        if self._has_worker_sent_parts() or is_in_progress or gone - self.snapshot.sweep_rows:
            self.limits.note_moved()
        has_moved = bool(gone) or is_in_progress
        self.is_server_missed = not has_moved and self._is_server_unreachable(latest)
        self.wait = self._get_wait(latest, server_wait, is_worth_a_pass=has_moved or bool(released))

    def _is_server_unreachable(self, latest: DrainReport) -> bool:
        if latest.retired_here:
            return False  # never asked: this computer's own switch stopped it
        if latest.unreachable or self.captures.is_server_missed:
            return True
        if self.limits.waiting_since is None or latest.auth_refusals or not (latest.lock_busy or latest.busy_runs):
            return False  # this pass may have met the server itself
        names = {left.queue_name for left in self._list_movable()}
        return self._server_check.is_unreachable([queue for queue in self.queues if queue.dir.name in names])

    def _release_set_aside(self) -> None:
        """With a run, each of its writes that Probe's background sender set aside meanwhile goes on."""
        now = time.monotonic()
        if self.run_ref is None or now - self.released_at < _FAILED_POLL_SECONDS or not self._count_set_aside():
            return
        self.released_at = now
        for queue in self.queues:
            release_held(queue.dir, due_only=False, run_ref=self.run_ref)

    def _send(self, lock_timeout: float) -> DrainReport:
        """One pass over what the command is for; with a run, its own line, then its large files, which a run's own
        pass leaves alone."""
        if self.run_ref is None:
            return self._run_pass(lock_timeout)
        report = self._run_pass(lock_timeout, run_ref=self.run_ref)
        large = {op_id for op_id, left in self.snapshot.look(self.run_ref).left.items() if left.is_large_file}
        if not large:
            return report
        return _add_counts(report, self._run_pass(lock_timeout, only_ops=large), should_keep_stalls=True)

    def _run_pass(self, lock_timeout: float, **scope) -> DrainReport:
        from probe.sdk.artifact.storage_handlers.multipart.parts import stop_starting_parts
        from probe.sdk.delivery.outbox.drain.drain import drain

        lock_timeout = max(0.0, min(lock_timeout, self.limits.get_seconds_left()))
        try:
            with stop_starting_parts(self.limits.get_deadline()):
                report = drain(self.journal, lock_timeout=lock_timeout, should_use_kept_keys=True, limits=self.limits, **scope)
        finally:
            self.limits.is_sending = False
        self.limits.note_refused(report)
        if report.delivered_ops & self.snapshot.queued - self.snapshot.sweep_rows:
            self.limits.note_moved()
        return report

    def _list_movable(self) -> list[WaitingWrite]:
        """What is left of the snapshot but for the writes of a refused key."""
        return [left for left in self.look.left.values() if left.key not in self.limits.refused_keys]

    def _get_wait(self, latest: DrainReport, server_wait: float | None, *, is_worth_a_pass: bool) -> float | None:
        wait = self._get_write_wait(latest, server_wait, is_worth_a_pass=is_worth_a_pass)
        if not self.captures.is_waiting:
            return wait
        return _HELD_POLL_SECONDS if wait is None else min(wait, _HELD_POLL_SECONDS)

    def _get_write_wait(self, latest: DrainReport, server_wait: float | None, *, is_worth_a_pass: bool) -> float | None:
        movable = self._list_movable()
        busy = {latest.lane_refs.get(lane, lane) for lane in latest.busy_runs}
        is_queue_held = latest.lock_busy or latest.deadline_reached  # the latter: it did not get the lock back
        self.held_refs = None if is_queue_held else busy
        self.is_held = is_queue_held or any(left.run_ref in busy for left in movable)
        if not movable or latest.queue_auth_stopped or latest.retired_here:
            return None
        if server_wait is not None:
            return server_wait
        if self.is_held or self.limits.is_landing_busy:
            return max(_HELD_POLL_SECONDS, latest.retry_after or 0.0)
        if is_worth_a_pass:
            return 0.0
        can_go_later = latest.unreachable or (self.run_ref is not None and self._count_set_aside())
        return max(_FAILED_POLL_SECONDS, latest.retry_after or 0.0) if can_go_later else None

    def _read_worker_mark(self) -> tuple[float | None, int]:
        from probe.sdk.delivery.outbox.waiter.scan import read_records

        if self.run_ref is None:
            return None, 0
        records = read_records(self.queues, self.run_ref)
        return records.last_progress_at, records.delivered_total

    def _has_worker_sent_parts(self) -> bool:
        """Whether Probe's background sender sent parts of a large file of the snapshot since the last look: they change
        no count. It records when the run moved, not which write, so a move with a delivery, or while a newer large file
        waits too, is not taken for one."""
        before, self.worker_mark = self.worker_mark, self._read_worker_mark()
        return (self.worker_mark[0] != before[0] and self.worker_mark[1] == before[1]
                and any(left.is_large_file for left in self.look.left.values())
                and not any(newer.is_large_file for newer in self.look.newer.values()))

    def get_report(self) -> DrainReport:
        """Every pass's counts, all that is left here now, and first among the errors why it is."""
        from probe.sdk.delivery.outbox.drain.drain import LOCK_BUSY

        report = self.report
        self._look(should_start=False)  # one done early may have got writes while others were waited for
        report.remaining = self.look.count() + self.captures.count_files()
        if self.journal.paused:
            return report
        why = [f"{folder} cannot be read: what waits there is not sent" for folder in self.look.unreadable]
        what = self.captures.describe_movable()
        why += [f"{what} not picked up yet: {self._say_again()}"] if what else []
        why += self.captures.explain_stopped(self._say_again())
        why += [reason for reason in (self._explain_left(),) if reason]
        # A pass that was kept out is over: `why` names who still has something, and nothing left has no reason.
        # So is one this computer's own switch stopped: `why` says what turns Probe on, once.
        said = (report.errors if report.retired_here is None
                else [error for error in report.errors if report.retired_here not in error])
        report.errors = [*why, *(error for error in said if error != LOCK_BUSY)]
        return report

    def _explain_left(self) -> str | None:
        """Why writes of the snapshot are still here. No lock says who holds it, so Probe's background sender is named
        beside it when it runs."""
        movable = self._list_movable()
        if not movable:
            return None
        if self.report is not None and self.report.retired_here:
            return f"{self._describe(len(movable))} not sent yet: {self.report.retired_here}"
        if self.has_live_sender(movable):
            return (f"{self._describe(len(movable))} not sent yet: {self._get_run_words()} is still going and its own sender "
                    "delivers them, so there is nothing to do")
        if self.is_server_missed:
            return f"Probe's server cannot be reached, so {self._describe(len(movable))} not sent yet: {self._say_again()}"
        if self.is_held:
            held = [left for left in movable if self._was_held(left)]
            worker = next((name for name in map(_get_worker_name, self.queues) if name), None)
            who = "another Probe process" + (f" (Probe's background sender is {worker})" if worker else "")
            is_stuck = (self.limits.is_for_a_run_that_is_over()
                        and self.limits.moved_at <= (self.limits.waiting_since or self.limits.started))
            stuck = f"nothing of them moved for {WAIT_SECONDS:.0f} s, so stop that process, then " if is_stuck else ""
            return f"{who} still has {self._describe(len(held))}. They stay queued here: {stuck}{self._say_again()}"
        set_aside = self._count_set_aside()
        off_here = get_off_here_notice() if set_aside else None  # nothing was sent, so no answer said so
        if off_here:
            return f"{self._describe(len(movable))} not sent yet: {off_here}"
        if set_aside:
            return (f"{set_aside} write(s) set aside after a failed send: Probe's background sender tries them again by "
                    "itself, `probe outbox retry` puts them back in line now"
                    + (f", and so does this command: {self._say_again()}" if self.run_ref else ""))
        if self.wait is not None:  # the clock ended it
            return f"{self._describe(len(movable))} not sent yet: {self._say_again()}"
        return None

    def has_live_sender(self, writes: list[WaitingWrite]) -> bool:
        """Whether all of ``writes`` are of runs still going, and each has a process that sends it: one had it in the last
        pass, or is the background sender of its queue."""
        if not writes or not all(self.limits.is_run_going(ref) for ref in {write.run_ref for write in writes}):
            return False
        has_worker = {queue.dir.name for queue in self.queues if _get_worker_name(queue)}
        return all(self._was_held(write) or write.queue_name in has_worker for write in writes)

    def explain_newer(self, newer: list[WaitingWrite]) -> str:
        """What becomes of ``newer``, queued since the start."""
        if self.has_live_sender(newer):
            return ": a run still going queued them, and its own sender delivers them"
        is_any_going = any(self.limits.is_run_going(ref) for ref in {write.run_ref for write in newer})
        return "" if is_any_going else ": run this command again before this machine ends"

    def _was_held(self, write: WaitingWrite) -> bool:
        return self.is_held and (self.held_refs is None or write.run_ref in self.held_refs)

    def _count_set_aside(self) -> int:
        """The snapshot's writes that wait because sending one failed: alone in held/, or in line behind it (`hold_lane`).
        One that waits in held/ for others never failed."""
        waits = (HeldCause.WAITS_FOR_RUN, HeldCause.WAITS_FOR_OUTPUTS)
        aside = [op for queue in self.queues for _, op in held_ops(queue.dir) if op.get(HELD_CAUSE) not in waits]
        for queue in self.queues:
            lanes = {marker["lane"] for _, marker in lane_holds(queue.dir)}
            aside += [op for _, op in queue.pending() if _lane_of(op) in lanes] if lanes else []
        return sum(op.get("op_id") in self.look.left for op in aside)

    def _describe(self, count: int) -> str:
        return _describe_writes(count, self.run_ref)

    def _get_run_words(self) -> str:
        return "their run" if self.run_ref is None else "the run"

    def _say_again(self) -> str:
        again = "run this command again before this machine ends"
        return again if self.run_ref else f"{again}, or with `--run RUN`, which waits longer"


class _Voice:
    """What the command says while it goes on: a line when it starts to wait, then one each `SAY_SECONDS`, from a thread,
    as one request of its own can take minutes."""

    def __init__(self, limits: DrainLimits, outboxes: list[_Outbox], say: Callable[[str], None]) -> None:
        self.limits, self.outboxes, self.say = limits, outboxes, say
        self.said_at = limits.started
        self.waits_for: str | None = None
        self.is_server_missed = False
        self.lock, self.is_over = threading.Lock(), threading.Event()

    @contextmanager
    def keep_saying(self):
        thread = threading.Thread(target=self._say_until_over, name="probe-drain-voice", daemon=True)
        thread.start()
        try:
            yield
        finally:
            self.is_over.set()
            thread.join(1.0)

    def _say_until_over(self) -> None:
        while not self.is_over.wait(min(1.0, SAY_SECONDS)):
            try:
                self._say_if_due()
            except Exception:  # noqa: BLE001 -- a line about the sending never stops it
                continue

    def say_waiting(self, waiting: list[_Outbox]) -> None:
        is_first = self.waits_for is None
        self.is_server_missed = any(outbox.is_server_missed for outbox in waiting)
        self.waits_for = "another Probe process" if any(outbox.is_held for outbox in waiting) else "Probe's server"
        self._say_if_due(is_first)

    def _say_if_due(self, is_due: bool = False) -> None:
        with self.lock:
            now = time.monotonic()
            if not is_due and now - self.said_at < SAY_SECONDS:
                return
            count = sum(len(outbox.snapshot.look(self.limits.run_ref).left) for outbox in self.outboxes)
            uncaptured = [what for outbox in self.outboxes if (what := outbox.captures.describe_movable())]
            unknown = [what for outbox in self.outboxes if (what := outbox.captures.describe_unknown())]
            if not (count or uncaptured or unknown) or self.is_over.is_set():
                return
            what = _describe_writes(count, self.limits.run_ref)
            verb = {"Probe's server": "store"}.get(self.waits_for or "", "send")
            doing = f"waiting for {self.waits_for} to {verb}" if self.waits_for and not self.limits.is_sending else "sending"
            if self.is_server_missed and not self.limits.is_sending:
                doing = "waiting to send"
            lines = [*([f"{doing} {what}"] if count else []), *(f"picking up {what}" for what in uncaptured),
                     *(f"finding out whether {what}" for what in unknown)]
            if self.is_server_missed:
                lines.insert(0, "Probe's server cannot be reached")
            self.said_at = now
            self.say("; ".join(lines) + ("" if is_due else f" ({now - self.limits.started:.0f} s so far)"))


def _say_newer(outboxes: list[_Outbox], reports: list[DrainReport]) -> None:
    """Put into ``reports`` that writes queued since the command started are waiting: it does not wait for those."""
    is_all_gone = not any(outbox.look.left or outbox.look.unreadable or outbox.captures.count_files() for outbox in outboxes)
    done = "sent" if not any(report.dead_lettered for report in reports) else "sent or refused"
    for outbox, report in zip(outboxes, reports):
        newer = list(outbox.look.newer.values())
        if not newer:
            continue
        line = (f"everything queued when you started is {done}; {len(newer)} newer ones are waiting" if is_all_gone
                else f"{len(newer)} newer write(s) are waiting too, which this command does not wait for")
        report.errors.insert(0, line + outbox.explain_newer(newer))


def _wait_for_captures(journals: list[Journal], journal: Journal, run_ref: str | None) -> CaptureWait:
    """The windows of dead jobs whose files come to ``journal``'s outbox. One of an outbox this command does not have is
    the first one's to wait for: its files are on this machine all the same."""
    from probe.sdk.capture.outputs.orphans import CaptureWait

    def is_ours(orphan: Orphan) -> bool:
        folder = Path(str(orphan.record.get("journal_dir") or ""))
        around = [other for other in journals if other.dir == folder or other.dir in folder.parents]
        return journal is max(around, key=lambda other: len(other.dir.parts), default=journals[0])

    return CaptureWait(run_ref, is_ours, should_say_unreadable=journal is journals[0])


def _describe_writes(count: int, run_ref: str | None) -> str:
    return f"{count} write(s)" + (f" of run {run_ref}" if run_ref else "")


def _get_worker_name(queue: Journal) -> str | None:
    from probe.sdk.delivery.outbox.lease import get_holder_name

    return get_holder_name(queue)


def _add_counts(earlier: DrainReport, latest: DrainReport, *, should_keep_stalls: bool = False) -> DrainReport:
    """``latest`` with what ``earlier`` sent and lost added, why it lost it, and the keys refused, which are not asked
    again; why else ``earlier`` stopped is over, unless the two are one pass."""
    latest.delivered += earlier.delivered
    latest.dead_lettered += earlier.dead_lettered
    latest.delivered_ops |= earlier.delivered_ops
    if not should_keep_stalls:
        latest.errors[:0] = [record["error"] for record in earlier.dead_letter_records if record.get("error")]
        refused = [str(refusal.get("message")) for refusal in earlier.auth_refusals]
        latest.errors += [error for error in earlier.errors if any(message in error for message in refused)]
    latest.dead_letter_records[:0] = earlier.dead_letter_records
    if earlier.auth_blocked:
        latest.auth_blocked = True
        latest.auth_status, latest.auth_message = earlier.auth_status, earlier.auth_message
        latest.auth_context = earlier.auth_context
        latest.auth_refusals[:0] = earlier.auth_refusals
    for reason, counts in earlier.set_aside.items():
        latest.set_aside.setdefault(reason, DiscardCounts()).merge(counts)
    if should_keep_stalls:
        latest.in_progress += earlier.in_progress
        latest.errors[:0] = earlier.errors
        latest.stopped_transient |= earlier.stopped_transient
        latest.queue_auth_stopped |= earlier.queue_auth_stopped
        latest.deadline_reached |= earlier.deadline_reached
        latest.unreachable |= earlier.unreachable
        latest.retired_here = latest.retired_here or earlier.retired_here
        latest.busy_runs |= earlier.busy_runs
        latest.lock_busy |= earlier.lock_busy
        latest.stalled_runs = {**earlier.stalled_runs, **latest.stalled_runs}
        latest.lane_refs = {**earlier.lane_refs, **latest.lane_refs}
        latest.credential_held += earlier.credential_held
        latest.close_held += earlier.close_held
        latest.permanently_held += earlier.permanently_held
        latest.held_reasons[:0] = earlier.held_reasons
    return latest


def _get_server_wait(report: DrainReport, run_refs: set) -> float | None:
    """Seconds until the server is worth asking again for ``run_refs``, None when nothing of them waits on the server."""
    waits = [stall.retry_after for lane, stall in report.stalled_runs.items()
             if report.lane_refs.get(lane, lane) in run_refs and stall.retry_after is not None
             and not stall.failing and not stall.held]
    return max(1.0, min(waits)) if waits else None
