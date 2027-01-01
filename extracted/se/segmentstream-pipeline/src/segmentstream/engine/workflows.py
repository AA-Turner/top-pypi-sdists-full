"""The engine's workflows on the Vercel Workflow SDK.

One coordinator workflow per run ticks the orchestration and waits; one attempt workflow per
step attempt executes it, as one or more legs. The ledger is the truth, attempts always report,
and the coordinator never infers an attempt's end from the clock:

- An attempt workflow runs its attempt step once per leg, each a function invocation, handing
  each leg what the last one carried (see
  :func:`~segmentstream.engine.orchestration.execute_attempt`). A step that fits one function
  is one leg, as before legs. The Workflow runtime keeps each leg's result, so nothing is
  written to the run's log per leg. An attempt whose :data:`MAX_LEGS`-th leg still continues
  fails, not retried, through ``report_legs``, which is idempotent as ``report_lost``. A leg
  that fails fails the attempt as below: a leg is never retried on its own, since its calls
  may have written what a second run of them would write again.
- A leg may end with a delay one of its calls asked for (``afterSeconds`` beside its
  continuation): the attempt workflow sleeps that long (``workflow.sleep``) before the next
  leg, and no function runs meanwhile. The wait can be woken: the workflow first creates its
  :class:`Wake` hook (once per attempt), then asks through the ``waiting`` step whether the
  attempt still waits (its run expects it and is not being cancelled), and only then sleeps,
  racing the sleep against the hook. A run's cancellation resumes the hook of each of its
  running attempts (:data:`waker`); one whose hook did not exist yet asks ``waiting`` after it
  does, so either the cancellation is read there or the resume finds the hook. Woken, or told
  not to wait, the workflow runs the next leg at once, and the leg's admission stops the
  attempt as at any leg boundary. To the coordinator a waiting attempt's workflow is running,
  which is all its backstop asks: it changes nothing about it.
- An attempt workflow whose attempt step fails, however it failed (a crash, a write to the
  ledger that did not land, a function the platform stopped), records the attempt as lost with
  a retryable failure through ``report_lost`` and then fails itself, so the run shows as failed
  in Vercel and the engine's retry policy takes over.
- After its outcome is recorded, an attempt pings its run's coordinator through the run's
  :class:`Ping` hook, so the coordinator ticks at once rather than at its next tick.
- The coordinator waits for a ping that brings news or for its tick's sleep, whichever comes
  first (see :class:`_Waker`). A tick that follows a sleep, or that comes a full tick interval
  after the last such check, asks the runtime for the status of every in-flight attempt's
  workflow and records an attempt whose workflow ended without an outcome as lost: the backstop
  for an attempt whose own report never landed. The sleep bounds how long a lost ping can delay
  the run, and it lengthens while nothing changes: it doubles after every quiet tick, one that
  went through every in-flight attempt, found each still running and changed nothing, from the
  tick interval up to :data:`~segmentstream.engine.limits.MAX_QUIET_SLEEP_SECONDS`, and returns
  to the tick interval on any news (see :func:`~segmentstream.engine.orchestration.advance`),
  so a step that runs for hours costs its coordinator a few ticks an hour. A ping still wakes
  it at once, and a run waiting for a pool seat or a retry keeps its short sleep. A tick
  launches or follows up a bounded number of attempts; one that stopped at the bound with more
  to launch (``pending``) sleeps a second, and the tick after that sleep goes on launching
  without asking about every attempt again, which waits for the full tick interval.
  In-flight attempts are followed up in rounds, each going once through them in plan order. A
  tick whose round stopped at the bound returns the step it stopped at (``cursor``), and the
  coordinator passes it to the next tick, which goes on from there until the round ends after
  the last attempt, so no attempt waits behind ones that keep needing a write. Launches go in
  passes the same way: a pass goes once through the ready steps in plan order, and a tick the
  budget stopped returns where (``launchCursor``) for the next tick to go on from, so a ready
  step whose pool has room never waits behind steps whose pools are full. A new round starts
  only once no pass is unfinished, however long the coordinator waited, so the launches get the
  budget after every round; the interval counts from the last tick that followed up
  (``reconciled``). Both cursors are a tick step's result, so replays of the coordinator agree
  on them.
- An attempt workflow runs under a run id the engine chose and claimed with the launch before
  dispatching it (see :func:`start_as`), so a dispatch that failed or was interrupted is
  followed up by asking the runtime about that id: one it has no record of, or one created but
  not started, is dispatched again, which starts nothing twice. An attempt workflow that was
  cancelled may still be executing its step, so its attempt fails for good instead of being
  retried over it.
- A failed attempt workflow does not prove its function stopped either: the queue may deliver
  the attempt step again while the first delivery runs, failing the step past its zero
  retries. The engine still retries the lost attempt; steps execute at least once and their
  outcomes are recorded once, and a superseded worker commits nothing after the newer
  attempt's commit, since each commit happens inside the step's publication lock (see
  :mod:`segmentstream.engine.orchestration`).
- A tick that fails does not end the coordinator: it waits as after its last tick and ticks
  again. After ``MAX_FAILED_TICKS`` failures in a row it gives up: it fails the run in the
  ledger with its last error and ends, failing itself only if even that write fails. It gives
  up only while the run's record still names it, so a give-up that lands after a read replaced
  it changes nothing. Pings
  replay the coordinator concurrently, and each concurrent replay may queue the pending tick
  step again (the local world's queue deduplicates by key and payload, and the payload carries
  the time), so the tick step retries, and a second delivery runs a second tick, which the
  ledger makes harmless: appends take turns and each attempt is launched once.
- Once a job run's terminal state is in the ledger, its coordinator sends the run's platform
  event, ``job_run.succeeded`` or ``job_run.failed``, to the workspace's own ontology service
  (see :mod:`segmentstream.engine.platform_events`): the ``run_event`` step reads the event once,
  and ``deliver_event`` delivers it, tried again after each of :data:`PLATFORM_EVENT_RETRIES`,
  durable sleeps, while its answer is worth another try. Reads see the outcome first, and nothing
  a delivery does changes it; a coordinator that gives up sends the failure the same way.
- The coordinator runs under a run id the engine chose and recorded with the run before
  dispatching it through the same :func:`start_as` (see :data:`starter`). Nothing polls, so a
  read of a run that has not ended follows its coordinator up by the runtime's word on that id
  (:func:`~segmentstream.engine.orchestration.reconcile_coordinator`): one never created or not
  started is dispatched again under the same id; one that completed or failed while the run
  did not end (it gave up with the ledger unreachable, or died) is replaced under a new id,
  claimed in the run's record by a compare-and-set so one reader dispatches it; one that was
  cancelled abandons the run with that reason, if the record still names it, and is not
  restarted. A read spends at most its recovery budget on this and answers with what it read
  when the budget runs out, leaving the rest to the next read.

Verified on vercel-workflow 0.12.1 against its local world: a step that fails reaches the
workflow body as an exception it can catch, and the body can run further steps; a resume sent
while the coordinator runs a step is kept as ``hook_received`` and returned by the next await of
the hook; racing a hook await against ``workflow.sleep`` replays deterministically, including a
cancelled sleep that completes during a later wait; resuming the hook of a finished run raises
``HookNotFoundError``. Whether a ping was already received when the coordinator starts to wait
depends only on events before the one that resumed it, so concurrent replays of one log agree.
Awaiting two steps at once still fails on 0.12.1 (each step is invoked twice), so the
coordinator never fans out steps inside its own body; separate attempt runs are what the queue
parallelizes anyway. The attempt step carries ``max_retries=0``: retries of attempts are the
engine's, from each asset's policy. The tick, report and ping steps are idempotent and retry
with backoff.
"""

