"""The service and its workflows end to end on the Workflow SDK's local world.

The local world is a process singleton whose embedded queue runs on the event loop that first
used it, so every test here shares one loop, and no other module drives workflows.
"""

import asyncio
import os
import tempfile
import time
from contextlib import nullcontext
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

# The local world is a process singleton that reads its data directory once.
os.environ.setdefault("WORKFLOW_LOCAL_DATA_DIR", tempfile.mkdtemp(prefix="engine-workflow-"))

import httpx  # noqa: E402
import ibis  # noqa: E402
import ibis.expr.types as ir  # noqa: E402
import pytest  # noqa: E402
from engine_bigquery import CATALOG as BQ_CATALOG  # noqa: E402
from engine_bigquery import LOCATION, BigQuery  # noqa: E402
from engine_bigquery import warehouse as bigquery_warehouse  # noqa: E402
from google.api_core.exceptions import Forbidden  # noqa: E402
from vercel import workflow  # noqa: E402
from vercel.workflow._internal import world  # noqa: E402
from vercel.workflow._internal.runtime import get_all_workflow_run_events  # noqa: E402

import segmentstream as s  # noqa: E402
from segmentstream.engine import orchestration, platform_events, workflows  # noqa: E402
from segmentstream.engine import runtime as engine_runtime  # noqa: E402
from segmentstream.engine.core import (  # noqa: E402
    MAX_STEPS_PER_RUN,
    Asset,
    DailyCalendar,
    Graph,
    Job,
    Output,
    RetryPolicy,
    StepFailed,
    StepStarted,
)
from segmentstream.engine.execution import DefinitionsRunner  # noqa: E402
from segmentstream.engine.ledger import MemoryLedger  # noqa: E402
from segmentstream.engine.project import PROJECT_ATTRIBUTE  # noqa: E402
from segmentstream.engine.runner import Carried, StepOutcome, StepRequest  # noqa: E402
from segmentstream.engine.runtime import Runtime  # noqa: E402
from segmentstream.engine.service import create_app  # noqa: E402
from segmentstream.warehouse._journal import Journal  # noqa: E402


class Runner:
    def __init__(self) -> None:
        self.events: list[tuple[str, str, int, float]] = []
        self.fail_once: set[str] = set()
        self.delay = 0.05

    async def run(self, request: StepRequest) -> StepOutcome:
        self.events.append(("start", request.step.id, request.attempt, time.monotonic()))
        await asyncio.sleep(self.delay)
        self.events.append(("end", request.step.id, request.attempt, time.monotonic()))
        if request.step.id in self.fail_once:
            self.fail_once.discard(request.step.id)
            return StepOutcome(error="flaky upstream api", retryable=True)
        return StepOutcome((Output(request.step.asset, f"acme.{request.step.asset}", 10),))


def graph() -> Graph:
    calendar = DailyCalendar(date(2026, 1, 1))
    return Graph(
        {
            "bronze/a": Asset(
                "bronze/a", "ingestion", calendar=calendar, retry=RetryPolicy(2, 1.0, 1.0, False)
            ),
            "silver/b": Asset("silver/b", "model", ("bronze/a",), calendar=calendar),
            "gold/c": Asset("gold/c", "model", ("silver/b",), frozenset({"silver/b"})),
        },
        jobs={"daily": Job("daily", ("bronze/a", "silver/b", "gold/c"))},
    )


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="module", autouse=True)
async def shared_loop():
    """Holds the module's event loop open across its tests, for the local world's queue."""
    yield


async def wait_terminal(client: httpx.AsyncClient, run_id: str, timeout: float = 60.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        view = (await client.get(f"/api/pipeline/runs/{run_id}")).json()
        if view["state"] in ("succeeded", "failed", "cancelled"):
            return view
        await asyncio.sleep(0.2)
    raise AssertionError(f"run {run_id} did not finish: {view['state']}")


@pytest.mark.anyio
async def test_runs_end_to_end_on_the_local_world():
    runner = Runner()
    rt = Runtime(MemoryLedger(), runner, graph(), tick_seconds=1.0, clock=lambda: datetime.now(UTC))
    engine_runtime.configure(rt)
    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app(rt)), base_url="http://engine"
        ) as client:
            index = (await client.get("/api/pipeline")).json()
            assert index["jobs"] == ["daily"] and index["assets"] == 3
            assert (await client.get("/api/pipeline/definitions")).json()["jobs"][0][
                "name"
            ] == "daily"

            # 1. A job run: three bronze days, then silver, then gold; node by node.
            response = await client.post(
                "/api/pipeline/runs",
                json={"job": "daily", "startDate": "2026-01-01", "endDate": "2026-01-03"},
            )
            assert response.status_code == 202, response.text
            run_id = response.json()["runId"]
            view = await wait_terminal(client, run_id)
            assert view["state"] == "succeeded", view
            assert {step["state"] for step in view["steps"]} == {"succeeded"}
            bronze_end = max(
                t
                for kind, sid, _, t in runner.events
                if kind == "end" and sid.startswith("bronze/")
            )
            silver_start = min(
                t
                for kind, sid, _, t in runner.events
                if kind == "start" and sid.startswith("silver/")
            )
            assert silver_start >= bronze_end, "silver started before every bronze chunk finished"
            bronze_starts = sorted(
                t
                for kind, sid, _, t in runner.events
                if kind == "start" and sid.startswith("bronze/")
            )
            assert bronze_starts[-1] - bronze_starts[0] < runner.delay, (
                "bronze chunks did not run concurrently"
            )
            log = await client.get(f"/api/pipeline/runs/{run_id}/steps/bronze/a@2026-01-01/logs")
            assert log.status_code == 200 and log.json()["stepId"] == "bronze/a@2026-01-01"
            listed = (await client.get("/api/pipeline/runs")).json()["runs"]
            assert listed[0]["id"] == run_id and listed[0]["state"] == "succeeded"
            assert listed[0]["selection"]["start"] == "2026-01-01"
            assert view["startedAt"] is not None and view["completedAt"] is not None
            assert view["startedAt"] <= view["completedAt"] <= view["updatedAt"]
            first = view["steps"][0]
            assert first["completedAt"] is not None
            # A step carries its partitions as ranges, never every key; the run is all there.
            assert first["partitionRanges"] == [["2026-01-01", "2026-01-01"]]
            assert "keys" not in first and "partitionRangesComplete" not in first
            assert view["complete"] is True
            assert [(a["attempt"], a["outcome"]) for a in first["attempts"]] == [(1, "succeeded")]
            steps = (await client.get(f"/api/pipeline/runs/{run_id}/steps")).json()
            assert steps["state"] == "succeeded" and len(steps["steps"]) == len(view["steps"])
            assert steps["complete"] is True
            logs = (await client.get(f"/api/pipeline/runs/{run_id}/logs")).json()
            assert logs["run"]["id"] == run_id and logs["run"]["state"] == "succeeded"
            assert (logs["runId"], logs["state"], logs["steps"]) == (run_id, "succeeded", [])
            assert logs["complete"] is True and logs["run"]["complete"] is True

            # 2. A retry: the first attempt fails, the engine waits a second and runs attempt 2.
            runner.events.clear()
            runner.fail_once.add("bronze/a@2026-01-02")
            response = await client.post(
                "/api/pipeline/runs",
                json={"assets": ["bronze/a"], "startDate": "2026-01-02", "endDate": "2026-01-02"},
            )
            view = await wait_terminal(client, response.json()["runId"])
            assert view["state"] == "succeeded"
            step = view["steps"][0]
            assert (step["attempt"], step["failures"], step["error"]) == (
                2,
                1,
                "flaky upstream api",
            )
            assert [a for kind, _, a, _ in runner.events if kind == "start"] == [1, 2]
            assert [(a["attempt"], a["outcome"]) for a in step["attempts"]] == [
                (1, "failed"),
                (2, "succeeded"),
            ]
            assert step["attempts"][0]["error"] == "flaky upstream api"
            logs = (await client.get(f"/api/pipeline/runs/{view['id']}/logs")).json()
            assert [(s["stepId"], s["error"]) for s in logs["steps"]] == [
                ("bronze/a@2026-01-02", "flaky upstream api")
            ]
            jobs = (await client.get("/api/pipeline/runs", params={"kind": "job"})).json()["runs"]
            assert view["id"] not in [run["id"] for run in jobs]
            assets = (await client.get("/api/pipeline/runs", params={"kind": "assets"})).json()
            assert [run["id"] for run in assets["runs"]] == [view["id"]]

            # 3. Cancellation while a step runs: the step finishes, nothing else starts.
            runner.events.clear()
            runner.delay = 1.5
            response = await client.post(
                "/api/pipeline/runs",
                json={"job": "daily", "startDate": "2026-01-01", "endDate": "2026-01-01"},
            )
            run_id = response.json()["runId"]
            for _ in range(50):
                view = (await client.get(f"/api/pipeline/runs/{run_id}")).json()
                if any(step["state"] == "running" for step in view["steps"]):
                    break
                await asyncio.sleep(0.1)
            cancelled = await client.post(f"/api/pipeline/runs/{run_id}/cancel")
            assert cancelled.status_code == 202
            assert cancelled.json()["run"]["cancelRequestedAt"] is not None
            view = await wait_terminal(client, run_id)
            assert view["state"] == "cancelled"
            states = {step["id"]: step["state"] for step in view["steps"]}
            assert states["bronze/a@2026-01-01"] == "succeeded"
            assert states["silver/b@2026-01-01"] == "cancelled" and states["gold/c"] == "cancelled"
            assert (await client.post(f"/api/pipeline/runs/{run_id}/cancel")).status_code == 409

            # 4. Refusals.
            assert (
                await client.post("/api/pipeline/runs", json={"job": "nope"})
            ).status_code == 404
            assert (
                await client.post("/api/pipeline/runs", json={"assets": ["bronze/a"]})
            ).status_code == 422
            assert (await client.post("/api/pipeline/runs", json={})).status_code == 400
            assert (await client.get("/api/pipeline/runs/nope")).status_code == 404
            assert (await client.get("/api/pipeline/runs/nope/logs")).status_code == 404
            assert (
                await client.get("/api/pipeline/runs", params={"beforeId": "x"})
            ).status_code == 400

            # 5. Idempotent starts and list pages.
            runner.delay = 0.05
            await idempotent_starts_and_pages(client)
    finally:
        engine_runtime.configure(None)


async def idempotent_starts_and_pages(client: httpx.AsyncClient) -> None:
    """Starts with idempotency keys, and pages of the run list; runs on the test's own loop."""
    body = {
        "job": "daily",
        "startDate": "2026-01-01",
        "endDate": "2026-01-01",
        "idempotencyKey": "acme-key-1",
    }
    first = await client.post("/api/pipeline/runs", json=body)
    assert first.status_code == 202, first.text
    run_id = first.json()["runId"]
    assert first.json()["run"]["id"] == run_id and first.json()["run"]["job"] == "daily"
    replay = await client.post("/api/pipeline/runs", json=body)
    assert replay.status_code == 202 and replay.json()["runId"] == run_id
    changed = await client.post("/api/pipeline/runs", json={**body, "endDate": "2026-01-02"})
    assert changed.status_code == 409
    found = await client.get("/api/pipeline/runs", params={"idempotencyKey": "acme-key-1"})
    assert [run["id"] for run in found.json()["runs"]] == [run_id]
    missing = await client.get("/api/pipeline/runs", params={"idempotencyKey": "other"})
    assert missing.json() == {"runs": []}
    await wait_terminal(client, run_id)

    second = await client.post("/api/pipeline/runs", json={**body, "idempotencyKey": "k2"})
    second_id = second.json()["runId"]
    await wait_terminal(client, second_id)
    page = (await client.get("/api/pipeline/runs", params={"limit": 1})).json()["runs"]
    assert [run["id"] for run in page] == [second_id]
    rest = await client.get(
        "/api/pipeline/runs",
        params={"limit": 1, "before": page[0]["createdAt"], "beforeId": second_id},
    )
    assert [run["id"] for run in rest.json()["runs"]] == [run_id]
    by_job = await client.get("/api/pipeline/runs", params={"job": "other"})
    assert by_job.json() == {"runs": []}


# ---- the workflows: reports, pings and the backstop ---------------------------------------

TERMINAL = ("completed", "failed", "cancelled")


class QuickRunner:
    """Works for ``delay`` seconds (per attempt in ``delays``), and while ``gate`` is set until
    it is released, then writes past its fence."""

    def __init__(self) -> None:
        self.requests: list[tuple[str, int]] = []
        self.ended: list[tuple[str, int]] = []
        self.written: list[tuple[str, int]] = []
        self.delay = 0.05
        self.delays: dict[int, float] = {}
        self.gate: asyncio.Event | None = None

    async def run(self, request: StepRequest) -> StepOutcome:
        key = (request.step.id, request.attempt)
        self.requests.append(key)
        await asyncio.sleep(self.delays.get(request.attempt, self.delay))
        if self.gate is not None:
            await self.gate.wait()
        self.ended.append(key)
        publish = getattr(request, "publish", None)
        async with publish("ss-test-workspace.bronze.a") if publish is not None else nullcontext():
            self.written.append(key)
        return StepOutcome((Output(request.step.asset, f"acme.{request.step.asset}", 1),))


