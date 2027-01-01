"""The declarations runner against a stand-in warehouse: inputs, outputs, checks, refusals."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import asynccontextmanager, nullcontext
from datetime import UTC, date, datetime, timedelta

import dagster as dg
import ibis
import ibis.expr.types as ir
import pytest
from engine_fakes import Children

import segmentstream as s
from segmentstream._ingestion._spool import spool_resource
from segmentstream.engine import assets, orchestration
from segmentstream.engine.core import (
    MAX_CHECK_DESCRIPTION_CHARS,
    MAX_CHECK_METADATA_BYTES,
    AttemptId,
    CheckResult,
    Output,
    Selection,
    StepSucceeded,
    event_from_dict,
    event_to_dict,
    plan,
)
from segmentstream.engine.execution import (
    ALLOW_DESTINATIONS_ENV,
    DefinitionsRunner,
    check_result,
)
from segmentstream.engine.ledger import MemoryLedger
from segmentstream.engine.project import PROJECT_ATTRIBUTE
from segmentstream.engine.runner import AttemptSuperseded, LegEnded, StepRequest
from segmentstream.engine.runtime import Runtime
from segmentstream.warehouse._errors import TransientWarehouseError, WarehouseMaterializationError
from segmentstream.warehouse._ingestion import IngestionResult

NOW = datetime(2026, 1, 10, 9, 0, tzinfo=UTC)


class FakeWarehouse(s.WarehouseResource):
    """Tables in SQLite, addressed as ``namespace__name``; records every write."""

    def __init__(self, tmp_path, **options):
        super().__init__(
            engine="bigquery", catalog="ss-test-workspace", default_namespace="bronze", **options
        )
        object.__setattr__(self, "_sqlite", sqlite3.connect(":memory:", check_same_thread=False))
        object.__setattr__(self, "_schemas", {})
        object.__setattr__(self, "_writes", [])
        object.__setattr__(self, "_spool_dir", tmp_path)
        object.__setattr__(self, "_counter", 0)

    def table(self, *, name, namespace=None):
        key = f"{namespace}__{name}"
        return ibis.table(self._schemas[key], name=key)

    # In-process: its writes cannot outlive the step, so it ignores the publication's jobs.
    def replace_table(self, *, address, expression, partition_column=None, publishing=None):
        with publishing() if publishing is not None else nullcontext():
            return self._replace(address, expression, None, None)

    def replace_date_partitions(
        self, *, address, expression, partition_column, partition_dates, publishing=None
    ):
        with publishing() if publishing is not None else nullcontext():
            return self._replace(address, expression, partition_column, partition_dates)

    def _replace(self, address, expression, column, window):
        key = f"{address.namespace}__{address.name}"
        self._schemas[key] = expression.schema()
        rows = self._sqlite.execute(str(ibis.to_sql(expression, dialect="sqlite"))).fetchall()
        self._write(key, rows, column, window)
        return ibis.table(expression.schema(), name=key)

    def ingest_resource(
        self, *, address, resource, partition_column=None, partition_dates=None, publishing=None
    ):
        self._counter += 1
        package = spool_resource(
            resource, directory=self._spool_dir / f"spool-{self._counter}", file_max_bytes=256
        )
        import json

        rows = [json.loads(line) for f in package.files for line in f.path.read_text().splitlines()]
        key = f"{address.namespace}__{address.name}"
        with publishing() if publishing is not None else nullcontext():
            self._schemas[key] = resource.schema
            self._write(
                key,
                [tuple(row[c] for c in resource.schema.names) for row in rows],
                partition_column,
                partition_dates,
            )
        return IngestionResult(package.row_count, package.byte_count, len(package.files), "fp", ())

    def ingestion_leg(
        self,
        *,
        address,
        key,
        leg,
        carried,
        run_id,
        asset_key,
        partition_column=None,
        partition_dates=None,
    ):
        """An in-process leg: calls' rows are kept in memory under the attempt's key and
        published through :meth:`ingest_resource` once the last call returned."""
        return _FakeLeg(self, address, key, carried, partition_column, partition_dates)

    def _write(self, key, rows, column, window):
        columns = ", ".join(f'"{c}"' for c in self._schemas[key].names)
        self._sqlite.execute(f'CREATE TABLE IF NOT EXISTS "{key}" ({columns})')
        if window is not None:
            marks = ", ".join("?" for _ in window)
            self._sqlite.execute(
                f'DELETE FROM "{key}" WHERE "{column}" IN ({marks})',
                tuple(d.isoformat() for d in window),
            )
        else:
            self._sqlite.execute(f'DELETE FROM "{key}"')
        marks = ", ".join("?" for _ in self._schemas[key].names)
        self._sqlite.executemany(f'INSERT INTO "{key}" VALUES ({marks})', rows)
        self._writes.append((key, None if window is None else tuple(window)))

    def rows(self, key):
        return self._sqlite.execute(f'SELECT * FROM "{key}" ORDER BY 1').fetchall()


class _FakeLeg:
    def __init__(self, warehouse, address, key, carried, column, dates):
        self._warehouse, self._address, self._key = warehouse, address, key
        self._column, self._dates = column, dates
        staged = warehouse.__dict__.setdefault("_staged", {})
        if carried is None:
            staged[key] = {"resource": None, "rows": []}
        self._staged = staged[key]

    def __enter__(self):
        return self

    def __exit__(self, kind, error, traceback):
        if error is not None and not isinstance(error, LegEnded):
            self.discard()

    @property
    def row_count(self):
        return len(self._staged["rows"])

    @property
    def state(self):
        return {"key": self._key, "rows": self.row_count}

    def stage(self, resource):
        self._staged["resource"] = self._staged["resource"] or resource
        try:
            self._staged["rows"].extend(dict(row) for row in resource)
        finally:
            resource.close()

    def end_leg(self):
        return self.state

    def finish(self, *, publishing=None, failing=None):
        first = self._staged["resource"]
        resource = s.IngestionResource(
            name=first.name,
            schema=first.schema,
            rows=iter(self._staged["rows"]),
            primary_key=first.primary_key,
            replacement_scopes=first.replacement_scopes,
            schema_evolution=first.schema_evolution,
        )
        try:
            return self._warehouse.ingest_resource(
                address=self._address,
                resource=resource,
                partition_column=self._column,
                partition_dates=self._dates,
                publishing=publishing,
            )
        except BaseException as error:
            # As the real leg does: the caller hears the error, unless the leg only ended.
            if failing is not None and not isinstance(error, LegEnded):
                failing(error)
            raise

    def discard(self):
        self._staged["rows"].clear()


def declare(*, failing_check=False, explode=False, check_answer=None, delivered=1):
    calendar = dict(column="day", start_date="2026-01-01")

    @s.ingestion(
        tier=s.Tier.Bronze,
        partitioning=s.Partitioning.Daily(**calendar),
        schema={"day": "date", "amount": "int64"},
    )
    def orders(context: s.Context) -> Iterator[s.IngestionRow]:
        context.log.info("pulling %s", ", ".join(context.partition_keys))
        if explode:
            raise RuntimeError("upstream api down")
        for key in context.partition_keys:
            yield {"day": date.fromisoformat(key), "amount": int(key[-2:])}

    @s.ingestion(
        tier=s.Tier.Bronze, partitioning=s.Partitioning.Unpartitioned, schema={"rate": "int64"}
    )
    def rates() -> Iterator[s.IngestionRow]:
        yield {"rate": 2}

    class RevenueConfig(s.Config):
        multiplier: int = 1

    @s.model(
        tier=s.Tier.Gold,
        partitioning=s.Partitioning.Daily(**calendar),
        schema={"day": "date", "total": "int64"},
    )
    def revenue(config: RevenueConfig, orders: ir.Table, rates: ir.Table) -> ir.Table:
        return orders.cross_join(rates).select(
            day=orders.day, total=orders.amount * rates.rate * config.multiplier
        )

    @s.model(
        tier=s.Tier.Gold,
        partitioning=s.Partitioning.Unpartitioned,
        schema={"total": "int64"},
        inputs={"history": s.AllPartitions(orders)},
    )
    def lifetime(history: ir.Table) -> ir.Table:
        return history.aggregate(total=history.amount.sum())

    @s.asset_check(asset=orders, name="positive")
    def positive(orders: ir.Table) -> s.CheckResult:
        if check_answer is not None:
            return check_answer()
        return s.CheckResult(
            passed=not failing_check,
            description="3 rows checked" if failing_check else None,
            metadata={"rows": 3},
        )

    @s.destination(connection="sheets", partitioning=s.Partitioning.Unpartitioned)
    def export(rates: ir.Table) -> s.Delivery:
        return s.Delivery(sent=delivered, rejected=0)

    return s.definitions(
        assets=[orders, rates, revenue, lifetime, export],
        checks=[positive],
        jobs=[s.job("doubled", assets=[revenue], config={"gold/revenue": {"multiplier": 2}})],
        engine=s.Engine.SegmentStream,
    )


def runner_for(defs, tmp_path):
    project = getattr(defs, PROJECT_ATTRIBUTE)
    warehouse = FakeWarehouse(tmp_path)
    return DefinitionsRunner(project, warehouse), project.graph(), warehouse


def request(graph, selection, step_id, attempt=1, job=None, publish=None):
    built = plan(graph, selection, now=NOW, index=_Everything())
    step = built.step(step_id)
    assert step is not None, [s.id for s in built.steps]
    return StepRequest("run-1", step, attempt, selection, graph, job, publish)


class _Everything:
    def has_table(self, asset):
        return True

    def has_partition(self, asset, key):
        return True


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_ingestion_model_and_all_partitions_read_and_write_through_the_warehouse(tmp_path):
    runner, graph, warehouse = runner_for(declare(), tmp_path)
    daily = Selection(("bronze/orders", "gold/revenue"), date(2026, 1, 1), date(2026, 1, 2))

    outcome = await runner.run(request(graph, daily, "bronze/orders@2026-01-01"))
    assert outcome.succeeded, outcome.error
    assert outcome.outputs[0].table == "ss-test-workspace.bronze.orders"
    assert outcome.outputs[0].rows == 1
    assert runner.last_log.lines == ("INFO pulling 2026-01-01",)
    await runner.run(request(graph, daily, "bronze/orders@2026-01-02"))
    assert warehouse.rows("bronze__orders") == [("2026-01-01", 1), ("2026-01-02", 2)]
    assert warehouse._writes[0] == ("bronze__orders", (date(2026, 1, 1),))

    outcome = await runner.run(request(graph, Selection(("bronze/rates",)), "bronze/rates"))
    assert outcome.succeeded and warehouse._writes[-1] == ("bronze__rates", None)

    # Models batch their days: one step for both, reading those two days of its daily input
    # and the whole unpartitioned one.
    outcome = await runner.run(request(graph, daily, "gold/revenue@2026-01-01..2026-01-02"))
    assert outcome.succeeded, outcome.error
    assert warehouse.rows("gold__revenue") == [("2026-01-01", 2), ("2026-01-02", 4)]
    assert warehouse._writes[-1] == ("gold__revenue", (date(2026, 1, 1), date(2026, 1, 2)))
    # A job's config reaches the function; without a job the config's defaults apply.
    outcome = await runner.run(
        request(graph, daily, "gold/revenue@2026-01-01..2026-01-02", job="doubled")
    )
    assert outcome.succeeded, outcome.error
    assert warehouse.rows("gold__revenue") == [("2026-01-01", 4), ("2026-01-02", 8)]

    outcome = await runner.run(request(graph, Selection(("gold/lifetime",)), "gold/lifetime"))
    assert outcome.succeeded, outcome.error
    assert warehouse.rows("gold__lifetime") == [(3,)]


@pytest.mark.anyio
async def test_a_functions_config_reaches_it_whatever_the_order_of_its_parameters(tmp_path):
    """``s.WarehouseResource`` is a configurable resource, so a ``dg.Config`` too: the config a
    function receives is the argument it names ``config``, wherever it declares it among
    ``context`` and ``warehouse``."""

    class Factor(s.Config):
        factor: int = 3

    @s.ingestion(
        tier=s.Tier.Bronze, partitioning=s.Partitioning.Unpartitioned, schema={"rate": "int64"}
    )
    def rates() -> Iterator[s.IngestionRow]:
        yield {"rate": 2}

    @s.model(tier=s.Tier.Gold, partitioning=s.Partitioning.Unpartitioned, schema={"v": "int64"})
    def warehouse_first(
        context: s.Context, warehouse: s.WarehouseResource, config: Factor, rates: ir.Table
    ) -> ir.Table:
        assert isinstance(warehouse, s.WarehouseResource) and isinstance(config, Factor)
        return rates.select(v=rates.rate * config.factor)

    @s.model(tier=s.Tier.Gold, partitioning=s.Partitioning.Unpartitioned, schema={"v": "int64"})
    def config_first(config: Factor, rates: ir.Table, warehouse: s.WarehouseResource) -> ir.Table:
        assert isinstance(warehouse, s.WarehouseResource) and isinstance(config, Factor)
        return rates.select(v=rates.rate * config.factor)

    first, second = warehouse_first, config_first
    definitions = s.definitions(
        assets=[rates, first, second],
        jobs=[
            s.job(
                "tenfold", assets=[first, second], config={"gold/warehouse_first": {"factor": 10}}
            )
        ],
        engine=s.Engine.SegmentStream,
    )
    runner, graph, warehouse = runner_for(definitions, tmp_path)
    assert (
        await runner.run(request(graph, Selection(("bronze/rates",)), "bronze/rates"))
    ).succeeded
    for step, job, expected in (
        ("gold/warehouse_first", None, 6),
        ("gold/warehouse_first", "tenfold", 20),
        ("gold/config_first", None, 6),
    ):
        outcome = await runner.run(request(graph, Selection((step,)), step, job=job))
        assert outcome.succeeded, (step, outcome.error)
        assert warehouse.rows(step.replace("/", "__")) == [(expected,)], step


@pytest.mark.anyio
async def test_a_step_commits_inside_its_publish_fence(tmp_path):
    """The fence is held around the target write itself; a refusing fence writes nothing."""
    runner, graph, warehouse = runner_for(declare(), tmp_path)
    daily = Selection(("bronze/orders", "gold/revenue"), date(2026, 1, 1), date(2026, 1, 2))
    seen: list[tuple[str, int]] = []
    targets: list[str] = []

    @asynccontextmanager
    async def holds(target):
        targets.append(target)
        seen.append(("enter", len(warehouse._writes)))
        yield
        seen.append(("leave", len(warehouse._writes)))

    @asynccontextmanager
    async def refuses(target):
        raise AttemptSuperseded("attempt 1 was retried")
        yield

    # Pulled and staged before the fence; written inside it.
    outcome = await runner.run(request(graph, daily, "bronze/orders@2026-01-01", publish=holds))
    assert outcome.succeeded and seen == [("enter", 0), ("leave", 1)]
    await runner.run(request(graph, daily, "bronze/orders@2026-01-02"))
    await runner.run(request(graph, Selection(("bronze/rates",)), "bronze/rates"))
    with pytest.raises(AttemptSuperseded):
        await runner.run(
            request(graph, daily, "bronze/orders@2026-01-02", attempt=2, publish=refuses)
        )
    with pytest.raises(AttemptSuperseded):
        await runner.run(
            request(graph, daily, "gold/revenue@2026-01-01..2026-01-02", publish=refuses)
        )
    assert [key for key, _ in warehouse._writes] == [
        "bronze__orders",
        "bronze__orders",
        "bronze__rates",
    ]
    seen.clear()
    outcome = await runner.run(
        request(graph, daily, "gold/revenue@2026-01-01..2026-01-02", publish=holds)
    )
    assert outcome.succeeded and seen == [("enter", 3), ("leave", 4)]
    # Each fence is for the table the step commits into, where its seats are counted.
    assert targets == ["ss-test-workspace.bronze.orders", "ss-test-workspace.gold.revenue"]


class RecordingPublication:
    def __init__(self) -> None:
        self.prior = (("segmentstream_publish_older_a1_m0", "EU"),)
        self.named: list[str] = []

    async def next_id(self, location: str) -> str:
        self.named.append(location)
        return f"job_{len(self.named)}"


@pytest.mark.anyio
async def test_an_in_process_warehouse_needs_no_publication_jobs(tmp_path):
    """Its writes end with the step, so it names, records and waits for no jobs."""
    runner, graph, warehouse = runner_for(declare(), tmp_path)
    daily = Selection(("bronze/orders", "gold/revenue"), date(2026, 1, 1), date(2026, 1, 2))
    publication = RecordingPublication()

    @asynccontextmanager
    async def publish(target):
        yield publication

    await runner.run(request(graph, daily, "bronze/orders@2026-01-01", publish=publish))
    await runner.run(request(graph, daily, "bronze/orders@2026-01-02", publish=publish))
    await runner.run(request(graph, Selection(("bronze/rates",)), "bronze/rates", publish=publish))
    outcome = await runner.run(
        request(graph, daily, "gold/revenue@2026-01-01..2026-01-02", publish=publish)
    )
    assert outcome.succeeded and publication.named == []


class StorageRecordingWarehouse(FakeWarehouse):
    """Records the storage partition column each whole-table replacement asks for."""

    def __init__(self, tmp_path):
        super().__init__(tmp_path)
        object.__setattr__(self, "replaced", [])

    def replace_table(self, *, address, expression, partition_column=None, publishing=None):
        self.replaced.append((f"{address.namespace}__{address.name}", partition_column))
        return super().replace_table(
            address=address,
            expression=expression,
            partition_column=partition_column,
            publishing=publishing,
        )


@pytest.mark.anyio
async def test_an_unpartitioned_model_publishes_into_its_declared_table_storage(tmp_path):
    """A model rebuilt whole on every run replaces its table day-partitioned by the column its
    ``TableStorage`` declares, as the Dagster IO manager does; one without ``TableStorage``
    asks for no layout."""

    @s.ingestion(
        tier=s.Tier.Bronze,
        partitioning=s.Partitioning.Unpartitioned,
        schema={"day": "date", "amount": "int64"},
    )
    def visits() -> Iterator[s.IngestionRow]:
        yield {"day": date(2026, 1, 1), "amount": 3}

    @s.model(
        tier=s.Tier.Silver,
        partitioning=s.Partitioning.Unpartitioned,
        storage=s.TableStorage(partition_by_date="session_date"),
        schema={"session_date": "date", "amount": "int64"},
    )
    def sessions(visits: ir.Table) -> ir.Table:
        return visits.select(session_date=visits.day, amount=visits.amount)

    @s.model(
        tier=s.Tier.Silver,
        partitioning=s.Partitioning.Unpartitioned,
        schema={"session_date": "date", "amount": "int64"},
    )
    def totals(visits: ir.Table) -> ir.Table:
        return visits.select(session_date=visits.day, amount=visits.amount)

    defs = s.definitions(assets=[visits, sessions, totals], engine=s.Engine.SegmentStream)
    project = getattr(defs, PROJECT_ATTRIBUTE)
    warehouse = StorageRecordingWarehouse(tmp_path)
    runner, graph = DefinitionsRunner(project, warehouse), project.graph()
    for step in ("bronze/visits", "silver/sessions", "silver/totals"):
        outcome = await runner.run(request(graph, Selection((step,)), step))
        assert outcome.succeeded, (step, outcome.error)
    assert warehouse.replaced == [
        ("silver__sessions", "session_date"),
        ("silver__totals", None),
    ]
    assert warehouse.rows("silver__sessions") == [("2026-01-01", 3)]


@pytest.mark.anyio
async def test_a_check_that_ran_succeeds_with_its_answer_passed_or_not(tmp_path):
    runner, graph, warehouse = runner_for(declare(), tmp_path)
    daily = Selection(("bronze/orders",), date(2026, 1, 1), date(2026, 1, 1))
    await runner.run(request(graph, daily, "bronze/orders@2026-01-01"))
    outcome = await runner.run(request(graph, daily, "bronze/orders:check:positive@2026-01-01"))
    assert outcome.succeeded and outcome.outputs == (Output("positive", "bronze/orders", 3),)
    assert outcome.check == CheckResult(True, "ERROR", None, {"rows": 3})

    runner, graph, warehouse = runner_for(declare(failing_check=True), tmp_path / "b")
    await runner.run(request(graph, daily, "bronze/orders@2026-01-01"))
    outcome = await runner.run(request(graph, daily, "bronze/orders:check:positive@2026-01-01"))
    # A failed check is an answer, not a failure: its step succeeds and carries the result.
    assert outcome.succeeded and outcome.error is None
    assert outcome.check == CheckResult(False, "ERROR", "3 rows checked", {"rows": 3})


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("answer", "error", "retryable"),
    [
        (lambda: (_ for _ in ()).throw(RuntimeError("no table")), "RuntimeError: no table", True),
        (lambda: True, "WarehouseMaterializationError: Check positive must return", False),
    ],
)
async def test_a_check_that_raises_or_returns_no_result_fails_its_step(
    tmp_path, answer, error, retryable
):
    runner, graph, _ = runner_for(declare(check_answer=answer), tmp_path)
    daily = Selection(("bronze/orders",), date(2026, 1, 1), date(2026, 1, 1))
    await runner.run(request(graph, daily, "bronze/orders@2026-01-01"))
    outcome = await runner.run(request(graph, daily, "bronze/orders:check:positive@2026-01-01"))
    assert not outcome.succeeded and outcome.check is None
    assert outcome.error is not None and outcome.error.startswith(error)
    assert outcome.retryable is retryable


def test_a_check_result_keeps_plain_metadata_and_the_text_of_the_rest():
    result = check_result(
        dg.AssetCheckResult(
            passed=False,
            severity=dg.AssetCheckSeverity.WARN,
            description="nulls found",
            metadata={
                "count": 3,
                "share": 0.25,
                "label": "x",
                "sample": dg.MetadataValue.json({"ids": [1, 2], "ok": None}),
                "key": dg.MetadataValue.asset(dg.AssetKey(["silver", "orders"])),
                "nan": float("nan"),
                "missing": None,
            },
        )
    )
    assert result == CheckResult(
        False,
        "WARN",
        "nulls found",
        {
            "count": 3,
            "share": 0.25,
            "label": "x",
            "sample": {"ids": [1, 2], "ok": None},
            "key": str(dg.AssetKey(["silver", "orders"])),
            "nan": "nan",
            "missing": None,
        },
    )
    assert not result.truncated


def test_a_check_results_size_never_fails_it_and_what_is_cut_is_flagged():
    long = "é" * (MAX_CHECK_DESCRIPTION_CHARS + 5)
    big = "y" * MAX_CHECK_METADATA_BYTES
    result = check_result(
        dg.AssetCheckResult(passed=False, description=long, metadata={"a": 1, "b": big, "c": 2})
    )
    assert result.description == long[:MAX_CHECK_DESCRIPTION_CHARS] and result.truncated
    # Entries are kept in name order until one does not fit; it and every later one are dropped.
    assert result.metadata == {"a": 1}
    fits = check_result(dg.AssetCheckResult(passed=True, description="ok", metadata={"a": 1}))
    assert not fits.truncated


@pytest.mark.anyio
@pytest.mark.parametrize("name", ["rows", "row_count", "dagster/row_count"])
async def test_a_checks_row_count_too_long_to_write_leaves_its_success_recordable(tmp_path, name):
    answer = lambda: s.CheckResult(passed=False, metadata={name: 10**5000})  # noqa: E731
    runner, graph, _ = runner_for(declare(check_answer=answer), tmp_path)
    daily = Selection(("bronze/orders",), date(2026, 1, 1), date(2026, 1, 1))
    await runner.run(request(graph, daily, "bronze/orders@2026-01-01"))
    step_id = "bronze/orders:check:positive@2026-01-01"
    outcome = await runner.run(request(graph, daily, step_id))
    assert outcome.succeeded and outcome.outputs[0].rows is None
    # The success the orchestration records serializes as the ledger writes it.
    event = StepSucceeded(AttemptId(step_id, 1), outcome.outputs, NOW, outcome.check)
    assert event_from_dict(json.loads(json.dumps(event_to_dict(event)))) == event


@pytest.mark.anyio
@pytest.mark.parametrize("delivered", [2**63, 2**64 + 1], ids=["2**63", "over-64-bits"])
async def test_a_destinations_count_out_of_bounds_is_recorded_as_none(tmp_path, delivered):
    runner, graph, _ = runner_for(declare(delivered=delivered), tmp_path)
    await runner.run(request(graph, Selection(("bronze/rates",)), "bronze/rates"))
    outcome = await runner.run(
        request(graph, Selection(("destinations/export",)), "destinations/export")
    )
    assert outcome.succeeded and outcome.outputs[0].rows is None
    event = StepSucceeded(AttemptId("destinations/export", 1), outcome.outputs, NOW)
    assert event_from_dict(json.loads(json.dumps(event_to_dict(event)))) == event


@pytest.mark.anyio
async def test_author_errors_are_retryable_and_logged(tmp_path):
    runner, graph, _ = runner_for(declare(explode=True), tmp_path)
    daily = Selection(("bronze/orders",), date(2026, 1, 1), date(2026, 1, 1))
    outcome = await runner.run(request(graph, daily, "bronze/orders@2026-01-01"))
    assert (outcome.succeeded, outcome.retryable) == (False, True)
    assert outcome.error == "RuntimeError: upstream api down"
    assert runner.last_log.lines[0] == "INFO pulling 2026-01-01"
    assert any("upstream api down" in line for line in runner.last_log.lines)


@pytest.mark.anyio
async def test_destinations_follow_the_session_guard(tmp_path, monkeypatch):
    runner, graph, _ = runner_for(declare(), tmp_path)
    assert (
        await runner.run(request(graph, Selection(("bronze/rates",)), "bronze/rates"))
    ).succeeded
    monkeypatch.setenv(ALLOW_DESTINATIONS_ENV, "0")
    outcome = await runner.run(
        request(graph, Selection(("destinations/export",)), "destinations/export")
    )
    assert not outcome.succeeded and not outcome.retryable
    assert "destinations are refused" in (outcome.error or "")
    monkeypatch.setenv(ALLOW_DESTINATIONS_ENV, "1")
    outcome = await runner.run(
        request(graph, Selection(("destinations/export",)), "destinations/export")
    )
    assert outcome.succeeded, outcome.error
    assert outcome.outputs[0].table == "connection:sheets" and outcome.outputs[0].rows == 1


@pytest.mark.anyio
async def test_session_prefix_keeps_every_dataset_apart(tmp_path):
    defs = declare()
    project = getattr(defs, PROJECT_ATTRIBUTE)
    warehouse = FakeWarehouse(tmp_path)
    object.__setattr__(warehouse, "_resolved_configuration", None)
    warehouse.__dict__  # noqa: B018 - pydantic model, attributes set below
    from segmentstream.warehouse._configuration import WarehouseRuntimeConfiguration

    configuration = WarehouseRuntimeConfiguration(
        engine="bigquery",
        catalog="ss-test-workspace",
        default_namespace="bronze",
        namespace_prefix="dev_feat_invoices_",
    )
    object.__setattr__(warehouse, "_resolved_configuration", configuration)
    runner = DefinitionsRunner(project, warehouse)
    graph = project.graph()
    outcome = await runner.run(request(graph, Selection(("bronze/rates",)), "bronze/rates"))
    assert outcome.succeeded, outcome.error
    assert outcome.outputs[0].table == "ss-test-workspace.dev_feat_invoices_bronze.rates"
    assert warehouse._writes == [("dev_feat_invoices_bronze__rates", None)]
    with pytest.raises(Exception):
        WarehouseRuntimeConfiguration(
            engine="bigquery",
            catalog="ss-test-workspace",
            default_namespace="bronze",
            namespace_prefix="bad-prefix",
        )


# ---- warehouse failures that pass are retried under the asset's policy ------------------------


def refusal(kind: type[WarehouseMaterializationError], reason: str, message: str):
    """The error the warehouse raises when BigQuery refused a write for ``reason``."""
    from google.cloud.bigquery.job.base import _error_result_to_exception

    error = kind("Could not ingest resource 'orders' into ss-test-workspace.bronze.orders.")
    error.__cause__ = _error_result_to_exception({"reason": reason, "message": message})
    return error


DML_OUTSTANDING = (
    "Resources exceeded during query execution: Too many DML statements outstanding against "
    "table ss-test-workspace:bronze.orders, limit is 20."
)


class RefusingWarehouse(FakeWarehouse):
    """Refuses its next ingestions with the given errors, then writes as the stand-in does."""

    def __init__(self, tmp_path, refusals):
        super().__init__(tmp_path)
        object.__setattr__(self, "_refusals", list(refusals))

    def ingest_resource(self, **arguments):
        if self._refusals:
            raise self._refusals.pop(0)
        return super().ingest_resource(**arguments)


@pytest.mark.anyio
async def test_the_runner_reports_a_transient_warehouse_failure_as_retryable(tmp_path):
    defs = declare()
    project = getattr(defs, PROJECT_ATTRIBUTE)
    daily = Selection(("bronze/orders",), date(2026, 1, 1), date(2026, 1, 1))
    passing = refusal(TransientWarehouseError, "resourcesExceeded", DML_OUTSTANDING)
    permanent = refusal(WarehouseMaterializationError, "invalid", "Provided Schema does not match")
    runner = DefinitionsRunner(project, RefusingWarehouse(tmp_path, [passing, permanent]))
    graph = project.graph()
    outcome = await runner.run(request(graph, daily, "bronze/orders@2026-01-01"))
    assert (outcome.succeeded, outcome.retryable) == (False, True)
    assert outcome.error == (
        "TransientWarehouseError: Could not ingest resource 'orders' into "
        f"ss-test-workspace.bronze.orders.; caused by BadRequest: 400 {DML_OUTSTANDING}"
    ), "the ledger keeps the warehouse's reason"
    outcome = await runner.run(request(graph, daily, "bronze/orders@2026-01-01", attempt=2))
    assert (outcome.succeeded, outcome.retryable) == (False, False)
    assert "Provided Schema does not match" in (outcome.error or "")


class _Clock:
    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> datetime:
        return self.now


async def _orders_day(tmp_path, refusals) -> tuple[Runtime, str, Children]:
    project = getattr(declare(), PROJECT_ATTRIBUTE)
    fake = Children()
    runtime = Runtime(
        MemoryLedger(),
        DefinitionsRunner(project, RefusingWarehouse(tmp_path, refusals)),
        project.graph(),
        project,
        clock=_Clock(),
        workflow_status=fake,
    )

    record = await orchestration.start_run(
        runtime,
        job=None,
        assets=["bronze/orders"],
        start=date(2026, 1, 1),
        end=date(2026, 1, 1),
        checks=False,
        starter=fake.coordinators,
    )
    return runtime, record.id, fake


async def _attempts(runtime: Runtime, run_id: str, fake: Children) -> dict:
    """Runs the step's attempts as the coordinator launches them; its view once the run ends."""
    step_id = "bronze/orders@2026-01-01"
    for _ in range(10):
        tick = await orchestration.advance(runtime, run_id, launcher=fake)
        if tick.terminal:
            break
        for launched in tick.launched:
            attempt = (await orchestration.run_view(runtime, run_id))["steps"][0]["attempt"]
            await orchestration.execute_attempt(runtime, run_id, launched, attempt)
        # Past the policy's longest backoff (5 s with jitter for the first retry, then 10, 20).
        runtime.clock.now += timedelta(seconds=21)
    view = await orchestration.run_view(runtime, run_id)
    return {"state": view["state"], **next(s for s in view["steps"] if s["id"] == step_id)}


