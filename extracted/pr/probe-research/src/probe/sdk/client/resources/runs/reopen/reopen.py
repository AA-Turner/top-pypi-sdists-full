"""ReopenMixin, Client's methods: resume an incumbent run: deliver its queued backlog and close
before taking over (twin: app/runs)."""

from __future__ import annotations
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from ......foundation.safe_warn import safe_warn as _diagnostics

from probe.generated.enums import RunStatus

from ..... import errors


# Late import to avoid a cycle at module load (Run needs Client, Client returns Run).
from .....run.run import Run  # noqa: E402
_TAKEOVER_DRAIN_SECONDS = 120.0
#: How long a join's wait goes on with no answered read of its run, a hanging one included. It then reopens the run
#: unread: `probe.init()`'s own budget waits out the outage.
_JOIN_UNREAD_SECONDS = 30.0


@dataclass(frozen=True)
class JoinRequest:
    """A job coming back by its run's id (`_reopen_for_attach`): what its reopen also asks the server. The wait before
    it never refuses it (DESIGN.md "A job that joins")."""

    is_token_alone: bool = False
    should_check_same_job: bool = False


class DataNotStored(errors.ConflictError):
    """The server is still storing what the last attempt sent, or cannot say. ``why``: which, as a clause."""

    def __init__(self, message: str, *, why: str) -> None:
        super().__init__(message)
        self.why = why


class _HasNewerAttempt(Exception):
    """Another process reopened the run while a join waited: nothing is left to wait for."""


def _is_waited_for(op: dict) -> bool:
    """Whether the takeover barrier waits for ``op``, and sends it: not a non-blocking op on a lane
    of its own (the open's code-bytes archive; multipart uploads have a queue no barrier reads).
    Nothing of the run is ordered after one, no write epoch fences an upload, and a store that
    never answers it must not spend the barrier's budget."""
    return not (op.get("blocking") is False and isinstance(op.get("lane"), str) and op["lane"])


class ReopenMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def _resume_run(
        self,
        old: dict,
        run_kw: dict,
        *,
        rewind_to_step: int | None = None,
        takeover: bool = False,
    ) -> Run:
        """Reopen a dead incumbent and hand back a live handle on it.

        The session id minted here is the writer fingerprint the reopen
        registers (research-os#364): the engine's write epoch bumps, so a
        zombie predecessor still logging can be told apart from this process
        — and, since 0185, refused at the door (the receipt's epoch rides on
        every write the handle makes). The receipt's ``last_step`` arms the
        handle's resume guard. Snapshot again after this returns — each
        attempt's code+env is its own execution record.

        The reopen itself, its backlog barrier and its takeover wait are
        `_drain_then_reopen`'s; ``IncumbentCompleted`` when the incumbent
        turned out completed."""
        session_id = str(uuid.uuid4())
        # 2.8: the resumed attempt writes under its own lease -- a launcher's
        # when a launcher resumes, and none when it will not beat (as a create).
        writer = (
            _writer_lease("launcher" if run_kw.get("launcher") else "owner", session_id)
            if run_kw.get("heartbeat", True) and self._leases_available()
            else None
        )
        receipt = self._drain_then_reopen(
            old,
            session_id,
            rewind_to_step=rewind_to_step,
            is_takeover=takeover,
            should_heartbeat=run_kw.get("heartbeat", True),
            is_launcher=bool(run_kw.get("launcher")),
            writer=writer,
        )
        row = receipt.get("run") or receipt
        if receipt.get("write_epoch") is not None:
            _repin_bracket_lease(old["id"], receipt["write_epoch"])
        handle = self.attach_run(
            row,
            heartbeat=run_kw.get("heartbeat", True),
            session_id=session_id,
            resume_from_step=receipt.get("last_step"),
            write_epoch=receipt.get("write_epoch"),
            writer=writer,
        )
        # A retry wrapper resuming inside the last attempt's `except`: that error is not this one's.
        from probe.sdk.diagnostics import mark_run_opened_during

        mark_run_opened_during(handle)
        self._apply_new_start(handle, run_kw)
        return handle

    def _apply_new_start(self, handle: Run, run_kw: dict) -> None:
        """The type and total steps this start gave, as a launcher's job applies its own. A failure warns: the run is
        open."""
        from .....fluent.attach import apply_declared
        from .....guard import SDK_GUARD

        try:
            apply_declared(handle, run_type=run_kw.get("run_type"), total_steps=run_kw.get("total_steps"))
        except Exception as exc:  # noqa: BLE001 -- never a reason to lose the run it continues
            if not SDK_GUARD.should_swallow(exc):
                raise
            SDK_GUARD.record_failure("the type and total steps of the run it continues", exc, run=handle)

    def _wait_then_reopen(
        self,
        run_id: str,
        *,
        session_id: str,
        rewind_to_step: int | None,
        should_heartbeat: bool | None,
        is_launcher: bool,
        writer: dict | None,
        expected_write_epoch: int | None = None,
        resolve_rewind: Callable[[], int] | None = None,
    ) -> dict:
        """`reopen_run(wait=True)`: reopen run ``run_id`` by id the way a relaunch with its
        ``external_id`` does (T14): its queued backlog first, then a `running` one taken over
        once silent, within ``PROBE_TAKEOVER_WAIT_SEC``. A completed run is refused with the
        choices, and so is one that ended past the attach window (`_get_reopen_window_seconds`)."""
        if rewind_to_step is not None or resolve_rewind is not None:
            # Before any state changes, as `on_conflict=Rewind` does: an older server would reopen and delete nothing.
            self._require_feature(
                "run_rewind",
                "this server predates run rewind (0185): a reopen would silently ignore rewind_to_step and "
                "delete nothing. Upgrade research-os, or start a new attempt.",
            )
        old = self.get_run(run_id)
        status = old.get("status")
        self._refuse_past_reopen_window(old)
        try:
            return self._drain_then_reopen(
                old,
                session_id,
                rewind_to_step=rewind_to_step,
                is_takeover=status in self._LIVE_RUN_STATUSES and self._supports_takeover(),
                should_heartbeat=should_heartbeat,
                is_launcher=is_launcher,
                writer=writer,
                expected_write_epoch=expected_write_epoch,
                resolve_rewind=resolve_rewind,
            )
        except IncumbentCompleted as exc:
            raise IncumbentCompleted(
                f"{exc} To continue it in place, rewind it from a checkpoint: "
                f"reopen_run({old['id']!r}, session_id=..., rewind_to_step=N, wait=True), or "
                "on_conflict=probe.Rewind(step=N) under probe.init. To keep it, start a new attempt: "
                'a new run, or probe.init(external_id=..., on_conflict="auto"), which opens it as '
                "its linked retry <key>-rN.",
                detail=exc.detail,
            ) from exc

    def _refuse_past_reopen_window(self, row: dict) -> None:
        """`reopen_run(wait=True)` adopts an ended run only within the attach window (`_get_reopen_window_seconds`)."""
        ended_at = row.get("ended_at")
        if row.get("status") not in self._LIVE_RUN_STATUSES and ended_at and self._older_than_reopen_window(
            ended_at, row
        ):
            raise errors.ConflictError(
                f"run {row.get('slug') or row.get('id')} ended at {ended_at}, past the "
                f"{self._describe_reopen_window(row)} reopen_run(wait=True) adopts: an id this old is more likely "
                "stale than meant. To continue it anyway, call reopen_run without wait."
            )

    def _drain_then_reopen(
        self,
        old: dict,
        session_id: str,
        *,
        rewind_to_step: int | None,
        is_takeover: bool,
        should_heartbeat: bool | None,
        is_launcher: bool,
        writer: dict | None,
        expected_write_epoch: int | None = None,
        resolve_rewind: Callable[[], int] | None = None,
        join: JoinRequest | None = None,
    ) -> dict:
        """Deliver what the incumbent left queued in this outbox, then reopen it: the receipt.

        ``rewind_to_step`` asks the reopen to discard the record from that
        step onward in the same transaction. The echo check is the second
        lock behind the feature preflight: never trust a destructive request
        a server did not explicitly confirm honoring.

        ``is_takeover`` (2.3) reopens a `running` incumbent the server judges
        silent, waiting within ``PROBE_TAKEOVER_WAIT_SEC`` when it is not
        silent yet. Either way the incumbent's own queued ops in this outbox
        are delivered FIRST: a replacement pod on a persistent outbox finds
        the old attempt's epoch-E ops there, and the reopen's E+1 would fence
        every one of them.

        The incumbent's queued STATUS writes are held aside meanwhile, and
        retired once the run has a newer attempt: this reopen's, or the one
        another process made first. Any other refusal or error puts them
        back, so a relaunch that does NOT take over never costs the incumbent
        its close (review of #2019, MED-A).

        ``join``: a job coming back by its run's id. What the wait cannot
        settle is said, never a refusal.

        ``IncumbentCompleted`` (no rewind) when the incumbent completed: its
        queued close was delivered here, or it closed while the takeover
        waited (T14). A resume never appends onto a completed run."""
        from .....delivery.transport.deadlines import pause_patience

        # Both long steps have their own bounds (PROBE_TAKEOVER_DRAIN_SEC and
        # PROBE_TAKEOVER_WAIT_SEC), and `probe.init()`'s budget (#2027,
        # PROBE_INIT_TIMEOUT_SEC) must not cut them off: a requeue that waits
        # for its dead incumbent to go quiet would otherwise die at 90 s with
        # a DeadlineExceeded after doing most of the wait. Paused, not only
        # suspended: the reopen after a 100 s send still has its budget.
        steps: list[int] = []  # what `resolve_rewind` answered, for the echo check

        def resolve() -> int:
            step = resolve_rewind()
            if isinstance(step, bool) or not isinstance(step, int) or step < 0:
                # None (a callback with no return) would send no rewind: a plain reopen, nothing hidden.
                raise errors.ValidationError(
                    f"resolve_rewind returned {step!r}: the rewind step must be a non-negative integer, the first "
                    "step the relaunch rewrites. Nothing was reopened."
                )
            steps.append(step)
            return step

        is_rewind = rewind_to_step is not None or resolve_rewind is not None
        closes = self._queued_completed_close(old) if is_takeover else False
        name = old.get("slug") or old.get("id")
        with pause_patience():
            try:
                held = self._drain_before_takeover(old)
            except Exception as exc:  # noqa: BLE001 -- a broken outbox is no reason to refuse a job its run
                if join is None:
                    raise
                held = []
                _diagnostics.warn(
                    f"probe: could not send what the previous attempt of run {name} left on this machine "
                    f"({type(exc).__name__}: {exc}); this job joins the run without it."
                )
        if closes:
            # The incumbent FINISHED: its `completed` close was still queued
            # here, and the barrier just delivered it. A resume never appends
            # onto a completed run; a rewind still may (review of #2019).
            fresh = self.get_run(old["id"])
            if fresh.get("status") == RunStatus.completed:
                if not is_rewind:
                    self._release_status_writes(held, retire=False)
                    # `_create_run_with_policy` opens the attempt as its retry, as for any completed run (#18).
                    raise IncumbentCompleted(
                        f"run {name!r} already completed -- its close was still queued "
                        "in this outbox and has now been delivered. Resuming would append "
                        "onto a good record."
                    )
                is_takeover = False  # a rewind of a completed run is a plain reopen
        try:
            if is_takeover:
                with pause_patience():
                    receipt = self._reopen_taking_over(
                        old,
                        session_id,
                        rewind_to_step,
                        heartbeat=should_heartbeat,
                        launcher=is_launcher,
                        writer=writer,
                        expected_write_epoch=expected_write_epoch,
                        resolve_rewind=resolve if resolve_rewind is not None else None,
                    )
            else:
                with pause_patience():
                    if join is not None:
                        if self._wait_before_join(old):
                            expected_write_epoch = old.get("write_epoch")  # also after a queue's guess: never a third
                    else:
                        self._wait_for_incumbent_data(
                            old, time.monotonic() + _takeover_wait_budget(), is_rewind=is_rewind
                        )
                if join is None and self._get_reopen_window_seconds(old) > self._REOPEN_MAX_AGE_SECONDS:
                    # C4: the 7 days were for a run with no data; what the drain just delivered may be its first. A run
                    # this read sees completed is `IncumbentCompleted`, so `auto` opens its linked retry.
                    fresh = self.get_run(old["id"])
                    if fresh.get("status") == RunStatus.completed and not is_rewind and self._older_than_reopen_window(
                        fresh.get("ended_at") or old["ended_at"], fresh
                    ):
                        raise IncumbentCompleted(f"run {name!r} is completed. Resuming would append onto a good record.")
                    self._refuse_past_reopen_window(fresh)
                receipt = self.reopen_run(
                    old["id"], session_id=session_id, writer=writer, expected_write_epoch=expected_write_epoch,
                    rewind_to_step=resolve() if resolve_rewind is not None else rewind_to_step,
                    is_token_alone=join is not None and join.is_token_alone,
                    should_check_same_job=join is not None and join.should_check_same_job,
                )
        except errors.ConflictError as exc:
            self._release_status_writes(held, retire=bool(held) and self._has_newer_attempt(old, exc))
            if (
                not is_rewind
                and not isinstance(exc, IncumbentCompleted)
                and (_is_closing_completed(exc) or self._is_completed_now(old))
            ):
                # It closed `completed` while the takeover waited (a stopped pod's own finish(), T14), or its writer's
                # `completed` close waits on the server for the data (the 409 says so, decided under the run lock).
                raise IncumbentCompleted(
                    f"run {name!r} is completed. Resuming would append onto a good record.",
                    detail=exc.detail,
                ) from exc
            raise
        except BaseException:
            self._release_status_writes(held, retire=False)
            raise
        self._release_status_writes(held, retire=True)
        self._clear_draining_tag(old, receipt)
        rewind_to_step = steps[-1] if steps else rewind_to_step
        if rewind_to_step is not None and receipt.get("rewound_to") != rewind_to_step:
            raise errors.ConflictError(
                f"reopen returned no rewind echo for step {rewind_to_step} — "
                "the server did not honor the rewind (a pre-0185 backend "
                f"drops the field silently). Run {old['id']} is now reopened "
                "WITHOUT anything deleted; its old points still hold their "
                "steps. Upgrade the server, then retry."
            )
        return receipt

    def _wait_before_join(self, old: dict) -> bool:
        """`_wait_for_incumbent_data` for a job that joins ``old``: what is not stored in time, or cannot be read, is
        said and the job goes on. Whether another process reopened the run meanwhile."""
        name = old.get("slug") or old.get("id")
        try:
            self._wait_for_incumbent_data(old, time.monotonic() + _takeover_wait_budget(), is_join=True)
        except _HasNewerAttempt:
            return True
        except DataNotStored as exc:
            _diagnostics.warn(
                f"probe: run {name}: {exc.why}. This job joins it now, so the server may refuse that data: "
                f"`probe run check {name}` says what it refused."
            )
        return False

    def _wait_for_incumbent_data(
        self, old: dict, deadline: float, *, is_rewind: bool = False, is_join: bool = False
    ) -> None:
        """Before a reopen moves the epoch: wait, until ``deadline`` (monotonic), for the server to STORE what the
        incumbent sent. Accepted data stored after the reopen is refused as a stale writer's, past the stored steps
        D17 fills (T14 smoke: a SIGTERM'd writer's last 13 points, applied 48 s after they were accepted). Still
        storing at ``deadline``: DataNotStored. A server or team without the ingest queue serves no
        `ingest`: nothing waits. A fresh read showing the run closing `completed` (its writer's close kept for the data)
        raises IncumbentCompleted unless this is a rewind: an older server's reopen would clear that close.
        ``is_join`` stops sooner: `_JOIN_UNREAD_SECONDS` since the last answered read, or `_HasNewerAttempt`."""
        from .....delivery.outbox.waiter import DeliveryIncomplete
        from .....delivery.transport.deadlines import deadline_scope
        from .....run.closing.stored import describe_storing, has_reached, wait_for_stored_data
        from . import takeover  # its `_takeover_sleep`, looked up per wait: tests replace it

        name = old.get("slug") or old.get("id")
        seen: dict = {}
        target: list = []  # what was accepted when the wait began: a live writer's later data never holds it

        answered_at = time.monotonic()

        def build_unread() -> DataNotStored:
            return DataNotStored(
                f"run {name}: could not read whether the server stored what its previous attempt sent, so it was "
                "not reopened (a reopen before then would make the server refuse that data). Retry in a minute, "
                "or allow a longer wait with PROBE_TAKEOVER_WAIT_SEC.",
                why="could not read whether the server stored what its previous attempt sent",
            )

        def read_row() -> dict | None:
            nonlocal answered_at
            unread_deadline = answered_at + _JOIN_UNREAD_SECONDS if is_join else None
            try:
                with deadline_scope(unread_deadline):  # a join's read that hangs ends with its wait
                    row = self.get_run(old["id"])
            except errors.RosError as exc:
                if unread_deadline is not None and time.monotonic() >= unread_deadline:
                    raise build_unread() from exc
                if isinstance(exc, errors.DeadlineExceeded):
                    raise  # the caller's own budget (probe.init's), not a read to retry
                return None
            answered_at = time.monotonic()
            if isinstance(row, dict):
                seen["row"] = row
                if is_join and row.get("write_epoch") != old.get("write_epoch"):
                    raise _HasNewerAttempt
                if not is_rewind and row.get("closing_status") == RunStatus.completed.value:
                    raise IncumbentCompleted(
                        f"run {name!r} is closing completed: its writer finished it and the server is storing its "
                        "last data. Resuming would append onto a good record."
                    )
            return row

        def sleep_until_next_read(seconds: float) -> None:
            if is_join:
                seconds = min(seconds, max(0.0, answered_at + _JOIN_UNREAD_SECONDS - time.monotonic()))
            takeover._takeover_sleep(seconds)

        def is_storing() -> bool:
            ingest = (seen.get("row") or {}).get("ingest")
            return isinstance(ingest, dict) and not has_reached(ingest, target[0] if target else None)

        row = read_row()
        while row is None:
            # Unread is not "nothing pending": read again until the deadline (never start a read past it).
            left = deadline - time.monotonic()
            if left <= 0:
                break
            sleep_until_next_read(min(5.0, left))
            if time.monotonic() >= deadline:
                break
            row = read_row()
        if row is None:
            raise build_unread()
        if isinstance((seen.get("row") or {}).get("ingest"), dict):
            target.append(seen["row"]["ingest"].get("accepted_offset"))
        if not is_storing():
            return
        pending = int(seen["row"]["ingest"].get("pending_points") or 0)
        left = max(0.0, deadline - time.monotonic())
        if left > 0:
            _diagnostics.warn(
                f"probe: run {name}: the server is still storing {pending or 'the last'} point(s) its previous "
                f"attempt sent; waiting up to {left:.0f}s (PROBE_TAKEOVER_WAIT_SEC) so the reopen does not refuse them."
            )
        try:
            wait_for_stored_data(
                read_row, row, run_ref=str(name), write_epoch=None, deadline=deadline,
                on_progress=lambda _line: None, sleep=sleep_until_next_read,
            )
        except DeliveryIncomplete:
            pass  # refusals of the incumbent's own: already lost, not a reason to wait or refuse
        if is_storing():
            ingest = seen["row"]["ingest"]
            reason = describe_storing(ingest)
            why = (f"the server is still storing {int(ingest.get('pending_points') or 0)} point(s) its previous attempt "
                   f"sent{f' ({reason})' if reason else ''}")
            raise DataNotStored(
                f"run {name}: {why}. Reopening now moves the run to a new write epoch "
                "and the server would refuse them, so it was not reopened. Retry in a minute, or allow a longer "
                "wait with PROBE_TAKEOVER_WAIT_SEC.",
                why=why,
            )

    def _has_newer_attempt(self, old: dict, exc: errors.ConflictError) -> bool:
        """Whether another process reopened the run since ``old`` was read: the refusal's epoch, else one read. False
        when neither says: a held close then goes back naming its own attempt, which the server fences."""
        epoch, read_epoch = (exc.detail.get("write_epoch") if isinstance(exc.detail, dict) else None), old.get("write_epoch")
        if epoch is None:
            try:
                epoch = self.get_run(old["id"]).get("write_epoch")
            except errors.RosError:
                return False
        return isinstance(epoch, int) and isinstance(read_epoch, int) and epoch > read_epoch

    def _is_completed_now(self, old: dict) -> bool:
        """Whether the incumbent reads `completed` now (one read; False when it cannot be read)."""
        try:
            return self.get_run(old["id"]).get("status") == RunStatus.completed.value
        except errors.RosError:
            return False

    def _queued_completed_close(self, old: dict) -> bool:
        """Whether this outbox still holds the incumbent's queued `completed`
        close (one read of the queue; False when it cannot be read)."""
        refs = {str(r) for r in (old.get("id"), old.get("slug")) if r}
        try:
            return any(
                op.get("run_ref") in refs
                and (
                    (
                        op.get("method") == "PATCH"
                        and (op.get("body") or {}).get("status") == RunStatus.completed
                    )
                    # 2.8: a leased writer's verdict is its queued release.
                    or (
                        op.get("method") == "POST"
                        and str(op.get("path") or "").endswith("/release")
                        and (op.get("body") or {}).get("exit_status") == "completed"
                    )
                )
                for _, op in self.journal.pending()
            )
        except Exception:  # noqa: BLE001 -- unreadable: nothing is known to be queued
            return False

    def _drain_before_takeover(self, old: dict) -> None:
        """Deliver what the incumbent left queued HERE before its epoch moves.

        Scoped to the incumbent's refs (its id, and its slug for CLI ops), and
        to the ops queued BEFORE this barrier began: an op of those refs that
        appears meanwhile means a LIVE writer shares this outbox (a duplicate
        launch on the same box), so the barrier stops at once and the takeover
        conflicts as it should, instead of chasing a live queue and then
        warning about ops that are not a dead attempt's.

        The incumbent's queued STATUS writes are HELD aside, never delivered
        by the barrier: a queued `completed` would close the run the relaunch
        is taking over (and fail it), a queued `failed` would mail a crash
        notice. Returns their names; `_drain_then_reopen` retires them once the
        run has a newer attempt and puts them back otherwise. Data still lands, under
        the old epoch, before the reopen moves it.

        Bounded by ``PROBE_TAKEOVER_DRAIN_SEC`` (120), every request of every
        pass included (`deadline_scope`). A detached worker mid-pass holds the
        drain lock, so this never blocks on it.
        What is still queued at the bound is SAID, not silently fenced."""
        refs = {str(r) for r in (old.get("id"), old.get("slug")) if r}
        mine = str(self.journal.dir)

        def _add_waiting(queue, where: str, out: dict) -> None:
            for name, op_id, ref, readable, _blocking in queue._waiting_items():
                if readable and ref in refs:
                    out.setdefault((where, name), {"op_id": op_id, "run_ref": ref})

        def _add_rows(queue, where: str, out: dict) -> None:
            """Rows logged but not in line yet, as one write per file; before the queue's folders, where they go."""
            for one in read_unlanded_rows(queue.dir)[0]:
                if one.op.get("run_ref") in refs:
                    known = out.get((where, one.path.name))
                    end = max(one.end, known[ROWS_KEY]["files"][one.path.name][1] if known else 0)
                    out[(where, one.path.name)] = {**one.op, "op_id": None, ROWS_KEY: {"files": {one.path.name: [0, end]}}}

        def queued() -> dict[tuple[str, str], dict]:
            """The incumbent's queued ops, by (queue, name): this client's queue,
            and every other queue of the outbox whose own worker is running --
            writes of the run queued under another credential (#2035) that
            someone is delivering right now (#2041 round 5). One nobody can
            send here is only named in the warning below. The ops the barrier
            does not wait for (`_is_waited_for`: the open's archive) are left out.
            Uploads still in a waiting room count too, under the name their
            promotion writes them as: promoted meanwhile (by a barrier pass, by
            a worker), they are the same backlog, not a live writer's."""
            out: dict[tuple[str, str], dict] = {}
            try:
                _add_rows(self.journal, mine, out)
                for path, op in self.journal.pending():
                    if op.get("run_ref") in refs and _is_waited_for(op):
                        out[(mine, path.name)] = op
                _add_waiting(self.journal, mine, out)
                for queue in self.journal.other_queues():
                    if queue.receipt_enabled or not queue.worker_alive():
                        continue
                    _add_rows(queue, str(queue.dir), out)
                    for path, op in queue.pending():
                        if op.get("run_ref") in refs and _is_waited_for(op):
                            out[(str(queue.dir), path.name)] = op
                    _add_waiting(queue, str(queue.dir), out)
            except Exception:  # noqa: BLE001 -- an unreadable queue has nothing to barrier
                return out
            return out

        # A relaunch killed mid-barrier left its hold behind: put it back.
        self._restore_expired_holds()
        if not refs:
            return []
        # What the dead attempt logged joins its backlog now: landed mid-barrier, it would read as a live writer's.
        queue_rows(self.journal, lock_timeout=5.0)
        before = queued()
        if not before and not self._incumbent_writes_elsewhere(refs):
            return []
        held = self._hold_status_writes(
            old, {name: op for (where, name), op in before.items() if where == mine}
        )
        try:
            return self._deliver_backlog(old, refs, queued, held)
        except BaseException:
            # Ctrl-C or a bug mid-barrier: the hold must not outlive it.
            self._release_status_writes(held, retire=False)
            raise

    def _deliver_backlog(self, old: dict, refs: set[str], queued, held: list[str]) -> list[str]:
        """The barrier's delivery loop (see `_drain_before_takeover`).

        ONE deadline, inside a pass too (#2011's `deadline_scope`): each
        request of the drain is bounded by what is left of
        ``PROBE_TAKEOVER_DRAIN_SEC``, and one that would start after it is not
        sent, so a long backlog can no longer hold a relaunch's `init()` for as
        long as a whole pass takes (review of #2019, MED-2)."""
        from ......foundation.durable.durable import backoff_delays
        from .....delivery.outbox.drain.drain import drain
        from .....delivery.transport.deadlines import deadline_scope

        before = queued()
        # Only what it waits for: a pass sending the open's archive could spend the budget on it.
        waited_for = frozenset(op.get("op_id") for op in before.values() if op.get("op_id"))
        origins = {get_origin(op) for op in before.values() if op.get("op_id")}
        row_ends = get_row_ends(before.values())
        budget = _env_seconds("PROBE_TAKEOVER_DRAIN_SEC", _TAKEOVER_DRAIN_SECONDS)
        deadline = time.monotonic() + budget
        delays = backoff_delays(1_000_000, (0.5, 10.0))
        remaining: set[str] = set(before)
        outage = has_new_writer = False
        retired_line = None
        while remaining:
            for ref in sorted(refs):
                if time.monotonic() >= deadline:
                    break
                try:
                    with deadline_scope(deadline):
                        report = drain(
                            self.journal,
                            run_ref=ref,
                            only_ops=waited_for,
                            client_factory=self._outbox_client_factory(),
                            wait_for_lock=False,
                            promote_timeout=max(0.0, deadline - time.monotonic()),
                        )
                except errors.TransportError as exc:
                    outage, retired_line = True, errors.get_retired_line(exc)
                except Exception:  # noqa: BLE001 -- the bound below decides, not one error
                    pass
                else:
                    # The run's own lane only: an upload on a lane of its own (the open's
                    # archive) stalls on the store, which says nothing about the API.
                    stall = (report.stalled_runs or {}).get(ref)
                    if (
                        report.unreachable
                        or report.auth_blocked
                        or (
                            stall is not None
                            and stall.status is None
                            # A HELD run sent nothing, so says nothing about the
                            # server (#2041 round 5).
                            and not getattr(stall, "held", False)
                        )
                    ):
                        # The server cannot be reached (or refuses the
                        # credential): nothing of the backlog can land, and the
                        # reopen after this would fail the same way. Stop now
                        # rather than loop for the whole budget outside
                        # `probe.init()`'s own (review of #2019).
                        outage, retired_line = True, errors.get_retired_line(report)
                if outage:
                    break
            if outage:
                break
            now_queued = queued()
            for key, op in now_queued.items():
                # The rest of an op refused for one of its rows, or rows of the backlog put in line since.
                if key not in before and (op.get(SPLIT_FROM_KEY) in origins or holds_rows_before(op, row_ends)):
                    before[key] = op
                    waited_for |= {op.get("op_id")}
                    origins.add(get_origin(op))
            if set(now_queued) - set(before):
                if old.get("status") not in self._LIVE_RUN_STATUSES:
                    # The run had ended: most likely a sibling rank reopened it and logs here. The hold waits for the
                    # reopen's answer, or the old `failed` close would end the new attempt.
                    remaining, has_new_writer = set(now_queued) & set(before), True
                    break
                # A live writer is appending: not a dead attempt's backlog, and
                # its verdict is its own. Back at once, ahead of what it adds.
                self._release_status_writes(held, retire=False)
                return []
            remaining = set(now_queued) & set(before)
            now = time.monotonic()
            if not remaining or now >= deadline:
                break
            time.sleep(min(next(delays), max(deadline - now, 0.0)))
        if outage:
            remaining = set(queued()) & set(before)
        left = queued()
        stranded = self._incumbent_writes_elsewhere(refs)
        if remaining or stranded:
            why = (
                retired_line or "the server could not be reached"
                if outage
                else "another process writes to the run on this machine"
                if has_new_writer
                else f"not delivered within {budget:g}s (PROBE_TAKEOVER_DRAIN_SEC)"
            )
            also = (
                f" {stranded} of them are queued under another credential this process "
                "does not hold (a rotated PROBE_TOKEN, say) and no worker of that "
                "credential is running: they cannot land before the reopen."
                if stranded
                else ""
            )
            _diagnostics.warn(
                f"probe: {len(remaining) + stranded} op(s) the previous attempt of run "
                f"{old.get('slug') or old.get('id')} queued in this outbox were not "
                f"delivered{_describe_undelivered([left[key] for key in remaining if key in left])}: "
                f"{why if remaining else 'nothing here may send them'}.{also} If "
                "this relaunch reopens the run under a new write epoch the server will "
                "refuse them; they stay visible in `probe outbox status`."
            )
        return held

    def _incumbent_writes_elsewhere(self, refs: set[str]) -> int:
        """The incumbent's queued writes in OTHER credential queues (#2035)
        that no running worker is delivering: stranded as far as a takeover
        is concerned (#2041 round 5, a relaunch with a rotated PROBE_TOKEN)."""
        count = 0
        try:
            for queue in self.journal.other_queues():
                if queue.receipt_enabled or queue.worker_alive():
                    continue
                count += sum(op.get("run_ref") in refs for _path, op in list_unlanded_ops(queue.dir))
                count += sum(
                    1 for _path, op in queue.pending() if op.get("run_ref") in refs and _is_waited_for(op)
                )
        except Exception:  # noqa: BLE001 -- best-effort: the warning is the point
            return count
        return count