def pair_graph() -> Graph:
    calendar = DailyCalendar(date(2026, 1, 1))
    return Graph(
        {
            "bronze/a": Asset(
                "bronze/a", "ingestion", calendar=calendar, retry=RetryPolicy(2, 1.0, 1.0, False)
            ),
            "silver/b": Asset("silver/b", "model", ("bronze/a",), calendar=calendar),
        },
        jobs={"daily": Job("daily", ("bronze/a", "silver/b"))},
    )


@pytest.fixture
def engine():
    rt = Runtime(
        MemoryLedger(),
        QuickRunner(),
        pair_graph(),
        tick_seconds=30.0,
        clock=lambda: datetime.now(UTC),
    )
    engine_runtime.configure(rt)
    try:
        yield rt
    finally:
        engine_runtime.configure(None)


class WithoutCoordinator:
    """Claims a coordinator id with each run and starts nothing: the test drives the run."""

    def new_run_id(self) -> str:
        return workflows.starter.new_run_id()

    async def dispatch(self, run_id: str, workflow_run_id: str) -> None:
        return None


without_coordinator = WithoutCoordinator()


async def settled(run: workflow.Run, timeout: float = 30.0) -> str:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        status = await run.status()
        if status in TERMINAL:
            return status
        await asyncio.sleep(0.1)
    raise AssertionError(f"workflow run {run.run_id} is still {await run.status()}")


async def finished(rt: Runtime, run_id: str, timeout: float) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        view = await orchestration.run_view(rt, run_id)
        if view["state"] in ("succeeded", "failed", "cancelled"):
            return view
        await asyncio.sleep(0.1)
    raise AssertionError(f"run {run_id} is still {view['state']} after {timeout} s")


DAY = "bronze/a@2026-01-01"


async def one_day_run(rt: Runtime) -> str:
    """A run of one bronze day whose attempts the test dispatches itself, with no coordinator."""
    record = await orchestration.start_run(
        rt,
        job=None,
        assets=["bronze/a"],
        start=date(2026, 1, 1),
        end=date(2026, 1, 1),
        checks=True,
        starter=without_coordinator,
    )
    return record.id


async def claimed(rt: Runtime, run_id: str, attempt: int = 1) -> str:
    """Claims the day's launch under a fresh attempt workflow id, as a tick does."""
    child = workflows.launcher.new_run_id()
    seen = len(await rt.ledger.events(run_id))
    claim = await rt.ledger.claim_launch(run_id, DAY, attempt, child, as_of=seen, at=rt.clock())
    assert claim.claimed
    return child


async def until(condition, timeout: float = 20.0) -> None:
    """Waits until ``condition()``, a coroutine function or a function returning an awaitable."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if await condition():
            return
        await asyncio.sleep(0.05)
    raise AssertionError("condition not met")


@pytest.mark.anyio
async def test_an_engine_chosen_run_id_starts_a_run_the_sdk_reads_and_repeats_start_nothing(
    engine,
):
    """The mirror of the SDK's start: a run ``get_run`` knows, and a repeat that adds nothing."""
    run_id = await one_day_run(engine)
    child = await claimed(engine, run_id)
    assert await engine.workflow_status(child) == "missing"
    await workflows.launcher.dispatch(run_id, DAY, 1, child)
    await workflows.launcher.dispatch(run_id, DAY, 1, child)
    assert await settled(workflow.get_run(child)) == "completed"
    await workflows.launcher.dispatch(run_id, DAY, 1, child)
    await asyncio.sleep(0.5)
    assert engine.runner.requests == [(DAY, 1)], "one run of the attempt, however often sent"
    assert (await orchestration.run_view(engine, run_id))["steps"][0]["state"] == "succeeded"
    assert await engine.workflow_status(child) == "completed"


@pytest.mark.anyio
async def test_an_attempt_whose_step_fails_reports_itself_lost_and_fails(engine):
    """The attempt's final write fails; its workflow records the loss, then fails visibly."""
    run_id = await one_day_run(engine)
    child = await claimed(engine, run_id)
    real_append = engine.ledger.append

    async def unreachable_for_outcomes(run_id, expected_seq, events, **kwargs):
        if any(type(event).__name__ == "StepSucceeded" for event in events):
            raise ConnectionError("ledger unreachable")
        return await real_append(run_id, expected_seq, events, **kwargs)

    engine.ledger.append = unreachable_for_outcomes
    await workflows.launcher.dispatch(run_id, DAY, 1, child)
    assert await settled(workflow.get_run(child)) == "failed"
    step = (await orchestration.run_view(engine, run_id))["steps"][0]
    assert (step["state"], step["attempt"], step["failures"]) == ("retrying", 2, 1)
    assert step["error"].startswith("lost attempt: FatalError: ")
    assert "ConnectionError: ledger unreachable" in step["error"]
    assert engine.runner.requests == [(DAY, 1)], "the work ran once"


@pytest.mark.anyio
async def test_a_cancelled_attempt_workflow_is_never_retried_over_its_running_step(engine):
    """Review 1 on the SDK: ``terminate`` leaves the executing step running to its end."""
    engine.runner.delay = 1.5
    run_id = await one_day_run(engine)
    child = await claimed(engine, run_id)
    await workflows.launcher.dispatch(run_id, DAY, 1, child)

    async def running() -> bool:
        return (await orchestration.run_view(engine, run_id))["steps"][0]["state"] == "running"

    await until(running)
    await workflow.get_run(child).terminate(reason="cancelled by hand")
    assert await engine.workflow_status(child) == "cancelled"
    tick = await orchestration.advance(engine, run_id, launcher=workflows.launcher)
    assert (tick.cancelled, tick.lost, tick.state, tick.terminal) == ((DAY,), (), "failed", True)
    step = (await orchestration.run_view(engine, run_id))["steps"][0]
    assert step["error"] == f"attempt cancelled: attempt workflow {child} was cancelled"

    async def done() -> bool:
        return engine.runner.ended == [(DAY, 1)]

    await until(done)
    await asyncio.sleep(1.2)  # past the policy's one-second retry delay
    tick = await orchestration.advance(engine, run_id, launcher=workflows.launcher)
    assert tick.launched == ()
    assert engine.runner.requests == [(DAY, 1)], "no attempt overlapped the cancelled one"
    assert engine.runner.written == [], "the cancelled worker stopped at its fence"
    assert (await orchestration.run_view(engine, run_id))["steps"][0]["state"] == "failed"


@pytest.mark.anyio
async def test_a_redelivered_attempt_step_is_retried_without_the_live_worker_writing(engine):
    """Round 2, review 1 on the SDK: the queue delivers the attempt step again mid-run.

    The redelivery fails the step past its retries, so the attempt workflow reports the attempt
    lost and the run retries it, while the first delivery keeps running. The retry succeeds;
    the first worker then reaches its fence and writes and records nothing.
    """
    engine.runner.delays = {1: 2.5}
    run_id = await one_day_run(engine)
    child = await claimed(engine, run_id)
    await workflows.launcher.dispatch(run_id, DAY, 1, child)

    async def step_state(state: str) -> bool:
        return (await orchestration.run_view(engine, run_id))["steps"][0]["state"] == state

    await until(lambda: step_state("running"))
    created = next(
        event
        for event in (await get_all_workflow_run_events(child)).events
        if event.event_type == "step_created"
    )
    workflow_name = workflows.pipeline_attempt.workflow_id
    await world.get_world().queue(
        world.get_queue_name(workflow_name, workflows.QUEUE_NAMESPACE),
        world.WorkflowInvokePayload(
            run_id=child,
            step_id=created.correlation_id,
            step_name=created.event_data.step_name,
            requested_at=datetime.now(UTC),
        ),
    )
    await until(lambda: step_state("retrying"))
    assert await settled(workflow.get_run(child)) == "failed"
    step = (await orchestration.run_view(engine, run_id))["steps"][0]
    assert step["error"].startswith("lost attempt: FatalError: ")
    await asyncio.sleep(1.1)  # the policy's retry delay
    tick = await orchestration.advance(engine, run_id, launcher=workflows.launcher)
    assert tick.launched == (DAY,)
    await until(lambda: step_state("succeeded"))

    async def first_ended() -> bool:
        return (DAY, 1) in engine.runner.ended

    await until(first_ended)
    await asyncio.sleep(0.3)
    assert engine.runner.requests == [(DAY, 1), (DAY, 2)], "the step ran at least once"
    assert engine.runner.written == [(DAY, 2)], "only the current attempt wrote"
    attempts = (await orchestration.run_view(engine, run_id))["steps"][0]["attempts"]
    assert [(a["attempt"], a["outcome"]) for a in attempts] == [(1, "failed"), (2, "succeeded")]


@pytest.mark.anyio
async def test_two_ticks_recovering_one_attempt_dispatch_one_workflow_on_the_sdk(engine):
    """Round 3, review 2 on the SDK: the attempt runs once and records no false loss.

    The launch records a workflow that completed without starting this attempt (it ran another
    run's), and two reconciling ticks at once each claim a replacement: one swap lands and its
    workflow runs the attempt; the other dispatches nothing.
    """
    elsewhere = await one_day_run(engine)
    done = await claimed(engine, elsewhere)
    await workflows.launcher.dispatch(elsewhere, DAY, 1, done)
    assert await settled(workflow.get_run(done)) == "completed"
    run_id = await one_day_run(engine)
    seen = len(await engine.ledger.events(run_id))
    claim = await engine.ledger.claim_launch(run_id, DAY, 1, done, as_of=seen, at=engine.clock())
    assert claim.claimed
    ticks = await asyncio.gather(
        orchestration.advance(engine, run_id, launcher=workflows.launcher),
        orchestration.advance(engine, run_id, launcher=workflows.launcher),
    )
    assert sorted(len(tick.redispatched) for tick in ticks) == [0, 1]
    child = (await engine.ledger.launches(run_id))[(DAY, 1)]
    assert child not in (None, done)
    assert await settled(workflow.get_run(child)) == "completed"
    step = (await orchestration.run_view(engine, run_id))["steps"][0]
    assert (step["state"], step["failures"]) == ("succeeded", 0)
    tick = await orchestration.advance(engine, run_id, launcher=workflows.launcher)
    assert (tick.state, tick.lost) == ("succeeded", ())
    assert engine.runner.requests == [(DAY, 1), (DAY, 1)], "one attempt for each run"


@pytest.mark.anyio
async def test_reports_wake_the_coordinator_long_before_its_tick(engine):
    """With a 30 s tick, a two-node run ends in seconds only if every report wakes it.

    Each launch claim is slowed so attempts report while the tick that launched them still
    runs: such a ping is kept as ``hook_received`` and consumed by the coordinator's next wait.
    """
    real_claim = engine.ledger.claim_launch

    async def slow_claim(*args, **kwargs):
        claim = await real_claim(*args, **kwargs)
        await asyncio.sleep(0.4)
        return claim

    engine.ledger.claim_launch = slow_claim
    began = time.monotonic()
    record = await orchestration.start_run(
        engine,
        job="daily",
        assets=None,
        start=date(2026, 1, 1),
        end=date(2026, 1, 2),
        checks=True,
        starter=workflows.starter,
    )
    view = await finished(engine, record.id, timeout=20.0)
    assert view["state"] == "succeeded", view
    assert time.monotonic() - began < 20.0

    events = (await get_all_workflow_run_events(record.workflow_run_id)).events
    open_steps: set[str] = set()
    during_tick = 0
    for event in events:
        if event.event_type == "step_started":
            open_steps.add(str(event.correlation_id))
        elif event.event_type in ("step_completed", "step_failed"):
            open_steps.discard(str(event.correlation_id))
        elif event.event_type == "hook_received" and open_steps:
            during_tick += 1
    assert during_tick >= 1, "no report arrived while a tick ran"
    coordinator = workflow.get_run(record.workflow_run_id)
    assert await settled(coordinator) == "completed"


@pytest.mark.anyio
async def test_the_backstop_reads_a_failed_attempt_workflow_through_the_sdk(engine):
    """An attempt workflow that failed without reporting is recorded lost on a reconciling tick."""
    run_id = await one_day_run(engine)
    # An attempt workflow of a run the ledger does not know fails and has nothing to report to.
    gone = await workflow.start(
        workflows.pipeline_attempt, run_id="unknown-run", step_id=DAY, attempt_number=1
    )
    assert await settled(gone) == "failed"
    assert await engine.workflow_status(gone.run_id) == "failed"
    # It stands for this run's launched attempt, which never recorded anything.
    seen = len(await engine.ledger.events(run_id))
    claim = await engine.ledger.claim_launch(
        run_id, DAY, 1, gone.run_id, as_of=seen, at=engine.clock()
    )
    assert claim.claimed
    tick = await orchestration.advance(engine, run_id, launcher=workflows.launcher, reconcile=False)
    assert (tick.lost, tick.launched) == ((), ())
    tick = await orchestration.advance(engine, run_id, launcher=workflows.launcher)
    assert tick.lost == (DAY,)
    step = (await orchestration.run_view(engine, run_id))["steps"][0]
    assert step["state"] == "retrying"
    assert step["error"] == (
        f"lost attempt: attempt workflow {gone.run_id} is failed without an outcome"
    )