from __future__ import annotations

import asyncio
import dataclasses
from datetime import datetime, timedelta
from typing import Any

from vercel import workflow
from vercel.workflow._internal import core, encryption, ulid
from vercel.workflow._internal import serialization as ser
from vercel.workflow._internal import world as w

from segmentstream.engine import orchestration, platform_events, runtime
from segmentstream.engine.limits import MAX_LEGS
from segmentstream.engine.runner import Carried

QUEUE_NAMESPACE = "pipeline"
#: Retries of the report and ping steps, which back off from one second up to this many.
REPORT_RETRIES = 5
MAX_REPORT_BACKOFF_SECONDS = 30
#: Retries of a tick: each duplicate delivery of the step counts as one.
TICK_RETRIES = 10
#: Failed ticks in a row after which the coordinator fails.
MAX_FAILED_TICKS = 10
#: The pauses between deliveries of a job run's platform event: six more tries, about an hour in
#: all, as backend-next delivers a deployment's.
PLATFORM_EVENT_RETRIES = tuple(timedelta(minutes=minutes) for minutes in (1, 2, 4, 8, 15, 30))

wf = workflow.Workflows(
    namespace=QUEUE_NAMESPACE,
    sandbox_policy=workflow.SandboxPolicy(
        share_sandboxes=True, passthrough_modules=frozenset({"segmentstream"})
    ),
)


