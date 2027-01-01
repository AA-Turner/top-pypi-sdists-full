"""Host-side orchestration: the operations the service routes and the workflow steps perform.

Every operation takes the run's lock, reads its snapshot and the events after it (see
:meth:`~segmentstream.engine.ledger.Ledger.run_state`), folds them with the core :class:`Run`,
applies one event with its follow-ups and appends the result with the new snapshot, so the
attempts of one run take turns instead of racing, and each turn costs the same however long the
log has grown. The ledger is the truth: every attempt's outcome is recorded there,
by the attempt itself or, when it could not, as a lost attempt, and nothing infers an attempt's
end from the clock. Each launch claims its attempt workflow's run id before the workflow is
started, so a launch that failed or was interrupted is followed up by the runtime's word on
that id, never started twice; a run claims its coordinator workflow's run id the same way, in
the run's own record, and a read of a run that has not ended follows its coordinator up by
the runtime's word alone (see :func:`reconcile_coordinator`). Nothing here imports the
Workflow SDK; the workflow module wires it in through a :class:`Launcher` and a
:class:`Starter`.

The execution contract: a step executes at least once, and its outcome is recorded exactly
once. Neither a failed nor a cancelled attempt workflow proves its function stopped (queues
deliver at least once, and cancelling a workflow leaves an executing step running), so the
engine may retry while an earlier attempt's worker still runs. That zombie is tolerated: a
step's final write commits inside the step's publication lock, after the worker checks under
it that the run still expects its attempt, so attempts of one step commit one at a time and the
newest attempt's commit is always the last, even when a commit's warehouse job outlives its
worker: every such job runs under an id recorded before submission, and a newer attempt waits
until the step's earlier recorded jobs are done (see :mod:`segmentstream.warehouse._publication`);
and the ledger refuses a superseded attempt's outcome, so no stale materialization is ever
recorded.
The one fact about a function's lifetime the engine relies on is the platform's limit
(:data:`~segmentstream.engine.runtime.FUNCTION_MAX_DURATION_SECONDS`): a pool seat outlives it,
so a seat's expiry proves its worker stopped, and only a worker that recorded its own outcome
frees its seat earlier.

Commits into one warehouse table are bounded too, by an implicit pool per table whose seats a
worker takes around its commit alone (see :func:`publication_pool`): a wide fan-out pulls and
computes in parallel and never offers the warehouse more concurrent statements on one table
than it accepts.

An attempt runs as one or more legs, each one function invocation (see :func:`execute_attempt`
and ``docs/pipeline-engine-continuation-spec.md``). A leg ends with the attempt's outcome, or
with a continuation the attempt workflow hands its next leg; the run's log sees one attempt
that started once and ended once, and nothing is written to the ledger per leg but the
attempt's seat renewals and its log tail. Every leg holds its seats by the same proof as an
attempt of one leg: a renewal is a write under the pool's lock, and no leg works on a seat it
did not renew or retake. A continuation may come with a delay a row ingestion's call asked for:
the attempt workflow waits it out before the next leg, running nothing meanwhile, and the leg
that asked renewed the attempt's seats for the delay and a full lease after it. A run's
cancellation wakes an attempt from such a wait (see :func:`cancel` and :func:`waits`).
"""

from __future__ import annotations

import asyncio
import dataclasses
import hashlib
import random
import sys
import uuid
from collections import deque
from collections.abc import AsyncIterator, Awaitable, Callable, Collection, Mapping, Sequence
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Protocol

from segmentstream.authoring._continuation import ContinuationRefused, check_after_seconds
from segmentstream.engine import budget
from segmentstream.engine.core import (
    AttemptId,
    CancelRequested,
    CheckResult,
    Emit,
    Event,
    Plan,
    PlanStep,
    Rejection,
    Run,
    RunAbandoned,
    RunCreated,
    RunFinished,
    RunState,
    Selection,
    StepCancelled,
    StepFailed,
    StepGaveUp,
    StepStarted,
    StepState,
    StepStatus,
    StepSucceeded,
    plan,
    upstream_reads,
)
from segmentstream.engine.ledger import (
    CLAIMED,
    FULL,
    AttemptState,
    CheckEvaluation,
    Claim,
    Publishing,
    RunLog,
    RunPage,
    RunRecord,
    RunSchedule,
    StepLogEntry,
    to_milliseconds,
)
from segmentstream.engine.limits import (
    FUNCTION_MAX_DURATION_SECONDS,
    LOG_TAIL_LINES,
    MAX_CONTINUATION_BYTES,
    MAX_ENGINE_STATE_BYTES,
    MAX_LOG_LINE_BYTES,
    MAX_PROGRESS_CHARS,
    READ_BUDGET_BYTES,
)
from segmentstream.engine.runner import (
    AttemptSuperseded,
    Carried,
    LegBudget,
    LegEnded,
    Publication,
    PublicationUnavailable,
    StepOutcome,
    StepRequest,
    encoded_json,
)
from segmentstream.engine.runtime import Runtime

MAX_APPEND_ATTEMPTS = 20
#: The error an attempt that ended without recording its outcome fails with, before the reason.
#: Like every error an event carries, it keeps the first ``MAX_ERROR_CHARS`` characters.
LOST_ATTEMPT = "lost attempt"
#: The error of an attempt whose workflow was cancelled, or whose run was being cancelled when
#: its next leg began; it is not retried.
CANCELLED_ATTEMPT = "attempt cancelled"
#: The error of an attempt whose last allowed leg still asked for another (see
#: :data:`~segmentstream.engine.limits.MAX_LEGS`); it is not retried.
TOO_MANY_LEGS = "too many legs"
#: The error of an attempt whose leg handed on what cannot be carried: not JSON, or over its
#: bound; it is not retried.
CONTINUATION_REFUSED = "continuation refused"
#: The error of an attempt whose later leg found its pool seat expired and the pool full; it is
#: retried under the asset's policy.
SEAT_LOST = "pool seat lost"
#: The reason a run whose coordinator gave up fails with, before the coordinator's last error.
COORDINATOR_GAVE_UP = "coordinator gave up"
#: The reason a run whose coordinator workflow was cancelled fails with; it is not restarted.
COORDINATOR_CANCELLED = "coordinator cancelled"
#: How many workflows' statuses one tick, or one read of a page of runs, asks for at a time.
STATUS_CONCURRENCY = 8
#: How many claimed attempt workflows one tick dispatches at a time, while it claims the next.
DISPATCH_CONCURRENCY = 8
#: The status of a workflow the runtime has no record of: it was never created.
MISSING = "missing"
#: Statuses of a workflow not started yet, which a repeated dispatch may move on.
UNSTARTED_WORKFLOW_STATUSES = frozenset({MISSING, "pending"})
#: Statuses of a workflow that ended, after which only the ledger can hold what it did.
ENDED_WORKFLOW_STATUSES = frozenset({"completed", "failed"})


class Launcher(Protocol):
    """Starts attempt workflows under run ids the engine chose."""

    def new_run_id(self) -> str:
        """A fresh run id for an attempt workflow, claimed with the launch before dispatch."""
        ...

    async def dispatch(self, run_id: str, step_id: str, attempt: int, workflow_run_id: str) -> None:
        """Starts the attempt's workflow as ``workflow_run_id``; a repeat starts nothing new."""
        ...


class Starter(Protocol):
    """Starts coordinator workflows under run ids the engine chose."""

    def new_run_id(self) -> str:
        """A fresh run id for a coordinator workflow, claimed with its run before dispatch."""
        ...

    async def dispatch(self, run_id: str, workflow_run_id: str) -> None:
        """Starts the run's coordinator as ``workflow_run_id``; a repeat starts nothing new."""
        ...


class Waker(Protocol):
    """Wakes an attempt whose workflow waits between two of its legs, for its run's cancellation.

    It is the cancellation's signal and nothing more general: :func:`cancel` calls it only once
    the cancellation is recorded, so the leg a wake starts is stopped at its admission.
    """

    async def wake(self, run_id: str, step_id: str, attempt: int) -> None:
        """Ends the attempt's wait now: its next leg starts at once. An attempt that has not
        waited yet is left as it is. One that has may keep the wake for its next wait, which
        then ends at once, so call this only for a run whose cancellation is recorded."""
        ...


class RunNotFound(LookupError):
    pass


class RunConflict(RuntimeError):
    """The log kept moving while an event was being applied."""


@dataclass(frozen=True)
class Tick:
    """What one coordinator tick found and did."""

    state: str
    terminal: bool
    launched: tuple[str, ...]
    sleep_seconds: float
    #: The length of the log the tick acted on; a report at or below it is already acted on.
    events: int = 0
    #: The runtime's tick interval, the longest the coordinator waits without a report.
    tick_seconds: float = 0.0
    #: Attempts the tick recorded as lost because their workflow ended without an outcome.
    lost: tuple[str, ...] = ()
    #: Attempts the tick failed because their workflow was cancelled.
    cancelled: tuple[str, ...] = ()
    #: Attempts whose workflow the tick dispatched again because it had not started.
    redispatched: tuple[str, ...] = ()
    #: The tick stopped at its launch bound with attempts still to launch or follow up; it
    #: sleeps a second, and the next tick goes on where it stopped.
    pending: bool = False
    #: Where the round of follow-ups the tick stopped for want of budget goes on: the step whose
    #: in-flight attempt it had no write left for. A round goes once through the in-flight
    #: attempts in plan order, from the plan's first step to its last; None once it ended.
    cursor: str | None = None
    #: Where the pass over the ready steps the tick stopped for want of budget goes on: the
    #: ready step it had no claim left for. A pass goes once through the ready steps in plan
    #: order, from the plan's first step to its last; None once it ended.
    launch_cursor: str | None = None
    #: The tick followed up in-flight attempts: it went on with a round, or started one, which
    #: it does only while no pass of launches is unfinished.
    reconciled: bool = False
    #: The tick was quiet: it went through a whole round, found every attempt in flight still
    #: running, and nothing changed (it launched nothing, recorded nothing, and the log is as
    #: the last tick left it). Its sleep, before a retry or a pool seat shortens it: double the
    #: last quiet tick's, from the tick interval up to the runtime's longest. None after news.
    quiet_seconds: float | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "state": self.state,
            "terminal": self.terminal,
            "launched": list(self.launched),
            "sleepSeconds": self.sleep_seconds,
            "events": self.events,
            "tickSeconds": self.tick_seconds,
            "lost": list(self.lost),
            "cancelled": list(self.cancelled),
            "redispatched": list(self.redispatched),
            "pending": self.pending,
            "cursor": self.cursor,
            "launchCursor": self.launch_cursor,
            "reconciled": self.reconciled,
            "quietSeconds": self.quiet_seconds,
        }


@dataclass(frozen=True)
class Report:
    """An attempt's outcome as its run's log recorded it."""

    #: ``succeeded``, ``failed``, or ``lost`` for an attempt that ended without recording one.
    outcome: str
    #: The length of the log once the outcome was appended.
    seq: int

    def to_dict(self) -> dict[str, object]:
        return {"outcome": self.outcome, "seq": self.seq}


@dataclass(frozen=True)
class Continued:
    """A leg that ended without the attempt's outcome: the attempt goes on in its next leg."""

    #: What the next leg starts from.
    carried: Carried
    #: How long the attempt waits before its next leg, in seconds, as one of its calls asked;
    #: None to start it at once. The attempt workflow's, never the next leg's.
    after_seconds: float | None = None

    def to_dict(self) -> dict[str, object]:
        report: dict[str, object] = {"continuation": self.carried.to_dict()}
        if self.after_seconds is not None:
            report["afterSeconds"] = self.after_seconds
        return report


async def start_run(
    runtime: Runtime,
    *,
    job: str | None,
    assets: Sequence[str] | None,
    start: date | None,
    end: date | None,
    checks: bool,
    starter: Starter,
    run_id: str | None = None,
    schedule: RunSchedule | None = None,
) -> RunRecord:
    """Plans, records and starts a run; ``starter`` starts its coordinator workflow.

    ``schedule`` is the tick a schedule starts the run for, which the run's views report as its
    trigger.

    The coordinator's run id is chosen first and recorded with the run, then the coordinator is
    dispatched under it, so a run never exists without the coordinator it expects. A dispatch
    that raises leaves the record as it is: the workflow may or may not exist, and the next read
    of the run asks the runtime which (see :func:`reconcile_coordinator`).

    A given ``run_id`` makes the start idempotent: when that run already exists it is returned
    as recorded, and nothing is planned or started again.

    Its cost is the plan's, not the warehouse's: the materialization index holds only the
    assets the planner consults, and the run, its first events and their snapshot are recorded
    in one transaction of a few statements, whatever the number of steps.
    """
    if run_id is not None:
        existing = await runtime.ledger.get_run(run_id)
        if existing is not None:
            return existing
    if job is not None:
        if job not in runtime.graph.jobs:
            raise LookupError(f"Unknown job {job!r}.")
        selected: tuple[str, ...] = runtime.graph.jobs[job].assets
    else:
        # Each asset once, in the order given: the plan is the same, and the selection every
        # read of the run carries is then at most the graph's assets.
        selected = tuple(dict.fromkeys(assets or ()))
    selection = Selection(selected, start, end, checks)
    # Only what the planner consults: the unselected upstream assets the selection reads.
    index = await runtime.ledger.materializations(upstream_reads(runtime.graph, selection))
    built = plan(runtime.graph, selection, now=runtime.clock(), index=index)
    run_id = run_id if run_id is not None else str(uuid.uuid4())
    run, events = Run.new(run_id, built)
    # Milliseconds: the precision of the list positions callers hand back.
    record = RunRecord(
        run_id,
        selection,
        to_milliseconds(runtime.clock()),
        job,
        state=run.state.value,
        workflow_run_id=starter.new_run_id(),
        steps=len(built.steps),
        schedule=schedule,
    )
    try:
        await runtime.ledger.create_run(record, events)
    except Exception:
        # A concurrent start of the same run recorded it first; that start launches it.
        existing = await runtime.ledger.get_run(run_id)
        if existing is None:
            raise
        return existing
    await _dispatch_coordinator(starter, run_id, record.workflow_run_id)
    return record


