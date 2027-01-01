"""Full-refresh storage layout must not change execution partitions or filter source rows."""

import dagster as dg
import ibis
import ibis.expr.types as ir
import pytest
from test_io_manager import RecordingBackend, resource

import segmentstream as s
from segmentstream.warehouse._io_manager import _WarehouseIOManager


def test_global_model_uses_physical_partitions_without_execution_partitions():
    """Keep one global node after daily inputs while exposing its independent storage layout."""
    source = s.external_table(
        key="sessions",
        tier=s.Tier.Silver,
        partitioning=s.Partitioning.Daily(column="date", start_date="2026-01-01"),
    )

    @s.model(
        tier=s.Tier.Silver,
        partitioning=s.Partitioning.Unpartitioned,
        storage=s.TableStorage(partition_by_date="date"),
        schema={"date": "date", "id": "string"},
        inputs={"sessions": s.AllPartitions(source)},
    )
    def allocations(sessions: ir.Table) -> ir.Table:
        """Replace a global attribution snapshot with a native date-partitioned table."""
        return sessions

    defs = s.definitions(
        assets=[source, allocations], jobs=[s.job("refresh", assets=[allocations])]
    )
    output = defs.resolve_assets_def(dg.AssetKey(["silver", "allocations"]))
    assert output.partitions_def is None
    item = next(item for item in s.describe(defs)["assets"] if item["key"] == "silver/allocations")
    assert item["partitioning"] == {"type": "unpartitioned"}
    assert item["storage"] == {"partitionByDate": "date", "writeMode": "replace"}
    backend = RecordingBackend()
    expression = ibis.table({"date": "date", "id": "string"}, name="all_history")
    with dg.build_output_context(
        asset_key=output.key, definition_metadata=output.metadata_by_key[output.key]
    ) as context:
        _WarehouseIOManager(resource(backend)).handle_output(context, expression)
    assert backend.created == [("silver", "allocations", expression, True, ["date"])]


@pytest.mark.parametrize("schema", [{"other": "date"}, {"date": "timestamp"}])
def test_storage_requires_declared_date_column(schema):
    """Reject unsupported physical layouts before the first warehouse write."""
    with pytest.raises(s.AuthoringError, match="declared DATE"):
        s.model(
            key="invalid_storage",
            tier=s.Tier.Silver,
            partitioning=s.Partitioning.Unpartitioned,
            storage=s.TableStorage(partition_by_date="date"),
            schema=schema,
        )(lambda: ibis.table(schema, name="source"))


def test_storage_cannot_silently_change_daily_replacement_scope():
    """Require daily models to keep their selected-date replacement contract."""
    with pytest.raises(s.AuthoringError, match="unpartitioned execution"):
        s.model(
            key="invalid_storage",
            tier=s.Tier.Silver,
            partitioning=s.Partitioning.Daily(column="date", start_date="2026-01-01"),
            storage=s.TableStorage(partition_by_date="date"),
            schema={"date": "date"},
        )(lambda: ibis.table({"date": "date"}, name="source"))


def test_physical_snapshot_replacement_keeps_empty_output_and_removes_previous_rows():
    """An empty recalculation must still replace the entire table, not skip the write."""
    backend = RecordingBackend()
    warehouse = resource(backend)
    empty = ibis.table({"date": "date", "id": "string"}, name="history").filter(False)
    warehouse.replace_table(
        address=warehouse.address(name="allocations"),
        expression=empty,
        partition_column="date",
    )
    assert backend.created[0][2:] == (empty, True, ["date"])


def test_bigquery_full_refresh_emits_one_partitioned_create_or_replace(monkeypatch):
    """Verify BigQuery replaces the whole snapshot without a preceding DROP or date filter."""
    from ibis.backends.bigquery import Backend

    backend = Backend()
    statements = []
    monkeypatch.setattr(
        backend, "_parse_project_and_dataset", lambda database: ("ss-dev-workspace", database)
    )
    monkeypatch.setattr(backend, "_run_pre_execute_hooks", lambda expression: None)
    monkeypatch.setattr(backend, "raw_sql", lambda sql: statements.append(sql))
    expression = ibis.table({"session_date": "date", "id": "string"}, name="retained_history")
    monkeypatch.setattr(
        backend, "table", lambda name, **kwargs: ibis.table(expression.schema(), name=name)
    )
    warehouse = s.WarehouseResource(
        engine="bigquery", catalog="ss-dev-workspace", default_namespace="silver"
    )
    warehouse._backend = backend
    warehouse._ensured_namespaces.add("silver")
    warehouse.replace_table(
        address=warehouse.address(name="allocations"),
        expression=expression,
        partition_column="session_date",
    )
    assert len(statements) == 1
    assert statements[0].startswith("CREATE OR REPLACE TABLE")
    assert (
        "PARTITION BY session_date" in statements[0]
        or "PARTITION BY (session_date)" in statements[0]
    )
    assert "WHERE" not in statements[0]
