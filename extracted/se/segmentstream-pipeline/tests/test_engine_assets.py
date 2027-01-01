"""Asset, partition and lineage reads over the in-memory ledger and through the service."""

import time
from collections.abc import Iterator, Sequence
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import httpx
import ibis.expr.types as ir
import pytest
from engine_fakes import Children

import segmentstream as s
from segmentstream.engine import assets, orchestration
from segmentstream.engine.core import (
    Asset,
    AttemptId,
    DailyCalendar,
    Emit,
    Event,
    Graph,
    Job,
    Output,
    Plan,
    RetryPolicy,
    Run,
    Selection,
    StepStarted,
    StepSucceeded,
    plan,
)
from segmentstream.engine.ledger import AttemptState, MemoryLedger, RunRecord
from segmentstream.engine.project import PROJECT_ATTRIBUTE
from segmentstream.engine.runner import StepOutcome, StepRequest
from segmentstream.engine.runtime import Runtime
from segmentstream.engine.service import create_app

NOW = datetime(2026, 1, 10, 9, 0, tzinfo=UTC)


class Clock:
    """A clock that moves only when a test moves it."""

    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> datetime:
        return self.now


class Runner:
    """Succeeds unless a step is told to fail for good, or to fail in a way worth retrying."""

    def __init__(self) -> None:
        self.fail: set[str] = set()
        self.flaky: set[str] = set()

    async def run(self, request: StepRequest) -> StepOutcome:
        if request.step.id in self.fail:
            return StepOutcome(error="no rows", retryable=False)
        if request.step.id in self.flaky:
            return StepOutcome(error="timed out", retryable=True)
        return StepOutcome((Output(request.step.asset, f"acme.{request.step.asset}", 3),))


def graph() -> Graph:
    calendar = DailyCalendar(date(2026, 1, 1))
    return Graph(
        {
            "bronze/a": Asset("bronze/a", "ingestion", calendar=calendar),
            "bronze/r": Asset("bronze/r", "ingestion", calendar=calendar, retry=RetryPolicy(1)),
            "silver/b": Asset("silver/b", "model", ("bronze/a",), calendar=calendar),
            "gold/c": Asset("gold/c", "model", ("silver/b",), frozenset({"silver/b"})),
            "raw/events": Asset("raw/events", "external"),
        },
        jobs={"daily": Job("daily", ("bronze/a", "silver/b"))},
    )


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def runtime():
    return Runtime(
        MemoryLedger(),
        Runner(),
        graph(),
        tick_seconds=5.0,
        clock=Clock(),
        workflow_status=Children(),
    )


async def run(runtime: Runtime, *, finish: bool = True, **selection) -> str:
    """Starts a run a minute after the last and, unless told not to, executes it to its end.

    A run left unfinished has its ready steps launched but not started.
    """
    runtime.clock.now += timedelta(minutes=1)  # type: ignore[attr-defined]
    children = runtime.workflow_status
    assert isinstance(children, Children)
    record = await orchestration.start_run(
        runtime,
        starter=children.coordinators,
        checks=True,
        **{"job": None, "assets": None, **selection},
    )
    tick = await orchestration.advance(runtime, record.id, launcher=children)
    done = 0
    while finish and not tick.terminal:
        launched = children.launched(record.id)
        for step_id, attempt in launched[done:]:
            await orchestration.execute_attempt(runtime, record.id, step_id, attempt)
        done = len(launched)
        tick = await orchestration.advance(runtime, record.id, launcher=children)
    return record.id


async def start(runtime: Runtime, run_id: str, step_id: str) -> None:
    """Records that a launched step's first attempt started, as its attempt workflow does."""
    started = StepStarted(AttemptId(step_id, 1), runtime.clock())
    assert await orchestration.record(runtime, run_id, started) is None


async def statuses(runtime: Runtime, key: str = "bronze/a") -> dict[str, str]:
    view = await assets.partitions_view(runtime, key)
    return {item["key"]: item["status"] for item in view["partitions"]}


