import json
import sqlite3
from collections.abc import Iterator
from pathlib import Path

import dagster as dg
import ibis
import ibis.expr.types as ir
import pytest

import segmentstream as s
from segmentstream._ingestion._spool import spool_resource
from segmentstream.authoring._execution import compute_adapter
from segmentstream.warehouse._ingestion import IngestionResult

U = s.Partitioning.Unpartitioned


class Threshold(s.Config):
    minimum: int = 3


@pytest.mark.parametrize("failure", [None, "encoding", "source", "return", "cleanup"])
def test_row_stream_is_lazy_consumed_once_and_closed(tmp_path, failure):
    events = []

    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema={"id": "!int64"}, primary_key=("id",))
    def rows() -> Iterator[s.IngestionRow]:
        events.append("start")
        try:
            if failure == "source":
                raise RuntimeError("provider failed")
            yield {"id": "bad" if failure in {"encoding", "cleanup"} else 1}
            if failure == "return":
                return 2
        finally:
            events.append("closed")
            if failure == "cleanup":
                raise RuntimeError("cleanup failed")

    defs = s.definitions(assets=[rows])
    s.describe(defs)
    adapter = compute_adapter(rows)
    stream = adapter()
    assert events == []
    assert isinstance(stream, s.IngestionResource)
    if failure is None:
        package = spool_resource(stream, directory=tmp_path / "spool")
        assert package.row_count == 1
        assert json.loads(package.files[0].path.read_text()) == {"id": 1}
    else:
        expected = (
            "provider failed"
            if failure == "source"
            else "non-None return"
            if failure == "return"
            else "int64"
        )
        with pytest.raises((s.IngestionDataError, RuntimeError), match=expected):
            spool_resource(stream, directory=tmp_path / "spool")
    assert events == ["start", "closed"]
    with pytest.raises(s.IngestionDataError, match="more than once"):
        list(stream)
    new_stream = adapter()
    assert events == ["start", "closed"]
    new_stream.close()


@pytest.mark.parametrize("result", [None, 1, "rows", b"rows", {"id": 1}, s.Output([{"id": 1}])])
def test_invalid_ingestion_results_fail_before_storage(result):
    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema={"id": "int64"})
    def rows():
        return result

    with pytest.raises(s.IngestionDataError, match="ingestion must return"):
        compute_adapter(rows)()


def test_unannotated_rows_without_schema_fail_without_advancing():
    advanced = []

    def iterator():
        advanced.append(True)
        yield {"id": 1}

    @s.ingestion(tier=s.Tier.Bronze, partitioning=U)
    def rows():
        return iterator()

    with pytest.raises(s.IngestionDataError, match="explicit schema"):
        compute_adapter(rows)()
    assert advanced == []


@pytest.mark.parametrize(
    "yielded",
    [ibis.table({"id": "int64"}), s.Output({"id": 1}), dg.AssetMaterialization("unexpected")],
)
def test_dagster_events_and_tables_cannot_be_yielded_as_rows(tmp_path, yielded):
    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema={"id": "int64"})
    def rows():
        yield yielded

    with pytest.raises(s.IngestionDataError, match="must yield row mappings"):
        spool_resource(compute_adapter(rows)(), directory=tmp_path / "spool")


def test_ibis_ingestion_preserves_expression_and_output_metadata():
    # A logical source table remains lazy, including a provider-backed relation.
    table = ibis.table({"id": "int64"}, name="provider_table")

    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema={"id": "int64"})
    def source() -> s.Output[ir.Table]:
        return s.Output(table, metadata={"provider": "bigquery"})

    output = compute_adapter(source)()
    assert output.value is table
    assert output.metadata["provider"].value == "bigquery"
    assert not isinstance(output.value, s.IngestionResource)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"schema": {"id": "string"}},
        {"schema_evolution": s.SchemaEvolution.FREEZE},
        {"schema": {"id": "int64"}, "primary_key": ("id",)},
    ],
)
def test_unexpected_table_rejects_row_policies_and_schema_mismatch(kwargs):
    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, **kwargs)
    def source():
        return ibis.table({"id": "int64"})

    with pytest.raises(s.IngestionDataError):
        compute_adapter(source)()