@dataclasses.dataclass
class Ping(workflow.BaseHook):
    """An attempt's report to its run's coordinator: its outcome is in the log, up to ``seq``."""

    run_id: str
    step_id: str
    attempt: int
    #: ``succeeded``, ``failed`` or ``lost``.
    outcome: str
    seq: int


def ping_token(run_id: str) -> str:
    """The token of the hook a run's coordinator waits on."""
    return f"pipeline-run:{run_id}"


@dataclasses.dataclass
class Wake(workflow.BaseHook):
    """A run's cancellation, sent to an attempt waiting between two legs: its next leg starts
    now, and its admission stops the attempt."""

    run_id: str


def wake_token(run_id: str, step_id: str, attempt: int) -> str:
    """The token of the hook an attempt's workflow waits on between two legs."""
    return f"pipeline-attempt:{run_id}:{step_id}:{attempt}"


@wf.step(max_retries=TICK_RETRIES)
async def tick(
    run_id: str,
    reconcile: bool,
    cursor: str | None = None,
    launch_cursor: str | None = None,
    seen: int | None = None,
    quiet_seconds: float | None = None,
) -> dict[str, object]:
    try:
        tick_ = await orchestration.advance(
            runtime.current(),
            run_id,
            launcher=launcher,
            reconcile=reconcile,
            cursor=cursor,
            launch_cursor=launch_cursor,
            seen=seen,
            quiet_seconds=quiet_seconds,
        )
    except orchestration.RunNotFound:
        # The run's record is gone, so there is nothing left to drive.
        return orchestration.Tick("missing", True, (), 0.0).to_dict()
    except Exception as error:
        raise _backoff(error) from error
    return tick_.to_dict()


@wf.step(max_retries=0)
async def attempt(
    run_id: str,
    step_id: str,
    attempt: int,
    leg: int = 1,
    carried: dict[str, object] | None = None,
) -> dict[str, object] | None:
    """One leg of the attempt: its outcome's report, ``{"continuation": ...}``, or None."""
    report = await orchestration.execute_attempt(
        runtime.current(),
        run_id,
        step_id,
        attempt,
        leg=leg,
        carried=None if carried is None else Carried.from_dict(carried),
    )
    return None if report is None else report.to_dict()


@wf.step(max_retries=REPORT_RETRIES)
async def waiting(run_id: str, step_id: str, attempt: int) -> bool:
    """Whether the attempt still waits for the delay its last leg asked for: its run expects it
    and is not being cancelled (see :func:`~segmentstream.engine.orchestration.waits`)."""
    try:
        return await orchestration.waits(runtime.current(), run_id, step_id, attempt)
    except Exception as error:
        raise _backoff(error) from error


@wf.step(max_retries=REPORT_RETRIES)
async def report_lost(
    run_id: str, step_id: str, attempt: int, reason: str
) -> dict[str, object] | None:
    """Records the attempt as lost; a no-op when it already has an outcome."""
    try:
        report = await orchestration.report_lost(
            runtime.current(), run_id, step_id, attempt, reason
        )
    except Exception as error:
        raise _backoff(error) from error
    return None if report is None else report.to_dict()


@wf.step(max_retries=REPORT_RETRIES)
async def report_legs(
    run_id: str, step_id: str, attempt: int, legs: int
) -> dict[str, object] | None:
    """Fails the attempt for running out of legs; a no-op when it already has an outcome."""
    try:
        report = await orchestration.report_too_many_legs(
            runtime.current(), run_id, step_id, attempt, legs
        )
    except Exception as error:
        raise _backoff(error) from error
    return None if report is None else report.to_dict()


