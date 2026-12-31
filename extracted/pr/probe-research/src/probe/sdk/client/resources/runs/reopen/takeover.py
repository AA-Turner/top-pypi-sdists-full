"""TakeoverMixin, Client's methods: reopen a run and take over from an incumbent that went silent,
within the takeover budget (twin: app/runs)."""

from __future__ import annotations
import math
import os
import sys
import time
import uuid
from collections.abc import Callable
from enum import Enum

from probe.generated.api_paths import RUN_REOPEN
from probe.generated.enums import RunStatus
from probe.generated.units import SECONDS_PER_DAY, SECONDS_PER_HOUR
from ..... import agent_session
from ......foundation.safe_warn import safe_warn as _diagnostics

from ..... import errors

from ......foundation.request_identity.surface import Surface
from probe.sdk.routes import WriteOp, path_for


#: SDK reliability 2.3, requeue takeover. How long a relaunch waits for a
#: `running` incumbent to go silent before taking it over, and how long it spends
#: first delivering what the incumbent left queued in this outbox.
_TAKEOVER_WAIT_SECONDS = 300.0
#: The server's bounds on `takeover_stale_after_seconds`.
_TAKEOVER_MIN_SILENCE = 180
_TAKEOVER_MAX_SILENCE = SECONDS_PER_HOUR


def _env_seconds(name: str, default: float) -> float:
    """A non-negative seconds budget from the environment; malformed warns."""
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw)
    except ValueError:
        value = math.nan
    if not math.isfinite(value):  # inf would wait forever, nan compares false everywhere
        _diagnostics.warn(f"ignoring malformed {name}={raw!r}; expected a finite number of seconds")
        return default
    return max(0.0, value)


def _takeover_wait_budget() -> float:
    """``PROBE_TAKEOVER_WAIT_SEC`` (300). A notebook cell never blocks for
    minutes on its own: under ipykernel the default is 0, so a live incumbent
    conflicts at once unless the variable asks for a wait."""
    default = 0.0 if "ipykernel" in sys.modules else _TAKEOVER_WAIT_SECONDS
    return _env_seconds("PROBE_TAKEOVER_WAIT_SEC", default)


def _takeover_threshold() -> int:
    """Silence that proves an incumbent dead: three of OUR beat intervals (a
    live one beats at least that often), never under the server's floor."""
    from .....run.closing.heartbeat import _heartbeat_interval

    import math

    interval = _heartbeat_interval()
    wanted = math.ceil(3 * interval) if interval > 0 else 0
    return int(min(_TAKEOVER_MAX_SILENCE, max(_TAKEOVER_MIN_SILENCE, wanted)))