def test_model_rejects_memory_sources_python_udfs_and_bad_output():
    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"id": "int64"})
    def memory() -> ir.Table:
        return ibis.memtable({"id": [1]})

    with pytest.raises(s.WarehouseMaterializationError, match="InMemoryTable"):
        compute_adapter(memory)()

    @ibis.udf.scalar.python
    def python_udf(value: int) -> int:
        return value + 1

    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"id": "int64", "value": "int64"})
    def udf() -> ir.Table:
        t = ibis.table({"id": "int64"})
        return t.mutate(value=python_udf(t.id))

    with pytest.raises(s.WarehouseMaterializationError, match="unsupported"):
        compute_adapter(udf)()

    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"id": "int64"})
    def scalar():
        return 12

    with pytest.raises(s.WarehouseMaterializationError, match="must return ir.Table"):
        compute_adapter(scalar)()


def test_model_accepts_sql_helpers_and_checks_output_date_column():
    daily = s.Partitioning.Daily(column="day", start_date="2026-01-01")

    def helper(t):
        return t.mutate(total=t.amount + 2)

    @s.model(
        tier=s.Tier.Gold,
        partitioning=daily,
        schema={"day": "date", "amount": "int64", "total": "int64"},
    )
    def report(orders: ir.Table) -> ir.Table:
        return helper(orders)

    good = ibis.table({"day": "date", "amount": "int64"}, name="orders")
    assert "SELECT" in ibis.to_sql(compute_adapter(report)(orders=good), dialect="bigquery")
    for schema in ({"amount": "int64"}, {"day": "timestamp", "amount": "int64"}):
        with pytest.raises(s.WarehouseMaterializationError, match="DATE partition column"):
            compute_adapter(report)(orders=ibis.table(schema))


class LocalExpressions:
    """Evaluate warehouse expressions locally; cloud loading is covered by adapter tests."""

    def __init__(self, directory: Path):
        self.connection = sqlite3.connect(":memory:")
        self.schemas = {}
        self.directory = directory
        self.counter = 0
        self.writes = []

    def table(self, _warehouse, *, name, namespace=None):
        name = f"{namespace}__{name}"
        return ibis.table(self.schemas[name], name=name)

    def replace(
        self, _warehouse, *, address, expression, partition_column=None, partition_dates=None
    ):
        name = f"{address.namespace}__{address.name}"
        self.schemas[name] = expression.schema()
        if isinstance(expression.op(), ibis.expr.operations.InMemoryTable):
            data = expression.op().data.to_frame()
            rows = [tuple(row) for row in data.itertuples(index=False, name=None)]
        else:
            rows = self.connection.execute(
                str(ibis.to_sql(expression, dialect="sqlite"))
            ).fetchall()
        self._write(name, rows, partition_column, partition_dates)
        return ibis.table(expression.schema(), name=name)

    def ingest(self, _warehouse, *, address, resource, partition_column=None, partition_dates=None):
        self.counter += 1
        package = spool_resource(
            resource, directory=self.directory / f"spool-{self.counter}", file_max_bytes=256
        )
        rows = [
            json.loads(line)
            for file in package.files
            for line in file.path.read_text().splitlines()
        ]
        name = f"{address.namespace}__{address.name}"
        self.schemas[name] = resource.schema
        self._write(
            name,
            [tuple(row[col] for col in resource.schema.names) for row in rows],
            partition_column,
            partition_dates,
        )
        return IngestionResult(
            row_count=package.row_count,
            byte_count=package.byte_count,
            file_count=len(package.files),
            schema_fingerprint=package.schema_fingerprint,
            load_job_ids=(),
        )

    def _write(self, name, rows, column, window):
        columns = ", ".join(f'"{col}"' for col in self.schemas[name].names)
        self.connection.execute(f'CREATE TABLE IF NOT EXISTS "{name}" ({columns})')
        if window is not None:
            self.connection.execute(
                f'DELETE FROM "{name}" WHERE "{column}" IN ({", ".join("?" for _ in window)})',
                tuple(day.isoformat() for day in window),
            )
        else:
            self.connection.execute(f'DELETE FROM "{name}"')
        placeholders = ", ".join("?" for _ in self.schemas[name].names)
        self.connection.executemany(f'INSERT INTO "{name}" VALUES ({placeholders})', rows)
        self.writes.append((name, window))

    def execute(self, _warehouse, expression):
        return self.connection.execute(str(ibis.to_sql(expression, dialect="sqlite"))).fetchone()[0]