@pytest.mark.anyio
async def test_a_run_whose_check_fails_succeeds_and_every_read_says_the_check_failed(tmp_path):
    project = getattr(declare(failing_check=True), PROJECT_ATTRIBUTE)
    fake = Children()
    runtime = Runtime(
        MemoryLedger(),
        DefinitionsRunner(project, FakeWarehouse(tmp_path)),
        project.graph(),
        project,
        clock=_Clock(),
        workflow_status=fake,
    )
    record = await orchestration.start_run(
        runtime,
        job=None,
        assets=["bronze/orders"],
        start=date(2026, 1, 1),
        end=date(2026, 1, 1),
        checks=True,
        starter=fake.coordinators,
    )
    for _ in range(10):
        tick = await orchestration.advance(runtime, record.id, launcher=fake)
        if tick.terminal:
            break
        for launched in tick.launched:
            await orchestration.execute_attempt(runtime, record.id, launched, 1)
    view = await orchestration.run_view(runtime, record.id)
    assert view["state"] == "succeeded"
    check = next(step for step in view["steps"] if step["check"] == "positive")
    assert (check["state"], check["error"]) == ("succeeded", None)
    assert check["checkResult"] == {"passed": False, "severity": "ERROR"}
    assert view["checks"]["failed"][0]["result"] == {
        "passed": False,
        "severity": "ERROR",
        "description": "3 rows checked",
        "metadata": {"rows": 3},
        "truncated": False,
    }
    partitions = await assets.partitions_view(runtime, "bronze/orders")
    [latest] = partitions["checks"]
    assert latest["latest"]["passed"] is False
    assert latest["latest"]["description"] == "3 rows checked"
    day = next(item for item in partitions["partitions"] if item["key"] == "2026-01-01")
    assert day["checks"] == [False]


