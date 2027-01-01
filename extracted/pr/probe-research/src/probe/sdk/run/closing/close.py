"""CloseMixin, Run's methods: the close's body: local finalizers, delivery within the deadline, the
preempted machine's direct close, and what will never arrive."""

from __future__ import annotations
import os
import time
from typing import Any

from ....foundation.safe_warn import safe_warn as _diagnostics
from ... import errors
from ...session_marker import SIGN_IN_HINT
from ...routes import WriteOp, path_for
from ...artifact.storage_handlers import multipart as _multipart
from ...capture import outputs as _outputs
from ..launch import preempt as _preempt
from ..losses import LossKind, render_finish_lines, to_finish_lines
from .pod_spill import SPILL_SECONDS, UNLISTED_DETAIL, get_run_queue, send_run_spill
from ...delivery.outbox.home_copy import describe_copy_fate
from ...delivery.journal.flusher import flush_journal
from ...delivery.outbox.held import queue_all_sent
from ...delivery.outbox.waiter import render_drain_command
from ...delivery.outbox.waiter.outcome import SET_ASIDE_WHY


def is_close_kept(result: object) -> bool:
    """Whether the server kept a close for later, its run's data still being stored (I15d): a release answered
    with `pending_points` (`close_kept`; the server sets it only when it kept the close), or a status PATCH
    answered with the run's `closing_status`. Never a rank's release that merely left the run open for its peers."""
    if not isinstance(result, dict):
        return False
    if "close_kept" in result:  # a lease's release
        return bool(result["close_kept"])
    return result.get("closing_status") is not None


#: The most a close with no `probe_finish` of its own waits to post its losses onto the run; then it queues (PR19).
_LOSS_REPORT_SECONDS = 5.0
#: What a SIGTERM's direct close leaves of the grace for the spill after it (at most half of what is left).
_SPILL_RESERVE_SECONDS = 1.0
#: `probe_finish.outbox` of a SIGTERM's close sent ahead of its writes (H2): the service goes too.
SERVICE_STOPS_WITH_JOB = "service_stops_with_job"


