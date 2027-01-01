"""Host-side orchestration over the in-memory ledger: starts, ticks, attempts, cancellation."""

import asyncio
import json
import re
from contextlib import nullcontext
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import anyio
import httpx
import pytest
from engine_fakes import Children, Coordinators
from test_warehouse_publication import COMMIT_FAULTS, FaultyClient, RetriedInsert

from segmentstream.engine import execution, orchestration, workflows
from segmentstream.engine import runtime as engine_runtime
from segmentstream.engine.core import (
    MAX_ERROR_CHARS,
    MAX_STEPS_PER_RUN,
    Asset,
    AttemptId,
    DailyCalendar,
    Graph,
    Job,
    Output,
    PlanError,
    RetryPolicy,
    Run,
    Selection,
    StepFailed,
    StepReady,
    StepRetryScheduled,
    StepStarted,
    StepSucceeded,
    plan,
)
from segmentstream.engine.ledger import Ledger, MemoryLedger, RunPage, RunRecord, RunSchedule
from segmentstream.engine.runner import StepOutcome, StepRequest
from segmentstream.engine.runtime import Runtime
from segmentstream.engine.service import create_app
from segmentstream.warehouse import _publication
from segmentstream.warehouse._errors import is_transient

NOW = datetime(2026, 1, 10, 9, 0, tzinfo=UTC)
#: The warehouse table the test steps commit into.
TARGET = "ss-test-workspace.bronze.a"


class Clock:
    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> datetime:
        return self.now


class ScriptedRunner:
    """Succeeds unless told otherwise; records every request."""

    def __init__(self) -> None:
        self.requests: list[StepRequest] = []
        self.fail_once: set[str] = set()
        self.crash: set[str] = set()

    async def run(self, request: StepRequest) -> StepOutcome:
        self.requests.append(request)
        if request.step.id in self.crash:
            raise RuntimeError("runner exploded")
        if request.step.id in self.fail_once:
            self.fail_once.discard(request.step.id)
            return StepOutcome(error="transient", retryable=True)
        return StepOutcome((Output(request.step.asset, f"acme.{request.step.asset}", 1),))


def graph() -> Graph:
    calendar = DailyCalendar(date(2026, 1, 1))
    return Graph(
        {
            "bronze/a": Asset(
                "bronze/a", "ingestion", calendar=calendar, retry=RetryPolicy(1, 10.0, 10.0, False)
            ),
            "silver/b": Asset("silver/b", "model", ("bronze/a",), calendar=calendar),
        },
        jobs={"daily": Job("daily", ("bronze/a", "silver/b"))},
    )


@pytest.fixture
def anyio_backend():
    return "asyncio"


def engine(graph_: Graph, **options) -> Runtime:
    """A runtime whose attempt workflows are faked by a :class:`Children`."""
    return Runtime(
        MemoryLedger(),
        ScriptedRunner(),
        graph_,
        clock=Clock(),
        workflow_status=Children(),
        **options,
    )


@pytest.fixture
def runtime():
    return engine(graph(), tick_seconds=5.0)


def children(runtime: Runtime) -> Children:
    fake = runtime.workflow_status
    assert isinstance(fake, Children)
    return fake


class Dispatched:
    """The attempts dispatched so far, as ``(run id, step id, attempt)``."""

    def __init__(self, fake: Children) -> None:
        self._fake = fake

    def _all(self) -> list[tuple[str, str, int]]:
        return [(run, step, attempt) for run, step, attempt, _ in self._fake.dispatched]

    def __getitem__(self, index):
        return self._all()[index]

    def __len__(self) -> int:
        return len(self._fake.dispatched)

    def __iter__(self):
        return iter(self._all())


async def started(runtime: Runtime, **selection):
    """Starts a run; returns it, its dispatched attempts and the launcher a tick takes."""
    starter = children(runtime).coordinators
    record = await orchestration.start_run(runtime, starter=starter, checks=True, **selection)
    return record, Dispatched(children(runtime)), children(runtime)


@pytest.mark.anyio
async def test_start_tick_execute_and_finish(runtime):
    record, launched, launch = await started(
        runtime, job="daily", assets=None, start=date(2026, 1, 1), end=date(2026, 1, 2)
    )
    assert children(runtime).coordinators.of(record.id) == [record.workflow_run_id]
    view = await orchestration.run_view(runtime, record.id)
    assert view["state"] == "running"
    assert [step["id"] for step in view["steps"]] == [
        "bronze/a@2026-01-01",
        "bronze/a@2026-01-02",
        "silver/b@2026-01-01",
        "silver/b@2026-01-02",
    ]

    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert tick.launched == ("bronze/a@2026-01-01", "bronze/a@2026-01-02")
    assert (tick.terminal, tick.sleep_seconds) == (False, 5.0)
    # A second tick launches nothing new: launches are recorded once.
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).launched == ()
    assert len(launched) == 2

    for _, step_id, attempt in list(launched):
        await orchestration.execute_attempt(runtime, record.id, step_id, attempt)
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert tick.launched == ("silver/b@2026-01-01", "silver/b@2026-01-02")
    for step_id in tick.launched:
        await orchestration.execute_attempt(runtime, record.id, step_id, 1)
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.state, tick.terminal) == ("succeeded", True)
    view = await orchestration.run_view(runtime, record.id)
    assert all(step["state"] == "succeeded" for step in view["steps"])
    assert view["steps"][0]["outputs"] == [
        {"name": "bronze/a", "table": "acme.bronze/a", "rows": 1}
    ]
    assert (await runtime.ledger.get_run(record.id)).state == "succeeded"
    index = await runtime.ledger.materializations(["bronze/a", "silver/b"])
    assert index.has_partition("bronze/a", "2026-01-02") and index.has_partition(
        "silver/b", "2026-01-01"
    )
    assert (await orchestration.list_view(runtime, RunPage(10)))[0]["state"] == "succeeded"


@pytest.mark.anyio
async def test_retry_waits_for_the_policy_then_relaunches(runtime):
    runtime.runner.fail_once.add("bronze/a@2026-01-01")
    record, launched, launch = await started(
        runtime, job=None, assets=["bronze/a"], start=date(2026, 1, 1), end=date(2026, 1, 1)
    )
    await orchestration.advance(runtime, record.id, launcher=launch)
    await orchestration.execute_attempt(runtime, record.id, "bronze/a@2026-01-01", 1)
    view = await orchestration.run_view(runtime, record.id)
    assert (view["steps"][0]["state"], view["steps"][0]["attempt"], view["steps"][0]["error"]) == (
        "retrying",
        2,
        "transient",
    )
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert tick.launched == () and tick.sleep_seconds == 5.0
    runtime.clock.now += timedelta(seconds=4)
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert tick.launched == () and 5.0 < tick.sleep_seconds <= 6.0 or tick.sleep_seconds == 5.0
    runtime.clock.now += timedelta(seconds=7)
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert tick.launched == ("bronze/a@2026-01-01",)
    assert launched[-1] == (record.id, "bronze/a@2026-01-01", 2)
    await orchestration.execute_attempt(runtime, record.id, "bronze/a@2026-01-01", 2)
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).state == "succeeded"
    assert [request.attempt for request in runtime.runner.requests] == [1, 2]


@pytest.mark.anyio
async def test_runner_crash_is_a_retryable_failure_and_stale_attempts_are_ignored(runtime):
    runtime.runner.crash.add("bronze/a@2026-01-01")
    record, _, launch = await started(
        runtime, job=None, assets=["bronze/a"], start=date(2026, 1, 1), end=date(2026, 1, 1)
    )
    await orchestration.advance(runtime, record.id, launcher=launch)
    await orchestration.execute_attempt(runtime, record.id, "bronze/a@2026-01-01", 1)
    view = await orchestration.run_view(runtime, record.id)
    assert view["steps"][0]["error"] == "RuntimeError: runner exploded"
    assert view["steps"][0]["state"] == "retrying"
    # A late report for attempt 1 is refused benignly and changes nothing.
    rejection = await orchestration.record(
        runtime, record.id, StepStarted(AttemptId("bronze/a@2026-01-01", 1), NOW)
    )
    assert rejection is not None and rejection.benign
    # Executing an attempt the run does not expect records nothing.
    await orchestration.execute_attempt(runtime, record.id, "bronze/a@2026-01-01", 1)
    assert len(runtime.runner.requests) == 1


@pytest.mark.anyio
async def test_cancel_and_unknown_runs(runtime):
    record, _, launch = await started(
        runtime, job="daily", assets=None, start=date(2026, 1, 1), end=date(2026, 1, 1)
    )
    await orchestration.advance(runtime, record.id, launcher=launch)
    assert await orchestration.cancel(runtime, record.id) is None
    view = await orchestration.run_view(runtime, record.id)
    assert view["state"] == "cancelled"
    assert {step["state"] for step in view["steps"]} == {"cancelled"}
    assert (await orchestration.cancel(runtime, record.id)) is not None
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert tick.terminal and tick.state == "cancelled"
    with pytest.raises(orchestration.RunNotFound):
        await orchestration.run_view(runtime, "nope")
    with pytest.raises(LookupError):
        await started(runtime, job="nope", assets=None, start=None, end=None)


@pytest.mark.anyio
async def test_record_retries_after_a_concurrent_append(runtime):
    record, _, launch = await started(
        runtime, job=None, assets=["bronze/a"], start=date(2026, 1, 1), end=date(2026, 1, 1)
    )
    ledger = runtime.ledger
    real_append = ledger.append
    calls = {"n": 0}

    async def flaky(run_id, expected_seq, events, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            return False
        return await real_append(run_id, expected_seq, events, **kwargs)

    ledger.append = flaky
    await orchestration.advance(runtime, record.id, launcher=launch)
    assert calls["n"] == 0
    rejection = await orchestration.record(
        runtime, record.id, StepStarted(AttemptId("bronze/a@2026-01-01", 1), NOW)
    )
    assert rejection is None and calls["n"] == 2
    assert (await orchestration.run_view(runtime, record.id))["steps"][0]["state"] == "running"

    async def never(run_id, expected_seq, events, **kwargs):
        return False

    ledger.append = never
    with pytest.raises(orchestration.RunConflict):
        await orchestration.cancel(runtime, record.id)


@pytest.mark.anyio
async def test_pools_limit_concurrent_launches_and_logs_are_kept():
    calendar = DailyCalendar(date(2026, 1, 1))
    pooled = Graph(
        {"bronze/p": Asset("bronze/p", "ingestion", calendar=calendar, pool="api")},
        pool_limits={"api": 1},
    )
    runtime = engine(pooled, tick_seconds=6.0)
    runner = runtime.runner
    record, launched, launch = await started(
        runtime, job=None, assets=["bronze/p"], start=date(2026, 1, 1), end=date(2026, 1, 3)
    )
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert tick.launched == ("bronze/p@2026-01-01",)
    assert tick.sleep_seconds == 2.0, "a full pool shortens the tick"
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).launched == ()
    runner.last_log = type("Log", (), {"lines": ("INFO pulled day 1",)})()
    await orchestration.execute_attempt(runtime, record.id, "bronze/p@2026-01-01", 1)
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert tick.launched == ("bronze/p@2026-01-02",)
    log = await orchestration.log_view(runtime, record.id, "bronze/p@2026-01-01")
    assert log == {
        "runId": record.id,
        "stepId": "bronze/p@2026-01-01",
        "attempt": 1,
        "tail": "INFO pulled day 1",
        "complete": True,
    }
    assert (await orchestration.log_view(runtime, record.id, "bronze/p@2026-01-03"))["tail"] == ""
    with pytest.raises(orchestration.RunNotFound):
        await orchestration.log_view(runtime, record.id, "nope")


DAY = "bronze/a@2026-01-01"
POOLED = ("bronze/p@2026-01-01", "bronze/p@2026-01-02", "bronze/p@2026-01-03")


def one_day() -> dict:
    return dict(job=None, assets=["bronze/a"], start=date(2026, 1, 1), end=date(2026, 1, 1))


def pooled(seats: int, *, retries: int = 1) -> Graph:
    calendar = DailyCalendar(date(2026, 1, 1))
    return Graph(
        {
            "bronze/p": Asset(
                "bronze/p",
                "ingestion",
                calendar=calendar,
                pool="api",
                retry=RetryPolicy(retries, 10.0, 10.0, False),
            )
        },
        pool_limits={"api": seats},
    )


def days(asset: str, first: int, last: int) -> dict:
    return dict(job=None, assets=[asset], start=date(2026, 1, first), end=date(2026, 1, last))


async def step_view(runtime: Runtime, run_id: str, step_id: str = DAY) -> dict:
    view = await orchestration.run_view(runtime, run_id)
    return next(step for step in view["steps"] if step["id"] == step_id)


# ---- attempts that report their own loss -----------------------------------------------------


@pytest.mark.anyio
async def test_a_launch_lost_before_it_started_is_retried_and_succeeds(runtime):
    """The attempt workflow died before recording its start and reported the loss."""
    record, launched, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    child = children(runtime).child(DAY, 1)
    assert await runtime.ledger.launches(record.id) == {(DAY, 1): child}

    report = await orchestration.report_lost(runtime, record.id, DAY, 1, "FatalError: stopped")
    assert report is not None and report.outcome == "lost"
    assert report.seq == (await orchestration.run_view(runtime, record.id))["events"]
    step = await step_view(runtime, record.id)
    assert (step["state"], step["attempt"], step["failures"]) == ("retrying", 2, 1)
    assert step["error"] == "lost attempt: FatalError: stopped"
    assert [(a["attempt"], a["outcome"], a["startedAt"]) for a in step["attempts"]] == [
        (1, "failed", None)
    ]
    # Reporting the same attempt again records nothing: it is no longer the current one.
    assert await orchestration.report_lost(runtime, record.id, DAY, 1, "again") is None

    runtime.clock.now += timedelta(seconds=11)
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).launched == (DAY,)
    assert launched[-1] == (record.id, DAY, 2)
    report = await orchestration.execute_attempt(runtime, record.id, DAY, 2)
    assert report is not None and report.outcome == "succeeded"
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.state, tick.terminal) == ("succeeded", True)