@pytest.mark.anyio
async def test_a_transient_warehouse_failure_is_retried_under_the_assets_policy(tmp_path):
    """The live 30-day fan-out: a day refused for outstanding DML is retried, then succeeds."""
    passing = refusal(TransientWarehouseError, "resourcesExceeded", DML_OUTSTANDING)
    runtime, run_id, fake = await _orders_day(tmp_path, [passing])
    step = await _attempts(runtime, run_id, fake)
    assert (step["state"], step["attempt"], step["failures"]) == ("succeeded", 2, 1)
    assert [(a["attempt"], a["outcome"], a.get("retryable")) for a in step["attempts"]] == [
        (1, "failed", True),
        (2, "succeeded", None),
    ]
    assert DML_OUTSTANDING in step["attempts"][0]["error"]


@pytest.mark.anyio
async def test_transient_failures_past_the_policy_and_permanent_ones_give_the_step_up(tmp_path):
    passing = [
        refusal(TransientWarehouseError, "rateLimitExceeded", "Exceeded rate limits: dml")
        for _ in range(4)
    ]
    runtime, run_id, fake = await _orders_day(tmp_path, passing)
    step = await _attempts(runtime, run_id, fake)
    assert (step["state"], step["attempt"], step["failures"]) == ("failed", 4, 4), "3 retries"

    permanent = refusal(WarehouseMaterializationError, "invalid", "Provided Schema does not match")
    runtime, run_id, fake = await _orders_day(tmp_path / "permanent", [permanent])
    step = await _attempts(runtime, run_id, fake)
    assert (step["state"], step["attempt"], step["failures"]) == ("failed", 1, 1), "no retry"
    assert step["attempts"][0]["retryable"] is False