@wf.step(max_retries=REPORT_RETRIES)
async def ping(run_id: str, step_id: str, attempt: int, outcome: str, seq: int) -> bool:
    """Wakes the run's coordinator; False when it is no longer waiting, which is no failure."""
    try:
        await Ping(run_id, step_id, attempt, outcome, seq).resume(ping_token(run_id))
    except (workflow.HookNotFoundError, workflow.RunExpiredError):
        return False
    except Exception as error:
        raise _backoff(error) from error
    return True


@wf.step(max_retries=REPORT_RETRIES)
async def give_up(run_id: str, coordinator: str, reason: str) -> bool:
    """Fails the run in the ledger for its coordinator, ``coordinator`` its own workflow run id.

    False when the run had ended already, or when a read replaced this coordinator meanwhile:
    a give-up that lands late abandons nothing another coordinator drives.
    """
    try:
        rejection = await orchestration.abandon(
            runtime.current(), run_id, reason, coordinator=coordinator
        )
    except Exception as error:
        raise _backoff(error) from error
    return rejection is None


@wf.step(max_retries=REPORT_RETRIES)
async def run_event(run_id: str) -> dict[str, object] | None:
    """The platform event of the run's terminal state, read once from the ledger, so every
    delivery carries the same event; None when the run sends none (see
    :func:`~segmentstream.engine.platform_events.run_event`)."""
    try:
        record, run = await orchestration.load(runtime.current(), run_id)
    except orchestration.RunNotFound:
        return None
    except Exception as error:
        raise _backoff(error) from error
    return platform_events.run_event(record, run)


@wf.step(max_retries=0)
async def deliver_event(event: dict[str, object], final: bool) -> str:
    """Delivers the run's event once; what came of it. The last try logs an event it could not
    deliver. Retried by the coordinator, after its own sleeps, never by the queue."""
    outcome = await runtime.current().deliver_platform_event(event)
    if final and outcome == "retry":
        platform_events.undelivered(event)
    return outcome


@wf.step(max_retries=0)
async def report_outcome(event: dict[str, object], final: bool) -> str:
    """Reports the run's event to the platform once; what came of it. The last try logs an event
    it could not report. Retried by the coordinator, after its own sleeps, never by the queue."""
    outcome = await runtime.current().report_run_outcome(event)
    if final and outcome == "retry":
        platform_events.undelivered(event)
    return outcome


def _backoff(error: Exception) -> workflow.RetryableError:
    """Retries a step later, waiting twice as long after each failed try."""
    tried = workflow.get_step_metadata().attempt
    delay = min(MAX_REPORT_BACKOFF_SECONDS, 2 ** max(tried - 1, 0))
    return workflow.RetryableError(f"{type(error).__name__}: {error}", retry_after=delay)


