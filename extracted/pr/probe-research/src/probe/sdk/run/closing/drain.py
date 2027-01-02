"""CloseDrainMixin, Run's methods: drain this run's queued ops within the close deadline, promoting
its waiting uploads first."""

from __future__ import annotations
import math
import os
import time
from dataclasses import dataclass
from typing import Any, Callable

from ....foundation.safe_warn import safe_warn as _diagnostics
from ... import errors
from probe.sdk.run.handle import _UNSET


#: How long `finish()` waits for another process (the worker) to finish scanning
#: this run's queued uploads. Scanning is local and takes seconds; this only
#: bounds a promoter that hung while holding an item.
WAITING_PROMOTE_TIMEOUT = 300.0

#: A SIGTERM's want marker stays fresh this long past its process's deadline (seconds, T16j).
_CLOSE_MARK_SLACK_SECONDS = 5.0

#: The DEFAULT deadline for `finish()` (plan 0.2, decision D1), in seconds;
#: ``flush_timeout=`` or ``PROBE_FINISH_TIMEOUT_SEC`` overrides it.
#:
#: The default close used to be a hard barrier that made ONE delivery attempt
#: and raised (PR #1679 gave it a 15 s retry, and it still raised after). A
#: close that raises over telemetry breaks the maintainer rule written in
#: `_warn_if_capture_incomplete` -- "nothing, opt-in or otherwise, may block a
#: run" (2026-08-06, argued in design PR #1680) -- and live it raised on 4 of 6
#: ten-step runs whenever the hardware rail's write collided with the drain
#: (a 503 "concurrent telemetry write"). Now every close retries to this
#: deadline, then queues its terminal status BEHIND whatever is still
#: undelivered (`_queue_deferred_finish`) and returns. 600 s outlasts a deploy
#: or an ingress restart and stays under the server's 900 s silence reaper,
#: which the heartbeat keeps at bay while the close waits.
FINISH_TIMEOUT_DEFAULT_SECONDS = 600.0

#: The close loop's waits (first, ceiling), fed to `durable.backoff_delays`
#: like every other durable retry loop (plan 0.6). Short on purpose: someone is
#: waiting on this one, and the first retry of a blip should land in half a
#: second, while the 4 s ceiling keeps a long deadline from hammering a sick
#: server (PR #1679's numbers).
_FINISH_BACKOFF = (0.5, 4.0)

#: The part of the deadline kept back from the drain for the close ITSELF --
#: the final status write, or the deferred-close beacon -- so a drain that runs
#: to the deadline does not leave the terminal write no time at all. At most a
#: quarter of a short deadline.
_CLOSE_RESERVE_SECONDS = 5.0


#: The first pause of an import's wait between two looks, doubling up to a close's: most requests are stored in well
#: under a second, and an import waits once per run.
FIRST_POLL_SECONDS = 0.05


@dataclass(frozen=True)
class SeenRefusals:
    """What the server had refused of a run before a caller's own writes: dead letters by file name, and the run's
    refusals as its row listed them."""

    letters: frozenset[str] = frozenset()
    stored: tuple[dict, ...] = ()


def get_status_deadline(ending: Any, deadline: float) -> float:
    """Until when a close under ``ending`` may send its status: ``deadline``, but one the process makes its own way
    keeps its `LATE_CLOSE_FLOOR_SECONDS`, the grace over or not."""
    from ..launch.preempt import LATE_CLOSE_FLOOR_SECONDS

    return deadline if ending.exit_code is not None else max(deadline, time.monotonic() + LATE_CLOSE_FLOOR_SECONDS)


def _close_reserve(timeout: float) -> float:
    """The slice of the close's budget that must reach the drain and the
    terminal write untouched: every LOCAL-only step before the drain
    (lineage hashing, the hardware collector, capture, upload promotion) is
    bounded to ``deadline - this``, never the raw deadline, so a close whose
    local finalizers spend their whole individual allowance under contention
    still leaves this reserve for delivery. Without it, a SIGTERM close with
    read/write capture on could spend the ENTIRE budget hashing and stopping
    the hardware collector -- both individually bounded to "half of what's
    left" -- and die with nothing sent at all: the run stayed `running`
    (review of the read/write capture flake, #2124 on #2119's budget)."""
    return min(_CLOSE_RESERVE_SECONDS, 0.25 * timeout)


#: D28: the longest a close waits for the worker when its outbox is on a throwaway disk and no limit of
#: the caller's own caps the wait (an explicit `flush_timeout` or `PROBE_FINISH_TIMEOUT_SEC` wins). The
#: wait still ends sooner once nothing moves (the waiter's outage and stall rules); then the close is
#: sent directly, marking what goes with the machine (`_close_preempted_directly`).
THROWAWAY_WAIT_SECONDS = 1800.0

#: The most a throwaway disk's direct close (`_settle_wait`) may take outside a SIGTERM: its own sync write. Also
#: each direct request of `probe run end` under `--flush-timeout`, a close no kill clock cuts short either.
DIRECT_CLOSE_SECONDS = 30.0
#: ...after a limit already spent (`flush_timeout=0`: a Ray trial's close, SIGKILLed 200 ms after Ray's SIGTERM, whose
#: exit kick waits for this close): what is left of that 200 ms. A close cut off here stays queued and is counted lost.
_SPENT_LIMIT_DIRECT_CLOSE_SECONDS = 0.15

#: Each run read after a waited close and during its store wait (bounded; never past a limit the caller set).
_ROW_READ_SECONDS = 10.0
#: Between run reads while a close kept unsent (it may already be in Probe) is looked for on the run.
_LANDED_POLL_SECONDS = 1.0

#: Longest single wait for the drain lock before looking again at what of this
#: run is still queued: the lock's holder (the detached worker, mid-pass) may be
#: delivering exactly those ops.
_FINISH_LOCK_POLL_SECONDS = 1.0