async def load(runtime: Runtime, run_id: str) -> tuple[RunRecord, Run]:
    """The run's record and state: its snapshot with the events after it folded in."""
    record = await runtime.ledger.get_run(run_id)
    if record is None:
        raise RunNotFound(run_id)
    return record, await runtime.ledger.run_state(run_id)


async def record(runtime: Runtime, run_id: str, event: Event) -> Rejection | None:
    """Applies ``event`` and its follow-ups to the run's log; returns a rejection if refused."""
    rejection, _ = await _record(runtime, run_id, event)
    return rejection


async def _record(
    runtime: Runtime,
    run_id: str,
    event: Event,
    *,
    launched_as: str | None = None,
    driven_by: str | None = None,
) -> tuple[Rejection | None, int]:
    """:func:`record`, with the length of the log after the append, or as read when refused.

    The read and the append happen under the run's lock, so a writer appends after the last one
    instead of losing a race to it; the sequence check and the retries remain as a defence
    against a writer that does not take the lock. With ``launched_as``, a step failure is
    recorded only while the attempt's launch still records that workflow; with ``driven_by``,
    the event is recorded only while the run's record names that coordinator, read under the
    same lock and in the same transaction as the append.
    """
    for _ in range(MAX_APPEND_ATTEMPTS):
        async with runtime.ledger.exclusive(run_id) as log:
            if await _relaunched(log, event, launched_as):
                return Rejection("stale_launch", "The attempt launches another workflow now."), 0
            if driven_by is not None and await log.coordinator() != driven_by:
                return Rejection("stale_coordinator", "Another coordinator drives the run now."), 0
            appended = await _append(log, await log.run_state(), [event])
            if appended is not None:
                return appended
    raise RunConflict(run_id)


async def _wake(runtime: Runtime, run_id: str, now: datetime) -> None:
    """Marks every retry due at ``now`` ready, in one append, judged under the run's lock."""
    for _ in range(MAX_APPEND_ATTEMPTS):
        async with runtime.ledger.exclusive(run_id) as log:
            run = await log.run_state()
            due = run.due(now)
            if not due or await _append(log, run, due) is not None:
                return
    raise RunConflict(run_id)


async def _append(
    log: RunLog, run: Run, events: Sequence[Event]
) -> tuple[Rejection | None, int] | None:
    """Applies ``events`` to ``run``, the log's state, and appends them with the new snapshot.

    The rejection and the log's length when one is refused, nothing appended; the log's length
    after the append; None when the log moved on and the caller should read it again.
    """
    seq = run.seq
    accepted, rejection, unstarted = _apply(run, events)
    if rejection is not None:
        return rejection, seq
    if await log.append(
        seq,
        accepted,
        materialized=_materialized(run.plan, accepted),
        attempts=_attempts(run, accepted, unstarted),
        checked=_checked(run.plan, accepted),
        state=run.state.value if run.state.terminal else None,
        snapshot=run,
    ):
        return None, run.seq
    return None


def _apply(
    run: Run, events: Sequence[Event]
) -> tuple[list[Event], Rejection | None, set[AttemptId]]:
    """Applies each of ``events`` with its follow-ups to ``run``, in order: the events accepted,
    or the first rejection, and the attempts the events failed before they started."""
    accepted: list[Event] = []
    unstarted: set[AttemptId] = set()
    for event in events:
        queue: deque[Event] = deque([event])
        while queue:
            current = queue.popleft()
            if isinstance(current, StepFailed) and _never_started(run, current.attempt):
                unstarted.add(current.attempt)
            for command in run.apply(current):
                if isinstance(command, Emit):
                    queue.append(command.event)
                elif hasattr(command, "rejection"):
                    return accepted, command.rejection, unstarted
            accepted.append(current)
    return accepted, None, unstarted


async def _relaunched(log: RunLog, event: Event, launched_as: str | None) -> bool:
    """Whether the failed attempt's launch records a workflow other than ``launched_as`` now."""
    if launched_as is None or not isinstance(event, StepFailed):
        return False
    return await log.launch_of(event.attempt.step, event.attempt.attempt) != launched_as


def _materialized(plan_: Plan, events: Sequence[Event]) -> list[tuple[str, str, str]]:
    rows: list[tuple[str, str, str]] = []
    for event in events:
        if isinstance(event, StepSucceeded):
            step = plan_.step(event.attempt.step)
            if step is not None and step.check is None:
                rows.extend((step.asset, key, step.id) for key in (step.keys or ("",)))
    return rows


def _checked(plan_: Plan, events: Sequence[Event]) -> list[CheckEvaluation]:
    """The results of the check steps ``events`` record as succeeded, each for the partitions
    its step covers. A check step's success without one (from a runner that reports none)
    records nothing."""
    evaluations: list[CheckEvaluation] = []
    for event in events:
        if isinstance(event, StepSucceeded) and event.check is not None:
            step = plan_.step(event.attempt.step)
            if step is not None and step.check is not None:
                evaluations.append(
                    CheckEvaluation(
                        step.asset,
                        step.check,
                        step.keys or ("",),
                        step.id,
                        event.attempt.attempt,
                        event.check,
                        event.at,
                    )
                )
    return evaluations


def _never_started(run: Run, attempt: AttemptId) -> bool:
    status = run.steps.get(attempt.step)
    return (
        status is not None and status.state == StepState.READY and status.attempt == attempt.attempt
    )


def _attempts(
    run: Run,
    events: Sequence[Event],
    unstarted: Collection[AttemptId] = (),
) -> list[AttemptState]:
    """The step attempts whose state ``events`` changed, as ``run`` holds them after the events.

    A started attempt is ``running``; a failed one ``retrying`` when the run scheduled its next
    attempt, else ``failed``, and one in ``unstarted`` failed before it started; a succeeded
    one ``succeeded``; one a run gave up while it ran, ``failed``. A step cancelled after a
    failed attempt is left ``failed``: its next attempt never started. So is an attempt its
    run's cancellation stopped between two legs, whose failure cancels its step. Check steps
    are left out.
    """
    changes: list[AttemptState] = []
    stopped: set[str] = set()
    for event in events:
        started = True
        match event:
            case StepStarted(attempt, at):
                step_id, number, state = attempt.step, attempt.attempt, "running"
            case StepSucceeded(attempt, _, at):
                step_id, number, state = attempt.step, attempt.attempt, "succeeded"
            case StepFailed(attempt, _, _, at, cancelled):
                status = run.steps.get(attempt.step)
                retrying = status is not None and status.attempt > attempt.attempt
                step_id, number = attempt.step, attempt.attempt
                state = "retrying" if retrying else "failed"
                started = attempt not in unstarted
                if cancelled:
                    # Its step's cancellation follows; this attempt is the one it ends.
                    stopped.add(step_id)
            case StepGaveUp(attempt, at):
                step_id, number, state = attempt.step, attempt.attempt, "failed"
            case StepCancelled(step_id, at):
                status = run.steps.get(step_id)
                if status is None or status.failures == 0 or step_id in stopped:
                    continue
                number, state = status.attempt - 1, "failed"
            case _:
                continue
        step = run.plan.step(step_id)
        if step is not None and step.check is None:
            changes.append(
                AttemptState(step.asset, step.keys or ("",), step_id, number, state, at, started)
            )
    return changes


async def advance(
    runtime: Runtime,
    run_id: str,
    *,
    launcher: Launcher,
    reconcile: bool = True,
    cursor: str | None = None,
    launch_cursor: str | None = None,
    seen: int | None = None,
    quiet_seconds: float | None = None,
) -> Tick:
    """One coordinator tick: wake due retries, launch ready steps once, say how long to sleep.

    With ``reconcile``, the tick first follows up every in-flight attempt with the runtime's
    word on its workflow (see :func:`_reconcile`), going on with the round the last tick
    stopped at ``cursor``, or starting a new one; its launches likewise go on with the pass over
    the ready steps the last tick stopped at ``launch_cursor`` (see :func:`_launch_ready`). A
    new round starts only while no pass is unfinished, so a round's last tick leaves the
    launches what budget it has left, and when that is too little to end their pass, the ticks
    after it give the pass the whole budget until it ends: the launches get the budget after
    every round, however often the coordinator asks for one. A tick launches, dispatches again
    or records the end of at most the runtime's ``launches_per_tick`` attempts, each a ledger
    write (see :data:`~segmentstream.engine.limits.LAUNCHES_PER_TICK`); one that stops at that
    bound with more to do says so (``pending``, with the cursor of what it stopped) and sleeps a
    second, so the next tick goes on at once and no tick runs into the function's limit however
    wide the run is. Every retry due is woken in one append.

    ``seen`` is the log's length the last tick acted on, and ``quiet_seconds`` the last tick's
    quiet sleep, if it was quiet: a tick that goes through a whole round, finds every attempt in
    flight still running and changes nothing, on a log that has not grown since, sleeps twice
    that, from the tick interval up to the runtime's longest quiet sleep (see
    :attr:`Tick.quiet_seconds`). A retry due sooner, a pool seat waited for or a bound reached
    still shortens it, and any news gives the next tick the tick interval again. Whether a tick
    is quiet is read from the ledger and the runtime's word, never from the time.
    """
    _, run = await load(runtime, run_id)
    budget = _Budget(runtime.launches_per_tick)
    found = _Reconciled()
    launches: Mapping[tuple[str, int], str | None] = {}
    if not run.state.terminal:
        launches = await runtime.ledger.launches(run_id)
    # An unfinished round goes on; a new one waits for the pass of launches to end.
    unfinished = cursor is not None or launch_cursor is None
    follow_up = reconcile and not run.state.terminal and unfinished
    if follow_up:
        found = await _reconcile(runtime, run, launcher, launches, budget, cursor)
        if found.lost or found.cancelled:
            _, run = await load(runtime, run_id)
    now = runtime.clock()
    if run.due(now):
        await _wake(runtime, run_id, now)
    _, run = await load(runtime, run_id)
    launched, waiting, stopped = await _launch_ready(
        runtime, run, launcher, launches, budget, launch_cursor
    )
    waiting = waiting or found.waiting
    quiet = _quiet_sleep(
        runtime,
        quiet_seconds,
        follow_up and cursor is None and found.unchanged and not launched and not waiting,
        not budget.exhausted and seen is not None and run.seq == seen,
    )
    sleep = _sleep(runtime, run, now, quiet, waiting=waiting, exhausted=budget.exhausted)
    return Tick(
        run.state.value,
        run.state.terminal,
        tuple(launched),
        sleep,
        run.seq,
        runtime.tick_seconds,
        found.lost,
        found.cancelled,
        found.redispatched,
        budget.exhausted,
        None if run.state.terminal else found.cursor if follow_up else cursor,
        None if run.state.terminal else stopped,
        follow_up,
        quiet,
    )


def _quiet_sleep(
    runtime: Runtime, last: float | None, round_unchanged: bool, log_unchanged: bool
) -> float | None:
    """A quiet tick's sleep: twice the last quiet tick's, from the tick interval up to the
    runtime's longest; None when the tick brought news."""
    if not (round_unchanged and log_unchanged):
        return None
    interval = runtime.tick_seconds
    return max(interval, min(runtime.max_quiet_sleep_seconds, max(interval, last or 0.0) * 2))


def _sleep(
    runtime: Runtime,
    run: Run,
    now: datetime,
    quiet: float | None,
    *,
    waiting: bool,
    exhausted: bool,
) -> float:
    """How long the coordinator sleeps after a tick: the tick interval, or a quiet tick's longer
    sleep, cut short by the run's earliest retry, a pool seat waited for, or the tick's bound."""
    sleep = runtime.tick_seconds if quiet is None else quiet
    wakeup = run.next_wakeup()
    if wakeup is not None:
        sleep = max(1.0, min(sleep, (wakeup - now).total_seconds()))
    if waiting:
        sleep = min(sleep, max(1.0, runtime.tick_seconds / 3))
    if exhausted:
        sleep = 1.0
    return sleep