@pytest.mark.anyio
async def test_a_fence_that_fails_to_open_or_close_is_a_retryable_failure(tmp_path):
    """Its ledger was unreachable: the warehouse lets that through and the attempt is retried."""
    runner, graph, warehouse = runner_for(declare(), tmp_path)
    daily = Selection(("bronze/orders", "gold/revenue"), date(2026, 1, 1), date(2026, 1, 1))

    @asynccontextmanager
    async def unreachable(target):
        raise ConnectionError("ledger unreachable")
        yield

    outcome = await runner.run(
        request(graph, daily, "bronze/orders@2026-01-01", publish=unreachable)
    )
    assert (outcome.succeeded, outcome.retryable) == (False, True)
    assert outcome.error == (
        "PublicationUnavailable: Could not enter the publication: ledger unreachable; "
        "caused by ConnectionError: ledger unreachable"
    )
    assert warehouse._writes == [], "nothing was written outside the fence"

    @asynccontextmanager
    async def lost_on_leaving(target):
        yield
        raise ConnectionError("ledger unreachable")

    outcome = await runner.run(
        request(graph, daily, "bronze/orders@2026-01-01", publish=lost_on_leaving)
    )
    assert (outcome.succeeded, outcome.retryable) == (False, True)
    assert outcome.error.startswith("PublicationUnavailable: Could not leave the publication")


