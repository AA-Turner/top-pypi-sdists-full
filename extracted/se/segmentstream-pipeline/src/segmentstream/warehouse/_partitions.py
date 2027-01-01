from collections.abc import Mapping, Sequence
from datetime import date
from typing import Any

import dagster as dg
import ibis.expr.types as ir

from segmentstream.warehouse._configuration import require_warehouse_identifier
from segmentstream.warehouse._errors import (
    WarehouseConfigurationError,
    WarehouseMaterializationError,
)

STORAGE_PARTITION_COLUMN = "segmentstream/storage_partition_by_date"

WAREHOUSE_DATE_PARTITION_COLUMN_METADATA_KEY = "segmentstream/warehouse_date_partition_column"


def warehouse_asset_metadata(*, partition_by_date: str) -> Mapping[str, str]:
    """Declare which DATE column physically partitions a daily Dagster asset."""

    return {
        WAREHOUSE_DATE_PARTITION_COLUMN_METADATA_KEY: require_warehouse_identifier(
            partition_by_date,
            description="date partition column",
        )
    }


def date_partition_column(metadata: Mapping[str, Any]) -> str | None:
    raw_value = metadata.get(WAREHOUSE_DATE_PARTITION_COLUMN_METADATA_KEY)
    value = getattr(raw_value, "value", raw_value)
    if value is None:
        return None
    if not isinstance(value, str):
        raise WarehouseConfigurationError(
            f"{WAREHOUSE_DATE_PARTITION_COLUMN_METADATA_KEY} must be a column name."
        )
    return require_warehouse_identifier(value, description="date partition column")


def require_date_partition_column(metadata: Mapping[str, Any]) -> str:
    column = date_partition_column(metadata)
    if column is None:
        raise WarehouseMaterializationError(
            "Daily warehouse assets must declare their physical DATE partition column "
            "with warehouse_asset_metadata(partition_by_date=...)."
        )
    return column


def normalize_partition_dates(dates: Sequence[date]) -> tuple[date, ...]:
    """Validate storage dates without choosing or widening Dagster's selection."""
    if any(type(value) is not date for value in dates):
        raise WarehouseMaterializationError("Partition dates must be datetime.date values.")
    return tuple(sorted(set(dates)))


def partition_dates_from_context(context: dg.InputContext | dg.OutputContext) -> tuple[date, ...]:
    partitions = context.asset_partitions_def
    if (
        not isinstance(partitions, dg.DailyPartitionsDefinition)
        or partitions.cron_schedule != "0 0 * * *"
    ):
        raise WarehouseMaterializationError(
            "Warehouse date partitions require Dagster daily partitions with midnight boundaries."
        )
    keys = context.asset_partition_keys
    try:
        dates = tuple(date.fromisoformat(key) for key in keys)
        if any(value.isoformat() != key for value, key in zip(dates, keys, strict=True)):
            raise ValueError("Noncanonical date key")
    except (TypeError, ValueError) as error:
        raise WarehouseMaterializationError("Partition keys must be YYYY-MM-DD dates.") from error
    return normalize_partition_dates(dates)


def filter_date_partitions(
    expression: ir.Table,
    *,
    column: str,
    partition_dates: Sequence[date],
) -> ir.Table:
    dates = normalize_partition_dates(partition_dates)
    if column not in expression.schema():
        raise WarehouseMaterializationError(
            f"Warehouse partition column {column!r} is missing from the Ibis expression."
        )
    data_type = expression.schema()[column]
    if not data_type.is_date():
        raise WarehouseMaterializationError(
            f"Warehouse partition column {column!r} must have Ibis DATE type; received {data_type}."
        )
    return expression.filter(expression[column].isin(dates))


__all__ = [
    "WAREHOUSE_DATE_PARTITION_COLUMN_METADATA_KEY",
    "date_partition_column",
    "partition_dates_from_context",
    "filter_date_partitions",
    "normalize_partition_dates",
    "require_date_partition_column",
    "warehouse_asset_metadata",
]