class _Budget:
    """How many more attempts a tick may launch or follow up, each with a ledger write."""

    def __init__(self, limit: int) -> None:
        self.left = limit
        #: Something was left for the next tick because the budget ran out.
        self.exhausted = False

    def take(self) -> bool:
        if self.left <= 0:
            self.exhausted = True
            return False
        self.left -= 1
        return True


async def _launch_ready(
    runtime: Runtime,
    run: Run,
    launcher: Launcher,
    launches: Mapping[tuple[str, int], str | None],
    budget: _Budget,
    cursor: str | None = None,
) -> tuple[list[str], bool, str | None]:
    """Launches ready steps once, within ``budget``; returns them, whether one waits for a pool
    seat, and the step the pass stopped at for want of budget, if it did.

    The launch, its workflow's run id and its pool seat are claimed in one ledger write, under
    the pool's and the run's locks, before the workflow is dispatched; a claim from a snapshot
    the run has since moved past records nothing, and an attempt launched already never takes a
    seat. Claims are made one at a time, and the claimed workflows are dispatched a few at once
    meanwhile. A dispatch that fails leaves the claim as it is: the workflow may or may not
    exist, and the next reconciling tick asks the runtime which. An attempt ``launches`` holds
    already is left to that follow-up and costs nothing here, and once a pool is full no other
    step of it is claimed this tick: it waits for a seat, as the first did.

    The launches go in passes. A pass starts at the plan's first step and goes once through the
    ready steps in plan order, ending after the last; at the first step the budget has no claim
    left for, it stops and returns that step, and the next tick goes on from there (the first
    ready step at or after ``cursor``). Every claim takes one of the budget's writes, a pool's
    refusal too, and each pass asks a full pool once, so a pass ends within a bounded number of
    ticks, and a ready step whose pool has room is launched by the first pass that reaches it,
    however many steps ahead of it wait in full pools. A step the pass went by, ready since,
    waits for the next pass.
    """
    waiting = False
    stopped: str | None = None
    full: set[str] = set()
    limit = asyncio.Semaphore(DISPATCH_CONCURRENCY)
    dispatches: list[asyncio.Task[str | None]] = []

    async def dispatch(step_id: str, attempt: int, workflow_run_id: str) -> str | None:
        async with limit:
            try:
                await launcher.dispatch(run.id, step_id, attempt, workflow_run_id)
            except Exception as error:  # noqa: BLE001 - a reconciling tick follows the claim up
                _warn(run.id, f"dispatch of attempt workflow {workflow_run_id} failed", error)
                return None
        return step_id

    try:
        for step_id in run.ready():
            attempt = run.steps[step_id].attempt
            if (step_id, attempt) in launches:
                continue
            pool, _ = _seated_pool(runtime, run, step_id)
            # A step the pass went by waits for the next pass (a plan's steps are sorted by id,
            # so comparing ids compares places in plan order); one of a full pool, for a seat.
            if step_id < (cursor or "") or (pool is not None and pool in full):
                waiting = True
                continue
            if not budget.take():
                stopped = step_id
                break
            claim = await _claim(runtime, run, step_id, attempt, launcher.new_run_id())
            if claim.outcome == FULL:
                waiting = True
                if pool is not None:
                    full.add(pool)
                continue
            if claim.claimed and claim.workflow_run_id is not None:
                task = asyncio.ensure_future(dispatch(step_id, attempt, claim.workflow_run_id))
                dispatches.append(task)
    finally:
        # Every claimed workflow is dispatched, or left to the follow-up, before the tick ends.
        dispatched = await asyncio.gather(*dispatches)
    return [step_id for step_id in dispatched if step_id is not None], waiting, stopped


def _seated_pool(runtime: Runtime, run: Run, step_id: str) -> tuple[str | None, int | None]:
    """The pool whose seat the step's attempts take, with its limit; none without a limit."""
    step = run.plan.step(step_id)
    pool = step.pool if step is not None else None
    limit = runtime.graph.pool_limits.get(pool) if pool is not None else None
    return (pool, limit) if limit is not None else (None, None)


async def _claim(
    runtime: Runtime,
    run: Run,
    step_id: str,
    attempt: int,
    workflow_run_id: str,
    *,
    replacing: str | None = None,
) -> Claim:
    """Claims the attempt's launch and its pool seat as of ``run``'s snapshot of the log.

    ``replacing`` is the workflow the caller saw on the launch, swapped for ``workflow_run_id``
    only if the launch still records it.
    """
    pool, limit = _seated_pool(runtime, run, step_id)
    return await runtime.ledger.claim_launch(
        run.id,
        step_id,
        attempt,
        workflow_run_id,
        as_of=run.seq,
        at=runtime.clock(),
        pool=pool,
        limit=limit,
        ttl_seconds=runtime.lease_seconds,
        replacing=replacing,
    )


@dataclass(frozen=True)
class _Reconciled:
    lost: tuple[str, ...] = ()
    cancelled: tuple[str, ...] = ()
    redispatched: tuple[str, ...] = ()
    #: A dispatch again waits for a pool seat.
    waiting: bool = False
    #: The step the round stopped at for want of budget; None when the round ended.
    cursor: str | None = None
    #: The round ended, every in-flight attempt it asked about was running, and it acted on
    #: none: what a quiet tick needs from its follow-up.
    unchanged: bool = False


async def _reconcile(
    runtime: Runtime,
    run: Run,
    launcher: Launcher,
    launches: Mapping[tuple[str, int], str | None],
    budget: _Budget,
    cursor: str | None = None,
) -> _Reconciled:
    """Follows up every in-flight attempt with the runtime's word on its workflow.

    In flight is ready with a launch, or running; one status request per such attempt whose
    workflow is known (a launch recorded before workflows were claimed is skipped). While its
    attempt is ready, a workflow the runtime has no record of, or one created but not started,
    is dispatched again under the same run id, which starts nothing twice; one that completed
    without starting the attempt (its worker found no seat) is dispatched again under a new
    one. Either goes through the launch claim first, which renews or retakes the attempt's
    seat, and waits for a later tick when the pool is full. A workflow that is running may yet
    report. One that failed, or completed without an outcome in the ledger, is a lost attempt,
    retried under its policy. One that was cancelled may still be executing its step, so its
    attempt fails for good. A workflow that cannot be asked about is left alone. Only the
    runtime's status is consulted, never the time.

    The attempts are followed up in rounds. A round starts at the plan's first step and goes
    once through the in-flight attempts in plan order, ending after the last, so it considers
    each attempt at most once. Each action takes one of ``budget``'s writes; at the first attempt
    the budget has no write left for, the round stops and returns that attempt's step as the
    cursor, and the next tick goes on from there (the first attempt in flight at or after it).
    A round therefore ends within a bounded number of ticks, however many of its attempts need a
    write (a workflow still pending is dispatched again once a round), and the tick that ends it
    leaves what budget remains to the launches. Statuses are asked a few at a time as the round
    reaches them, so a round the budget stops asks about little more than it acts on.
    """
    candidates = [
        (step_id, status.attempt, status.state, workflow_run_id)
        for step_id, status in run.steps.items()
        if status.state in (StepState.READY, StepState.RUNNING)
        and (workflow_run_id := launches.get((step_id, status.attempt))) is not None
    ]
    # A plan's steps are sorted by id, so comparing ids is comparing places in plan order.
    turn = [in_flight for in_flight in candidates if in_flight[0] >= (cursor or "")]
    found: dict[str, list[str]] = {"lost": [], "cancelled": [], "redispatched": [], "waiting": []}
    stopped: str | None = None
    running = True
    for start in range(0, len(turn), STATUS_CONCURRENCY):
        batch = turn[start : start + STATUS_CONCURRENCY]
        statuses = await asyncio.gather(*(_status_of(runtime, run.id, c) for *_, c in batch))
        running = running and all(status == "running" for status in statuses)
        for in_flight, status in zip(batch, statuses, strict=True):
            outcome = await _follow_up(runtime, run, launcher, in_flight, status, budget)
            if budget.exhausted:
                stopped = in_flight[0]
                break
            if outcome is not None:
                found[outcome].append(in_flight[0])
        if stopped is not None:
            break
    return _Reconciled(
        tuple(found["lost"]),
        tuple(found["cancelled"]),
        tuple(found["redispatched"]),
        bool(found["waiting"]),
        stopped,
        running and stopped is None and not any(found.values()),
    )


async def _status_of(runtime: Runtime, run_id: str, workflow_run_id: str) -> str | None:
    """The runtime's word on an attempt workflow; None when it cannot say."""
    try:
        return await runtime.workflow_status(workflow_run_id)
    except Exception as error:  # noqa: BLE001 - an unknown status reconciles nothing
        _warn(run_id, f"status of attempt workflow {workflow_run_id} unavailable", error)
        return None


async def _follow_up(
    runtime: Runtime,
    run: Run,
    launcher: Launcher,
    in_flight: tuple[str, int, StepState, str],
    status: str | None,
    budget: _Budget,
) -> str | None:
    """Acts on one in-flight attempt's workflow status; says what it did, if anything.

    Every action is on ``child``, the workflow the tick read off the launch, and happens only
    while the launch still records it: another tick may have dispatched the attempt again. An
    action the budget has no write left for is left to the next tick.
    """
    step_id, attempt, state, child = in_flight
    if state == StepState.READY and status in UNSTARTED_WORKFLOW_STATUSES | {"completed"}:
        # Not started: dispatch it again, under a new id if its workflow ended without it.
        if not budget.take():
            return None
        return await _relaunch(runtime, run, launcher, (step_id, attempt, child), status)
    if status in ENDED_WORKFLOW_STATUSES:
        if not budget.take():
            return None
        reason = f"attempt workflow {child} is {status} without an outcome"
        lost = await report_lost(runtime, run.id, step_id, attempt, reason, workflow_run_id=child)
        return None if lost is None else "lost"
    if status == "cancelled":
        if not budget.take():
            return None
        cancelled = await report_cancelled(runtime, run.id, step_id, attempt, child)
        return None if cancelled is None else "cancelled"
    return None


async def _relaunch(
    runtime: Runtime,
    run: Run,
    launcher: Launcher,
    launched: tuple[str, int, str],
    status: str | None,
) -> str | None:
    """Dispatches a launched attempt again once its seat is renewed or retaken.

    Under its own id while its workflow was never created or has not started, under a new one
    when the workflow completed without starting it; either way only if the launch still
    records the workflow the tick saw, so two ticks never both dispatch it.
    """
    step_id, attempt, observed = launched
    workflow_run_id = launcher.new_run_id() if status == "completed" else observed
    claim = await _claim(runtime, run, step_id, attempt, workflow_run_id, replacing=observed)
    if claim.outcome == FULL:
        return "waiting"
    if claim.outcome != CLAIMED:
        return None
    try:
        await launcher.dispatch(run.id, step_id, attempt, workflow_run_id)
    except Exception as error:  # noqa: BLE001 - the next reconciling tick tries again
        _warn(run.id, f"dispatch of attempt workflow {workflow_run_id} failed", error)
        return None
    return "redispatched"


def _warn(run_id: str, what: str, error: BaseException | None = None) -> None:
    cause = "" if error is None else f": {type(error).__name__}: {error}"
    print(f"segmentstream engine: run {run_id}: {what}{cause}", file=sys.stderr)


async def _dispatch_coordinator(starter: Starter, run_id: str, workflow_run_id: str | None) -> bool:
    """Dispatches the run's coordinator; a dispatch that raises is left to the next read."""
    if workflow_run_id is None:
        return False
    try:
        await starter.dispatch(run_id, workflow_run_id)
    except Exception as error:  # noqa: BLE001 - the next read of the run follows it up
        _warn(run_id, f"dispatch of coordinator workflow {workflow_run_id} failed", error)
        return False
    return True


async def reconcile_coordinator(
    runtime: Runtime, record: RunRecord, starter: Starter
) -> str | None:
    """Follows up the coordinator of a run that has not ended, by the runtime's word alone.

    Nothing polls, so a read is what finds a run that lost its driver. A run whose record has
    no coordinator (it was recorded before coordinators were claimed with their runs) claims
    one and dispatches it. A coordinator the runtime has no record of, or one created but not
    started, is dispatched again under its own id, which starts nothing twice. One that
    completed or failed while the run did not end is gone (it gave up with the ledger
    unreachable, or died), so a new id replaces it in the run's record through a
    compare-and-set and only the caller whose swap landed dispatches it; its first tick
    follows up the run's in-flight attempts. One that was cancelled was stopped by hand (in the
    Vercel dashboard, say): the run is abandoned with that reason, as when a coordinator gives
    up, and not restarted, but only while the run's record still names it (see
    :func:`abandon`). One that runs is left alone. A run that ended is never asked about, and
    nothing here infers anything from the time. A read bounds all of this by its budget (see
    :func:`reconcile_coordinators`).

    Says what it did: ``redispatched``, ``replaced``, ``abandoned``, or None. It never raises:
    a status the runtime cannot give, or a write that fails, is warned about and left for the
    next read.
    """
    if is_terminal(record.state):
        return None
    observed = record.workflow_run_id
    try:
        if observed is None:
            return await _replace_coordinator(runtime, record.id, None, starter)
        status = await runtime.workflow_status(observed)
        if status in UNSTARTED_WORKFLOW_STATUSES:
            dispatched = await _dispatch_coordinator(starter, record.id, observed)
            return "redispatched" if dispatched else None
        if status in ENDED_WORKFLOW_STATUSES:
            return await _replace_coordinator(runtime, record.id, observed, starter)
        if status == "cancelled":
            reason = f"coordinator workflow {observed} was cancelled"
            rejection = await abandon(
                runtime, record.id, reason, coordinator=observed, cause=COORDINATOR_CANCELLED
            )
            return "abandoned" if rejection is None else None
    except Exception as error:  # noqa: BLE001 - a read never fails because of this
        _warn(record.id, f"coordinator workflow {observed} not followed up", error)
    return None