@pytest.mark.anyio
async def test_a_step_reads_a_declared_secret_and_the_ontology_by_the_deployment(
    tmp_path, monkeypatch
):
    """A step the engine runs calls ``s.get_secret`` and ``s.get_ontology()`` as a managed run's
    would; the deployed service asks SegmentStream by the deployment's identity, naming the run."""
    import io
    import json
    import sys
    from urllib.error import HTTPError

    import httpx

    from segmentstream import _deployment_credentials, _ontology, _runtime_context

    workspace_id = "b12c66ab-e5fe-4f13-886e-9029bf89ea48"
    workspace_url = f"https://segmentstream.example/api/internal/v1/workspaces/{workspace_id}"
    for name, value in {
        "VERCEL_ENV": "production",
        "SEGMENTSTREAM_URL": "https://segmentstream.example",
        "SEGMENTSTREAM_WORKSPACE_ID": workspace_id,
        "SEGMENTSTREAM_ORGANIZATION_ID": "org_acme",
        "VERCEL_OIDC_TOKEN": "oidc-token",
    }.items():
        monkeypatch.setenv(name, value)
    for name in ("SEGMENTSTREAM_RUNTIME_BROKER_URL", "SEGMENTSTREAM_RUNTIME_GRANT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv(_runtime_context.RUNTIME_CONTEXT_FD_ENV, raising=False)
    # The environment's OIDC token, as a function without the Vercel SDK reads it.
    monkeypatch.setitem(sys.modules, "vercel.oidc", None)
    _runtime_context._reset_runtime_context_for_testing()
    _deployment_credentials._reset_for_testing()
    monkeypatch.setattr(_runtime_context, "_cached_provider", None)

    asked = []

    def segmentstream(request, timeout, *_: object):
        asked.append(request)
        assert request.get_header("X-segmentstream-runtime-identity") == "oidc-token"
        assert request.get_header("X-segmentstream-run-id") == "run-1"
        if request.full_url == f"{workspace_url}/pipeline/secrets/acme-api-token/resolve":
            return json.dumps(
                {"name": "acme-api-token", "value": "declared-value", "version": 2}
            ).encode()
        if request.full_url == f"{workspace_url}/pipeline/ontology-token/issue":
            expires = (datetime.now(UTC) + timedelta(minutes=5)).isoformat()
            return json.dumps(
                {
                    "ontologyUrl": "https://workspace.acme.example",
                    "accessToken": "ontology-workload-token",
                    "expiresAt": expires,
                }
            ).encode()
        body = io.BytesIO(json.dumps({"error": "runtime_value_not_granted"}).encode())
        raise HTTPError(request.full_url, 403, "Forbidden", {}, body)

    ontology_requests = []

    def ontology(request):
        ontology_requests.append(request)
        return httpx.Response(200, json={"name": "Pipeline workers"})

    monkeypatch.setattr(_deployment_credentials, "_open", segmentstream)
    monkeypatch.setattr(_ontology.httpx, "HTTPTransport", lambda **_: httpx.MockTransport(ontology))

    @s.ingestion(
        tier=s.Tier.Bronze,
        partitioning=s.Partitioning.Unpartitioned,
        schema={"secret_length": "int64", "principal": "string"},
        secrets=("acme-api-token",),
    )
    def provider_access() -> Iterator[s.IngestionRow]:
        value = s.get_secret("acme-api-token")
        with s.get_ontology().get_http_client() as client:
            response = client.get("api/ontology/me")
            response.raise_for_status()
        yield {"secret_length": len(value), "principal": response.json()["name"]}

    defs = s.definitions(assets=[provider_access], engine=s.Engine.SegmentStream)
    runner, graph, warehouse = runner_for(defs, tmp_path)
    selection = Selection(("bronze/provider_access",))

    outcome = await runner.run(request(graph, selection, "bronze/provider_access"))

    assert outcome.succeeded, outcome.error
    assert warehouse.rows("bronze__provider_access") == [(14, "Pipeline workers")]
    assert [r.full_url for r in asked] == [
        f"{workspace_url}/pipeline/secrets/acme-api-token/resolve",
        f"{workspace_url}/pipeline/ontology-token/issue",
    ]
    [read] = ontology_requests
    assert str(read.url) == "https://workspace.acme.example/api/ontology/me"
    assert read.headers["authorization"] == "Bearer ontology-workload-token"
    _deployment_credentials._reset_for_testing()
    _runtime_context._reset_runtime_context_for_testing()


# @legacy pipeline.get-secret
@pytest.mark.anyio
async def test_a_destination_without_a_connection_reads_its_declared_secret(tmp_path, monkeypatch):
    """A destination that declares no connection reads the workspace secret it declares by the
    deployment's identity, as any step does, and asks for no connection."""
    import io
    import json
    import sys
    from urllib.error import HTTPError

    from segmentstream import _deployment_credentials, _runtime_context

    workspace_id = "b12c66ab-e5fe-4f13-886e-9029bf89ea48"
    workspace_url = f"https://segmentstream.example/api/internal/v1/workspaces/{workspace_id}"
    for name, value in {
        "VERCEL_ENV": "production",
        "SEGMENTSTREAM_URL": "https://segmentstream.example",
        "SEGMENTSTREAM_WORKSPACE_ID": workspace_id,
        "SEGMENTSTREAM_ORGANIZATION_ID": "org_acme",
        "VERCEL_OIDC_TOKEN": "oidc-token",
    }.items():
        monkeypatch.setenv(name, value)
    for name in ("SEGMENTSTREAM_RUNTIME_BROKER_URL", "SEGMENTSTREAM_RUNTIME_GRANT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv(_runtime_context.RUNTIME_CONTEXT_FD_ENV, raising=False)
    monkeypatch.setitem(sys.modules, "vercel.oidc", None)
    _runtime_context._reset_runtime_context_for_testing()
    _deployment_credentials._reset_for_testing()
    monkeypatch.setattr(_runtime_context, "_cached_provider", None)

    asked = []

    def segmentstream(request, timeout, *_: object):
        asked.append(request.full_url)
        if request.full_url == f"{workspace_url}/pipeline/secrets/acme-api-token/resolve":
            return json.dumps(
                {"name": "acme-api-token", "value": "declared-value", "version": 2}
            ).encode()
        body = io.BytesIO(json.dumps({"error": "runtime_value_not_granted"}).encode())
        raise HTTPError(request.full_url, 403, "Forbidden", {}, body)

    monkeypatch.setattr(_deployment_credentials, "_open", segmentstream)

    @s.ingestion(
        tier=s.Tier.Bronze, partitioning=s.Partitioning.Unpartitioned, schema={"rate": "int64"}
    )
    def rates() -> Iterator[s.IngestionRow]:
        yield {"rate": 2}

    sent = []

    @s.destination(partitioning=s.Partitioning.Unpartitioned, secrets=("acme-api-token",))
    def acme_rates(rates: ir.Table) -> s.Delivery:
        sent.append((s.get_secret("acme-api-token"), rates.columns))
        return s.Delivery(sent=1)

    defs = s.definitions(assets=[rates, acme_rates], engine=s.Engine.SegmentStream)
    runner, graph, _ = runner_for(defs, tmp_path)
    built = await runner.run(request(graph, Selection(("bronze/rates",)), "bronze/rates"))
    assert built.succeeded, built.error
    step = request(graph, Selection(("destinations/acme_rates",)), "destinations/acme_rates")
    # A session refuses it like any destination.
    monkeypatch.setenv(ALLOW_DESTINATIONS_ENV, "0")
    assert "destinations are refused" in ((await runner.run(step)).error or "")
    assert sent == [] and asked == []
    monkeypatch.setenv(ALLOW_DESTINATIONS_ENV, "1")

    outcome = await runner.run(step)

    assert outcome.succeeded, outcome.error
    assert sent == [("declared-value", ("rate",))]
    assert outcome.outputs[0].table == "destinations/acme_rates" and outcome.outputs[0].rows == 1
    assert asked == [f"{workspace_url}/pipeline/secrets/acme-api-token/resolve"]
    _deployment_credentials._reset_for_testing()
    _runtime_context._reset_runtime_context_for_testing()


@pytest.mark.anyio
async def test_a_step_evaluates_through_a_declared_evaluation_connection(tmp_path, monkeypatch):
    """A step the engine runs calls ``s.evaluation_client(key).evaluate(...)`` unchanged from a
    managed run's; the deployed service asks SegmentStream by the deployment's identity, naming
    the run, once per evaluation."""
    import json
    import sys

    from segmentstream import _deployment_credentials, _runtime_context

    workspace_id = "b12c66ab-e5fe-4f13-886e-9029bf89ea48"
    workspace_url = f"https://segmentstream.example/api/internal/v1/workspaces/{workspace_id}"
    for name, value in {
        "VERCEL_ENV": "production",
        "SEGMENTSTREAM_URL": "https://segmentstream.example",
        "SEGMENTSTREAM_WORKSPACE_ID": workspace_id,
        "SEGMENTSTREAM_ORGANIZATION_ID": "org_acme",
        "VERCEL_OIDC_TOKEN": "oidc-token",
    }.items():
        monkeypatch.setenv(name, value)
    for name in ("SEGMENTSTREAM_RUNTIME_BROKER_URL", "SEGMENTSTREAM_RUNTIME_GRANT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv(_runtime_context.RUNTIME_CONTEXT_FD_ENV, raising=False)
    monkeypatch.setitem(sys.modules, "vercel.oidc", None)
    _runtime_context._reset_runtime_context_for_testing()
    _deployment_credentials._reset_for_testing()
    monkeypatch.setattr(_runtime_context, "_cached_provider", None)

    asked = []

    def segmentstream(request, timeout, *_: object):
        asked.append(json.loads(request.data))
        assert request.full_url == f"{workspace_url}/pipeline/connections/acme_evaluation/evaluate"
        assert request.get_header("X-segmentstream-runtime-identity") == "oidc-token"
        assert request.get_header("X-segmentstream-run-id") == "run-1"
        return json.dumps(
            {"answers": {"relevant": {"type": "boolean", "probability": 0.75}}}
        ).encode()

    monkeypatch.setattr(_deployment_credentials, "_open", segmentstream)
    questions = {"relevant": {"type": "boolean", "instructions": "Is this a buyer?"}}

    @s.ingestion(
        tier=s.Tier.Bronze,
        partitioning=s.Partitioning.Unpartitioned,
        schema={"lead": "string", "relevant": "float64"},
        connections=("acme_evaluation",),
    )
    def lead_evaluations() -> Iterator[s.IngestionRow]:
        client = s.evaluation_client("acme_evaluation")
        for lead in ("first", "second"):
            result = client.evaluate(state={"lead": lead}, questions=questions)
            yield {"lead": lead, "relevant": result["answers"]["relevant"]["probability"]}

    defs = s.definitions(assets=[lead_evaluations], engine=s.Engine.SegmentStream)
    runner, graph, warehouse = runner_for(defs, tmp_path)
    selection = Selection(("bronze/lead_evaluations",))

    outcome = await runner.run(request(graph, selection, "bronze/lead_evaluations"))

    assert outcome.succeeded, outcome.error
    assert sorted(warehouse.rows("bronze__lead_evaluations")) == [
        ("first", 0.75),
        ("second", 0.75),
    ]
    assert asked == [
        {"state": {"lead": "first"}, "questions": questions},
        {"state": {"lead": "second"}, "questions": questions},
    ]
    _deployment_credentials._reset_for_testing()
    _runtime_context._reset_runtime_context_for_testing()


@pytest.mark.anyio
@pytest.mark.parametrize("scenario", ["continue", "cancel", "lost", "retry"])
async def test_ga4_model_replays_the_same_chunk_without_a_second_warehouse_write(
    tmp_path, monkeypatch, scenario
):
    from dataclasses import replace
    from unittest.mock import Mock

    from segmentstream import _runtime_context
    from segmentstream._deployment_credentials import DeploymentCredentialsProvider
    from segmentstream.warehouse._leg import LegBudget

    identity = Mock()
    provider = DeploymentCredentialsProvider(identity)
    monkeypatch.setattr(_runtime_context, "_execution_credentials_provider", lambda: provider)
    sent = []
    seats = []
    active = []
    registered = []
    ended = []
    attempt = 2 if scenario == "retry" else 1

    class Publication:
        @property
        def prior(self):
            return ((previous, "EU"),) if scenario == "retry" else ()

        async def next_id(self, location):
            assert location == "EU"
            registered.append(job_id)
            return job_id

        def ended(self, value):
            ended.append(value)

    @asynccontextmanager
    async def publish(target):
        seats.append(target)
        active.append(target)
        try:
            yield Publication()
        finally:
            active.pop()

    identity.post.side_effect = lambda path, **kwargs: _ga4_post(
        path, scenario, sent, active, registered, previous, job_id, **kwargs
    )

    @s.model(
        tier=s.Tier.Bronze,
        connections=("ga4",),
        schema={"event_date": "date"},
        partitioning=s.Partitioning.Daily(
            column="event_date",
            start_date="2026-01-01",
            backfill_policy=s.SingleRunBackfillPolicy(),
        ),
    )
    def events(context: s.Context) -> s.Ga4QueryResult:
        client = s.ga4_bigquery_client("ga4", context=context)
        assert client.table_for_date("2026-01-01").columns == ("event_date",)
        client.query("SELECT event_date FROM events_20260101")
        return client.result()

    runner, graph, warehouse = runner_for(s.definitions(assets=[events]), tmp_path)
    daily = Selection(("bronze/events",), date(2026, 1, 1), date(2026, 1, 2))
    step = plan(graph, daily, now=NOW, index=_Everything()).steps[0]
    object.__setattr__(warehouse, "_backend", Mock())
    object.__setattr__(warehouse, "location", "EU")
    previous = orchestration.publish_job_id("run-1", step.id, 1, 0)
    job_id = orchestration.publish_job_id("run-1", step.id, attempt, 0)
    first = replace(
        request(graph, daily, step.id, attempt=attempt, publish=publish),
        budget=LegBudget(2, clock=lambda: 0),
    )
    outcome = await runner.run(first)
    if scenario == "retry":
        assert outcome.succeeded, outcome
        assert [p["operation"] for p in sent] == ["describe", "query/cancel", "query"]
        assert sent[1]["attempt"] == 1 and sent[2]["attempt"] == 2
        assert ended == [job_id] and job_id != previous
        return
    if scenario == "lost":
        assert not outcome.succeeded and not outcome.continuation
        assert sent[-1]["operation"] == "query/cancel" and ended == [job_id]
        return
    assert outcome.continuation, outcome
    assert registered == [job_id] and not ended
    second = replace(first, leg=2, carried=outcome.continuation)
    if scenario == "cancel":
        await runner.cancel(second)
        assert sent[-1]["operation"] == "query/cancel" and ended == [job_id]
        return
    final = await runner.run(second)
    assert registered == [job_id, job_id] and ended == [job_id]
    assert final.succeeded, final
    assert not warehouse._writes
    assert final.outputs == (Output("bronze/events", seats[0], None),)
    assert seats == [seats[0], seats[0]] and not active
    assert sent[:2] == sent[2:]
    for body in sent:
        assert (body["runId"], body["stepId"], body["attempt"]) == ("run-1", step.id, 1)
        assert (body["startDate"], body["endDate"]) == ("2026-01-01", "2026-01-02")
        assert body["assetKey"] == "bronze/events"


def _ga4_post(path, scenario, sent, active, registered, previous, job_id, *, body, **kwargs):
    assert path == "/pipeline/connections/ga4/ga4"
    payload = json.loads(body)
    sent.append(payload)
    if payload["operation"] == "describe":
        assert not active
        return {
            "tableId": "events_20260101",
            "schema": [{"name": "event_date", "type": "DATE"}],
        }
    if payload["operation"] == "query/cancel":
        assert payload["jobId"] == previous
        return {"stopped": True, "jobId": previous}
    assert active and registered[-1] == job_id
    if scenario == "lost":
        raise TimeoutError("response lost")
    return {"complete": len(sent) > 2, "jobId": job_id}