@pytest.mark.anyio
async def test_lost_attempts_past_the_policy_fail_the_run_visibly(runtime):
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    await orchestration.report_lost(runtime, record.id, DAY, 1, "gone")
    runtime.clock.now += timedelta(seconds=11)
    await orchestration.advance(runtime, record.id, launcher=launch)
    await orchestration.report_lost(runtime, record.id, DAY, 2, "gone again")
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.state, tick.terminal) == ("failed", True)
    step = await step_view(runtime, record.id)
    assert (step["state"], step["failures"], step["error"]) == (
        "failed",
        2,
        "lost attempt: gone again",
    )
    assert (await runtime.ledger.get_run(record.id)).state == "failed"


@pytest.mark.anyio
async def test_an_attempt_whose_final_write_fails_is_reported_lost_and_retried(runtime):
    """The work ran, but its outcome never reached the ledger; the retry runs it again."""
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    ledger = runtime.ledger
    real_append = ledger.append

    async def unreachable_for_outcomes(run_id, expected_seq, events, **kwargs):
        if any(type(event).__name__ == "StepSucceeded" for event in events):
            raise ConnectionError("ledger unreachable")
        return await real_append(run_id, expected_seq, events, **kwargs)

    ledger.append = unreachable_for_outcomes
    with pytest.raises(ConnectionError):
        await orchestration.execute_attempt(runtime, record.id, DAY, 1)
    ledger.append = real_append
    assert (await step_view(runtime, record.id))["state"] == "running"
    report = await orchestration.report_lost(
        runtime, record.id, DAY, 1, "ConnectionError: ledger unreachable"
    )
    assert report is not None
    step = await step_view(runtime, record.id)
    assert (step["state"], step["attempt"]) == ("retrying", 2)
    assert step["error"] == "lost attempt: ConnectionError: ledger unreachable"
    runtime.clock.now += timedelta(seconds=11)
    await orchestration.advance(runtime, record.id, launcher=launch)
    await orchestration.execute_attempt(runtime, record.id, DAY, 2)
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).state == "succeeded"
    assert [request.attempt for request in runtime.runner.requests] == [1, 2]


# ---- the backstop: the runtime's word on attempts whose report is missing ---------------------


@pytest.mark.anyio
async def test_a_tick_records_an_attempt_whose_workflow_ended_without_an_outcome(runtime):
    """No report ever came; the runtime says the running attempt's workflow failed or completed."""
    fake = children(runtime)
    record, _, launch = await started(runtime, **days("bronze/a", 1, 2))
    first, second = "bronze/a@2026-01-01", "bronze/a@2026-01-02"
    await orchestration.advance(runtime, record.id, launcher=launch)
    for step_id in (first, second):
        await orchestration.record(runtime, record.id, StepStarted(AttemptId(step_id, 1), NOW))
    fake.asked.clear()
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.lost, tick.redispatched) == ((), ())
    assert sorted(fake.asked) == sorted([fake.child(first, 1), fake.child(second, 1)])
    # A tick woken by a report asks nothing.
    fake.asked.clear()
    tick = await orchestration.advance(runtime, record.id, launcher=launch, reconcile=False)
    assert (tick.lost, fake.asked) == ((), [])
    # An unreachable status reconciles nothing; a failed or completed one with no outcome is a
    # lost attempt.
    fake.status[fake.child(first, 1)] = "unreachable"
    fake.status[fake.child(second, 1)] = "failed"
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).lost == (second,)
    step = await step_view(runtime, record.id, second)
    assert (step["state"], step["attempt"]) == ("retrying", 2)
    assert step["error"] == (
        f"lost attempt: attempt workflow {fake.child(second, 1)} is failed without an outcome"
    )
    fake.status[fake.child(first, 1)] = "completed"
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).lost == (first,)
    # The retries are launched and succeed; finished steps are never asked about again.
    runtime.clock.now += timedelta(seconds=11)
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert sorted(tick.launched) == [first, second]
    for step_id in (first, second):
        await orchestration.execute_attempt(runtime, record.id, step_id, 2)
    fake.asked.clear()
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.state, tick.terminal, fake.asked) == ("succeeded", True, [])


@pytest.mark.anyio
async def test_a_workflow_that_ended_without_starting_its_attempt_is_dispatched_again(runtime):
    """Its worker never started the attempt: it is dispatched again, under a new workflow."""
    fake = children(runtime)
    record, launched, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    gone = fake.child(DAY, 1)
    fake.status[gone] = "completed"
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.redispatched, tick.lost) == ((DAY,), ())
    again = fake.dispatched[-1][3]
    assert again != gone and await runtime.ledger.launches(record.id) == {(DAY, 1): again}
    await orchestration.execute_attempt(runtime, record.id, DAY, 1)
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).state == "succeeded"
    assert [request.attempt for request in runtime.runner.requests] == [1]


@pytest.mark.anyio
async def test_the_backstop_fails_the_run_once_lost_attempts_exhaust_the_policy(runtime):
    fake = children(runtime)
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    fake.status[fake.child(DAY, 1)] = "failed"
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).lost == (DAY,)
    runtime.clock.now += timedelta(seconds=11)
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).launched == (DAY,)
    fake.status[fake.child(DAY, 2)] = "failed"
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.lost, tick.state, tick.terminal) == ((DAY,), "failed", True)
    assert (await step_view(runtime, record.id))["error"].startswith("lost attempt: ")


@pytest.mark.anyio
async def test_a_cancelled_attempt_workflow_fails_its_step_for_good_and_keeps_its_seat():
    """Cancelling a workflow leaves the step it executes running; never retry or seat over it.

    Review round 2: the seat stays held past the run's end, until its lease proves the worker
    stopped, so a one-seat pool admits no other run before then and admits one after.
    """
    runtime = engine(pooled(1), tick_seconds=6.0, lease_seconds=60.0)
    fake = children(runtime)
    record, launched, launch = await started(runtime, **days("bronze/p", 1, 1))
    first, second = POOLED[0], POOLED[1]
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).launched == (first,)
    await orchestration.record(runtime, record.id, StepStarted(AttemptId(first, 1), NOW))
    fake.status[fake.child(first, 1)] = "cancelled"
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.cancelled, tick.lost, tick.state, tick.terminal) == ((first,), (), "failed", True)
    step = await step_view(runtime, record.id, first)
    assert (step["state"], step["attempt"], step["failures"]) == ("failed", 1, 1)
    assert (
        step["error"] == f"attempt cancelled: attempt workflow {fake.child(first, 1)} was cancelled"
    )
    # Its step's late outcome changes nothing.
    late = await orchestration.record(
        runtime, record.id, StepSucceeded(AttemptId(first, 1), (), NOW)
    )
    assert late is not None
    assert runtime.ledger.leases(runtime.clock()) == {(record.id, first, 1): "api"}
    other, _, _ = await started(runtime, **days("bronze/p", 2, 2))
    assert (await orchestration.advance(runtime, other.id, launcher=launch)).launched == ()
    runtime.clock.now += timedelta(seconds=61)
    assert (await orchestration.advance(runtime, other.id, launcher=launch)).launched == (second,)
    assert [step for _, step, _ in launched] == [first, second], "no attempt over the cancelled one"


# ---- the execution contract: at-least-once steps, exactly-once outcomes --------------------


class GatedRunner:
    """Stages an attempt's output, then commits it into one target inside the publish fence.

    ``gates`` hold an attempt while it stages, before its fence; ``holds`` hold it inside the
    fence, in the middle of its commit. ``target`` records whose output each step's target
    holds; ``writes`` every commit, in order.
    """

    def __init__(self) -> None:
        self.gates: dict[tuple[str, int], asyncio.Event] = {}
        self.holds: dict[tuple[str, int], asyncio.Event] = {}
        self.target: dict[str, int] = {}
        self.writes: list[tuple[str, int]] = []
        self.committing: set[tuple[str, int]] = set()

    async def run(self, request: StepRequest) -> StepOutcome:
        key = (request.step.id, request.attempt)
        gate = self.gates.get(key)
        if gate is not None:
            await gate.wait()
        publish = getattr(request, "publish", None)
        async with publish(TARGET) if publish is not None else nullcontext():
            self.committing.add(key)
            hold = self.holds.get(key)
            if hold is not None:
                await hold.wait()
            self.target[request.step.id] = request.attempt
            self.writes.append(key)
        return StepOutcome((Output(request.step.asset, f"acme.{request.step.asset}", 1),))


async def running(runtime: Runtime, run_id: str, step_id: str = DAY) -> None:
    while (await step_view(runtime, run_id, step_id))["state"] != "running":
        await asyncio.sleep(0)


@pytest.mark.anyio
async def test_a_superseded_worker_stops_before_its_write(runtime):
    """Round 2, review 1: a redelivery failed the attempt step while the first delivery ran.

    The loss is retried, as it must be; the first worker, still running, finds at its final
    write that the run has moved on, and writes and records nothing, so it never writes after
    the newer attempt's recorded success.
    """
    runner = GatedRunner()
    runtime.runner = runner
    runner.gates[(DAY, 1)] = asyncio.Event()
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    first = asyncio.create_task(orchestration.execute_attempt(runtime, record.id, DAY, 1))
    await running(runtime, record.id)
    lost = await orchestration.report_lost(
        runtime, record.id, DAY, 1, "FatalError: Step exceeded max retries (1 retry)"
    )
    assert lost is not None
    runtime.clock.now += timedelta(seconds=11)
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).launched == (DAY,)
    report = await orchestration.execute_attempt(runtime, record.id, DAY, 2)
    assert report is not None and report.outcome == "succeeded"
    runner.gates[(DAY, 1)].set()
    assert await first is None
    assert runner.writes == [(DAY, 2)], "the superseded worker wrote nothing"
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).state == "succeeded"
    attempts = (await step_view(runtime, record.id))["attempts"]
    assert [(a["attempt"], a["outcome"]) for a in attempts] == [(1, "failed"), (2, "succeeded")]


@pytest.mark.anyio
async def test_a_stale_attempt_that_stalled_before_its_commit_never_publishes_after_its_successor(
    runtime,
):
    """Round 3, review 1: publication order 2 then 1 cannot happen.

    Attempt 1 is past the point where the old fence checked, still staging, when it is declared
    lost; attempt 2 publishes and records success; attempt 1 resumes. The check happens inside
    the step's publication lock, at the commit, so attempt 1 sees it is superseded and writes
    nothing, and the target holds attempt 2's output.
    """
    runner = GatedRunner()
    runtime.runner = runner
    runner.gates[(DAY, 1)] = asyncio.Event()
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    first = asyncio.create_task(orchestration.execute_attempt(runtime, record.id, DAY, 1))
    await running(runtime, record.id)
    await orchestration.report_lost(runtime, record.id, DAY, 1, "stalled while staging")
    runtime.clock.now += timedelta(seconds=11)
    await orchestration.advance(runtime, record.id, launcher=launch)
    assert (await orchestration.execute_attempt(runtime, record.id, DAY, 2)).outcome == "succeeded"
    runner.gates[(DAY, 1)].set()
    assert await first is None
    assert (runner.target, runner.writes) == ({DAY: 2}, [(DAY, 2)])


@pytest.mark.anyio
async def test_a_stale_attempt_in_the_middle_of_its_commit_publishes_before_its_successor(runtime):
    """Round 3, review 1: an attempt that checked and holds the lock finishes its commit first.

    Its successor waits for the step's publication lock, then commits over it, so the final
    content is the newest attempt's; the stale one records nothing.
    """
    runner = GatedRunner()
    runtime.runner = runner
    runner.holds[(DAY, 1)] = asyncio.Event()
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    first = asyncio.create_task(orchestration.execute_attempt(runtime, record.id, DAY, 1))
    while (DAY, 1) not in runner.committing:
        await asyncio.sleep(0)
    await orchestration.report_lost(runtime, record.id, DAY, 1, "stalled while committing")
    runtime.clock.now += timedelta(seconds=11)
    await orchestration.advance(runtime, record.id, launcher=launch)
    second = asyncio.create_task(orchestration.execute_attempt(runtime, record.id, DAY, 2))
    for _ in range(100):
        await asyncio.sleep(0)
    assert not second.done() and runner.writes == [], "the successor waits for the commit"
    runner.holds[(DAY, 1)].set()
    assert await first is None
    assert (await second).outcome == "succeeded"
    assert (runner.target, runner.writes) == ({DAY: 2}, [(DAY, 1), (DAY, 2)])
    attempts = (await step_view(runtime, record.id))["attempts"]
    assert [(a["attempt"], a["outcome"]) for a in attempts] == [(1, "failed"), (2, "succeeded")]


class Jobs:
    """BigQuery as the engine meets it: jobs by id that run on, whatever becomes of their worker."""

    def __init__(self) -> None:
        self.done: dict[str, asyncio.Event] = {}
        self.held: set[str] = set()
        self.target: dict[str, int] = {}
        self.submitted: list[str] = []
        self._writes: dict[str, tuple[str, int]] = {}

    def submit(self, job_id: str, step_id: str, attempt: int) -> None:
        self.done[job_id] = asyncio.Event()
        self.submitted.append(job_id)
        self._writes[job_id] = (step_id, attempt)
        if job_id not in self.held:
            self.finish(job_id)

    def finish(self, job_id: str) -> None:
        step_id, attempt = self._writes.pop(job_id)
        self.target[step_id] = attempt
        self.done[job_id].set()

    async def wait(self, job_id: str) -> None:
        if job_id in self.done:
            await self.done[job_id].wait()


class JobsRunner:
    """Commits through the publication's job protocol, as the BigQuery warehouse does."""

    def __init__(self) -> None:
        self.warehouse = Jobs()
        self.submitting: set[tuple[str, int]] = set()

    async def run(self, request: StepRequest) -> StepOutcome:
        async with request.publish(TARGET) as publication:
            for job_id, _location in publication.prior:
                await self.warehouse.wait(job_id)
            job_id = await publication.next_id("EU")
            self.warehouse.submit(job_id, request.step.id, request.attempt)
            self.submitting.add((request.step.id, request.attempt))
            await self.warehouse.wait(job_id)
            publication.ended(job_id)
        return StepOutcome((Output(request.step.asset, f"acme.{request.step.asset}", 1),))