async def _replace_coordinator(
    runtime: Runtime, run_id: str, observed: str | None, starter: Starter
) -> str | None:
    """Swaps ``observed`` for a new coordinator and dispatches it, if this caller's swap landed.

    A dispatch that fails after the swap is followed up by the next read, which finds the new
    id missing and dispatches it again.
    """
    workflow_run_id = starter.new_run_id()
    if not await runtime.ledger.replace_coordinator(run_id, observed, workflow_run_id):
        return None
    await _dispatch_coordinator(starter, run_id, workflow_run_id)
    return "replaced"


#: What :func:`reconcile_coordinator` did when it changed the run's record.
_RECORD_CHANGED = frozenset({"replaced", "abandoned"})


async def reconcile_coordinators(
    runtime: Runtime, records: Sequence[RunRecord], starter: Starter
) -> list[RunRecord]:
    """:func:`reconcile_coordinator` for the runs a read returns that have not ended, a few at
    once, within the runtime's recovery budget (see :func:`_within_budget`).

    Returns the records in their order, each read again, within the budget, when its follow-up
    changed it; when the budget runs out first, the records as they were read.
    """
    return await _within_budget(
        runtime,
        records,
        lambda: _follow_up_all(runtime, records, starter),
        list(records),
    )


async def followed_up_run_view(
    runtime: Runtime, run_id: str, starter: Starter
) -> dict[str, object]:
    """The view of one run for a read that first follows up its coordinator.

    Everything the view is built from (the run's record and its log) is read before the
    follow-up. When the follow-up changed the run, it is read again within the same budget, so
    the view shows what the follow-up did; when the budget runs out first, or the second read
    fails, the view is built from the first read. Nothing after the follow-up touches the
    ledger outside the budget, so a read stays as fast as the budget allows.
    """
    first = await _with_timeline(runtime, run_id)
    record_ = first[0]

    async def follow_up_and_read_again() -> tuple[RunRecord, Run, _Timeline]:
        if await reconcile_coordinator(runtime, record_, starter) not in _RECORD_CHANGED:
            return first
        try:
            return await _with_timeline(runtime, run_id)
        except Exception as error:  # noqa: BLE001 - the read shows the run as it first read it
            _warn(run_id, "run not read again after its coordinator was followed up", error)
            return first

    return _run_view_of(
        *await _within_budget(runtime, [record_], follow_up_and_read_again, first), checks=True
    )


async def _within_budget[T](
    runtime: Runtime,
    records: Sequence[RunRecord],
    work: Callable[[], Awaitable[T]],
    as_read: T,
) -> T:
    """Runs a read's follow-up of ``records`` within the runtime's recovery budget.

    The budget covers the whole of ``work``: status requests, dispatches, the ledger writes
    they need and the reads that show their result. When it runs out first, ``work`` is
    cancelled and ``as_read``, what the read had read before, is returned. What the follow-up
    did not finish waits for the next read, which finds each run as the cancelled follow-up left
    it (every step of it is idempotent or a compare-and-set), and running out of time says
    nothing about any coordinator. Nothing goes on after this returns: the function serving
    the read may be frozen once it answers. A read of runs that have all ended does no work.
    """
    open_runs = [record_.id for record_ in records if not is_terminal(record_.state)]
    if not open_runs:
        return as_read
    budget = runtime.recovery_budget_seconds
    try:
        return await asyncio.wait_for(work(), budget)
    except TimeoutError:
        _warn(
            ", ".join(open_runs),
            f"coordinator follow-up left to the next read: its {budget:g} s budget ran out",
        )
        return as_read


async def _follow_up_all(
    runtime: Runtime, records: Sequence[RunRecord], starter: Starter
) -> list[RunRecord]:
    limit = asyncio.Semaphore(STATUS_CONCURRENCY)

    async def follow_up(record_: RunRecord) -> RunRecord:
        if is_terminal(record_.state):
            return record_
        async with limit:
            if await reconcile_coordinator(runtime, record_, starter) not in _RECORD_CHANGED:
                return record_
            try:
                return await runtime.ledger.get_run(record_.id) or record_
            except Exception as error:  # noqa: BLE001 - the page shows the record it read
                _warn(
                    record_.id, "record not read again after its coordinator was followed up", error
                )
                return record_

    return list(await asyncio.gather(*(follow_up(record_) for record_ in records)))


async def report_lost(
    runtime: Runtime,
    run_id: str,
    step_id: str,
    attempt: int,
    reason: str,
    *,
    workflow_run_id: str | None = None,
) -> Report | None:
    """Records that an attempt ended without recording its outcome: a retryable failure.

    Its attempt workflow calls it when the attempt step failed, however it failed, and a
    coordinator tick when the runtime says the attempt's workflow ended without an outcome. The
    run's retry policy then takes over as for any failure. Idempotent: an attempt that already
    has an outcome, or that the run superseded, is left alone, and None is returned. The
    attempt's pool seat stays held until it expires: a lost attempt's worker may still run.
    With ``workflow_run_id``, the loss is recorded only while the attempt's launch still
    records that workflow.
    """
    error = f"{LOST_ATTEMPT}: {reason}"
    rejection, seq = await _record(
        runtime,
        run_id,
        StepFailed(AttemptId(step_id, attempt), error, True, runtime.clock()),
        launched_as=workflow_run_id,
    )
    return None if rejection is not None else Report("lost", seq)


async def report_cancelled(
    runtime: Runtime, run_id: str, step_id: str, attempt: int, workflow_run_id: str
) -> Report | None:
    """Fails an attempt whose workflow was cancelled, for good.

    Cancelling a workflow does not stop a step it is executing, so the attempt may still be
    writing: it is not retried, and its pool seat stays held until it expires. Idempotent as
    :func:`report_lost`.
    """
    error = f"{CANCELLED_ATTEMPT}: attempt workflow {workflow_run_id} was cancelled"
    rejection, seq = await _record(
        runtime,
        run_id,
        StepFailed(AttemptId(step_id, attempt), error, False, runtime.clock()),
        launched_as=workflow_run_id,
    )
    return None if rejection is not None else Report("cancelled", seq)


async def report_too_many_legs(
    runtime: Runtime, run_id: str, step_id: str, attempt: int, legs: int
) -> Report | None:
    """Fails, for good, an attempt whose last allowed leg still asked for another.

    Its attempt workflow calls it after ``legs`` legs, the bound
    (:data:`~segmentstream.engine.limits.MAX_LEGS`): a function that never stops continuing
    ends here, and the error says how many legs it ran. Idempotent as :func:`report_lost`.
    Its seats wait for their leases: its last leg may have left a job running.
    """
    error = (
        f"{TOO_MANY_LEGS}: the attempt ran {legs:,} legs, the most an attempt runs, and its last "
        "still asked for another"
    )
    rejection, seq = await _record(
        runtime,
        run_id,
        StepFailed(AttemptId(step_id, attempt), error, False, runtime.clock()),
    )
    return None if rejection is not None else Report("failed", seq)


async def abandon(
    runtime: Runtime,
    run_id: str,
    reason: str,
    *,
    coordinator: str,
    cause: str = COORDINATOR_GAVE_UP,
) -> Rejection | None:
    """Fails a run nothing drives any more: its coordinator gave up after ``reason``, or, with
    :data:`COORDINATOR_CANCELLED` as ``cause``, its coordinator workflow was cancelled.

    Fenced by ``coordinator``, the workflow run id of the coordinator that is gone: the run is
    abandoned only while its record still names that coordinator, compared under the run's lock
    in the same transaction as the append. A coordinator a read replaced (its give-up landing
    late, from a delivery that outlived its failed workflow) abandons nothing, and neither does
    a read whose observation of a cancelled coordinator is stale. Running steps fail and the
    rest are cancelled. The run's pool seats stay held until they expire, since its workers may
    still run. A run that already ended is refused, and nothing changes.
    """
    error = f"{cause}: {reason}"
    rejection, _ = await _record(
        runtime, run_id, RunAbandoned(error, runtime.clock()), driven_by=coordinator
    )
    return rejection


async def execute_attempt(
    runtime: Runtime,
    run_id: str,
    step_id: str,
    attempt: int,
    *,
    leg: int = 1,
    carried: Carried | None = None,
) -> Report | Continued | None:
    """Runs one leg of one attempt of one step: its outcome recorded, a continuation, or None
    when it recorded nothing.

    The first leg is the attempt as it always was. Nothing runs, and nothing is recorded, when
    the run no longer expects this attempt, or when its pool seat is gone and the pool is full:
    its workflow ends without starting it, and the coordinator dispatches it again once a seat
    is free. The worker renews its seat on admission and records the attempt's start.

    A later leg (``leg`` over 1, from what the previous leg handed on, ``carried``) is admitted
    while the step runs under this attempt and the run has not ended, and records no second
    start. A superseded attempt writes nothing. A run being cancelled stops the attempt at this
    boundary: the runner's optional ``cancel`` hook is asked, best effort, to stop what the
    attempt left running, and the attempt fails for good with :data:`CANCELLED_ATTEMPT`,
    doing no work. Otherwise the leg renews the attempt's pool seat (and its publication seat,
    if it kept one), or retakes a free one; when the seat is gone and the pool is full, the
    attempt fails retryably (:data:`SEAT_LOST`), since no leg works on a seat it did not renew
    or retake.

    The leg runs within its budget, three quarters of the function limit counted from the
    worker's own start on its monotonic clock (see :class:`LegBudget`). It ends with the
    attempt's outcome, recorded as for an attempt of one leg; or with a continuation, which is
    checked (JSON that survives a round trip, within its bounds; else the attempt fails, not
    retried) and returned once the leg renewed its seats for a full lease. A continuation may
    come with a delay before the next leg (a finite number of seconds over 0, at most
    :data:`~segmentstream.engine.limits.MAX_CONTINUE_AFTER_SECONDS`; else the attempt fails,
    not retried), which the attempt workflow waits out: the seats are then renewed for the
    delay and a full lease after it. Either way it keeps the attempt's log tail first, whose
    line for the leg says how long the attempt waits and until about when.

    The runner commits its final write inside the step's publication lock, only after checking
    under it that the run still expects the attempt; and the worker checks again before
    recording the outcome, stopping without writing or recording when superseded. Only an
    outcome this worker recorded frees its seat. When recording the outcome itself fails (the
    ledger is unreachable, say), the error propagates and the attempt workflow reports the
    attempt as lost; if the work had succeeded, the retry runs it again, as after any failure:
    a step runs at least once, and its outcome is recorded once.
    """
    # The invocation's start, near enough: what bounds the leg and its wait for a seat.
    began = runtime.monotonic()
    record_, run = await load(runtime, run_id)
    step = run.plan.step(step_id)
    if step is None:
        return None
    this = _Leg(
        leg,
        carried,
        LegBudget(
            began + runtime.leg_budget_seconds,
            runtime.monotonic,
            limit=began + FUNCTION_MAX_DURATION_SECONDS,
            sleep=runtime.sleep,
        ),
        began + runtime.publication_wait_seconds,
    )
    admitted, refused = await _admit_leg(runtime, record_, run, step, attempt, this)
    if not admitted:
        return refused
    ended = await _run_step(runtime, record_, step, attempt, this)
    await _write_tail(runtime, run_id, step_id, attempt, ended, this.number)
    if ended.continuation is not None:
        return await _continue(
            runtime, run_id, step, attempt, ended.continuation, ended.after_seconds
        )
    if ended.event is None or not await _expects(runtime, run_id, step_id, attempt):
        return None
    rejection, seq = await _record(runtime, run_id, ended.event)
    if rejection is not None:
        return None
    if step.pool is not None:
        # This worker recorded its own outcome, so it is done with its seat.
        await runtime.ledger.release_lease(run_id, step_id, attempt)
    return Report("succeeded" if isinstance(ended.event, StepSucceeded) else "failed", seq)