@pytest.mark.anyio
async def test_partitions_read_materialized_failed_in_flight_and_missing_days(runtime):
    first = await run(runtime, job="daily", start=date(2026, 1, 1), end=date(2026, 1, 3))
    runtime.runner.fail.add("bronze/a@2026-01-04")
    failed = await run(runtime, assets=["bronze/a"], start=date(2026, 1, 4), end=date(2026, 1, 5))
    active = await run(
        runtime, finish=False, assets=["bronze/a"], start=date(2026, 1, 6), end=date(2026, 1, 7)
    )
    # A day is materializing once an attempt at it starts; a launched step that has not started
    # yet leaves its day as it was.
    await start(runtime, active, "bronze/a@2026-01-06")
    # A newer failure of a day decides it, though an older run materialized it.
    runtime.runner.fail.add("bronze/a@2026-01-01")
    await run(runtime, assets=["bronze/a"], start=date(2026, 1, 1), end=date(2026, 1, 1))

    view = await assets.partitions_view(runtime, "bronze/a")

    assert view["partitioning"] == "daily"
    assert [(item["key"], item["status"]) for item in view["partitions"]] == [
        ("2026-01-01", "failed"),
        ("2026-01-02", "materialized"),
        ("2026-01-03", "materialized"),
        ("2026-01-04", "failed"),
        ("2026-01-05", "materialized"),
        ("2026-01-06", "materializing"),
        ("2026-01-07", "missing"),
        ("2026-01-08", "missing"),
        ("2026-01-09", "missing"),
    ]
    assert view["latestMaterialization"] == {
        "partition": "2026-01-05",
        "runId": failed,
        "stepId": "bronze/a@2026-01-05",
        "recordedAt": view["latestMaterialization"]["recordedAt"],
    }
    assert first != active
    unpartitioned = await assets.partitions_view(runtime, "gold/c")
    assert (unpartitioned["partitioning"], unpartitioned["partitions"]) == ("unpartitioned", [])
    assert unpartitioned["latestMaterialization"] is None


@pytest.mark.anyio
async def test_a_failed_day_stays_failed_however_many_runs_follow(runtime):
    await run(runtime, assets=["bronze/a"], start=date(2026, 1, 1), end=date(2026, 1, 1))
    runtime.runner.fail.add("bronze/a@2026-01-01")
    await run(runtime, assets=["bronze/a"], start=date(2026, 1, 1), end=date(2026, 1, 1))
    for _ in range(20):
        await run(runtime, assets=["bronze/a"], start=date(2026, 1, 2), end=date(2026, 1, 2))

    days = await statuses(runtime)
    assert (days["2026-01-01"], days["2026-01-02"]) == ("failed", "materialized")

    runtime.runner.fail.clear()
    await run(runtime, assets=["bronze/a"], start=date(2026, 1, 1), end=date(2026, 1, 1))
    assert (await statuses(runtime))["2026-01-01"] == "materialized"


@pytest.mark.anyio
async def test_a_retried_day_is_materializing_and_a_cancelled_retry_leaves_it_failed(runtime):
    await run(runtime, assets=["bronze/r"], start=date(2026, 1, 1), end=date(2026, 1, 2))
    runtime.runner.flaky.add("bronze/r@2026-01-01")
    retried = await run(
        runtime, finish=False, assets=["bronze/r"], start=date(2026, 1, 1), end=date(2026, 1, 2)
    )
    await orchestration.execute_attempt(runtime, retried, "bronze/r@2026-01-01", 1)

    days = await statuses(runtime, "bronze/r")
    assert (days["2026-01-01"], days["2026-01-02"]) == ("materializing", "materialized")

    await orchestration.cancel(runtime, retried)
    _, cancelled = await orchestration.load(runtime, retried)
    assert cancelled.state.value == "cancelled"
    # Its next attempt never started, so the day's newest attempt is the one that failed; the
    # day whose step was cancelled before it started keeps the older materialization.
    days = await statuses(runtime, "bronze/r")
    assert (days["2026-01-01"], days["2026-01-02"]) == ("failed", "materialized")