@pytest.mark.anyio
async def test_a_coordinator_that_keeps_failing_fails_its_run_in_the_ledger(engine, monkeypatch):
    """Review 4 on the SDK: after its last failed tick the coordinator fails the run and ends."""

    async def unreachable(*args, **kwargs):
        raise ConnectionError("ledger unreachable")

    def no_retry(error: Exception) -> Exception:
        return workflow.FatalError(f"{type(error).__name__}: {error}")

    monkeypatch.setattr(orchestration, "advance", unreachable)
    monkeypatch.setattr(workflows, "_backoff", no_retry)
    monkeypatch.setattr(workflows, "MAX_FAILED_TICKS", 2)
    monkeypatch.setattr(engine_runtime, "DEFAULT_TICK_SECONDS", 1.0)
    record = await orchestration.start_run(
        engine,
        job=None,
        assets=["bronze/a"],
        start=date(2026, 1, 1),
        end=date(2026, 1, 1),
        checks=True,
        starter=workflows.starter,
    )
    coordinator = workflow.get_run(record.workflow_run_id)
    assert await settled(coordinator) == "completed"
    view = await orchestration.run_view(engine, record.id)
    assert view["state"] == "failed"
    assert view["error"].startswith("coordinator gave up: FatalError: ")
    assert "ConnectionError: ledger unreachable" in view["error"]
    assert (await engine.ledger.get_run(record.id)).state == "failed"


# ---- platform events: a job run's outcome, sent to the workspace's ontology service -------


class Deliveries:
    """The runtime's event delivery, observed: answers each delivery from ``answers`` in turn,
    then ``delivered``."""

    def __init__(self, *answers: str, rt: Runtime | None = None) -> None:
        self.events: list[dict] = []
        self.answers = list(answers)
        self.rt = rt
        #: The run's state in the ledger as each delivery found it.
        self.states: list[str] = []

    async def __call__(self, event: dict) -> str:
        self.events.append(event)
        if self.rt is not None:
            self.states.append((await self.rt.ledger.get_run(event["run"]["id"])).state)
        return self.answers.pop(0) if self.answers else "delivered"


class FailingRunner(QuickRunner):
    """Fails every attempt of ``bronze/a`` for good."""

    async def run(self, request: StepRequest) -> StepOutcome:
        if request.step.asset == "bronze/a":
            self.requests.append((request.step.id, request.attempt))
            return StepOutcome(error="the source refused", retryable=False)
        return await super().run(request)


async def sent(deliveries: Deliveries, count: int, timeout: float = 30.0) -> list[dict]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if len(deliveries.events) >= count:
            return deliveries.events
        await asyncio.sleep(0.1)
    raise AssertionError(f"{len(deliveries.events)} of {count} events were sent")


async def coordinated_run(rt: Runtime, *, job: str | None) -> str:
    record = await orchestration.start_run(
        rt,
        job=job,
        assets=None if job is not None else ["bronze/a"],
        start=date(2026, 1, 1),
        end=date(2026, 1, 1),
        checks=True,
        starter=workflows.starter,
    )
    assert await settled(workflow.get_run(record.workflow_run_id)) == "completed"
    return record.id


@pytest.mark.anyio
async def test_a_job_run_sends_its_outcome_once_after_reads_see_it(engine):
    deliveries = Deliveries(rt=engine)
    engine.deliver_platform_event = deliveries
    run_id = await coordinated_run(engine, job="daily")
    record = await engine.ledger.get_run(run_id)
    assert record.state == "succeeded"
    assert await sent(deliveries, 1) == [
        {
            "id": platform_events.event_id("job_run.succeeded", run_id),
            "type": "job_run.succeeded",
            "at": record.updated_at.astimezone(UTC)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "run": {"id": run_id, "job": "daily"},
        }
    ]
    assert deliveries.states == ["succeeded"]
    await asyncio.sleep(0.5)
    assert len(deliveries.events) == 1


@pytest.mark.anyio
async def test_a_failed_job_run_sends_the_steps_that_failed(engine):
    engine.runner = FailingRunner()
    deliveries = Deliveries()
    engine.deliver_platform_event = deliveries
    run_id = await coordinated_run(engine, job="daily")
    (event,) = await sent(deliveries, 1)
    assert event["type"] == "job_run.failed"
    assert event["id"] == platform_events.event_id("job_run.failed", run_id)
    assert event["run"] == {"id": run_id, "job": "daily"}
    assert event["failure"] == {"code": "pipeline_step_failed", "steps": [DAY]}


@pytest.mark.anyio
async def test_a_job_run_its_coordinator_gave_up_on_sends_its_failure(engine, monkeypatch):
    async def unreachable(*args, **kwargs):
        raise ConnectionError("ledger unreachable")

    def no_retry(error: Exception) -> Exception:
        return workflow.FatalError(f"{type(error).__name__}: {error}")

    monkeypatch.setattr(orchestration, "advance", unreachable)
    monkeypatch.setattr(workflows, "_backoff", no_retry)
    monkeypatch.setattr(workflows, "MAX_FAILED_TICKS", 2)
    monkeypatch.setattr(engine_runtime, "DEFAULT_TICK_SECONDS", 1.0)
    deliveries = Deliveries(rt=engine)
    engine.deliver_platform_event = deliveries
    run_id = await coordinated_run(engine, job="daily")
    assert deliveries.states == ["failed"]
    (event,) = deliveries.events
    assert (event["type"], event["run"]) == ("job_run.failed", {"id": run_id, "job": "daily"})
    assert event["failure"] == {"code": "pipeline_step_failed", "steps": []}


@pytest.mark.anyio
async def test_a_run_of_assets_outside_a_job_sends_nothing(engine):
    deliveries = Deliveries()
    engine.deliver_platform_event = deliveries
    run_id = await coordinated_run(engine, job=None)
    assert (await engine.ledger.get_run(run_id)).state == "succeeded"
    await asyncio.sleep(0.5)
    assert deliveries.events == []


@pytest.mark.anyio
async def test_a_delivery_worth_another_try_is_tried_again_after_a_pause(engine, monkeypatch):
    monkeypatch.setattr(workflows, "PLATFORM_EVENT_RETRIES", (timedelta(seconds=1),) * 2)
    deliveries = Deliveries("retry", "retry", "retry")
    engine.deliver_platform_event = deliveries
    run_id = await coordinated_run(engine, job="daily")
    events = deliveries.events
    # Three tries in all: the first and one after each pause; the last is logged undelivered.
    assert len(events) == 3 and all(event == events[0] for event in events)
    assert events[0]["run"] == {"id": run_id, "job": "daily"}


@pytest.mark.anyio
async def test_a_refused_delivery_is_not_tried_again(engine, monkeypatch):
    monkeypatch.setattr(workflows, "PLATFORM_EVENT_RETRIES", (timedelta(seconds=1),) * 2)
    deliveries = Deliveries("refused")
    engine.deliver_platform_event = deliveries
    await coordinated_run(engine, job="daily")
    assert len(deliveries.events) == 1


@pytest.mark.anyio
async def test_a_job_run_reports_its_outcome_to_the_platform_as_its_event(engine):
    engine.runner = FailingRunner()
    deliveries, reports = Deliveries(), Deliveries()
    engine.deliver_platform_event = deliveries
    engine.report_run_outcome = reports
    run_id = await coordinated_run(engine, job="daily")
    (event,) = await sent(reports, 1)
    assert event == (await sent(deliveries, 1))[0]
    assert (event["type"], event["run"]) == ("job_run.failed", {"id": run_id, "job": "daily"})


@pytest.mark.anyio
async def test_the_report_and_the_delivery_are_tried_again_each_on_its_own(engine, monkeypatch):
    monkeypatch.setattr(workflows, "PLATFORM_EVENT_RETRIES", (timedelta(seconds=1),) * 2)
    deliveries, reports = Deliveries("retry", "delivered"), Deliveries("delivered")
    engine.deliver_platform_event = deliveries
    engine.report_run_outcome = reports
    await coordinated_run(engine, job="daily")
    await sent(deliveries, 2)
    await asyncio.sleep(0.5)
    # Reported once, delivered on the second try: a done one is not tried again.
    assert (len(reports.events), len(deliveries.events)) == (1, 2)


# ---- the coordinator: claimed with its run, followed up on read ---------------------------


class Coordinators:
    """The service's starter, observed: every dispatch is recorded, and may be made to fail."""

    def __init__(self) -> None:
        self.dispatched: list[tuple[str, str]] = []
        self.failing = False

    def new_run_id(self) -> str:
        return REAL_STARTER.new_run_id()

    async def dispatch(self, run_id: str, workflow_run_id: str) -> None:
        self.dispatched.append((run_id, workflow_run_id))
        if self.failing:
            raise ConnectionError("queue unreachable")
        await REAL_STARTER.dispatch(run_id, workflow_run_id)


REAL_STARTER = workflows.starter
ONE_DAY = {"assets": ["bronze/a"], "startDate": "2026-01-01", "endDate": "2026-01-01"}


@pytest.fixture
def coordinators(monkeypatch):
    observed = Coordinators()
    monkeypatch.setattr(workflows, "starter", observed)
    return observed


def service(rt: Runtime) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app(rt)), base_url="http://engine"
    )


@pytest.mark.anyio
async def test_a_run_starts_the_coordinator_it_records_and_a_repeated_start_adds_none(
    engine, coordinators
):
    """The coordinator's id is claimed with the run; the SDK knows the run under that id."""
    body = {**ONE_DAY, "idempotencyKey": "coordinator-key"}
    async with service(engine) as client:
        first = await client.post("/api/pipeline/runs", json=body)
        assert first.status_code == 202, first.text
        run_id, coordinator = first.json()["runId"], first.json()["workflowRunId"]
        assert coordinator.startswith("wrun_")
        assert (await engine.ledger.get_run(run_id)).workflow_run_id == coordinator
        replay = await client.post("/api/pipeline/runs", json=body)
        assert (replay.json()["runId"], replay.json()["workflowRunId"]) == (run_id, coordinator)
        assert await settled(workflow.get_run(coordinator)) == "completed"
        view = (await client.get(f"/api/pipeline/runs/{run_id}")).json()
        assert (view["state"], view["workflowRunId"]) == ("succeeded", coordinator)
    assert coordinators.dispatched == [(run_id, coordinator)], "one coordinator, never another"


@pytest.mark.anyio
async def test_a_run_whose_coordinator_was_never_dispatched_is_started_by_its_next_read(
    engine, coordinators
):
    coordinators.failing = True
    async with service(engine) as client:
        response = await client.post("/api/pipeline/runs", json=ONE_DAY)
        assert response.status_code == 202, response.text
        run_id, coordinator = response.json()["runId"], response.json()["workflowRunId"]
        assert response.json()["state"] == "running"
        assert await engine.workflow_status(coordinator) == "missing"
        coordinators.failing = False
        view = (await client.get(f"/api/pipeline/runs/{run_id}")).json()
        assert view["workflowRunId"] == coordinator, "dispatched again under its own id"
        assert await settled(workflow.get_run(coordinator)) == "completed"
    assert (await finished(engine, run_id, timeout=20.0))["state"] == "succeeded"
    assert coordinators.dispatched == [(run_id, coordinator)] * 2


@pytest.mark.anyio
async def test_a_coordinator_that_failed_with_the_ledger_unreachable_is_replaced_by_a_read(
    engine, monkeypatch
):
    """The lost coordinator: it gave up, could not record that, and failed with the run open."""

    async def unreachable(*args, **kwargs):
        raise ConnectionError("ledger unreachable")

    def no_retry(error: Exception) -> Exception:
        return workflow.FatalError(f"{type(error).__name__}: {error}")

    with monkeypatch.context() as broken:
        broken.setattr(orchestration, "advance", unreachable)
        broken.setattr(orchestration, "abandon", unreachable)
        broken.setattr(workflows, "_backoff", no_retry)
        broken.setattr(workflows, "MAX_FAILED_TICKS", 2)
        broken.setattr(engine_runtime, "DEFAULT_TICK_SECONDS", 1.0)
        record = await orchestration.start_run(
            engine,
            job=None,
            assets=["bronze/a"],
            start=date(2026, 1, 1),
            end=date(2026, 1, 1),
            checks=True,
            starter=workflows.starter,
        )
        lost = record.workflow_run_id
        assert await settled(workflow.get_run(lost)) == "failed"
    assert (await engine.ledger.get_run(record.id)).state == "running", "nothing drives it"
    async with service(engine) as client:
        view = (await client.get(f"/api/pipeline/runs/{record.id}")).json()
    replacement = view["workflowRunId"]
    assert replacement not in (None, lost)
    assert (await finished(engine, record.id, timeout=20.0))["state"] == "succeeded"
    assert await settled(workflow.get_run(replacement)) == "completed"
    assert engine.runner.requests == [(DAY, 1)]