@dataclass(frozen=True)
class _Leg:
    """One leg of an attempt as its worker runs it."""

    number: int
    #: What the attempt's previous leg handed on; None on its first.
    carried: Carried | None
    budget: LegBudget
    #: When the worker stops waiting for a publication seat, on its monotonic clock.
    deadline: float


@dataclass(frozen=True)
class _Ended:
    """How a leg's step ended: an outcome to record, a continuation, or neither (superseded)."""

    event: Event | None = None
    #: A failure's full error, which the event cuts to ``MAX_ERROR_CHARS``.
    error: str | None = None
    continuation: Carried | None = None
    #: With a continuation: the delay before the next leg, in seconds; None for none.
    after_seconds: float | None = None
    progress: str | None = None


async def _admit_leg(
    runtime: Runtime, record_: RunRecord, run: Run, step: PlanStep, attempt: int, leg: _Leg
) -> tuple[bool, Report | None]:
    """Whether the leg may run; when not, what it recorded instead, if anything."""
    if leg.number == 1:
        if not await _admitted(runtime, run, step, attempt):
            return False, None
        started = StepStarted(AttemptId(step.id, attempt), runtime.clock())
        return await record(runtime, run.id, started) is None, None
    if not _expecting(run, step.id, attempt):
        # Superseded, or the run ended: this leg writes nothing.
        return False, None
    if run.state == RunState.CANCELLING:
        return False, await _stop_cancelled(runtime, record_, step, attempt, leg)
    if not await _seated(runtime, run.id, step, attempt):
        error = (
            f"{SEAT_LOST}: leg {leg.number} found the attempt's seat in pool {step.pool} "
            "expired and the pool full"
        )
        return False, await _fail(runtime, run.id, step.id, attempt, error, retryable=True)
    await _renew_publication(runtime, run.id, step.id, attempt)
    return True, None


async def _stop_cancelled(
    runtime: Runtime, record_: RunRecord, step: PlanStep, attempt: int, leg: _Leg
) -> Report | None:
    """Stops an attempt at a leg boundary because its run is being cancelled.

    The runner's optional ``cancel`` hook hears it first, best effort and within the leg's
    budget, so it can stop what the attempt left running (a warehouse job). The attempt then
    fails for good; its seats wait for their leases, as any whose holder's end is unknown.
    """
    hook = getattr(runtime.runner, "cancel", None)
    if callable(hook):
        request = _step_request(runtime, record_, step, attempt, leg)
        try:
            await asyncio.wait_for(hook(request), max(leg.budget.remaining(), 0.001))
        except (Exception, LegEnded) as failure:  # noqa: BLE001 - the attempt stops either way
            _warn(record_.id, f"cancel hook of {step.id} attempt {attempt} failed", failure)
    error = (
        f"{CANCELLED_ATTEMPT}: the run is being cancelled, so the attempt stopped before its "
        f"leg {leg.number}"
    )
    # Its step ends cancelled, not failed, and so the run ends cancelled.
    return await _fail(runtime, record_.id, step.id, attempt, error, retryable=False, stop=True)


async def _fail(
    runtime: Runtime,
    run_id: str,
    step_id: str,
    attempt: int,
    error: str,
    *,
    retryable: bool,
    stop: bool = False,
) -> Report | None:
    """Records the attempt failed with ``error``; None when the run refused it. ``stop`` says
    the run's cancellation stopped it, which cancels its step."""
    failed = StepFailed(AttemptId(step_id, attempt), error, retryable, runtime.clock(), stop)
    rejection, seq = await _record(runtime, run_id, failed)
    return None if rejection is not None else Report("failed", seq)


async def _continue(
    runtime: Runtime,
    run_id: str,
    step: PlanStep,
    attempt: int,
    carried: Carried,
    after_seconds: float | None = None,
) -> Continued | None:
    """Ends a leg that the attempt goes on from, once its seats hold a full lease again, after
    the delay the leg asked for when it asked for one.

    The next leg begins within that lease: the attempt workflow starts it once the delay has
    passed, and its admission renews or retakes the seats before it does any work. No worker of
    the attempt runs during the delay, so a seat's expiry still proves its worker stopped, and
    an attempt whose workflow dies in the delay holds its seats for the delay and a lease at
    most. A superseded attempt renews nothing and returns nothing.
    """
    if not await _expects(runtime, run_id, step.id, attempt):
        return None
    ttl = runtime.lease_seconds + (after_seconds or 0.0)
    if not await _seated(runtime, run_id, step, attempt, ttl):
        _warn(run_id, f"{step.id} attempt {attempt} ends its leg without its pool seat")
    await _renew_publication(runtime, run_id, step.id, attempt, ttl)
    return Continued(carried, after_seconds)


async def _seated(
    runtime: Runtime, run_id: str, step: PlanStep, attempt: int, ttl: float | None = None
) -> bool:
    """Renews the attempt's pool seat, or takes a free one; False when the pool is full.

    The seat lives ``ttl`` seconds from now: a lease unless the caller says otherwise.
    """
    limit = runtime.graph.pool_limits.get(step.pool) if step.pool is not None else None
    if step.pool is None or limit is None:
        return True
    return await runtime.ledger.admit(
        run_id,
        step.id,
        attempt,
        at=runtime.clock(),
        pool=step.pool,
        limit=limit,
        ttl_seconds=runtime.lease_seconds if ttl is None else ttl,
    )


async def _renew_publication(
    runtime: Runtime, run_id: str, step_id: str, attempt: int, ttl: float | None = None
) -> None:
    """Renews the publication seat an earlier leg kept for a commit job that may still run, for
    ``ttl`` seconds from now: a lease unless the caller says otherwise."""
    await runtime.ledger.renew_publication(
        run_id,
        step_id,
        attempt,
        at=runtime.clock(),
        ttl_seconds=runtime.lease_seconds if ttl is None else ttl,
    )


async def _write_tail(
    runtime: Runtime, run_id: str, step_id: str, attempt: int, ended: _Ended, leg: int
) -> None:
    """Keeps the attempt's log tail, ending with its full error when it failed: the event that
    records the failure keeps only the first ``MAX_ERROR_CHARS`` characters of it.

    A leg of an attempt that runs as several adds to the tail its earlier legs kept: their
    lines, then this leg's, then one line of the engine's with the leg's number, the runner's
    word on where the step stands and, when the attempt waits before its next leg, for how long
    and until about when, cut to the last ``LOG_TAIL_LINES`` lines.

    Best effort: the tail is diagnostics, and a read or write that fails is warned about and
    never decides the attempt's fate, whose outcome the caller records next either way.
    """
    tail = getattr(runtime.runner, "last_log", None)
    lines = list(getattr(tail, "lines", None) or ())
    if leg > 1 or ended.continuation is not None:
        kept = await _kept_tail(runtime, run_id, step_id, attempt) if leg > 1 else []
        waiting = _waiting(ended.after_seconds, runtime.clock())
        lines = [*kept, *lines, _leg_line(leg, ended.progress, waiting)][-LOG_TAIL_LINES:]
    if ended.error is not None:
        lines.append(ended.error)
    if not lines:
        return
    try:
        await runtime.ledger.write_log(run_id, step_id, attempt, "\n".join(lines))
    except Exception as failure:  # noqa: BLE001 - the outcome is recorded without its tail
        _warn(run_id, f"log tail of {step_id} attempt {attempt} not kept", failure)


async def _kept_tail(runtime: Runtime, run_id: str, step_id: str, attempt: int) -> list[str]:
    """The tail the attempt's earlier legs kept; empty when it cannot be read."""
    try:
        kept = await runtime.ledger.read_log(run_id, step_id, attempt)
    except Exception as failure:  # noqa: BLE001 - this leg's lines are kept without them
        _warn(run_id, f"log tail of {step_id} attempt {attempt} not read", failure)
        return []
    return [] if not kept else kept.split("\n")


def _leg_line(leg: int, progress: str | None, waiting: str | None = None) -> str:
    """The engine's line for a leg in its attempt's log tail: the runner's progress phrase, cut
    to ``MAX_PROGRESS_CHARS``, then the engine's word on a wait before the next leg."""
    phrase = " ".join((progress or "").split())[:MAX_PROGRESS_CHARS]
    phrase = "; ".join(part for part in (phrase, waiting) if part)
    return f"segmentstream engine: leg {leg}" + (f": {phrase}" if phrase else "")


def _waiting(after_seconds: float | None, now: datetime) -> str | None:
    """How long an attempt waits before its next leg and until about when; None for no wait.

    "About": the next leg starts no sooner, and later when the platform is busy.
    """
    if after_seconds is None:
        return None
    until = now + timedelta(seconds=after_seconds)
    return f"waiting {after_seconds:,g} s, until about {until:%Y-%m-%d %H:%M:%S} UTC"


async def _admitted(runtime: Runtime, run: Run, step: PlanStep, attempt: int) -> bool:
    """Whether the attempt may start: the run expects it, and it holds its pool seat."""
    status = run.steps.get(step.id)
    if status is None or (status.state, status.attempt) != (StepState.READY, attempt):
        return False
    return await _seated(runtime, run.id, step, attempt)


async def _run_step(
    runtime: Runtime, record_: RunRecord, step: PlanStep, attempt: int, leg: _Leg
) -> _Ended:
    """Runs the step's leg: its outcome as an event, a continuation, or neither when the run
    stopped expecting it, with a failure's full error, which the event cuts to
    ``MAX_ERROR_CHARS``.

    :class:`LegEnded` is never a failure: a runner that lets it escape ends the leg with what
    it was given, so its next leg starts where this one did, and the leg bound still ends a
    runner that never gets further.
    """
    step_id = step.id
    try:
        outcome = await runtime.runner.run(_step_request(runtime, record_, step, attempt, leg))
    except AttemptSuperseded:
        return _Ended()
    except LegEnded:
        outcome = StepOutcome(continuation=leg.carried or Carried())
    except Exception as error:  # noqa: BLE001 - a runner crash is a step failure
        crash = f"{type(error).__name__}: {error}"
        return _Ended(StepFailed(AttemptId(step_id, attempt), crash, True, runtime.clock()), crash)
    at = runtime.clock()
    if outcome.continues and outcome.continuation is not None:
        refusal = _refusal(outcome.continuation) or _delay_refusal(outcome.after_seconds)
        if refusal is None:
            return _Ended(
                continuation=outcome.continuation,
                after_seconds=None
                if outcome.after_seconds is None
                else float(outcome.after_seconds),
                progress=outcome.progress,
            )
        failed = StepFailed(AttemptId(step_id, attempt), refusal, False, at)
        return _Ended(failed, refusal, progress=outcome.progress)
    if outcome.succeeded:
        succeeded = StepSucceeded(AttemptId(step_id, attempt), outcome.outputs, at, outcome.check)
        return _Ended(succeeded, progress=outcome.progress)
    failure = outcome.error or "failed"
    event = StepFailed(AttemptId(step_id, attempt), failure, outcome.retryable, at)
    return _Ended(event, failure, progress=outcome.progress)


def _step_request(
    runtime: Runtime, record_: RunRecord, step: PlanStep, attempt: int, leg: _Leg
) -> StepRequest:
    return StepRequest(
        record_.id,
        step,
        attempt,
        record_.selection,
        runtime.graph,
        record_.job,
        _publisher(runtime, record_.id, step.id, attempt, leg.deadline),
        leg.number,
        leg.carried,
        leg.budget,
    )


def _refusal(carried: Carried) -> str | None:
    """Why ``carried`` cannot go to the next leg, with what was measured; None when it can."""
    parts = (
        ("the author's continuation", carried.author, MAX_CONTINUATION_BYTES),
        ("the runner's state", carried.engine, MAX_ENGINE_STATE_BYTES),
    )
    for name, value, bound in parts:
        if value is None:
            continue
        try:
            size = len(encoded_json(value))
        except ValueError as error:
            return f"{CONTINUATION_REFUSED}: {name} is refused: {error}"
        if size > bound:
            return (
                f"{CONTINUATION_REFUSED}: {name} is {size:,} bytes encoded, over its bound of "
                f"{bound:,}"
            )
    return None


def _delay_refusal(after_seconds: object) -> str | None:
    """Why a leg's delay before the next leg cannot be waited; None when it can, or is none."""
    if after_seconds is None:
        return None
    try:
        check_after_seconds(after_seconds)
    except ContinuationRefused as refused:
        return f"{CONTINUATION_REFUSED}: the delay before the next leg is refused: {refused}"
    return None