class CloseMixin:
    """Part of Run: its methods run with `self` the Run; compose() folds them into Run."""

    def _close_finalize(self, deadline: float, finalize_ceiling: float | None = None) -> None:
        """The close's local finalizers, before any delivery (see `_close`).

        ``finalize_ceiling`` (defaults to ``deadline``) bounds the LOCAL-only
        waits below (lineage hashing, the hardware collector): never the raw
        ``deadline``, so they cannot spend the reserve `_close_within` keeps
        for the drain and the terminal write (`_close_reserve`)."""
        from ...delivery.transport.deadlines import deadline_scope
        from ...fluent.config_args import settle_run_config

        if finalize_ceiling is None:
            finalize_ceiling = deadline

        with deadline_scope(deadline):
            # The open's code snapshot: its execution-record thread is waited for (at
            # most to that POST's own deadline, and half of what is left here), then
            # whatever it has not queued is queued now, ahead of the drain. A later
            # answer queues nothing (plan O3).
            self._settle_open_snapshot(
                time.monotonic() + 0.5 * max(0.0, finalize_ceiling - time.monotonic())
            )
            # The kept config file and the config inputs' links (`config_file=`, `config_inputs=`): queued
            # ahead of the close, or what is unsent is recorded, not left hanging.
            settle_run_config(self, time.monotonic() + 0.25 * max(0.0, finalize_ceiling - time.monotonic()))
            # Plan (f): rows held by `log(commit=False)` go out first, so the
            # drain below delivers them before the close. Never raises. Inside
            # the deadline: under sync writes this is a request, and outside it
            # a hung API held the close for the transport's own timeout (30 s)
            # before the deadline started (review of #2016). One that runs out
            # of time is journaled like any failed sync write, so it stays
            # queued ahead of the close.
            self._flush_pending_rows()
            # Disarm the hard-exit breadcrumb HERE, not in fluent.finish: every
            # close funnels through this method, including Run.__exit__ from the
            # `with probe.init(...) as run:` form the docs advertise. Reaching
            # finish() at all is this process saying it is closing its own run,
            # which is the exact negation of the crumb's claim.
            try:
                from ... import diagnostics

                diagnostics.disarm(self._client, self.id)
            except Exception:  # noqa: BLE001 -- a breadcrumb must never gate a close
                pass
            # Same statement as the disarm above, one layer out: reaching finish()
            # is this process closing its own run, so a watcher on this box has
            # nothing left to explain about it. Left registered, the entry would
            # become a vanished pid the moment the interpreter exits -- and a
            # "process disappeared" note on a run that closed itself cleanly is
            # exactly the false alarm this whole design exists to avoid. A run whose
            # outputs are still to be swept keeps it until they are (`_end_watch`).
            if self._capture is None:
                self._deregister_with_machine_agent()
            # The resume guard's final counts (plan 2.4), queued before the drain.
            self._close_resume_event()
            # RL samples still held for their step's bundles, and the bundles (never raises).
            self._close_samples()
            # The files this run read (lineage): collected, hashed and journaled as
            # NON-blocking ops before the drain, so they ride the same flush but can
            # never hold the close.
            try:
                from ...capture import lineage as _inputs

                if _inputs.is_recording(self.id):
                    # Its wait for hashing is local, so no request deadline
                    # bounds it: at most half of what is left of
                    # `finalize_ceiling` -- never the raw deadline, or a short
                    # close (a reinit's 10 s) spent it all on hashing and
                    # queued every write (review of #2016), or under
                    # contention spent it all WAITING and left the drain no
                    # reserve at all (review of the read/write capture flake).
                    # On the home's helper: its spool is in the home, and one that stopped answering skips it.
                    from ...delivery.sink import get_state_folder, run_on_home

                    wait_s = min(_inputs.FINISH_WAIT_S, 0.5 * max(0.0, finalize_ceiling - time.monotonic()))
                    run_on_home(lambda: _inputs.finalize(self._client, self.id, wait_s=wait_s), None,
                                get_state_folder(), bound=wait_s)
            except Exception:  # noqa: BLE001 -- lineage evidence never gates a close
                pass
            # Stop the hardware collector first: its final windows emit (or drop —
            # best-effort) before the close; it must never block or fail the close.
            # Within at most half of what is left of `finalize_ceiling`, like the
            # hashing wait above: a collector stuck in a hung driver call is
            # abandoned, never waited on past it, and the drain and the
            # terminal write keep time of their own (review of #2016 and of
            # the read/write capture flake).
            monitor = getattr(self, "_hw_monitor", None)
            if monitor is not None:
                try:
                    monitor.finish(timeout=0.5 * max(0.0, finalize_ceiling - time.monotonic()))
                except Exception:  # noqa: BLE001
                    pass
                self._hw_monitor = None
            disk, self._checkpoint_disk = self._checkpoint_disk, None
            if disk is not None:
                disk.finish(timeout=min(0.5, 0.5 * max(0.0, finalize_ceiling - time.monotonic())))

    def _close_within(
        self,
        status: str,
        summary: dict | None,
        *,
        strict: bool,
        timeout: float,
        deadline: float,
        verdict_sent: bool = False,
        wait: bool = True,
        wait_limit: float | None = None,
    ):
        from ...delivery.transport.deadlines import deadline_scope

        # Computed FIRST: capture and upload promotion share the drain's reserve-aware ceiling
        # (DESIGN.md "The close's budget").
        drain_deadline = deadline - _close_reserve(timeout)
        # D17: the run's log and folder queue before the drain, never blocking it.
        self._finalize_capture(
            budget=min(_outputs.close_budget(), max(0.0, drain_deadline - time.monotonic())),
            # Sent from here, not by the outbox's own drain: a process killed at it is a killed job.
            should_keep_record=not self._delivers_by_worker(),
        )
        self._end_watch()
        should_warn = status == "completed" and os.environ.get("PROBE_AUTO_SNAPSHOT", "1") != "0"
        # Scan-held uploads become ops FIRST: the terminal status queues behind them.
        stuck = self._promote_uploads_before_close(
            strict=strict, timeout=max(0.0, drain_deadline - time.monotonic())
        )
        # The ops `log()` left to the flusher go to disk now (plan T6), before the drain and
        # within its deadline (review of #3785, C2).
        flush_journal(deadline=drain_deadline, warn=True)
        if self._delivers_by_worker():
            if _preempt.ending() is not None and _is_service_fate_shared():
                # H2: SIGTERM, and the Probe service goes with this job (a delivery service, the
                # job's cgroup): the close goes FIRST, through the service, within the grace;
                # never queued for a drain that may not outlive the job.
                report = self._close_ahead_of_writes(
                    status, summary, is_verdict_sent=verdict_sent, stuck=stuck, deadline=deadline,
                    wait_deadline=drain_deadline,
                )
                if report is not None:
                    return report
            # D1/D2: the service's drain sends this run's queued writes; the close waits on it. A
            # SIGTERM's wait keeps the reserve for the close a throwaway disk needs sent (plan D9).
            if _preempt.ending() is not None and wait_limit is not None:
                wait_limit = min(wait_limit, drain_deadline)
            return self._close_through_worker(
                status, summary, verdict_sent=verdict_sent, should_warn=should_warn,
                stuck=stuck, wait=wait, wait_limit=wait_limit, deadline=deadline, warn_by=drain_deadline,
            )
        stall_seconds = _stored.STALL_SECONDS if wait_limit is None else None  # as the worker's path (plan D1 = A)
        with deadline_scope(drain_deadline):
            pending, dead, set_aside, delivered, auth_blocked = self._drain_until(
                drain_deadline, strict=strict
            )
        drain_deadline = self._cap_by_ending(drain_deadline)
        self._settle_uploads_still_running(drain_deadline)
        undelivered = len(pending) + len(stuck)
        if strict:
            # Raised with the run lock still held: a run that refuses to close is still open.
            self._raise_if_writes_outstanding(dead, undelivered, auth_blocked, timeout, set_aside=set_aside)
        accounting = self._count_close_accounting(dead, set_aside=len(set_aside), deadline=deadline)
        lost_with = self._preempted_outbox_goes_with_machine() if undelivered else None
        if verdict_sent and lost_with is None:
            settled = self._close_after_verdict(
                accounting, undelivered, delivered, auth_blocked, timeout, dead=dead, set_aside=set_aside
            )
            if undelivered:
                return settled
            row = self._check_late_answers(
                settled, should_wait=wait, wait_limit=wait_limit, stall_seconds=stall_seconds
            )
            return settled if "finish_queued" in settled else row  # a report of what was lost stays the answer
        with deadline_scope(deadline):
            if lost_with is not None:
                return self._close_preempted_directly(
                    status, summary, undelivered, delivered, accounting, lost_with, is_verdict_sent=verdict_sent,
                    has_verdict_landed=(
                        verdict_sent and not self._was_verdict_dropped and self._latest_terminal_patch() is None
                    ),
                )
            if undelivered:
                # The terminal status is DEFERRED behind the queued writes (DESIGN.md).
                self._warn_close_deferred(status, undelivered, auth_blocked, timeout)
                report = self._queue_deferred_finish(
                    status, summary, undelivered, accounting=accounting
                )
                report["delivered"] = delivered
                report.update(accounting)
                self._warn_unrecoverable(accounting, recorded=self._close_recorded(report))
                self._release_run_lock()  # a deferred finish means the writer is exiting
                return report
            # AFTER the drain (it makes the env_ref PATCH and code snapshot server-visible),
            # BEFORE the terminal write.
            if should_warn and wait:  # `wait=False` reads nothing, as on the worker's path
                self._warn_if_capture_incomplete(by=drain_deadline)  # never the close's reserve
            close_summary = summary
            if accounting:
                close_summary = _with_finish_accounting(
                    summary, {**accounting, "session_id": self.session_id}
                )
            # From here an interrupt may land after the server applied this
            # status: `_close` queues this same status then, not another.
            self._terminal_in_flight = status
            dropped_before = int(getattr(self._client, "dropped_writes", 0) or 0)
            result = self.set_status(
                status, ended_at=_now(), summary=close_summary, sync=True, strict=strict
            )
            if result is None:
                settled = self._settle_journaled_finish(
                    strict=strict,
                    deadline=deadline,
                    dropped=int(getattr(self._client, "dropped_writes", 0) or 0) > dropped_before,
                )
                self._warn_unrecoverable(accounting, recorded=self._close_recorded(settled))
        if result is None:
            if settled["delivered"]:  # its resend landed: a refusal is still to be told
                self._check_late_answers(settled, should_wait=wait, wait_limit=wait_limit, stall_seconds=stall_seconds)
            return settled
        self._warn_unrecoverable(accounting, recorded=True)
        # ONLY on success, never in a `finally`: a failed close keeps the box claimed (DESIGN.md).
        self._release_run_lock()
        return self._check_late_answers(result, should_wait=wait, wait_limit=wait_limit, stall_seconds=stall_seconds)

    def _settle_uploads_still_running(self, drain_deadline: float) -> None:
        """Plan (g): multipart uploads still running at the close are handed to the worker,
        or settled now and recorded as references (DESIGN.md "Uploads still running")."""
        from ...delivery.transport.deadlines import deadline_scope

        uploading = self._multipart_still_uploading()
        if not uploading:
            return
        why = _multipart.settle_reason(self._client)
        if why is None:
            _diagnostics.warn(
                f"probe: run {self.id} closing with {len(uploading)} artifact(s) still "
                "uploading in the background; the outbox worker finishes them and each "
                "is live once the server has verified it. See `probe outbox status`.",
                stacklevel=5,
            )
            try:
                self._client._after_enqueue()
            except Exception:  # noqa: BLE001 -- a kick never fails a close
                pass
            return
        try:
            with deadline_scope(drain_deadline):
                recorded = _multipart.settle_for_close(
                    self._client, uploading, drain_deadline, why=why
                )
        except Exception:  # noqa: BLE001 -- the close goes on
            recorded = 0
        if recorded:
            _diagnostics.warn(
                f"probe: run {self.id}: {recorded} artifact(s) did not finish uploading "
                f"before the run closed ({why}); each is recorded as a reference to "
                "its local file.",
                stacklevel=5,
            )

    def _raise_if_writes_outstanding(
        self, dead: list, undelivered: int, auth_blocked: bool, timeout: float, *, set_aside: list = ()
    ) -> None:
        """A strict close refuses while any write is dead-lettered, refused for good or undelivered."""
        if dead:
            raise errors.RosError(
                f"run {self.id} not closed: {len(dead)} outbox op(s) are "
                "dead-lettered — waiting cannot heal a permanent rejection; see "
                "`probe outbox status`, then `probe outbox retry`"
            )
        if set_aside:
            raise errors.RosError(
                f"run {self.id} not closed: the server refuses {len(set_aside)} of its write(s) for good "
                f"({SET_ASIDE_WHY}); there is nothing to retry"
            )
        if undelivered:
            raise errors.RosError(
                f"run {self.id} not closed: {undelivered} outbox op(s) are "
                + (
                    f"undelivered: the server refused the credential: {SIGN_IN_HINT}"
                    if auth_blocked
                    else f"undelivered after {timeout:g}s"
                )
                + " — see `probe outbox status`, fix or `probe outbox retry`, then finish again"
            )

    def _count_close_accounting(
        self, dead: list, *, set_aside: int = 0, deadline: float | None = None
    ) -> dict[str, Any]:
        """What the record must say about data that will never arrive (plan 0.1/0.2): dead
        letters, writes refused for good (``set_aside``: nothing retries them), dropped writes, and
        the writes sent directly. All but the last are warned AFTER the close."""
        accounting: dict[str, Any] = {}
        if "_token_wait" in self.__dict__:
            from ...delivery.offline.worker_token import record_left_without_token

            # A Ray worker whose writes did not all move to its run token (T9.9 E9): they stay here with no credential.
            # Named on the run's loss report by its launcher and said once, truly; no "will deliver" line for them.
            # Its last look waits on Ray's KV within this close's deadline only (#6859 R4-M1).
            self._left_without_token = record_left_without_token(self, deadline)
        if dead:
            accounting["dead_lettered"] = len(dead)
        if set_aside:
            accounting["set_aside"] = set_aside
        dropped = max(
            0, int(getattr(self._client, "dropped_writes", 0) or 0) - self._dropped_baseline
        )
        if dropped:
            # The server's `writes_lost` notice reads this key; what the run shows is `losses` below, where each
            # drop is counted once (a caller's own count of what it held, else `writes`).
            accounting["dropped_writes"] = dropped
        self.losses.add_dropped_writes(dropped)
        lines = to_finish_lines(self.losses.get_losses())
        if lines:
            accounting["losses"] = lines  # S6: every loss count of `run.losses`, on the run and the close line
            if not self._has_own_finish():
                self._post_losses_onto_run(lines, deadline)
        direct = max(
            0,
            int(getattr(self._client, "direct_sends", 0) or 0)
            - int(getattr(self, "_direct_baseline", 0) or 0),
        )
        if direct:
            accounting["direct_sends"] = direct
        return accounting

    def _has_own_finish(self) -> bool:
        """Whether this handle's close writes the run's summary, so `probe_finish.losses` lands. A non-zero rank, a
        producer, or a worker under a finalizing launcher sends none (no status; a lease release without a PATCH)."""
        if not getattr(self, "_sends_terminal_status", True):
            return False
        return self._owns_run_fields() or not self._leased()

    def _post_losses_onto_run(self, lines: list[dict], deadline: float | None = None) -> None:
        """A close with no `probe_finish` of its own: post its losses onto the run as a delivery report (B-7's route,
        cause `refused`), once per count however often the close runs (PR19). Sent within the close's ``deadline``;
        past it, or with no answer, the report is queued for the worker, never dropped."""
        from contextlib import nullcontext

        from ...delivery.offline.offline import LOCAL_PREFIX
        from ...delivery.outbox.stall import DeliveryStallCause, StallReport
        from ...delivery.transport.deadlines import deadline_scope

        total = sum(int(line.get("count") or 0) for line in lines)
        if total <= self._posted_loss_total or str(self.id).startswith(LOCAL_PREFIX):  # offline: no run to post to
            return
        rank = (self._lease or {}).get("rank")
        who = f"rank {rank}" if rank is not None else f"a worker that sends no close (session {self.session_id})"
        # The server keeps one report per sender and sums them (PR20): this process's session names it, the same on a
        # retry and a later total, never another rank's.
        sender = f"rank-{rank}/{self.session_id}" if rank is not None else f"session/{self.session_id}"
        report = StallReport(cause=str(DeliveryStallCause.REFUSED), held=0, failed=total, op_count=0,
                             first_error=f"{who} lost {total:,} item(s): {render_finish_lines(lines)}",
                             sender=sender, losses=tuple(lines))  # fmt: skip
        limit = time.monotonic() + _LOSS_REPORT_SECONDS
        try:
            with deadline_scope(min(deadline, limit)) if deadline is not None else nullcontext():
                # Literal call site: the tests/test_parity.py AST scan must see the route.
                self._client.write("POST", f"/v1/runs/{self.id}/delivery-stalled", report.to_body(), sync=True,
                                   strict=False, blocking=False, raise_permanent=True)  # fmt: skip
        except Exception:  # noqa: BLE001 -- refused for good (an older server): the close line says so
            return
        self._posted_loss_total = total  # sent, or queued for the worker

    def _warn_close_deferred(
        self, status: str, undelivered: int, auth_blocked: bool, timeout: float
    ) -> None:
        if getattr(self, "_left_without_token", None):
            return  # nothing here delivers them: `record_left_without_token` said so
        client = self._client
        if auth_blocked:
            why = (f"the server refused this machine's credential (401/403) -- {SIGN_IN_HINT}; "
                   "the queued writes deliver once it is fixed")
        elif getattr(client, "_default_transport", False) and not getattr(client._drainer, "can_fork", True):
            # N1: a sandboxed job sent its own queue; nothing sends it once this process ends.
            why = (f"not delivered within {timeout:g}s; this sandboxed job sends its own writes, so they wait on "
                   "disk until `probe outbox drain` runs outside the sandbox")
        else:
            why = f"not delivered within {timeout:g}s; the background worker will deliver them"
        _diagnostics.warn(
            f"probe: run {self.id} closing with {undelivered} write(s) still "
            f"queued on disk: {why}, then mark the run {status} "
            f"(probe_finish.deferred). {self._describe_drain()} See `probe outbox status`.",
            stacklevel=5,
        )

    def _preempted_outbox_goes_with_machine(self) -> str | None:
        """`_get_lost_with_machine`, only while a SIGTERM is ending the process: the close of an
        injected transport (`_close_within`) runs in processes that go on after it (hosted MCP)."""
        if _preempt.ending() is None:
            return None
        return self._get_lost_with_machine()

    def _get_lost_with_machine(self) -> str | None:
        """Why this close must not queue behind its undelivered writes: the outbox is on a throwaway
        disk (`ephemeral`), so the queue -- and the worker that would drain it -- goes with the
        machine (D28). None otherwise, including when unknown."""
        try:
            from ..launch import ephemeral

            where = ephemeral.describe(str(self._client.journal.dir))
        except Exception:  # noqa: BLE001 -- unknown: queue it, as any close
            return None
        if where.get("durable", True):
            return None
        return str(where.get("reason") or "a disposable disk")

    def _close_ahead_of_writes(
        self, status: str, summary: dict | None, *, is_verdict_sent: bool, stuck: list, deadline: float,
        wait_deadline: float,
    ) -> dict | None:
        """SIGTERM with a Probe service that shares this job's fate (H2): the close is sent FIRST,
        through the service, inside `deadline_scope(deadline)`, counting what is still queued; the
        grace up to `wait_deadline` then waits for that rest, which the service's drain sends meanwhile.
        None when nothing of the run is queued: the close is then the one sync write it always is."""
        from ...delivery.outbox.waiter.scan import count_run, worker_queues
        from ...delivery.transport.deadlines import deadline_scope

        journal = self._client.journal
        queued = count_run(worker_queues(journal), self.id, min_epoch=self.write_epoch)
        left = queued.pending + queued.held + queued.best_effort + len(stuck)
        if is_verdict_sent or not left:
            return None
        accounting = self._count_close_accounting(
            journal.run_ops(self.id).get_refused() + journal.run_ops_elsewhere(self.id).get_refused(),
            set_aside=queued.set_aside,
            deadline=deadline,
        )
        lost_with = self._preempted_outbox_goes_with_machine()
        self.stop_heartbeat()
        with deadline_scope(deadline):
            report = self._close_preempted_directly(
                status, summary, left, 0, accounting, lost_with or SERVICE_STOPS_WITH_JOB
            )
        if time.monotonic() < wait_deadline:
            self._client._kick_drainer(force=True)
            rest = self._wait_for_worker(wait_deadline)
            report.update(remaining=rest.pending + rest.held, delivered=rest.delivered)
        return report

    def _send_finish_mark(self, close_summary: dict) -> dict | None:
        """The mark alone, onto a run the server already ended: no status, no end. The row; None when not sent."""
        if not self._owns_run_fields() or not getattr(self, "_sends_terminal_status", True):
            return self._data  # another writer's summary: this one's losses go as a report of its own
        body = _summary_wire({"probe_finish": close_summary["probe_finish"]})
        return self._client.write("PATCH", path_for(WriteOp.RUN_PATCH, self.id), body, sync=True, strict=False)

    def _close_preempted_directly(
        self,
        status: str,
        summary: dict | None,
        undelivered: int,
        delivered: int,
        accounting: dict,
        lost_with: str,
        *,
        spill_deadline: float | None = None,
        is_verdict_sent: bool = False,
        has_verdict_landed: bool = False,
    ) -> dict:
        """The close of a run whose outbox dies with the machine (a SIGTERM's, or any close
        whose wait ended with writes still queued on a throwaway disk, D28): sent NOW, marking
        what will never arrive, instead of queued behind it (`_queue_deferred_finish`) for a
        worker that dies with the container -- or behind a draining lease beat that would keep a
        dead run live for an hour. What is still queued may yet go out before the machine does.
        Then, on a throwaway disk, the outbox is PUT to the run's spill URL (T9.24) until
        ``spill_deadline`` (default: the SIGTERM's grace, else `SPILL_SECONDS`; 0 skips it).
        ``is_verdict_sent``: a `set_status` queued the verdict before: it goes again as it was, its end and metrics too,
        now with the mark. ``has_verdict_landed``: the server has it, and someone may have corrected it since, so
        only the mark goes."""
        from ...delivery.transport.deadlines import deadline_scope

        ended_at, sent_summary, is_end_named = self._sent_close
        if is_verdict_sent:
            status, summary = self._closed_status, sent_summary
        accounting = {**accounting, "undelivered": undelivered, "outbox": lost_with}
        whose = {"session_id": self.session_id, "undelivered_session": self.session_id}
        close_summary = _with_finish_accounting(summary, {**accounting, **whose})
        preempted = _preempt.ending()
        if self._is_finish_for_sigterm and preempted is not None and preempted.exit_code is not None:
            # The exit event `finish()` queued sits behind that same data: sent
            # directly too (the same row, so a queued copy landing is harmless).
            from ... import fluent

            fluent._write_exit_event(
                self, -preempted.signum, "signal", status, extra=preempted.facts(), direct=True
            )
        self._terminal_in_flight = status
        try:  # `probe outbox pause` holds every write here: the spill must not send them around it
            is_paused = bool(undelivered) and self._client.journal.paused
        except Exception:  # noqa: BLE001 -- unreadable: as not paused, as the drain reads it
            is_paused = False
        should_spill = lost_with != SERVICE_STOPS_WITH_JOB and bool(undelivered) and not is_paused
        close_deadline = None
        if preempted is not None and should_spill:  # a server that hangs must not take the spill's time too
            left = preempted.deadline - time.monotonic()
            close_deadline = get_status_deadline(
                preempted, preempted.deadline - min(_SPILL_RESERVE_SECONDS, max(0.0, left / 2))
            )
        with deadline_scope(close_deadline):
            if has_verdict_landed:
                # Closed already, whatever becomes of its mark (queued when it does not land).
                result = self._send_finish_mark(close_summary) or self._data or {}
            else:  # the queued copy's own end: the next service replays that copy, which would move a later one back
                result = self.set_status(status, ended_at=ended_at or _now(), summary=close_summary, sync=True,
                                         strict=False, is_end_named=is_end_named)
        spill = None
        if should_spill:
            if spill_deadline is None:
                spill_deadline = preempted.deadline if preempted is not None else time.monotonic() + SPILL_SECONDS
            spill = send_run_spill(self, spill_deadline)
        if spill is not None and spill.is_sent:
            return self._report_spilled(status, result, undelivered, delivered, accounting, lost_with, spill.left_out,
                                        unlisted=spill.unlisted)
        self._queue_all_sent(undelivered)
        if lost_with != SERVICE_STOPS_WITH_JOB:
            self.losses.add(LossKind.WRITES, undelivered, "not sent yet when this job ended, from a throwaway disk")
            if not self._has_own_finish():  # counted after the close's report went: post the new total (PR19)
                self._post_losses_onto_run(to_finish_lines(self.losses.get_losses()))
        on_sigterm = " on SIGTERM" if preempted is not None else ""
        folder = get_run_queue(self)
        warning = None
        if lost_with == SERVICE_STOPS_WITH_JOB:
            ended = "could not be closed" if result is None else f"closed {status}"
            warning = (f"probe: run {self.id} {ended} on SIGTERM ahead of {undelivered} queued write(s): the Probe "
                       "service sending them stops with this job; what it has not sent stays on disk for the next "
                       f"one there (probe_finish.undelivered). {self._describe_drain()}")
        elif result is None:
            # It fell open into the same outbox: the close goes with the machine too.
            warning = (f"probe: run {self.id} could not be closed{on_sigterm}: the server did not take its close, so "
                       f"it and {undelivered} write(s) are not sent yet. They stay in {folder}, on {lost_with}, which "
                       "goes with this machine, and are lost if it goes first; the server then marks the run crashed "
                       f"once it goes quiet. {self._describe_drain()}")
        # A server still storing the run's data keeps the close and ends the run once it is stored (I15d).
        ended = (f"sent its close ({status}){on_sigterm}; the server ends it once its data is stored,"
                 if is_close_kept(result) else f"closed {status}{on_sigterm}")
        if is_paused:
            unsent = "none went to Probe's storage: the outbox is paused (`probe outbox pause`)"
        elif spill is None:
            unsent = "none could go to Probe's storage (no spill URL from the server, or no time left)"
        else:
            unsent = f"sending them to Probe's storage failed ({spill.error})"
        _diagnostics.warn(
            warning or (f"probe: run {self.id} {ended} with {undelivered} write(s) not sent yet: the "
                        f"outbox is on {lost_with}, which goes with this machine, and {unsent}; they stay in {folder} "
                        "until it goes, and Probe's service here sends them if it can first (probe_finish.undelivered). "
                        f"{self._describe_drain()} {describe_copy_fate()}"),
            stacklevel=5,
        )
        self._warn_unrecoverable(accounting, recorded=getattr(self, "_closed_status", None) is not None)
        self._release_run_lock()
        return {
            "finish_queued": result is None,
            "delivered": delivered,
            "remaining": undelivered,
            **accounting,
        }

    def _queue_all_sent(self, undelivered: int) -> None:
        """Queue the write that takes this close's mark away once all it left behind has arrived (`held/run_sent.py`)."""
        if not undelivered or not self._has_own_finish():
            return
        try:
            queue_all_sent(self._client, self.id, self.session_id)
        except Exception:  # noqa: BLE001 -- a full disk: the mark stays, said too high
            pass

    def _describe_drain(self) -> str:
        """How a person sends what this run left in the outbox."""
        return f"To send them yourself: `{render_drain_command(self._client, self.id)}`."

    def _report_spilled(
        self, status: str, result: Any, undelivered: int, delivered: int, accounting: dict, lost_with: str,
        left_out: tuple[str, ...], *, unlisted: int = 0,
    ) -> dict:
        """The direct close's ending once the outbox went to the run's spill (T9.24): nothing is counted lost but
        the staged files past one spill's 5 GiB, each named on the run's loss report, and the ``unlisted`` queue
        files at no path the spill packs, counted under one fixed reason (S3)."""
        for name in left_out:
            self.losses.add(LossKind.FILES, 1, f"left out of this machine's outbox spill (at most 5 GiB): {name}")
        self.losses.add(LossKind.FILES, unlisted, UNLISTED_DETAIL)
        if (left_out or unlisted) and not self._has_own_finish():
            self._post_losses_onto_run(to_finish_lines(self.losses.get_losses()))
        on_sigterm = " on SIGTERM" if _preempt.ending() is not None else ""
        if result is None:
            ended = f"could not be closed{on_sigterm} (its close is in the spill too)"
        elif is_close_kept(result):
            ended = f"sent its close ({status}){on_sigterm}; the server ends it once its data is stored,"
        else:
            ended = f"closed {status}{on_sigterm}"
        files = f"; {len(left_out)} staged file(s) past its 5 GiB were left out ({', '.join(left_out)[:300]})" \
            if left_out else ""
        files += f"; {unlisted} queue file(s) at no path it packs stay on this machine" if unlisted else ""
        _diagnostics.warn(
            f"probe: run {self.id} {ended} with {undelivered} write(s) still queued: the outbox is on {lost_with}, "
            f"so it was sent to Probe's storage and the server delivers them shortly{files}.",
            stacklevel=5,
        )
        self._warn_unrecoverable(accounting, recorded=getattr(self, "_closed_status", None) is not None)
        self._release_run_lock()
        return {"finish_queued": result is None, "delivered": delivered, "remaining": undelivered,
                "spilled": True, **accounting}

    def _warn_unrecoverable(
        self,
        accounting: dict,
        *,
        recorded: bool,
        unmarked_because: str = "its close was not recorded either",
    ) -> None:
        """Say what of this run will never arrive, AFTER the close, and say it
        is marked on the run only when the close carrying the marker landed or
        was queued (review of #2014: a cap-refused close had already printed
        "marked")."""
        where = (
            "the run is marked {key}={n}"
            if recorded
            else f"the run could NOT be marked: {unmarked_because}"
        )
        dead = accounting.get("dead_lettered")
        if dead:
            _diagnostics.warn(
                f"probe: {dead} of run {self.id}'s writes were permanently rejected "
                "by the server (dead-lettered); "
                + where.format(key="probe_finish.dead_lettered", n=dead)
                + ". See `probe outbox status`, then `probe outbox retry`.",
                stacklevel=5,
            )
        set_aside = accounting.get("set_aside")
        if set_aside:
            _diagnostics.warn(
                f"probe: the server refuses {set_aside} of run {self.id}'s writes for good "
                f"({SET_ASIDE_WHY}); there is nothing to retry; "
                + where.format(key="probe_finish.set_aside", n=set_aside)
                + ". See `probe outbox status`.",
                stacklevel=5,
            )
        lines = accounting.get("losses")
        if lines:
            # One line for every count (D34), a dropped write's included: it is said once, here.
            total = sum(int(line.get("count") or 0) for line in lines)
            if self._has_own_finish():
                carried = "the run carries them as probe_finish.losses" if recorded else where
            elif self._posted_loss_total >= total:
                carried = "this process sends no close, so they go onto the run as a delivery report"
            else:
                carried = "this process sends no close, and they could not be posted onto the run"
            _diagnostics.warn(
                f"probe: run {self.id} lost {total:,} item(s) on the way: {render_finish_lines(lines)}; {carried}.",
                stacklevel=5,
            )

    def _close_after_verdict(
        self,
        accounting: dict,
        undelivered: int,
        delivered: int,
        auth_blocked: bool,
        timeout: float,
        *,
        dead: list | None = None,
        set_aside: list | None = None,
    ):
        """The end of a close whose verdict `set_status` had already sent.

        That verdict stands, so nothing terminal is written or queued here: a
        second terminal PATCH overwrote it with this call's guess (`execute()`
        closed a run `failed` from its child's exit code, and the `finish()`
        after it re-closed it `completed`). The rest of the close has run --
        crumb disarmed, lineage and hardware finalized, capture swept, this
        run's writes drained -- because returning early left the crumb armed,
        and the next `probe.init()` on the host then filed a `hard_exit` on a
        run that had closed cleanly (review of #2016). What could not be
        delivered stays queued for the detached worker, as after any close;
        dead letters and dropped writes are warned about, but cannot be
        marked on a run whose close already went out without them.

        "Sent" is checked, not assumed: a `set_status` that fail-opened into
        the journal only QUEUED its verdict, and the server may then refuse
        it for good. That close was rejected -- the run is still open, and the
        reaper will call it crashed -- and is reported as such, the way a
        `finish()` whose own terminal write was refused reports it
        (`_settle_journaled_finish`), never as a verdict already sent
        (review of #2016).
        """
        terminal = self._latest_terminal_patch()
        verdict = self._closed_status
        if terminal is not None and terminal[0] == "failed":
            # The dead letter IS the close; only the rest is data it lost.
            for key, paths in (("dead_lettered", dead), ("set_aside", set_aside)):
                data_lost = [p for p in (paths or []) if p != terminal[1]]
                if data_lost:
                    accounting[key] = len(data_lost)
                else:
                    accounting.pop(key, None)
            if terminal[1] in (set_aside or []):
                # Refused for good (the run in the trash, a newer attempt owning it): no retry sends it.
                why = (
                    f": the server refuses it for good ({SET_ASIDE_WHY}); "
                    "there is nothing to retry (`probe outbox status`)."
                )
            else:
                why = (
                    " and dead-lettered — see `probe outbox status`, then `probe outbox retry`. "
                    "The server will close the run when it goes quiet."
                )
            _diagnostics.warn(
                f"probe: run {self.id} not closed: the terminal status was rejected{why}",
                stacklevel=5,
            )
            if undelivered:
                self._client.hand_off_delivery()
            self._warn_unrecoverable(
                accounting, recorded=False, unmarked_because="its close was rejected too"
            )
            # Not released: the run is not closed (as in `_settle_journaled_finish`).
            return {
                "finish_queued": False,
                "delivered": delivered,
                "remaining": undelivered,
                "close_rejected": True,
                **accounting,
            }
        queued = terminal is not None  # still pending: queued, not yet sent
        if undelivered:
            why = (
                f"the server refused this machine's credential (401/403) -- {SIGN_IN_HINT}"
                if auth_blocked
                else f"not delivered within {timeout:g}s; the background worker will deliver them"
            )
            state = f"closing {verdict} (queued)" if queued else f"already {verdict}"
            if not getattr(self, "_left_without_token", None):  # else nothing here sends them, as it said
                _diagnostics.warn(
                    f"probe: run {self.id} is {state}; {undelivered} of its write(s) are "
                    f"still queued on disk: {why}. {self._describe_drain()} See `probe outbox status`.",
                    stacklevel=5,
                )
            self._client.hand_off_delivery()
        self._warn_unrecoverable(
            accounting,
            recorded=False,
            unmarked_because=(
                f"its close ({verdict}) was already queued without the marker"
                if queued
                else f"its close ({verdict}) was already sent"
            ),
        )
        self._release_run_lock()
        if undelivered or set(accounting) - {"losses"}:  # losses alone: the close line said them; the row stands
            return {
                "finish_queued": False,
                "delivered": delivered,
                "remaining": undelivered,
                **accounting,
            }
        return self._data
from probe.sdk.run.closing.drain import _close_reserve, get_status_deadline  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.run.metrics.values import _now  # noqa: E402 -- pieces need each other; the front door loads this one first
import probe.sdk.run.closing.stored as _stored  # noqa: E402 -- loaded before a close: a frozen home holds an import (S6)
from probe.sdk.run.summary import _summary_wire, _with_finish_accounting  # noqa: E402 -- pieces need each other; the front door loads this one first


def _is_service_fate_shared() -> bool:
    """The Probe service this process uses goes with this job (`handoff.is_fate_shared`)."""
    from ....foundation.service_api import handoff

    return handoff.is_fate_shared()
