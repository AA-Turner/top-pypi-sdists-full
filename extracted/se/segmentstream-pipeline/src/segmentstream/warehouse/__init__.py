"""Warehouse-backed Dagster assets implemented with Ibis."""

from segmentstream.warehouse._configuration import WarehouseRuntimeConfiguration
from segmentstream.warehouse._errors import (
    WarehouseConfigurationError,
    WarehouseConnectionError,
    WarehouseMaterializationError,
)
from segmentstream.warehouse._io_manager import (
    WAREHOUSE_IO_MANAGER_KEY,
    WAREHOUSE_RESOURCE_KEY,
    external_table_asset,
    warehouse_io_manager,
    warehouse_resources,
)
from segmentstream.warehouse._partitions import (
    WAREHOUSE_DATE_PARTITION_COLUMN_METADATA_KEY,
    warehouse_asset_metadata,
)
from segmentstream.warehouse._relations import RelationAddress, relation_from_asset_key
from segmentstream.warehouse._resource import WarehouseResource

__all__ = [
    "WAREHOUSE_IO_MANAGER_KEY",
    "WAREHOUSE_DATE_PARTITION_COLUMN_METADATA_KEY",
    "WAREHOUSE_RESOURCE_KEY",
    "RelationAddress",
    "WarehouseConfigurationError",
    "WarehouseConnectionError",
    "WarehouseMaterializationError",
    "WarehouseResource",
    "WarehouseRuntimeConfiguration",
    "external_table_asset",
    "relation_from_asset_key",
    "warehouse_io_manager",
    "warehouse_asset_metadata",
    "warehouse_resources",
]