@wf.workflow
async def pipeline_run(*, run_id: str) -> dict[str, object]:
    """Drives one run to a terminal state, ticking when an attempt reports or a sleep ends."""
    # This run's own id, which the run's record names while this coordinator drives it.
    coordinator = workflow.get_workflow_metadata().run_id
    waker = _Waker(Ping.wait(token=ping_token(run_id)))
    reconcile, checked, failed, pending = True, workflow.now(), 0, False
    # Where the last tick's round of follow-ups and its pass of launches stopped, if they did.
    cursor: str | None = None
    launch_cursor: str | None = None
    seconds, seen, interval = int(runtime.DEFAULT_TICK_SECONDS), 0, runtime.DEFAULT_TICK_SECONDS
    # The last tick's sleep while ticks stay quiet; None once one brought news.
    quiet: float | None = None
    while True:
        try:
            result = await tick(run_id, reconcile, cursor, launch_cursor, seen, quiet)
        except Exception as error:
            # A failed tick is news: the next waits no longer than the tick interval.
            failed, pending, quiet = failed + 1, False, None
            seconds = min(seconds, max(1, int(interval)))
            if failed >= MAX_FAILED_TICKS:
                # Nothing will drive the run after this, so the ledger says it failed and why.
                if await give_up(run_id, coordinator, f"{type(error).__name__}: {error}"):
                    await _announce(run_id)
                return orchestration.Tick("failed", True, (), 0.0).to_dict()
        else:
            if result["terminal"]:
                if result.get("state") in ("succeeded", "failed"):
                    await _announce(run_id)
                return result
            failed = 0
            # The interval counts from the last follow-up a tick made, not the last one asked
            # for: a tick asked to follow up while launches are unfinished launches instead.
            if result.get("reconciled") is True:
                checked = workflow.now()
            seconds = max(1, int(float(str(result["sleepSeconds"]))))
            seen = int(str(result["events"]))
            interval = float(str(result["tickSeconds"]))
            # A tick that stopped at its launch bound: its short sleep brings no news.
            pending = result.get("pending") is True
            stopped, launches_stopped = result.get("cursor"), result.get("launchCursor")
            cursor = stopped if isinstance(stopped, str) else None
            launch_cursor = launches_stopped if isinstance(launches_stopped, str) else None
            quiet = _seconds(result.get("quietSeconds"))
        try:
            pinged = await waker.wait(seconds, seen)
        except workflow.HookConflictError:
            # Another run holds the token; this one ticks on its sleeps alone.
            waker.pings, pinged = None, False
        elapsed = (workflow.now() - checked).total_seconds()
        # An unfinished round of follow-ups goes on at once; a sleep that ran out, or a full
        # interval, asks for the next one, which the tick starts only once no pass of launches
        # is unfinished (see `orchestration.advance`): elapsed time paces the follow-ups and
        # never takes the launches' budget.
        reconcile = cursor is not None or (not pinged and not pending) or elapsed >= interval


async def _announce(run_id: str) -> None:
    """Sends the platform event of the run's terminal state, already in the ledger, to the
    workspace's own ontology service and reports it to the platform (see
    :mod:`segmentstream.engine.platform_events`).

    The event is built once; a delivery or report worth another try is tried again after each
    pause of :data:`PLATFORM_EVENT_RETRIES`, durable sleeps of this coordinator, and the last
    failed try logs the event as undelivered. Never raises: the run's outcome is recorded, reads
    already see it, and nothing a delivery does changes it.
    """
    try:
        event = await run_event(run_id)
        if event is None:
            return
        reported = delivered = False
        for pause in (*PLATFORM_EVENT_RETRIES, None):
            final = pause is None
            if not reported:
                reported = await report_outcome(event, final) != "retry"
            if not delivered:
                delivered = await deliver_event(event, final) != "retry"
            if (reported and delivered) or pause is None:
                return
            await workflow.sleep(pause)
    except Exception:  # noqa: BLE001, S110 - the steps log their own failures
        pass


class _Waker:
    """The coordinator's wait: a ping that brings news, or its sleep, whichever comes first.

    A sleep a ping cut short stays armed for the next wait when it ends no later than that wait
    should, so a run whose attempts report one by one starts one sleep per tick interval rather
    than one per report: each sleep costs the workflow two events and a replay when it ends.
    """

    def __init__(self, pings: workflow.HookEvent[Ping] | None) -> None:
        self.pings = pings
        self._timer: asyncio.Future[Any] | None = None
        self._due: datetime | None = None

    async def wait(self, seconds: int, seen: int) -> bool:
        """Waits for a ping beyond log length ``seen``, or ``seconds``; True when a ping wins.

        A ping already received returns without arming a sleep, and a ping the last tick
        already acted on is consumed without ending the wait.
        """
        if self.pings is None:
            await workflow.sleep(f"{seconds}s")
            return False
        while True:
            waiter: asyncio.Future[Any] = asyncio.ensure_future(_next_ping(self.pings))
            # Lets a ping already received resolve before any sleep is armed. Whether one was
            # depends only on events before the one that resumed the body, so every replay of
            # the log decides alike.
            await asyncio.sleep(0)
            if not waiter.done():
                timer = self._arm(seconds)
                await asyncio.wait({waiter, timer}, return_when=asyncio.FIRST_COMPLETED)
            if not waiter.done():
                waiter.cancel()
                self._timer = None
                return False
            received = waiter.result()
            if isinstance(received, Ping) and received.seq > seen:
                return True

    def _arm(self, seconds: int) -> asyncio.Future[Any]:
        """The armed sleep if it ends within ``seconds``, else a new one in its place."""
        due = workflow.now() + timedelta(seconds=seconds)
        timer, armed_due = self._timer, self._due
        if timer is not None and not timer.done() and armed_due is not None and armed_due <= due:
            return timer
        if timer is not None and not timer.done():
            timer.cancel()
        self._timer = asyncio.ensure_future(workflow.sleep(f"{seconds}s"))
        self._due = due
        return self._timer