@pytest.fixture
def local_warehouse(monkeypatch, tmp_path):
    local = LocalExpressions(tmp_path)
    for method, replacement in {
        "table": local.table,
        "replace_table": local.replace,
        "replace_date_partitions": local.replace,
        "ingest_resource": local.ingest,
        "execute": local.execute,
    }.items():

        def forward(self, *args, _replacement=replacement, **kwargs):
            return _replacement(self, *args, **kwargs)

        monkeypatch.setattr(s.WarehouseResource, method, forward)
    yield local
    local.connection.close()


def warehouse():
    return s.WarehouseResource(
        engine="bigquery", catalog="ss-test-workspace", default_namespace="bronze"
    )


@pytest.mark.parametrize(
    ("actual", "diagnostic"),
    [
        ({"id": "int64"}, "missing columns: amount"),
        ({"id": "int64", "amount": "float64", "extra": "string"}, "unexpected columns: extra"),
        ({"amount": "float64", "id": "int64"}, "column order"),
        ({"id": "int64", "amount": "int64"}, "expected float64, received int64"),
        ({"id": "!int64", "amount": "float64"}, "expected int64, received !int64"),
    ],
)
def test_schema_mismatch_preserves_existing_target(local_warehouse, actual, diagnostic):
    expected = {"id": "int64", "amount": "float64"}
    changed = False

    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema=expected)
    def orders() -> Iterator[s.IngestionRow]:
        yield {"id": 1, "amount": 25.0}

    @s.model(tier=s.Tier.Gold, partitioning=U, schema=expected)
    def report(orders: ir.Table) -> s.Output[ir.Table]:
        result = ibis.table(actual, name="bronze__orders") if changed else orders
        return s.Output(result, metadata={"business": "revenue"})

    defs = s.definitions(
        assets=[orders, report],
        warehouse=warehouse(),
        jobs=[s.job("load", assets=[orders, report]), s.job("refresh_report", assets=[report])],
        engine=s.Engine.Dagster,
    )
    job = defs.resolve_job_def("load")
    assert job.execute_in_process().success
    previous_writes = list(local_warehouse.writes)
    changed = True
    result = defs.resolve_job_def("refresh_report").execute_in_process(raise_on_error=False)
    assert not result.success
    error = result.failure_data_for_node("gold__report").error
    assert "gold/report" in error.to_string()
    assert diagnostic in error.to_string()
    assert local_warehouse.writes == previous_writes
    assert local_warehouse.connection.execute('SELECT * FROM "gold__report"').fetchall() == [
        (1, 25.0)
    ]


def test_native_execution_preserves_keyword_only_injection_metadata_and_retries(local_warehouse):
    attempts = []

    @s.ingestion(
        tier=s.Tier.Bronze,
        partitioning=U,
        schema={"id": "int64", "amount": "int64"},
        retry_policy=s.RetryPolicy(max_retries=1),
    )
    def orders(*, context: s.Context) -> Iterator[s.IngestionRow]:
        attempts.append(context.retry_number)
        if context.retry_number == 0:
            raise RuntimeError("transient provider error")
        yield {"id": 1, "amount": 2}
        yield {"id": 2, "amount": 5}

    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"id": "int64", "amount": "int64"})
    def report(*, orders: ir.Table, config: Threshold, context: s.Context) -> s.Output[ir.Table]:
        context.log.info("Construct SQL")
        return s.Output(
            orders.filter(orders.amount >= config.minimum), metadata={"minimum": config.minimum}
        )

    @s.asset_check(asset=report)
    def positive(
        report: ir.Table, warehouse: s.WarehouseResource, *, context: s.CheckContext
    ) -> s.CheckResult:
        context.log.info("Check selected rows")
        return s.CheckResult(passed=warehouse.execute(report.amount.min()) > 0)

    defs = s.definitions(
        assets=[orders, report],
        checks=[positive],
        warehouse=warehouse(),
        jobs=[
            s.job(
                "pipeline",
                assets=[report],
                include_upstream=True,
                config={"gold/report": Threshold(minimum=4)},
            )
        ],
        engine=s.Engine.Dagster,
    )
    result = defs.resolve_job_def("pipeline").execute_in_process()
    assert result.success
    assert attempts == [0, 1]
    assert local_warehouse.connection.execute('SELECT * FROM "gold__report"').fetchall() == [(2, 5)]
    assert result.get_asset_check_evaluations()[0].passed
    materializations = result.asset_materializations_for_node("gold__report")
    assert materializations[0].metadata["minimum"].value == 4