@pytest.mark.anyio
async def test_a_job_that_outlives_its_worker_delays_the_next_attempts_commit(runtime):
    """Round 4, review 2: attempt 1's job runs on after its worker died at the function limit.

    The lock it held is gone, but the job it recorded is not: attempt 2 waits until that job
    has ended before committing, so the target ends with attempt 2's output.
    """
    runner = JobsRunner()
    runtime.runner = runner
    warehouse = runner.warehouse
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    surviving = orchestration.publish_job_id(record.id, DAY, 1, 0)
    warehouse.held.add(surviving)
    first = asyncio.create_task(orchestration.execute_attempt(runtime, record.id, DAY, 1))
    while (DAY, 1) not in runner.submitting:
        await asyncio.sleep(0)
    first.cancel()  # the function limit: the worker stops, its job does not
    with pytest.raises(asyncio.CancelledError):
        await first
    await orchestration.report_lost(runtime, record.id, DAY, 1, "function stopped")
    runtime.clock.now += timedelta(seconds=11)
    await orchestration.advance(runtime, record.id, launcher=launch)
    second = asyncio.create_task(orchestration.execute_attempt(runtime, record.id, DAY, 2))
    for _ in range(100):
        await asyncio.sleep(0)
    assert not second.done() and warehouse.submitted == [surviving], "it waits for the old job"
    warehouse.finish(surviving)
    assert (await second).outcome == "succeeded"
    newer = orchestration.publish_job_id(record.id, DAY, 2, 0)
    assert warehouse.submitted == [surviving, newer] and warehouse.target == {DAY: 2}
    assert runtime.ledger._publish_jobs == {
        (record.id, DAY, 1, 0): (surviving, "EU"),
        (record.id, DAY, 2, 0): (newer, "EU"),
    }


@pytest.mark.anyio
async def test_an_attempt_superseded_inside_its_fence_registers_and_submits_nothing(runtime):
    """Round 5, finding 1: each registration judges the run afresh under the fence's lock.

    Attempt 1 enters publication while current, then pauses; the run moves on to attempt 2.
    Its next registration is refused, so it submits nothing, and attempt 2 commits.
    """
    entered, resume = asyncio.Event(), asyncio.Event()
    submitted: list[tuple[int, str]] = []

    class Runner:
        async def run(self, request: StepRequest) -> StepOutcome:
            async with request.publish(TARGET) as publication:
                if request.attempt == 1:
                    entered.set()
                    await resume.wait()
                job_id = await publication.next_id("EU")
                submitted.append((request.attempt, job_id))
                publication.ended(job_id)
            return StepOutcome((Output(request.step.asset, f"acme.{request.step.asset}", 1),))

    runtime.runner = Runner()
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    first = asyncio.create_task(orchestration.execute_attempt(runtime, record.id, DAY, 1))
    await entered.wait()
    await orchestration.report_lost(runtime, record.id, DAY, 1, "function stopped")
    runtime.clock.now += timedelta(seconds=11)
    await orchestration.advance(runtime, record.id, launcher=launch)
    resume.set()
    assert await first is None and submitted == [], "attempt 1 submitted nothing"
    assert runtime.ledger._publish_jobs == {}, "and registered nothing"
    assert (await orchestration.execute_attempt(runtime, record.id, DAY, 2)).outcome == "succeeded"
    newer = orchestration.publish_job_id(record.id, DAY, 2, 0)
    assert submitted == [(2, newer)]
    assert runtime.ledger._publish_jobs == {(record.id, DAY, 2, 0): (newer, "EU")}


@pytest.mark.anyio
async def test_a_step_that_commits_in_process_records_no_publication_jobs(runtime):
    """Nothing it writes outlives it, so it names, records and waits for no warehouse jobs."""
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    assert (await orchestration.execute_attempt(runtime, record.id, DAY, 1)).outcome == "succeeded"
    assert runtime.ledger._publish_jobs == {}


def test_publish_job_ids_are_deterministic_and_fit_bigquery():
    first = orchestration.publish_job_id("run/with odd:chars", "bronze/a@2026-01-01", 3, 2)
    assert first == orchestration.publish_job_id("run/with odd:chars", "bronze/a@2026-01-01", 3, 2)
    assert re.fullmatch(r"[A-Za-z0-9_-]{1,1024}", first) and first.endswith("_a3_m2")
    assert first != orchestration.publish_job_id("run/with odd:chars", "bronze/a@2026-01-02", 3, 2)


@pytest.mark.anyio
async def test_a_worker_stops_before_its_write_when_its_run_ended(runtime):
    runner = GatedRunner()
    runtime.runner = runner
    runner.gates[(DAY, 1)] = asyncio.Event()
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    worker = asyncio.create_task(orchestration.execute_attempt(runtime, record.id, DAY, 1))
    await running(runtime, record.id)
    assert (
        await orchestration.abandon(
            runtime, record.id, "FatalError: ticks failed", coordinator=record.workflow_run_id
        )
        is None
    )
    runner.gates[(DAY, 1)].set()
    assert await worker is None and runner.writes == []
    nothing = await MemoryLedger().materializations(["bronze/a"])
    assert await runtime.ledger.materializations(["bronze/a"]) == nothing


@pytest.mark.anyio
async def test_only_an_outcome_its_worker_recorded_frees_a_seat_early():
    """Round 2, review 2: a seat whose worker's stop is unknown waits for its lease."""
    runtime = engine(pooled(1), tick_seconds=6.0, lease_seconds=60.0)
    record, _, launch = await started(runtime, **days("bronze/p", 1, 1))
    await orchestration.advance(runtime, record.id, launcher=launch)
    assert await orchestration.execute_attempt(runtime, record.id, POOLED[0], 1) is not None
    assert runtime.ledger.leases(runtime.clock()) == {}, "its worker recorded the outcome"
    # Lost, refused or abandoned: nothing proves the worker stopped, so the seat waits.
    lost, _, _ = await started(runtime, **days("bronze/p", 2, 2))
    await orchestration.advance(runtime, lost.id, launcher=launch)
    await orchestration.report_lost(runtime, lost.id, POOLED[1], 1, "gone")
    assert (
        await orchestration.abandon(
            runtime, lost.id, "FatalError: ticks failed", coordinator=lost.workflow_run_id
        )
        is None
    )
    assert runtime.ledger.leases(runtime.clock()) == {(lost.id, POOLED[1], 1): "api"}
    runtime.clock.now += timedelta(seconds=61)
    refused, _, _ = await started(runtime, **days("bronze/p", 3, 3))
    await orchestration.advance(runtime, refused.id, launcher=launch)
    assert await orchestration.cancel(runtime, refused.id) is None
    assert await orchestration.execute_attempt(runtime, refused.id, POOLED[2], 1) is None
    assert runtime.ledger.leases(runtime.clock()) == {(refused.id, POOLED[2], 1): "api"}


@pytest.mark.anyio
async def test_a_recovered_launch_waits_for_a_seat_before_it_is_dispatched_again():
    """Round 2, review 3: dispatching again goes through the claim, which a full pool defers."""
    runtime = engine(pooled(1), tick_seconds=6.0, lease_seconds=30.0)
    fake = children(runtime)
    fake.dispatch_error = ConnectionError("queue unavailable")
    first, _, launch = await started(runtime, **days("bronze/p", 1, 1))
    assert (await orchestration.advance(runtime, first.id, launcher=launch)).launched == ()
    # The seat's (abbreviated) lease runs out, and another run takes the pool's only seat.
    runtime.clock.now += timedelta(seconds=31)
    other, _, _ = await started(runtime, **days("bronze/p", 2, 2))
    assert (await orchestration.advance(runtime, other.id, launcher=launch)).launched == (
        POOLED[1],
    )
    # The first run's workflow never existed; the pool is full, so its dispatch waits.
    tick = await orchestration.advance(runtime, first.id, launcher=launch)
    assert (tick.redispatched, tick.sleep_seconds) == ((), 2.0)
    assert [step for _, step, _, _ in fake.dispatched] == [POOLED[1]]
    # The other worker records its outcome and frees the seat: the first is dispatched, seated.
    await orchestration.execute_attempt(runtime, other.id, POOLED[1], 1)
    tick = await orchestration.advance(runtime, first.id, launcher=launch)
    assert tick.redispatched == (POOLED[0],)
    assert runtime.ledger.leases(runtime.clock()) == {(first.id, POOLED[0], 1): "api"}
    assert await orchestration.execute_attempt(runtime, first.id, POOLED[0], 1) is not None


@pytest.mark.anyio
async def test_a_worker_whose_seat_is_gone_in_a_full_pool_starts_nothing():
    """Round 2, review 3: the worker renews its seat on admission, or does not start."""
    runtime = engine(pooled(1), tick_seconds=6.0, lease_seconds=30.0)
    fake = children(runtime)
    first, _, launch = await started(runtime, **days("bronze/p", 1, 1))
    await orchestration.advance(runtime, first.id, launcher=launch)
    gone = fake.child(POOLED[0], 1)
    runtime.clock.now += timedelta(seconds=31)
    other, _, _ = await started(runtime, **days("bronze/p", 2, 2))
    await orchestration.advance(runtime, other.id, launcher=launch)
    # The first workflow comes to run its attempt with its seat gone and the pool full.
    assert await orchestration.execute_attempt(runtime, first.id, POOLED[0], 1) is None
    assert (await step_view(runtime, first.id, POOLED[0]))["state"] == "ready"
    assert runtime.runner.requests == []
    # Its workflow completed without starting the attempt: it is dispatched again under a new
    # id once the seat is free.
    fake.status[gone] = "completed"
    assert (await orchestration.advance(runtime, first.id, launcher=launch)).redispatched == ()
    await orchestration.execute_attempt(runtime, other.id, POOLED[1], 1)
    assert (await orchestration.advance(runtime, first.id, launcher=launch)).redispatched == (
        POOLED[0],
    )
    assert fake.dispatched[-1][3] != gone
    assert await orchestration.execute_attempt(runtime, first.id, POOLED[0], 1) is not None


@pytest.mark.anyio
async def test_a_claim_from_a_snapshot_the_run_has_moved_past_records_nothing():
    """Round 2, review 4: a claim checks the attempt is still as its snapshot saw it."""
    runtime = engine(pooled(1), tick_seconds=6.0)
    record, _, _ = await started(runtime, **days("bronze/p", 1, 1))
    _, snapshot = await orchestration.load(runtime, record.id)
    assert (
        await orchestration.abandon(
            runtime, record.id, "FatalError: ticks failed", coordinator=record.workflow_run_id
        )
        is None
    )
    claim = await orchestration._claim(runtime, snapshot, POOLED[0], 1, "wattempt_late")
    assert claim.outcome == "stale"
    assert await runtime.ledger.launches(record.id) == {}
    assert runtime.ledger.leases(runtime.clock()) == {}


def test_ledger_transactions_outlast_the_deployed_role_limits():
    """Round 4, review 1: the role's short limits would end a commit's transaction early."""
    from segmentstream.engine import limits

    database = (
        Path(__file__).resolve().parents[3]
        / "apps/backend-next/src/workspaces/core/ontology-database.ts"
    ).read_text()
    deployed = {
        name: float(seconds)
        for name, seconds in re.findall(r'ONTOLOGY_APP_(\w+) = "(\d+)s";', database)
    }
    assert set(deployed) == {
        "STATEMENT_TIMEOUT",
        "LOCK_TIMEOUT",
        "IDLE_IN_TRANSACTION_SESSION_TIMEOUT",
    }, "the role's limits changed: check the ledger's transaction limits against them"
    assert limits.TRANSACTION_LIMIT_SECONDS > max(deployed.values())
    assert limits.TRANSACTION_LIMIT_SECONDS > limits.FUNCTION_MAX_DURATION_SECONDS


def test_a_seat_outlives_the_longest_function_invocation():
    """The lease proves a worker stopped only while it is longer than any invocation runs."""
    bundle = (
        Path(__file__).resolve().parents[3]
        / "apps/backend-next/src/applications/adapters/vercel/workspace-bundle.ts"
    ).read_text()
    found = re.search(r"PIPELINE_MAX_DURATION_SECONDS = (\d+);", bundle)
    assert found is not None, "the deployment's pipeline duration moved"
    configured = float(found.group(1))
    assert engine_runtime.FUNCTION_MAX_DURATION_SECONDS == configured
    assert engine_runtime.DEFAULT_LEASE_SECONDS > configured
    assert Runtime(MemoryLedger(), ScriptedRunner(), graph()).lease_seconds > configured


# ---- launches under run ids the engine claims ----------------------------------------------


@pytest.mark.anyio
async def test_two_ticks_recovering_one_attempt_dispatch_it_once(runtime):
    """Round 3, review 2: recovery claims swap the workflow the tick saw, or do nothing.

    Two ticks see the attempt's workflow completed without starting it and both claim a new
    one; exactly one swap lands, the other dispatches nothing, and the run completes.
    """
    fake = children(runtime)
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    gone = fake.child(DAY, 1)
    fake.status[gone] = "completed"
    ticks = await asyncio.gather(
        orchestration.advance(runtime, record.id, launcher=launch),
        orchestration.advance(runtime, record.id, launcher=launch),
    )
    assert sorted(len(tick.redispatched) for tick in ticks) == [0, 1]
    [again] = [child for _, _, _, child in fake.dispatched[1:]]
    assert await runtime.ledger.launches(record.id) == {(DAY, 1): again}
    await orchestration.execute_attempt(runtime, record.id, DAY, 1)
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.state, tick.lost) == ("succeeded", ())


@pytest.mark.anyio
async def test_the_backstop_acts_only_on_the_workflow_the_launch_records_now(runtime):
    """A status read before another tick dispatched the attempt again records no loss."""
    fake = children(runtime)
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    observed = fake.child(DAY, 1)
    _, snapshot = await orchestration.load(runtime, record.id)
    replaced = await orchestration._claim(
        runtime, snapshot, DAY, 1, "wattempt_newer", replacing=observed
    )
    assert replaced.claimed
    # A tick that read the old workflow as failed acts on it, but the launch has moved on.
    outcome = await orchestration._follow_up(
        runtime,
        snapshot,
        launch,
        (DAY, 1, snapshot.steps[DAY].state, observed),
        "failed",
        orchestration._Budget(1),
    )
    assert outcome is None
    cancelled = await orchestration.report_cancelled(runtime, record.id, DAY, 1, observed)
    assert cancelled is None
    assert (await step_view(runtime, record.id))["state"] == "ready"
    stale = await orchestration._claim(
        runtime, snapshot, DAY, 1, "wattempt_late", replacing=observed
    )
    assert stale.outcome == "stale" and fake.dispatched == [(record.id, DAY, 1, observed)]