@pytest.mark.anyio
async def test_days_no_attempt_covered_read_the_recorded_materializations(runtime):
    """A ledger kept before attempts were recorded has materializations and no attempts."""
    selection = Selection(("bronze/a",), date(2026, 1, 1), date(2026, 1, 2))
    _, events = Run.new("before", plan(runtime.graph, selection, now=NOW))
    await runtime.ledger.create_run(RunRecord("before", selection, NOW, state="succeeded"), events)
    step = "bronze/a@2026-01-01"
    assert await runtime.ledger.append(
        "before", len(events), [], materialized=[("bronze/a", "2026-01-01", step)]
    )

    days = await statuses(runtime)
    assert (days["2026-01-01"], days["2026-01-02"]) == ("materialized", "missing")


@pytest.mark.anyio
async def test_an_attempt_holds_its_days_until_a_newer_attempt_starts():
    ledger = MemoryLedger()
    selection = Selection(("bronze/a",), date(2026, 1, 1), date(2026, 1, 1))
    _, events = Run.new("older", plan(graph(), selection, now=NOW))
    for run_id in ("older", "newer"):
        await ledger.create_run(RunRecord(run_id, selection, NOW), events)
    step = "bronze/a@2026-01-01"

    def change(state: str, minutes: int) -> AttemptState:
        at = NOW + timedelta(minutes=minutes)
        return AttemptState("bronze/a", ("2026-01-01",), step, 1, state, at)

    await ledger.append("older", len(events), [], attempts=[change("running", 1)])
    await ledger.append("newer", len(events), [], attempts=[change("running", 2)])
    # The older attempt's outcome and a late report of its start leave the newer one in place.
    await ledger.append("older", len(events), [], attempts=[change("succeeded", 3)])
    await ledger.append("older", len(events), [], attempts=[change("running", 0)])

    [held] = await ledger.partition_attempts("bronze/a", ["2026-01-01", "2026-01-02"])
    assert (held.run_id, held.state) == ("newer", "running")
    await ledger.append("newer", len(events), [], attempts=[change("failed", 4)])
    [held] = await ledger.partition_attempts("bronze/a", ["2026-01-01"])
    assert (held.run_id, held.state, held.started_at) == (
        "newer",
        "failed",
        NOW + timedelta(minutes=2),
    )
    assert (await ledger.latest_runs(["bronze/a", "silver/b"]))["bronze/a"].id == "newer"
    assert list(await ledger.latest_runs(["bronze/a", "silver/b"])) == ["bronze/a"]


@pytest.mark.anyio
async def test_partitions_cover_the_newest_ninety_available_days(runtime):
    late = Runtime(
        runtime.ledger,
        runtime.runner,
        runtime.graph,
        clock=lambda: datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
    )
    view = await assets.partitions_view(late, "bronze/a")
    keys = [item["key"] for item in view["partitions"]]

    assert len(keys) == assets.MAX_PARTITIONS
    assert (keys[0], keys[-1]) == ("2026-10-02", "2026-12-30")
    assert {item["status"] for item in view["partitions"]} == {"missing"}


@pytest.mark.anyio
async def test_execution_carries_active_and_latest_runs_with_their_steps(runtime):
    finished = await run(runtime, job="daily", start=date(2026, 1, 1), end=date(2026, 1, 1))
    active = await run(
        runtime, finish=False, assets=["bronze/a"], start=date(2026, 1, 2), end=date(2026, 1, 2)
    )

    view = await assets.execution_view(runtime)

    assert view["complete"] is True
    assert [item["id"] for item in view["runs"]] == [active, finished]
    steps = view["runs"][0]["steps"]
    assert [(step["id"], step["state"]) for step in steps] == [("bronze/a@2026-01-02", "ready")]
    assert "attempts" not in steps[0]
    summaries = {item["key"]: item for item in view["assets"]}
    # An asset's newest run is the run of its newest step attempt, and the active run has not
    # started one yet.
    assert summaries["bronze/a"]["latestRun"]["id"] == finished
    assert summaries["silver/b"]["latestRun"] == {
        "id": finished,
        "job": "daily",
        "state": "succeeded",
        "createdAt": (NOW + timedelta(minutes=1)).isoformat(),
    }
    assert summaries["silver/b"]["latestMaterialization"]["partition"] == "2026-01-01"
    assert summaries["gold/c"]["latestRun"] is None
    assert summaries["gold/c"]["partitioning"] == "unpartitioned"

    await start(runtime, active, "bronze/a@2026-01-02")
    summaries = {item["key"]: item for item in (await assets.execution_view(runtime))["assets"]}
    assert summaries["bronze/a"]["latestRun"]["id"] == active


