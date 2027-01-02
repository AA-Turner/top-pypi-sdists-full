"""DeliveryWaiter: wait for the outbox workers to deliver one run's writes (R15). Each poll it
reads only the workers' progress records; it counts the folders once before it says "delivered".
It never sends a queued write (D1): it only makes sure a worker runs."""

from __future__ import annotations

import time
from dataclasses import replace
from typing import Any, Callable

from probe.sdk.delivery.outbox.progress import STALL_LIMIT_SECONDS, DeliveryErrorKind
from probe.sdk.delivery.outbox.waiter.marks import mark_waiting, touch_mark
from probe.sdk.delivery.outbox.waiter.outcome import WaitOutcome, WaitResult
from probe.sdk.delivery.outbox.waiter.progress_line import ProgressLine, render_stuck_line
from probe.sdk.delivery.status_fields import StatusField
from probe.sdk.delivery.outbox.waiter.scan import (
    RunView,
    count_run,
    queues_holding,
    read_records,
    worker_queues,
)

#: How long nothing may answer before the wait gives up (T1: deploys cause no outage, so this is
#: a real one; the worker keeps trying for its 24 h + 50 budget).
OUTAGE_LIMIT_SECONDS = 600.0
POLL_SECONDS = 0.5
PROGRESS_EVERY_SECONDS = 5.0
#: Worker deaths with nothing delivered before the wait gives up.
CRASH_RESTARTS = 3
#: Kicks with no worker ever taking the lease, and no service promising one, before "nothing here can send
#: them".
NO_SENDER_KICKS = 3
_KICK_EVERY_SECONDS = 2.0
#: The full count runs at most this often while the records say writes are still in line.
_COUNT_EVERY_SECONDS = 5.0
#: ...and this often once they say nothing is left: the wait may be over, and a close that waited
#: out `_COUNT_EVERY_SECONDS` after its last write landed spent a short SIGTERM grace for nothing.
_COUNT_DONE_EVERY_SECONDS = POLL_SECONDS
_MARK_EVERY_SECONDS = 30.0
#: Nothing of the run moved this long: the folders are counted (at most every `_COUNT_EVERY_SECONDS`).
_STILL_SECONDS = 15.0
#: A record older than this (or with no worker on its queue) is checked against the folders.
_RECORD_STALE_SECONDS = 2.0
#: The server said this recently that it is storing the run's queued data (I15d): the run is
#: moving, however long that takes (no time cap, the user's decision).
SERVER_STORING_FRESH_SECONDS = 60.0