async def _next_ping(pings: workflow.HookEvent[Ping]) -> Ping:
    return await pings


def _seconds(value: object) -> float | None:
    """A number of seconds a tick reported, or None."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value)


@wf.workflow
async def pipeline_attempt(*, run_id: str, step_id: str, attempt_number: int) -> None:
    """Executes one attempt of one step, leg after leg; its outcome always reaches the ledger."""
    try:
        report = await _legs(run_id, step_id, attempt_number)
    except Exception as error:
        reason = f"{type(error).__name__}: {error}"
        report = await report_lost(run_id, step_id, attempt_number, reason)
        await _ping(run_id, step_id, attempt_number, report)
        raise
    if report is not None and "continuation" in report:
        # Its last allowed leg still asked for another: the attempt fails, not retried.
        report = await report_legs(run_id, step_id, attempt_number, MAX_LEGS)
    await _ping(run_id, step_id, attempt_number, report)


async def _legs(run_id: str, step_id: str, attempt_number: int) -> dict[str, object] | None:
    """Runs the attempt's legs, each from what the last carried, until one does not continue
    or the bound ends them; the last leg's report. A leg that asked for a delay is followed by
    the wait (see :func:`_wait`), except the bound's last, whose attempt fails anyway."""
    carried: dict[str, object] | None = None
    report: dict[str, object] | None = None
    wake: workflow.HookEvent[Wake] | None = None
    for leg in range(1, MAX_LEGS + 1):
        report = await attempt(run_id, step_id, attempt_number, leg, carried)
        continuation = None if report is None else report.get("continuation")
        if not isinstance(continuation, dict):
            return report
        carried = continuation
        after = None if report is None else _seconds(report.get("afterSeconds"))
        if after is not None and leg < MAX_LEGS:
            wake = await _wait(run_id, step_id, attempt_number, after, wake)
    return report


async def _wait(
    run_id: str,
    step_id: str,
    attempt_number: int,
    seconds: float,
    wake: workflow.HookEvent[Wake] | None,
) -> workflow.HookEvent[Wake]:
    """Waits ``seconds`` before the attempt's next leg, or until a cancellation wakes it.

    The hook is created first (on the attempt's first wait; later waits reuse it), so it exists
    by the time the ``waiting`` step reads the ledger: a cancellation recorded before that read
    ends the wait there, and one recorded after it finds the hook to resume. A ``waiting`` that
    fails for good waits anyway; the delay still ends the wait. A token another workflow holds
    leaves only the sleep. No function runs while the workflow sleeps.
    """
    if wake is None:
        wake = Wake.wait(token=wake_token(run_id, step_id, attempt_number))
    try:
        if not await waiting(run_id, step_id, attempt_number):
            return wake
    except Exception:  # noqa: BLE001 - not known to be cancelled: the delay ends the wait
        pass
    sleep: asyncio.Future[Any] = asyncio.ensure_future(workflow.sleep(timedelta(seconds=seconds)))
    woken: asyncio.Future[Any] = asyncio.ensure_future(_next_wake(wake))
    await asyncio.wait({sleep, woken}, return_when=asyncio.FIRST_COMPLETED)
    if not woken.done():
        woken.cancel()
    elif woken.exception() is not None:
        # Another run holds the token (``HookConflictError``): this wait ends with its delay.
        await sleep
    elif not sleep.done():
        sleep.cancel()
    return wake


async def _next_wake(wake: workflow.HookEvent[Wake]) -> Wake:
    return await wake


async def _ping(
    run_id: str, step_id: str, attempt_number: int, report: dict[str, object] | None
) -> None:
    """Pings the coordinator about a recorded outcome; its sleep covers a ping that fails."""
    if report is None:
        return
    try:
        await ping(run_id, step_id, attempt_number, str(report["outcome"]), int(str(report["seq"])))
    except Exception:  # noqa: BLE001 - the outcome is recorded; the coordinator's sleep ends
        return