@pytest.mark.anyio
async def test_execution_leaves_runs_out_beyond_its_budgets(runtime, monkeypatch):
    await run(runtime, job="daily", start=date(2026, 1, 1), end=date(2026, 1, 3))
    await run(
        runtime, finish=False, assets=["bronze/a"], start=date(2026, 1, 4), end=date(2026, 1, 4)
    )
    monkeypatch.setattr(assets, "MAX_EXECUTION_STEPS", 2)

    view = await assets.execution_view(runtime)

    assert view["complete"] is False
    assert [len(item["steps"]) for item in view["runs"]] == [1]

    monkeypatch.setattr(assets, "MAX_EXECUTION_STEPS", 10_000)
    monkeypatch.setattr(assets, "MAX_ACTIVE_RUNS", 0)
    assert (await assets.execution_view(runtime))["complete"] is False


def finished_log(built: Plan) -> list[Event]:
    """A run's whole log with every step started and succeeded, folded without a ledger."""
    run_, events = Run.new("template", built)
    for step in built.steps:
        attempt = AttemptId(step.id, 1)
        queue: list[Event] = [StepStarted(attempt, NOW), StepSucceeded(attempt, (), NOW)]
        while queue:
            event = queue.pop(0)
            queue.extend(c.event for c in run_.apply(event) if isinstance(c, Emit))
            events.append(event)
    assert run_.state.value == "succeeded"
    return events


@pytest.mark.anyio
async def test_execution_chooses_its_runs_before_replaying_their_logs(monkeypatch):
    """Eighty finished runs of 2,000 steps, each the newest run of one asset."""
    first = date(2020, 1, 1)
    calendar = DailyCalendar(first)
    keys = [f"bronze/a{index:02d}" for index in range(80)]
    big = Graph({key: Asset(key, "ingestion", calendar=calendar) for key in keys})
    selection = Selection((keys[0],), first, first + timedelta(days=1_999), checks=False)
    built = plan(big, selection, now=NOW)
    assert len(built.steps) == 2_000
    # The runs share one log: what this measures is which logs are replayed.
    events = finished_log(built)
    ledger = MemoryLedger()
    for index, key in enumerate(keys):
        run_id = f"run-{index:02d}"
        at = NOW + timedelta(minutes=index)
        await ledger.create_run(RunRecord(run_id, selection, at, state="succeeded"), events)
        day = first.isoformat()
        newest = AttemptState(key, (day,), f"{key}@{day}", 1, "running", at)
        attempts = [newest, replace(newest, state="succeeded")]
        assert await ledger.append(run_id, len(events), [], attempts=attempts)
    replayed: list[str] = []
    read_logs = ledger.events_of

    async def events_of(run_ids: Sequence[str]) -> dict[str, list[Event]]:
        replayed.extend(run_ids)
        return await read_logs(run_ids)

    monkeypatch.setattr(ledger, "events_of", events_of)
    runtime = Runtime(ledger, Runner(), big, clock=lambda: NOW)

    began = time.perf_counter()
    view = await assets.execution_view(runtime)
    elapsed = time.perf_counter() - began

    assert view["complete"] is False
    chosen = [f"run-0{index}" for index in range(5)]
    assert [item["id"] for item in view["runs"]] == chosen
    assert replayed == chosen
    assert sum(len(item["steps"]) for item in view["runs"]) == assets.MAX_EXECUTION_STEPS
    # The platform gives up on the engine after 20 seconds; replaying all eighty logs took 25.
    assert elapsed < 5