def test_checks_reject_batched_targets_without_changing_policy():
    daily = s.Partitioning.Daily(column="day", start_date="2026-01-01")

    @s.model(tier=s.Tier.Gold, partitioning=daily, schema={"day": "date"})
    def report() -> ir.Table:
        return ibis.table({"day": "date"})

    @s.asset_check(asset=report)
    def check(report: ir.Table) -> s.CheckResult:
        return s.CheckResult(passed=True)

    with pytest.raises(s.AuthoringError) as failure:
        s.definitions(assets=[report], checks=[check])
    assert failure.value.issues[0].code == "unsupported_check_scope"
    assert report.options.partitioning.backfill_policy is None


def test_starter_materializes_full_period_in_one_daily_batch(local_warehouse, monkeypatch):
    import runpy
    from unittest.mock import MagicMock

    from dagster._core.definitions.automation_tick_evaluation_context import (
        build_run_requests_with_backfill_policies,
    )
    from dagster._core.definitions.events import AssetKeyPartitionKey
    from dagster._core.storage.tags import (
        ASSET_PARTITION_RANGE_END_TAG,
        ASSET_PARTITION_RANGE_START_TAG,
    )

    root = Path(__file__).resolve().parents[3]
    monkeypatch.syspath_prepend(str(root / "templates/workspace-app/pipeline"))
    loaded = runpy.run_path(str(root / "templates/workspace-app/pipeline/definitions.py"))
    # Use the actual starter graph and IO manager; replace only warehouse service calls.
    original = loaded["defs"]
    defs = dg.Definitions(
        assets=original.assets,
        asset_checks=original.asset_checks,
        jobs=original.jobs,
        resources=s.warehouse_resources(warehouse=warehouse()),
    )
    graph = defs.resolve_asset_graph()
    dates = [f"2026-01-{day:02}" for day in range(1, 11)]
    requests = build_run_requests_with_backfill_policies(
        [
            AssetKeyPartitionKey(spec.key, day)
            for spec in defs.resolve_all_asset_specs()
            for day in (dates if spec.partitions_def else [None])
        ],
        graph,
        MagicMock(spec=dg.DagsterInstance),
    )
    daily_keys = {spec.key for spec in defs.resolve_all_asset_specs() if spec.partitions_def}
    daily_requests = [request for request in requests if set(request.asset_selection) & daily_keys]
    assert len(requests) == 2  # One unpartitioned dimension refresh and one full-period batch.
    assert len(daily_requests) == 1
    assert set(daily_requests[0].asset_selection) == daily_keys
    assert daily_requests[0].partition_key is None
    assert daily_requests[0].tags[ASSET_PARTITION_RANGE_START_TAG] == dates[0]
    assert daily_requests[0].tags[ASSET_PARTITION_RANGE_END_TAG] == dates[-1]
    job = defs.resolve_job_def("refresh")
    # This orders already-planned requests for the test; the managed native backfill daemon
    # independently coordinates dependency readiness in production.
    requests.sort(
        key=lambda request: (
            max(len(graph.get(key).parent_keys) for key in request.asset_selection),
            request.partition_key or request.tags.get(ASSET_PARTITION_RANGE_START_TAG, ""),
        )
    )
    evaluations = []
    model_batches = []
    for request in requests:
        subset = job.get_subset(
            asset_selection=set(request.asset_selection),
            asset_check_selection=set(request.asset_check_keys)
            if request.asset_check_keys is not None
            else None,
        )
        result = subset.execute_in_process(partition_key=request.partition_key, tags=request.tags)
        assert result.success
        for key in set(request.asset_selection) & daily_keys:
            assert {
                event.partition
                for event in result.asset_materializations_for_node(key.to_python_identifier())
            } == set(dates)
        evaluations.extend(result.get_asset_check_evaluations())
        if dg.AssetKey(["gold", "revenue_summary"]) in request.asset_selection:
            model_batches.append(
                (
                    request.tags[ASSET_PARTITION_RANGE_START_TAG],
                    request.tags[ASSET_PARTITION_RANGE_END_TAG],
                )
            )
    assert model_batches == [(dates[0], dates[-1])]
    assert evaluations == []
    totals = local_warehouse.connection.execute(
        "SELECT order_date, customer_count, total_revenue FROM gold__revenue_summary "
        "ORDER BY order_date"
    ).fetchall()
    assert totals == [(day, 2, 2050.0) for day in dates]
    segments = local_warehouse.connection.execute(
        "SELECT order_date, segment, revenue FROM gold__customer_revenue "
        "ORDER BY order_date, segment"
    ).fetchall()
    assert segments == [
        (day, segment, amount)
        for day in dates
        for segment, amount in (("enterprise", 1730.0), ("growth", 320.0))
    ]


