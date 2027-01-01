"""The declarations runner against the BigQuery stand-in, one leg at a time.

The end-to-end tests of steps that span legs run through the real workflows in
``test_engine_service`` (the only module that drives the Workflow SDK's local world); these
pin what the runner itself does with one request.
"""

import tempfile
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path

import pyarrow as pa
import pytest
from engine_bigquery import CATALOG, LOCATION, BigQuery, warehouse
from google.api_core.exceptions import Forbidden, NotFound, ServiceUnavailable

import segmentstream as s
from segmentstream.engine.core import Selection, plan
from segmentstream.engine.execution import DefinitionsRunner
from segmentstream.engine.project import PROJECT_ATTRIBUTE
from segmentstream.engine.runner import AttemptSuperseded, StepOutcome, StepRequest
from segmentstream.warehouse._leg import LegBudget

TARGET = f"{CATALOG}.bronze.events"
NOW = datetime(2026, 1, 10, 9, 0, tzinfo=UTC)


@pytest.fixture
def anyio_backend():
    return "asyncio"


class _Everything:
    def has_table(self, asset):
        return True

    def has_partition(self, asset, key):
        return True


def runner_for(definitions, monkeypatch, bq: BigQuery) -> tuple[DefinitionsRunner, object]:
    project = getattr(definitions, PROJECT_ATTRIBUTE)
    return DefinitionsRunner(project, warehouse(monkeypatch, bq)), project.graph()


def request(graph, assets: tuple[str, ...], step_id: str, *, daily=False, **options) -> StepRequest:
    days = (date(2026, 1, 1), date(2026, 1, 1)) if daily else (None, None)
    selection = Selection(assets, *days)
    built = plan(graph, selection, now=NOW, index=_Everything())
    step = built.step(step_id)
    assert step is not None, [candidate.id for candidate in built.steps]
    return StepRequest("run-1", step, 1, selection, graph, **options)


def snapshot_events():
    @s.ingestion(
        tier=s.Tier.Bronze,
        mode=s.IngestionMode.SnapshotHistory(),
        schema={"id": "!int64", "name": "string"},
        primary_key=("id",),
    )
    def events() -> Iterator[s.IngestionRow]:
        yield {"id": 1, "name": "a"}
        yield {"id": 2, "name": "b"}

    return s.definitions(assets=[events], engine=s.Engine.SegmentStream)


@pytest.mark.anyio
async def test_a_snapshot_ingestion_on_the_engine_publishes_its_snapshot_columns(monkeypatch):
    """Every row carries the observation's id, capture time and date, and the snapshot ledger
    records the observation once, with the staged totals."""
    bq = BigQuery()
    runner, graph = runner_for(snapshot_events(), monkeypatch, bq)
    outcome = await runner.run(request(graph, ("bronze/events",), "bronze/events"))
    assert outcome.succeeded, outcome.error
    rows = bq.tables[TARGET].rows
    assert rows is not None and len(rows) == 2
    for row in rows:
        assert {"_snapshot_id", "_snapshot_at", "_snapshot_date"} <= set(row), row
    assert len({row["_snapshot_at"] for row in rows}) == 1
    ledger = bq.ledgers.get(TARGET, [])
    assert [entry["row_count"] for entry in ledger] == [2]
    assert outcome.outputs[0].rows == 2
    assert bq.staging_tables() == [], "the staging table is dropped"


# ---- steps over legs, one request at a time ------------------------------------------------

LEG_BUDGET = 600.0


class Fence:
    """The engine's publish fence as a step's warehouse meets it, over the legs of one attempt.

    Each leg's publication gives the attempt's commit ids from the first ordinal again, as the
    engine's does, registering only the new ones. Every end the warehouse reports is checked
    against BigQuery's own state of the job at that moment: ``early`` lists the ids reported
    ended while their job still ran.
    """

    def __init__(self, bq: BigQuery, prefix: str = "segmentstream_publish_attempt1") -> None:
        self.bq = bq
        self.prefix = prefix
        self.registered: list[tuple[str, str]] = []
        self.ended: list[str] = []
        self.early: list[str] = []

    def __call__(self, target: str):
        fence = self

        class Leg:
            prior: tuple[tuple[str, str], ...] = ()

            def __init__(self) -> None:
                self.ordinal = 0

            async def next_id(self, location: str) -> str:
                job_id = f"{fence.prefix}_m{self.ordinal}"
                if self.ordinal == len(fence.registered):
                    fence.registered.append((job_id, location))
                self.ordinal += 1
                return job_id

            def ended(self, job_id: str) -> None:
                job = fence.bq.jobs.get((LOCATION, job_id))
                if job is not None and not job.done():
                    fence.early.append(job_id)
                fence.ended.append(job_id)

        @asynccontextmanager
        async def entered() -> AsyncIterator[Leg]:
            yield Leg()

        return entered()

    @property
    def unknown(self) -> list[str]:
        """The ids given whose job the warehouse never reported ended."""
        return [job_id for job_id, _ in self.registered if job_id not in self.ended]


async def run_over_legs(
    runner: DefinitionsRunner,
    first: StepRequest,
    bq: BigQuery,
    legs: int = 5,
    *,
    limit: float | None = None,
) -> tuple[StepOutcome, int]:
    """Runs the request's attempt leg by leg, each with a fresh budget on the stand-in's clock,
    until it has an outcome; the outcome and the number of legs it took. ``limit`` is the
    invocation's, past each leg's start, when the test needs the work that ends a leg. A leg
    that asked for a delay is followed by it on the stand-in's clock, as the attempt workflow
    waits it out."""
    request = first
    for leg in range(1, legs + 1):
        budget = LegBudget(
            bq.clock() + LEG_BUDGET,
            bq.clock,
            limit=None if limit is None else bq.clock() + limit,
            sleep=bq.clock.sleep,
        )
        outcome = await runner.run(replace(request, leg=leg, budget=budget))
        if not outcome.continues:
            return outcome, leg
        if outcome.after_seconds is not None:
            bq.clock.sleep(outcome.after_seconds)
        request = replace(request, carried=outcome.continuation)
    raise AssertionError(f"the attempt did not end in {legs} legs")


