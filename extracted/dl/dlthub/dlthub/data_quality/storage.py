from __future__ import annotations

import datetime
from typing import Any, Dict, List, Optional, Sequence, Tuple

import dlt
from dlt.common.data_types import TDataType
from dlt.common.normalizers.naming import NamingConvention
from dlt.common.schema.utils import (
    dlt_id_column,
    dlt_load_id_column,
    new_table,
    normalize_table_identifiers,
)
from dlt.common.schema.typing import (
    TColumnSchema,
    TTableSchema,
    TTableReferenceInline,
    C_DLT_LOAD_ID,
    LOADS_TABLE_NAME,
    C_DLT_LOADS_TABLE_LOAD_ID,
)
from dlt.common.typing import VARIANT_FIELD_FORMAT

from dlthub.data_quality.typing import TMetricsResult


DLT_DATA_QUALITY_PIPELINE_NAME_TEMPLATE = "_dlt_dq_{dataset_name}"
TABLE_QUALITY_RESOURCE_NAME_TEMPLATE = "_dlt_dq_{schema_name}__{table_name}"
DLT_CHECKS_TABLE_NAME = "_dlt_checks"
DLT_DATA_QUALITY_SCHEMA_NAME = "_dlt_data_quality"
QUALIFIED_CHECK_NAME_COL = "check_qualified_name"

TABLE_NAME_COL = "table_name"
COLUMN_NAME_COL = "column_name"
ROW_COUNT_COL = "row_count"
CHECK_COUNT_COL = "check_count"
CHECK_SUCCESS_COUNT_COL = "success_count"
CHECK_SUCCESS_RATE_COL = "success_rate"
CHECKED_LOAD_ID_COL = "checked_load_id"
SCHEMA_NAME_COL = "schema_name"
CHECK_ID_COL = "check_id"
METRIC_ID_COL = "metric_id"
METRIC_IDS_COL = "metric_ids"
CHECK_OUTCOME_COL = "outcome"
CHECK_VALUE_COL = "check_value"
CHECK_THRESHOLD_COL = "threshold"
CHECK_DATA_TYPE_COL = "check_data_type"
CHECK_DESCRIPTION_COL = "check_description"
CHECK_SEVERITY_COL = "severity"
CREATED_AT_COL = "created_at"

DLT_METRICS_TABLE_NAME = "_dlt_dq_metrics"
DLT_DATASET_METRICS_RESOURCE_NAME = "_dlt_dataset_metrics"
METRIC_LEVEL_COL = "level"
METRIC_NAME_COL = "metric_name"
METRIC_VALUE_COL = "metric_value"
METRIC_DESCRIPTION_COL = "metric_description"
METRIC_DATA_TYPE_COL = "metric_data_type"
METRIC_VALUE_COL_BASE_DATA_TYPE: TDataType = "bigint"
METRIC_VALUE_DATA_TYPES: Tuple[TDataType, ...] = (
    METRIC_VALUE_COL_BASE_DATA_TYPE,
    "double",
    "decimal",
    "text",
    "bool",
    "timestamp",
    "date",
)
"""Types of metric values stored in a value column of their type, all destinations load them"""
METRIC_TEXT_VALUE_DATA_TYPES: Tuple[TDataType, ...] = ("json", "wei")
"""Types of metric values stored as text. Values of other types are not stored."""


def checked_load_id_column() -> TColumnSchema:
    return {
        "name": CHECKED_LOAD_ID_COL,
        "data_type": "text",
        "description": (
            "Written by older versions only: latest completed load of the schema of the checked"
            " table when the run started."
        ),
        "nullable": True,
    }


def created_at_column() -> TColumnSchema:
    return {
        "name": CREATED_AT_COL,
        "data_type": "timestamp",
        "description": (
            "Creation time of the load package that stored the result. Null in results written"
            " by dlthub 0.33.0 and older."
        ),
        "nullable": True,
    }


def schema_name_column() -> TColumnSchema:
    return {
        "name": SCHEMA_NAME_COL,
        "data_type": "text",
        "description": "Schema of the checked dataset.",
        "nullable": True,
    }


def metric_id_column() -> TColumnSchema:
    return {
        "name": METRIC_ID_COL,
        "data_type": "text",
        "description": (
            "Identifies a metric across runs. A metric value is identified by `metric_id` and"
            " `_dlt_load_id`."
        ),
        "nullable": True,
    }


def get_value_column_data_type(data_type: TDataType) -> Optional[TDataType]:
    """Type of the value column that stores metric values of `data_type`, `None` if they are
    not stored"""
    if data_type in METRIC_VALUE_DATA_TYPES:
        return data_type
    if data_type in METRIC_TEXT_VALUE_DATA_TYPES:
        return "text"
    return None