@pytest.mark.parametrize("batched", [False, True])
def test_starter_summary_only_rerun_loads_stored_dates_and_preserves_other_dates(
    local_warehouse, monkeypatch, batched
):
    import runpy
    from datetime import date

    from dagster._core.storage.tags import (
        ASSET_PARTITION_RANGE_END_TAG,
        ASSET_PARTITION_RANGE_START_TAG,
    )

    root = Path(__file__).resolve().parents[3]
    monkeypatch.syspath_prepend(str(root / "templates/workspace-app/pipeline"))
    loaded = runpy.run_path(str(root / "templates/workspace-app/pipeline/definitions.py"))
    original = loaded["defs"]
    defs = dg.Definitions(
        assets=original.assets,
        jobs=original.jobs,
        resources=s.warehouse_resources(warehouse=warehouse()),
    )
    summary = loaded["revenue_summary"]
    upstream_name = "gold__customer_revenue"
    summary_name = "gold__revenue_summary"
    local_warehouse.schemas[upstream_name] = loaded["customer_revenue"].model_schema
    local_warehouse.schemas[summary_name] = summary.model_schema
    dates = [f"2026-01-{day:02}" for day in range(1, 6)]
    # Only warehouse tables exist: no upstream asset is executed in this test.
    # Day three has become empty and must remove its previous summary.
    upstream_rows = [
        (day, customer, customer, "growth", 1, revenue)
        for day in dates
        if day != "2026-01-03"
        for customer, revenue in (("a", 100.0), ("b", 250.0))
    ]
    local_warehouse._write(upstream_name, upstream_rows, None, None)
    local_warehouse._write(summary_name, [(day, 9, 999.0) for day in dates], None, None)
    local_warehouse.writes.clear()
    start, end = (dates[1], dates[3]) if batched else (dates[2], dates[2])
    job = defs.resolve_job_def("refresh").get_subset(asset_selection={summary.key})
    result = job.execute_in_process(
        **(
            {"tags": {ASSET_PARTITION_RANGE_START_TAG: start, ASSET_PARTITION_RANGE_END_TAG: end}}
            if batched
            else {"partition_key": start}
        )
    )

    assert result.success
    assert local_warehouse.writes == [
        (
            summary_name,
            tuple(date.fromisoformat(day) for day in dates if start <= day <= end),
        )
    ]
    assert (
        local_warehouse.connection.execute(
            "SELECT * FROM gold__customer_revenue ORDER BY order_date, customer_id"
        ).fetchall()
        == upstream_rows
    )
    assert local_warehouse.connection.execute(
        "SELECT * FROM gold__revenue_summary ORDER BY order_date"
    ).fetchall() == [
        (day, 2, 350.0) if start <= day <= end else (day, 9, 999.0)
        for day in dates
        if day != "2026-01-03"
    ]
    assert {
        event.partition
        for event in result.asset_materializations_for_node(summary.key.to_python_identifier())
    } == {day for day in dates if start <= day <= end}


def test_bigquery_ingestion_is_a_table_and_models_reject_cross_backend_sql_queries(monkeypatch):
    from ibis.backends.bigquery import Backend
    from ibis.expr import operations as ops

    def no_connection(*args, **kwargs):
        raise AssertionError("Compiling expressions must not connect")

    monkeypatch.setattr(Backend, "do_connect", no_connection)
    backend = Backend()
    table = ops.DatabaseTable(
        name="orders",
        schema=ibis.schema({"id": "int64"}),
        source=backend,
        namespace=ops.Namespace(catalog="source-project", database="exports"),
    ).to_expr()

    @s.ingestion(tier=s.Tier.Bronze, partitioning=U)
    def source() -> ir.Table:
        return table

    assert compute_adapter(source)() is table

    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"id": "int64"})
    def report() -> ir.Table:
        return table.filter(table.id > 0)

    assert "source-project" in ibis.to_sql(compute_adapter(report)(), dialect="bigquery")
    backend.name = "other_sql_backend"
    query = ops.SQLQueryResult(
        query="select 1 as id", schema=ibis.schema({"id": "int64"}), source=backend
    ).to_expr()

    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"id": "int64"})
    def transferred() -> ir.Table:
        return query

    with pytest.raises(s.WarehouseMaterializationError, match="SQLQueryResult"):
        compute_adapter(transferred)()