@pytest.mark.anyio
async def test_newest_runs_and_materializations_are_probed_for_executable_assets(
    runtime, monkeypatch
):
    probed: list[list[str]] = []
    for name in ("latest_runs", "latest_materializations"):
        read = getattr(runtime.ledger, name)

        async def spy(keys: Sequence[str], read=read) -> dict[str, object]:
            probed.append(list(keys))
            return await read(keys)

        monkeypatch.setattr(runtime.ledger, name, spy)
    await run(runtime, job="daily", start=date(2026, 1, 1), end=date(2026, 1, 1))

    listed = await assets.assets_view(runtime)
    await assets.execution_view(runtime)
    external = (await assets.asset_view(runtime, "raw/events"))["asset"]

    executable = ["bronze/a", "bronze/r", "gold/c", "silver/b"]
    assert probed == [executable, executable, executable, executable, [], []]
    summaries = {item["key"]: item for item in listed["assets"]}
    assert summaries["raw/events"]["kind"] == "external"
    assert summaries["raw/events"]["latestRun"] is None
    assert (external["latestRun"], external["latestMaterialization"]) == (None, None)
    assert summaries["silver/b"]["latestRun"]["state"] == "succeeded"


def declare():
    @s.ingestion(
        tier=s.Tier.Bronze,
        partitioning=s.Partitioning.Daily(column="day", start_date="2026-01-01"),
        schema={"day": "date", "amount": "float64"},
    )
    def orders() -> Iterator[s.IngestionRow]:
        raise AssertionError("never executed")

    @s.ingestion(tier=s.Tier.Bronze, partitioning=s.Partitioning.Unpartitioned)
    def customers() -> ir.Table:
        raise AssertionError("never executed")

    @s.model(
        tier=s.Tier.Gold,
        partitioning=s.Partitioning.Unpartitioned,
        schema={"total": "float64"},
        inputs={"history": s.AllPartitions(orders)},
    )
    def revenue(history: ir.Table, customers: ir.Table) -> ir.Table:
        raise AssertionError("never executed")

    return s.definitions(assets=[orders, customers, revenue], engine=s.Engine.SegmentStream)


@pytest.mark.anyio
async def test_the_service_serves_assets_with_their_declared_schema():
    project = getattr(declare(), PROJECT_ATTRIBUTE)
    runtime = Runtime(MemoryLedger(), Runner(), project.graph(), project, clock=lambda: NOW)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app(runtime)), base_url="http://engine"
    ) as client:
        listed = (await client.get("/api/pipeline/assets")).json()
        assert [item["key"] for item in listed["assets"]] == [
            "bronze/customers",
            "bronze/orders",
            "gold/revenue",
        ]
        orders = (await client.get("/api/pipeline/assets/bronze/orders")).json()["asset"]
        assert orders["schema"] == {
            "columns": [{"name": "day", "type": "date"}, {"name": "amount", "type": "float64"}],
            "partitionColumn": "day",
        }
        assert orders["latestMaterialization"] is None and orders["latestRun"] is None
        revenue = (await client.get("/api/pipeline/assets/gold/revenue")).json()["asset"]
        assert revenue["schema"] == {
            "columns": [{"name": "total", "type": "float64"}],
            "partitionColumn": None,
        }
        customers = (await client.get("/api/pipeline/assets/bronze/customers")).json()["asset"]
        assert customers["schema"] is None
        partitions = (await client.get("/api/pipeline/partitions/bronze/orders")).json()
        assert partitions["assetKey"] == "bronze/orders" and len(partitions["partitions"]) == 9
        execution = (await client.get("/api/pipeline/execution")).json()
        assert execution["runs"] == [] and execution["complete"] is True
        assert (await client.get("/api/pipeline/assets/bronze/nope")).status_code == 404
        assert (await client.get("/api/pipeline/partitions/nope")).status_code == 404