@pytest.mark.anyio
async def test_a_dispatch_that_raised_after_starting_its_workflow_starts_nothing_twice(runtime):
    """A start that raised may have dispatched; the claim stays and the run goes on."""
    fake = children(runtime)
    fake.dispatch_error, fake.created_before_error = ConnectionError("queue timed out"), True
    record, launched, launch = await started(runtime, **one_day())
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.launched, tick.lost) == ((), ())
    assert (await step_view(runtime, record.id))["state"] == "ready"
    # The workflow exists and runs: reconciling ticks leave it alone.
    for _ in range(2):
        tick = await orchestration.advance(runtime, record.id, launcher=launch)
        assert (tick.launched, tick.lost, tick.redispatched) == ((), (), ())
    assert list(launched) == [(record.id, DAY, 1)]
    await orchestration.execute_attempt(runtime, record.id, DAY, 1)
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).state == "succeeded"
    assert [request.attempt for request in runtime.runner.requests] == [1]


@pytest.mark.anyio
async def test_a_launch_interrupted_before_its_dispatch_is_dispatched_under_its_claimed_id(
    runtime,
):
    """The claim landed and the tick died before dispatching; nothing is wedged."""
    fake = children(runtime)
    record, launched, launch = await started(runtime, **one_day())
    _, snapshot = await orchestration.load(runtime, record.id)
    claim = await orchestration._claim(runtime, snapshot, DAY, 1, "wattempt_claimed")
    assert claim.claimed
    # A later tick finds the attempt launched already and does not launch it again...
    tick = await orchestration.advance(runtime, record.id, launcher=launch, reconcile=False)
    assert (tick.launched, list(launched)) == ((), [])
    # ...and a reconciling one hears the workflow does not exist, and dispatches it.
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert tick.redispatched == (DAY,)
    assert fake.dispatched == [(record.id, DAY, 1, "wattempt_claimed")]
    # Created but not started: dispatched again under the same id, which starts nothing twice.
    fake.status["wattempt_claimed"] = "pending"
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).redispatched == (DAY,)
    assert {child for *_, child in fake.dispatched} == {"wattempt_claimed"}
    fake.status["wattempt_claimed"] = "running"
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).redispatched == ()
    await orchestration.execute_attempt(runtime, record.id, DAY, 1)
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).state == "succeeded"


@pytest.mark.anyio
async def test_a_launch_recorded_before_claimed_ids_is_never_asked_about(runtime):
    fake = children(runtime)
    record, _, launch = await started(runtime, **one_day())
    runtime.ledger.record_legacy_launch(record.id, DAY, 1)
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.launched, tick.redispatched, fake.asked, fake.dispatched) == ((), (), [], [])


@pytest.mark.anyio
async def test_a_stale_tick_never_takes_a_seat_for_an_attempt_launched_already():
    """Claiming the launch and its seat is one write, so a stale snapshot takes no seat."""
    runtime = engine(pooled(1), tick_seconds=6.0, lease_seconds=60.0)
    fake = children(runtime)
    record, _, launch = await started(runtime, **days("bronze/p", 1, 1))
    first = POOLED[0]
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).launched == (first,)
    _, stale = await orchestration.load(runtime, record.id)
    await orchestration.report_lost(runtime, record.id, first, 1, "gone")
    held = {(record.id, first, 1): "api"}
    assert runtime.ledger.leases(runtime.clock()) == held, "a lost worker may still run"
    # A duplicate tick acting on its stale snapshot, and on launches read before the first tick
    # claimed, finds attempt 1 launched when it claims: it takes no seat.
    launched, waiting, _ = await orchestration._launch_ready(
        runtime, stale, fake, {}, orchestration._Budget(runtime.launches_per_tick)
    )
    assert (launched, waiting, runtime.ledger.leases(runtime.clock())) == ([], False, held)
    # Once the lost attempt's lease proves its worker stopped, the seat is another run's.
    other, _, _ = await started(runtime, **days("bronze/p", 2, 2))
    assert (await orchestration.advance(runtime, other.id, launcher=launch)).launched == ()
    runtime.clock.now += timedelta(seconds=61)
    tick = await orchestration.advance(runtime, other.id, launcher=launch)
    assert tick.launched == (POOLED[1],)


# ---- a coordinator that gave up ------------------------------------------------------------


@pytest.mark.anyio
async def test_a_run_whose_coordinator_gave_up_fails_with_its_reason():
    """The ledger says the run failed and why, rather than running with no driver."""
    runtime = engine(pooled(2), tick_seconds=6.0)
    record, _, launch = await started(runtime, **days("bronze/p", 1, 3))
    first, second, third = POOLED
    await orchestration.advance(runtime, record.id, launcher=launch)
    await orchestration.record(runtime, record.id, StepStarted(AttemptId(first, 1), NOW))
    assert len(runtime.ledger.leases(runtime.clock())) == 2

    coordinator = record.workflow_run_id
    gave_up = await orchestration.abandon(
        runtime, record.id, "FatalError: tick failed", coordinator=coordinator
    )
    assert gave_up is None
    view = await orchestration.run_view(runtime, record.id)
    reason = "coordinator gave up: FatalError: tick failed"
    assert (view["state"], view["error"]) == ("failed", reason)
    states = {step["id"]: (step["state"], step["error"]) for step in view["steps"]}
    assert states == {
        first: ("failed", reason),
        second: ("cancelled", None),
        third: ("cancelled", None),
    }
    # Round 2, review 5: the running attempt's history is finished with the reason.
    [attempt] = (await step_view(runtime, record.id, first))["attempts"]
    assert attempt == {
        "attempt": 1,
        "startedAt": NOW.isoformat(),
        "completedAt": NOW.isoformat(),
        "outcome": "failed",
        "error": reason,
        "retryable": False,
    }
    assert (await runtime.ledger.get_run(record.id)).state == "failed"
    # Round 2, review 2: its workers may still run, so their seats wait for their leases.
    assert len(runtime.ledger.leases(runtime.clock())) == 2
    [held] = await runtime.ledger.partition_attempts("bronze/p", ["2026-01-01"])
    assert (held.run_id, held.state) == (record.id, "failed")
    # A run that ended is not abandoned again, and its coordinator sees it terminal.
    assert (
        await orchestration.abandon(runtime, record.id, "again", coordinator=coordinator)
        is not None
    )
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.state, tick.terminal) == ("failed", True)


# ---- the coordinator: claimed with its run, followed up on read ------------------------------


def coordinators(runtime: Runtime) -> Coordinators:
    return children(runtime).coordinators


async def follow_up(runtime: Runtime, record: RunRecord) -> str | None:
    """What a read of the run does about its coordinator."""
    return await orchestration.reconcile_coordinator(runtime, record, coordinators(runtime))


@pytest.mark.anyio
async def test_a_run_records_its_coordinator_before_dispatching_it_under_that_id(runtime):
    fake = coordinators(runtime)
    real_create = runtime.ledger.create_run
    seen: list[tuple[str | None, list[tuple[str, str]]]] = []

    async def create_run(record_, events):
        seen.append((record_.workflow_run_id, list(fake.dispatched)))
        await real_create(record_, events)

    runtime.ledger.create_run = create_run
    record, _, _ = await started(runtime, **one_day())
    assert seen == [(record.workflow_run_id, [])], "claimed in the record before any dispatch"
    assert record.workflow_run_id is not None
    assert fake.dispatched == [(record.id, record.workflow_run_id)]
    assert (await runtime.ledger.get_run(record.id)).workflow_run_id == record.workflow_run_id


@pytest.mark.anyio
@pytest.mark.parametrize("created", [False, True])
async def test_a_coordinator_dispatch_that_raised_is_dispatched_again_by_a_read(runtime, created):
    """The record stays as it is; a read asks the runtime and dispatches under the same id."""
    fake = coordinators(runtime)
    fake.dispatch_error, fake.created_before_error = ConnectionError("queue down"), created
    record, _, _ = await started(runtime, **one_day())
    assert record.state == "running"
    stored = await runtime.ledger.get_run(record.id)
    assert stored.workflow_run_id == record.workflow_run_id
    coordinator = record.workflow_run_id
    if created:
        # Created and running despite the error: a read leaves it alone.
        assert await follow_up(runtime, stored) is None
        assert fake.of(record.id) == [coordinator]
        return
    assert fake.of(record.id) == []
    assert await follow_up(runtime, stored) == "redispatched"
    assert fake.of(record.id) == [coordinator]
    assert await follow_up(runtime, stored) is None, "running now"
    assert fake.of(record.id) == [coordinator]


@pytest.mark.anyio
@pytest.mark.parametrize("status", ["missing", "pending"])
async def test_a_coordinator_not_started_is_dispatched_again_under_its_own_id(runtime, status):
    fake = coordinators(runtime)
    record, _, _ = await started(runtime, **one_day())
    coordinator = record.workflow_run_id
    children(runtime).status.pop(coordinator)
    if status != "missing":
        children(runtime).status[coordinator] = status
    assert await follow_up(runtime, record) == "redispatched"
    assert await follow_up(runtime, record) == ("redispatched" if status == "pending" else None)
    assert set(fake.of(record.id)) == {coordinator}
    assert (await runtime.ledger.get_run(record.id)).workflow_run_id == coordinator


@pytest.mark.anyio
@pytest.mark.parametrize("status", ["completed", "failed"])
async def test_a_coordinator_that_ended_with_its_run_open_is_replaced_under_a_new_id(
    runtime, status
):
    """It gave up with the ledger unreachable, or died: a new coordinator drives the run on."""
    fake = coordinators(runtime)
    record, launched, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    lost = record.workflow_run_id
    children(runtime).status[lost] = status
    assert await follow_up(runtime, record) == "replaced"
    stored = await runtime.ledger.get_run(record.id)
    replacement = stored.workflow_run_id
    assert replacement not in (None, lost)
    assert fake.of(record.id) == [lost, replacement]
    # A read that saw the lost coordinator too swaps nothing; the replacement runs.
    assert await follow_up(runtime, record) is None
    assert await follow_up(runtime, stored) is None
    assert fake.of(record.id) == [lost, replacement], "the lost id is never dispatched again"
    # The replacement's first tick reconciles the attempt in flight, as every coordinator does.
    children(runtime).status[children(runtime).child(DAY, 1)] = "failed"
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert tick.lost == (DAY,)
    runtime.clock.now += timedelta(seconds=11)
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).launched == (DAY,)
    await orchestration.execute_attempt(runtime, record.id, DAY, 2)
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.state, list(launched)) == ("succeeded", [(record.id, DAY, 1), (record.id, DAY, 2)])


@pytest.mark.anyio
async def test_two_reads_of_one_lost_run_at_once_dispatch_one_new_coordinator(runtime):
    fake = coordinators(runtime)
    record, _, _ = await started(runtime, **one_day())
    both_asked = asyncio.Event()
    asked: list[str] = []

    async def failed_once_both_asked(workflow_run_id: str) -> str:
        asked.append(workflow_run_id)
        if len(asked) == 2:
            both_asked.set()
        await both_asked.wait()
        return "failed"

    runtime.workflow_status = failed_once_both_asked
    outcomes = await asyncio.gather(
        *(orchestration.reconcile_coordinator(runtime, record, fake) for _ in range(2))
    )
    assert sorted(map(str, outcomes)) == ["None", "replaced"]
    replacement = (await runtime.ledger.get_run(record.id)).workflow_run_id
    assert fake.of(record.id) == [record.workflow_run_id, replacement]


@pytest.mark.anyio
async def test_a_cancelled_coordinator_abandons_its_run_as_a_coordinator_that_gave_up():
    """Cancelled by hand: honoured, never restarted; steps end as when a coordinator gives up."""
    runtime = engine(pooled(2), tick_seconds=6.0)
    fake = coordinators(runtime)
    record, _, launch = await started(runtime, **days("bronze/p", 1, 3))
    first, second, third = POOLED
    await orchestration.advance(runtime, record.id, launcher=launch)
    await orchestration.record(runtime, record.id, StepStarted(AttemptId(first, 1), NOW))
    coordinator = record.workflow_run_id
    children(runtime).status[coordinator] = "cancelled"

    assert await follow_up(runtime, record) == "abandoned"
    view = await orchestration.run_view(runtime, record.id)
    reason = f"coordinator cancelled: coordinator workflow {coordinator} was cancelled"
    assert (view["state"], view["error"], view["workflowRunId"]) == ("failed", reason, coordinator)
    states = {step["id"]: (step["state"], step["error"]) for step in view["steps"]}
    assert states == {
        first: ("failed", reason),
        second: ("cancelled", None),
        third: ("cancelled", None),
    }
    assert (await runtime.ledger.get_run(record.id)).state == "failed"
    assert len(runtime.ledger.leases(runtime.clock())) == 2, "its workers may still run"
    # A read that still saw the run open changes nothing; an ended run is never asked about.
    assert await follow_up(runtime, record) is None
    asked = children(runtime).asked.count(coordinator)
    assert await follow_up(runtime, await runtime.ledger.get_run(record.id)) is None
    assert children(runtime).asked.count(coordinator) == asked
    assert fake.of(record.id) == [coordinator], "not restarted"


@pytest.mark.anyio
async def test_a_running_coordinator_and_an_ended_run_are_left_alone(runtime):
    fake = coordinators(runtime)
    record, _, launch = await started(runtime, **one_day())
    coordinator = record.workflow_run_id
    assert await follow_up(runtime, record) is None
    assert children(runtime).asked.count(coordinator) == 1
    await orchestration.advance(runtime, record.id, launcher=launch)
    await orchestration.execute_attempt(runtime, record.id, DAY, 1)
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).terminal
    children(runtime).status[coordinator] = "completed"
    ended = await runtime.ledger.get_run(record.id)
    assert await follow_up(runtime, ended) is None
    assert children(runtime).asked.count(coordinator) == 1, "an ended run is never asked about"
    # A read whose record predates the end asks, and the swap refuses: the run has ended.
    assert await follow_up(runtime, record) is None
    assert (await runtime.ledger.get_run(record.id)).workflow_run_id == coordinator
    assert fake.of(record.id) == [coordinator]