def _get_seconds_since(at: object) -> float | None:
    """Seconds from the ISO time `at` to now; None when it does not parse (no zone reads as UTC)."""
    from datetime import datetime
    from probe.foundation.compat.compat import UTC

    try:
        parsed = datetime.fromisoformat(str(at).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return (datetime.now(UTC) - parsed).total_seconds()


def describe_ending(status: object, ended_at: object) -> str:
    """How a run ended, for a person: "crashed 3 h 44 min ago", or "crashed" when the end time does not parse."""
    seconds = _get_seconds_since(ended_at) if ended_at else None
    if seconds is None:
        return str(status)
    minutes = int(max(0.0, seconds) // 60)
    if minutes < 1:
        ago = "under a minute ago"
    elif minutes < 60:
        ago = f"{minutes} min ago"
    elif minutes < 48 * 60:
        ago = f"{minutes // 60} h {minutes % 60} min ago"
    else:
        ago = f"{minutes // (24 * 60)} days ago"
    return f"{status} {ago}"


#: The server's 409 code for a token-alone reopen of a run that already ran (D15, `app/runs/lifecycle/writers/attempts.py`).
_TOKEN_LEFT_OVER = "TOKEN_LEFT_OVER"
#: The server reopens a `failed` run only for a restart of the job that failed (`only_if_same_job`), and its 409 code.
_SAME_JOB_FEATURE = "run_reopen_same_job"
_NOT_SAME_JOB = "NOT_SAME_JOB"
#: Ends the chosen-ending and past-window refusals of an ended run, whose job carries PROBE_RUN_ID: a Kubernetes
#: job re-submitted for a new run often keeps the old Secret (D11). The token-alone refusal has no run id: not there.
_STALE_SECRET_HINT = (
    "If this job was submitted for a newer run, its Secret still carries this run's PROBE_RUN_ID / PROBE_TOKEN; "
    "bind the new one."
)


class AttachRefusal(str, Enum):  # not StrEnum: Python 3.10
    """Why a job's attach will not take an ended run back (`_get_attach_refusal`)."""

    #: Somebody chose that ending: completed, canceled, a failed exit (not a scheduler's SIGTERM).
    CHOSEN = "chosen"
    #: An ending nobody chose, but longer ago than the window attach adopts (`_older_than_reopen_window`).
    PAST_WINDOW = "past_window"
    #: A `failed` exit within 24 h: taken back only when the server proves this job is that one started again
    #: (`only_if_same_job`). A launch by hand (`probe exec RUN`) never is.
    ASK_SERVER = "ask_server"


def _get_refusal_code(exc: errors.RosError) -> str | None:
    """A refusal's `detail.code`, or None."""
    detail = getattr(exc, "detail", None)
    return detail.get("code") if isinstance(detail, dict) else None


def _takeover_sleep(seconds: float) -> None:
    """The wait between takeover attempts, by a name tests can replace."""
    time.sleep(seconds)


class TakeoverMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def _reopen_taking_over(
        self,
        old: dict,
        session_id: str,
        rewind_to_step: int | None,
        *,
        heartbeat: bool | None = None,
        launcher: bool = False,
        writer: dict | None = None,
        expected_write_epoch: int | None = None,
        resolve_rewind: Callable[[], int] | None = None,
    ) -> dict:
        """Reopen a `running` incumbent once the server judges it silent.

        The server answers a not-yet-silent incumbent with 409 +
        ``retry_after_seconds``. Wait that long while it fits the remaining
        budget, one stderr line in all, and retry with the SAME session (the
        reopen is idempotent by session). The budget is ``PROBE_TAKEOVER_WAIT_SEC``
        (300; 0 in a notebook), and whenever it allows any wait it covers at
        least one full threshold plus slack, or a relaunch seconds after the
        death could never succeed. A live duplicate therefore waits out the
        budget and then conflicts: at the first 409 a pod dead for seconds and
        a live one look exactly alike."""
        threshold = _takeover_threshold()
        budget = _takeover_wait_budget()
        if budget > 0:
            budget = max(budget, threshold + _TAKEOVER_BUDGET_SLACK_SECONDS)
        started = time.monotonic()
        waited = 0.0  # what the budget has paid in waits, whatever the clock says
        is_announced = False
        name = old.get("slug") or old.get("id")
        while True:
            try:
                # What the incumbent sent must be stored before the epoch moves (T14), within the same budget.
                self._wait_for_incumbent_data(
                    old, started + budget, is_rewind=rewind_to_step is not None or resolve_rewind is not None
                )
                return self.reopen_run(
                    old["id"],
                    session_id=session_id,
                    # Asked again before each attempt: what the wait delivered may change the step (D20).
                    rewind_to_step=resolve_rewind() if resolve_rewind is not None else rewind_to_step,
                    takeover_stale_after_seconds=threshold,
                    heartbeat=heartbeat,
                    launcher=launcher,
                    writer=writer,
                    expected_write_epoch=expected_write_epoch,
                )
            except errors.ConflictError as exc:
                detail = exc.detail if isinstance(exc.detail, dict) else {}
                retry_after = detail.get("retry_after_seconds")
                if detail.get("closing_status") == "completed":
                    raise  # its writer finished it: no wait makes it resumable (T14)
                if not isinstance(retry_after, (int, float)) or isinstance(retry_after, bool):
                    raise
                spent = max(time.monotonic() - started, waited)
                if retry_after > budget - spent:
                    raise errors.ConflictError(
                        f"run {name} is running and its writer may still be alive: "
                        f"the server can hand it over in {int(retry_after)}s, past "
                        f"this relaunch's wait budget ({budget:g}s, "
                        "PROBE_TAKEOVER_WAIT_SEC). If it is a live duplicate, stop "
                        'it; otherwise relaunch later, or use on_conflict="supersede".',
                        detail=exc.detail,
                    ) from exc
                if not is_announced:
                    is_announced = True
                    _diagnostics.warn(
                        f"probe: run {name} still reads running. Taking it over once "
                        "its writer has been silent long enough: waiting up to "
                        f"{budget:g}s (PROBE_TAKEOVER_WAIT_SEC)."
                    )
                _takeover_sleep(float(retry_after))
                waited += float(retry_after)

    def reopen_run(
        self,
        run_id: str,
        *,
        session_id: str,
        rewind_to_step: int | None = None,
        keep_epoch: bool = False,
        expected_write_epoch: int | None = None,
        takeover_stale_after_seconds: int | None = None,
        heartbeat: bool | None = None,
        launcher: bool = False,
        writer: dict | None = None,
        wait: bool = False,
        is_token_alone: bool = False,
        should_check_same_job: bool = False,
        resolve_rewind: Callable[[], int] | None = None,
        should_continue_after_last: bool = False,
    ) -> dict:
        """``POST /v1/runs/{id}/reopen`` — flip a dead run back to running.

        Returns the reopen receipt: the updated row plus ``write_epoch`` and
        ``last_step``. The caller just resolved the run, so a 404 here is the
        ROUTE missing, not the run — a backend that predates reopen
        (research-os#364) — and is translated into the actionable message
        rather than passed through as \"run not found\".

        ``keep_epoch`` + ``expected_write_epoch`` (SDK reliability 1.1) are
        SELF-recovery: the same attempt coming back after the reaper crashed
        it during an outage. The server keeps the epoch instead of bumping it,
        and only for a ``crashed`` row still on ``expected_write_epoch``;
        anything else is a 409. A server predating it silently ignores both
        fields and bumps, so check ``supports_feature("run_reopen_keep_epoch")``
        first.

        ``wait`` (T14): a restarted process reopening its run by id, while the
        old one may still be closing. Its queued backlog is delivered first; a
        `running` run is taken over once its writer goes silent, waiting up to
        ``PROBE_TAKEOVER_WAIT_SEC`` (300; 0 in a notebook) with one stderr line;
        a run that turns out completed raises ``IncumbentCompleted`` naming the
        choices (a rewind, or a new attempt). It never appends onto a completed
        run. The same path ``probe.init(external_id=...)`` takes.

        ``expected_write_epoch`` without ``keep_epoch`` (D20): the epoch the caller read the run on, not completed.
        The server refuses (409 ``changed``) a run that moved epoch or completed meanwhile, so a rewind never
        erases a finished run. Sent only to a server declaring ``run_reopen_expected_epoch`` (an older one 422s it).

        ``resolve_rewind`` (wait only, instead of ``rewind_to_step``): asked for the rewind step after the old
        attempt's queue is delivered and its data stored, before each reopen attempt, so a checkpoint the drain
        delivered is the one it picks (`probe run resume --checkpoint latest`).

        ``is_token_alone`` (D15): this process holds the run's per-run token and no PROBE_RUN_ID from its launcher.
        The server then refuses (409 ``TOKEN_LEFT_OVER``) a run an attempt already ran in; an older server ignores
        it.

        ``should_check_same_job``: a `failed` run reopens only when its own job ended it and ``writer`` is that job
        started again, else 409 ``NOT_SAME_JOB``. Beside it ``expected_write_epoch`` guards the attempt number only, so
        it may go with a completed run. An older server ignores it and reopens any, so check
        ``supports_feature("run_reopen_same_job")`` first.

        ``should_continue_after_last`` (D51): continue a completed run after its last step of any kind, nothing hidden
        (409 while its data is still arriving). An older server drops the field and refuses a completed run, so
        check ``supports_feature("run_reopen_continue_after_last")`` first. Not with ``wait``, ``keep_epoch`` or a
        rewind, nor ``expected_write_epoch`` on a completed run (409 ``changed``)."""
        if should_continue_after_last and (wait or keep_epoch or rewind_to_step is not None):
            raise errors.ValidationError("should_continue_after_last hides nothing, takes nothing over and starts a "
                                         "new epoch: drop wait, rewind_to_step and keep_epoch")
        if resolve_rewind is not None and (not wait or rewind_to_step is not None):
            raise errors.ValidationError("resolve_rewind goes with wait=True and no rewind_to_step")
        if wait:
            if keep_epoch or takeover_stale_after_seconds is not None:
                raise errors.ValidationError(
                    "reopen_run(wait=True) picks its own takeover threshold and bumps the epoch: "
                    "drop keep_epoch and takeover_stale_after_seconds"
                )
            if is_token_alone:
                # A relaunch by id names its run; a job with only a token attaches (`attach_run`), whose reopen
                # carries D15's refusal. Waiting would send a reopen without it.
                raise errors.ValidationError(
                    "reopen_run(wait=True) is a relaunch that names its run: drop is_token_alone, or attach with "
                    "attach_run(reopen_if_dead=True, is_token_alone=True)"
                )
            if should_check_same_job:
                # The same: `reopen_if_dead` asks it, and waiting would send a reopen without it.
                raise errors.ValidationError(
                    "reopen_run(wait=True) reopens a failed run whoever asks: drop should_check_same_job, or attach "
                    "with attach_run(reopen_if_dead=True)"
                )
            return self._wait_then_reopen(
                run_id,
                session_id=session_id,
                rewind_to_step=rewind_to_step,
                should_heartbeat=heartbeat,
                is_launcher=launcher,
                writer=writer,
                expected_write_epoch=expected_write_epoch,
                resolve_rewind=resolve_rewind,
            )
        try:
            body: dict = {"session_id": session_id}
            if rewind_to_step is not None:
                body["rewind_to_step"] = rewind_to_step
            if should_continue_after_last:
                body["continue_after_last"] = True
            if keep_epoch:
                body["keep_epoch"] = True
                body["expected_write_epoch"] = expected_write_epoch
            elif expected_write_epoch is not None and self._supports_reopen_precondition():
                body["expected_write_epoch"] = expected_write_epoch
            if takeover_stale_after_seconds is not None:
                # 2.3: only after `supports_feature("run_reopen_takeover")`; an
                # older server drops it and refuses the running run as before.
                body["takeover_stale_after_seconds"] = int(takeover_stale_after_seconds)
                if heartbeat is not None:
                    # How THIS attempt will be alive, so the server re-derives
                    # the run's liveness mode the takeover resets (2.2's
                    # writer-gone needs `in-process`). Ignored by older servers.
                    body["heartbeat"] = bool(heartbeat)
                    body["launcher"] = bool(launcher)
            if is_token_alone:
                body["token_alone"] = True
            if should_check_same_job:
                body["only_if_same_job"] = True
            if writer is not None:
                # 2.8: the reopening process's lease, written in the reopen's
                # transaction under the receipt's epoch (ignored on a run that
                # is not `leases`). Only after `run_writer_leases`.
                body["writer"] = _build_writer_registration(writer)
            # A large rewind legitimately outlasts the 30s default (measured:
            # ~34s for 2.5M points), and the route is idempotent by session_id
            # so even a timeout here is safely retryable — but not needing the
            # retry is better than surviving it.
            resp = self.transport.request(
                "POST",
                RUN_REOPEN.format(run_ref=run_id),
                json_body=body,
                # The route is idempotent BY SESSION (a replay returns the
                # committed receipt, no second epoch bump or delete), and this
                # body carries a fixed session_id — so the transport may
                # safely retry a lost response. Without this, a timeout after
                # the server committed left the run running-but-unowned, and
                # every later relaunch 409'd: the wedge the replay exists for.
                idempotent=True,
                timeout=180.0 if rewind_to_step is not None else None,
            )
            return resp.json() if resp.content else None
        except errors.NotFoundError as exc:
            raise errors.NotFoundError(
                "this backend predates run reopen (research-os#364): upgrade "
                'the server, or relaunch with on_conflict="supersede"'
            ) from exc

    def _reopen_for_attach(
        self, data: dict, *, session_id: str | None, is_token_alone: bool = False, writer: dict | None = None
    ) -> dict:
        """Make `data` a row this process can actually write to, or raise.

        The cases, and the distinctions are the whole point:

        * already 'running' -- nothing to do. This is also the MULTI-RANK case:
          eight DDP workers read the same PROBE_RUN_ID, the first reopens, and
          the other seven arrive here to find it live. That is success, not a
          race to lose; treating it as an error would kill every rank but one
          at import and leave a run that looks tracked because rank 0 attached.
        * 'created', 'pending', 'untracked' or 'crashed' inside the age window -- reopen.
          A queued job reaching its run after the sweep rejoins instead of
          beating into a silent no-op forever, and a requeued one continues the
          run its killed attempt left `crashed`. So is a 'failed' that the
          SIGTERM close wrote (`probe_finish.reason` 'terminated', or 'preempted' from an older SDK, #2119): a
          scheduler's stop, which is how `scontrol requeue` ends the attempt
          it is about to start again with the same PROBE_RUN_ID.
        * 'completed' with nothing ever attached -- ask the server to reopen it. A
          cluster queue ends such a run when its job finishes without calling Probe
          (T20), a guess; this attach proves otherwise (a launcher whose child
          attaches late, a slow first attach). The server reopens only that case
          and refuses any other completed run, and this raises as below.
        * any other 'failed' within 24 h -- ask the server, which reopens it only when the job itself ended it
          and this process is that job started again (its container, pod, Kubernetes Job or Slurm job). An older
          server is not asked: raise.
        * 'canceled' / an older 'failed' / anything past the window -- raise,
          naming the run and when it ended. Somebody chose that ending. The
          window is 7 days for a run that never recorded, else 24h
          (`_get_reopen_window_seconds`, C4).
        * reopen refused because a concurrent attach won -- re-read and accept
          the live row, same reasoning as the first case. One that won and already
          ended again is refused: this job never opens a third attempt.

        What the dead attempt left queued here is sent, and stored, before the reopen (`_drain_then_reopen`).
        ``writer``: this process's lease, sent with the reopen.

        ``is_token_alone`` (D15): the job has a per-run token and no PROBE_RUN_ID from its launcher. It never
        reopens an ended run whose dead attempt ran (`_did_an_attempt_run`): a retry carries the id (`probe exec
        --job-token`), and a token found alone is far more likely left over. A run nobody attached yet still reopens. A reopen
        marks the row `_reopened_from` ("crashed 3 h 44 min ago") for the attach's one line.
        """
        status = data.get("status")
        if status in self._LIVE_RUN_STATUSES:
            return data
        run_id = data["id"]
        from .....run.resume.commands import get_fresh_token_command, get_hint_ref

        continue_command = get_fresh_token_command(get_hint_ref(data.get("slug"), run_id))

        def build_chosen(row: dict) -> errors.ConflictError:
            return errors.ConflictError(
                f"run {data.get('slug') or run_id} is {row.get('status')!r} and will not be "
                f"reopened by attach (ended {row.get('ended_at')!r}). Something "
                "chose that ending. If PROBE_RUN_ID is left over from an earlier "
                "job, clear it; to deliberately continue this run, "
                f"`{continue_command}` "
                "reopens it and prints the job's PROBE_RUN_ID and PROBE_RUN_EPOCH "
                f"(`--checkpoint latest` restarts it from a checkpoint). {_STALE_SECRET_HINT}"
            )

        is_queue_guess = status == RunStatus.completed and not data.get("attached_at")
        refusal = self._get_attach_refusal(data)
        # An unanswered ask raises as itself (Probe is away), never as a refusal. A queue's guess asks too: only then
        # does the server take its attempt number.
        should_check_same_job = (
            (refusal == AttachRefusal.ASK_SERVER or is_queue_guess) and self.supports_feature(_SAME_JOB_FEATURE)
        )
        if refusal == AttachRefusal.CHOSEN or (refusal == AttachRefusal.ASK_SERVER and not should_check_same_job):
            raise build_chosen(data)
        ended_at = data.get("ended_at")
        if refusal == AttachRefusal.PAST_WINDOW:
            raise errors.ConflictError(
                f"run {data.get('slug') or run_id} ended at {ended_at}, past the "
                f"{self._describe_reopen_window(data)} attach will adopt. "
                "A run id this old in the environment is far more likely to be "
                "stale than intended: clear PROBE_RUN_ID. To deliberately continue this run, "
                f"`{continue_command}` reopens it and prints what the job needs. {_STALE_SECRET_HINT}"
            )
        if status in self._UNSTARTED_ON_ATTACH:
            # 'created' / 'pending' is not a DEAD run, so /reopen refuses it (its reopenable
            # set is the four terminal verdicts). It was never started -- the
            # honest transition is a plain status PATCH, and it needs no epoch
            # bump because no earlier attempt wrote anything to supersede.
            try:
                self.transport.request("PATCH", path_for(WriteOp.RUN_PATCH, run_id), json_body={"status": "running"})
            except errors.ConflictError:
                # The run ended between the read and this PATCH (a sweep), and a run token never sets an ended run
                # back to running (D11, 409 STATUS_NEEDS_REOPEN): decide again on the row as it is now.
                fresh = self.get_run(run_id)
                if fresh.get("status") in self._UNSTARTED_ON_ATTACH:
                    raise
                return self._reopen_for_attach(
                    fresh, session_id=session_id, is_token_alone=is_token_alone, writer=writer
                )
            return self.get_run(run_id)
        ending = describe_ending(status, ended_at)
        left_over = errors.ConflictError(
            f"run {data.get('slug') or run_id} {ending} and this job has only its token: a retry carries "
            "the PROBE_RUN_ID its launcher exported (`probe exec --job-token`); if this job is not a retry of "
            "that run, the token is left over: unset PROBE_TOKEN"
        )
        if is_token_alone and self._did_an_attempt_run(data):
            raise left_over
        try:
            receipt = self._drain_then_reopen(
                data,
                session_id or str(uuid.uuid4()),
                rewind_to_step=None,
                is_takeover=False,
                should_heartbeat=None,
                is_launcher=False,
                writer=writer,
                # An older server refuses this precondition on any completed run, the queue's guess included.
                expected_write_epoch=(
                    None if is_queue_guess and not should_check_same_job else data.get("write_epoch")
                ),
                join=JoinRequest(is_token_alone=is_token_alone, should_check_same_job=should_check_same_job),
            )
        except errors.ConflictError as exc:
            if _get_refusal_code(exc) == _TOKEN_LEFT_OVER:
                # The server saw what this row does not show: the run's own process held a lease (`probe.init()`
                # opened it and died before its first metric), so an attempt ran (D15).
                raise left_over from None
            if _get_refusal_code(exc) == _NOT_SAME_JOB:
                # Before the re-read: a run live by now is its real retry's, which this job must not write into.
                raise errors.ConflictError(
                    f"run {data.get('slug') or run_id} {ending} and was not reopened: {exc.detail.get('message')} "
                    f"To deliberately continue this run, `{continue_command}` reopens it and prints what the job "
                    f"needs. {_STALE_SECRET_HINT}",
                    detail=exc.detail,
                ) from None
            # Lost the race to a sibling rank. Whatever it did, the row is live
            # now -- re-read and use it rather than dying on a door someone else
            # already opened.
            fresh = self.get_run(run_id)
            if fresh.get("status") in self._LIVE_RUN_STATUSES:
                return fresh
            if fresh.get("status") == RunStatus.completed:
                # Its queued close was just delivered, or the server says somebody chose this completion (a
                # launcher's run, an older server).
                raise build_chosen(fresh) from None
            if fresh.get("write_epoch") != data.get("write_epoch"):
                raise errors.ConflictError(
                    f"run {data.get('slug') or run_id} was reopened by another process of this job while this one "
                    f"waited, and that attempt {describe_ending(fresh.get('status'), fresh.get('ended_at'))}: it is "
                    f"not reopened again. To deliberately continue this run, `{continue_command}`"
                ) from None
            raise
        except errors.NotFoundError:
            if is_queue_guess:
                # A server older than /reopen: the same refusal attach always gave a completed run.
                raise build_chosen(data) from None
            raise
        row = {**(receipt.get("run") or receipt), "_reopened_from": ending}  # attach_run pops it: not a row field
        if receipt.get("write_epoch") is not None:
            row = {**row, "write_epoch": receipt["write_epoch"]}
            _repin_bracket_lease(run_id, receipt["write_epoch"])
        if receipt.get("last_step") is not None:
            # Plan 2.4: the step the dead attempt reached arms the resume
            # guard (attach_run pops this; it is not a row field).
            row = {**row, "_resume_last_step": receipt["last_step"]}
        return row

    @classmethod
    def _get_attach_refusal(cls, data: dict) -> AttachRefusal | None:
        """Why a job's attach (`reopen_if_dead`) will not take this run back, or None when it will (an open run, or
        an ending nobody chose inside its window). `probe exec RUN` refuses on it before its command starts (D13)."""
        status = data.get("status")
        if status in cls._LIVE_RUN_STATUSES:
            return None
        is_queue_guess = status == RunStatus.completed and not data.get("attached_at")
        if status == RunStatus.failed and not cls._ended_by_preemption(data):
            seconds = _get_seconds_since(data.get("ended_at"))
            is_recent = seconds is None or seconds <= cls._REOPEN_MAX_AGE_SECONDS
            return AttachRefusal.ASK_SERVER if is_recent else AttachRefusal.CHOSEN
        if status not in cls._REOPENABLE_ON_ATTACH and not cls._ended_by_preemption(data) and not is_queue_guess:
            return AttachRefusal.CHOSEN
        ended_at = data.get("ended_at")
        if ended_at and cls._older_than_reopen_window(ended_at, data):
            return AttachRefusal.PAST_WINDOW
        return None

    @staticmethod
    def _did_an_attempt_run(row: dict) -> bool:
        """D15: whether an ended attempt of `row` ran, as far as the row shows: a job attached (`attached_at`), or
        the run holds what only a job writes (a metric, or a second event beside the launcher's one), which still
        shows when the first beat skipped its `attached_at` stamp on a busy row or a takeover cleared it. A row
        without counts shows none. The server decides the rest under the reopen's lock (`token_alone`): a run its
        own `probe.init()` opened holds that process's lease, though it may have died before anything above."""
        if row.get("attached_at"):
            return True
        counts = row.get("counts")
        if not isinstance(counts, dict):
            return False
        metrics, timeline_events = counts.get("metrics"), counts.get("timeline_events")
        return (isinstance(metrics, int) and metrics > 0) or (isinstance(timeline_events, int) and timeline_events > 1)

    @staticmethod
    def _ended_by_preemption(row: dict) -> bool:
        """A `failed` an SDK's SIGTERM close wrote (#2119): the run's own
        `probe_finish` says `terminated` (`preempted` from an SDK up to 0.838).
        Nobody chose it -- a scheduler (or a person's `scancel`, which SIGTERM
        cannot tell apart) stopped the job."""
        from .....run.launch.preempt import SIGTERM_REASONS

        if row.get("status") != RunStatus.failed:
            return False
        summary = row.get("summary_metrics") or row.get("summary")
        finish = summary.get("probe_finish") if isinstance(summary, dict) else None
        return isinstance(finish, dict) and finish.get("reason") in SIGTERM_REASONS

    @classmethod
    def _get_reopen_window_seconds(cls, row: dict) -> int:
        """How long after `row` ended attach and `reopen_run(wait=True)` adopt it (C4, D5): 7 days for an EMPTY
        hand-off (the server's row: no `liveness_mode`, as a run opened for a job that starts later has, no
        `attached_at`, no metrics and at most one event in `counts`: a queued job's run, so a rejoin mixes no two jobs'
        data), else 24h. The `probe exec` launcher itself writes one process event and a code snapshot to every
        hand-off, so one event and any artifacts still read as empty; a second event may be a step record a rejoin
        would overwrite. A blocking wrap, which also keeps the command's output files, has a liveness mode. A row
        missing any of these (an older server) keeps 24h."""
        counts = row.get("counts")
        is_empty = (all(key in row and row[key] is None for key in ("liveness_mode", "attached_at"))
                    and isinstance(counts, dict) and counts.get("metrics") == 0
                    and isinstance(counts.get("timeline_events"), int) and counts["timeline_events"] <= 1)
        return cls._REOPEN_UNATTACHED_MAX_AGE_SECONDS if is_empty else cls._REOPEN_MAX_AGE_SECONDS

    @classmethod
    def _describe_reopen_window(cls, row: dict) -> str:
        """The window as a refusal names it, with which of the two it is: "24h window (the run holds data)"."""
        seconds = cls._get_reopen_window_seconds(row)
        if seconds == cls._REOPEN_UNATTACHED_MAX_AGE_SECONDS:
            return f"{seconds // SECONDS_PER_DAY}-day window (nothing ever recorded into the run)"
        return f"{seconds // SECONDS_PER_HOUR}h window"

    @classmethod
    def _older_than_reopen_window(cls, ended_at: str, row: dict) -> bool:
        """True when `ended_at` is outside `row`'s adopt window. Unparseable ⇒ False:
        a timestamp we cannot read is not evidence the run is stale, and refusing
        on it would break attach against any server whose format drifts."""
        seconds = _get_seconds_since(ended_at)
        return seconds is not None and seconds > cls._get_reopen_window_seconds(row)

    def _mark_run_process(self) -> None:
        """A script opening or joining a run is that run's process from now on
        (`agent_session.mark_run_process`, R41): its writes are the run's, not
        its agent being active. A `probe` command's run is one write its agent
        made, so the CLI's client marks nothing (`probe exec` marks itself).
        Its writes go under the run's lease, never an uploader slot (D19b)."""
        slots = getattr(self, "_uploader_slots", None)
        if slots is not None:
            slots.is_enabled = False
        if getattr(self.transport, "surface", None) == Surface.SDK.value:
            agent_session.mark_run_process()
from probe.sdk.client.resources.runs.reopen.conflict import _repin_bracket_lease, _build_writer_registration  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.client.resources.runs.reopen.reopen import JoinRequest  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.client.resources.runs.reopen.status_holds import _TAKEOVER_BUDGET_SLACK_SECONDS  # noqa: E402 -- pieces need each other; the front door loads this one first