@pytest.mark.anyio
async def test_a_cancelled_coordinator_abandons_its_run_on_the_next_read(engine):
    """Cancelled by hand: the run fails with that reason and no coordinator replaces it."""
    engine.runner.gate = asyncio.Event()
    record = await orchestration.start_run(
        engine,
        job=None,
        assets=["bronze/a"],
        start=date(2026, 1, 1),
        end=date(2026, 1, 1),
        checks=True,
        starter=workflows.starter,
    )

    async def running() -> bool:
        return (await orchestration.run_view(engine, record.id))["steps"][0]["state"] == "running"

    await until(running)
    coordinator = record.workflow_run_id
    await workflow.get_run(coordinator).terminate(reason="cancelled by hand")
    assert await engine.workflow_status(coordinator) == "cancelled"
    async with service(engine) as client:
        view = (await client.get(f"/api/pipeline/runs/{record.id}")).json()
        reason = f"coordinator cancelled: coordinator workflow {coordinator} was cancelled"
        assert (view["state"], view["error"], view["workflowRunId"]) == (
            "failed",
            reason,
            coordinator,
        )
        assert (view["steps"][0]["state"], view["steps"][0]["error"]) == ("failed", reason)
        # The attempt still runs to its end; its outcome is refused, and the run stays failed.
        assert engine.runner.ended == [], "the worker was held until the run was abandoned"
        engine.runner.gate.set()
        child = (await engine.ledger.launches(record.id))[(DAY, 1)]
        assert await settled(workflow.get_run(child)) == "completed"
        assert engine.runner.written == [], "the abandoned run's worker stopped at its fence"
        again = (await client.get(f"/api/pipeline/runs/{record.id}")).json()
        assert (again["state"], again["workflowRunId"]) == ("failed", coordinator)


@pytest.mark.anyio
async def test_a_replaced_coordinator_whose_give_up_lands_late_abandons_nothing(
    engine, monkeypatch
):
    """Review on the SDK: coordinator A gives up, but its give-up is held; a read hears A
    failed and replaces it with B, which starts the attempt; A's give-up then lands, is
    refused, and B drives the run to its end."""
    real_advance, real_abandon = orchestration.advance, orchestration.abandon
    ticks_fail = True
    held, release = asyncio.Event(), asyncio.Event()
    late: list[object] = []

    async def advance(*args, **kwargs):
        if ticks_fail:
            raise ConnectionError("ledger unreachable")
        return await real_advance(*args, **kwargs)

    async def held_abandon(*args, **kwargs):
        held.set()
        await release.wait()
        rejection = await real_abandon(*args, **kwargs)
        late.append(rejection)
        return rejection

    def no_retry(error: Exception) -> Exception:
        return workflow.FatalError(f"{type(error).__name__}: {error}")

    monkeypatch.setattr(orchestration, "advance", advance)
    monkeypatch.setattr(orchestration, "abandon", held_abandon)
    monkeypatch.setattr(workflows, "_backoff", no_retry)
    monkeypatch.setattr(workflows, "MAX_FAILED_TICKS", 2)
    monkeypatch.setattr(engine_runtime, "DEFAULT_TICK_SECONDS", 1.0)
    # A still holds the run's hook, so B ticks on its sleeps: keep them short.
    engine.tick_seconds = 1.0
    engine.runner.gate = asyncio.Event()
    record = await orchestration.start_run(
        engine,
        job=None,
        assets=["bronze/a"],
        start=date(2026, 1, 1),
        end=date(2026, 1, 1),
        checks=True,
        starter=workflows.starter,
    )
    first = record.workflow_run_id
    await asyncio.wait_for(held.wait(), 20.0)
    ticks_fail = False
    sdk_status = engine.workflow_status

    async def first_failed(workflow_run_id: str) -> str:
        return "failed" if workflow_run_id == first else await sdk_status(workflow_run_id)

    engine.workflow_status = first_failed
    async with service(engine) as client:
        view = (await client.get(f"/api/pipeline/runs/{record.id}")).json()
    second = view["workflowRunId"]
    assert second not in (None, first)

    async def step_running() -> bool:
        return (await orchestration.run_view(engine, record.id))["steps"][0]["state"] == "running"

    await until(step_running)
    release.set()

    async def gave_up_late() -> bool:
        return bool(late)

    await until(gave_up_late)
    assert getattr(late[0], "reason", None) == "stale_coordinator"
    assert await settled(workflow.get_run(first)) == "completed"
    view = await orchestration.run_view(engine, record.id)
    assert (view["state"], view["error"]) == ("running", None)
    engine.runner.gate.set()
    view = await finished(engine, record.id, timeout=20.0)
    assert (view["state"], view["workflowRunId"]) == ("succeeded", second)
    assert await settled(workflow.get_run(second)) == "completed"
    assert engine.runner.written == [(DAY, 1)]


# ---- the widest run starts in one write ------------------------------------------------------


class Unstarted:
    """The service's starter, claiming coordinator ids and starting none: nothing runs."""

    def new_run_id(self) -> str:
        return REAL_STARTER.new_run_id()

    async def dispatch(self, run_id: str, workflow_run_id: str) -> None:
        return None


@pytest.mark.anyio
async def test_starting_the_widest_run_answers_with_it_after_one_ledger_write(monkeypatch):
    """A 2,000-step start once outlived the platform's forwarding timeout, and a retry made a second
    run: the run, its first events and their snapshot are one write, and its answer keeps its
    shape. A repeated start with its key creates nothing."""
    monkeypatch.setattr(workflows, "starter", Unstarted())
    calendar = DailyCalendar(date(2020, 1, 1))
    rt = Runtime(
        MemoryLedger(),
        QuickRunner(),
        Graph({"bronze/w": Asset("bronze/w", "ingestion", calendar=calendar)}),
        clock=lambda: datetime(2026, 11, 9, tzinfo=UTC),
    )
    ledger = rt.ledger
    assert isinstance(ledger, MemoryLedger)
    writes: list[str] = []
    real_create, real_append = ledger.create_run, ledger.append

    async def create_run(record, events):
        writes.append(f"create {len(events)}")
        await real_create(record, events)

    async def append(*args, **kwargs):
        writes.append("append")
        return await real_append(*args, **kwargs)

    ledger.create_run, ledger.append = create_run, append
    end = date(2020, 1, 1) + timedelta(days=MAX_STEPS_PER_RUN - 1)
    body = {
        "assets": ["bronze/w"],
        "startDate": "2020-01-01",
        "endDate": end.isoformat(),
        "idempotencyKey": "widest",
    }
    async with service(rt) as client:
        response = await client.post("/api/pipeline/runs", json=body)
        assert response.status_code == 202, response.text
        again = await client.post("/api/pipeline/runs", json=body)
        small = await client.post(
            "/api/pipeline/runs", json={**body, "idempotencyKey": "small", "endDate": "2020-01-01"}
        )
    answer = response.json()
    assert set(answer) == set(small.json()) == {"runId", "workflowRunId", "state", "run"}
    view = answer["run"]
    assert set(view) == set(small.json()["run"])
    assert (view["state"], len(view["steps"]), view["events"]) == ("running", 2_000, 2_001)
    assert {step["state"] for step in view["steps"]} == {"ready"}
    assert again.json()["runId"] == answer["runId"]
    assert writes == [f"create {MAX_STEPS_PER_RUN + 1}", "create 2"]
    assert ledger.snapshot_of(answer["runId"])["seq"] == MAX_STEPS_PER_RUN + 1


# ---- launches get the budget after every round of follow-ups -------------------------------


@pytest.mark.anyio
async def test_the_coordinator_launches_behind_a_round_of_pending_workflows(monkeypatch):
    """Review of #1148, round 4, on the local world's coordinator with its one-second sleeps:
    two hundred pending workflows took two ticks a round, and with the interval passed every
    round was followed by another, so the step still to launch never launched."""
    from test_engine_orchestration import engine as orchestration_engine
    from test_engine_orchestration import pending_behind_a_round, wide_graph

    rt = orchestration_engine(wide_graph(), tick_seconds=1.0)
    record, launch, last = await pending_behind_a_round(rt)
    real_advance, ticks = orchestration.advance, []

    async def advance(*args, **kwargs):
        result = await real_advance(*args, **kwargs)
        ticks.append(result)
        if result.launched or len(ticks) >= 8:
            return orchestration.Tick("stopped", True, (), 0.0)
        return result

    monkeypatch.setattr(orchestration, "advance", advance)
    monkeypatch.setattr(workflows, "launcher", launch)
    engine_runtime.configure(rt)
    try:
        coordinator = await workflow.start(workflows.pipeline_run, run_id=record.id)
        assert await settled(coordinator, timeout=60) == "completed"
    finally:
        engine_runtime.configure(None)
    assert [(tick.reconciled, len(tick.redispatched), tick.launched) for tick in ticks] == [
        (True, 100, ()),
        (True, 100, ()),
        (False, 0, (last,)),
    ]


# ---- attempts that run as legs ----------------------------------------------------------------


class LegRunner:
    """Continues until its ``legs``-th leg, carrying the next page and a running total; holds
    its first leg while ``gate`` is set until it is released. Has the optional cancel hook.
    A leg in ``after`` asks for its next leg that many seconds later; ``times`` holds when each
    leg began and ended, on the monotonic clock."""

    def __init__(self, legs: int = 3, after: dict[int, float] | None = None) -> None:
        self.legs = legs
        self.after = after or {}
        self.requests: list[tuple[int, dict | None]] = []
        self.cancelled: list[tuple[int, dict | None]] = []
        self.gate: asyncio.Event | None = None
        self.times: list[tuple[int, float, float]] = []

    async def run(self, request: StepRequest) -> StepOutcome:
        began = time.monotonic()
        self.requests.append((request.leg, carried_of(request)))
        if self.gate is not None and request.leg == 1:
            await self.gate.wait()
        self.times.append((request.leg, began, time.monotonic()))
        if request.leg < self.legs:
            page = Carried({"page": request.leg + 1}, {"rows": 10 * request.leg})
            return StepOutcome(
                continuation=page,
                after_seconds=self.after.get(request.leg),
                progress=f"{10 * request.leg} rows staged",
            )
        return StepOutcome((Output(request.step.asset, "acme.a", 10 * request.leg),))

    async def cancel(self, request: StepRequest) -> None:
        self.cancelled.append((request.leg, carried_of(request)))


def carried_of(request: StepRequest) -> dict | None:
    return None if request.carried is None else request.carried.to_dict()


async def dispatched_legs(rt: Runtime, runner: LegRunner) -> tuple[str, str]:
    """A one-day run whose attempt workflow runs ``runner``'s legs; the run and the workflow."""
    rt.runner = runner
    run_id = await one_day_run(rt)
    child = await claimed(rt, run_id)
    await workflows.launcher.dispatch(run_id, DAY, 1, child)
    return run_id, child


async def attempt_steps(child: str, step=None) -> int:
    events = (await get_all_workflow_run_events(child)).events
    name = (step or workflows.attempt).name
    return sum(
        1
        for event in events
        if event.event_type == "step_created" and event.event_data.step_name == name
    )


async def workflow_events(child: str, kind: str) -> int:
    """How many events of ``kind`` (``wait_created``, ``hook_created``) the workflow wrote."""
    events = (await get_all_workflow_run_events(child)).events
    return sum(1 for event in events if event.event_type == kind)


@pytest.mark.anyio
async def test_an_attempt_runs_as_legs_carrying_its_envelope_and_starts_once(engine):
    runner = LegRunner(legs=3)
    run_id, child = await dispatched_legs(engine, runner)
    assert await settled(workflow.get_run(child)) == "completed"
    assert runner.requests == [
        (1, None),
        (2, {"author": {"page": 2}, "engine": {"rows": 10}}),
        (3, {"author": {"page": 3}, "engine": {"rows": 20}}),
    ]
    assert await attempt_steps(child) == 3, "one attempt step per leg"
    assert await workflow_events(child, "wait_created") == 0, "no leg asked to wait"
    assert await workflow_events(child, "hook_created") == 0, "nor could be woken"
    assert await attempt_steps(child, workflows.waiting) == 0
    step = (await orchestration.run_view(engine, run_id))["steps"][0]
    assert (step["state"], step["outputs"][0]["rows"]) == ("succeeded", 30)
    assert [(a["attempt"], a["outcome"]) for a in step["attempts"]] == [(1, "succeeded")]
    events = await engine.ledger.events(run_id)
    assert sum(isinstance(event, StepStarted) for event in events) == 1
    tail = (await orchestration.log_view(engine, run_id, DAY))["tail"]
    assert tail.split("\n") == [
        "segmentstream engine: leg 1: 10 rows staged",
        "segmentstream engine: leg 2: 20 rows staged",
        "segmentstream engine: leg 3",
    ]