@pytest.mark.anyio
async def test_a_follow_up_that_cannot_be_done_is_warned_about_and_changes_nothing(runtime, capsys):
    fake = coordinators(runtime)
    record, _, _ = await started(runtime, **one_day())
    coordinator = record.workflow_run_id
    children(runtime).status[coordinator] = "unreachable"
    assert await follow_up(runtime, record) is None
    assert (
        f"run {record.id}: coordinator workflow {coordinator} not followed up: "
        "ConnectionError: workflow api down"
    ) in capsys.readouterr().err
    children(runtime).status[coordinator] = "failed"

    async def unreachable(*args, **kwargs):
        raise ConnectionError("ledger unreachable")

    runtime.ledger.replace_coordinator = unreachable
    assert await follow_up(runtime, record) is None
    assert "ConnectionError: ledger unreachable" in capsys.readouterr().err
    assert fake.of(record.id) == [coordinator]
    assert (await orchestration.run_view(runtime, record.id))["state"] == "running"


@pytest.mark.anyio
async def test_a_run_recorded_without_a_coordinator_claims_one_on_read(runtime):
    """A run recorded before coordinators were claimed with their runs."""
    fake = coordinators(runtime)
    selection = Selection(("bronze/a",), date(2026, 1, 1), date(2026, 1, 1))
    _, events = Run.new("legacy-run", plan(runtime.graph, selection, now=NOW))
    await runtime.ledger.create_run(RunRecord("legacy-run", selection, NOW), events)
    legacy = await runtime.ledger.get_run("legacy-run")
    assert legacy is not None and legacy.workflow_run_id is None
    assert await follow_up(runtime, legacy) == "replaced"
    claimed = (await runtime.ledger.get_run("legacy-run")).workflow_run_id
    assert claimed is not None and fake.of("legacy-run") == [claimed]
    assert await follow_up(runtime, legacy) is None, "claimed once"
    assert fake.of("legacy-run") == [claimed]


async def runs_keep_their_tick_and_earliest_start(ledger: Ledger, job: str) -> str:
    """A run keeps the schedule tick it was started for, and its earliest step start whatever
    order its starts are appended in, as its record, which a page of runs lists; a run started
    any other way keeps no tick. The scheduled run's id."""
    graph = Graph(
        {"bronze/a": Asset("bronze/a", "ingestion", calendar=DailyCalendar(date(2026, 1, 1)))}
    )
    selection = Selection(("bronze/a",), date(2026, 1, 1), date(2026, 1, 2))
    built = plan(graph, selection, now=NOW)
    tick = RunSchedule("morning", NOW.replace(hour=6))
    scheduled, manual = (f"{job}-scheduled", f"{job}-manual")
    run, events = Run.new(scheduled, built)
    created = datetime.now(UTC)
    await ledger.create_run(RunRecord(scheduled, selection, created, job, schedule=tick), events)
    await ledger.create_run(RunRecord(manual, selection, created, job), Run.new(manual, built)[1])
    first, second = run.ready()
    started = NOW.replace(hour=6, second=5)
    later = StepStarted(AttemptId(first, 1), started + timedelta(seconds=3))
    earlier = StepStarted(AttemptId(second, 1), started)
    assert await ledger.append(scheduled, len(events), [later])
    assert (await ledger.get_run(scheduled)).started_at == later.at
    assert await ledger.append(scheduled, len(events) + 1, [earlier])

    listed = {record.id: record for record in await ledger.list_runs(RunPage(10, job=job))}
    assert (listed[scheduled].schedule, listed[scheduled].started_at) == (tick, started)
    assert (listed[manual].schedule, listed[manual].started_at) == (None, None)
    assert await ledger.get_run(scheduled) == listed[scheduled]
    return scheduled


@pytest.mark.anyio
async def test_a_run_keeps_its_tick_and_its_earliest_start():
    await runs_keep_their_tick_and_earliest_start(MemoryLedger(), "daily")


@pytest.mark.anyio
async def test_the_run_list_follows_up_only_its_pages_runs_that_have_not_ended(
    runtime, monkeypatch
):
    """Five runs, newest last: the page of four holds an ended, a lost, a cancelled and a
    running one; the oldest, lost too, is off the page until it is read itself."""
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    fake = coordinators(runtime)
    monkeypatch.setattr(workflows, "starter", fake)
    runs: list[RunRecord] = []
    for _ in range(5):
        runtime.clock.now += timedelta(minutes=1)
        record, _, _ = await started(runtime, **one_day())
        runs.append(record)
    off_page, ended, lost, cancelled, running = runs
    await orchestration.advance(runtime, ended.id, launcher=children(runtime))
    await orchestration.execute_attempt(runtime, ended.id, DAY, 1)
    await orchestration.advance(runtime, ended.id, launcher=children(runtime))
    status = children(runtime).status
    status[ended.workflow_run_id] = "completed"
    status[off_page.workflow_run_id] = status[lost.workflow_run_id] = "failed"
    status[cancelled.workflow_run_id] = "cancelled"

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app(runtime)), base_url="http://engine"
    ) as client:
        page = (await client.get("/api/pipeline/runs", params={"limit": 4})).json()["runs"]
        asked = set(children(runtime).asked)
        assert {run.workflow_run_id for run in runs} & asked == {
            lost.workflow_run_id,
            cancelled.workflow_run_id,
            running.workflow_run_id,
        }
        listed = {run["id"]: (run["state"], run["workflowRunId"]) for run in page}
        replacement = (await runtime.ledger.get_run(lost.id)).workflow_run_id
        assert replacement != lost.workflow_run_id
        assert listed == {
            running.id: ("running", running.workflow_run_id),
            cancelled.id: ("failed", cancelled.workflow_run_id),
            lost.id: ("running", replacement),
            ended.id: ("succeeded", ended.workflow_run_id),
        }
        assert (await runtime.ledger.get_run(off_page.id)).workflow_run_id == (
            off_page.workflow_run_id
        )
        view = (await client.get(f"/api/pipeline/runs/{off_page.id}")).json()
        assert view["workflowRunId"] not in (None, off_page.workflow_run_id)
        assert (await client.get("/api/pipeline/runs/nope")).status_code == 404
    assert [child for _, child in fake.dispatched] == [
        *(run.workflow_run_id for run in runs),
        replacement,
        view["workflowRunId"],
    ]


@pytest.mark.anyio
async def test_a_replaced_coordinator_that_gives_up_late_abandons_nothing(runtime):
    """Review: A's give-up lands after a read replaced A with B, which drives the run on."""
    record, launched, launch = await started(runtime, **one_day())
    lost = record.workflow_run_id
    children(runtime).status[lost] = "failed"
    assert await follow_up(runtime, record) == "replaced"
    replacement = (await runtime.ledger.get_run(record.id)).workflow_run_id
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).launched == (DAY,)
    await orchestration.record(runtime, record.id, StepStarted(AttemptId(DAY, 1), NOW))

    late = await orchestration.abandon(
        runtime, record.id, "FatalError: tick failed", coordinator=lost
    )
    assert late is not None and late.reason == "stale_coordinator"
    view = await orchestration.run_view(runtime, record.id)
    assert (view["state"], view["error"], view["workflowRunId"]) == ("running", None, replacement)
    assert (await step_view(runtime, record.id))["state"] == "running"
    done = StepSucceeded(AttemptId(DAY, 1), (Output("bronze/a", "acme.bronze/a", 1),), NOW)
    assert await orchestration.record(runtime, record.id, done) is None
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.state, list(launched)) == ("succeeded", [(record.id, DAY, 1)])


@pytest.mark.anyio
async def test_a_stale_observation_of_a_cancelled_coordinator_abandons_nothing(runtime):
    """A read holding a record that names A hears A was cancelled after A was replaced."""
    fake = coordinators(runtime)
    record, _, _ = await started(runtime, **one_day())
    observed = record.workflow_run_id
    assert await runtime.ledger.replace_coordinator(record.id, observed, "wcoordinator_new")
    children(runtime).status[observed] = "cancelled"
    assert await follow_up(runtime, record) is None
    view = await orchestration.run_view(runtime, record.id)
    assert (view["state"], view["error"]) == ("running", None)
    assert (await runtime.ledger.get_run(record.id)).workflow_run_id == "wcoordinator_new"
    assert fake.of(record.id) == [observed]


# ---- a read's follow-up never makes it slow ------------------------------------------------

#: The budget the tests below give a read's follow-up, and the most such a read may take.
BUDGET = 0.2
FAST = 1.5


@pytest.fixture
def budgeted(runtime, monkeypatch):
    """The runtime with a short recovery budget, served with its fake coordinators."""
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    monkeypatch.setattr(workflows, "starter", coordinators(runtime))
    runtime.recovery_budget_seconds = BUDGET
    return runtime


def served(runtime: Runtime) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app(runtime)), base_url="http://engine"
    )


async def timed(client: httpx.AsyncClient, path: str) -> dict:
    """GETs ``path``; fails if it took longer than a read whose follow-up ran out of time may."""
    try:
        response = await asyncio.wait_for(client.get(path), FAST)
    except TimeoutError:
        raise AssertionError("the read waited past its follow-up's budget") from None
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.anyio
async def test_a_stalled_status_request_leaves_reads_fast_and_unchanged(budgeted, capsys):
    """Running out of time says nothing about the coordinator: it is neither replaced nor
    abandoned until a status arrives, which the next responsive read gets."""
    fake = coordinators(budgeted)
    record, _, _ = await started(budgeted, **one_day())
    lost = record.workflow_run_id
    children(budgeted).status[lost] = "failed"
    children(budgeted).stall = asyncio.Event()
    async with served(budgeted) as client:
        view = await timed(client, f"/api/pipeline/runs/{record.id}")
        assert (view["state"], view["workflowRunId"]) == ("running", lost)
        [listed] = (await timed(client, "/api/pipeline/runs"))["runs"]
        assert (listed["state"], listed["workflowRunId"]) == ("running", lost)
        assert f"run {record.id}: coordinator follow-up left to the next read" in (
            capsys.readouterr().err
        )
        assert (await budgeted.ledger.get_run(record.id)).workflow_run_id == lost
        children(budgeted).stall = None
        view = await timed(client, f"/api/pipeline/runs/{record.id}")
    assert view["workflowRunId"] not in (None, lost)
    assert fake.of(record.id) == [lost, view["workflowRunId"]]


@pytest.mark.anyio
async def test_a_stalled_dispatch_leaves_reads_fast_and_the_next_read_dispatches(budgeted):
    """The swap landed and its dispatch stalled: the page shows what it read, and the next
    read finds the new coordinator missing and dispatches it, once."""
    fake = coordinators(budgeted)
    record, _, _ = await started(budgeted, **one_day())
    lost = record.workflow_run_id
    children(budgeted).status[lost] = "failed"
    fake.stall = asyncio.Event()
    async with served(budgeted) as client:
        [listed] = (await timed(client, "/api/pipeline/runs"))["runs"]
        assert (listed["state"], listed["workflowRunId"]) == ("running", lost)
        replacement = (await budgeted.ledger.get_run(record.id)).workflow_run_id
        assert replacement != lost and fake.of(record.id) == [lost]
        fake.stall = None
        [listed] = (await timed(client, "/api/pipeline/runs"))["runs"]
    assert listed["workflowRunId"] == replacement
    assert fake.of(record.id) == [lost, replacement]


@pytest.mark.anyio
async def test_a_follow_up_stalled_on_the_run_lock_leaves_reads_fast_and_unchanged(budgeted):
    fake = coordinators(budgeted)
    record, _, _ = await started(budgeted, **one_day())
    lost = record.workflow_run_id
    children(budgeted).status[lost] = "failed"
    held, release = asyncio.Event(), asyncio.Event()

    async def hold_the_run_lock() -> None:
        async with budgeted.ledger.exclusive(record.id):
            held.set()
            await release.wait()

    holder = asyncio.create_task(hold_the_run_lock())
    await held.wait()
    async with served(budgeted) as client:
        view = await timed(client, f"/api/pipeline/runs/{record.id}")
        assert (view["state"], view["workflowRunId"]) == ("running", lost)
        release.set()
        await holder
        assert (await budgeted.ledger.get_run(record.id)).workflow_run_id == lost
        view = await timed(client, f"/api/pipeline/runs/{record.id}")
    assert view["workflowRunId"] not in (None, lost)
    assert fake.of(record.id) == [lost, view["workflowRunId"]]


@pytest.mark.anyio
@pytest.mark.parametrize("dispatch_stalls", [True, False])
@pytest.mark.parametrize("route", ["detail", "list"])
async def test_a_swap_whose_dispatch_or_reread_stalls_leaves_the_read_as_it_read_the_run(
    budgeted, route, dispatch_stalls
):
    """Round 2, review: the swap lands, then its dispatch stalls, and every read of the ledger
    after the swap stalls too. The read answers in time with the run as it read it before the
    follow-up, never reading it again outside the budget; the next read completes the
    recovery."""
    fake = coordinators(budgeted)
    record, _, _ = await started(budgeted, **one_day())
    lost = record.workflow_run_id
    children(budgeted).status[lost] = "failed"
    if dispatch_stalls:
        fake.stall = asyncio.Event()
    ledger = budgeted.ledger
    real_replace, real_get_run, real_events = (
        ledger.replace_coordinator,
        ledger.get_run,
        ledger.events,
    )
    reads_stall = False

    async def replace_coordinator(*args):
        nonlocal reads_stall
        swapped = await real_replace(*args)
        reads_stall = reads_stall or swapped
        return swapped

    async def get_run(run_id):
        if reads_stall:
            await asyncio.Event().wait()
        return await real_get_run(run_id)

    async def events(run_id):
        if reads_stall:
            await asyncio.Event().wait()
        return await real_events(run_id)

    ledger.replace_coordinator, ledger.get_run, ledger.events = replace_coordinator, get_run, events
    path = f"/api/pipeline/runs/{record.id}" if route == "detail" else "/api/pipeline/runs"

    def shown(answer: dict) -> dict:
        return answer if route == "detail" else answer["runs"][0]

    async with served(budgeted) as client:
        view = shown(await timed(client, path))
        assert (view["state"], view["workflowRunId"]) == ("running", lost)
        if route == "detail":
            assert [step["state"] for step in view["steps"]] == ["ready"]
        assert reads_stall, "the swap landed"
        replacement = (await real_get_run(record.id)).workflow_run_id
        assert replacement != lost
        dispatched = [lost] if dispatch_stalls else [lost, replacement]
        assert fake.of(record.id) == dispatched
        reads_stall, fake.stall = False, None
        view = shown(await timed(client, path))
    assert view["workflowRunId"] == replacement
    assert fake.of(record.id) == [lost, replacement]


