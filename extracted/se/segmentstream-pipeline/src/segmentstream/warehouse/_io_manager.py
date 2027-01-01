from collections.abc import Mapping, Sequence
from typing import Any

import dagster as dg
import ibis.expr.types as ir

from segmentstream._ingestion import IngestionResource
from segmentstream._retries import non_retryable_on_dagster
from segmentstream.warehouse._errors import WarehouseMaterializationError
from segmentstream.warehouse._partitions import (
    STORAGE_PARTITION_COLUMN,
    date_partition_column,
    partition_dates_from_context,
    require_date_partition_column,
    warehouse_asset_metadata,
)
from segmentstream.warehouse._relations import RelationAddress, relation_from_asset_key
from segmentstream.warehouse._resource import WarehouseResource

WAREHOUSE_RESOURCE_KEY = "warehouse"
WAREHOUSE_IO_MANAGER_KEY = "warehouse_io"


class _WarehouseIOManager(dg.IOManager):
    def __init__(self, warehouse: WarehouseResource) -> None:
        self._warehouse = warehouse

    def handle_output(self, context: dg.OutputContext, obj: Any) -> None:
        try:
            # A row ingestion's rows are read here, and so its code runs here too.
            with non_retryable_on_dagster():
                self._handle_output(context, obj)
        finally:
            if isinstance(obj, IngestionResource):
                obj.close()

    def _handle_output(self, context: dg.OutputContext, obj: Any) -> None:
        asset_key = _output_asset_key(context)
        configuration = self._warehouse.configuration
        address = relation_from_asset_key(
            asset_key,
            catalog=configuration.catalog,
            default_namespace=configuration.default_namespace,
        )
        from segmentstream.connections._ga4_bigquery import Ga4QueryResult

        if isinstance(obj, Ga4QueryResult):
            expected_dates = tuple(day.isoformat() for day in partition_dates_from_context(context))
            if obj.asset_key != asset_key.to_user_string() or obj.partition_dates != expected_dates:
                raise WarehouseMaterializationError("GA4 query result does not match this output.")
            context.add_output_metadata(
                {
                    "dagster/uri": address.uri(engine=configuration.engine),
                    "dagster/table_name": address.qualified_name,
                    "segmentstream/materialization": "ga4_query",
                    "segmentstream/query_job_ids": [str(job["jobId"]) for job in obj.jobs],
                    "segmentstream/partition_dates": list(obj.partition_dates),
                }
            )
            return
        if isinstance(obj, IngestionResource):
            self._handle_ingestion_output(
                context,
                resource=obj,
                address=address,
            )
            return
        if not isinstance(obj, ir.Table):
            raise WarehouseMaterializationError(
                f"Warehouse asset {asset_key.to_user_string()} must return an Ibis table "
                "expression or SegmentStream IngestionResource."
            )
        partition_column = date_partition_column(context.definition_metadata)
        if context.has_asset_partitions:
            partition_column = require_date_partition_column(context.definition_metadata)
            partition_dates = partition_dates_from_context(context)
            self._warehouse.replace_date_partitions(
                address=address,
                expression=obj,
                partition_column=partition_column,
                partition_dates=partition_dates,
            )
            materialization = "replace_date_partitions"
        else:
            if partition_column is not None:
                raise WarehouseMaterializationError(
                    "Unpartitioned Dagster assets cannot declare a warehouse date partition column."
                )
            raw_column = context.definition_metadata.get(STORAGE_PARTITION_COLUMN)
            partition_column = getattr(raw_column, "value", raw_column)
            self._warehouse.replace_table(
                address=address, expression=obj, partition_column=partition_column
            )
            materialization = "replace"
        context.add_output_metadata(
            {
                "dagster/uri": address.uri(engine=configuration.engine),
                "dagster/table_name": address.qualified_name,
                "dagster/column_schema": dg.TableSchema(
                    columns=[
                        dg.TableColumn(name=name, type=str(data_type))
                        for name, data_type in obj.schema().items()
                    ]
                ),
                "segmentstream/materialization": materialization,
                **(
                    {"segmentstream/partition_column": partition_column}
                    if partition_column is not None
                    else {}
                ),
            }
        )

    def _handle_ingestion_output(
        self,
        context: dg.OutputContext,
        *,
        resource: IngestionResource,
        address: RelationAddress,
    ) -> None:
        if resource.retain_history:
            from segmentstream._ingestion._snapshot import observe

            resource = observe(
                resource, run_id=context.run_id, asset_key=context.asset_key.to_user_string()
            )
        partition_column = date_partition_column(context.definition_metadata)
        partition_dates = None
        materialization = "replace"
        if context.has_asset_partitions:
            partition_column = require_date_partition_column(context.definition_metadata)
            partition_dates = partition_dates_from_context(context)
            materialization = "replace_date_partitions"
        elif partition_column is not None:
            raise WarehouseMaterializationError(
                "Unpartitioned Dagster assets cannot declare a warehouse date partition column."
            )
        result = self._warehouse.ingest_resource(
            address=address,
            resource=resource,
            partition_column=partition_column,
            partition_dates=partition_dates,
        )
        if resource.replacement_scopes:
            materialization = "replace_scopes"
        if resource.snapshot is not None:
            materialization = "snapshot_history"
        configuration = self._warehouse.configuration
        context.add_output_metadata(
            {
                "dagster/uri": address.uri(engine=configuration.engine),
                "dagster/table_name": address.qualified_name,
                "dagster/row_count": result.row_count,
                "dagster/column_schema": dg.TableSchema(
                    columns=[
                        dg.TableColumn(name=name, type=str(data_type))
                        for name, data_type in resource.schema.items()
                    ]
                ),
                "segmentstream/materialization": materialization,
                "segmentstream/resource": resource.name,
                "segmentstream/row_count": result.row_count,
                "segmentstream/byte_count": result.byte_count,
                "segmentstream/file_count": result.file_count,
                "segmentstream/schema_fingerprint": result.schema_fingerprint,
                "segmentstream/schema_evolution": resource.schema_evolution.value,
                "segmentstream/primary_key_validated": bool(resource.primary_key),
                "segmentstream/load_job_ids": list(result.load_job_ids),
                **(
                    {"segmentstream/partition_column": partition_column}
                    if partition_column is not None
                    else {}
                ),
                **(
                    {
                        "segmentstream/partition_dates": [
                            day.isoformat() for day in partition_dates
                        ],
                    }
                    if partition_dates is not None
                    else {}
                ),
            }
        )

    def load_input(self, context: dg.InputContext) -> ir.Table:
        asset_key = _input_asset_key(context)
        configuration = self._warehouse.configuration
        address = relation_from_asset_key(
            asset_key,
            catalog=configuration.catalog,
            default_namespace=configuration.default_namespace,
        )
        warehouse = self._warehouse
        if context.definition_metadata.get("segmentstream/input_scope") == "all":
            return warehouse.table(name=address.name, namespace=address.namespace)
        if context.has_asset_partitions:
            metadata = (
                context.upstream_output.definition_metadata
                if context.upstream_output is not None
                else context.definition_metadata
            )
            return warehouse.table_date_partitions(
                name=address.name,
                namespace=address.namespace,
                partition_column=require_date_partition_column(metadata),
                partition_dates=partition_dates_from_context(context),
            )
        return warehouse.table(name=address.name, namespace=address.namespace)

    def close(self) -> None:
        pass