@pytest.mark.anyio
async def test_a_leg_that_fails_records_one_lost_attempt_and_fails_its_workflow(engine):
    """Leg 2's admission cannot reach the ledger: its attempt step fails, and the workflow
    records the attempt lost once, as for an attempt of one leg."""
    real_renew, calls = engine.ledger.renew_publication, []

    async def unreachable_for_leg_two(*args, **kwargs):
        calls.append(args)
        if len(calls) == 2:  # leg 1's end renewed; leg 2's start does not reach the ledger
            raise ConnectionError("ledger unreachable")
        return await real_renew(*args, **kwargs)

    engine.ledger.renew_publication = unreachable_for_leg_two
    runner = LegRunner(legs=3)
    run_id, child = await dispatched_legs(engine, runner)
    assert await settled(workflow.get_run(child)) == "failed"
    step = (await orchestration.run_view(engine, run_id))["steps"][0]
    assert (step["state"], step["attempt"], step["failures"]) == ("retrying", 2, 1)
    assert step["error"].startswith("lost attempt: FatalError: ")
    assert "ConnectionError: ledger unreachable" in step["error"]
    assert runner.requests == [(1, None)], "no leg ran twice"
    assert await attempt_steps(child) == 2
    failures = [e for e in await engine.ledger.events(run_id) if isinstance(e, StepFailed)]
    assert len(failures) == 1


@pytest.mark.anyio
async def test_an_attempt_past_its_leg_bound_fails_without_a_retry(engine, monkeypatch):
    monkeypatch.setattr(workflows, "MAX_LEGS", 3)
    runner = LegRunner(legs=1_000)
    run_id, child = await dispatched_legs(engine, runner)
    assert await settled(workflow.get_run(child)) == "completed"
    assert [leg for leg, _ in runner.requests] == [1, 2, 3]
    step = (await orchestration.run_view(engine, run_id))["steps"][0]
    assert (step["state"], step["failures"]) == ("failed", 1), "its policy's retries are skipped"
    assert step["error"] == (
        "too many legs: the attempt ran 3 legs, the most an attempt runs, and its last still "
        "asked for another"
    )


@pytest.mark.anyio
async def test_a_cancelled_run_stops_a_multi_leg_attempt_at_its_next_leg(engine):
    runner = LegRunner(legs=3)
    runner.gate = asyncio.Event()
    run_id, child = await dispatched_legs(engine, runner)

    async def running() -> bool:
        return (await orchestration.run_view(engine, run_id))["steps"][0]["state"] == "running"

    await until(running)
    assert await orchestration.cancel(engine, run_id) is None
    runner.gate.set()
    assert await settled(workflow.get_run(child)) == "completed"
    assert runner.requests == [(1, None)], "leg 2 did no work"
    assert runner.cancelled == [(2, {"author": {"page": 2}, "engine": {"rows": 10}})]
    view = await orchestration.run_view(engine, run_id)
    assert (view["steps"][0]["state"], view["steps"][0]["error"]) == (
        "cancelled",
        "attempt cancelled: the run is being cancelled, so the attempt stopped before its leg 2",
    )
    assert view["state"] == "cancelled"


@pytest.mark.anyio
async def test_an_attempt_sleeps_between_two_legs_for_the_delay_a_leg_asked_for(engine):
    """Leg 1 asks for its next leg 2 seconds later; leg 2 does not ask: the workflow sleeps
    once, between legs 1 and 2, at least that long, and not between legs 2 and 3."""
    runner = LegRunner(legs=3, after={1: 2.0})
    run_id, child = await dispatched_legs(engine, runner)
    assert await settled(workflow.get_run(child)) == "completed"
    assert [leg for leg, _ in runner.requests] == [1, 2, 3]
    assert runner.requests[1][1] == {"author": {"page": 2}, "engine": {"rows": 10}}, (
        "the next leg's envelope does not carry the delay"
    )
    (_, _, first_end), (_, second_start, second_end), (_, third_start, _) = runner.times
    assert second_start - first_end >= 2.0, "no sooner than the delay"
    assert third_start - second_end < 2.0, "no wait where none was asked for"
    assert await workflow_events(child, "wait_created") == 1
    assert await workflow_events(child, "hook_created") == 1
    assert await attempt_steps(child, workflows.waiting) == 1
    step = (await orchestration.run_view(engine, run_id))["steps"][0]
    assert (step["state"], step["outputs"][0]["rows"]) == ("succeeded", 30)
    tail = (await orchestration.log_view(engine, run_id, DAY))["tail"].split("\n")
    assert tail[0].startswith("segmentstream engine: leg 1: 10 rows staged; waiting 2 s, until ")
    assert tail[1:] == [
        "segmentstream engine: leg 2: 20 rows staged",
        "segmentstream engine: leg 3",
    ]


async def waiting_for(child: str) -> None:
    """Returns once the attempt's workflow sleeps between two legs."""

    async def asleep() -> bool:
        return await workflow_events(child, "wait_created") == 1

    await until(asleep)


@pytest.mark.anyio
async def test_cancelling_a_run_wakes_its_attempt_from_a_wait_and_stops_it(engine):
    """Leg 1 asks for an hour's wait; the run's cancellation, through the service, wakes the
    attempt, whose leg 2 stops it as at any leg boundary: the step and the run end cancelled."""
    runner = LegRunner(legs=3, after={1: 3600.0})
    run_id, child = await dispatched_legs(engine, runner)
    await waiting_for(child)
    assert await engine.workflow_status(child) == "running"
    async with service(engine) as client:
        cancelled = await client.post(f"/api/pipeline/runs/{run_id}/cancel")
    assert cancelled.status_code == 202, cancelled.text
    began = time.monotonic()
    assert await settled(workflow.get_run(child), timeout=20.0) == "completed"
    assert time.monotonic() - began < 20.0
    assert runner.requests == [(1, None)], "leg 2 did no work"
    assert runner.cancelled == [(2, {"author": {"page": 2}, "engine": {"rows": 10}})]
    view = await orchestration.run_view(engine, run_id)
    assert (view["steps"][0]["state"], view["steps"][0]["error"]) == (
        "cancelled",
        "attempt cancelled: the run is being cancelled, so the attempt stopped before its leg 2",
    )
    assert view["state"] == "cancelled"
    failures = [e for e in await engine.ledger.events(run_id) if isinstance(e, StepFailed)]
    assert len(failures) == 1 and failures[0].cancelled


@pytest.mark.anyio
async def test_a_cancellation_before_the_attempt_could_be_woken_still_spares_it_the_wait(engine):
    """The run is cancelled while leg 1 works, before the attempt has a hook to wake: leg 1
    still asks for an hour, but the workflow learns of the cancellation once its hook exists,
    sleeps not at all, and leg 2 stops the attempt."""
    runner = LegRunner(legs=3, after={1: 3600.0})
    runner.gate = asyncio.Event()
    run_id, child = await dispatched_legs(engine, runner)

    async def running() -> bool:
        return (await orchestration.run_view(engine, run_id))["steps"][0]["state"] == "running"

    await until(running)
    assert await orchestration.cancel(engine, run_id, waker=workflows.waker) is None
    runner.gate.set()
    assert await settled(workflow.get_run(child), timeout=20.0) == "completed"
    assert await workflow_events(child, "hook_created") == 1, "created before it asked"
    assert await workflow_events(child, "wait_created") == 0, "it never slept"
    assert runner.requests == [(1, None)] and [leg for leg, _ in runner.cancelled] == [2]
    view = await orchestration.run_view(engine, run_id)
    assert (view["state"], view["steps"][0]["state"]) == ("cancelled", "cancelled")


@pytest.mark.anyio
async def test_the_backstop_leaves_a_waiting_attempt_alone_and_one_lost_meanwhile_writes_nothing(
    engine,
):
    """While the attempt sleeps, its workflow is running to the runtime, so a reconciling tick
    changes nothing. Recorded lost meanwhile (as for a workflow that had failed), it wakes at
    the end of its delay, its next leg finds it superseded and writes nothing, and its retry
    would start with nothing carried."""
    runner = LegRunner(legs=3, after={1: 3.0})
    run_id, child = await dispatched_legs(engine, runner)
    await waiting_for(child)
    seen = await engine.ledger.events(run_id)
    tick = await orchestration.advance(engine, run_id, launcher=workflows.launcher)
    assert (tick.lost, tick.cancelled, tick.redispatched, tick.launched) == ((), (), (), ())
    assert await engine.ledger.events(run_id) == seen, "the tick changed nothing"
    lost = await orchestration.report_lost(engine, run_id, DAY, 1, "judged lost by hand")
    assert lost is not None
    assert await settled(workflow.get_run(child), timeout=20.0) == "completed"
    assert runner.requests == [(1, None)], "the superseded attempt's leg 2 did no work"
    failures = [e for e in await engine.ledger.events(run_id) if isinstance(e, StepFailed)]
    assert len(failures) == 1, "its loss is recorded once"
    step = (await orchestration.run_view(engine, run_id))["steps"][0]
    assert (step["state"], step["attempt"]) == ("retrying", 2)


@pytest.mark.anyio
async def test_the_coordinators_sleep_lengthens_over_quiet_ticks_and_a_ping_resets_it(
    monkeypatch,
):
    """With a one-second tick and a four-second longest sleep: the coordinator sleeps 2 then 4
    seconds while bronze runs, bronze's report wakes it at once to launch silver, and its sleep
    starts again from the tick interval."""

    class Slow:
        def __init__(self) -> None:
            self.times: dict[str, tuple[float, float]] = {}

        async def run(self, request: StepRequest) -> StepOutcome:
            began = time.monotonic()
            await asyncio.sleep(5.5 if request.step.asset == "bronze/a" else 6.0)
            self.times[request.step.asset] = (began, time.monotonic())
            return StepOutcome((Output(request.step.asset, f"acme.{request.step.asset}", 1),))

    runner = Slow()
    rt = Runtime(
        MemoryLedger(),
        runner,
        pair_graph(),
        tick_seconds=1.0,
        max_quiet_sleep_seconds=4.0,
        clock=lambda: datetime.now(UTC),
    )
    real_advance, ticks = orchestration.advance, []

    async def advance(*args, **kwargs):
        result = await real_advance(*args, **kwargs)
        ticks.append(result)
        return result

    monkeypatch.setattr(orchestration, "advance", advance)
    monkeypatch.setattr(engine_runtime, "DEFAULT_TICK_SECONDS", 1.0)
    engine_runtime.configure(rt)
    try:
        record = await orchestration.start_run(
            rt,
            job="daily",
            assets=None,
            start=date(2026, 1, 1),
            end=date(2026, 1, 1),
            checks=True,
            starter=workflows.starter,
        )
        assert (await finished(rt, record.id, timeout=60.0))["state"] == "succeeded"
        assert await settled(workflow.get_run(record.workflow_run_id)) == "completed"
    finally:
        engine_runtime.configure(None)
    silver = next(i for i, tick in enumerate(ticks) if "silver/b@2026-01-01" in tick.launched)
    quiet_before = [tick.quiet_seconds for tick in ticks[:silver] if tick.quiet_seconds]
    assert quiet_before[-2:] == [2.0, 4.0], [t.to_dict() for t in ticks]
    assert max(tick.sleep_seconds for tick in ticks) == 4.0
    assert (ticks[silver].quiet_seconds, ticks[silver].sleep_seconds) == (None, 1.0)
    assert 2.0 in [tick.quiet_seconds for tick in ticks[silver:]], "it lengthens again from 1 s"
    # Bronze reported while the coordinator slept four seconds, and woke it at once.
    assert runner.times["silver/b"][0] - runner.times["bronze/a"][1] < 2.0


# ---- steps that span legs, end to end: the real runner against the BigQuery stand-in ----------
#
# Every run below goes through the real coordinator and attempt workflows on the local world and
# the real DefinitionsRunner; the stand-in's jobs and every leg's budget count on one injected
# clock, which moves only while a job is waited on or an author's function "fetches a page".

LEG_BUDGET = 600.0
EVENTS = f"{BQ_CATALOG}.bronze.events"
REVENUE = f"{BQ_CATALOG}.gold.revenue"
SCHEMA = {"account": "string", "id": "!int64", "day": "date", "amount": "float64"}
PAGES = 15
FETCH_SECONDS = 100.0
ONE_RETRY = s.RetryPolicy(max_retries=1, delay=1)
MODES = {
    "latest": lambda: s.IngestionMode.Latest(),
    "scoped": lambda: s.IngestionMode.Latest(replace_by=("account",)),
    "partitioned": lambda: s.IngestionMode.Historical(
        partitioning=s.Partitioning.Daily(column="day", start_date="2026-01-01")
    ),
    "snapshot": lambda: s.IngestionMode.SnapshotHistory(),
}


class Watched(DefinitionsRunner):
    """The real runner, recording every leg it runs and every cancellation it hears; the leg in
    progress is ``leg``, and ``gate``, while set, holds a step's first leg before it runs.
    ``before``, when set, hears every leg's request before the leg runs."""

    def __init__(self, project, resource) -> None:
        super().__init__(project, resource)
        self.legs: list[tuple[str, int]] = []
        self.cancelled: list[tuple[str, int]] = []
        self.leg = 0
        self.seats: list[dict] = []
        self.ledger = None
        self.before = None

    async def run(self, request: StepRequest) -> StepOutcome:
        self.legs.append((request.step.id, request.leg))
        self.leg = request.leg
        if self.ledger is not None:
            self.seats.append(dict(self.ledger._publication_leases))
        if self.before is not None:
            self.before(request)
        return await super().run(request)

    async def cancel(self, request: StepRequest) -> None:
        self.cancelled.append((request.step.id, request.leg))
        await super().cancel(request)