def leaves(value: object) -> list[object]:
    """Every value of a JSON value that is not a dict or a list."""
    if isinstance(value, dict):
        return [leaf for item in value.values() for leaf in leaves(item)]
    if isinstance(value, list):
        return [leaf for item in value for leaf in leaves(item)]
    return [value]


@pytest.mark.anyio
@pytest.mark.parametrize("budget", [False, True], ids=["unbounded", "budgeted"])
async def test_a_call_that_asks_for_a_delay_is_its_legs_last_and_hands_the_delay_on(
    monkeypatch, budget
):
    """Four pages fit one leg, but the second asks for its next call 900 s later: the leg ends
    there, whatever its budget, and returns the delay beside its continuation, not in it."""
    calls: list[int] = []

    @s.ingestion(
        tier=s.Tier.Bronze,
        mode=s.IngestionMode.Latest(),
        schema={"id": "!int64"},
        primary_key=("id",),
    )
    def events(context: s.Context) -> Iterator[s.IngestionRow]:
        page = (context.continuation or {}).get("page", 0)
        calls.append(page)
        yield {"id": page}
        if page < 3:
            context.continue_with({"page": page + 1}, after_seconds=900 if page == 1 else None)

    bq = BigQuery()
    runner, graph = runner_for(
        s.definitions(assets=[events], engine=s.Engine.SegmentStream), monkeypatch, bq
    )
    first = request(graph, ("bronze/events",), "bronze/events")

    def leg_budget() -> LegBudget | None:
        return (
            LegBudget(bq.clock() + LEG_BUDGET, bq.clock, sleep=bq.clock.sleep) if budget else None
        )

    outcome = await runner.run(replace(first, budget=leg_budget()))
    assert outcome.continues and outcome.after_seconds == 900.0, outcome
    assert calls == [0, 1], "the call that asked for a delay was the leg's last"
    assert outcome.continuation is not None
    assert outcome.continuation.author == {"page": 2}
    assert 900 not in leaves(outcome.continuation.to_dict()), "the delay is not in the envelope"
    assert outcome.progress == "2 rows staged"
    assert TARGET not in bq.tables, "nothing is published before the last call"
    second = await runner.run(
        replace(first, leg=2, carried=outcome.continuation, budget=leg_budget())
    )
    assert second.succeeded and second.after_seconds is None, second.error
    assert calls == [0, 1, 2, 3]
    assert sorted(row["id"] for row in bq.tables[TARGET].rows) == [0, 1, 2, 3]
    assert second.outputs[0].rows == 4


def backend_error() -> ServiceUnavailable:
    return ServiceUnavailable("Backend error", errors=[{"reason": "backendError"}])


@pytest.mark.anyio
async def test_a_snapshot_commit_whose_polling_fails_while_it_runs_is_waited_on_not_retried(
    monkeypatch,
):
    """The request that polls the snapshot's commit job fails with ``backendError`` while the
    job runs on. That is no failure of the job: no second commit is submitted under another id,
    the next leg adopts the job it left running, and its end is reported only once BigQuery
    says it is done, so the table's publication seat is never freed while it runs."""
    bq = BigQuery()
    bq.slow.append(("BEGIN TRANSACTION", LEG_BUDGET + 300))
    fence = Fence(bq)
    commit = f"{fence.prefix}_m0"
    bq.poll_failures[commit] = [backend_error()]
    runner, graph = runner_for(snapshot_events(), monkeypatch, bq)
    first = request(graph, ("bronze/events",), "bronze/events", publish=fence)
    outcome, legs = await run_over_legs(runner, first, bq)
    assert outcome.succeeded, outcome.error
    assert legs == 2, "the leg ended waiting on the job, and the next adopted it"
    assert bq.submissions("BEGIN TRANSACTION") == [commit], "one commit, under one id"
    assert fence.registered == [(commit, LOCATION)]
    assert fence.early == [], "no end was reported while the job ran"
    assert fence.unknown == [], "its end was reported once it was done"
    assert [entry["row_count"] for entry in bq.ledgers[TARGET]] == [2]


@pytest.mark.anyio
async def test_a_commit_whose_wait_meets_a_credential_refusal_ends_the_leg_not_the_attempt(
    monkeypatch,
):
    """The live failure: while the snapshot's commit runs, a promotion of the workspace's
    deployment is pending, and SegmentStream refuses, retryably, the Google token the poll of
    the job needs; every lookup after it meets the same refusal for the rest of the leg. That
    is no end of the job: the leg ends at its budget as for a job still running, without
    passing it, and the next leg, its token issued again, adopts the job under its id and
    learns its end. One commit, under one id, reported ended once BigQuery says it is done."""
    from test_warehouse_errors import answered, deployed_refresh_failure

    refusal = deployed_refresh_failure(
        monkeypatch, answered(503, "runtime_credentials_unavailable")
    )
    monkeypatch.undo()
    bq = BigQuery()
    bq.slow.append(("BEGIN TRANSACTION", LEG_BUDGET + 300))
    fence = Fence(bq)
    commit = f"{fence.prefix}_m0"
    bq.poll_failures[commit] = [refusal]
    bq.lookup_failures[commit] = [refusal] * 200
    ends: list[float] = []
    runner, graph = runner_for(snapshot_events(), monkeypatch, bq)
    first = request(graph, ("bronze/events",), "bronze/events", publish=fence)
    began = bq.clock()
    budget = LegBudget(began + LEG_BUDGET, bq.clock, sleep=bq.clock.sleep)
    outcome = await runner.run(replace(first, leg=1, budget=budget))
    ends.append(bq.clock())
    assert outcome.continues, outcome.error
    assert ends[0] <= began + LEG_BUDGET + 1e-9, "the wait never passed the budget"
    assert ("get_job", commit) in bq.requests, "it was asked about again"
    assert fence.unknown == [commit], "its seat is kept for the next leg"
    bq.lookup_failures[commit] = []
    budget = LegBudget(bq.clock() + LEG_BUDGET, bq.clock, sleep=bq.clock.sleep)
    second = await runner.run(replace(first, leg=2, budget=budget, carried=outcome.continuation))
    assert second.succeeded, second.error
    assert bq.submissions("BEGIN TRANSACTION") == [commit], "one commit, under one id"
    assert fence.early == [] and fence.unknown == []
    assert [entry["row_count"] for entry in bq.ledgers[TARGET]] == [2]