def test_empty_row_extraction_replaces_only_its_assigned_date(local_warehouse):
    from datetime import date

    from dagster._core.storage.tags import (
        ASSET_PARTITION_RANGE_END_TAG,
        ASSET_PARTITION_RANGE_START_TAG,
    )

    rows = [{"day": date(2026, 1, 1), "amount": 5}, {"day": date(2026, 1, 2), "amount": 7}]
    daily = s.Partitioning.Daily(column="day", start_date="2026-01-01")

    @s.ingestion(tier=s.Tier.Bronze, partitioning=daily, schema={"day": "date", "amount": "int64"})
    def orders(context: s.Context) -> Iterator[s.IngestionRow]:
        yield from (row for row in rows if row["day"].isoformat() in context.partition_keys)

    @s.model(tier=s.Tier.Gold, partitioning=daily, schema={"day": "date", "amount": "int64"})
    def totals(orders: ir.Table) -> ir.Table:
        return orders.group_by("day").aggregate(amount=orders.amount.sum())

    defs = s.definitions(
        assets=[orders, totals],
        warehouse=warehouse(),
        jobs=[s.job("load", assets=[orders, totals])],
        engine=s.Engine.Dagster,
    )
    job = defs.resolve_job_def("load")
    for day in ("2026-01-01", "2026-01-02"):
        assert job.execute_in_process(partition_key=day).success
    rows.clear()
    assert job.execute_in_process(partition_key="2026-01-02").success
    assert local_warehouse.connection.execute(
        "SELECT day, amount FROM gold__totals"
    ).fetchall() == [("2026-01-01", 5)]
    assert job.execute_in_process(
        tags={
            ASSET_PARTITION_RANGE_START_TAG: "2026-01-01",
            ASSET_PARTITION_RANGE_END_TAG: "2026-01-02",
        }
    ).success
    assert local_warehouse.connection.execute("SELECT * FROM gold__totals").fetchall() == []


def test_native_mapping_reads_scattered_dates_and_writes_only_the_output_date(local_warehouse):
    from datetime import date

    partitions = dg.DailyPartitionsDefinition(start_date="2026-01-01")
    upstream_key = dg.AssetKey(["bronze", "orders"])
    schema = ibis.schema({"day": "date", "amount": "int64"})
    local_warehouse.schemas["bronze__orders"] = schema
    local_warehouse.schemas["gold__totals"] = schema
    local_warehouse._write(
        "bronze__orders",
        [("2026-01-01", 10), ("2026-01-02", 20), ("2026-01-03", 30)],
        None,
        None,
    )
    local_warehouse._write("gold__totals", [("2026-01-02", 99)], None, None)
    local_warehouse.writes.clear()

    @dg.asset(
        key=["gold", "totals"],
        partitions_def=partitions,
        metadata=s.warehouse_asset_metadata(partition_by_date="day"),
        ins={
            "orders": dg.AssetIn(
                key=upstream_key,
                partition_mapping=dg.SpecificPartitionsPartitionMapping(
                    ["2026-01-01", "2026-01-03"]
                ),
            )
        },
    )
    def totals(orders):
        return (
            orders.aggregate(amount=orders.amount.sum())
            .mutate(day=ibis.literal(date(2026, 1, 4)))
            .select("day", "amount")
        )

    defs = dg.Definitions(
        assets=[
            dg.SourceAsset(
                upstream_key,
                partitions_def=partitions,
                metadata=s.warehouse_asset_metadata(partition_by_date="day"),
            ),
            totals,
        ],
        jobs=[dg.define_asset_job("summary", selection=[totals])],
        resources=s.warehouse_resources(warehouse=warehouse()),
    )
    assert defs.resolve_job_def("summary").execute_in_process(partition_key="2026-01-04").success
    assert local_warehouse.connection.execute(
        "SELECT * FROM gold__totals ORDER BY day"
    ).fetchall() == [("2026-01-02", 99), ("2026-01-04", 40)]
    assert local_warehouse.writes == [("gold__totals", (date(2026, 1, 4),))]