def leg_runtime(monkeypatch, bq: BigQuery, definitions) -> Runtime:
    project = getattr(definitions, PROJECT_ATTRIBUTE)
    runner = Watched(project, bigquery_warehouse(monkeypatch, bq))
    rt = Runtime(
        MemoryLedger(),
        runner,
        project.graph(),
        project,
        tick_seconds=1.0,
        leg_budget_seconds=LEG_BUDGET,
        clock=lambda: datetime.now(UTC),
        monotonic=bq.clock,
        sleep=bq.clock.sleep,
    )
    runner.ledger = rt.ledger
    return rt


async def start_legs(rt: Runtime, assets, *, daily: bool = False, checks: bool = False) -> str:
    days = {"start": date(2026, 1, 1), "end": date(2026, 1, 1)} if daily else {}
    record = await orchestration.start_run(
        rt,
        job=None,
        assets=list(assets),
        start=days.get("start"),
        end=days.get("end"),
        checks=checks,
        starter=workflows.starter,
    )
    return record.id


async def run_legs(rt: Runtime, assets, **options) -> tuple[str, dict]:
    engine_runtime.configure(rt)
    try:
        run_id = await start_legs(rt, assets, **options)
        view = await finished(rt, run_id, timeout=60.0)
        record = await rt.ledger.get_run(run_id)
        await settled(workflow.get_run(record.workflow_run_id))
    finally:
        engine_runtime.configure(None)
    return run_id, view


def legs_of(runner: Watched, step_id: str) -> list[int]:
    return [leg for step, leg in runner.legs if step == step_id]


def page_rows(page: int, day: date) -> list[dict]:
    account = "ab"[page % 2]
    return [
        {"account": account, "id": page * 10 + n, "day": day, "amount": page + n / 10}
        for n in range(2)
    ]


class QuotaSpent(s.NonRetryableError):
    """The provider's daily quota is spent; asking again today cannot succeed."""


def paged_events(
    mode: str,
    bq: BigQuery,
    *,
    whole: bool = False,
    calls: list | None = None,
    fail_at: int | None = None,
    final_at: int | None = None,
    seconds: list[float] | None = None,
    pages: int = PAGES,
    leg=None,
    after: dict[int, float] | None = None,
):
    """An ingestion that fetches one page per call and asks for the next, or, ``whole``, all of
    its pages from one call. Each fetch moves the worker's clock by its time (``seconds`` per
    page, else :data:`FETCH_SECONDS`); ``fail_at`` raises at that page in the first attempt,
    ``final_at`` raises :class:`QuotaSpent` at that page in every attempt; a page in ``after``
    asks for its next call that many seconds later."""
    calls = calls if calls is not None else []
    failed: list[int] = []

    @s.ingestion(
        tier=s.Tier.Bronze,
        mode=MODES[mode](),
        schema=SCHEMA,
        primary_key=("account", "id"),
        retry_policy=ONE_RETRY,
    )
    def events(context: s.Context):
        day = date.fromisoformat(context.partition_keys[0]) if context.partition_keys else DAY_ONE
        if whole:
            rows = [row for page in range(pages) for row in page_rows(page, day)]
            accounts = ["a", "b"]
        else:
            page = (context.continuation or {}).get("page", 0)
            calls.append(page if leg is None else (page, leg()))
            bq.clock.now += seconds[page] if seconds else FETCH_SECONDS
            if page == fail_at and not failed:
                failed.append(page)
                raise RuntimeError(f"the source dropped the connection at page {page}")
            if page == final_at:
                raise QuotaSpent(f"the provider's daily quota is spent at page {page}")
            rows = page_rows(page, day)
            accounts = ["ab"[page % 2]]
            if page + 1 < pages:
                delay = (after or {}).get(page)
                context.continue_with({"page": page + 1}, after_seconds=delay)
        if mode == "scoped":
            return s.IngestionBatch(rows, scopes=[{"account": a} for a in accounts])
        return rows

    return s.definitions(assets=[events], engine=s.Engine.SegmentStream)


DAY_ONE = date(2026, 1, 1)


def without_snapshot(rows: list[str]) -> list[str]:
    import json as _json

    kept = [
        {k: v for k, v in _json.loads(row).items() if not k.startswith("_snapshot")} for row in rows
    ]
    return sorted(_json.dumps(row, sort_keys=True) for row in kept)


@pytest.mark.anyio
@pytest.mark.parametrize("mode", list(MODES))
async def test_a_paged_ingestion_over_legs_publishes_what_one_call_would(mode, monkeypatch):
    """Several calls a leg, three legs, one staging table and one publish: the same target as
    one call returning every page. A snapshot keeps one capture time for every row."""
    step_id = "bronze/events@2026-01-01" if mode == "partitioned" else "bronze/events"
    daily = mode == "partitioned"
    whole = BigQuery()
    rt = leg_runtime(monkeypatch, whole, paged_events(mode, whole, whole=True))
    _, view = await run_legs(rt, ["bronze/events"], daily=daily)
    assert view["state"] == "succeeded", view

    bq, calls = BigQuery(), []
    rt = leg_runtime(monkeypatch, bq, paged_events(mode, bq, calls=calls))
    run_id, view = await run_legs(rt, ["bronze/events"], daily=daily)
    assert view["state"] == "succeeded", view
    runner = rt.runner
    assert legs_of(runner, step_id) == [1, 2, 3]
    assert calls == list(range(PAGES))
    tail = (await orchestration.log_view(rt, run_id, step_id))["tail"].split("\n")
    assert [line for line in tail if line.startswith("segmentstream engine: leg")] == [
        "segmentstream engine: leg 1: 12 rows staged",
        "segmentstream engine: leg 2: 24 rows staged",
        "segmentstream engine: leg 3",
    ], "six calls fit a leg: each takes 100 s of the 600"
    if mode == "snapshot":
        assert without_snapshot(bq.content(EVENTS)) == without_snapshot(whole.content(EVENTS))
        captured = {row["_snapshot_at"] for row in bq.tables[EVENTS].rows}
        assert len(captured) == 1, "one observation, one capture time"
        assert [entry["row_count"] for entry in bq.ledgers[EVENTS]] == [2 * PAGES]
    else:
        assert bq.content(EVENTS) == whole.content(EVENTS)
    step = view["steps"][0]
    assert step["outputs"][0]["rows"] == 2 * PAGES
    assert [(a["attempt"], a["outcome"]) for a in step["attempts"]] == [(1, "succeeded")]
    created = {
        name for kind, name in bq.requests if kind == "create_table" and "_ingestion_" in name
    }
    assert len(created) == 1 and bq.staging_tables() == [], "one staging table, dropped"
    loads = [job.job_id for job in bq.jobs.values() if job.kind == "load"]
    assert len(loads) == len(set(loads)) == 3, "each leg loads its open file once"


@pytest.mark.anyio
@pytest.mark.parametrize("mode", list(MODES))
async def test_a_paged_ingestion_that_waits_between_calls_publishes_what_one_call_would(
    mode, monkeypatch
):
    """Page 7's call asks for the next call a second later: its leg ends there, the attempt
    waits, and the next leg goes on from page 8. The target and the step's totals are those of
    one call returning every page, a snapshot's capture time is still one."""
    step_id = "bronze/events@2026-01-01" if mode == "partitioned" else "bronze/events"
    daily = mode == "partitioned"
    whole = BigQuery()
    rt = leg_runtime(monkeypatch, whole, paged_events(mode, whole, whole=True))
    _, whole_view = await run_legs(rt, ["bronze/events"], daily=daily)
    assert whole_view["state"] == "succeeded", whole_view

    bq, calls, times = BigQuery(), [], {}
    leg = {}

    def timed() -> int:
        times[len(times)] = time.monotonic()
        return leg["rt"].runner.leg

    definitions = paged_events(mode, bq, calls=calls, after={7: 1.0}, leg=timed)
    leg["rt"] = rt = leg_runtime(monkeypatch, bq, definitions)
    run_id, view = await run_legs(rt, ["bronze/events"], daily=daily)
    assert view["state"] == "succeeded", view
    per_leg: dict[int, list[int]] = {}
    for page, number in calls:
        per_leg.setdefault(number, []).append(page)
    assert per_leg == {1: [0, 1, 2, 3, 4, 5], 2: [6, 7], 3: [8, 9, 10, 11, 12, 13], 4: [14]}
    assert times[8] - times[7] >= 1.0, "page 8's call started no sooner than asked"
    tail = (await orchestration.log_view(rt, run_id, step_id))["tail"].split("\n")
    engine_lines = [line for line in tail if line.startswith("segmentstream engine: leg")]
    assert engine_lines[1].startswith(
        "segmentstream engine: leg 2: 16 rows staged; waiting 1 s, until about "
    )
    assert [line.split(";")[0] for line in engine_lines] == [
        "segmentstream engine: leg 1: 12 rows staged",
        "segmentstream engine: leg 2: 16 rows staged",
        "segmentstream engine: leg 3: 28 rows staged",
        "segmentstream engine: leg 4",
    ]
    if mode == "snapshot":
        assert without_snapshot(bq.content(EVENTS)) == without_snapshot(whole.content(EVENTS))
        assert len({row["_snapshot_at"] for row in bq.tables[EVENTS].rows}) == 1
        assert [entry["row_count"] for entry in bq.ledgers[EVENTS]] == [
            entry["row_count"] for entry in whole.ledgers[EVENTS]
        ]
    else:
        assert bq.content(EVENTS) == whole.content(EVENTS)
    step, whole_step = view["steps"][0], whole_view["steps"][0]
    assert step["outputs"][0]["rows"] == whole_step["outputs"][0]["rows"] == 2 * PAGES
    assert [(a["attempt"], a["outcome"]) for a in step["attempts"]] == [(1, "succeeded")]
    assert bq.staging_tables() == [], "one staging table, dropped"


@pytest.mark.anyio
async def test_a_retry_after_a_wait_starts_from_the_first_page_with_no_wait_before_it(monkeypatch):
    """Page 3 asks for its next call 3 seconds later and page 4 then fails: the retry's first
    call has no continuation and is not held by the failed attempt's delay; the retry waits
    only where its own call asks."""
    bq, calls, times, runtime = BigQuery(), [], [], {}

    def timed() -> int:
        times.append(time.monotonic())
        return runtime["rt"].runner.leg

    definitions = paged_events("latest", bq, calls=calls, fail_at=4, after={3: 3.0}, leg=timed)
    runtime["rt"] = rt = leg_runtime(monkeypatch, bq, definitions)
    _, view = await run_legs(rt, ["bronze/events"])
    assert view["state"] == "succeeded", view
    pages = [page for page, _ in calls]
    assert pages == [*range(5), *range(PAGES)], "the retry's first call has no continuation"
    failed_at, retried_at = times[4], times[5]
    assert retried_at - failed_at < 3.0, "no wait of the failed attempt before the retry"
    assert times[9] - times[8] >= 3.0, "the retry waits where its own call asks"
    step = view["steps"][0]
    assert [(a["attempt"], a["outcome"]) for a in step["attempts"]] == [
        (1, "failed"),
        (2, "succeeded"),
    ]
    assert len(bq.tables[EVENTS].rows) == 2 * PAGES and bq.staging_tables() == []


@pytest.mark.anyio
async def test_a_paged_ingestions_retry_starts_from_the_first_page_with_new_staging(monkeypatch):
    bq, calls = BigQuery(), []
    rt = leg_runtime(monkeypatch, bq, paged_events("latest", bq, calls=calls, fail_at=8))
    _, view = await run_legs(rt, ["bronze/events"])
    assert view["state"] == "succeeded", view
    assert calls == [*range(9), *range(PAGES)], "the retry's first call has no continuation"
    step = view["steps"][0]
    assert [(a["attempt"], a["outcome"]) for a in step["attempts"]] == [
        (1, "failed"),
        (2, "succeeded"),
    ]
    assert "page 8" in step["attempts"][0]["error"]
    created = [
        name for kind, name in bq.requests if kind == "create_table" and "_ingestion_" in name
    ]
    assert len(created) == 2 and created[0] != created[1], "each attempt stages anew"
    assert bq.staging_tables() == [], "the failed attempt's staging was dropped too"
    assert len(bq.tables[EVENTS].rows) == 2 * PAGES


@pytest.mark.anyio
async def test_a_paged_ingestion_that_gives_up_in_a_later_leg_fails_without_its_retry(monkeypatch):
    """On the local world, a call in a later leg raises s.NonRetryableError: the attempt fails
    and is not retried, though the policy allows one, and nothing of it is published."""
    bq, calls = BigQuery(), []
    rt = leg_runtime(monkeypatch, bq, paged_events("latest", bq, calls=calls, final_at=8))
    _, view = await run_legs(rt, ["bronze/events"])
    assert view["state"] == "failed", view
    assert calls == list(range(9)), "no second attempt"
    step = view["steps"][0]
    assert (step["state"], step["attempt"], step["failures"]) == ("failed", 1, 1)
    assert [(a["attempt"], a["outcome"], a["retryable"]) for a in step["attempts"]] == [
        (1, "failed", False)
    ]
    assert (
        step["attempts"][0]["error"] == "QuotaSpent: the provider's daily quota is spent at page 8"
    )
    assert legs_of(rt.runner, step["id"])[-1] > 1, "the call that gave up ran in a later leg"
    assert EVENTS not in bq.tables and bq.staging_tables() == []