def _publisher(
    runtime: Runtime, run_id: str, step_id: str, attempt: int, deadline: float
) -> Callable[[str], AbstractAsyncContextManager[Publication]]:
    """The attempt's publish fence for this leg; ``deadline``, on the monotonic clock, is when
    the worker stops waiting for a publication seat."""

    @asynccontextmanager
    async def publish(target: str) -> AsyncIterator[Publication]:
        # A seat of the target table's publication pool, then the step's publication lock, then
        # the check, then the commit the runner holds them for. Every worker takes the seat
        # before the lock, so a lock holder never waits for a seat a lock waiter holds.
        async with (
            _publication_seat(runtime, run_id, step_id, attempt, target, deadline) as unknown,
            runtime.ledger.publishing(run_id, step_id) as handle,
        ):
            registered = await handle.publish_jobs()
            own = {job: location for earlier, job, location in registered if earlier == attempt}
            # Jobs this attempt's earlier legs submitted may still run until this leg hears
            # they ended, whatever it does next: its seat stays until then.
            unknown.update(own.keys())
            if not _expecting(await handle.run_state(), step_id, attempt):
                raise AttemptSuperseded(f"{run_id}: {step_id} attempt {attempt}")
            prior = tuple(
                (job, location) for earlier, job, location in registered if earlier < attempt
            )
            yield _Publication(runtime, handle, run_id, step_id, attempt, prior, unknown, own)

    return publish


def publication_pool(target: str) -> str:
    """The implicit pool whose seats bound the concurrent commits into one warehouse table.

    Keyed by the table's qualified name (``catalog.namespace.table``). Its seats live apart from
    the asset pools' and by the same rules (see :meth:`Ledger.seat_publication`).
    """
    return f"table:{target}"


@asynccontextmanager
async def _publication_seat(
    runtime: Runtime, run_id: str, step_id: str, attempt: int, target: str, deadline: float
) -> AsyncIterator[set[str]]:
    """Holds a seat of the target table's publication pool around one commit.

    While the table has its limit of commits in flight, the worker waits for a seat inside its
    own function, asking again every poll interval or so: its pull or computation is done, and
    deferring the commit to a later attempt would redo it. Past ``deadline`` it gives up with a
    retryable :class:`PublicationUnavailable`, recorded as its own outcome.

    It yields the commit's jobs whose end is unknown: the publication adds each id it gives the
    warehouse, and removes it once the warehouse reports that job ended (it finished, however
    it finished, or BigQuery refused its submission). Its seat lives the pool lease, and the
    worker frees it on leaving, however the commit ended, only when none is left: a job BigQuery
    may have accepted and not finished (its submission went unanswered, or polling it failed)
    may still run, so its seat waits for its lease, and the table's bound counts that job. So
    does a worker stopped in the middle of its commit (cancelled, or ended at the function
    limit), which frees nothing. The run's end frees no seat.

    A leg whose budget ends inside the commit (:class:`LegEnded`) is no failure and no stop: its
    job still runs and the attempt's next leg waits on it, so the seat is kept and renewed for
    a full lease, and the table's bound goes on counting the job.
    """
    pool = publication_pool(target)
    limit = runtime.table_publication_limit
    while not await _seat_publication(runtime, run_id, step_id, attempt, pool):
        remaining = deadline - runtime.monotonic()
        if remaining <= 0:
            raise PublicationUnavailable(
                f"No publication seat of {target} came free in time: {limit} commits into it "
                "stayed in flight while this attempt waited."
            )
        # Spread out, so waiters freed by one commit do not all ask at once.
        pause = runtime.publication_poll_seconds * random.uniform(0.5, 1.5)
        await asyncio.sleep(min(remaining, pause))
    unknown: set[str] = set()
    try:
        yield unknown
    except LegEnded:
        await _keep_publication(runtime, run_id, step_id, attempt, pool)
        raise
    except Exception:
        await _release_publication(runtime, run_id, step_id, attempt, target, unknown)
        raise
    await _release_publication(runtime, run_id, step_id, attempt, target, unknown)


async def _seat_publication(
    runtime: Runtime, run_id: str, step_id: str, attempt: int, pool: str
) -> bool:
    """Renews the attempt's seat in ``pool``, or takes a free one; False when the pool is full."""
    return await runtime.ledger.seat_publication(
        run_id,
        step_id,
        attempt,
        at=runtime.clock(),
        pool=pool,
        limit=runtime.table_publication_limit,
        ttl_seconds=runtime.lease_seconds,
    )


async def _keep_publication(
    runtime: Runtime, run_id: str, step_id: str, attempt: int, pool: str
) -> None:
    """Renews the seat a leg keeps for a commit job its next leg waits on; best effort, since
    the leg's end renews it again and an unrenewed seat waits for its lease."""
    try:
        if not await _seat_publication(runtime, run_id, step_id, attempt, pool):
            _warn(run_id, f"publication seat of {step_id} attempt {attempt} not renewed: gone")
    except Exception as error:  # noqa: BLE001 - the leg still ends, and not as a failure
        _warn(run_id, f"publication seat of {step_id} attempt {attempt} not renewed", error)


async def _release_publication(
    runtime: Runtime, run_id: str, step_id: str, attempt: int, target: str, unknown: set[str]
) -> None:
    """Frees the attempt's publication seat once none of its commit jobs' ends is unknown.

    A seat kept, because a job may still run or the ledger could not free it, waits for its
    lease.
    """
    seat = f"publication seat of {step_id} attempt {attempt} on {target}"
    if unknown:
        jobs = ", ".join(sorted(unknown))
        _warn(
            run_id,
            f"{seat} kept while {jobs} may run: freed once the warehouse reports them ended "
            "(a failed attempt's worker asks BigQuery to cancel them first), else when its "
            "lease expires",
        )
        return
    try:
        await runtime.ledger.release_publication(run_id, step_id, attempt)
    except Exception as error:  # noqa: BLE001 - never hide the commit's own outcome
        _warn(run_id, f"{seat} kept", error)


class _Publication:
    """An attempt's commit jobs: named from the attempt, each registered under the fence's lock.

    Every id goes through the lock's own handle, which judges the run afresh before it
    registers and again before the job may be submitted; entering the fence earlier authorizes
    nothing later. Every id given stays in ``unknown``, the seat's, until the warehouse reports
    its job ended.

    Ids repeat across the legs of one attempt: the n-th id asked for in a leg is the n-th the
    attempt's earlier legs were given, so a leg that waits again on a commit its earlier leg
    submitted asks for its id again. One registered already (``own``) is not registered twice:
    the run is judged afresh under the lock, and the id is given again in its recorded location.
    """

    def __init__(
        self,
        runtime: Runtime,
        handle: Publishing,
        run_id: str,
        step_id: str,
        attempt: int,
        prior: tuple[tuple[str, str], ...],
        unknown: set[str],
        own: Mapping[str, str],
    ) -> None:
        self._runtime = runtime
        self._handle = handle
        self._run_id, self._step_id, self._attempt = run_id, step_id, attempt
        self._prior = prior
        self._unknown = unknown
        self._own = dict(own)
        self._ordinal = 0

    @property
    def prior(self) -> tuple[tuple[str, str], ...]:
        return self._prior

    async def next_id(self, location: str) -> str:
        job_id = publish_job_id(self._run_id, self._step_id, self._attempt, self._ordinal)
        recorded = self._own.get(job_id)
        if recorded is None:
            allowed = await self._handle.register_job(
                self._attempt,
                self._ordinal,
                job_id,
                location,
                self._runtime.clock(),
                lambda run: _expecting(run, self._step_id, self._attempt),
            )
        elif recorded != location:
            raise PublicationUnavailable(
                f"Commit job {job_id} of this attempt was registered in {recorded}, and a later "
                f"leg asked for it in {location}."
            )
        else:
            allowed = _expecting(await self._handle.run_state(), self._step_id, self._attempt)
        if not allowed:
            raise AttemptSuperseded(f"{self._run_id}: {self._step_id} attempt {self._attempt}")
        self._ordinal += 1
        self._unknown.add(job_id)
        return job_id

    def ended(self, job_id: str) -> None:
        self._unknown.discard(job_id)


def publish_job_id(run_id: str, step_id: str, attempt: int, ordinal: int) -> str:
    """The warehouse job id of an attempt's ``ordinal``-th commit job: the same on every call.

    Letters, digits and underscores, well inside BigQuery's 1,024 characters, whatever the run
    and step ids hold; the run and step enter through a digest.
    """
    digest = hashlib.sha256(f"{run_id}\0{step_id}".encode()).hexdigest()[:32]
    return f"segmentstream_publish_{digest}_a{attempt}_m{ordinal}"


async def _expects(runtime: Runtime, run_id: str, step_id: str, attempt: int) -> bool:
    """Whether the run still expects this attempt's outcome, read from the ledger now."""
    _, run = await load(runtime, run_id)
    return _expecting(run, step_id, attempt)


def _expecting(run: Run, step_id: str, attempt: int) -> bool:
    """Whether ``run`` expects this attempt's outcome: not ended, its step running this attempt."""
    status = run.steps.get(step_id)
    return (
        not run.state.terminal
        and status is not None
        and (status.state, status.attempt) == (StepState.RUNNING, attempt)
    )


async def cancel(runtime: Runtime, run_id: str, *, waker: Waker | None = None) -> Rejection | None:
    """Asks the run to stop: nothing new starts, and running steps finish or, when they run as
    several legs, stop at their next leg.

    With ``waker``, every running attempt of a run being cancelled is then woken, in case its
    workflow waits between two legs for a delay one of its calls asked for: its next leg starts
    at once, and its admission stops the attempt as at any leg boundary. An attempt whose wait
    begins after this is not woken but does not wait either (see :func:`waits`). Best effort,
    within the runtime's recovery budget: an attempt whose wake failed or did not fit stops when
    its wait ends. A cancellation already asked for is refused again, and wakes again.
    """
    rejection = await record(runtime, run_id, CancelRequested(runtime.clock()))
    if waker is not None:
        await _wake_running(runtime, run_id, waker)
    return rejection


async def _wake_running(runtime: Runtime, run_id: str, waker: Waker) -> None:
    """Wakes every running attempt of a run being cancelled, a few at a time, within the
    runtime's recovery budget; a wake that fails is warned about and changes nothing."""
    try:
        _, run = await load(runtime, run_id)
    except Exception as error:  # noqa: BLE001 - the cancellation is recorded; waits end anyway
        _warn(run_id, "attempts not woken for the run's cancellation", error)
        return
    if run.state != RunState.CANCELLING:
        return
    running = [
        (step_id, status.attempt)
        for step_id, status in run.steps.items()
        if status.state == StepState.RUNNING
    ]
    limit = asyncio.Semaphore(STATUS_CONCURRENCY)

    async def wake(step_id: str, attempt: int) -> None:
        async with limit:
            try:
                await waker.wake(run_id, step_id, attempt)
            except Exception as error:  # noqa: BLE001 - its wait ends on its own
                _warn(run_id, f"{step_id} attempt {attempt} not woken for the cancellation", error)

    budget = runtime.recovery_budget_seconds
    try:
        await asyncio.wait_for(asyncio.gather(*(wake(*a) for a in running)), budget)
    except TimeoutError:
        _warn(run_id, f"attempts not all woken for the cancellation within {budget:g} s")


async def waits(runtime: Runtime, run_id: str, step_id: str, attempt: int) -> bool:
    """Whether an attempt whose leg asked for a delay still waits for it: the run expects its
    outcome and is not being cancelled.

    Its workflow asks this once it can be woken, so a cancellation recorded after this read
    wakes it (see :func:`cancel`). When the answer is no, the next leg starts at once, and its
    admission stops the attempt, or finds it superseded and writes nothing.
    """
    try:
        _, run = await load(runtime, run_id)
    except RunNotFound:
        return False
    return run.state != RunState.CANCELLING and _expecting(run, step_id, attempt)


async def run_view(
    runtime: Runtime, run_id: str, *, limit: int = READ_BUDGET_BYTES
) -> dict[str, object]:
    """The run with its steps, each with its attempts, the times its log recorded, and its check
    summary (see :func:`_check_summary`), within ``limit`` bytes (see :func:`_run_view_of`)."""
    return _run_view_of(*await _with_timeline(runtime, run_id), checks=True, limit=limit)


@dataclass(frozen=True)
class RunParts:
    """A run's view without its steps, whose ``steps`` the caller fills, and its steps' views in
    plan order; ``listed`` is whether every step lists all its partition ranges."""

    view: dict[str, object]
    steps: list[dict[str, object]]
    listed: bool


async def run_parts(runtime: Runtime, records: Sequence[RunRecord]) -> list[RunParts]:
    """The parts of several runs' views without step attempts, their logs read in one query, for
    an answer that fits them into its budget with more (the lineage).

    Runs whose log is missing are left out.
    """
    logs = await runtime.ledger.events_of([record_.id for record_ in records])
    parts: list[RunParts] = []
    for record_ in records:
        events = logs.get(record_.id)
        if not events:
            continue
        run = Run.replay(record_.id, events)
        parts.append(_run_parts(record_, run, _Timeline(events), attempts=False))
    return parts