@pytest.mark.parametrize("selection", ["single", "range", "gaps"])
def test_model_reads_older_calendar_and_replaces_only_selected_dates(local_warehouse, selection):
    from datetime import date

    from dagster._core.storage.tags import (
        ASSET_PARTITION_RANGE_END_TAG,
        ASSET_PARTITION_RANGE_START_TAG,
    )

    orders = s.external_table(
        tier=s.Tier.Bronze,
        key="orders",
        partitioning=s.Partitioning.Daily(column="event_day", start_date="2020-01-01"),
    )

    @s.model(
        tier=s.Tier.Silver,
        partitioning=s.Partitioning.Daily(
            column="report_day",
            start_date="2026-01-01",
            backfill_policy=s.SingleRunBackfillPolicy(),
        ),
        schema={"report_day": "date", "amount": "int64"},
    )
    def totals(orders: ir.Table) -> ir.Table:
        return orders.group_by(report_day=orders.event_day).aggregate(amount=orders.amount.sum())

    local_warehouse.schemas["bronze__orders"] = ibis.schema(
        {"event_day": "date", "amount": "int64"}
    )
    local_warehouse.schemas["silver__totals"] = totals.model_schema
    days = [f"2026-01-{day:02}" for day in range(1, 6)]
    source_rows = [("2025-12-31", 999)] + [
        (day, index * 10) for index, day in enumerate(days, 1) if day != "2026-01-02"
    ]
    local_warehouse._write("bronze__orders", source_rows, None, None)
    local_warehouse._write("silver__totals", [(day, 99) for day in days], None, None)
    local_warehouse.writes.clear()
    defs = s.definitions(
        assets=[orders, totals],
        warehouse=warehouse(),
        jobs=[s.job("summary", assets=[totals], include_upstream=True)],
        engine=s.Engine.Dagster,
    )
    job = defs.resolve_job_def("summary")
    selected = {"2026-01-02"}
    if selection == "range":
        selected |= {"2026-01-03", "2026-01-04"}
        assert job.execute_in_process(
            tags={
                ASSET_PARTITION_RANGE_START_TAG: "2026-01-02",
                ASSET_PARTITION_RANGE_END_TAG: "2026-01-04",
            }
        ).success
    else:
        if selection == "gaps":
            selected.add("2026-01-04")
        for day in sorted(selected):
            assert job.execute_in_process(partition_key=day).success

    assert local_warehouse.connection.execute(
        "SELECT * FROM silver__totals ORDER BY report_day"
    ).fetchall() == [
        (day, index * 10 if day in selected else 99)
        for index, day in enumerate(days, 1)
        if day != "2026-01-02"
    ]
    expected_batches = (
        [tuple(sorted(selected))] if selection == "range" else [(day,) for day in sorted(selected)]
    )
    assert local_warehouse.writes == [
        ("silver__totals", tuple(date.fromisoformat(day) for day in batch))
        for batch in expected_batches
    ]
    assert (
        local_warehouse.connection.execute(
            "SELECT * FROM bronze__orders ORDER BY event_day"
        ).fetchall()
        == source_rows
    )


def test_failed_quality_check_records_failure_without_blocking_model(local_warehouse):
    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema={"amount": "int64"})
    def orders() -> Iterator[s.IngestionRow]:
        yield {"amount": -2}

    @s.asset_check(asset=orders)
    def positive(orders: ir.Table, warehouse: s.WarehouseResource) -> s.CheckResult:
        return s.CheckResult(passed=warehouse.execute(orders.amount.min()) > 0)

    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"amount": "int64"})
    def totals(orders: ir.Table) -> ir.Table:
        return orders.aggregate(amount=orders.amount.sum())

    defs = s.definitions(
        assets=[orders, totals],
        checks=[positive],
        warehouse=warehouse(),
        jobs=[s.job("report", assets=[totals], include_upstream=True)],
        engine=s.Engine.Dagster,
    )
    result = defs.resolve_job_def("report").execute_in_process()
    assert result.success
    assert not result.get_asset_check_evaluations()[0].passed
    assert local_warehouse.connection.execute("SELECT amount FROM gold__totals").fetchall() == [
        (-2,)
    ]