class DeliveryWaiter:
    """One wait on one run. ``journal`` is the queue its client writes to; ``kick_own`` starts
    that queue's worker with the client's credential (a token passed in code rides it, R5).
    ``on_poll`` runs after each progress line and once when the wait ends, so the client says what
    the drain met meanwhile (a slowed team, O5). ``queues``: the worker queues counted, every one
    of the outbox by default. ``first_poll``: the first pause between two looks; it doubles up to
    `POLL_SECONDS`. ``cap_deadline``: asked at each poll, it brings the deadline forward
    once the process is ending (a SIGTERM that lands during the wait)."""

    def __init__(
        self,
        journal: Any,
        run_ref: str,
        *,
        kick_own: Callable[[], None] | None = None,
        deadline: float | None = None,
        cap_deadline: Callable[[float | None], float | None] | None = None,
        on_progress: Callable[[str], None] | None = None,
        on_poll: Callable[[], None] | None = None,
        clock: Callable[[], float] = time.monotonic,
        wall: Callable[[], float] = time.time,
        sleep: Callable[[float], None] = time.sleep,
        outage_limit: float = OUTAGE_LIMIT_SECONDS,
        stall_limit: float = STALL_LIMIT_SECONDS,
        min_epoch: int | None = None,
        queues: list | None = None,
        first_poll: float = POLL_SECONDS,
    ) -> None:
        self.journal = journal
        self.run_ref = run_ref
        self.first_poll = first_poll
        self.kick_own = kick_own
        self.deadline = deadline
        self.cap_deadline = cap_deadline
        self.on_progress = on_progress or _print_progress
        self.on_poll = on_poll
        self.clock, self.wall, self.sleep = clock, wall, sleep
        self.outage_limit, self.stall_limit = outage_limit, stall_limit
        #: This attempt's write epoch: an older attempt's writes are refused, never waited for.
        self.min_epoch = min_epoch
        self.queues = worker_queues(journal) if queues is None else queues
        self.line = ProgressLine(run_ref, clock=clock)
        self._view = RunView()
        self._kicks: dict[str, int] = {}
        self._kicked_at: dict[str, float] = {}
        self._seen_alive: dict[str, bool] = {}
        self._deaths = 0
        #: The run's delivered total when its worker first died: a crash loop delivers nothing.
        self._delivered_at_death: int | None = None
        self._old_since: dict[str, float] = {}
        #: Queue dir -> (its progress record's `updated_at` last seen, when that last changed) (`_is_publishing`).
        self._record_moves: dict[str, tuple[float | None, float | None]] = {}
        self._holder: str | None = None
        #: The full count's tallies, kept across counts so each op file is parsed once.
        self._tallies: dict = {}
        #: Queue dir -> `updated_at` of its progress record when this wait began (or last moved).
        self._record_at: dict[str, float | None] = {}
        #: Why the queue that ended the wait as NO_SENDER found no service to take it (T2b).
        self._no_sender_why: str | None = None
        #: This computer's own switch, as the worker's record or a refused drain ask says it.
        self._retired_here: str | None = None
        #: The service's "its drain has not begun sending" was said (once per wait, G1b).
        self._has_said_stuck = False

    # -- the wait ----------------------------------------------------------------------------
    def wait(self) -> WaitResult:
        """Wait until the run's writes are delivered or a stop rule fires (the outcomes table)."""
        self.started = self.clock()
        root = self.journal.outbox_root
        with mark_waiting(root, self.run_ref):
            try:
                return self._loop(root)
            except KeyboardInterrupt:
                self._kick_holding()
                return self._result(WaitOutcome.STOPPED_WAITING, self._count_after_interrupt())
            finally:
                self._poll()

    def _loop(self, root) -> WaitResult:
        self.holding = queues_holding(self.queues, self.run_ref, min_epoch=self.min_epoch)
        if not self.holding:
            return self._settle(self._count())
        initial = read_records(self.queues, self.run_ref)
        self._record_at = {str(q.dir): initial.worker_updated_at.get(str(q.dir)) for q in self.holding}
        self._delivered_at_start: int | None = None
        moved_at = said_at = marked_at = self.clock()
        counted_at: float | None = None
        last_full: RunView | None = None
        last_seen = (None, None)
        poll = self.first_poll
        while True:
            now = self.clock()
            view = self._view = read_records(self.queues, self.run_ref)
            if self._delivered_at_start is None and view.workers:
                self._delivered_at_start = view.delivered_total
            seen = (view.delivered_total, view.pending + view.best_effort + view.held + view.failed)
            if seen != last_seen or self._moved_recently(view, now):
                moved_at, last_seen = now, seen
            in_line = view.pending + view.best_effort
            # The records count every write (an older attempt's too): the folders are counted when
            # they say nothing is left, when they may be behind, and when nothing moved for a while.
            doubt = in_line == 0 or self._is_stale(view) or now - moved_at >= _STILL_SECONDS
            every = _COUNT_EVERY_SECONDS if in_line else 0.0 if poll < POLL_SECONDS else _COUNT_DONE_EVERY_SECONDS
            if doubt and (counted_at is None or now - counted_at >= every):
                counted_at = now
                full = self._count()
                last_full = full
                if full.pending + full.best_effort == 0:
                    return self._settle(full)
            ended = self._stop_rule(view, now, moved_at)
            if ended is not None:
                # A failure is said only once the folders agree something is still in line: a
                # worker can die between its last delivery and its last record.
                full = self._count()
                if full.pending + full.best_effort == 0:
                    return self._settle(full)
                # No worker ever wrote a record (no sender at all): only the folders count them.
                # Either way what is still in line is the folders' count: the records lag them (a
                # write queued after the worker's last record), and said "0 still queued".
                return self._result(ended, _with_counts_of(view, full) if view.updated_at is not None else full)
            self._say_stuck()
            if now - self.started >= PROGRESS_EVERY_SECONDS and now - said_at >= PROGRESS_EVERY_SECONDS:
                said_at = now
                # Overlay the folders' counts when the records lag them so the line never says "0 write(s) left".
                shown = (
                    _with_counts_of(view, last_full)
                    if last_full is not None and (in_line == 0 or self._is_stale(view))
                    else view
                )
                self.on_progress(self.line.render(shown, is_server_storing=self._is_server_storing(view)))
                self._poll()
            if now - marked_at >= _MARK_EVERY_SECONDS:
                marked_at = now
                touch_mark(root, self.run_ref)
            self.sleep(poll)
            poll = min(poll * 2, POLL_SECONDS)

    def _say_stuck(self) -> None:
        """One line, once: the service said a drain of the run's queues started but has not begun sending (G1b)."""
        if self._has_said_stuck:
            return
        from probe.sdk.delivery.outbox.drainers.detached import get_stuck

        for queue in getattr(self, "holding", None) or ():
            stuck = get_stuck(queue.dir)
            if stuck is not None:
                self._has_said_stuck = True
                self.on_progress(render_stuck_line(self.run_ref, stuck))
                return

    def _poll(self) -> None:
        """``on_poll``, which may never end or change the wait."""
        if self.on_poll is not None:
            try:
                self.on_poll()
            except Exception:  # noqa: BLE001 -- see the docstring
                pass

    def _count(self) -> RunView:
        return count_run(self.queues, self.run_ref, self._tallies, min_epoch=self.min_epoch)

    def _count_after_interrupt(self) -> RunView:
        """What a Ctrl-C leaves queued: the folders' count. Before a worker's first record the records say nothing
        is left, and a close on a throwaway disk then skipped its direct close (PR16). A second Ctrl-C keeps them."""
        view = self._view
        try:
            full = self._count()
        except (Exception, KeyboardInterrupt):  # noqa: BLE001 -- the records' view, as before
            return view
        return _with_counts_of(view, full) if view.updated_at is not None else full

    def _is_stale(self, view: RunView) -> bool:
        """The records may be behind the folders: none yet, none newer than a few polls (a
        worker publishes before every sleep), or no worker holds any queue of the run."""
        from probe.sdk.delivery.outbox.lease import _lease_is_free

        if view.updated_at is None or self.wall() - view.updated_at > _RECORD_STALE_SECONDS:
            return True
        return all(_lease_is_free(queue) for queue in self.holding)

    def _moved_recently(self, view: RunView, now: float) -> bool:
        """The record says the run moved since the last poll (a multipart slice is progress too)."""
        last = view.last_progress_at
        if last is not None and self.wall() - last < POLL_SECONDS * 2:
            return True
        return self._is_server_storing(view)

    def _is_server_storing(self, view: RunView) -> bool:
        """The server holds the run's close until its queued data is stored, and said so lately."""
        said = view.server_storing_at
        return said is not None and self.wall() - said < SERVER_STORING_FRESH_SECONDS

    def _stop_rule(self, view: RunView, now: float, moved_at: float) -> WaitOutcome | None:
        """The first rule of the outcomes table that fires, or None to keep waiting."""
        if self.cap_deadline is not None:
            self.deadline = self.cap_deadline(self.deadline)
        if self.deadline is not None and now >= self.deadline:
            return WaitOutcome.OUT_OF_TIME
        blocked = self._blocked(view)
        if blocked is not None:
            return blocked
        tended = self._tend_workers(view, now, moved_at)
        if tended is not None:
            return tended
        if view.unreachable_since is not None and self.wall() - view.unreachable_since >= self.outage_limit:
            return WaitOutcome.UNREACHABLE
        if view.unreachable_since is None and now - moved_at >= 2 * self.stall_limit:
            return WaitOutcome.STALLED
        return None

    def _blocked(self, view: RunView) -> WaitOutcome | None:
        """Paused, the credential refused, or Probe off on this computer: waiting changes none of them, so raise now."""
        from probe.foundation.service_api.start import is_retired
        from probe.sdk.delivery.journal.journal import Journal

        for queue in self.holding:
            if queue.paused:
                return WaitOutcome.PAUSED
            status = Journal.read_status(queue.dir, credential_queues=False) or {}
            if status.get(StatusField.AUTH_BLOCKED_SINCE):
                return WaitOutcome.LOGIN_REFUSED
        if view.login_refused_queues and self._is_login_refused(view):
            return WaitOutcome.LOGIN_REFUSED
        if DeliveryErrorKind.NEEDS_NEWER in view.error_kinds:
            return WaitOutcome.NEEDS_NEWER_SERVICE
        if view.retired_here and is_retired():  # asked now: the record may be from before a sign-in
            self._retired_here = view.retired_here
            return WaitOutcome.RETIRED_HERE
        return None

    def _is_login_refused(self, view: RunView) -> bool:
        """Does every queue that still holds writes of the run wait for a sign-in? Not one whose refusal a sign-in since
        cleared or that is due to be tried again (its record is from before), nor while another queue, of a key that
        works, still has some to send."""
        from probe.sdk.delivery.outbox.drain.credentials import _cooling_refusals

        for queue in self.holding:
            if str(queue.dir) in view.moving_queues:
                return False
            if str(queue.dir) in view.login_refused_queues:
                if not _cooling_refusals(queue):
                    return False
                continue
            left = count_run([queue], self.run_ref, self._tallies, min_epoch=self.min_epoch)  # its record may lag
            if left.pending + left.best_effort:
                return False
        return True

    # -- keeping a worker on each queue that holds the run ----------------------------------
    def _tend_workers(self, view: RunView, now: float, moved_at: float) -> WaitOutcome | None:
        from probe.foundation.service_api.start import is_retired
        from probe.sdk.delivery.outbox.drainers.detached import get_why_not_taken, get_why_retired, is_drain_promised
        from probe.sdk.delivery.outbox.lease import (
            PROGRESS_FEATURE,
            _lease_is_free,
            ask_worker_to_step_aside,
            get_holder_name,
            live_worker_has,
        )

        for queue in list(self.holding):
            key = str(queue.dir)
            if not _lease_is_free(queue):
                if live_worker_has(PROGRESS_FEATURE, key) is False and not self._is_publishing(key, view, now):
                    # R3: an older release publishes no record; ask it to step aside.
                    ask_worker_to_step_aside(PROGRESS_FEATURE, key)
                    since = self._old_since.setdefault(key, now)
                    if now - since >= self.stall_limit:
                        self._holder = get_holder_name(queue)
                        return WaitOutcome.OLD_WORKER
                else:
                    self._old_since.pop(key, None)
                self._seen_alive[key] = True
                self._kicks[key] = 0
                continue
            self._old_since.pop(key, None)
            self._record_moves.pop(key, None)  # the next holder is judged afresh
            if self._seen_alive.pop(key, False) and not view.workers.get(key, (None, True))[1]:
                # Its lease is free and its record never said it exited: it died.
                if self._delivered_at_death is None or view.delivered_total > self._delivered_at_death:
                    self._deaths, self._delivered_at_death = 0, view.delivered_total
                self._deaths += 1
                if self._deaths >= CRASH_RESTARTS:
                    return WaitOutcome.WORKER_CRASH_LOOP
            record_at = view.worker_updated_at.get(key)
            if record_at is not None and record_at != self._record_at.get(key):
                # A worker ran and wrote a fresh record between polls.
                self._record_at[key] = record_at
                self._kicks[key] = 0
            self._retired_here = get_why_retired(queue.dir)
            if self._retired_here and is_retired():  # asked now: a sign-in since turned Probe on
                return WaitOutcome.RETIRED_HERE
            if now - self._kicked_at.get(key, float("-inf")) >= _KICK_EVERY_SECONDS:
                self._kicked_at[key] = now
                self._kick(queue)
                self._kicks[key] = self._kicks.get(key, 0) + 1
                if self._kicks[key] > NO_SENDER_KICKS and not is_drain_promised(queue.dir):
                    still = count_run([queue], self.run_ref, self._tallies, min_epoch=self.min_epoch)
                    if still.pending + still.best_effort == 0:
                        self.holding.remove(queue)
                        continue
                    self._no_sender_why = get_why_not_taken(queue.dir)
                    return WaitOutcome.NO_SENDER
        return None

    def _is_publishing(self, key: str, view: RunView, now: float) -> bool:
        """Has ``key``'s progress record moved within the stall limit? Only the lease holder writes it, so that
        holder publishes records whatever its caps file says (one from another host that recorded no host, before
        0.871, reads as a gone local pid: F11). A holder whose record stopped moving is judged by its caps again."""
        record_at = view.worker_updated_at.get(key)
        # A record unread, or a worker's last as it exited (not the holder's), never counts as one that moved.
        if record_at is not None and not view.workers.get(key, (None, False))[1]:
            seen, moved_at = self._record_moves.get(key, (record_at, None))
            self._record_moves[key] = (record_at, now if record_at != seen else moved_at)
        moved_at = self._record_moves.get(key, (None, None))[1]
        return moved_at is not None and now - moved_at < self.stall_limit

    def _kick(self, queue: Any) -> None:
        """Start the queue's worker: its own with this client's credential, others plainly."""
        try:
            if self.kick_own is not None and queue.dir == self.journal.dir:
                self.kick_own()
            else:
                from probe.sdk.delivery.outbox.drainers.detached import maybe_spawn

                maybe_spawn(str(queue.dir))
        except Exception:  # noqa: BLE001 -- the next poll kicks again
            pass

    def _kick_holding(self) -> None:
        for queue in getattr(self, "holding", None) or self.queues:
            self._kick(queue)

    # -- the result --------------------------------------------------------------------------
    def _settle(self, full: RunView) -> WaitResult:
        """Nothing of the run is queued any more: delivered, or what stayed behind and why."""
        if full.failed > full.unsent:
            outcome = WaitOutcome.REFUSED
        elif full.set_aside:
            # Refused for good (the run in the trash, or a newer attempt owns it): not delivered.
            outcome = WaitOutcome.SET_ASIDE
        elif full.unsent:
            # Kept unsent, never refused: their live send may already be in Probe (`KEY_EXPIRED_KEY`).
            outcome = WaitOutcome.UNSENT
        elif full.held:
            outcome = WaitOutcome.STALLED
        else:
            outcome = WaitOutcome.DELIVERED
        full.delivered_total = self._view.delivered_total
        full.last_error = self._view.last_error
        return self._result(outcome, full)

    def _result(self, outcome: WaitOutcome, view: RunView) -> WaitResult:
        start = getattr(self, "_delivered_at_start", None)
        return WaitResult(
            outcome=outcome,
            run_ref=self.run_ref,
            pending=view.pending,
            pending_bytes=view.pending_bytes,
            held=view.held,
            failed=view.failed,
            unsent=view.unsent,
            discarded=view.discarded,
            set_aside=view.set_aside,
            delivered=max(0, view.delivered_total - (start or 0)) if start is not None else 0,
            first_error=view.last_error,
            waited_seconds=self.clock() - getattr(self, "started", self.clock()),
            holder=self._holder,
            service_version=_get_service_version() if outcome == WaitOutcome.NEEDS_NEWER_SERVICE else None,
            no_sender_why=self._no_sender_why if outcome == WaitOutcome.NO_SENDER else None,
            retired_here=self._retired_here if outcome == WaitOutcome.RETIRED_HERE else None,
        )


def _with_counts_of(view: RunView, full: RunView) -> RunView:
    """The records' view (progress, errors, workers) with the folders' counts of what is left."""
    return replace(
        view, pending=full.pending, pending_bytes=full.pending_bytes, held=full.held, failed=full.failed,
        unsent=full.unsent, discarded=full.discarded, set_aside=full.set_aside, best_effort=full.best_effort,
    )


def _get_service_version() -> str | None:
    from probe.foundation.service_api import handoff

    return handoff.hello_answer().get("service_version")


def _print_progress(line: str) -> None:
    from probe.sdk.capture.logs.early import print_status

    print_status(line)  # outside the run's saved log: the wait's line is not the script's output
