from collections.abc import Sequence
from datetime import date

import dagster as dg
import ibis
import pytest

from segmentstream import (
    WAREHOUSE_IO_MANAGER_KEY,
    IngestionResource,
    WarehouseResource,
    external_table_asset,
    warehouse_asset_metadata,
    warehouse_resources,
)
from segmentstream import resource as ingestion_resource
from segmentstream.warehouse import _resource
from segmentstream.warehouse._errors import WarehouseMaterializationError
from segmentstream.warehouse._ingestion import IngestionResult
from segmentstream.warehouse._io_manager import _WarehouseIOManager
from segmentstream.warehouse._relations import RelationAddress


class RecordingBackend:
    def __init__(self) -> None:
        self.namespaces: list[tuple[str, str, bool, str | None]] = []
        self.created: list[tuple[str, str, object, bool, object | None]] = []
        self.loaded: list[tuple[str, str]] = []
        self.client = MissingTableClient()

    def create_database(
        self,
        name: str,
        *,
        catalog: str,
        force: bool,
        location: str | None = None,
    ) -> None:
        self.namespaces.append((catalog, name, force, location))

    def create_table(
        self,
        name: str,
        *,
        obj: object,
        database: str,
        overwrite: bool,
        partition_by: object | None = None,
    ) -> ibis.expr.types.Table:
        self.created.append((database, name, obj, overwrite, partition_by))
        return ibis.table(obj.schema(), name=name)  # type: ignore[union-attr]

    def table(self, name: str, *, database: str) -> ibis.expr.types.Table:
        self.loaded.append((database, name))
        return ibis.table({"id": "int64", "event_date": "date"}, name=name)

    def disconnect(self) -> None:
        return None


class MissingTableError(Exception):
    code = 404


class MissingTableClient:
    def get_table(self, _name: str) -> None:
        raise MissingTableError


def resource(backend: RecordingBackend) -> WarehouseResource:
    warehouse = WarehouseResource(
        engine="bigquery",
        catalog="ss-dev-workspace",
        default_namespace="workspace_data",
        location="EU",
    )
    warehouse._backend = backend
    return warehouse


def test_io_manager_materializes_expression_and_adds_relation_metadata() -> None:
    backend = RecordingBackend()
    manager = _WarehouseIOManager(resource(backend))
    expression = ibis.table({"id": "int64", "amount": "float64"}, name="orders")
    context = dg.build_output_context(asset_key=["analytics", "normalized_orders"])

    manager.handle_output(context, expression)

    assert backend.namespaces == [("ss-dev-workspace", "analytics", True, "EU")]
    assert backend.created == [("analytics", "normalized_orders", expression, True, None)]
    metadata = context.get_logged_metadata()
    assert metadata["dagster/uri"] == dg.TextMetadataValue(
        "bigquery://ss-dev-workspace/analytics/normalized_orders"
    )
    assert metadata["dagster/table_name"] == dg.TextMetadataValue(
        "ss-dev-workspace.analytics.normalized_orders"
    )
    assert isinstance(metadata["dagster/column_schema"], dg.TableSchemaMetadataValue)
    assert metadata["segmentstream/materialization"] == dg.TextMetadataValue("replace")