# ---- what a step's view shows of its attempts ------------------------------------------------


@pytest.mark.anyio
async def test_a_finished_step_keeps_the_start_of_its_last_attempt(runtime):
    runtime.runner.fail_once.add(DAY)
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    first_start = runtime.clock.now
    await orchestration.execute_attempt(runtime, record.id, DAY, 1)
    step = await step_view(runtime, record.id)
    assert (step["state"], step["startedAt"]) == ("retrying", first_start.isoformat())
    runtime.clock.now += timedelta(seconds=11)
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).launched == (DAY,)
    second_start = runtime.clock.now
    await orchestration.execute_attempt(runtime, record.id, DAY, 2)
    step = await step_view(runtime, record.id)
    assert step["state"] == "succeeded"
    assert step["startedAt"] == step["attempts"][-1]["startedAt"] == second_start.isoformat()
    assert step["completedAt"] == second_start.isoformat()
    # A step that never started has no start.
    cancelled, _, _ = await started(runtime, **one_day())
    await orchestration.cancel(runtime, cancelled.id)
    step = await step_view(runtime, cancelled.id)
    assert (step["state"], step["startedAt"], step["attempts"]) == ("cancelled", None, [])


# ---- what the asset reads see of attempts that never started -------------------------------


@pytest.mark.anyio
async def test_an_attempt_lost_before_it_started_shows_in_the_partition_reads():
    """Review 6: a terminal failed run's partition reads failed and it is the newest run."""
    runtime = engine(pooled(1, retries=0), tick_seconds=6.0)
    record, _, launch = await started(runtime, **days("bronze/p", 1, 1))
    await orchestration.advance(runtime, record.id, launcher=launch)
    await orchestration.report_lost(runtime, record.id, POOLED[0], 1, "gone")
    assert (await runtime.ledger.get_run(record.id)).state == "failed"
    [held] = await runtime.ledger.partition_attempts("bronze/p", ["2026-01-01"])
    assert (held.run_id, held.attempt, held.state, held.started_at) == (record.id, 1, "failed", NOW)
    assert (await runtime.ledger.latest_runs(["bronze/p"]))["bronze/p"].id == record.id


@pytest.mark.anyio
async def test_a_started_attempt_does_not_stay_retrying_after_its_successor_is_lost(runtime):
    """Review 6: attempt 1 ran and failed; attempt 2 is lost before it starts and gives up."""
    runtime.runner.fail_once.add(DAY)
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    await orchestration.execute_attempt(runtime, record.id, DAY, 1)
    [held] = await runtime.ledger.partition_attempts("bronze/a", ["2026-01-01"])
    assert (held.attempt, held.state) == (1, "retrying")
    runtime.clock.now += timedelta(seconds=11)
    await orchestration.advance(runtime, record.id, launcher=launch)
    await orchestration.report_lost(runtime, record.id, DAY, 2, "gone")
    [held] = await runtime.ledger.partition_attempts("bronze/a", ["2026-01-01"])
    assert (held.run_id, held.attempt, held.state) == (record.id, 2, "failed")
    assert held.started_at == NOW + timedelta(seconds=11), "ordered by its launch"


@pytest.mark.anyio
async def test_a_loss_before_start_never_overwrites_an_attempt_that_started_after_its_launch(
    runtime,
):
    older, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, older.id, launcher=launch)
    runtime.clock.now += timedelta(minutes=1)
    newer, _, _ = await started(runtime, **one_day())
    await orchestration.advance(runtime, newer.id, launcher=launch)
    await orchestration.record(runtime, newer.id, StepStarted(AttemptId(DAY, 1), runtime.clock()))
    await orchestration.report_lost(runtime, older.id, DAY, 1, "gone")
    [held] = await runtime.ledger.partition_attempts("bronze/a", ["2026-01-01"])
    assert (held.run_id, held.state) == (newer.id, "running")
    assert (await runtime.ledger.latest_runs(["bronze/a"]))["bronze/a"].id == newer.id


# ---- appends take turns --------------------------------------------------------------------


@pytest.mark.anyio
async def test_concurrent_writers_of_one_run_take_turns(runtime, monkeypatch):
    """Forty attempts record their start at once: none loses a race, all forty land."""
    runtime.clock.now = datetime(2026, 3, 1, 9, 0, tzinfo=UTC)  # forty complete days
    record, _, _ = await started(
        runtime, job=None, assets=["bronze/a"], start=date(2026, 1, 1), end=date(2026, 2, 9)
    )
    _, run = await orchestration.load(runtime, record.id)
    ready = run.ready()
    assert len(ready) == 40
    ledger = runtime.ledger
    real_events = ledger.events

    async def slow_events(run_id):
        events = await real_events(run_id)
        await asyncio.sleep(0)  # every writer reads before any appends, unless they take turns
        return events

    ledger.events = slow_events
    # One append attempt each: a writer that lost a race would raise RunConflict.
    monkeypatch.setattr(orchestration, "MAX_APPEND_ATTEMPTS", 1)
    before = len(await real_events(record.id))
    results = await asyncio.gather(
        *(
            orchestration.record(runtime, record.id, StepStarted(AttemptId(step_id, 1), NOW))
            for step_id in ready
        )
    )
    assert results == [None] * 40
    assert len(await real_events(record.id)) == before + 40
    _, run = await orchestration.load(runtime, record.id)
    assert all(run.steps[step_id].state.value == "running" for step_id in ready)


# ---- commits into one warehouse table are bounded: a seat of its publication pool ------------

FAN_OUT = 38


def fan_out_graph() -> Graph:
    """One daily ingestion; per-day steps, as a per-partition backfill policy plans them."""
    calendar = DailyCalendar(date(2025, 11, 1))
    return Graph({"bronze/a": Asset("bronze/a", "ingestion", calendar=calendar)})


def fan_out() -> dict:
    """38 days ending before the clock's day: one step each."""
    return dict(job=None, assets=["bronze/a"], start=date(2025, 12, 1), end=date(2026, 1, 7))


def days_of(day: str) -> dict:
    return dict(
        job=None, assets=["bronze/a"], start=date.fromisoformat(day), end=date.fromisoformat(day)
    )


class TableRunner:
    """Pulls, then commits into one table inside the publish fence, holding each commit a while.

    ``pulls`` admits every step's pull only once all of them are pulling, which proves that no
    publication seat is held while a step pulls; ``holds`` keep a step inside its commit.
    """

    def __init__(self, steps: int = 1) -> None:
        self.pulls = asyncio.Barrier(steps)
        self.holds: dict[str, asyncio.Event] = {}
        self.committing: set[str] = set()
        self.most = 0
        self.commits: list[str] = []

    async def run(self, request: StepRequest) -> StepOutcome:
        await self.pulls.wait()
        async with request.publish(TARGET):
            self.committing.add(request.step.id)
            self.most = max(self.most, len(self.committing))
            hold = self.holds.get(request.step.id)
            if hold is not None:
                await hold.wait()
            for _ in range(3):
                await asyncio.sleep(0.001)
            self.committing.discard(request.step.id)
            self.commits.append(request.step.id)
        return StepOutcome((Output(request.step.asset, TARGET, 1),))


@pytest.mark.anyio
async def test_a_wide_fan_out_pulls_at_once_and_commits_at_most_the_tables_limit_at_once():
    """The live 30-day backfill: 38 day steps of one table, which BigQuery refused 14 of.

    Every step pulls at the same time; their commits into the table take its ten seats in turn,
    each waiting inside its own attempt; all complete, and no seat is left behind.
    """
    runtime = engine(fan_out_graph(), publication_poll_seconds=0.001)
    runner = TableRunner(FAN_OUT)
    runtime.runner = runner
    record, _, launch = await started(runtime, **fan_out())
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert len(tick.launched) == FAN_OUT, "the plan and the launches are not bounded"
    async with asyncio.timeout(30):
        reports = await asyncio.gather(
            *(orchestration.execute_attempt(runtime, record.id, step, 1) for step in tick.launched)
        )
    assert [report.outcome for report in reports] == ["succeeded"] * FAN_OUT
    assert runner.most == runtime.table_publication_limit == 10
    assert sorted(runner.commits) == sorted(tick.launched)
    assert runtime.ledger.publication_leases(runtime.clock()) == {}, "no seat leaks"
    assert (await orchestration.advance(runtime, record.id, launcher=launch)).state == "succeeded"


async def until(condition, *, seconds: float = 5.0) -> None:
    async with asyncio.timeout(seconds):
        while not condition():
            await asyncio.sleep(0.001)


@pytest.mark.anyio
async def test_a_worker_stopped_mid_commit_frees_its_publication_seat_only_by_expiry():
    """Its warehouse job may still run, so neither its loss nor its run's end frees the seat."""
    runtime = engine(
        fan_out_graph(), lease_seconds=60.0, table_publication_limit=1, publication_poll_seconds=0
    )
    runner = TableRunner()
    runtime.runner = runner
    day = "bronze/a@2025-12-01"
    runner.holds[day] = asyncio.Event()
    dying, _, launch = await started(runtime, **days_of("2025-12-01"))
    await orchestration.advance(runtime, dying.id, launcher=launch)
    worker = asyncio.create_task(orchestration.execute_attempt(runtime, dying.id, day, 1))
    await until(lambda: day in runner.committing)
    worker.cancel()  # the function limit, in the middle of the commit
    with pytest.raises(asyncio.CancelledError):
        await worker
    seat = {(dying.id, day, 1): orchestration.publication_pool(TARGET)}
    assert runtime.ledger.publication_leases(runtime.clock()) == seat
    await orchestration.report_lost(runtime, dying.id, day, 1, "function stopped")
    assert (
        await orchestration.abandon(
            runtime, dying.id, "coordinator gave up", coordinator=dying.workflow_run_id
        )
        is None
    )
    assert runtime.ledger.publication_leases(runtime.clock()) == seat, "the run's end frees none"

    other, _, _ = await started(runtime, **days_of("2025-12-02"))
    await orchestration.advance(runtime, other.id, launcher=launch)
    waiting = asyncio.create_task(
        orchestration.execute_attempt(runtime, other.id, "bronze/a@2025-12-02", 1)
    )
    for _ in range(50):
        await asyncio.sleep(0.001)
    assert not waiting.done() and runner.commits == [], "it waits inside its attempt"
    runtime.clock.now += timedelta(seconds=61)
    report = await asyncio.wait_for(waiting, 5)
    assert report is not None and report.outcome == "succeeded"
    assert runtime.ledger.publication_leases(runtime.clock()) == {}


@pytest.mark.anyio
async def test_a_worker_without_a_seat_in_time_fails_retryably_and_frees_its_own_pool_seat():
    """It records its own outcome, so its asset pool's seat is freed at once, not by expiry."""
    calendar = DailyCalendar(date(2025, 11, 1))
    graph_ = Graph(
        {"bronze/a": Asset("bronze/a", "ingestion", calendar=calendar, pool="api")},
        pool_limits={"api": 5},
    )
    runtime = engine(
        graph_, table_publication_limit=1, publication_wait_seconds=0.05, publication_poll_seconds=0
    )
    runner = TableRunner()
    runtime.runner = runner
    first, second = "bronze/a@2025-12-01", "bronze/a@2025-12-02"
    runner.holds[first] = asyncio.Event()
    record, _, launch = await started(
        runtime, job=None, assets=["bronze/a"], start=date(2025, 12, 1), end=date(2025, 12, 2)
    )
    await orchestration.advance(runtime, record.id, launcher=launch)
    holder = asyncio.create_task(orchestration.execute_attempt(runtime, record.id, first, 1))
    await until(lambda: first in runner.committing)
    report = await orchestration.execute_attempt(runtime, record.id, second, 1)
    assert report is not None and report.outcome == "failed"
    step = await step_view(runtime, record.id, second)
    assert (step["state"], step["attempt"]) == ("retrying", 2)
    assert step["error"].startswith(
        f"PublicationUnavailable: No publication seat of {TARGET} came free in time"
    )
    assert (record.id, second, 1) not in runtime.ledger.leases(runtime.clock())
    runner.holds[first].set()
    assert (await holder).outcome == "succeeded"


class WarehouseRunner:
    """Commits into ``target`` from a worker thread through the warehouse's own job submission,
    as the definitions runner does; its BigQuery is ``client``."""

    def __init__(self, client: object, target: str = TARGET) -> None:
        self.client: Any = client
        self.target = target

    async def run(self, request: StepRequest) -> StepOutcome:
        client = self.client

        def commit() -> None:
            with execution._publishing(request, self.target) as jobs:
                assert jobs is not None
                _publication.submit(
                    client,
                    _publication.LocatedJobs(jobs, "EU"),
                    lambda job_id: client.query(
                        "CREATE OR REPLACE TABLE t AS x",
                        location="EU",
                        job_id=job_id,
                        job_retry=None,
                    ),
                )

        try:
            await anyio.to_thread.run_sync(commit)
        except Exception as error:  # noqa: BLE001 - the step's failure, as the runner reports it
            return StepOutcome(
                error=f"{type(error).__name__}: {error}", retryable=is_transient(error)
            )
        return StepOutcome((Output(request.step.asset, self.target, 1),))


@pytest.mark.anyio
@pytest.mark.parametrize(("fault", "known"), COMMIT_FAULTS.items(), ids=COMMIT_FAULTS.keys())
async def test_a_failed_commit_frees_its_seat_only_when_its_job_is_known_to_have_ended(
    fault, known
):
    """Review of #1128, P2: a commit job BigQuery may have accepted and not finished still runs.

    A refusal before acceptance, or a job that finished failing, frees the seat at once; a
    submission that went unanswered, or a job whose polling failed while it ran, keeps it until
    its lease expires, so the table's bound counts the job.
    """
    runtime = engine(fan_out_graph(), lease_seconds=60.0)
    runtime.runner = WarehouseRunner(FaultyClient(fault))
    day = "bronze/a@2025-12-01"
    record, _, launch = await started(runtime, **days_of("2025-12-01"))
    await orchestration.advance(runtime, record.id, launcher=launch)
    report = await orchestration.execute_attempt(runtime, record.id, day, 1)
    assert report is not None and report.outcome == "failed"
    seat = {(record.id, day, 1): orchestration.publication_pool(TARGET)}
    assert runtime.ledger.publication_leases(runtime.clock()) == ({} if known else seat)