def revenue_model(
    *,
    scratch: bool = False,
    iterate: bool = False,
    check: bool = False,
    gate=None,
    counter=None,
    calls: list | None = None,
):
    """A model over an existing table: plain, through a scratch table, or through a fixed-point
    iteration and a scalar query; with a check that queries it, a gate its first call waits on,
    and a counter that puts a new value into its query each time it is called."""
    calls = calls if calls is not None else []
    source = s.external_table(
        tier=s.Tier.Bronze, key="source", partitioning=s.Partitioning.Unpartitioned
    )

    @s.model(
        tier=s.Tier.Gold,
        partitioning=s.Partitioning.Unpartitioned,
        schema={"v": "int64", "total": "int64"},
        retry_policy=ONE_RETRY,
    )
    def revenue(source: ir.Table, warehouse: s.WarehouseResource) -> ir.Table:
        calls.append(len(calls))
        if gate is not None and len(calls) == 1:
            assert gate.wait(30), "the test never released the gate"
        table = source
        if scratch:
            table = warehouse.materialize_scratch(source.mutate(v=source.v + 1))
        total = ibis.literal(0)
        if iterate:
            seed = warehouse.materialize_scratch(source.mutate(v=source.v + 1))
            table = warehouse.iterate(
                seed,
                step=lambda current: current.mutate(v=current.v * 2),
                changed=lambda current, following: current.anti_join(following, "v").count() > 0,
                max_iterations=10,
            )
            total = ibis.literal(int(warehouse.execute(table.v.sum())))
        if counter is not None:
            total = ibis.literal(next(counter))
        return table.select("v", total=total.cast("int64"))

    checks = []
    if check:

        @s.asset_check(asset=revenue, name="positive")
        def positive(revenue: ir.Table, warehouse: s.WarehouseResource) -> s.CheckResult:
            return s.CheckResult(passed=int(warehouse.execute(revenue.v.sum())) > 0)

        checks.append(positive)
    return s.definitions(assets=[source, revenue], checks=checks, engine=s.Engine.SegmentStream)


def model_bigquery() -> BigQuery:
    def answer(sql: str):
        import re as _re

        import pyarrow as pa

        if "SUM(" in sql:
            return pa.table({"x": pa.array([42], pa.int64())})
        # The convergence check finds changes until the newer state is the journal's call 4.
        newest = max(int(n) for n in _re.findall(r"_c(\d+)`", sql))
        return pa.table({"x": pa.array([newest < 4], pa.bool_())})

    bq = BigQuery(answer)
    bq.declare("bronze.source", {"v": "int64"})
    return bq


def finish_every_job(bq: BigQuery) -> None:
    """Lets every job BigQuery holds run to its end, long after the run ended: what a job left
    running does once nobody waits on it."""
    bq.clock.now += 100 * LEG_BUDGET
    for job in list(bq.jobs.values()):
        job.settle()


def running_job(request: StepRequest, part: str = "journal") -> str:
    """The id of the job the request's carried journal (``journal``, or an ingestion's
    ``publish``) says is running."""
    assert request.carried is not None
    key = f"{request.run_id}\0{request.step.id}\0{request.attempt}"
    key += "\0publish" if part == "publish" else ""
    running = Journal(key, request.carried.engine[part]).running
    assert running is not None
    return running.job_id


def unreadable_in_leg_2(bq: BigQuery, part: str = "journal"):
    """A hook that makes leg 2 of attempt 1 fail to read the job leg 1 left running, once: its
    lookup is refused for good (a 403; a 503 would be asked again), so the attempt fails
    retryably with the job's end unknown."""

    def before(request: StepRequest) -> None:
        engine = request.carried.engine if request.carried is not None else None
        if request.attempt == 1 and isinstance(engine, dict) and part in engine:
            bq.lookup_failures[running_job(request, part)] = [Forbidden("Access Denied: lookup")]

    return before


def attempt_free(sql: list[str]) -> list[str]:
    """SQL with the attempt's digest, which names its tables, taken out: two runs compare."""
    import re as _re

    return [_re.sub(r"_[0-9a-f]{32}_c", "_<attempt>_c", text) for text in sql]


def unique(submitted: list[str]) -> bool:
    return len(submitted) == len(set(submitted))


@pytest.mark.anyio
async def test_a_model_whose_publishing_query_outlasts_two_legs_succeeds(monkeypatch):
    bq = model_bigquery()
    bq.slow.append(("CREATE OR REPLACE TABLE", 2 * LEG_BUDGET + 300))
    rt = leg_runtime(monkeypatch, bq, revenue_model())
    run_id, view = await run_legs(rt, ["gold/revenue"])
    assert view["state"] == "succeeded", view
    assert legs_of(rt.runner, "gold/revenue") == [1, 2, 3]
    commits = bq.submissions("CREATE OR REPLACE TABLE")
    assert len(commits) == 1 and unique(bq.submitted), "each job is submitted once"
    step = view["steps"][0]
    assert [(a["attempt"], a["outcome"]) for a in step["attempts"]] == [(1, "succeeded")]
    assert REVENUE in bq.tables
    tail = (await orchestration.log_view(rt, run_id, "gold/revenue"))["tail"].split("\n")
    assert tail[-3:] == [
        "segmentstream engine: leg 1: waiting on warehouse call 1 (commit)",
        "segmentstream engine: leg 2: waiting on warehouse call 1 (commit)",
        "segmentstream engine: leg 3",
    ]
    assert rt.ledger._publication_leases == {}, "the commit was reported ended"


@pytest.mark.anyio
async def test_a_publication_seat_is_held_across_a_leg_and_freed_when_its_job_ends(monkeypatch):
    bq = model_bigquery()
    bq.slow.append(("CREATE OR REPLACE TABLE", LEG_BUDGET + 100))
    rt = leg_runtime(monkeypatch, bq, revenue_model())
    run_id, view = await run_legs(rt, ["gold/revenue"])
    assert view["state"] == "succeeded", view
    first, second = rt.runner.seats
    assert first == {}
    assert list(second) == [(run_id, "gold/revenue", 1)], "leg 2 starts with leg 1's seat"
    registered = [
        (attempt, ordinal, job)
        for (run, step, attempt, ordinal), (job, _) in rt.ledger._publish_jobs.items()
        if (run, step) == (run_id, "gold/revenue")
    ]
    assert registered == [(1, 0, bq.submissions("CREATE OR REPLACE")[0])], "registered once"
    assert rt.ledger._publication_leases == {}, "freed once the job was reported ended"


@pytest.mark.anyio
@pytest.mark.parametrize("shape", ["scratch", "iterate"])
async def test_a_model_whose_own_warehouse_work_outlasts_a_leg_succeeds(shape, monkeypatch):
    """A scratch table that takes longer than a leg, or a fixed-point iteration and a scalar
    query cut by a leg's end: finished calls replay from the journal, the running one is
    adopted, and the scratch tables are dropped once the step ends."""
    whole = model_bigquery()
    rt = leg_runtime(monkeypatch, whole, revenue_model(**{shape: True}))
    _, view = await run_legs(rt, ["gold/revenue"])
    assert view["state"] == "succeeded", view

    bq, calls = model_bigquery(), []
    marker = f"CREATE TABLE `{BQ_CATALOG}.gold._segmentstream_scratch_"
    marker = marker if shape == "scratch" else "SUM("
    bq.slow.append((marker, LEG_BUDGET + 100))
    rt = leg_runtime(monkeypatch, bq, revenue_model(**{shape: True}, calls=calls))
    _, view = await run_legs(rt, ["gold/revenue"])
    assert view["state"] == "succeeded", view
    assert legs_of(rt.runner, "gold/revenue") == [1, 2] and len(calls) == 2
    assert unique(bq.submitted) and len(bq.submitted) == len(whole.submitted)
    assert attempt_free(bq.tables[REVENUE].sql) == attempt_free(whole.tables[REVENUE].sql)
    assert bq.staging_tables() == [], "the step's end drops its scratch tables"


@pytest.mark.anyio
async def test_a_check_waits_across_legs(monkeypatch):
    bq = model_bigquery()
    bq.slow.append(("SUM(", LEG_BUDGET + 100))
    rt = leg_runtime(monkeypatch, bq, revenue_model(check=True))
    _, view = await run_legs(rt, ["gold/revenue"], checks=True)
    assert view["state"] == "succeeded", view
    check = "gold/revenue:check:positive"
    assert legs_of(rt.runner, check) == [1, 2]
    assert {step["id"]: step["state"] for step in view["steps"]}[check] == "succeeded"


@pytest.mark.anyio
async def test_a_destination_runs_once_and_is_refused_continuation(monkeypatch):
    bq, calls = model_bigquery(), []
    source = s.external_table(
        tier=s.Tier.Bronze, key="source", partitioning=s.Partitioning.Unpartitioned
    )

    @s.destination(connection="sheets", partitioning=s.Partitioning.Unpartitioned)
    def export(source: ir.Table, context: s.Context) -> s.Delivery:
        calls.append(context.continuation)
        context.continue_with({"page": 2})
        return s.Delivery(sent=1, rejected=0)

    definitions = s.definitions(assets=[source, export], engine=s.Engine.SegmentStream)
    rt = leg_runtime(monkeypatch, bq, definitions)
    _, view = await run_legs(rt, ["destinations/export"])
    step = view["steps"][0]
    assert (view["state"], step["state"], step["failures"]) == ("failed", "failed", 1)
    assert calls == [None] and legs_of(rt.runner, "destinations/export") == [1], "called once"
    assert "a destination cannot continue" in step["error"]
    assert step["attempts"][0]["retryable"] is False


@pytest.mark.anyio
async def test_a_function_that_changes_its_query_between_legs_fails_without_a_retry(monkeypatch):
    import itertools

    bq = model_bigquery()
    bq.slow.append(("CREATE OR REPLACE TABLE", LEG_BUDGET + 100))
    rt = leg_runtime(monkeypatch, bq, revenue_model(counter=itertools.count()))
    _, view = await run_legs(rt, ["gold/revenue"])
    step = view["steps"][0]
    assert (view["state"], step["state"], step["failures"]) == ("failed", "failed", 1)
    assert "Warehouse call 1 (commit) differs from the call" in step["error"]
    assert step["attempts"][0]["retryable"] is False, "its policy's retry is not taken"
    assert len(bq.submissions("CREATE OR REPLACE")) == 1, "the changed query is not submitted"
    # Leg 1's commit still ran when the attempt failed: it is cancelled, and reported ended
    # once BigQuery says it stopped, so it never publishes the failed attempt's output.
    commit = bq.submissions("CREATE OR REPLACE")[0]
    assert ("cancel", commit) in bq.requests
    assert rt.ledger._publication_leases == {}, "the stopped commit was reported ended"
    finish_every_job(bq)
    assert REVENUE not in bq.tables, "the failed attempt's job changed the target"


@pytest.mark.anyio
@pytest.mark.parametrize("shape", ["commit", "scratch"])
async def test_a_failed_attempt_cancels_the_job_it_left_running(shape, monkeypatch):
    """Leg 2 cannot read the state of the job leg 1 left running, a commit or a scratch table's
    computation, so the attempt fails retryably. Before its failure is recorded the worker asks
    BigQuery to cancel the job and, once it stopped, reports a commit ended: the job changes
    nothing after the attempt failed, no seat waits for its lease, and no table is left."""
    bq = model_bigquery()
    scratch = f"CREATE TABLE `{BQ_CATALOG}.gold._segmentstream_scratch_"
    bq.slow.append(("CREATE OR REPLACE TABLE" if shape == "commit" else scratch, 3 * LEG_BUDGET))
    rt = leg_runtime(monkeypatch, bq, revenue_model(scratch=True))
    rt.runner.before = unreadable_in_leg_2(bq)
    _, view = await run_legs(rt, ["gold/revenue"])
    assert view["state"] == "succeeded", view
    attempts = view["steps"][0]["attempts"]
    assert [(a["attempt"], a["outcome"]) for a in attempts] == [(1, "failed"), (2, "succeeded")]
    assert attempts[0]["retryable"] is True
    first = (bq.submissions("CREATE OR REPLACE") if shape == "commit" else bq.submissions(scratch))[
        0
    ]
    assert ("cancel", first) in bq.requests, "the first attempt's job is cancelled"
    assert rt.ledger._publication_leases == {}, "no seat waits for its lease"
    published = list(bq.tables[REVENUE].sql)
    finish_every_job(bq)
    assert bq.tables[REVENUE].sql == published, "nothing changed the target after the run"
    assert bq.staging_tables() == [], "no table of either attempt is left"