def _run_parts(
    record_: RunRecord,
    run: Run,
    timeline: _Timeline,
    *,
    attempts: bool = True,
    checks: bool = False,
) -> RunParts:
    """The run's view and its steps' views, apart. Its steps carry each check step's answer
    without its text, so a list of steps costs a few bytes per check, whatever the checks wrote;
    with ``checks``, the view of one run also carries its check summary, the one place its
    results' text is served. ``complete`` is false until the answer says otherwise."""
    steps = [
        _step_view(run, timeline, step_id, status, attempts=attempts)
        for step_id, status in run.steps.items()
    ]
    view: dict[str, object] = {
        **_record_view(record_),
        "state": run.state.value,
        "error": run.error,
        "events": run.seq,
        "nextWakeup": None if (wakeup := run.next_wakeup()) is None else wakeup.isoformat(),
        "startedAt": _iso(timeline.started_at),
        "completedAt": _iso(timeline.finished_at),
        "cancelRequestedAt": _iso(timeline.cancel_requested_at),
        "updatedAt": _iso(timeline.updated_at or record_.updated_at or record_.created_at),
        "steps": [],
    }
    if checks:
        view["checks"] = _check_summary(run, timeline)
    view["complete"] = False
    return RunParts(view, steps, all("partitionRangesComplete" not in step for step in steps))


#: What a step's view leaves out when its answer is over its budget, one kind at a time.
STEP_DETAIL = ("attempts", "outputs", "error")


def step_piece(
    step: Mapping[str, object], heavy: Sequence[str] = STEP_DETAIL
) -> tuple[budget.Piece, list[dict[str, object]]]:
    """A step's view as a piece of an answer under a budget, with its variants from whole to
    slim; a step whose latest attempt failed keeps its detail longest. However slim, a step
    keeps its id, asset, check, state and partition ranges."""
    sizes, variants = budget.slimmed(step, heavy)
    return budget.Piece(sizes, step.get("state") in _FAILED_STATES), variants


_FAILED_STATES = frozenset({"failed", "retrying"})


def _run_view_of(
    record_: RunRecord,
    run: Run,
    timeline: _Timeline,
    *,
    attempts: bool = True,
    checks: bool = False,
    limit: int = READ_BUDGET_BYTES,
) -> dict[str, object]:
    """The run's view within ``limit`` bytes of JSON (see :mod:`segmentstream.engine.budget`).

    Its record, state and check summary are always carried; its steps are carried whole while
    they fit, which every ordinary run's do. Otherwise steps lose their attempts, outputs and
    error, first those that did not fail from the last to the first, then those that did; and
    if the slim steps still do not fit, steps are left out from the last. ``complete`` is false
    then, and when a step's partition ranges are not all listed.
    """
    parts = _run_parts(record_, run, timeline, attempts=attempts, checks=checks)
    fitted = [step_piece(step) for step in parts.steps]
    levels, whole = budget.fit(budget.json_size(parts.view), [piece for piece, _ in fitted], limit)
    parts.view["steps"] = [
        variants[level]
        for (_, variants), level in zip(fitted, levels, strict=True)
        if level is not None
    ]
    parts.view["complete"] = whole and parts.listed
    return parts.view


def _check_summary(run: Run, timeline: _Timeline) -> dict[str, object]:
    """How many of the run's check steps answered passed and failed, and the first
    :data:`MAX_SUMMARY_FAILED_CHECKS` that failed, in plan order, each with its whole result.

    Its size is bounded whatever the run: a result's description is at most 8,000 characters, at
    most 48,000 bytes of JSON even when every character is escaped as ``\\u00XX``; its metadata at
    most 16 KiB of JSON, escapes included; with its step id, asset and check name an entry stays
    under 66 KiB, so the summary stays under 1.3 MiB, far below the 8 MiB the platform accepts from
    the service, beside the step list whose answers carry no text.
    """
    answered = [
        (step, _answer(step, run.steps[step.id], timeline.check_results.get(step.id)))
        for step in run.plan.steps
        if step.check is not None
    ]
    results = [(step, result) for step, result in answered if result is not None]
    failed = [(step, result) for step, result in results if not result.passed]
    return {
        "counts": {"passed": len(results) - len(failed), "failed": len(failed)},
        "failed": [
            {"id": step.id, "asset": step.asset, "check": step.check, "result": result.to_dict()}
            for step, result in failed[:MAX_SUMMARY_FAILED_CHECKS]
        ],
    }


async def _with_timeline(runtime: Runtime, run_id: str) -> tuple[RunRecord, Run, _Timeline]:
    """The run's record, and its state with its timeline, both read off its whole log: a view
    shows when each attempt started and ended, which only the log holds."""
    record_ = await runtime.ledger.get_run(run_id)
    if record_ is None:
        raise RunNotFound(run_id)
    events = await runtime.ledger.events(run_id)
    return record_, Run.replay(run_id, events), _Timeline(events)


async def steps_view(runtime: Runtime, run_id: str) -> dict[str, object]:
    """The run's steps, fitted as the run's view without its check summary is: this answer
    carries less around them, so it stays within the same budget."""
    view = _run_view_of(*await _with_timeline(runtime, run_id))
    return {
        "runId": view["id"],
        "state": view["state"],
        "steps": view["steps"],
        "complete": view["complete"],
    }


def _iso(value: datetime | None) -> str | None:
    return None if value is None else value.isoformat()


def _record_view(record_: RunRecord) -> dict[str, object]:
    """The run as its record holds it. ``schedule`` names the tick a schedule started it for,
    null for a run started any other way and for one recorded before the ledger kept ticks."""
    selection = record_.selection
    schedule = record_.schedule
    return {
        "id": record_.id,
        "job": record_.job,
        "selection": {
            "assets": list(selection.assets),
            "start": None if selection.start is None else selection.start.isoformat(),
            "end": None if selection.end is None else selection.end.isoformat(),
            "checks": selection.checks,
        },
        "state": record_.state,
        "schedule": None
        if schedule is None
        else {"name": schedule.name, "scheduledFor": schedule.scheduled_for.isoformat()},
        "createdAt": record_.created_at.isoformat(),
        "updatedAt": (record_.updated_at or record_.created_at).isoformat(),
        "startedAt": _iso(record_.started_at),
        "workflowRunId": record_.workflow_run_id,
    }


class _Timeline:
    """When the run and each step attempt started and ended, read off the run's log."""

    def __init__(self, events: Sequence[Event]) -> None:
        self.started_at: datetime | None = None
        self.finished_at: datetime | None = None
        self.cancel_requested_at: datetime | None = None
        #: Why the run was abandoned, once it was.
        self.abandoned: str | None = None
        self.updated_at: datetime | None = None
        self.step_ended: dict[str, datetime] = {}
        #: The result each check step's success carried, when it carried one.
        self.check_results: dict[str, CheckResult] = {}
        self.attempts: dict[str, dict[int, dict[str, object]]] = {}
        for event in events:
            at = getattr(event, "at", None)
            if isinstance(at, datetime):
                self.updated_at = at if self.updated_at is None else max(self.updated_at, at)
            self._apply(event)

    def _attempt(self, step_id: str, attempt: int) -> dict[str, object]:
        return self.attempts.setdefault(step_id, {}).setdefault(
            attempt,
            {"attempt": attempt, "startedAt": None, "completedAt": None, "outcome": None},
        )

    def _gave_up(self, event: StepGaveUp) -> None:
        self.step_ended[event.attempt.step] = event.at
        unfinished = self.attempts.get(event.attempt.step, {}).get(event.attempt.attempt)
        if unfinished is not None and unfinished["outcome"] is None:
            # A running attempt of a run its coordinator gave up on.
            unfinished.update(
                completedAt=_iso(event.at),
                outcome="failed",
                error=self.abandoned,
                retryable=False,
            )

    def _succeeded(self, event: StepSucceeded) -> None:
        entry = self._attempt(event.attempt.step, event.attempt.attempt)
        entry.update(completedAt=_iso(event.at), outcome="succeeded")
        self.step_ended[event.attempt.step] = event.at
        if event.check is not None:
            self.check_results[event.attempt.step] = event.check

    def _apply(self, event: Event) -> None:
        if isinstance(event, StepStarted):
            if self.started_at is None or event.at < self.started_at:
                self.started_at = event.at
            self._attempt(event.attempt.step, event.attempt.attempt)["startedAt"] = _iso(event.at)
            self.step_ended.pop(event.attempt.step, None)
        elif isinstance(event, StepSucceeded):
            self._succeeded(event)
        elif isinstance(event, StepFailed):
            entry = self._attempt(event.attempt.step, event.attempt.attempt)
            entry.update(
                completedAt=_iso(event.at),
                outcome="failed",
                error=event.error,
                retryable=event.retryable,
            )
        elif isinstance(event, StepGaveUp):
            self._gave_up(event)
        elif isinstance(event, RunAbandoned):
            self.abandoned = event.reason
        elif isinstance(event, StepCancelled):
            self.step_ended[event.step] = event.at
        elif isinstance(event, CancelRequested):
            self.cancel_requested_at = self.cancel_requested_at or event.at
        elif isinstance(event, RunFinished):
            self.finished_at = event.at


def partition_ranges(keys: Sequence[str]) -> tuple[list[list[str]], bool]:
    """A step's partitions as ranges, each its first and last day, ascending, and whether all
    of them are listed: at most :data:`MAX_STEP_PARTITION_RANGES`, the first ones.

    Consecutive days make one range however many there are, and days with gaps between them
    make one range each run of days, so the ranges are exact. A key that is not a day (no
    partition the engine plans is one) is a range of itself.
    """
    ranges: list[list[str]] = []
    previous: date | None = None
    for key in sorted(set(keys)):
        day = _day(key)
        if ranges and day is not None and previous is not None and day == previous + _ONE_DAY:
            ranges[-1][1] = key
        elif len(ranges) == MAX_STEP_PARTITION_RANGES:
            return ranges, False
        else:
            ranges.append([key, key])
        previous = day
    return ranges, True


def _day(key: str) -> date | None:
    try:
        day = date.fromisoformat(key)
    except ValueError:
        return None
    return day if day.isoformat() == key else None


_ONE_DAY = timedelta(days=1)


def _step_view(
    run: Run, timeline: _Timeline, step_id: str, status: StepStatus, *, attempts: bool = True
) -> dict[str, object]:
    """A step as the run's views list it. Its partitions are ranges (:func:`partition_ranges`);
    ``partitionRangesComplete`` is there, and false, only when they are not all listed."""
    step = run.plan.step(step_id)
    ended = timeline.step_ended.get(step_id)
    ranges, listed = partition_ranges(() if step is None else step.keys)
    view: dict[str, object] = {
        "id": step_id,
        "asset": None if step is None else step.asset,
        "partitionRanges": ranges,
        **({} if listed else {"partitionRangesComplete": False}),
        "check": None if step is None else step.check,
        "state": status.state.value,
        "attempt": status.attempt,
        "failures": status.failures,
        "error": status.error,
        "startedAt": _iso(status.started_at) or _last_start(timeline, step_id),
        "completedAt": _iso(ended) if status.state.value in _STEP_ENDED else None,
        "retryAt": None if status.retry_at is None else status.retry_at.isoformat(),
        "outputs": [{"name": o.name, "table": o.table, "rows": o.rows} for o in status.outputs],
        "checkResult": _lean_answer(step, status, timeline.check_results.get(step_id)),
    }
    if attempts:
        recorded = timeline.attempts.get(step_id, {})
        view["attempts"] = [recorded[number] for number in sorted(recorded)]
    return view


def _answer(
    step: PlanStep | None, status: StepStatus, result: CheckResult | None
) -> CheckResult | None:
    """A check step's answer once it succeeded, passed or not; None for any other step and for
    a check step that has not succeeded."""
    if step is None or step.check is None or status.state != StepState.SUCCEEDED:
        return None
    if result is None:
        # @legacy pipeline-engine.check-results-before-recording
        # Succeeded in a log written before results were recorded: then a check that did not
        # pass failed its step, so this one passed, and nothing else of its answer is known.
        return CheckResult(passed=True)
    return result


def _lean_answer(
    step: PlanStep | None, status: StepStatus, result: CheckResult | None
) -> dict[str, object] | None:
    """What a list of steps carries of a check step's answer: whether it passed and its
    severity, never its text (see :func:`_check_summary`)."""
    answer = _answer(step, status, result)
    return None if answer is None else answer.to_lean_dict()


def _last_start(timeline: _Timeline, step_id: str) -> str | None:
    """When the step's latest attempt that started started: a step's start once it is over."""
    recorded = timeline.attempts.get(step_id, {})
    for number in sorted(recorded, reverse=True):
        started = recorded[number]["startedAt"]
        if isinstance(started, str):
            return started
    return None


_STEP_ENDED = frozenset({"succeeded", "failed", "cancelled"})
#: A run's check summary carries the whole result of at most this many failed checks.
MAX_SUMMARY_FAILED_CHECKS = 20
#: A run's log page carries at most this many step tails; the ledger keeps one per attempt.
MAX_LOG_STEPS = 2_000
#: The most selected assets a run in a page of runs lists, the first in the order given. A
#: selection holds up to 1,000 keys of up to 1,037 characters, and a page up to 101 runs: listing
#: every key could pass the platform's limits on an answer. The run's own read carries them all.
MAX_LISTED_ASSETS = 10
#: The most partition ranges a step's view lists, the first ones: a chunk of consecutive days is
#: one range, so only a chunk with gaps between more than ten runs of days lists fewer.
MAX_STEP_PARTITION_RANGES = 10
#: The most lines of a log tail an answer carries, its last ones: an attempt keeps at most
#: ``LOG_TAIL_LINES`` lines of output, and its error follows them.
MAX_TAIL_LINES = 2 * LOG_TAIL_LINES
#: What a log answer's entry for a step leaves out when the answer is over its budget, after the
#: detail of the step's view in the run (:data:`STEP_DETAIL`), one kind at a time.
TAIL_DETAIL = ("tail", "error")
#: The end of a log line cut to :data:`~segmentstream.engine.limits.MAX_LOG_LINE_BYTES`.
_CUT = "…"