@pytest.mark.anyio
async def test_the_runner_states_the_legs_budget_as_the_deadline_of_its_work(monkeypatch):
    """Inside a leg, the credential layer and the warehouse read the deadline of the work at
    hand: the leg's budget, on the worker's clock; outside a leg, none is stated."""
    from segmentstream import _deadline

    seen: list[_deadline.Deadline | None] = []

    @s.ingestion(
        tier=s.Tier.Bronze,
        partitioning=s.Partitioning.Unpartitioned,
        schema={"id": "!int64"},
    )
    def events() -> Iterator[s.IngestionRow]:
        seen.append(_deadline.current())
        yield {"id": 1}

    bq = BigQuery()
    runner, graph = runner_for(
        s.definitions(assets=[events], engine=s.Engine.SegmentStream), monkeypatch, bq
    )
    budget = LegBudget(
        bq.clock() + LEG_BUDGET, bq.clock, limit=bq.clock() + 800.0, sleep=bq.clock.sleep
    )
    outcome = await runner.run(request(graph, ("bronze/events",), "bronze/events", budget=budget))
    assert outcome.succeeded, outcome.error
    assert seen == [budget.work()] and _deadline.current() is None


@pytest.mark.anyio
async def test_a_superseded_ingestions_final_phase_cancels_without_entering_the_fence_again(
    monkeypatch,
):
    """Leg 1 ends while the snapshot's commit runs. Leg 2 finds the attempt superseded when it
    enters the publication fence around that commit: it asks BigQuery to cancel the job, and
    does not report it ended, which would enter the fence again (renewing the obsolete seat and
    taking the ledger's lock) only to be refused once more. A newer attempt waits for the job."""
    bq = BigQuery()
    bq.slow.append(("BEGIN TRANSACTION", LEG_BUDGET + 300))
    fence = Fence(bq)
    commit = f"{fence.prefix}_m0"
    runner, graph = runner_for(snapshot_events(), monkeypatch, bq)
    first = request(graph, ("bronze/events",), "bronze/events", publish=fence)
    budget = LegBudget(bq.clock() + LEG_BUDGET, bq.clock, sleep=bq.clock.sleep)
    outcome = await runner.run(replace(first, leg=1, budget=budget))
    assert outcome.continues and bq.submissions("BEGIN TRANSACTION") == [commit]

    entered: list[str] = []

    @asynccontextmanager
    async def superseded(target: str) -> AsyncIterator[None]:
        entered.append(target)
        raise AttemptSuperseded("attempt 1 was retried")
        yield

    budget = LegBudget(bq.clock() + LEG_BUDGET, bq.clock, sleep=bq.clock.sleep)
    second = replace(first, leg=2, budget=budget, carried=outcome.continuation, publish=superseded)
    mark = len(bq.requests)
    with pytest.raises(AttemptSuperseded):
        await runner.run(second)
    assert ("cancel", commit) in bq.requests[mark:], "the superseded attempt's job is cancelled"
    assert len(entered) == 1, "the fence is entered once, around the commit"


@pytest.mark.anyio
async def test_a_snapshot_commit_bigquery_failed_is_tried_again_under_a_new_id(monkeypatch):
    """The first commit job itself fails with ``backendError``, so it runs no more: another is
    submitted under the next id, as unjournaled. The second outlasts the leg; the next leg
    replays the first's failure, reports it ended (it is done), and adopts the second."""
    bq = BigQuery()
    fence = Fence(bq)
    first, second = f"{fence.prefix}_m0", f"{fence.prefix}_m1"
    bq.failures[first] = backend_error()
    bq.durations[second] = LEG_BUDGET + 300
    runner, graph = runner_for(snapshot_events(), monkeypatch, bq)
    outcome, legs = await run_over_legs(
        runner, request(graph, ("bronze/events",), "bronze/events", publish=fence), bq
    )
    assert outcome.succeeded, outcome.error
    assert legs == 2
    assert bq.submissions("BEGIN TRANSACTION") == [first, second]
    assert fence.early == [] and fence.unknown == []
    assert [entry["row_count"] for entry in bq.ledgers[TARGET]] == [2]


def checked_revenue(calls: list[int]):
    """A model over an existing table and a check that queries it in its first call only: a
    branch of its Python that changes between legs."""
    import ibis.expr.types as ir

    @s.model(tier=s.Tier.Gold, partitioning=s.Partitioning.Unpartitioned, schema={"v": "int64"})
    def revenue() -> ir.Table:
        raise AssertionError("only the check runs here")

    @s.asset_check(asset=revenue, name="positive")
    def positive(revenue: ir.Table, warehouse: s.WarehouseResource) -> s.CheckResult:
        calls.append(len(calls))
        if len(calls) == 1:
            return s.CheckResult(passed=int(warehouse.execute(revenue.v.sum())) > 0)
        return s.CheckResult(passed=True)

    return s.definitions(assets=[revenue], checks=[positive], engine=s.Engine.SegmentStream)