@pytest.mark.anyio
async def test_a_seat_kept_for_a_job_of_unknown_end_is_reclaimed_once_its_lease_expires():
    """The job runs on after its worker's polling failed: no other commit gets the table's one
    seat until the lease expires, and then one does."""
    runtime = engine(
        fan_out_graph(), lease_seconds=60.0, table_publication_limit=1, publication_poll_seconds=0
    )
    client = FaultyClient("polling")
    runtime.runner = WarehouseRunner(client)
    first, second = "bronze/a@2025-12-01", "bronze/a@2025-12-02"
    polled, _, launch = await started(runtime, **days_of("2025-12-01"))
    await orchestration.advance(runtime, polled.id, launcher=launch)
    report = await orchestration.execute_attempt(runtime, polled.id, first, 1)
    assert report is not None and report.outcome == "failed"
    step = await step_view(runtime, polled.id, first)
    assert (step["state"], step["attempt"]) == ("retrying", 2), "a failed poll is transient"

    other, _, _ = await started(runtime, **days_of("2025-12-02"))
    await orchestration.advance(runtime, other.id, launcher=launch)
    waiting = asyncio.create_task(orchestration.execute_attempt(runtime, other.id, second, 1))
    for _ in range(50):
        await asyncio.sleep(0.001)
    assert not waiting.done() and len(client.submitted) == 1, "the bound counts the running job"
    client.finish()
    runtime.clock.now += timedelta(seconds=61)
    report = await asyncio.wait_for(waiting, 5)
    assert report is not None and report.outcome == "succeeded"
    assert len(client.submitted) == 2
    assert runtime.ledger.publication_leases(runtime.clock()) == {}


@pytest.mark.anyio
async def test_a_refused_retry_of_an_accepted_insert_keeps_the_seat_while_its_job_runs():
    """Review of #1128, round 2: the real client inserts the same id twice; BigQuery accepted
    the first, whose response was lost, and refuses the retry with a 403. The job runs: the
    seat stays held and the worker waits on the job, then commits and frees its seat."""
    runtime = engine(fan_out_graph(), lease_seconds=60.0)
    bigquery_api = RetriedInsert()
    runtime.runner = WarehouseRunner(bigquery_api.client())
    day = "bronze/a@2025-12-01"
    record, _, launch = await started(runtime, **days_of("2025-12-01"))
    await orchestration.advance(runtime, record.id, launcher=launch)
    worker = asyncio.create_task(orchestration.execute_attempt(runtime, record.id, day, 1))
    await until(lambda: bigquery_api.polls >= 2, seconds=10)
    assert bigquery_api.inserts == [orchestration.publish_job_id(record.id, day, 1, 0)] * 2, (
        "the client retried the insert under its id"
    )
    seat = {(record.id, day, 1): orchestration.publication_pool(TARGET)}
    assert not worker.done(), "the worker waits on the running job"
    assert runtime.ledger.publication_leases(runtime.clock()) == seat
    bigquery_api.finish()
    report = await asyncio.wait_for(worker, 10)
    assert report is not None and report.outcome == "succeeded"
    assert runtime.ledger.publication_leases(runtime.clock()) == {}


# ---- a run's state: its snapshot and the events after it -------------------------------------

#: The first day of a run as wide as a run may be.
WIDE_START = date(2020, 1, 1)


def wide_graph() -> Graph:
    """One daily ingestion, one step per day, retried once after ten seconds; and a model on it."""
    calendar = DailyCalendar(date(2019, 1, 1))
    return Graph(
        {
            "bronze/w": Asset(
                "bronze/w", "ingestion", calendar=calendar, retry=RetryPolicy(1, 10.0, 10.0, False)
            ),
            "silver/w": Asset("silver/w", "model", ("bronze/w",), calendar=calendar),
        }
    )


def wide(steps: int, asset: str = "bronze/w") -> dict:
    end = WIDE_START + timedelta(days=steps - 1)
    return dict(job=None, assets=[asset], start=WIDE_START, end=end)


def memory(runtime: Runtime) -> MemoryLedger:
    assert isinstance(runtime.ledger, MemoryLedger)
    return runtime.ledger


def succeeded(step_id: str) -> list:
    attempt = AttemptId(step_id, 1)
    return [StepStarted(attempt, NOW), StepSucceeded(attempt, (Output("bronze/w", "t", 1),), NOW)]


@pytest.mark.anyio
async def test_an_append_on_a_long_log_reads_only_the_tail_after_its_snapshot():
    """The fix for appends whose cost grew with the log: a 2,000-step run 5,000 events long."""
    runtime = engine(wide_graph())
    ledger = memory(runtime)
    record, _, _ = await started(runtime, **wide(MAX_STEPS_PER_RUN))
    assert ledger.snapshot_of(record.id)["seq"] == MAX_STEPS_PER_RUN + 1, "written at creation"
    _, run = await orchestration.load(runtime, record.id)
    steps = list(run.steps)
    # 1,500 attempts appended by a writer that leaves the snapshot where it was.
    grown = [event for step_id in steps[:1_500] for event in succeeded(step_id)]
    assert await ledger.append(record.id, run.seq, grown)
    before = ledger.events_read
    assert await orchestration.record(runtime, record.id, succeeded(steps[1_500])[0]) is None
    assert ledger.events_read - before == 1 + len(grown), "the first fold reads the lagging tail"
    assert ledger.snapshot_of(record.id)["seq"] == run.seq + len(grown) + 1
    for event in succeeded(steps[1_500])[1:] + succeeded(steps[1_501]):
        before = ledger.events_read
        assert await orchestration.record(runtime, record.id, event) is None
        assert ledger.events_read - before == 1, "then only the log's first event, no tail"
    before = ledger.events_read
    _, run = await orchestration.load(runtime, record.id)
    assert ledger.events_read - before == 1 and run.seq == MAX_STEPS_PER_RUN + 1 + 3_004
    assert run == Run.replay(record.id, await ledger.events(record.id))


@pytest.mark.anyio
async def test_a_run_recorded_before_snapshots_is_folded_from_its_log_until_its_next_append(
    runtime,
):
    record, launched, launch = await started(runtime, **one_day())
    ledger = memory(runtime)
    ledger.drop_snapshot(record.id)
    log = await ledger.events(record.id)
    before = ledger.events_read
    _, run = await orchestration.load(runtime, record.id)
    assert ledger.events_read - before == len(log) and run == Run.replay(record.id, log)
    await orchestration.advance(runtime, record.id, launcher=launch)
    assert ledger.snapshot_of(record.id) is None, "claims and reads write no snapshot"
    assert await orchestration.execute_attempt(runtime, record.id, DAY, 1) is not None
    assert ledger.snapshot_of(record.id)["seq"] == len(await ledger.events(record.id))
    before = ledger.events_read
    _, run = await orchestration.load(runtime, record.id)
    assert ledger.events_read - before == 1
    assert run == Run.replay(record.id, await ledger.events(record.id))
    assert run.state.value == "succeeded" and list(launched) == [(record.id, DAY, 1)]


@pytest.mark.anyio
async def test_a_snapshot_another_version_wrote_is_folded_from_the_log_and_replaced(runtime):
    record, _, launch = await started(runtime, **one_day())
    ledger = memory(runtime)
    ledger._snapshots[record.id] = '{"version": 999, "seq": 2}'
    _, run = await orchestration.load(runtime, record.id)
    assert run == Run.replay(record.id, await ledger.events(record.id))
    await orchestration.advance(runtime, record.id, launcher=launch)
    await orchestration.execute_attempt(runtime, record.id, DAY, 1)
    assert ledger.snapshot_of(record.id)["version"] == 1


@pytest.mark.anyio
async def test_a_tick_launches_at_most_its_bound_and_the_next_tick_goes_on():
    runtime = engine(wide_graph(), tick_seconds=15.0, launches_per_tick=4)
    record, launched, launch = await started(runtime, **wide(10))
    claims = counted(runtime.ledger, "claim_launch")
    _, run = await orchestration.load(runtime, record.id)
    ready = run.ready()
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.launched, tick.pending, tick.sleep_seconds) == (tuple(ready[:4]), True, 1.0)
    assert tick.to_dict()["pending"] is True and len(claims) == 4
    # The next tick costs nothing for the attempts launched already, whose workers have not
    # started yet, and launches the next four.
    tick = await orchestration.advance(runtime, record.id, launcher=launch, reconcile=False)
    assert (tick.launched, tick.pending, len(claims)) == (tuple(ready[4:8]), True, 8)
    tick = await orchestration.advance(runtime, record.id, launcher=launch, reconcile=False)
    assert (tick.launched, tick.pending, tick.sleep_seconds) == (tuple(ready[8:]), False, 15.0)
    assert [step for _, step, _ in launched] == ready, "each launched once, in order"


@pytest.mark.anyio
async def test_follow_ups_of_in_flight_attempts_count_against_the_bound():
    runtime = engine(wide_graph(), launches_per_tick=2)
    fake = children(runtime)
    record, _, launch = await started(runtime, **wide(3))
    for _ in range(2):
        await orchestration.advance(runtime, record.id, launcher=launch)
    for *_, child in fake.dispatched:
        fake.status[child] = "failed"
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (len(tick.lost), tick.launched, tick.pending) == (2, (), True)
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (len(tick.lost), tick.pending) == (1, False)


class Concurrent(Children):
    """Dispatches that take a while, some of which fail after the claim landed."""

    def __init__(self, failing: set[str]) -> None:
        super().__init__()
        self.failing = failing
        self.active = 0
        self.most = 0

    async def dispatch(self, run_id: str, step_id: str, attempt: int, workflow_run_id: str) -> None:
        self.active += 1
        self.most = max(self.most, self.active)
        try:
            await asyncio.sleep(0.01)
            if step_id in self.failing:
                raise ConnectionError("queue unreachable")
            await super().dispatch(run_id, step_id, attempt, workflow_run_id)
        finally:
            self.active -= 1


@pytest.mark.anyio
async def test_dispatches_run_a_few_at_once_and_a_failed_one_leaves_its_claim_to_follow_up():
    fake = Concurrent(set())
    runtime = Runtime(
        MemoryLedger(), ScriptedRunner(), wide_graph(), clock=Clock(), workflow_status=fake
    )
    record = await orchestration.start_run(
        runtime, starter=fake.coordinators, checks=True, **wide(20)
    )
    _, run = await orchestration.load(runtime, record.id)
    ready = run.ready()
    fake.failing = set(ready[::3])
    tick = await orchestration.advance(runtime, record.id, launcher=fake)
    assert tick.launched == tuple(step for step in ready if step not in fake.failing)
    assert 1 < fake.most <= orchestration.DISPATCH_CONCURRENCY
    launches = await runtime.ledger.launches(record.id)
    assert sorted(step for step, _ in launches) == ready, "every claim stays, dispatched or not"
    # The runtime has no record of the workflows that failed to dispatch: the next reconciling
    # tick dispatches them again under the ids their claims hold.
    fake.failing = set()
    tick = await orchestration.advance(runtime, record.id, launcher=fake)
    assert tick.redispatched == tuple(ready[::3]) and tick.launched == ()
    assert {child for *_, child in fake.dispatched} == set(launches.values())


@pytest.mark.anyio
async def test_a_full_pool_is_claimed_once_a_tick_and_its_other_steps_wait():
    runtime = engine(pooled(1), tick_seconds=6.0)
    record, _, launch = await started(runtime, **days("bronze/p", 1, 3))
    claims = counted(runtime.ledger, "claim_launch")
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.launched, tick.pending, tick.sleep_seconds) == ((POOLED[0],), False, 2.0)
    assert [call[1] for call in claims] == list(POOLED[:2]), "the third never asks"


@pytest.mark.anyio
async def test_every_retry_due_is_woken_in_one_append(runtime):
    record, _, launch = await started(runtime, **days("bronze/a", 1, 3))
    await orchestration.advance(runtime, record.id, launcher=launch)
    _, run = await orchestration.load(runtime, record.id)
    for step_id in run.ready():
        attempt = AttemptId(step_id, 1)
        await orchestration.record(runtime, record.id, StepStarted(attempt, NOW))
        await orchestration.record(runtime, record.id, StepFailed(attempt, "flaky", True, NOW))
    appends = counted(runtime.ledger, "append")
    runtime.clock.now += timedelta(seconds=11)
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert len(appends) == 1 and [type(event) for event in appends[0][2]] == [StepReady] * 3
    assert len(tick.launched) == 3


@pytest.mark.anyio
async def test_creating_the_widest_run_is_one_write_and_reads_only_what_the_plan_consults():
    runtime = engine(wide_graph())
    creates = counted(runtime.ledger, "create_run")
    reads = counted(runtime.ledger, "materializations")
    appends = counted(runtime.ledger, "append")
    record, _, _ = await started(runtime, **wide(MAX_STEPS_PER_RUN))
    assert record.steps == MAX_STEPS_PER_RUN
    assert len(creates) == 1 and len(creates[0][1]) == MAX_STEPS_PER_RUN + 1
    assert (reads, appends) == ([((),)], []), "the selection reads no unselected upstream"
    with pytest.raises(PlanError, match="a run allows 2000"):
        await started(runtime, **wide(MAX_STEPS_PER_RUN + 1))
    # A model whose upstream is not selected asks about that upstream alone.
    for step_id in list((await orchestration.load(runtime, record.id))[1].steps)[:3]:
        for event in succeeded(step_id):
            await orchestration.record(runtime, record.id, event)
    reads.clear()
    model, _, _ = await started(runtime, **wide(3, "silver/w"))
    assert reads == [(("bronze/w",),)] and model.steps == 3


def counted(target: object, name: str) -> list[tuple]:
    """Records the arguments of every call of ``target.name``, which still does its work."""
    calls: list[tuple] = []
    real = getattr(target, name)

    async def recorded(*args, **kwargs):
        calls.append(args)
        return await real(*args, **kwargs)

    setattr(target, name, recorded)
    return calls