def bounded_tail(tail: str) -> tuple[str, bool]:
    """A log tail as an answer carries it, and whether that is all of it: its last
    :data:`MAX_TAIL_LINES` lines, each within
    :data:`~segmentstream.engine.limits.MAX_LOG_LINE_BYTES` bytes of JSON, a longer one keeping
    its start and ending with ``…``. So a tail takes at most about 3.3 MB of an answer."""
    lines = tail.split("\n")
    whole = len(lines) <= MAX_TAIL_LINES
    kept: list[str] = []
    for line in lines[-MAX_TAIL_LINES:]:
        cut = _bounded_line(line)
        whole = whole and len(cut) == len(line)
        kept.append(cut)
    return "\n".join(kept), whole


def _bounded_line(line: str) -> str:
    # No character takes more than six bytes of JSON (``\u0001``), so most lines need no count.
    if len(line) * 6 <= MAX_LOG_LINE_BYTES or budget.json_size(line) - 2 <= MAX_LOG_LINE_BYTES:
        return line
    room = MAX_LOG_LINE_BYTES - (budget.json_size(_CUT) - 2)
    used = 0
    for index, character in enumerate(line):
        used += budget.json_size(character) - 2
        if used > room:
            return line[:index] + _CUT
    return line


async def log_view(runtime: Runtime, run_id: str, step_id: str) -> dict[str, object]:
    """The log tail of a step's latest attempt that left one, bounded as
    :func:`bounded_tail` says; ``complete`` is false when it was cut."""
    _, run = await load(runtime, run_id)
    status = run.steps.get(step_id)
    if status is None:
        raise RunNotFound(f"{run_id}/{step_id}")
    for attempt in range(status.attempt, 0, -1):
        tail = await runtime.ledger.read_log(run_id, step_id, attempt)
        if tail is not None:
            text, whole = bounded_tail(tail)
            return {
                "runId": run_id,
                "stepId": step_id,
                "attempt": attempt,
                "tail": text,
                "complete": whole,
            }
    return {
        "runId": run_id,
        "stepId": step_id,
        "attempt": status.attempt,
        "tail": "",
        "complete": True,
    }


async def logs_view(runtime: Runtime, run_id: str) -> dict[str, object]:
    """Every step's latest log tail and final error, in plan order, with the run: what a run's
    logs read, within :data:`~segmentstream.engine.limits.READ_BUDGET_BYTES`.

    Each tail is bounded as :func:`bounded_tail` says. While the answer fits, it carries the run
    and every tail whole, as every ordinary run's does. Otherwise a step loses, one kind at a
    time, its attempts, outputs and error in the run's view, then its tail, then its error; first
    the steps that did not fail, from the last to the first, then those that did. If the slim
    steps still do not fit, steps are left out from the last, from the run and the tails alike.
    ``complete`` is false then, when a tail was cut, and when a step's partition ranges are not
    all listed.

    Tails are read only as the answer may keep them (see
    :func:`~segmentstream.engine.budget.fit_kept_first`): in keep order, a few megabytes at a
    time, and no more once one step does not fit whole; for tails that do not change meanwhile
    the answer is the one :func:`~segmentstream.engine.budget.fit` gives with every tail read. A
    tail rewritten since the index read it is read again once at its new size, and left out if
    it grew again (see :class:`_Tails`).
    """
    record_, run, timeline = await _with_timeline(runtime, run_id)
    latest: dict[str, StepLogEntry] = {}
    for log in await runtime.ledger.log_index(run_id):
        known = latest.get(log.step_id)
        if known is None or known.attempt < log.attempt:
            latest[log.step_id] = log
    parts = _run_parts(record_, run, timeline)
    steps = _log_steps(run, parts.steps, latest)
    answer: dict[str, object] = {
        "runId": run_id,
        "state": run.state.value,
        "run": parts.view,
        "steps": [],
        "complete": False,
    }
    tails = _Tails(runtime, run_id, steps)
    levels, whole = await budget.fit_kept_first(
        budget.json_size(answer),
        [step.sizes()[-1] for step in steps],
        [step.failed for step in steps],
        tails.sizes,
        READ_BUDGET_BYTES,
        depth=len(STEP_DETAIL) + len(TAIL_DETAIL),
    )
    kept = [
        step.variant(level) for step, level in zip(steps, levels, strict=True) if level is not None
    ]
    parts.view["steps"] = [view for view, _ in kept]
    parts.view["complete"] = whole and parts.listed
    answer["steps"] = [entry for _, entry in kept if entry is not None]
    answer["complete"] = whole and parts.listed and tails.whole
    return answer


#: The most bytes of stored tails a read of a run's logs reads at once, beside at least one.
_TAIL_READ_BYTES = READ_BUDGET_BYTES


class _LogStep:
    """One step of a run's logs: its view in the run and its entry, from whole to slim. The
    entry's tail is empty until it is read (:class:`_Tails`)."""

    def __init__(
        self, view: dict[str, object], entry: dict[str, object] | None, log: StepLogEntry | None
    ) -> None:
        self.entry = entry
        #: Its latest tail, when its entry carries one.
        self.log = log
        piece, self._run = step_piece(view)
        self.failed = piece.kept_longest
        self._in_run = piece.sizes
        self._entry: tuple[int, ...] = ()
        self._entries: list[dict[str, object]] = []
        if entry is not None:
            self._entry, self._entries = budget.slimmed(entry, TAIL_DETAIL)

    def read(self, tail: str) -> None:
        """Fills in its entry's tail."""
        assert self.entry is not None
        self.entry["tail"] = tail
        self._entry, self._entries = budget.slimmed(self.entry, TAIL_DETAIL)

    def sizes(self) -> tuple[int, ...]:
        """What it adds to the answer at each level: its view in the run losing its detail with
        its entry whole, then its entry losing its tail and its error."""
        in_run, entry = self._in_run, self._entry
        if not entry:
            return in_run + (in_run[-1],) * len(TAIL_DETAIL)
        return tuple(size + entry[0] for size in in_run) + tuple(
            in_run[-1] + size for size in entry[1:]
        )

    def variant(self, level: int) -> tuple[dict[str, object], dict[str, object] | None]:
        detail = len(STEP_DETAIL)
        view = self._run[min(level, detail)]
        entry = self._entries[max(0, level - detail)] if self._entries else None
        return view, entry


def _log_steps(
    run: Run, views: Sequence[dict[str, object]], latest: Mapping[str, StepLogEntry]
) -> list[_LogStep]:
    """The run's steps with their log entries: one for each step that left a tail or an error,
    the first :data:`MAX_LOG_STEPS` of them in plan order."""
    steps: list[_LogStep] = []
    entries = 0
    for view in views:
        step_id = str(view["id"])
        status = run.steps[step_id]
        log = latest.get(step_id)
        entry: dict[str, object] | None = None
        if (log is not None or status.error is not None) and entries < MAX_LOG_STEPS:
            entries += 1
            entry = {
                "stepId": step_id,
                "asset": view["asset"],
                "partitionRanges": view["partitionRanges"],
                **{key: view[key] for key in ("partitionRangesComplete",) if key in view},
                "check": view["check"],
                "state": view["state"],
                "attempt": status.attempt if log is None else log.attempt,
                "error": status.error,
                "completedAt": view["completedAt"],
                "recordedAt": None if log is None else log.recorded_at.isoformat(),
                "tail": "",
            }
        steps.append(_LogStep(view, entry, None if entry is None else log))
    return steps


class _Tails:
    """Reads the tails of a run's log steps as the budget asks to measure them: a step's tail
    and those that follow it in keep order, up to :data:`_TAIL_READ_BYTES` of stored text (or
    the one tail, when it alone is more).

    Each read asks for a tail only within the size the index gave it, so a tail a later leg of
    its attempt rewrote since cannot make a read cost more than it budgeted. A tail that grew is
    budgeted again once, at its size then; one that grew again is left out, and the answer says
    it is incomplete.
    """

    def __init__(self, runtime: Runtime, run_id: str, steps: Sequence[_LogStep]) -> None:
        self._runtime = runtime
        self._run_id = run_id
        self._steps = steps
        self._order = budget.keep_order([step.failed for step in steps])
        self._read: set[int] = set()
        self._grown: set[int] = set()
        #: Whether every tail read is whole, and none was left out.
        self.whole = True

    async def sizes(self, index: int) -> tuple[int, ...]:
        # A tail that grew is read again at its new size; each grows into a second read once.
        while self._steps[index].log is not None and index not in self._read:
            await self._read_from(index)
        return self._steps[index].sizes()

    async def _read_from(self, index: int) -> None:
        batch: list[int] = []
        stored = 0
        for candidate in self._order[self._order.index(index) :]:
            log = self._steps[candidate].log
            if log is None or candidate in self._read:
                continue
            if batch and stored + log.size > _TAIL_READ_BYTES:
                break
            batch.append(candidate)
            stored += log.size
        logs: list[StepLogEntry] = []
        for candidate in batch:
            log = self._steps[candidate].log
            assert log is not None
            logs.append(log)
        read = await self._runtime.ledger.read_logs_of(
            self._run_id, [(log.step_id, log.attempt, log.size) for log in logs]
        )
        for candidate, log in zip(batch, logs, strict=True):
            found = read.get((log.step_id, log.attempt))
            if found is not None and found.tail is None:
                self._grew(candidate, log, found.size)
                continue
            text, whole = bounded_tail("" if found is None or found.tail is None else found.tail)
            self.whole = self.whole and whole
            self._steps[candidate].read(text)
            self._read.add(candidate)

    def _grew(self, candidate: int, log: StepLogEntry, size: int) -> None:
        if candidate in self._grown:
            # Grew again: left out, its entry without its tail.
            self.whole = False
            self._read.add(candidate)
            return
        self._grown.add(candidate)
        self._steps[candidate].log = dataclasses.replace(log, size=size)


async def list_view(runtime: Runtime, page: RunPage) -> list[dict[str, object]]:
    return await list_view_of(await runtime.ledger.list_runs(page))


async def list_view_of(records: Sequence[RunRecord]) -> list[dict[str, object]]:
    return [_listed_view(record_) for record_ in records]


def _listed_view(record_: RunRecord) -> dict[str, object]:
    """A run as a page of runs lists it: its record, with the first :data:`MAX_LISTED_ASSETS`
    selected assets and how many it selected. ``assetsComplete`` is present, false, only when
    the list leaves assets out."""
    chosen = record_.selection
    assets = list(chosen.assets)
    selection: dict[str, object] = {
        "assets": assets[:MAX_LISTED_ASSETS],
        "assetCount": len(assets),
        "start": None if chosen.start is None else chosen.start.isoformat(),
        "end": None if chosen.end is None else chosen.end.isoformat(),
        "checks": chosen.checks,
    }
    if len(assets) > MAX_LISTED_ASSETS:
        selection["assetsComplete"] = False
    return {**_record_view(record_), "selection": selection}


def is_terminal(state: str) -> bool:
    return RunState(state).terminal


def step_is_running(run: Run, step_id: str) -> bool:
    return run.steps[step_id].state == StepState.RUNNING


__all__ = [
    "CANCELLED_ATTEMPT",
    "CONTINUATION_REFUSED",
    "COORDINATOR_CANCELLED",
    "COORDINATOR_GAVE_UP",
    "LOST_ATTEMPT",
    "MAX_LISTED_ASSETS",
    "MAX_LOG_STEPS",
    "MAX_STEP_PARTITION_RANGES",
    "MAX_SUMMARY_FAILED_CHECKS",
    "MAX_TAIL_LINES",
    "STEP_DETAIL",
    "SEAT_LOST",
    "TOO_MANY_LEGS",
    "Continued",
    "Launcher",
    "Report",
    "RunParts",
    "RunConflict",
    "RunNotFound",
    "Starter",
    "Tick",
    "Waker",
    "abandon",
    "advance",
    "cancel",
    "execute_attempt",
    "bounded_tail",
    "followed_up_run_view",
    "list_view",
    "list_view_of",
    "load",
    "log_view",
    "logs_view",
    "partition_ranges",
    "publication_pool",
    "reconcile_coordinator",
    "reconcile_coordinators",
    "record",
    "report_cancelled",
    "report_lost",
    "report_too_many_legs",
    "run_parts",
    "run_view",
    "start_run",
    "step_piece",
    "steps_view",
    "waits",
]

_ = (RunCreated, datetime)