def warehouse_io_manager() -> dg.IOManagerDefinition:
    @dg.io_manager(required_resource_keys={WAREHOUSE_RESOURCE_KEY})
    def create(init_context: dg.InitResourceContext) -> Any:
        warehouse = getattr(init_context.resources, WAREHOUSE_RESOURCE_KEY)
        if not isinstance(warehouse, WarehouseResource):
            raise WarehouseMaterializationError(
                "The warehouse_io manager requires a SegmentStream WarehouseResource."
            )
        manager = _WarehouseIOManager(warehouse)
        try:
            yield manager
        finally:
            manager.close()

    return create


def warehouse_resources(
    *,
    warehouse: WarehouseResource | None = None,
    default_io_manager: bool = True,
) -> Mapping[str, object]:
    """Register warehouse storage for asset outputs and downstream inputs.

    By default, assets use this manager without an ``io_manager_key``. The
    explicit ``warehouse_io`` key remains available in either mode. Set
    ``default_io_manager=False`` to leave Dagster's default manager unchanged,
    or register a separate manager for assets that return ordinary Python values.
    """
    manager = warehouse_io_manager()
    resources: dict[str, object] = {
        WAREHOUSE_RESOURCE_KEY: warehouse or WarehouseResource(),
        WAREHOUSE_IO_MANAGER_KEY: manager,
    }
    if default_io_manager:
        resources["io_manager"] = manager
    return resources


def external_table_asset(
    *,
    key: dg.AssetKey | str | Sequence[str],
    description: str | None = None,
    group_name: str | None = None,
    io_manager_key: str = WAREHOUSE_IO_MANAGER_KEY,
    partitions_def: dg.PartitionsDefinition | None = None,
    partition_by_date: str | None = None,
) -> dg.AssetSpec:
    if (partitions_def is None) != (partition_by_date is None):
        raise WarehouseMaterializationError(
            "External daily tables require both partitions_def and partition_by_date."
        )
    return dg.AssetSpec(
        key=key,
        description=description,
        group_name=group_name,
        partitions_def=partitions_def,
        metadata=(
            warehouse_asset_metadata(partition_by_date=partition_by_date)
            if partition_by_date is not None
            else None
        ),
    ).with_io_manager_key(io_manager_key)


def _output_asset_key(context: dg.OutputContext) -> dg.AssetKey:
    if not context.has_asset_key:
        raise WarehouseMaterializationError(
            "The warehouse IO manager can only materialize Dagster assets."
        )
    return context.asset_key


def _input_asset_key(context: dg.InputContext) -> dg.AssetKey:
    if not context.has_asset_key:
        raise WarehouseMaterializationError(
            "The warehouse IO manager can only load Dagster asset inputs."
        )
    return context.asset_key


__all__ = [
    "WAREHOUSE_IO_MANAGER_KEY",
    "WAREHOUSE_RESOURCE_KEY",
    "external_table_asset",
    "warehouse_io_manager",
    "warehouse_resources",
]