# ---- s.NonRetryableError on Dagster ---------------------------------------------------------


class ProviderRefused(RuntimeError):
    """A workspace's own exception, whose constructor takes more than a message."""

    def __init__(self, message: str, *, status: int) -> None:
        super().__init__(message)
        self.status = status


class TokenRejected(ProviderRefused, s.NonRetryableError):
    """The provider rejected the token; asking again cannot help."""


def _dagster_error(case: str) -> BaseException:
    if case == "final":
        return TokenRejected("the provider rejected the token", status=401)
    if case == "ordinary":
        return RuntimeError("the provider dropped the connection")
    try:  # "wrapping-final": an ordinary error raised from a final one stays retried
        raise s.NonRetryableError("the provider rejected the token")
    except s.NonRetryableError as error:
        try:
            raise RuntimeError("could not fetch the page") from error
        except RuntimeError as raised:
            return raised


def _dagster_project(where: str, case: str, calls: list[str]) -> dg.Definitions:
    """Every kind of step, the one named ``where`` raising: an ingestion's function before it
    returns rows, a row generator once the IO manager reads its rows, a model, a destination
    and a check. Assets declare two retries; a job's own policy covers the check."""
    policy = s.RetryPolicy(max_retries=2)

    def fail(name: str) -> None:
        calls.append(name)
        if name == where:
            raise _dagster_error(case)

    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema={"rate": "int64"}, retry_policy=policy)
    def rates() -> list[s.IngestionRow]:
        fail("body")
        return [{"rate": 2}]

    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema={"id": "int64"}, retry_policy=policy)
    def orders() -> Iterator[s.IngestionRow]:
        yield {"id": 1}
        fail("rows")
        yield {"id": 2}

    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"total": "int64"}, retry_policy=policy)
    def revenue(rates: ir.Table) -> ir.Table:
        fail("model")
        return rates.select(total=rates.rate * 10)

    @s.destination(connection="sheets", partitioning=U, retry_policy=policy)
    def export(rates: ir.Table) -> s.Delivery:
        fail("destination")
        return s.Delivery(sent=1, rejected=0)

    @s.asset_check(asset=rates, name="positive")
    def positive(rates: ir.Table) -> s.CheckResult:
        fail("check")
        return s.CheckResult(passed=True)

    project = s.definitions(
        assets=[rates, orders, revenue, export],
        checks=[positive],
        warehouse=warehouse(),
        engine=s.Engine.Dagster,
    )
    everything = dg.define_asset_job(
        "everything", selection=dg.AssetSelection.all(), op_retry_policy=policy
    )
    return dg.Definitions.merge(project, dg.Definitions(jobs=[everything]))


TABLES = {"body": "bronze__rates", "rows": "bronze__orders", "model": "gold__revenue"}


@pytest.mark.parametrize("where", ["body", "rows", "model", "destination", "check"])
@pytest.mark.parametrize("case", ["final", "ordinary", "wrapping-final"])
def test_dagster_fails_a_step_whose_code_raises_non_retryable_at_once(local_warehouse, where, case):
    """The SDK maps the author's s.NonRetryableError to Dagster's own failure without retries,
    where Dagster runs the author's code (the compute function, and the IO manager that reads a
    row ingestion's rows): one attempt, its error and traceback kept as the failure's cause.
    Every other exception, one raised from a final error included, is retried as before."""
    calls: list[str] = []
    result = (
        _dagster_project(where, case, calls)
        .resolve_job_def("everything")
        .execute_in_process(raise_on_error=False)
    )
    assert not result.success
    retries = [event for event in result.all_events if event.is_step_up_for_retry]
    failures = [event for event in result.all_events if event.is_step_failure]
    assert len(failures) == 1, [event.step_key for event in failures]
    error = failures[0].step_failure_data.error
    if case == "final":
        assert (calls.count(where), retries) == (1, []), "failed at once, without a retry"
        assert error.cls_name == "Failure"
        assert "TokenRejected: the provider rejected the token" in error.message
        assert error.cause is not None and error.cause.cls_name == "TokenRejected"
        assert "the provider rejected the token" in error.cause.to_string()
    else:
        assert (calls.count(where), len(retries)) == (3, 2), "the policy's two retries"
    assert TABLES.get(where) not in {name for name, _ in local_warehouse.writes}