@pytest.mark.anyio
async def test_a_follow_up_the_bound_cut_short_goes_on_where_it_stopped():
    """Review of #1148: with a budget of two, the first two attempts' workflows stayed pending
    and every reconciling tick dispatched them again, so the third, whose workflow failed, was
    never recorded lost. A tick now returns where its round stopped, and the next one goes on
    from there."""
    runtime = engine(wide_graph(), launches_per_tick=2)
    fake = children(runtime)
    record, _, launch = await started(runtime, **wide(3))
    first = await orchestration.advance(runtime, record.id, launcher=launch)
    second = await orchestration.advance(runtime, record.id, launcher=launch, reconcile=False)
    a, b, c = first.launched + second.launched
    await orchestration.record(runtime, record.id, StepStarted(AttemptId(c, 1), NOW))
    fake.status[fake.child(a, 1)] = fake.status[fake.child(b, 1)] = "pending"
    fake.status[fake.child(c, 1)] = "failed"
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.redispatched, tick.lost, tick.cursor, tick.pending) == ((a, b), (), c, True)
    assert tick.to_dict()["cursor"] == c
    # The next tick goes on with the attempt the round has not reached yet, and the round ends.
    tick = await orchestration.advance(runtime, record.id, launcher=launch, cursor=tick.cursor)
    assert (tick.lost, tick.redispatched, tick.cursor) == ((c,), (), None)
    assert (await step_view(runtime, record.id, c))["state"] == "retrying"
    # A new round starts at the plan's first step.
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert (tick.redispatched, tick.cursor, tick.pending) == ((a, b), None, False)
    # A cursor between attempts goes on at the next one; one past every attempt in flight ends
    # the round at once; a tick that does not follow up hands the cursor on.
    tick = await orchestration.advance(runtime, record.id, launcher=launch, cursor=f"{a}!")
    assert (tick.redispatched, tick.cursor) == ((b,), None)
    tick = await orchestration.advance(runtime, record.id, launcher=launch, cursor="~")
    assert (tick.redispatched, tick.cursor) == ((), None)
    tick = await orchestration.advance(
        runtime, record.id, launcher=launch, reconcile=False, cursor=b
    )
    assert (tick.redispatched, tick.cursor) == ((), b)


@pytest.mark.anyio
async def test_a_round_of_pending_workflows_ends_and_leaves_the_launches_their_budget():
    """Review of #1148, round 2: three workflows that stay pending and a budget of two made the
    cursor cycle through them forever, every tick dispatching them again, and a fourth ready
    step was never launched. A round goes once through the attempts and ends; the ticks below
    are the coordinator's, which goes on with an unfinished round and otherwise lets the short
    sleep of a tick at its bound leave the next one to the launches."""
    runtime = engine(wide_graph(), launches_per_tick=3)
    fake = children(runtime)
    record, _, launch = await started(runtime, **wide(4))
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    a, b, c = tick.launched
    for step_id in (a, b, c):
        fake.status[fake.child(step_id, 1)] = "pending"
    runtime.launches_per_tick = 2
    cursor, pending, ticks = None, False, []
    for _ in range(4):
        reconcile = cursor is not None or not pending
        tick = await orchestration.advance(
            runtime, record.id, launcher=launch, reconcile=reconcile, cursor=cursor
        )
        cursor, pending = tick.cursor, tick.pending
        ticks.append((tick.redispatched, tick.launched, tick.cursor))
        if tick.launched:
            break
    _, run = await orchestration.load(runtime, record.id)
    d = list(run.steps)[3]
    assert ticks == [((a, b), (), c), ((c,), (d,), None)], "one round, then the launch"
    assert cursor is None and not pending
    # Every pending workflow was dispatched again once in the round, and none more.
    assert sorted(child for *_, child in fake.dispatched).count(fake.child(a, 1)) == 2


@pytest.mark.anyio
async def test_a_follow_up_the_bound_stops_asks_about_little_more_than_it_acts_on():
    runtime = engine(wide_graph())
    fake = children(runtime)
    record, _, launch = await started(runtime, **wide(20))
    assert len((await orchestration.advance(runtime, record.id, launcher=launch)).launched) == 20
    for *_, child in fake.dispatched:
        fake.status[child] = "failed"
    fake.asked.clear()
    runtime.launches_per_tick = 3
    tick = await orchestration.advance(runtime, record.id, launcher=launch)
    assert len(tick.lost) == 3 and len(fake.asked) == orchestration.STATUS_CONCURRENCY
    _, run = await orchestration.load(runtime, record.id)
    assert tick.cursor == list(run.steps)[3]


class LongFailures(ScriptedRunner):
    """Fails every step with an error far longer than an event carries."""

    error = "BigQueryError: " + "x" * 20_000

    async def run(self, request: StepRequest) -> StepOutcome:
        self.requests.append(request)
        return StepOutcome(error=self.error, retryable=True)


@pytest.mark.anyio
async def test_a_failure_keeps_its_full_error_in_the_step_log_and_the_event_its_first_chars():
    """Review of #1148: errors were unbounded in the log's events and in every snapshot."""
    runtime = engine(graph(), tick_seconds=5.0)
    runtime.runner = LongFailures()
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)
    report = await orchestration.execute_attempt(runtime, record.id, DAY, 1)
    assert report is not None and report.outcome == "failed"
    tail = await runtime.ledger.read_log(record.id, DAY, 1)
    assert tail is not None and tail.endswith(LongFailures.error), "the full error is in the log"
    failed = [e for e in await runtime.ledger.events(record.id) if isinstance(e, StepFailed)]
    assert [e.error for e in failed] == [LongFailures.error[:MAX_ERROR_CHARS]]
    _, run = await orchestration.load(runtime, record.id)
    assert run.steps[DAY].error == LongFailures.error[:MAX_ERROR_CHARS]
    assert memory(runtime).snapshot_of(record.id)["steps"][DAY]["error"] == run.steps[DAY].error
    # A lost attempt's reason and an abandoned run's are cut to the same bound.
    lost = await orchestration.report_lost(runtime, record.id, DAY, 2, "y" * 5_000)
    assert lost is None, "attempt 2 is not launched yet, so the run does not expect it"
    abandoned = await orchestration.abandon(
        runtime, record.id, "z" * 5_000, coordinator=record.workflow_run_id
    )
    assert abandoned is None
    _, run = await orchestration.load(runtime, record.id)
    assert run.error is not None and len(run.error) == MAX_ERROR_CHARS


class Refusing(ScriptedRunner):
    """Fails every step for good, as a schema or permission error does."""

    async def run(self, request: StepRequest) -> StepOutcome:
        self.requests.append(request)
        return StepOutcome(error="Forbidden: access denied to the dataset", retryable=False)


@pytest.mark.anyio
async def test_a_log_tail_that_cannot_be_kept_never_changes_the_attempts_outcome(runtime):
    """Review of #1148, round 2: a failed log write once kept the outcome from being recorded,
    and the attempt workflow's fallback recorded the write's error as a retryable lost attempt,
    losing the diagnosis and scheduling attempt 2."""
    runtime.runner = Refusing()
    record, _, launch = await started(runtime, **one_day())
    await orchestration.advance(runtime, record.id, launcher=launch)

    async def write_log(*_args):
        raise ConnectionError("ledger unreachable")

    runtime.ledger.write_log = write_log
    report = await orchestration.execute_attempt(runtime, record.id, DAY, 1)
    assert report is not None and report.outcome == "failed"
    events = await runtime.ledger.events(record.id)
    failed = [event for event in events if isinstance(event, StepFailed)]
    assert [(event.error, event.retryable) for event in failed] == [
        ("Forbidden: access denied to the dataset", False)
    ]
    assert not any(isinstance(event, StepRetryScheduled) for event in events)
    step = await step_view(runtime, record.id)
    assert (step["state"], step["attempt"]) == ("failed", 1)
    assert (await orchestration.load(runtime, record.id))[1].state.value == "failed"


def full_pools_graph(prefix: str = "") -> Graph:
    """A hundred ingestions, each with a pool of one seat, and one without a pool after them."""
    assets = {
        f"bronze/{prefix}a{index:03}": Asset(
            f"bronze/{prefix}a{index:03}", "ingestion", pool=f"{prefix}p{index}"
        )
        for index in range(100)
    }
    assets[f"bronze/{prefix}z"] = Asset(f"bronze/{prefix}z", "ingestion")
    return Graph(assets, pool_limits={f"{prefix}p{index}": 1 for index in range(100)})


async def ready_behind_full_pools(runtime: Runtime) -> list[tuple]:
    """Fills every pool with one run, then ticks another as the coordinator does: what each of
    its first ticks launched, where its pass stopped, and whether it was pending."""
    keys = list(runtime.graph.assets)
    holder, _, launch = await started(runtime, job=None, assets=keys[:-1], start=None, end=None)
    assert len((await orchestration.advance(runtime, holder.id, launcher=launch)).launched) == 100
    record, _, _ = await started(runtime, job=None, assets=keys, start=None, end=None)
    cursor, launch_cursor, pending, ticks = None, None, False, []
    for _ in range(2):
        tick = await orchestration.advance(
            runtime,
            record.id,
            launcher=launch,
            reconcile=cursor is not None or not pending,
            cursor=cursor,
            launch_cursor=launch_cursor,
        )
        cursor, launch_cursor, pending = tick.cursor, tick.launch_cursor, tick.pending
        ticks.append((tick.launched, tick.launch_cursor, tick.pending, tick.sleep_seconds))
    return ticks


@pytest.mark.anyio
async def test_a_ready_step_with_room_never_waits_behind_steps_in_full_pools():
    """Review of #1148, round 3: a hundred full pools' refusals spent a tick's budget before an
    unpooled step, and every tick began again at the first ready step, so it never launched.
    Launches go in passes now, and the next tick goes on where the last one stopped."""
    runtime = engine(full_pools_graph(), tick_seconds=6.0)
    assert runtime.launches_per_tick == 100
    ticks = await ready_behind_full_pools(runtime)
    assert ticks == [
        ((), "bronze/z", True, 1.0),
        (("bronze/z",), None, False, 2.0),
    ], "it launches in the second tick, and the steps the pass went by wait for the next"


async def pending_behind_a_round(runtime: Runtime) -> tuple[RunRecord, Children, str]:
    """Two hundred launched attempts whose workflows stay pending, and one more ready step: a
    round of follow-ups takes two ticks of a budget of 100. Returns the run, its launcher and
    the step still to launch."""
    runtime.launches_per_tick = 200
    record, _, launch = await started(runtime, **wide(201))
    first = await orchestration.advance(runtime, record.id, launcher=launch)
    assert len(first.launched) == 200
    for step_id in first.launched:
        launch.status[launch.child(step_id, 1)] = "pending"
    runtime.launches_per_tick = 100
    _, run = await orchestration.load(runtime, record.id)
    return record, launch, list(run.steps)[200]


async def coordinated(
    runtime: Runtime, record: RunRecord, launch: Children, *, wake_after: float, most: int = 8
) -> list[orchestration.Tick]:
    """The coordinator's own loop on the run, its ticks run by :func:`advance` and each of its
    sleeps ending ``wake_after`` seconds later without a ping; stopped after the first tick that
    launched, or after ``most`` ticks. Returns the ticks."""
    now = [NOW]
    ticks: list[orchestration.Tick] = []

    async def tick(run_id, reconcile, cursor=None, launch_cursor=None, seen=None, quiet=None):
        result = await orchestration.advance(
            runtime,
            run_id,
            launcher=launch,
            reconcile=reconcile,
            cursor=cursor,
            launch_cursor=launch_cursor,
            seen=seen,
            quiet_seconds=quiet,
        )
        ticks.append(result)
        if result.launched or len(ticks) >= most:
            return orchestration.Tick("stopped", True, (), 0.0).to_dict()
        return json.loads(json.dumps(result.to_dict()))  # as the Workflow SDK hands it back

    class Waker:
        def __init__(self, _pings) -> None:
            pass

        async def wait(self, seconds: int, seen: int) -> bool:
            now[0] += timedelta(seconds=wake_after)
            return False

    metadata = SimpleNamespace(run_id=record.workflow_run_id)
    with (
        patch.object(workflows, "tick", tick),
        patch.object(workflows, "_Waker", Waker),
        patch.object(workflows, "Ping", SimpleNamespace(wait=lambda **_: None)),
        patch.object(workflows.workflow, "now", lambda: now[0]),
        patch.object(workflows.workflow, "get_workflow_metadata", lambda: metadata),
    ):
        await workflows.pipeline_run.func(run_id=record.id)
    return ticks


def launched_after_one_round(ticks: list[orchestration.Tick], last: str) -> None:
    """The round took two ticks and dispatched each pending workflow once; the next tick, though
    the interval had passed, left the budget to the launches."""
    assert [(tick.reconciled, len(tick.redispatched), tick.launched) for tick in ticks] == [
        (True, 100, ()),
        (True, 100, ()),
        (False, 0, (last,)),
    ]
    assert (ticks[-1].cursor, ticks[-1].launch_cursor) == (None, None)


@pytest.mark.anyio
@pytest.mark.parametrize(("interval", "wake_after"), [(1.0, 1.0), (15.0, 16.0)])
async def test_the_coordinator_gives_the_launches_the_budget_after_every_round(
    interval, wake_after
):
    """Review of #1148, round 4: once the interval had passed, the coordinator started a new
    round after every round, two ticks each, and the launches never got the budget. A new round
    now starts only once no pass of launches is unfinished, however long the sleeps last."""
    runtime = engine(wide_graph(), tick_seconds=interval)
    record, launch, last = await pending_behind_a_round(runtime)
    launched_after_one_round(
        await coordinated(runtime, record, launch, wake_after=wake_after), last
    )


@pytest.mark.anyio
async def test_a_tick_asked_to_follow_up_while_launches_are_unfinished_launches_instead():
    runtime = engine(wide_graph())
    record, launch, last = await pending_behind_a_round(runtime)
    tick = await orchestration.advance(runtime, record.id, launcher=launch, launch_cursor=last)
    assert (tick.reconciled, tick.redispatched, tick.launched) == (False, (), (last,))
    assert tick.to_dict()["reconciled"] is False
    # An unfinished round goes on whatever the launches' pass.
    tick = await orchestration.advance(
        runtime, record.id, launcher=launch, cursor=last, launch_cursor=last
    )
    assert tick.reconciled and tick.cursor is None