@pytest.mark.anyio
async def test_a_replay_that_returns_without_a_recorded_call_fails_without_a_retry(monkeypatch):
    """Leg 1's check starts a query and the leg ends waiting on it; replayed, the check takes
    another branch and returns a passing result without the query. The recorded call was not
    made again, so the step does not succeed: it fails, not retried, naming the call."""
    bq, calls = BigQuery(), []
    bq.declare("gold.revenue", {"v": "int64"})
    bq.slow.append(("SUM(", LEG_BUDGET + 300))
    runner, graph = runner_for(checked_revenue(calls), monkeypatch, bq)
    check = "gold/revenue:check:positive"
    outcome, legs = await run_over_legs(runner, request(graph, ("gold/revenue",), check), bq)
    assert legs == 2 and calls == [0, 1]
    assert not outcome.succeeded and outcome.retryable is False, outcome
    assert "Warehouse call 1 (query)" in (outcome.error or ""), (
        outcome.error
    )  # call 0 is its input lookup


# ---- snapshot-history targets something else made ---------------------------------------------

EARLIER_ROWS = [{"id": 9, "name": "kept"}]
EARLIER_REFUSAL = (
    f"Warehouse relation {TARGET} has none of the snapshot columns; snapshot history needs a "
    "table it creates itself. Move or drop the existing table and run the ingestion again."
)


def plain_target(bq: BigQuery) -> None:
    """The table the engine's runner published for a snapshot-history ingestion before it
    stamped snapshot columns: unpartitioned, the declared columns only."""
    bq.declare("bronze.events", {"id": "!int64", "name": "string"}, rows=list(EARLIER_ROWS))


@pytest.mark.anyio
async def test_a_snapshot_target_without_snapshot_columns_is_refused_with_its_repair(
    monkeypatch,
):
    bq = BigQuery()
    plain_target(bq)
    schema = bq.tables[TARGET].schema
    runner, graph = runner_for(snapshot_events(), monkeypatch, bq)
    outcome = await runner.run(request(graph, ("bronze/events",), "bronze/events"))
    assert not outcome.succeeded and outcome.retryable is False, outcome
    assert EARLIER_REFUSAL in (outcome.error or ""), outcome.error
    stored = bq.tables[TARGET]
    assert stored.rows == EARLIER_ROWS and stored.schema == schema and stored.partition is None
    assert stored.fields is None, "the table's schema was never changed"
    assert TARGET not in bq.ledgers


@pytest.mark.anyio
async def test_a_snapshot_target_with_snapshot_columns_keeps_the_partitioning_refusal(
    monkeypatch,
):
    bq = BigQuery()
    bq.declare(
        "bronze.events",
        {"id": "!int64", "name": "string", "_snapshot_id": "!string", "_snapshot_date": "!date"},
        rows=[],
    )
    runner, graph = runner_for(snapshot_events(), monkeypatch, bq)
    outcome = await runner.run(request(graph, ("bronze/events",), "bronze/events"))
    assert not outcome.succeeded and outcome.retryable is False, outcome
    assert "native daily DATE partitioning on column '_snapshot_date'" in (outcome.error or "")
    assert "Move or drop" not in (outcome.error or "")


def test_the_dagster_path_refuses_a_snapshot_target_without_snapshot_columns(monkeypatch):
    import ibis

    from segmentstream._ingestion import IngestionResource, SchemaEvolution
    from segmentstream._ingestion._snapshot import observe
    from segmentstream.warehouse._relations import RelationAddress

    bq = BigQuery()
    plain_target(bq)
    resource = observe(
        IngestionResource(
            name="events",
            schema=ibis.schema({"id": "!int64", "name": "string"}),
            rows=iter([{"id": 1, "name": "a"}]),
            primary_key=("id",),
            schema_evolution=SchemaEvolution.ADDITIVE,
        ),
        run_id="run-1",
        asset_key="bronze/events",
    )
    with pytest.raises(s.WarehouseMaterializationError) as refused:
        warehouse(monkeypatch, bq).ingest_resource(
            address=RelationAddress(catalog=CATALOG, namespace="bronze", name="events"),
            resource=resource,
        )
    assert type(refused.value) is s.WarehouseMaterializationError, "never a transient failure"
    assert str(refused.value) == EARLIER_REFUSAL
    assert bq.tables[TARGET].rows == EARLIER_ROWS and bq.tables[TARGET].partition is None


# ---- a load that outlives its attempt -----------------------------------------------------------


def test_a_load_that_ends_after_its_staging_table_was_dropped_does_not_recreate_it():
    """The request that polls a load fails while the load runs on; the attempt drops its staging
    table. When the load runs, it finds no table and fails, and creates none: a table it created
    would carry no expiry."""
    from types import SimpleNamespace

    from segmentstream._ingestion._spool import SpoolFile
    from segmentstream.warehouse._bigquery_ingestion import BigQueryIngestionAdapter
    from segmentstream.warehouse._relations import RelationAddress

    bq = BigQuery()
    bq.declare("bronze.events", {"id": "!int64", "name": "string"})
    adapter = BigQueryIngestionAdapter(backend=SimpleNamespace(client=bq), location=LOCATION)
    address = RelationAddress(catalog=CATALOG, namespace="bronze", name="events")
    staging = adapter.staging_table(address, "run-1/a1")
    schema = bq.tables[TARGET].schema
    adapter.create_staging(staging, schema)
    job_id = adapter.load_job_id(address, "run-1/a1", 1, 0)
    bq.durations[job_id] = 30.0
    bq.poll_failures[job_id] = [ServiceUnavailable("polling the load")]
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "rows.json"
        path.write_text('{"id": 1, "name": "a"}\n')
        spooled = SpoolFile(path=path, size=path.stat().st_size)
        with pytest.raises(ServiceUnavailable):
            adapter.load_staging(staging, schema, spooled, job_id)
    adapter.drop_staging(staging)
    assert staging.qualified_name not in bq.tables
    bq.clock.now += 60
    load = bq.jobs[(LOCATION, job_id)]
    assert load.done()
    assert isinstance(load.error, NotFound), load.error
    assert staging.qualified_name not in bq.tables, "the load re-created the dropped table"