def metric_value_column_name(naming: NamingConvention, data_type: TDataType) -> str:
    """Name of the value column of type `data_type`, as the normalizer flattens the value in a
    row built by `build_metric_row`"""
    column_name = naming.normalize_identifier(METRIC_VALUE_COL)
    if data_type == METRIC_VALUE_COL_BASE_DATA_TYPE:
        return column_name
    return naming.shorten_fragments(
        column_name, naming.normalize_identifier(VARIANT_FIELD_FORMAT % data_type)
    )


def build_metric_row(result: TMetricsResult, created_at: datetime.datetime) -> Dict[str, Any]:
    """Row of the metrics table with the value of `result` and its creation time `created_at`: a
    `bigint` value as is, a value of another type nested under the key of its value column, which
    the normalizer flattens into"""
    data_type = result.get("metric_data_type")
    value_column_type = get_value_column_data_type(data_type) if data_type else None
    if value_column_type is None or value_column_type == METRIC_VALUE_COL_BASE_DATA_TYPE:
        return {**result, CREATED_AT_COL: created_at}
    return {
        **result,
        METRIC_VALUE_COL: {VARIANT_FIELD_FORMAT % value_column_type: result["metric_value"]},
        CREATED_AT_COL: created_at,
    }


def _metric_value_variant_column(data_type: TDataType) -> TColumnSchema:
    return {
        "name": f"{METRIC_VALUE_COL}__{VARIANT_FIELD_FORMAT % data_type}",
        "data_type": data_type,
        "description": f"Value of the metric of type `{data_type}`",
        "nullable": True,
    }


def results_dlt_id_column() -> TColumnSchema:
    """`_dlt_id` of results tables. Nullable so it can be added to tables written without it."""
    return {**dlt_id_column(), "nullable": True, "unique": False}


def checks_results_table() -> TTableSchema:
    table = new_table(
        table_name=DLT_CHECKS_TABLE_NAME,
        columns=[
            results_dlt_id_column(),
            dlt_load_id_column(),
            {
                "name": QUALIFIED_CHECK_NAME_COL,
                "data_type": "text",
                "description": (
                    "Unique identifier for the check. It is typically composed of a table"
                    " name, a column name, a check name, and check argument identifier."
                ),
            },
            {
                "name": TABLE_NAME_COL,
                "data_type": "text",
                "description": ("Table for which results apply. Is null for dataset-level checks"),
                "nullable": True,
            },
            {
                "name": ROW_COUNT_COL,
                "data_type": "bigint",
                "description": (
                    "Number of rows involved in this check. Is null for dataset-level checks."
                ),
                "nullable": True,
            },
            {
                "name": CHECK_SUCCESS_COUNT_COL,
                "data_type": "bigint",
                "description": "Number of rows succeeding the check.",
                "nullable": True,
            },
            {
                "name": CHECK_SUCCESS_RATE_COL,
                "data_type": "double",
                "description": (
                    "Ratio of rows succeeding the check, 1 when no rows were checked. For checks"
                    " without a result per row, 1 when the check passes and 0 when it fails."
                ),
                "nullable": True,
            },
            checked_load_id_column(),
            schema_name_column(),
            {
                "name": CHECK_ID_COL,
                "data_type": "text",
                "description": "Identifies a check across runs.",
                "nullable": True,
            },
            metric_id_column(),
            {
                "name": METRIC_IDS_COL,
                "data_type": "json",
                "description": (
                    "Array of ids of all metrics the check is evaluated on, `metric_id` is the"
                    " first one. Null for a check evaluated on one metric."
                ),
                "nullable": True,
            },
            {
                "name": CHECK_OUTCOME_COL,
                "data_type": "text",
                "description": "`pass` or `fail`.",
                "nullable": True,
            },
            {
                "name": CHECK_VALUE_COL,
                "data_type": "text",
                "description": (
                    "Value compared with `threshold`: the share of failing rows for checks on"
                    " rows, the value of the metric the check is evaluated on, or a value derived"
                    " from it ie. the age of the data in seconds. Stored as text,"
                    " `check_data_type` restores it."
                ),
                "nullable": True,
            },
            {
                "name": CHECK_THRESHOLD_COL,
                "data_type": "text",
                "description": (
                    "The check passes when `check_value` is not above `threshold`. Stored as"
                    " text, `check_data_type` restores it."
                ),
                "nullable": True,
            },
            {
                "name": CHECK_DATA_TYPE_COL,
                "data_type": "text",
                "description": "dlt data type of `check_value` and `threshold`.",
                "nullable": True,
            },
            {
                "name": CHECK_DESCRIPTION_COL,
                "data_type": "text",
                "description": "Description of the check and its arguments.",
                "nullable": True,
            },
            {
                "name": CHECK_SEVERITY_COL,
                "data_type": "text",
                "description": (
                    "`error` or `warn`: whether a failed check fails a run that raises on failed"
                    " checks, or is only reported. Null in results written by dlthub 0.33.0 and"
                    " older, which count as `error`."
                ),
                "nullable": True,
            },
            created_at_column(),
        ],
        write_disposition="append",
    )

    return table