def test_io_manager_spools_an_ingestion_resource_and_adds_load_metadata(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    backend = RecordingBackend()
    warehouse = resource(backend)
    calls: list[tuple[RelationAddress, IngestionResource, str | None, Sequence[date] | None]] = []

    def ingest_resource(
        _self: WarehouseResource,
        *,
        address: RelationAddress,
        resource: IngestionResource,
        partition_column: str | None = None,
        partition_dates: Sequence[date] | None = None,
    ) -> IngestionResult:
        calls.append((address, resource, partition_column, partition_dates))
        assert list(resource) == [{"id": 1, "payload": {"source": "api"}}]
        return IngestionResult(
            row_count=1,
            byte_count=42,
            file_count=1,
            schema_fingerprint="abc123",
            load_job_ids=("load-1", "replace-1"),
        )

    monkeypatch.setattr(WarehouseResource, "ingest_resource", ingest_resource)

    @ingestion_resource(
        name="api_events",
        schema={"id": "!int64", "payload": "json"},
        primary_key=("id",),
    )
    def api_events():
        yield {"id": 1, "payload": {"source": "api"}}

    manager = _WarehouseIOManager(warehouse)
    context = dg.build_output_context(asset_key=["bronze", "api_events"])
    stream = api_events()

    manager.handle_output(context, stream)

    assert calls == [
        (
            RelationAddress(
                catalog="ss-dev-workspace",
                namespace="bronze",
                name="api_events",
            ),
            stream,
            None,
            None,
        )
    ]
    metadata = context.get_logged_metadata()
    assert metadata["dagster/row_count"] == dg.IntMetadataValue(1)
    assert metadata["segmentstream/materialization"] == dg.TextMetadataValue("replace")
    assert metadata["segmentstream/resource"] == dg.TextMetadataValue("api_events")
    assert metadata["segmentstream/row_count"] == dg.IntMetadataValue(1)
    assert metadata["segmentstream/byte_count"] == dg.IntMetadataValue(42)
    assert metadata["segmentstream/schema_fingerprint"] == dg.TextMetadataValue("abc123")
    assert metadata["segmentstream/primary_key_validated"] == dg.BoolMetadataValue(True)


def test_io_manager_passes_the_assigned_partition_dates_to_ingestion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    warehouse = resource(RecordingBackend())
    calls: list[tuple[str | None, Sequence[date] | None]] = []

    def ingest_resource(
        _self: WarehouseResource,
        *,
        address: RelationAddress,
        resource: IngestionResource,
        partition_column: str | None = None,
        partition_dates: Sequence[date] | None = None,
    ) -> IngestionResult:
        del address, resource
        calls.append((partition_column, partition_dates))
        return IngestionResult(
            row_count=0,
            byte_count=0,
            file_count=0,
            schema_fingerprint="empty",
            load_job_ids=("partition-1",),
        )

    monkeypatch.setattr(WarehouseResource, "ingest_resource", ingest_resource)

    @ingestion_resource(schema={"id": "!int64", "event_date": "!date"})
    def daily_events():
        return iter(())

    context = dg.build_output_context(
        asset_key=["bronze", "daily_events"],
        definition_metadata=warehouse_asset_metadata(partition_by_date="event_date"),
        asset_partitions_def=dg.DailyPartitionsDefinition(start_date="2026-01-01"),
        asset_partition_key_range=dg.PartitionKeyRange("2026-08-01", "2026-08-03"),
    )

    _WarehouseIOManager(warehouse).handle_output(context, daily_events())

    assert calls == [
        (
            "event_date",
            (
                date(2026, 8, 1),
                date(2026, 8, 2),
                date(2026, 8, 3),
            ),
        )
    ]
    metadata = context.get_logged_metadata()
    assert metadata["segmentstream/materialization"] == dg.TextMetadataValue(
        "replace_date_partitions"
    )
    assert metadata["segmentstream/partition_dates"] == dg.JsonMetadataValue(
        ["2026-08-01", "2026-08-02", "2026-08-03"]
    )


def test_io_manager_loads_upstream_asset_as_an_ibis_relation() -> None:
    backend = RecordingBackend()
    manager = _WarehouseIOManager(resource(backend))
    context = dg.build_input_context(asset_key=["raw", "orders"])

    table = manager.load_input(context)

    assert isinstance(table, ibis.expr.types.Table)
    assert backend.loaded == [("raw", "orders")]


@pytest.mark.parametrize("upstream_ran", [False, True])
def test_downstream_loads_persisted_table_not_upstream_expression(upstream_ran: bool) -> None:
    backend = RecordingBackend()
    manager = _WarehouseIOManager(resource(backend))
    source = ibis.table({"id": "int64", "event_date": "date"}, name="source")
    expression = source.filter(source.id > 10)
    output = dg.build_output_context(asset_key=["silver", "selected"])
    if upstream_ran:
        manager.handle_output(output, expression)
    context = dg.build_input_context(asset_key=["silver", "selected"], upstream_output=output)

    loaded = manager.load_input(context)

    assert backend.loaded == [("silver", "selected")]
    assert loaded.equals(ibis.table(source.schema(), name="selected"))
    assert not loaded.equals(expression)


def test_io_manager_materializes_only_the_requested_daily_partition_dates() -> None:
    backend = RecordingBackend()
    manager = _WarehouseIOManager(resource(backend))
    partitions = dg.DailyPartitionsDefinition(start_date="2026-01-01")
    expression = ibis.table(
        {"id": "int64", "event_date": "date"},
        name="orders",
    )
    context = dg.build_output_context(
        asset_key=["analytics", "daily_orders"],
        definition_metadata=warehouse_asset_metadata(partition_by_date="event_date"),
        asset_partitions_def=partitions,
        asset_partition_key_range=dg.PartitionKeyRange("2026-08-01", "2026-08-03"),
    )

    manager.handle_output(context, expression)

    assert len(backend.created) == 1
    namespace, name, filtered, overwrite, partition_by = backend.created[0]
    assert (namespace, name, overwrite, partition_by) == (
        "analytics",
        "daily_orders",
        False,
        ["event_date"],
    )
    sql = ibis.to_sql(filtered, dialect="bigquery")
    assert "DATE(2026, 8, 1)" in sql
    assert "DATE(2026, 8, 3)" in sql
    metadata = context.get_logged_metadata()
    assert metadata["segmentstream/materialization"] == dg.TextMetadataValue(
        "replace_date_partitions"
    )
    assert metadata["segmentstream/partition_column"] == dg.TextMetadataValue("event_date")


def test_io_manager_filters_partitioned_inputs_to_the_mapped_daily_range() -> None:
    backend = RecordingBackend()
    manager = _WarehouseIOManager(resource(backend))
    context = dg.build_input_context(
        asset_key=["raw", "orders"],
        definition_metadata=warehouse_asset_metadata(partition_by_date="event_date"),
        asset_partitions_def=dg.DailyPartitionsDefinition(start_date="2026-01-01"),
        asset_partition_key_range=dg.PartitionKeyRange("2026-08-10", "2026-08-12"),
    )

    table = manager.load_input(context)

    sql = ibis.to_sql(table, dialect="bigquery")
    assert "DATE(2026, 8, 10)" in sql
    assert "DATE(2026, 8, 12)" in sql
    assert backend.loaded == [("raw", "orders")]


def test_io_manager_rejects_partitioned_assets_without_storage_metadata() -> None:
    manager = _WarehouseIOManager(resource(RecordingBackend()))
    context = dg.build_output_context(
        asset_key=["analytics", "orders"],
        asset_partitions_def=dg.DailyPartitionsDefinition(start_date="2026-01-01"),
        partition_key="2026-08-10",
    )
    expression = ibis.memtable(
        [{"event_date": date(2026, 8, 10)}],
        schema={"event_date": "date"},
    )

    with pytest.raises(WarehouseMaterializationError, match="partition_by_date"):
        manager.handle_output(context, expression)


def test_resources_remain_loadable_without_runtime_environment() -> None:
    raw_orders = external_table_asset(key=["raw", "orders"])

    @dg.asset
    def normalized_orders() -> None:
        return None

    definitions = dg.Definitions(
        assets=[raw_orders, normalized_orders],
        resources=warehouse_resources(),
    )

    dg.Definitions.validate_loadable(definitions)


@pytest.mark.parametrize("default_io_manager", [False, True])
def test_python_outputs_can_use_the_default_or_an_explicit_manager(
    default_io_manager: bool,
) -> None:
    manager_key = "python_objects" if default_io_manager else "io_manager"

    @dg.asset(io_manager_key=manager_key)
    def count() -> int:
        return 2

    @dg.asset(io_manager_key=manager_key)
    def doubled(count: int) -> int:
        return count * 2

    resources = dict(warehouse_resources(default_io_manager=default_io_manager))
    if default_io_manager:
        resources[manager_key] = dg.mem_io_manager
    result = dg.materialize([count, doubled], resources=resources)

    assert result.success
    assert result.output_for_node("doubled") == 4


def test_external_table_asset_uses_the_warehouse_io_manager() -> None:
    asset = external_table_asset(
        key=["raw", "orders"],
        description="Existing order source",
    )

    assert asset.key == dg.AssetKey(["raw", "orders"])
    assert asset.description == "Existing order source"
    assert asset.metadata["dagster/io_manager_key"] == WAREHOUSE_IO_MANAGER_KEY


def test_external_daily_table_declares_logical_and_physical_partitions() -> None:
    partitions = dg.DailyPartitionsDefinition(start_date="2026-01-01")

    asset = external_table_asset(
        key=["raw", "orders"],
        partitions_def=partitions,
        partition_by_date="event_date",
    )

    assert asset.partitions_def is partitions
    assert asset.metadata["segmentstream/warehouse_date_partition_column"] == "event_date"


def test_resources_execute_a_dagster_asset_end_to_end(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    backend = RecordingBackend()
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda _configuration: backend)

    @dg.asset(
        key=["analytics", "normalized_orders"],
        io_manager_key=WAREHOUSE_IO_MANAGER_KEY,
    )
    def normalized_orders() -> ibis.expr.types.Table:
        return ibis.table({"id": "int64", "amount": "float64"}, name="source_orders")

    result = dg.materialize(
        [normalized_orders],
        resources=warehouse_resources(
            warehouse=WarehouseResource(
                engine="bigquery",
                catalog="ss-dev-workspace",
                default_namespace="workspace_data",
                location="EU",
            )
        ),
    )

    assert result.success
    assert backend.namespaces == [("ss-dev-workspace", "analytics", True, "EU")]
    assert [
        (namespace, name, overwrite)
        for namespace, name, _obj, overwrite, _partition_by in backend.created
    ] == [("analytics", "normalized_orders", True)]


def test_downstream_asset_receives_an_ingested_resource_as_an_ibis_table(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    backend = RecordingBackend()
    extracted_rows: list[dict[str, object]] = []
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda _configuration: backend)

    def ingest_resource(
        self: WarehouseResource,
        *,
        address: RelationAddress,
        resource: IngestionResource,
        partition_column: str | None = None,
        partition_dates: Sequence[date] | None = None,
    ) -> IngestionResult:
        assert partition_column is None
        assert partition_dates is None
        self.ensure_namespace(address.namespace)
        extracted_rows.extend(resource)
        return IngestionResult(
            row_count=len(extracted_rows),
            byte_count=17,
            file_count=1,
            schema_fingerprint="resource-schema",
            load_job_ids=("replace-1",),
        )

    monkeypatch.setattr(WarehouseResource, "ingest_resource", ingest_resource)

    @ingestion_resource(schema={"id": "!int64", "event_date": "!date"})
    def api_events():
        yield {"id": 1, "event_date": date(2026, 8, 10)}

    @dg.asset(
        key=["bronze", "api_events"],
    )
    def raw_api_events() -> IngestionResource:
        return api_events()

    @dg.asset(
        key=["silver", "api_events"],
        ins={"source": dg.AssetIn(key=["bronze", "api_events"])},
    )
    def normalized_api_events(source: ibis.expr.types.Table) -> ibis.expr.types.Table:
        return source

    result = dg.materialize(
        [raw_api_events, normalized_api_events],
        resources=warehouse_resources(
            warehouse=WarehouseResource(
                engine="bigquery",
                catalog="ss-dev-workspace",
                default_namespace="workspace_data",
                location="EU",
            )
        ),
    )

    assert result.success
    assert extracted_rows == [{"id": 1, "event_date": date(2026, 8, 10)}]
    assert backend.loaded == [("bronze", "api_events")]
    assert [
        (namespace, name) for namespace, name, _obj, _overwrite, _partition_by in backend.created
    ] == [("silver", "api_events")]


def test_resources_execute_daily_assets_end_to_end(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    backend = RecordingBackend()
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda _configuration: backend)
    partitions = dg.DailyPartitionsDefinition(start_date="2026-01-01")
    metadata = warehouse_asset_metadata(partition_by_date="event_date")

    @dg.asset(
        key=["bronze", "daily_orders"],
        partitions_def=partitions,
        metadata=metadata,
    )
    def daily_orders(context: dg.AssetExecutionContext) -> ibis.expr.types.Table:
        return ibis.memtable(
            [{"id": 1, "event_date": date.fromisoformat(context.partition_key)}],
            schema={"id": "int64", "event_date": "date"},
        )

    @dg.asset(
        key=["silver", "daily_orders"],
        ins={"source": dg.AssetIn(key=["bronze", "daily_orders"])},
        partitions_def=partitions,
        metadata=metadata,
    )
    def normalized_orders(source: ibis.expr.types.Table) -> ibis.expr.types.Table:
        return source

    result = dg.materialize(
        [daily_orders, normalized_orders],
        partition_key="2026-08-10",
        resources=warehouse_resources(
            warehouse=WarehouseResource(
                engine="bigquery",
                catalog="ss-dev-workspace",
                default_namespace="workspace_data",
                location="EU",
            )
        ),
    )

    assert result.success
    assert [
        (namespace, name, partition_by)
        for namespace, name, _obj, _overwrite, partition_by in backend.created
    ] == [
        ("bronze", "daily_orders", ["event_date"]),
        ("silver", "daily_orders", ["event_date"]),
    ]


@pytest.mark.parametrize("keys", [["2026-03-07", "2026-03-09"], []])
def test_io_manager_preserves_scattered_and_empty_selections_across_dst(keys):
    partitions = dg.DailyPartitionsDefinition(start_date="2026-01-01", timezone="America/New_York")
    subset = partitions.subset_with_partition_keys(keys)
    metadata = warehouse_asset_metadata(partition_by_date="event_date")
    backend = RecordingBackend()
    manager = _WarehouseIOManager(resource(backend))
    with dg.InputContext(
        asset_key=dg.AssetKey(["raw", "orders"]),
        definition_metadata=metadata,
        asset_partitions_def=partitions,
        asset_partitions_subset=subset,
    ) as context:
        table = manager.load_input(context)
    sql = ibis.to_sql(table, dialect="bigquery")
    assert "DATE(2026, 3, 8)" not in sql
    if keys:
        assert "DATE(2026, 3, 7)" in sql and "DATE(2026, 3, 9)" in sql
    else:
        assert "FALSE" in sql.upper()

    with dg.OutputContext(
        asset_key=dg.AssetKey(["gold", "orders"]),
        definition_metadata=metadata,
        asset_partitions_def=partitions,
        asset_partitions_subset=subset,
    ) as context:
        manager.handle_output(context, table)
    if keys:
        assert len(backend.created) == 1
        output_sql = ibis.to_sql(backend.created[0][2], dialect="bigquery")
        assert "DATE(2026, 3, 8)" not in output_sql
    else:
        assert backend.created == []
        assert backend.namespaces == []


def test_empty_ingestion_selection_does_not_extract_or_write():
    backend = RecordingBackend()
    partitions = dg.DailyPartitionsDefinition(start_date="2026-01-01")

    @ingestion_resource(schema={"event_date": "date"})
    def events():
        raise AssertionError("Empty selections must not extract data")
        yield

    with dg.OutputContext(
        asset_key=dg.AssetKey(["bronze", "events"]),
        definition_metadata=warehouse_asset_metadata(partition_by_date="event_date"),
        asset_partitions_def=partitions,
        asset_partitions_subset=partitions.empty_subset(),
    ) as context:
        _WarehouseIOManager(resource(backend)).handle_output(context, events())
        assert context.get_logged_metadata()[
            "segmentstream/partition_dates"
        ] == dg.JsonMetadataValue([])
    assert backend.namespaces == []
    assert backend.created == []


def test_full_history_input_bypasses_calendar_filters():
    backend = RecordingBackend()
    manager = _WarehouseIOManager(resource(backend))
    context = dg.build_input_context(
        asset_key=["silver", "events"],
        definition_metadata={"segmentstream/input_scope": "all"},
        asset_partitions_def=dg.DailyPartitionsDefinition(start_date="2026-01-01"),
        asset_partition_key_range=dg.PartitionKeyRange("2026-01-01", "2026-01-02"),
    )
    table = manager.load_input(context)
    assert backend.loaded == [("silver", "events")]
    assert "WHERE" not in ibis.to_sql(table, dialect="bigquery")