def _make_read_watch(result: Any) -> Callable[[BaseException | None], None]:
    """What a wait with no limit of its own (an import's) does with each read of the run (`_fetch_row_unless_gone`):
    raises the server's final refusal of it, and `DeliveryIncomplete` when Probe is off on this computer
    (`RETIRED_HERE`) or none answered for `OUTAGE_LIMIT_SECONDS` (`UNREACHABLE`). ``result``: the wait's, for that error."""
    from ...delivery.ops.classify import classify
    from ...delivery.outbox.waiter import OUTAGE_LIMIT_SECONDS, DeliveryIncomplete, WaitOutcome

    failing_since: float | None = None

    def note_read(exc: BaseException | None) -> None:
        nonlocal failing_since
        if exc is None:
            failing_since = None
            return
        if classify(exc) in ("auth", "permanent"):
            raise exc
        if (line := getattr(exc, "retired_here", None)) is not None:  # Probe is off here: no read will answer
            result.outcome, result.retired_here = WaitOutcome.RETIRED_HERE, line
            raise DeliveryIncomplete(result) from exc
        failing_since = time.monotonic() if failing_since is None else failing_since
        if time.monotonic() - failing_since >= OUTAGE_LIMIT_SECONDS:
            result.outcome, result.first_error = WaitOutcome.UNREACHABLE, str(exc)
            raise DeliveryIncomplete(result) from exc

    return note_read