class _AttemptWaker:
    """Wakes attempt workflows that wait between two legs, through their :class:`Wake` hooks."""

    async def wake(self, run_id: str, step_id: str, attempt: int) -> None:
        try:
            await Wake(run_id).resume(wake_token(run_id, step_id, attempt))
        except (workflow.HookNotFoundError, workflow.RunExpiredError):
            return  # It has not waited yet, so it asks first when it does; or it has ended.


class _AttemptLauncher:
    """Starts attempt workflows under run ids the engine claims with each launch."""

    def new_run_id(self) -> str:
        return f"wrun_{_new_run_ulid()}"

    async def dispatch(
        self, run_id: str, step_id: str, attempt_number: int, workflow_run_id: str
    ) -> None:
        await start_as(
            pipeline_attempt,
            workflow_run_id,
            run_id=run_id,
            step_id=step_id,
            attempt_number=attempt_number,
        )


class _CoordinatorStarter:
    """Starts coordinator workflows under run ids the engine records with each run."""

    def new_run_id(self) -> str:
        return f"wrun_{_new_run_ulid()}"

    async def dispatch(self, run_id: str, workflow_run_id: str) -> None:
        await start_as(pipeline_run, workflow_run_id, run_id=run_id)


_new_run_ulid = ulid.monotonic_factory()
launcher = _AttemptLauncher()
#: How a run's cancellation wakes its attempts that wait between two legs.
waker = _AttemptWaker()
#: How the service starts a run's coordinator, and replaces one the runtime says is gone.
starter = _CoordinatorStarter()


async def start_as(wf_: core.Workflow[..., Any], workflow_run_id: str, **kwargs: Any) -> None:
    """``workflow.start`` under a run id the caller chose; repeating it starts nothing new.

    The SDK's ``start`` (``vercel.workflow._internal.run.start`` in 0.12.1) draws the run id
    itself and has no public way to take one, so this mirrors it with the given id: the same
    ``run_created`` event and the same queue message, plus the run id as the message's
    idempotency key. A repeat finds the run created (``EntityConflictError``) and sends the
    message again, which both worlds' queues drop as a duplicate of the first. Keep it minimal
    and in step with the SDK; a local-world test starts a run through it and reads it back
    through ``workflow.get_run``, so an SDK whose ``start`` changes shape fails it loudly.
    """
    args, kwargs_ = wf_.bind_arguments((), kwargs)
    dumped_args, dumped_kwargs = wf_.codec.dump_arguments(args, kwargs_)
    world = w.get_world()
    deployment_id = await world.get_deployment_id()
    namespace = wf_._resolve_queue_namespace()
    run_key = await world.run_key(workflow_run_id, deployment_id=deployment_id)
    public_key = encryption.derive_run_public_key(run_key) if run_key is not None else None
    input_data = ser.PayloadEncoder(compression=True, encryption_key=run_key).encode(
        ser.argument_array(dumped_args, dumped_kwargs)
    )
    execution_context: dict[str, Any] = {
        "workflowCoreVersion": w.WORKFLOW_CORE_COMPAT_VERSION,
        "hookResumeInputVersion": w.HOOK_RESUME_INPUT_VERSION,
        "features": {"encryption": run_key is not None},
    }
    if namespace is not None:
        execution_context["queueNamespace"] = namespace
    created = w.RunCreatedEventData(
        deployment_id=deployment_id,
        workflow_name=wf_.workflow_id,
        input=input_data,
        execution_context=execution_context,
        encryption_public_key=public_key,
    )
    try:
        await world.events_create(workflow_run_id, created.into_event())
    except w.EntityConflictError:
        pass  # created by an earlier dispatch, whose message may never have been sent
    await world.queue(
        w.get_queue_name(wf_.workflow_id, namespace),
        w.WorkflowInvokePayload(
            run_id=workflow_run_id,
            run_input=w.RunInput(
                input=input_data,
                deployment_id=deployment_id,
                workflow_name=wf_.workflow_id,
                spec_version=w.SPEC_VERSION_CURRENT,
                execution_context=execution_context,
                encryption_public_key=public_key,
                environment=world.get_environment(),
            ),
        ),
        deployment_id=deployment_id,
        idempotency_key=workflow_run_id,
    )