def metrics_results_table() -> TTableSchema:
    """Return the schema of the metrics results table

    NOTE `metric_value` stores `bigint` values. Values of other types are stored in the value
    column of their type, named like a variant column of `metric_value`.
    """
    table_name = DLT_METRICS_TABLE_NAME
    table = new_table(
        table_name=table_name,
        columns=[
            results_dlt_id_column(),
            dlt_load_id_column(),
            {
                "name": METRIC_LEVEL_COL,
                "data_type": "text",
                "description": "Level of the metric (column, table, dataset)",
                "nullable": False,
            },
            {
                "name": TABLE_NAME_COL,
                "data_type": "text",
                "description": "Name of the table associated with the metric",
                "nullable": True,
            },
            {
                "name": COLUMN_NAME_COL,
                "data_type": "text",
                "description": "Name of the entity associated with the metric",
                "nullable": True,
            },
            {
                "name": METRIC_NAME_COL,
                "data_type": "text",
                "description": "Name of the metric",
                "nullable": False,
            },
            {
                "name": METRIC_VALUE_COL,
                "data_type": METRIC_VALUE_COL_BASE_DATA_TYPE,
                "description": "Value of the metric",
                "nullable": True,
            },
            checked_load_id_column(),
            schema_name_column(),
            metric_id_column(),
            {
                "name": METRIC_DESCRIPTION_COL,
                "data_type": "text",
                "description": "Description of the metric and its arguments.",
                "nullable": True,
            },
            {
                "name": METRIC_DATA_TYPE_COL,
                "data_type": "text",
                "description": (
                    "dlt data type of the metric value. `bigint` values are stored in"
                    " `metric_value`, values of other types in the value column of their type."
                    " `json` and `wei` values are stored as text."
                ),
                "nullable": True,
            },
            # value columns of other types, after the columns that older versions declared first
            *(
                _metric_value_variant_column(data_type)
                for data_type in METRIC_VALUE_DATA_TYPES
                if data_type != METRIC_VALUE_COL_BASE_DATA_TYPE
            ),
            created_at_column(),
        ],
        write_disposition="append",
        references=[
            TTableReferenceInline(
                label="_dlt_dq_metrics",
                cardinality="one_to_many",
                table=table_name,
                columns=[C_DLT_LOAD_ID],
                referenced_table=LOADS_TABLE_NAME,
                referenced_columns=[C_DLT_LOADS_TABLE_LOAD_ID],
            )
        ],
    )

    return table


def dq_schema() -> dlt.Schema:
    """Schema of the data quality results.

    The schema is fixed, stored values never change it: each metric value is written to the
    value column of its type (see `build_metric_row`), and result tables are marked as having
    data, so a run stores the same schema whichever tables receive rows.
    """
    schema = dlt.Schema(DLT_DATA_QUALITY_SCHEMA_NAME)
    for table in (checks_results_table(), metrics_results_table()):
        schema.update_table(normalize_table_identifiers(table, schema.naming))
    mark_results_seen_data(schema)
    return schema


def get_declared_column_names(naming: NamingConvention, names: Sequence[str]) -> List[str]:
    """Column names of results tables, as declared in this module, for `names` in `naming`.
    Unknown names are kept."""
    declared = [*checks_results_table()["columns"], *metrics_results_table()["columns"]]
    by_name = {naming.normalize_path(name): name for name in declared}
    return [by_name.get(name, name) for name in names]


def mark_results_seen_data(schema: dlt.Schema) -> None:
    """Marks the results tables of `schema` as having data. dlt removes the mark when it creates a
    source from a schema, so a source marks its own schema again."""
    for table_name in (DLT_CHECKS_TABLE_NAME, DLT_METRICS_TABLE_NAME):
        table = schema.tables[schema.naming.normalize_table_identifier(table_name)]
        table["x-normalizer"] = {"seen-data": True}