class CloseDrainMixin:
    """Part of Run: its methods run with `self` the Run; compose() folds them into Run."""

    def _queued_ops(self, rows) -> list[dict]:
        """This run's ops that are allowed to hold its close.

        ``blocking=False`` ops are excluded: they are best-effort by contract
        (diagnostics), and letting one dead-letter into this set would keep a
        run `running` for the reaper instead of closing it `failed`.
        """
        return [op for _, op in rows if op.get("run_ref") == self.id and op.get("blocking", True)]

    @staticmethod
    def _resolve_finish_timeout(flush_timeout: float | None, *, default: Any = _UNSET) -> float | None:
        """The close's deadline in seconds: ``flush_timeout``, else
        ``PROBE_FINISH_TIMEOUT_SEC``, else ``default`` -- by default
        `FINISH_TIMEOUT_DEFAULT_SECONDS` (600), read at call time; `execute()`
        passes None to keep its one-pass delivery of captured outputs. Read
        ONCE per close, so a mid-close env change cannot extend it. Negative
        means zero: queue everything, wait for nothing."""
        if default is _UNSET:
            default = FINISH_TIMEOUT_DEFAULT_SECONDS
        if flush_timeout is not None:
            return max(float(flush_timeout), 0.0)
        raw = os.environ.get("PROBE_FINISH_TIMEOUT_SEC")
        if raw:
            try:
                return max(float(raw), 0.0)
            except ValueError:
                # Read inside a close: a plain warnings.warn raises under -W error.
                _diagnostics.warn(
                    f"ignoring malformed PROBE_FINISH_TIMEOUT_SEC={raw!r}; "
                    "expected seconds as a float",
                    stacklevel=3,
                )
        return default

    def _drain_until(
        self, drain_deadline: float, *, strict: bool, should_stop: Callable[[], bool] | None = None
    ) -> tuple[list, list, list, int, bool]:
        """Deliver THIS run's ops until none is left or ``drain_deadline``.

        Returns ``(pending, dead, set_aside, delivered, auth_blocked)``: this
        run's blocking ops still queued, its dead letters a retry may deliver,
        this attempt's writes the server refuses for good (the run in the
        trash, a newer attempt owning it: `RunOps.set_aside`; they never land
        either), how many ops the loop delivered, and whether it stopped on a
        refused credential.

        Grown from PR #1679's ``_barrier_drain_with_retry`` (Mahit), which gave
        the old one-attempt hard barrier a bounded retry: a two-second blip --
        a pod rolling, a DNS hiccup, a 502 that recovers at once -- must not
        decide a run whose data is durable on disk. What holds it to its
        deadline now (plan 0.6):

          * the caller wraps it in `transport.deadline_scope`, so every request
            -- each attempt's timeout and every transport-level retry -- ends by
            ``drain_deadline``, not merely each PASS;
          * the drain lock is polled, at most `_FINISH_LOCK_POLL_SECONDS` at a
            time, never blocked on: a detached worker mid-pass cannot hold the
            close past its deadline, and between polls the loop looks at what
            of this run is still queued, since that worker may be delivering it;
          * while it polls, the close says it is waiting (`Journal.drain_want`),
            and a pass gives the lock up at its next op; a pass also lets go of
            it while an upload of its is on the network, keeping only that
            run's lock (#3618). So the close sends its own run's writes in
            seconds behind a 10k-op backlog or a 30 MiB upload of another run,
            where it used to wait out whole passes (~400 s in the swarm);
          * the waits come from `durable.backoff_delays` (`_FINISH_BACKOFF`),
            at least the server's ``Retry-After`` when it named one, and never
            past the deadline.

        Counts only THIS run's ops (`Journal.run_ops`): each op file is parsed
        once, not the whole machine-wide queue after every pass.

        ``strict`` returns at the first dead letter: a strict close refuses on
        it, and waiting cannot heal a permanent rejection (#1679's rule). A
        default close keeps delivering the rest and reports the dead letters on
        the run instead.

        A refused credential (401/403) on THIS run's pass returns at once: only
        a login fixes it, so waiting out the deadline was dead time (review of
        #2011: a 401 held the close 300 s where main raised in 0.01 s). The
        signal is the run-scoped pass's own `auth_blocked`, never the
        machine-wide `auth_blocked_since` in status.json, which a NEIGHBOUR
        run's expired token could have written (#1679).

        ``should_stop``: asked as a SIGTERM is, it ends the loop as one does.
        """
        from ....foundation.durable import durable
        from ...delivery.transport.deadlines import deadline_scope

        mine = self._client.journal.run_ops(self.id)
        this_attempt = self._client.journal.run_ops(self.id, min_epoch=self.write_epoch)
        # Writes of this run queued under ANOTHER credential (#2035) sit in
        # their own queue, where this process cannot deliver them and this
        # queue's order cannot see them. Counted, never waited on: a close is
        # then deferred, and the drain keeps a queued close behind them
        # (#2041 round 3: the close landed first, 5 of 5).
        elsewhere = self._client.journal.run_ops_elsewhere(self.id, min_epoch=self.write_epoch)
        delays = durable.backoff_delays(None, _FINISH_BACKOFF)
        delivered = 0
        cap = self._make_cap(should_stop)
        while True:
            drain_deadline = cap(drain_deadline)
            report = None
            left = drain_deadline - time.monotonic()
            try:
                with deadline_scope(drain_deadline):  # the caller's scope never heard of a SIGTERM
                    report = self._client._drain_for_close(
                        self.id, lock_timeout=max(0.0, min(left, _FINISH_LOCK_POLL_SECONDS)),
                        # One pass sends the whole queue: a SIGTERM meanwhile ends it, and the next has its deadline.
                        should_stop=lambda: cap(drain_deadline) < drain_deadline,
                    )
                delivered += report.delivered
            except Exception:  # noqa: BLE001 -- drain records last_error itself
                pass
            pending = mine.pending()
            dead = mine.get_refused()
            set_aside = this_attempt.set_aside()
            auth_blocked = report is not None and report.auth_blocked
            if not pending:
                return elsewhere.pending(), dead, set_aside, delivered, auth_blocked
            if (strict and (dead or set_aside)) or auth_blocked:
                return pending, dead, set_aside, delivered, auth_blocked
            left = drain_deadline - time.monotonic()
            if left <= 0:
                return pending, dead, set_aside, delivered, False
            if report is not None and report.lock_busy:
                # Already waited on the lock; its holder may be delivering ours.
                continue
            if report is not None and report.delivered:
                delays = durable.backoff_delays(None, _FINISH_BACKOFF)  # progress: stay prompt
            self._sleep_unless_ending(
                durable.honor_retry_after(
                    next(delays),
                    None if report is None else report.retry_after,
                    ceiling=left,
                ),
                cap=cap if should_stop is not None else None,
            )

    def _sleep_unless_ending(self, seconds: float, *, cap: Callable[[float], float] | None = None) -> None:
        """The pause before the next pass, in steps short enough that a SIGTERM meanwhile ends it inside a small budget;
        ``cap``: the caller's own stop (`_make_cap`), looked at as often."""
        from ..launch import preempt

        until = time.monotonic() + seconds
        step = _FINISH_BACKOFF[0] if cap is not None or preempt.is_watching() else seconds
        cap = cap or self._cap_by_ending
        while (left := cap(until) - time.monotonic()) > 0:
            time.sleep(min(left, step))

    def _cap_by_ending(self, limit: float | None) -> float | None:
        """When a wait of this close ends (monotonic): ``limit``, or sooner once a SIGTERM that came after `finish()`
        began is ending the process. It then keeps the reserve a close begun by that SIGTERM keeps, for the direct
        close and the spill (launch/DESIGN.md). Worked out once, when first seen: the reserve shrinks with what is left."""
        from ..launch import preempt

        ending = preempt.ending()
        if ending is None or self._is_finish_for_sigterm:  # that close's own limit came from the ending
            return limit
        if self._ending_wait_limit is None:
            left = ending.close_timeout(math.inf)
            self._ending_wait_limit = time.monotonic() + left - _close_reserve(left)
        return self._ending_wait_limit if limit is None else min(limit, self._ending_wait_limit)

    def _make_cap(self, should_stop: Callable[[], bool] | None) -> Callable[[float | None], float | None]:
        """`_cap_by_ending`, and the past once ``should_stop`` says so: what every wait here asks at each look."""
        if should_stop is None:
            return self._cap_by_ending
        return lambda limit: 0.0 if should_stop() else self._cap_by_ending(limit)

    # -- the worker's close (D1, D2, R6, R15) --------------------------------------------------
    def _delivers_by_worker(self) -> bool:
        """Whether the Probe service's drain sends this run's queued writes (plan D8): a client on
        the default transport, a SIGTERM's close included (D9: it waits for "delivered" within its
        grace, and a throwaway disk's close is sent through the service, `_close_preempted_directly`).
        An injected transport (hosted MCP, tests) cannot be replayed by it (R4)."""
        client = self._client
        # A sandboxed job's own thread sends its queue (N1): its close drains here, as an injected transport's.
        return bool(getattr(client, "_default_transport", False)) and not getattr(
            client, "_drains_by_hand", False
        ) and getattr(client, "_drain_interval", None) is None

    def _start_delivery_for_close(self) -> None:
        """A SIGTERM's close of this run is seconds away (`preempt`): name the run in the outbox's
        want markers, which keeps a drain from leaving (`outbox.linger`), and start the service's
        drain now. The marker goes stale as the grace ends, so one the close never clears (a touch
        after it, a killed process) holds a drain that long, not 120 s. Never raises."""
        if not self._delivers_by_worker():
            return
        from ...delivery.outbox.waiter import touch_mark
        from ..launch import preempt

        ending = preempt.ending()
        left = preempt.budget_seconds() if ending is None else max(0.0, ending.deadline - time.monotonic())
        fresh_for = left + _CLOSE_MARK_SLACK_SECONDS
        touch_mark(self._client.journal.outbox_root, self.id, fresh_for=fresh_for)
        self._client._drainer.start_for_close()

    def _clear_close_mark(self) -> None:
        """No close of this run is on its way any more (it ran, or failed). Never raises."""
        if not self._delivers_by_worker():
            return
        from ...delivery.outbox.waiter import clear_mark

        try:
            clear_mark(self._client.journal.outbox_root, self.id)
        except Exception:  # noqa: BLE001 -- a stale marker only keeps a drain a while
            pass

    def _close_through_worker(
        self, status: str, summary: dict | None, *, verdict_sent: bool, should_warn: bool,
        stuck: list, wait: bool, wait_limit: float | None, deadline: float, warn_by: float,
    ):
        """Close with nothing sent from here but the close itself when the run's queue is empty
        (a sync write, R4); else queue the close behind the data and wait for the worker. ``warn_by``: when the
        capture check's reads end (the close's deadline less its reserve)."""
        from ...delivery.outbox.waiter.scan import count_run, worker_queues
        from ...delivery.transport.deadlines import deadline_scope

        queued = count_run(worker_queues(self._client.journal), self.id, min_epoch=self.write_epoch)
        # Refused writes already in failed/ ride the close's accounting (probe_finish.dead_lettered),
        # and the ones refused for good the count just found (probe_finish.set_aside).
        accounting = self._count_close_accounting(
            self._client.journal.run_ops(self.id).get_refused()
            + self._client.journal.run_ops_elsewhere(self.id).get_refused(),
            set_aside=queued.set_aside,
            deadline=deadline,
        )
        # Best-effort writes count while in line (the exit event lands before the close): waited for,
        # never a reason to raise (one that fails is set aside at once). Refused, set-aside or held
        # writes send the close through the waiter too, so the outcome says what is missing.
        left = queued.pending + queued.held + queued.best_effort + len(stuck)
        # A limit already spent (`flush_timeout=0`: a Ray trial's close, killed 200 ms later) only queues; on a
        # throwaway disk its direct close gets a sliver (`_SPENT_LIMIT_DIRECT_CLOSE_SECONDS`), so the queued close
        # skips its draining beat too. Not a SIGTERM's: its wait ends at the drain deadline, and the close's reserve
        # past it is kept for that direct close (plan D9).
        from ..launch import preempt

        queue_only = preempt.ending() is None and wait_limit is not None and wait_limit <= time.monotonic()
        lost_with = self._get_lost_with_machine() if wait else None
        # Plan D1 = A: with no limit of the caller's, the store wait also ends once nothing is stored for 2 min. D28's
        # cap below is not the caller's: on a throwaway disk both apply.
        stall_seconds = _stored.STALL_SECONDS if wait_limit is None else None
        if wait_limit is None and lost_with is not None:
            wait_limit = time.monotonic() + THROWAWAY_WAIT_SECONDS  # D28: the queue dies with this machine
        if not verdict_sent and not (left or queued.failed or queued.set_aside):
            row = self._close_now(
                status, summary, accounting, should_warn, deadline,
                wait=wait, wait_limit=wait_limit, stall_seconds=stall_seconds, warn_by=warn_by,
            )
            if row is not None:
                return row
        elif not verdict_sent:
            sliver = queue_only and left and lost_with
            with deadline_scope(deadline):  # its draining beat gets what is left of the close's budget
                unrecorded = self._queue_close(status, summary, accounting, left, deferred=not wait, should_beat=not sliver)
            if unrecorded is not None:
                return self._close_unrecorded(unrecorded, wait=wait)
        if not wait:
            return self._hand_close_to_worker(left)
        # Plan D21: the key passed in code goes to the service again, before the wait needs it.
        self._client._hand_key_to_service()
        result = self._wait_for_worker(wait_limit)
        wait_limit, stall_seconds = _stored.cap_limits(self._cap_by_ending, wait_limit, stall_seconds)
        return self._settle_wait(
            result, status, summary, accounting, should_warn, verdict_sent,
            wait_limit=wait_limit, queue_only=queue_only, stall_seconds=stall_seconds,
            warn_by=warn_by, deadline=deadline,
        )

    def _close_now(
        self, status, summary, accounting, should_warn, deadline, *, wait=True, wait_limit=None, stall_seconds=None,
        warn_by=None,
    ):
        """Nothing of the run is queued: the close is one sync write that returns the row. None
        when it fell open into the journal: the worker sends it, and the close waits. The store wait
        after it keeps ``wait_limit`` and ``stall_seconds`` (`_check_stored_data`); ``wait=False`` reads nothing, the
        capture check included (as on the queued path). It ends by ``warn_by`` (default: ``deadline``), never in the
        close's reserve."""
        from ...delivery.transport.deadlines import deadline_scope

        if should_warn and wait:
            self._warn_if_capture_incomplete(by=deadline if warn_by is None else min(warn_by, deadline))
        close_summary = summary
        if accounting:
            close_summary = _with_finish_accounting(summary, {**accounting, "session_id": self.session_id})
        beating = self._hb_thread is not None
        dropped_before = int(getattr(self._client, "dropped_writes", 0) or 0)
        self._terminal_in_flight = status
        with deadline_scope(deadline):
            result = self.set_status(status, ended_at=_now(), summary=close_summary, sync=True, strict=False)
        if result is None:
            # Fell open: journaled, or dropped too (outbox full or unwritable). Only a close that
            # is really queued is the worker's to send (`_settle_journaled_finish`'s rule).
            dropped = int(getattr(self._client, "dropped_writes", 0) or 0) > dropped_before
            if dropped and self._latest_terminal_patch() is None:
                return self._close_unrecorded({"close_unrecorded": True, "remaining": 0}, wait=wait)
            if beating:
                self.start_heartbeat()  # R6: beat until the queued close is delivered
            return None
        self._warn_unrecoverable(accounting, recorded=True)
        self._release_run_lock()
        return self._check_late_answers(result, should_wait=wait, wait_limit=wait_limit, stall_seconds=stall_seconds)

    def _check_late_answers(
        self, row: Any, *, should_wait: bool, wait_limit: float | None, stall_seconds: float | None,
    ) -> Any:
        """The close landed, and this process may have written points answered before they were stored (I15d, T21):
        `_check_stored_data` on the run as it reads now. A failed read (None) leaves the store unknown, not done: the
        waiter reads again. ``finish(wait=False)`` reads nothing. Returns the row it read, else ``row``: the server may
        have held the close until the data was stored, and its answer then still said `running`."""
        if should_wait and can_hold_unstored_data(self._client):
            return self._check_stored_data(
                self._read_fresh_row(wait_limit=wait_limit), wait_limit=wait_limit, stall_seconds=stall_seconds,
            ) or row
        return row

    def _queue_close(self, status, summary, accounting, left: int, *, deferred: bool, should_beat: bool = True):
        """The close, queued behind the run's writes (FIFO). Returns a report only when the
        outbox could not take it. ``should_beat=False``: no draining beat after it (a spent limit's sliver)."""
        if not getattr(self, "_sends_terminal_status", True) and not self._leased():
            self._closed_status = status  # a rank of a shared run: rank 0 and the launcher close it
            return None
        _daemon_channel.run_ended(self.id, status)
        report = self._queue_terminal_op(
            status, summary, left, _now(), None, accounting=accounting, deferred=deferred, should_beat=should_beat
        )
        return report if report.get("close_unrecorded") else None

    def _close_unrecorded(self, report: dict, *, wait: bool):
        """The close neither landed nor reached the outbox: the run stays open until the server's
        reaper ends it. Waiting, that is loss: `DeliveryIncomplete`; not waiting, the report."""
        from ...delivery.outbox.waiter import DeliveryIncomplete, WaitOutcome, WaitResult

        self.stop_heartbeat()
        self._client.hand_off_delivery()
        if not wait:
            return report
        raise DeliveryIncomplete(
            WaitResult(outcome=WaitOutcome.CLOSE_UNRECORDED, run_ref=self.id, pending=int(report.get("remaining") or 0))
        )

    def _hand_close_to_worker(self, left: int) -> dict:
        """``wait=False``: a worker runs, the beat stops, the close rides the queue."""
        self._client.hand_off_delivery()
        self.stop_heartbeat()
        self._release_run_lock()
        return {"finish_queued": True, "delivered": 0, "remaining": left + 1}

    def _wait_for_worker(
        self, wait_limit: float | None, *, should_stop: Callable[[], bool] | None = None, **options: Any,
    ):
        """Wait on the worker for this run (the one waiter, R15), beating meanwhile (R6). ``options``: the waiter's own
        (its stop limits, ``on_progress``, ``first_poll``)."""
        from ...delivery.outbox.waiter import DeliveryWaiter

        return DeliveryWaiter(
            self._client.journal,
            self.id,
            kick_own=lambda: self._client._kick_drainer(force=True),
            deadline=wait_limit,
            cap_deadline=self._make_cap(should_stop),
            min_epoch=self.write_epoch,
            on_poll=getattr(self._client, "_say_team_slowed", None),
            **options,
        ).wait()

    # -- an import's wait ----------------------------------------------------------------------
    def _wait_until_stored(
        self, *, seen: SeenRefusals | None = None, should_raise_refusals: bool = True,
        should_stop: Callable[[], bool] | None = None, on_progress: Callable[[str], None] | None = None,
    ) -> SeenRefusals:
        """Wait, as `finish()` does and with the run left open, until every write of it queued so far is delivered and
        stored. No limit of its own past the waiter's while the run can be read: the server holds what it accepted, so
        sending it again helps nothing. Raises `DeliveryIncomplete` when it ends any other way: refused (but for
        ``seen``, unless ``should_raise_refusals`` is off; a deleted run refuses all), not sendable, ``should_stop``
        said so (`OUT_OF_TIME`), or no read of the run answered for `OUTAGE_LIMIT_SECONDS` (`UNREACHABLE`); a read's
        final refusal (a sign-in) is raised as it is, a Ctrl-C goes on as one. Returns every refusal the run has now,
        for a later call's ``seen``."""
        from ...delivery.outbox.waiter import REFUSED_OUTCOMES, DeliveryIncomplete, WaitOutcome

        seen = seen or SeenRefusals()
        if self._delivers_by_worker():
            self._client._hand_key_to_service()  # plan D21: as a close does, before the wait needs it
            result = self._wait_for_worker(
                None, should_stop=should_stop, on_progress=on_progress, first_poll=FIRST_POLL_SECONDS)
        else:
            result = self._drain_to_result(should_stop)
        if result.outcome == WaitOutcome.STOPPED_WAITING:
            raise KeyboardInterrupt
        letters = self._load_refused_letters()
        if result.outcome in REFUSED_OUTCOMES:
            new = [error for name, error in letters.items() if name not in seen.letters]
            if should_raise_refusals and (new or not seen.letters):  # nothing seen: whatever it counted is new
                result.first_error = next(filter(None, new), result.first_error)
                raise DeliveryIncomplete(result)
            result.outcome = WaitOutcome.STALLED if result.held else WaitOutcome.DELIVERED  # the rest of the run
        if not result.is_delivered:
            self._client._kick_drainer(force=True)  # set aside, it is tried again only by a drain that runs
            raise DeliveryIncomplete(result)
        cap, note_read = self._make_cap(should_stop), _make_read_watch(result)
        try:
            row = _stored.wait_for_stored_data(
                lambda: self._fetch_row_unless_gone(on_read=note_read), self._read_fresh_row(on_read=note_read),
                run_ref=self.id, write_epoch=self.write_epoch, cap_deadline=cap, on_progress=on_progress,
                first_poll=FIRST_POLL_SECONDS, seen_refusals=seen.stored, must_confirm=True,
            )
        except DeliveryIncomplete as exc:
            if should_raise_refusals or exc.outcome not in REFUSED_OUTCOMES:
                raise
            row = self._data  # the read that told them
        except _stored.RunGone as gone:  # deleted meanwhile: nothing of it will be stored
            if should_raise_refusals:
                result.outcome = WaitOutcome.DATA_REFUSED
                result.refusals = [{"kind": "run_gone", "message": {"text": str(gone)}}]
                raise DeliveryIncomplete(result) from gone
            row = {}
        if cap(None) is not None:  # it may have ended for the stop, not for the data
            result.outcome = WaitOutcome.OUT_OF_TIME
            raise DeliveryIncomplete(result)
        return SeenRefusals(frozenset(letters), tuple(_stored.get_refusals(row.get("ingest"))))

    def _drain_to_result(self, should_stop: Callable[[], bool] | None):
        """This run's queue sent from this process (an injected transport, a sandboxed job), said as the waiter says it."""
        from ...delivery.outbox.waiter import OUTAGE_LIMIT_SECONDS, WaitOutcome, WaitResult

        pending, dead, set_aside, delivered, auth_blocked = self._drain_until(
            time.monotonic() + OUTAGE_LIMIT_SECONDS, strict=False, should_stop=should_stop)
        if auth_blocked:
            outcome = WaitOutcome.LOGIN_REFUSED
        elif pending:
            outcome = WaitOutcome.UNREACHABLE if self._make_cap(should_stop)(None) is None else WaitOutcome.OUT_OF_TIME
        else:
            outcome = (WaitOutcome.REFUSED if dead else WaitOutcome.SET_ASIDE if set_aside else WaitOutcome.DELIVERED)
        return WaitResult(outcome=outcome, run_ref=self.id, pending=len(pending), failed=len(dead),
                          set_aside=len(set_aside), delivered=delivered)

    def _load_refused_letters(self) -> dict[str, str | None]:
        """This run's writes the server refused, file name to error: every move keeps the name."""
        import json

        journal, letters = self._client.journal, {}
        for ops in (journal.run_ops(self.id), journal.run_ops_elsewhere(self.id)):
            for path in [*ops.failed(), *ops.set_aside()]:
                try:
                    error = json.loads(path.read_text()).get("last_error")
                except (OSError, ValueError, AttributeError):
                    error = None  # retried or moved meanwhile
                letters[path.name] = error if isinstance(error, str) else None
        return letters

    def _settle_wait(
        self, result, status, summary, accounting, should_warn, verdict_sent, *, wait_limit=None, queue_only=False,
        stall_seconds=None, warn_by=None, deadline=None,
    ):
        """The outcomes table: the row, a queued report (stopped waiting), or `DeliveryIncomplete`. Writes still
        queued on a throwaway disk, whatever ended the wait, go with the machine: the close is sent directly,
        marking them (D28); within a sliver when the caller's limit left no time at all (``queue_only``).
        The capture check ends by ``warn_by``, the close's deadline less its reserve (skipped once it passed); the
        draining beat by the caller's limit, else ``deadline`` (past either: only its own 1 s floor)."""
        from ...delivery.outbox.drain.credentials import get_own_key_variables, render_job_key
        from ...delivery.outbox.waiter import DeliveryIncomplete, WaitOutcome, get_recovery_server, render_drain_command
        from ...delivery.transport.deadlines import deadline_scope
        from ..launch import preempt
        from .close import SERVICE_STOPS_WITH_JOB, _is_service_fate_shared

        self.stop_heartbeat()  # R6: the beat ends with the wait
        landed_row = self._read_landed_unsent_close(result, wait_limit) if result.outcome == WaitOutcome.UNSENT else None
        if landed_row is not None:
            result.outcome = WaitOutcome.DELIVERED
        if result.is_delivered:
            self._release_run_lock()
            if should_warn and not verdict_sent and warn_by is not None:
                self._warn_if_capture_incomplete(by=warn_by)
            self._warn_unrecoverable(accounting, recorded=True)
            row = self._check_stored_data(
                landed_row if landed_row is not None else self._read_row_after_delivery(wait_limit=wait_limit),
                wait_limit=wait_limit, stall_seconds=stall_seconds,
            )
            return row if isinstance(row, dict) else self._make_unread_row()
        left = result.pending + result.held
        lost_with = None
        if left:
            lost_with = self._get_lost_with_machine()
            if lost_with is None and preempt.ending() is not None and _is_service_fate_shared():
                lost_with = SERVICE_STOPS_WITH_JOB  # H2: the service that would send the queued close goes too
        if self._leased() and not (queue_only and lost_with):  # a spent limit's sliver goes to the close itself
            with deadline_scope(deadline if wait_limit is None else wait_limit):  # past it: the beat's 1 s floor
                self._draining_beat()  # the worker keeps sending: the lease stays live meanwhile
        self._release_run_lock()
        if result.outcome == WaitOutcome.NO_SENDER and not self._client._was_key_handed():
            # The key passed in code never reached a service: nothing else can send these (D21).
            result.outcome = WaitOutcome.KEY_NOT_HANDED
            result.outbox = str(self._client.journal.outbox_root)
            result.server = get_recovery_server(self._client.settings.base_url)
            result.key = render_job_key(get_own_key_variables((self._client.journal.context or {}).get("principal")), whose="that")
        if lost_with is not None:
            # The queued close (a lease's release) is one of them: what is lost is the rest, the run's data.
            terminal = self._latest_terminal_patch()
            lost = max(0, left - int(terminal is not None and terminal[0] == "pending"))
            # Counted again: what the server refused during the wait would go unsaid.
            refused = {"dead_lettered": result.failed, "set_aside": result.set_aside}
            accounting = {**accounting, **{key: count for key, count in refused.items() if count}}
            ending = preempt.ending()
            # Bounded like any close's terminal write: past an explicit limit it may not hold the job for minutes, and
            # past a spent one only for what is left of Ray's kill (PR16: it only queued, and died with the disk).
            budget = _SPENT_LIMIT_DIRECT_CLOSE_SECONDS if queue_only else DIRECT_CLOSE_SECONDS
            by = get_status_deadline(ending, ending.deadline) if ending is not None else time.monotonic() + budget
            with deadline_scope(by):
                return self._close_preempted_directly(
                    status, summary, lost, result.delivered, accounting, lost_with,
                    spill_deadline=0.0 if queue_only and ending is None else None,  # no time for a spill at all
                    is_verdict_sent=verdict_sent, has_verdict_landed=verdict_sent and terminal is None and not self._was_verdict_dropped,
                )
        if result.is_still_sending:
            if getattr(self, "_left_without_token", None):  # nothing here sends them (`record_left_without_token`)
                return {"finish_queued": True, "delivered": result.delivered, "remaining": result.pending}
            _diagnostics.warn(
                f"probe: run {self.id}: stopped waiting with {result.pending} write(s) still queued in "
                f"{self._client.journal.outbox_root}; "
                "the background worker keeps sending them, then the run closes; where no Probe service runs, "
                f"`{render_drain_command(self._client, self.id)}` sends them. See `probe outbox status`.",
                stacklevel=5,
            )
            return {"finish_queued": True, "delivered": result.delivered, "remaining": result.pending}
        result.drain_command = render_drain_command(self._client, self.id)
        raise DeliveryIncomplete(result)

    def _read_landed_unsent_close(self, result, wait_limit: float | None) -> dict | None:
        """The run's row when the one write kept unsent (`WaitOutcome.UNSENT`) is this close and the run shows it landed: its
        sync send got no clear answer, and a server that keeps no key could take a second send twice, so it was kept,
        not resent. The run, read until it shows this exact close (`_is_close_on_row`) or the caller's limit (else
        `STALL_SECONDS`; Ctrl-C stops looking), says so; a close that landed leaves failed/ as a landed write does
        (`awaited.settle_made_create`). A letter of another attempt is never this close. None when not shown."""
        import json

        from .terminal import _is_unsent_letter_at

        if (result.failed, result.unsent, result.pending, result.held, result.set_aside) != (1, 1, 0, 0, 0):
            return None
        terminal = self._latest_terminal_patch()
        if terminal is None or terminal[0] != "failed" or not _is_unsent_letter_at(terminal[1]):
            return None
        try:
            letter = json.loads(terminal[1].read_text())
            body = dict(letter["body"])
        except (OSError, ValueError, KeyError, TypeError):
            return None  # retried or swept meanwhile, or no close to look for
        if self.write_epoch is not None and body.get("write_epoch") not in (None, self.write_epoch):
            return None  # an older attempt's close: the write the waiter counted is another
        stop = time.monotonic() + _stored.STALL_SECONDS if wait_limit is None else wait_limit
        try:
            while True:
                stop = self._cap_by_ending(stop)
                row = self._read_fresh_row(wait_limit=stop)
                if isinstance(row, dict) and _is_close_on_row(row, body):
                    break
                left = stop - time.monotonic()
                if not (row is None or isinstance(row, dict)) or left <= 0:
                    return None  # the run is gone, or no time left to look again
                time.sleep(min(_LANDED_POLL_SECONDS, left))  # the last look comes at the limit, not a poll before it
        except KeyboardInterrupt:
            return None  # the person stopped waiting: said as kept unsent, as with no time left
        try:
            self._client.journal.discard_failed_counts(str(letter.get("op_id")), should_set_aside_waiters=False)
        except OSError:
            pass  # the run says it landed; a letter left behind only waits for a person
        return row

    def _check_stored_data(
        self, row: Any, *, wait_limit: float | None = None, stall_seconds: float | None = None,
    ) -> Any:
        """I15d: once delivered, wait until the server STORED the run's queued data, and raise
        `DeliveryIncomplete` for what it refused of this attempt. ``wait_limit`` ends the wait (the
        caller's limit, or D28's cap); ``stall_seconds``, given only when the caller set no limit, ends it
        once nothing is stored, or no read answers, for that long (plan D1 = A). A server or team without
        the ingest queue serves no `ingest`: the row as is. None when no read answered (the caller decides)."""
        stored = _stored.wait_for_stored_data(
            lambda: self._fetch_row_unless_gone(wait_limit=self._cap_by_ending(wait_limit)), row,
            run_ref=self.id, write_epoch=self.write_epoch, deadline=wait_limit, stall_seconds=stall_seconds,
            cap_deadline=self._cap_by_ending,
        )
        return stored if isinstance(stored, dict) else None

    def _read_row_after_delivery(self, *, wait_limit: float | None = None) -> Any:
        """The run's row once its close is delivered; a `RunGone` when the server said the run is gone
        (the store wait says so); None (read again by the store wait) when the read failed and the server is known
        to have the ingest queue (declared, or it answered this process with a 202), else this handle's row unread (`_make_unread_row`)."""
        fresh = self._read_fresh_row(wait_limit=wait_limit)
        if isinstance(fresh, (dict, _stored.RunGone)) or has_late_answers(
                self._client) or is_async_ack_declared(self._client):
            return fresh
        return self._make_unread_row()

    def _make_unread_row(self) -> dict:
        """The close was delivered but no fresh row came back in time: the row this handle has, marked
        `"row_fresh": False`, warned once (#6966 review, B5). Its status is the verdict this handle sent (an earlier
        `set_status`'s, else finish()'s), never the `running` row read before the close, which finish() would keep for
        good. Only a close PATCH that carried a status says so (`_sent_verdict`, recorded when it was queued): a lease
        release, even an owner's, or a handle that sends none leaves the status to the server, which sets it from every
        writer, so there the last status seen stays. A run the server said is gone was already said so: no warning."""
        verdict = getattr(self, "_sent_verdict", None)
        is_verdict = verdict is not None
        if is_verdict:
            self._data = {**(self._data or {}), "status": verdict}  # `run.status` says what was delivered, too
        if not getattr(self, "_is_run_gone", False):
            said = f"delivered ({verdict})" if is_verdict else "its close was delivered"
            _diagnostics.warn(
                f"probe: run {self.id}: {said}; Probe's copy of the run wasn't re-read, so the row returned is this "
                "process's last one (`row_fresh: False`)",
                stacklevel=_diagnostics.get_user_stacklevel(),
            )
        return {**(self._data or {}), "row_fresh": False}

    def _read_fresh_row(self, *, wait_limit: float | None = None,
                        on_read: Callable[[BaseException | None], None] | None = None) -> Any:
        """The run as the server has it now, None when the read failed (asked again later), or the `RunGone` its
        answer was: the store wait then says the run is gone, never that the server keeps its data."""
        try:
            return self._fetch_row_unless_gone(wait_limit=wait_limit, on_read=on_read)
        except _stored.RunGone as gone:
            return gone

    def _fetch_row_unless_gone(self, *, wait_limit: float | None = None,
                               on_read: Callable[[BaseException | None], None] | None = None) -> dict | None:
        """`_read_fresh_row`, raising `RunGone` when the server says the run is in the trash or not
        found: the store wait then ends instead of asking forever. Under the caller's ``wait_limit``
        the read gets only what is left of it (no read at all once it is spent: None). ``on_read`` hears each read's
        error, or None once it answered, and may raise."""
        from ...delivery.transport.deadlines import fresh_deadline_scope

        now = time.monotonic()
        read_by = now + _ROW_READ_SECONDS if wait_limit is None else min(now + _ROW_READ_SECONDS, wait_limit)
        if read_by <= now:
            return None
        try:
            with fresh_deadline_scope(read_by):
                row = self._client.get_run(self.id)
        except Exception as exc:  # noqa: BLE001 -- a failed read says nothing, unless it is final
            if _stored.is_run_gone(exc):
                self._is_run_gone = True  # the store wait said so: no second word (`_make_unread_row`)
                raise _stored.RunGone(str(exc)) from exc
            if on_read is not None:
                on_read(exc)
            return None
        if on_read is not None:
            on_read(None)
        if isinstance(row, dict):
            self._data = row
            return row
        return None

    def _has_queued_tag_write(self) -> bool:
        """Whether this run has a PATCH carrying `tags` still in the queue.

        `set_tags` replaces the WHOLE list, so a queued one and a server read
        disagree by construction, and FIFO makes the queued write land first.
        Anything derived from the server's current tags is therefore stale the
        moment one is pending.
        """
        try:
            for op in self._queued_ops(self._client.journal.pending()):
                if op.get("method") == "PATCH" and "tags" in (op.get("body") or {}):
                    return True
        except Exception:  # noqa: BLE001 -- a probe may never break a close
            return True  # unknown means assume conflict; skipping the beacon is cheap
        return False

    def _promote_uploads_before_close(self, *, strict: bool, timeout: float | None = None) -> list[str]:
        """Turn this run's waiting uploads into queued ops (see
        `Journal.promote_waiting`) within ``timeout``; returns the ones still
        waiting that hold the close. ``strict`` raises when one cannot be
        prepared; otherwise the close stays fail-open, as `set_status` promises
        -- a close must never replace the traceback of a run that is failing --
        and the caller counts them as undelivered: a close queued behind them
        waits for them (the drain holds a run's later ops behind its waiting
        uploads)."""
        if timeout is None:
            # Inside a close's `deadline_scope` (the terminal `set_status` that
            # finish() makes), what is left of that deadline bounds this too.
            from ...delivery.transport.deadlines import deadline_remaining

            timeout = deadline_remaining(WAITING_PROMOTE_TIMEOUT)
        stuck = self._client.journal.promote_for_close(
            self.id, timeout=max(0.0, min(WAITING_PROMOTE_TIMEOUT, timeout))
        )
        if stuck and strict:
            raise errors.RosError(
                f"run {self.id} not closed: {len(stuck)} queued upload(s) could not be "
                "prepared for delivery (credential scan) — see `probe outbox status`, "
                "then close again"
            )
        return stuck

    def _has_queued_write(self) -> bool:
        """Any write of this run still queued here, blocking or not, a logged row not in line yet too."""
        journal = self._client.journal
        rows = list_unlanded_ops(journal.dir, self.id)  # first: they move into `ops/`
        return bool(rows) or any(op.get("run_ref") == self.id for _, op in journal.pending())