@pytest.mark.anyio
async def test_a_failed_ingestion_cancels_its_running_validation_before_dropping_staging(
    monkeypatch,
):
    """The final phase's validation query outlasts leg 1 and leg 2 cannot read its state: the
    worker asks BigQuery to cancel it before the attempt drops its staging table and fails."""
    bq = BigQuery()
    bq.slow.append(("HAVING COUNT(*) > 1", 3 * LEG_BUDGET))
    rt = leg_runtime(monkeypatch, bq, paged_events("latest", bq, pages=2))
    rt.runner.before = unreadable_in_leg_2(bq, "publish")
    _, view = await run_legs(rt, ["bronze/events"])
    assert view["state"] == "succeeded", view
    attempts = view["steps"][0]["attempts"]
    assert [(a["attempt"], a["outcome"]) for a in attempts] == [(1, "failed"), (2, "succeeded")]
    validation = bq.submissions("HAVING COUNT(*) > 1")[0]
    cancelled = bq.requests.index(("cancel", validation))
    dropped = next(
        number
        for number, (kind, subject) in enumerate(bq.requests)
        if kind == "delete_table" and "._segmentstream_ingestion_" in subject
    )
    assert cancelled < dropped, "the query is cancelled before its staging is dropped"
    finish_every_job(bq)
    assert bq.staging_tables() == [] and len(bq.tables[EVENTS].rows) == 4


@pytest.mark.anyio
async def test_a_failed_ingestions_copy_runs_on_after_its_cancel(monkeypatch):
    """An unpartitioned ingestion publishes by a table copy, and BigQuery continues a copy even
    when its job is cancelled. Leg 2 cannot read the copy leg 1 left running, so the attempt
    fails retryably: the worker asks BigQuery to cancel it, which does not stop it, waits its
    bounded while, and does not report it ended, so its publication seat waits for its lease
    and the copy stays registered unknown. The retry's commit waits for that copy by asking
    BigQuery, and then publishes; the failed attempt's copy has taken effect before it."""
    bq = BigQuery()
    bq.slow.append(("copy", 3 * LEG_BUDGET))
    rt = leg_runtime(monkeypatch, bq, paged_events("latest", bq, pages=2))
    rt.runner.before = unreadable_in_leg_2(bq, "publish")
    run_id, view = await run_legs(rt, ["bronze/events"])
    assert view["state"] == "succeeded", view
    attempts = view["steps"][0]["attempts"]
    assert [(a["attempt"], a["outcome"]) for a in attempts] == [(1, "failed"), (2, "succeeded")]
    assert attempts[0]["retryable"] is True
    first, second = bq.submissions("COPY")
    assert ("cancel", first) in bq.requests, "the failed attempt asked BigQuery to cancel it"
    assert bq.jobs[(LOCATION, first)].error is None, "the copy ran to its end regardless"
    assert bq.requests.index(("cancel", first)) < bq.requests.index(("submit", second))
    copies = bq.jobs[(LOCATION, first)], bq.jobs[(LOCATION, second)]
    assert copies[0].ends_at <= copies[1].ends_at - 3 * LEG_BUDGET, "the retry waited for it"
    registered = {
        attempt: job
        for (run, step, attempt, _), (job, _) in rt.ledger._publish_jobs.items()
        if (run, step) == (run_id, "bronze/events")
    }
    assert registered == {1: first, 2: second}
    assert list(rt.ledger._publication_leases) == [(run_id, "bronze/events", 1)], (
        "the cancelled copy was never reported ended: its seat waits for its lease"
    )
    finish_every_job(bq)
    assert len(bq.tables[EVENTS].rows) == 4 and bq.staging_tables() == []


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("mode", "marker"),
    [
        ("latest", "HAVING COUNT(*) > 1"),
        ("latest", "copy"),
        ("scoped", "IS NOT TRUE"),
        ("scoped", "MERGE"),
        ("snapshot", "BEGIN TRANSACTION"),
    ],
)
async def test_an_ingestions_final_phase_outlasting_a_leg_resumes_without_calling_it(
    mode, marker, monkeypatch
):
    """A validation query or the publish outlasts the leg: the next leg replays the final
    phase from the journal, waits on the running job and never calls the function again."""
    bq, calls = BigQuery(), []
    bq.slow.append((marker, LEG_BUDGET + 100))
    rt = leg_runtime(monkeypatch, bq, paged_events(mode, bq, calls=calls, pages=2))
    _, view = await run_legs(rt, ["bronze/events"])
    assert view["state"] == "succeeded", view
    assert legs_of(rt.runner, "bronze/events") == [1, 2], (mode, marker)
    assert calls == [0, 1], "the later leg does not call the function"
    assert unique(bq.submitted) and len(bq.tables[EVENTS].rows) == 4
    assert bq.staging_tables() == []


@pytest.mark.anyio
async def test_another_call_starts_only_when_the_longest_call_fits_the_leg(monkeypatch):
    """With fetches of 100, 450, 50, 700 and 50 s and a 600 s leg: 100 + 100 fits, so the
    second call starts; 550 + 450 does not. A leg's first call always runs, even the 700 s one
    and even once the longest call so far exceeds the whole budget."""
    bq, calls, runtime = BigQuery(), [], {}
    definitions = paged_events(
        "latest",
        bq,
        calls=calls,
        seconds=[100, 450, 50, 700, 50],
        pages=5,
        leg=lambda: runtime["rt"].runner.leg,
    )
    runtime["rt"] = rt = leg_runtime(monkeypatch, bq, definitions)
    _, view = await run_legs(rt, ["bronze/events"])
    assert view["state"] == "succeeded", view
    per_leg: dict[int, list[int]] = {}
    for page, leg in calls:
        per_leg.setdefault(leg, []).append(page)
    assert per_leg == {1: [0, 1], 2: [2, 3], 3: [4]}


async def cancelled_while_held(rt: Runtime, assets, gate) -> tuple[str, dict]:
    """Starts a run, cancels it while its step's first leg is held at ``gate``, then lets the
    leg go on; the run's view once it ends."""
    engine_runtime.configure(rt)
    try:
        run_id = await start_legs(rt, assets)

        async def running() -> bool:
            view = await orchestration.run_view(rt, run_id)
            return view["steps"][0]["state"] == "running"

        await until(running)
        assert await orchestration.cancel(rt, run_id) is None
        gate.set()
        view = await finished(rt, run_id, timeout=60.0)
        record = await rt.ledger.get_run(run_id)
        await settled(workflow.get_run(record.workflow_run_id))
    finally:
        gate.set()
        engine_runtime.configure(None)
    return run_id, view


@pytest.mark.anyio
async def test_cancelling_a_run_stops_its_multi_leg_model_at_the_next_leg(monkeypatch):
    """Leg 1 ends waiting on the commit; leg 2 sees the run being cancelled, asks BigQuery to
    cancel the job, reports it ended once BigQuery says it is done, so its table's seat is
    freed, and the step and its run end cancelled."""
    import threading

    bq, calls, gate = model_bigquery(), [], threading.Event()
    bq.slow.append(("CREATE OR REPLACE TABLE", 3 * LEG_BUDGET))
    rt = leg_runtime(monkeypatch, bq, revenue_model(scratch=True, gate=gate, calls=calls))
    _, view = await cancelled_while_held(rt, ["gold/revenue"], gate)
    step = view["steps"][0]
    assert (view["state"], step["state"]) == ("cancelled", "cancelled"), view
    assert step["error"].startswith("attempt cancelled")
    assert rt.runner.cancelled == [("gold/revenue", 2)] and len(calls) == 1
    commit = bq.submissions("CREATE OR REPLACE")[0]
    assert ("cancel", commit) in bq.requests
    assert rt.ledger._publication_leases == {}, "the cancelled commit was reported ended"
    assert bq.staging_tables() == [], "its scratch table is dropped once nothing runs"


@pytest.mark.anyio
async def test_cancelling_a_run_stops_its_multi_leg_ingestion_at_the_next_leg(monkeypatch):
    import threading

    bq, calls, gate = BigQuery(), [], threading.Event()
    events = paged_events("latest", bq, calls=calls, leg=lambda: gate.wait(30) and 0)
    rt = leg_runtime(monkeypatch, bq, events)
    _, view = await cancelled_while_held(rt, ["bronze/events"], gate)
    step = view["steps"][0]
    assert (view["state"], step["state"]) == ("cancelled", "cancelled"), view
    assert rt.runner.cancelled == [("bronze/events", 2)]
    assert [page for page, _ in calls] == list(range(6)), "leg 2 made no call"
    assert EVENTS not in bq.tables, "nothing was published"
    assert bq.staging_tables() == [], "the attempt's staging is dropped"


@pytest.mark.anyio
async def test_a_step_that_fits_one_leg_runs_as_before(monkeypatch):
    """One leg each: no continuation, no read of the log tail, and the run's events are those
    of an attempt that started and ended once."""
    bq = model_bigquery()
    rt = leg_runtime(monkeypatch, bq, revenue_model(check=True))
    reads = []
    real_read = rt.ledger.read_log

    async def read_log(*args):
        reads.append(args)
        return await real_read(*args)

    rt.ledger.read_log = read_log
    run_id, view = await run_legs(rt, ["gold/revenue"], checks=True)
    assert view["state"] == "succeeded", view
    assert rt.runner.legs == [("gold/revenue", 1), ("gold/revenue:check:positive", 1)]
    assert reads == [], "a step of one leg reads no log tail back"
    kinds = [type(event).__name__ for event in await rt.ledger.events(run_id)]
    assert kinds == [
        "RunCreated",
        "StepReady",
        "StepStarted",
        "StepSucceeded",
        "StepReady",
        "StepStarted",
        "StepSucceeded",
        "RunFinished",
    ]
    tail = (await orchestration.log_view(rt, run_id, "gold/revenue"))["tail"]
    assert "segmentstream engine: leg" not in (tail or "")
    assert unique(bq.submitted) and bq.staging_tables() == []


@pytest.mark.anyio
async def test_an_ingestion_of_an_in_memory_table_runs_again_from_another_connection(monkeypatch):
    """The starter's ``raw_customers``: an ingestion that returns ``ibis.memtable``. Ibis uploads
    the table into the identity's session dataset, which outlives the run and its connection; the
    next run, from another deployment, finds the table of that content there and uses it."""

    def customers():
        @s.ingestion(tier=s.Tier.Bronze, partitioning=s.Partitioning.Unpartitioned)
        def raw_customers() -> ir.Table:
            return ibis.memtable(
                [{"customer_id": "c-100", "segment": "enterprise"}],
                schema={"customer_id": "string", "segment": "string"},
            )

        return s.definitions(assets=[raw_customers], engine=s.Engine.SegmentStream)

    bq = BigQuery()
    for run in range(2):
        rt = leg_runtime(monkeypatch, bq, customers())
        _, view = await run_legs(rt, ["bronze/raw_customers"])
        assert view["state"] == "succeeded", (run, view)
    uploads = [subject for kind, subject in bq.requests if kind == "upload"]
    assert len(uploads) == 2 and len(set(uploads)) == 1, "the second upload finds the first's"
    assert list(bq.session) == uploads[:1]
    assert len(bq.submissions("CREATE OR REPLACE TABLE")) == 2


@pytest.mark.anyio
async def test_the_documented_paged_ingestion_runs_across_legs_as_written(monkeypatch):
    """``docs/ingestion.md``'s example, unchanged, against a shop whose every page takes five
    minutes: three pages per leg are not possible, so it runs in several legs."""
    import re as _re
    from pathlib import Path

    document = (Path(__file__).resolve().parents[3] / "docs/ingestion.md").read_text()
    code = next(
        block
        for block in _re.findall(r"```python\n(.*?)```", document, _re.DOTALL)
        if "def shop_orders" in block
    )
    bq, asked = BigQuery(), []
    orders = [
        {"id": f"o{n}", "placed_at": "2026-01-01T00:00:00+00:00", "total": float(n)}
        for n in range(5)
    ]

    class Shop:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def get(self, path, params):
            asked.append(params["after"])
            bq.clock.now += 300.0
            start = 0 if params["after"] is None else int(params["after"])
            page = {"orders": orders[start : start + 2]}
            if start + 2 < len(orders):
                page["next_cursor"] = str(start + 2)
            return SimpleNamespace(raise_for_status=lambda: None, json=lambda: page)

    monkeypatch.setattr(
        s, "get_connection", lambda key: SimpleNamespace(get_http_client=lambda: Shop())
    )
    namespace: dict = {"__name__": "docs_ingestion"}
    exec(compile(code, "docs/ingestion.md", "exec"), namespace)
    definitions = s.definitions(assets=[namespace["shop_orders"]], engine=s.Engine.SegmentStream)
    rt = leg_runtime(monkeypatch, bq, definitions)
    _, view = await run_legs(rt, ["bronze/shop_orders"])
    assert view["state"] == "succeeded", view
    assert asked == [None, "2", "4"]
    assert legs_of(rt.runner, "bronze/shop_orders") == [1, 2], "two pages fit a leg, not three"
    rows = bq.tables[f"{BQ_CATALOG}.bronze.shop_orders"].rows
    assert sorted(row["id"] for row in rows) == [f"o{n}" for n in range(5)]