# ---- evaluations in replayed steps ---------------------------------------------------------------

QUESTIONS = {"relevant": {"type": "boolean", "instructions": "Is this a buyer?"}}


@pytest.fixture
def evaluations(monkeypatch) -> Iterator[list[dict]]:
    """The deployed engine's identity, with SegmentStream answering every evaluation; the
    evaluations it was asked for, in order."""
    import json
    import sys

    from segmentstream import _deployment_credentials, _runtime_context

    for name, value in {
        "VERCEL_ENV": "production",
        "SEGMENTSTREAM_URL": "https://segmentstream.example",
        "SEGMENTSTREAM_WORKSPACE_ID": "b12c66ab-e5fe-4f13-886e-9029bf89ea48",
        "SEGMENTSTREAM_ORGANIZATION_ID": "org_acme",
        "VERCEL_OIDC_TOKEN": "oidc-token",
    }.items():
        monkeypatch.setenv(name, value)
    for name in ("SEGMENTSTREAM_RUNTIME_BROKER_URL", "SEGMENTSTREAM_RUNTIME_GRANT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv(_runtime_context.RUNTIME_CONTEXT_FD_ENV, raising=False)
    monkeypatch.setitem(sys.modules, "vercel.oidc", None)
    _runtime_context._reset_runtime_context_for_testing()
    monkeypatch.setattr(_runtime_context, "_cached_provider", None)
    asked: list[dict] = []

    def segmentstream(request, timeout, *_: object) -> bytes:
        assert request.full_url.endswith("/pipeline/connections/acme_evaluation/evaluate")
        asked.append(json.loads(request.data))
        return json.dumps({"answers": {"relevant": {"probability": 0.75}}}).encode()

    monkeypatch.setattr(_deployment_credentials, "_open", segmentstream)
    yield asked
    _runtime_context._reset_runtime_context_for_testing()


def evaluated_revenue(calls: list[int]):
    """A check that evaluates, then queries the warehouse: replayed in each later leg while its
    query outlasts a leg."""
    import ibis.expr.types as ir

    @s.model(tier=s.Tier.Gold, partitioning=s.Partitioning.Unpartitioned, schema={"v": "int64"})
    def revenue() -> ir.Table:
        raise AssertionError("only the check runs here")

    @s.asset_check(asset=revenue, name="relevant")
    def relevant(revenue: ir.Table, warehouse: s.WarehouseResource) -> s.CheckResult:
        calls.append(len(calls))
        answer = s.evaluation_client("acme_evaluation").evaluate(
            state={"kind": "revenue"}, questions=QUESTIONS
        )
        total = int(warehouse.execute(revenue.v.sum()))
        relevant = answer["answers"]["relevant"]["probability"] > 0.5
        return s.CheckResult(passed=relevant or total > 0)

    return s.definitions(assets=[revenue], checks=[relevant], engine=s.Engine.SegmentStream)


@pytest.mark.anyio
async def test_a_replayed_step_is_refused_its_evaluation_before_it_is_sent(
    monkeypatch, evaluations
):
    """Leg 1 evaluates and ends waiting on the check's slow query; leg 2 calls the check again
    from the top. Its evaluation, which would be billed again, is refused before any request:
    one evaluation was sent in the attempt, which fails, not retried, saying what to do."""
    bq, calls = BigQuery(), []
    bq.declare("gold.revenue", {"v": "int64"})
    bq.slow.append(("SUM(", LEG_BUDGET + 300))
    runner, graph = runner_for(evaluated_revenue(calls), monkeypatch, bq)
    check = "gold/revenue:check:relevant"
    outcome, legs = await run_over_legs(runner, request(graph, ("gold/revenue",), check), bq)
    assert legs == 2 and calls == [0, 1]
    assert evaluations == [{"state": {"kind": "revenue"}, "questions": QUESTIONS}]
    assert not outcome.succeeded and outcome.retryable is False, outcome
    assert "ReplayRefused" in (outcome.error or ""), outcome.error
    assert "Evaluate in an ingestion that yields or pages its rows" in (outcome.error or ""), (
        outcome.error
    )


@pytest.mark.anyio
async def test_a_step_that_fits_one_leg_evaluates(monkeypatch, evaluations):
    bq, calls = BigQuery(), []
    bq.declare("gold.revenue", {"v": "int64"})
    runner, graph = runner_for(evaluated_revenue(calls), monkeypatch, bq)
    check = "gold/revenue:check:relevant"
    outcome, legs = await run_over_legs(runner, request(graph, ("gold/revenue",), check), bq)
    assert outcome.succeeded, outcome.error
    assert legs == 1 and calls == [0]
    assert len(evaluations) == 1


@pytest.mark.anyio
async def test_a_row_ingestion_evaluates_each_page_once_across_legs(monkeypatch, evaluations):
    """A row ingestion's calls are never made again: each page evaluates once, and the leg that
    waits on its publish calls no function."""

    @s.ingestion(
        tier=s.Tier.Bronze,
        mode=s.IngestionMode.SnapshotHistory(),
        schema={"id": "!int64", "relevant": "float64"},
        primary_key=("id",),
        connections=("acme_evaluation",),
    )
    def events(context: s.Context) -> Iterator[s.IngestionRow]:
        page = (context.continuation or {}).get("page", 0)
        answer = s.evaluation_client("acme_evaluation").evaluate(
            state={"page": page}, questions=QUESTIONS
        )
        yield {"id": page, "relevant": answer["answers"]["relevant"]["probability"]}
        if page < 2:
            context.continue_with({"page": page + 1})

    bq = BigQuery()
    bq.slow.append(("BEGIN TRANSACTION", LEG_BUDGET + 300))
    runner, graph = runner_for(
        s.definitions(assets=[events], engine=s.Engine.SegmentStream), monkeypatch, bq
    )
    first = request(graph, ("bronze/events",), "bronze/events")
    outcome, legs = await run_over_legs(runner, first, bq)
    assert outcome.succeeded, outcome.error
    assert legs == 2, "the publish outlasted the first leg"
    assert [asked["state"] for asked in evaluations] == [{"page": 0}, {"page": 1}, {"page": 2}]
    assert [entry["row_count"] for entry in bq.ledgers[TARGET]] == [3]


def revenue_checked_by(body):
    """A model over an existing table, and a check that runs ``body(revenue, warehouse)``."""
    import ibis.expr.types as ir

    @s.model(tier=s.Tier.Gold, partitioning=s.Partitioning.Unpartitioned, schema={"v": "int64"})
    def revenue() -> ir.Table:
        raise AssertionError("only the check runs here")

    @s.asset_check(asset=revenue, name="relevant")
    def relevant(revenue: ir.Table, warehouse: s.WarehouseResource) -> s.CheckResult:
        return s.CheckResult(passed=body(revenue, warehouse))

    return s.definitions(assets=[revenue], checks=[relevant], engine=s.Engine.SegmentStream)


def evaluate_once() -> bool:
    answer = s.evaluation_client("acme_evaluation").evaluate(
        state={"kind": "revenue"}, questions=QUESTIONS
    )
    return answer["answers"]["relevant"]["probability"] > 0.5


@pytest.mark.anyio
async def test_a_refusal_in_a_leg_that_also_ended_fails_the_attempt_without_a_retry(
    monkeypatch, evaluations
):
    """The check evaluates in a ``finally`` around a query that outlasts two legs. Leg 1 sends
    the evaluation as its leg ends; leg 2's wait ends that leg too, and its evaluation is
    refused. The refusal wins over the ended leg: the attempt fails, not retried, and the query
    it still ran is cancelled, as for any failed attempt."""

    def body(revenue, warehouse) -> bool:
        try:
            return int(warehouse.execute(revenue.v.sum())) > 0
        finally:
            evaluate_once()

    bq = BigQuery()
    bq.declare("gold.revenue", {"v": "int64"})
    bq.slow.append(("SUM(", 2 * LEG_BUDGET + 300))
    runner, graph = runner_for(revenue_checked_by(body), monkeypatch, bq)
    check = "gold/revenue:check:relevant"
    first = request(graph, ("gold/revenue",), check)
    outcome, legs = await run_over_legs(runner, first, bq, limit=800.0)
    assert legs == 2
    assert len(evaluations) == 1
    assert not outcome.succeeded and outcome.retryable is False, outcome
    assert "ReplayRefused" in (outcome.error or ""), outcome.error
    assert any(entry[0] == "cancel" for entry in bq.requests), "the running query is stopped"


@pytest.mark.anyio
async def test_a_client_called_from_a_thread_pool_is_refused_in_a_replay(monkeypatch, evaluations):
    """The client is created in the step's own thread and called from a plain thread pool,
    whose worker starts without the step's context: the client carries the journal it was
    created under, and is refused in the replay all the same."""
    from concurrent.futures import ThreadPoolExecutor

    def body(revenue, warehouse) -> bool:
        client = s.evaluation_client("acme_evaluation")
        with ThreadPoolExecutor(max_workers=2) as pool:
            answer = pool.submit(
                client.evaluate, state={"kind": "revenue"}, questions=QUESTIONS
            ).result()
        total = int(warehouse.execute(revenue.v.sum()))
        return answer["answers"]["relevant"]["probability"] > 0.5 or total > 0

    bq = BigQuery()
    bq.declare("gold.revenue", {"v": "int64"})
    bq.slow.append(("SUM(", LEG_BUDGET + 300))
    runner, graph = runner_for(revenue_checked_by(body), monkeypatch, bq)
    check = "gold/revenue:check:relevant"
    outcome, legs = await run_over_legs(runner, request(graph, ("gold/revenue",), check), bq)
    assert legs == 2
    assert len(evaluations) == 1
    assert not outcome.succeeded and outcome.retryable is False, outcome
    assert "ReplayRefused" in (outcome.error or ""), outcome.error


@pytest.mark.anyio
async def test_an_ingestion_whose_pages_span_legs_evaluates_each_page_once(
    monkeypatch, evaluations
):
    """Extraction itself continues across legs: each call takes most of a leg, so every leg
    makes one call from the continuation the last one gave, and each page evaluates once."""
    bq = BigQuery()

    @s.ingestion(
        tier=s.Tier.Bronze,
        mode=s.IngestionMode.SnapshotHistory(),
        schema={"id": "!int64", "relevant": "float64"},
        primary_key=("id",),
        connections=("acme_evaluation",),
    )
    def events(context: s.Context) -> Iterator[s.IngestionRow]:
        page = (context.continuation or {}).get("page", 0)
        answer = s.evaluation_client("acme_evaluation").evaluate(
            state={"page": page}, questions=QUESTIONS
        )
        bq.clock.now += 400  # a slow page
        yield {"id": page, "relevant": answer["answers"]["relevant"]["probability"]}
        if page < 2:
            context.continue_with({"page": page + 1})

    runner, graph = runner_for(
        s.definitions(assets=[events], engine=s.Engine.SegmentStream), monkeypatch, bq
    )
    first = request(graph, ("bronze/events",), "bronze/events")
    outcome, legs = await run_over_legs(runner, first, bq)
    assert outcome.succeeded, outcome.error
    assert legs == 3, "one page per leg"
    assert [asked["state"] for asked in evaluations] == [{"page": 0}, {"page": 1}, {"page": 2}]
    assert [entry["row_count"] for entry in bq.ledgers[TARGET]] == [3]


def read_then_wait(revenue, warehouse) -> bool:
    """Reads a table result, then waits on a slow query, and evaluates whatever happens."""
    try:
        rows = warehouse.execute(revenue.filter(revenue.v > 0))
        return len(rows) > 0 and int(warehouse.execute(revenue.v.sum())) > 0
    finally:
        evaluate_once()


def read_then_wait_quietly(revenue, warehouse) -> bool:
    """As :func:`read_then_wait`, but swallows whatever the read or the evaluation raises."""
    try:
        return read_then_wait(revenue, warehouse)
    except Exception:  # noqa: BLE001 - an author's catch-all
        return True


@pytest.mark.anyio
@pytest.mark.parametrize(
    "check", [read_then_wait, read_then_wait_quietly], ids=["raised", "swallowed"]
)
@pytest.mark.parametrize(
    ("failing", "error", "retried"),
    [
        (0, Forbidden("reading it again"), "JournalResultUnavailable"),
        (1, Forbidden("the lookup is refused"), "JobEndUnknown"),
    ],
    ids=["result-gone", "end-unknown"],
)
async def test_a_refusal_outranks_a_retried_failure_the_same_leg_met(
    monkeypatch, evaluations, check, failing, error, retried
):
    """Leg 1 reads a table result, ends waiting on a slow query and evaluates in ``finally``.
    In leg 2 BigQuery cannot give the first result again, or refuses to say what became of
    the running query; the journal holds that retried failure, and then the evaluation is
    refused. No retry of this step can succeed, so the attempt fails with the refusal, not
    retried, with the retried failure in its chain, and the jobs are stopped as before,
    whether the function lets the refusal out or swallows it."""
    bq = BigQuery(answer=lambda sql: pa.table({"v": pa.array([1], pa.int64())}))
    bq.declare("gold.revenue", {"v": "int64"}, rows=[{"v": 1}])
    bq.slow.append(("SUM(", LEG_BUDGET + 300))
    runner, graph = runner_for(revenue_checked_by(check), monkeypatch, bq)
    first = request(graph, ("gold/revenue",), "gold/revenue:check:relevant")
    budget = LegBudget(
        bq.clock() + LEG_BUDGET, bq.clock, limit=bq.clock() + 800.0, sleep=bq.clock.sleep
    )
    leg_one = await runner.run(replace(first, leg=1, budget=budget))
    assert leg_one.continues, leg_one
    queries = [job_id for job_id in bq.submitted if "_journal_" in job_id]
    assert len(queries) == 2, bq.submitted
    bq.lookup_failures[queries[failing]] = [error] * 5
    budget = LegBudget(
        bq.clock() + LEG_BUDGET, bq.clock, limit=bq.clock() + 800.0, sleep=bq.clock.sleep
    )
    outcome = await runner.run(replace(first, leg=2, budget=budget, carried=leg_one.continuation))
    assert not outcome.succeeded and outcome.retryable is False, outcome
    assert (outcome.error or "").startswith("ReplayRefused"), outcome.error
    assert retried in (outcome.error or ""), outcome.error
    assert len(evaluations) == 1


# ---- s.NonRetryableError across legs ------------------------------------------------------------


class SourceGone(s.NonRetryableError):
    """The workspace's own decision that its source cannot be read again."""


def read_or_give_up(revenue, warehouse) -> bool:
    """Reads a table result, then waits on a slow query; a warehouse failure is final."""
    try:
        rows = warehouse.execute(revenue.filter(revenue.v > 0))
        return len(rows) > 0 and int(warehouse.execute(revenue.v.sum())) > 0
    except s.WarehouseMaterializationError as error:
        raise SourceGone("the revenue table cannot be read") from error


def give_up_after_reading(revenue, warehouse) -> bool:
    """As :func:`read_or_give_up`, but gives up once the failure is handled, without a cause."""
    failed = False
    try:
        rows = warehouse.execute(revenue.filter(revenue.v > 0))
        return len(rows) > 0 and int(warehouse.execute(revenue.v.sum())) > 0
    except s.WarehouseMaterializationError:
        failed = True
    if failed:
        raise SourceGone("the revenue table cannot be read")
    return False


@pytest.mark.anyio
@pytest.mark.parametrize(
    "check", [read_or_give_up, give_up_after_reading], ids=["raised-from", "raised-after"]
)
@pytest.mark.parametrize(
    ("failing", "error", "retried"),
    [
        (0, Forbidden("reading it again"), "JournalResultUnavailable"),
        (1, Forbidden("the lookup is refused"), "JobEndUnknown"),
    ],
    ids=["result-gone", "end-unknown"],
)
async def test_a_non_retryable_error_outranks_a_retried_failure_the_journal_holds(
    monkeypatch, check, failing, error, retried
):
    """As in the refusal above, leg 2 meets a failure the journal holds and retries; here the
    check gives up with s.NonRetryableError. The journal's retried failure must not hide the
    author's decision: the attempt fails, not retried, with the author's error first and the
    journal's failure still in its chain, whether the author raised from it or after it."""
    bq = BigQuery(answer=lambda sql: pa.table({"v": pa.array([1], pa.int64())}))
    bq.declare("gold.revenue", {"v": "int64"}, rows=[{"v": 1}])
    bq.slow.append(("SUM(", LEG_BUDGET + 300))
    runner, graph = runner_for(revenue_checked_by(check), monkeypatch, bq)
    first = request(graph, ("gold/revenue",), "gold/revenue:check:relevant")
    budget = LegBudget(
        bq.clock() + LEG_BUDGET, bq.clock, limit=bq.clock() + 800.0, sleep=bq.clock.sleep
    )
    leg_one = await runner.run(replace(first, leg=1, budget=budget))
    assert leg_one.continues, leg_one
    queries = [job_id for job_id in bq.submitted if "_journal_" in job_id]
    assert len(queries) == 2, bq.submitted
    bq.lookup_failures[queries[failing]] = [error] * 5
    budget = LegBudget(
        bq.clock() + LEG_BUDGET, bq.clock, limit=bq.clock() + 800.0, sleep=bq.clock.sleep
    )
    outcome = await runner.run(replace(first, leg=2, budget=budget, carried=leg_one.continuation))
    assert not outcome.succeeded and outcome.retryable is False, outcome
    assert (outcome.error or "").startswith("SourceGone: the revenue table cannot be read"), (
        outcome.error
    )
    assert retried in (outcome.error or ""), outcome.error


@pytest.mark.anyio
@pytest.mark.parametrize("suppressed", [False, True], ids=["other-cause", "no-context"])
async def test_the_retried_failure_a_non_retryable_error_outranks_is_logged_with_the_step(
    monkeypatch, suppressed
):
    """The check handles the journal's failure and then gives up with an error that carries
    another cause, or none at all: the failure it outranks is in the step's log either way."""

    def give_up_for_another_reason(revenue, warehouse) -> bool:
        try:
            rows = warehouse.execute(revenue.filter(revenue.v > 0))
            return len(rows) > 0 and int(warehouse.execute(revenue.v.sum())) > 0
        except s.WarehouseMaterializationError:
            pass
        if suppressed:
            raise SourceGone("the revenue table cannot be read") from None
        raise SourceGone("the revenue table cannot be read") from ValueError("another cause")

    bq = BigQuery(answer=lambda sql: pa.table({"v": pa.array([1], pa.int64())}))
    bq.declare("gold.revenue", {"v": "int64"}, rows=[{"v": 1}])
    bq.slow.append(("SUM(", LEG_BUDGET + 300))
    runner, graph = runner_for(revenue_checked_by(give_up_for_another_reason), monkeypatch, bq)
    first = request(graph, ("gold/revenue",), "gold/revenue:check:relevant")
    budget = LegBudget(
        bq.clock() + LEG_BUDGET, bq.clock, limit=bq.clock() + 800.0, sleep=bq.clock.sleep
    )
    leg_one = await runner.run(replace(first, leg=1, budget=budget))
    assert leg_one.continues, leg_one
    queries = [job_id for job_id in bq.submitted if "_journal_" in job_id]
    bq.lookup_failures[queries[0]] = [Forbidden("reading it again")] * 5
    budget = LegBudget(
        bq.clock() + LEG_BUDGET, bq.clock, limit=bq.clock() + 800.0, sleep=bq.clock.sleep
    )
    outcome = await runner.run(replace(first, leg=2, budget=budget, carried=leg_one.continuation))
    assert not outcome.succeeded and outcome.retryable is False, outcome
    assert (outcome.error or "").startswith("SourceGone: the revenue table cannot be read")
    assert any("JournalResultUnavailable" in line for line in runner.last_log.lines), (
        runner.last_log.lines
    )


@pytest.mark.anyio
async def test_a_leg_that_ends_continues_whatever_the_function_raised_as_it_ended(monkeypatch):
    """The budget ends the leg inside a warehouse wait and the check's cleanup raises
    s.NonRetryableError as the wait unwinds. The end is the engine's, not a failure of the
    author's code: the attempt goes on, and the error the code raises in the next leg, with
    the query's result read, is the one that ends it, not retried."""

    def gives_up_in_its_cleanup(revenue, warehouse) -> bool:
        try:
            return int(warehouse.execute(revenue.v.sum())) > 0
        finally:
            raise SourceGone("the check gives up whatever it read")  # noqa: B012

    bq = BigQuery(answer=lambda sql: pa.table({"v": pa.array([1], pa.int64())}))
    bq.declare("gold.revenue", {"v": "int64"}, rows=[{"v": 1}])
    bq.slow.append(("SUM(", LEG_BUDGET + 300))
    runner, graph = runner_for(revenue_checked_by(gives_up_in_its_cleanup), monkeypatch, bq)
    first = request(graph, ("gold/revenue",), "gold/revenue:check:relevant")
    budget = LegBudget(
        bq.clock() + LEG_BUDGET, bq.clock, limit=bq.clock() + 800.0, sleep=bq.clock.sleep
    )
    leg_one = await runner.run(replace(first, leg=1, budget=budget))
    assert leg_one.continues and leg_one.error is None, leg_one
    budget = LegBudget(
        bq.clock() + LEG_BUDGET, bq.clock, limit=bq.clock() + 800.0, sleep=bq.clock.sleep
    )
    outcome = await runner.run(replace(first, leg=2, budget=budget, carried=leg_one.continuation))
    assert not outcome.continues and outcome.retryable is False, outcome
    assert outcome.error == "SourceGone: the check gives up whatever it read"


@pytest.mark.anyio
async def test_a_later_call_that_raises_a_non_retryable_error_fails_its_attempt_at_once(
    monkeypatch,
):
    """One page per leg; the third call, in the third leg, gives up. The attempt fails, not
    retried although its policy allows three retries, its staging is dropped and the target
    is never created: the pages staged before it publish nothing."""
    bq, calls = BigQuery(), []

    class QuotaSpent(s.NonRetryableError):
        """The provider's daily quota is spent; asking again today cannot succeed."""

    @s.ingestion(
        tier=s.Tier.Bronze,
        mode=s.IngestionMode.Latest(),
        schema={"id": "!int64"},
        primary_key=("id",),
        retry_policy=s.RetryPolicy(max_retries=3),
    )
    def events(context: s.Context) -> Iterator[s.IngestionRow]:
        page = (context.continuation or {}).get("page", 0)
        calls.append(page)
        bq.clock.now += 400  # a slow page: one a leg
        if page == 2:
            raise QuotaSpent("the provider's daily quota is spent")
        yield {"id": page}
        context.continue_with({"page": page + 1})

    runner, graph = runner_for(
        s.definitions(assets=[events], engine=s.Engine.SegmentStream), monkeypatch, bq
    )
    outcome, legs = await run_over_legs(
        runner, request(graph, ("bronze/events",), "bronze/events"), bq
    )
    assert (legs, calls) == (3, [0, 1, 2]), "one call a leg, the third raising"
    assert not outcome.succeeded and outcome.retryable is False, outcome
    assert outcome.error == "QuotaSpent: the provider's daily quota is spent"
    assert TARGET not in bq.tables and bq.staging_tables() == []