from probe.sdk.client.resources.runs.reopen.conflict import IncumbentCompleted, _repin_bracket_lease, _writer_lease  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.row_log.landing import queue_rows  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.row_log.row_log import list_unlanded_ops, read_unlanded_rows  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.row_log.row_ops import ROWS_KEY, SPLIT_FROM_KEY, get_origin, get_row_ends, holds_rows_before  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.client.resources.runs.reopen.takeover import _env_seconds, _takeover_wait_budget  # noqa: E402 -- pieces need each other; the front door loads this one first


def _describe_undelivered(ops: list[dict]) -> str:
    """` (2 x POST /v1/runs/R/metrics, upload 'ckpt-200')`: what a drain left behind, so the warning names it."""
    from collections import Counter

    from .....delivery.journal.failures.auto_retries import describe_write

    counts = Counter(describe_write(op) or "a write" for op in ops)
    named = ", ".join(f"{n} x {what}" if n > 1 else what for what, n in counts.most_common(5))
    more = f", and {len(counts) - 5} more kinds" if len(counts) > 5 else ""
    return f" ({named}{more})" if named else ""


def _is_closing_completed(exc: errors.ConflictError) -> bool:
    """The server's 409 for a run whose writer's `completed` close waits for its data (T14)."""
    return isinstance(exc.detail, dict) and exc.detail.get("closing_status") == RunStatus.completed.value