from probe.sdk.delivery.journal.row_log.row_log import list_unlanded_ops  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.run.metrics.values import _now  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ingest_queue import can_hold_unstored_data, has_late_answers, is_async_ack_declared  # noqa: E402 -- pieces need each other; the front door loads this one first
import probe.sdk.run.closing.stored as _stored  # noqa: E402 -- loaded before a close: a frozen home holds an import (S6)
import probe.sdk.run.launch.daemon_channel as _daemon_channel  # noqa: E402 -- loaded before a close: a frozen home holds an import (S6b)
from probe.sdk.run.summary import _with_finish_accounting  # noqa: E402 -- pieces need each other; the front door loads this one first


def _is_close_on_row(row: dict, body: dict) -> bool:
    """Whether the run ``row`` shows the close ``body`` landed: its verdict (kept as ``closing_status`` until the
    run's data is stored), its attempt, and every headline number it carried. Another writer's close with the same
    verdict carries none of this close's numbers, and a verdict the run had before ends at another time, so a lost
    close is never taken for landed by either. A run still keeping its close for its data may show no end yet."""
    if (row.get("closing_status") or row.get("status")) != body.get("status"):
        return False
    ended = [row[key] for key in ("ended_at", "pending_ended_at") if row.get(key)]
    if body.get("ended_at") and ended and not any(_is_same_instant(end, body["ended_at"]) for end in ended):
        return False
    if body.get("write_epoch") is not None and row.get("write_epoch") not in (None, body["write_epoch"]):
        return False
    sent = body.get("summary_metrics") or body.get("summary") or {}
    kept = row.get("summary_metrics") or row.get("summary") or {}
    return isinstance(sent, dict) and isinstance(kept, dict) and all(kept.get(key) == value for key, value in sent.items())


def _is_same_instant(left: Any, right: Any) -> bool:
    """Whether two ISO-8601 times name one instant (the server may write ``Z`` or another offset)."""
    from datetime import datetime

    try:
        return datetime.fromisoformat(str(left).replace("Z", "+00:00")) == datetime.fromisoformat(
            str(right).replace("Z", "+00:00")
        )
    except ValueError:
        return False
