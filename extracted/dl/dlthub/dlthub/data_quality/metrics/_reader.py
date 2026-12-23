from typing import Optional, Sequence, Union

import dlt
from dlt.common.data_types import TDataType
from dlt.common.exceptions import ValueErrorWithKnownValues
from dlt.common.libs.sqlglot import to_sqlglot_type
from sqlglot import expressions as sge

from dlthub.data_quality.storage import (
    CHECKED_LOAD_ID_COL,
    DLT_METRICS_TABLE_NAME,
    METRIC_DATA_TYPE_COL,
    METRIC_DESCRIPTION_COL,
    METRIC_ID_COL,
    SCHEMA_NAME_COL,
    METRIC_LEVEL_COL,
    METRIC_NAME_COL,
    METRIC_VALUE_COL,
    METRIC_VALUE_DATA_TYPES,
    TABLE_NAME_COL,
    COLUMN_NAME_COL,
    get_value_column_data_type,
    metric_value_column_name,
)
from dlthub.data_quality._pipeline import ResultsTable, list_result_names, resolve_schema_names
from dlthub.data_quality.typing import TMetricLevel


def read_metric(
    dataset: dlt.Dataset,
    *,
    table: Optional[str] = None,
    column: Optional[str] = None,
    metric: str,
    schema_names: Union[str, Sequence[str], None] = None,
    load_ids: Optional[Sequence[str]] = None,
    completed_loads_only: bool = True,
) -> dlt.Relation:
    """Read values of `metric` computed on `dataset`, most recent first.

    Reads every stored metric: declared metrics, metrics that checks are evaluated on and metrics
    passed to a run.

    Args:
        dataset (dlt.Dataset): Dataset on which metrics were computed.
        table (Optional[str]): Table of a table or column metric.
        column (Optional[str]): Column of a column metric.
        metric (str): Qualified name ie. `quantile__0.9`, or a name that only one qualified name
            starts with ie. `invalid_count` for `invalid_count__2f351bc0`.
        schema_names (Union[str, Sequence[str], None]): Read values computed on these schemas.
            By default on the schemas of `dataset`, or on all schemas when it has none ie. it
            belongs to a pipeline that loads only results. Values stored without a schema name
            are always read.
        load_ids (Optional[Sequence[str]]): Read values written by these loads only.
        completed_loads_only (bool): Read values of completed loads only. When `False`, also
            reads values of loads that did not complete.

    Returns:
        dlt.Relation: Rows with load id, creation time, table, column, metric name, value, checked
            load id, schema name, metric id and description. Values of `json` and `wei`
            metrics are text.

    Raises:
        ValueError: If no metric values are stored for `table` and `column`, or the values of
            `metric` have no data type or have several.
        ValueErrorWithKnownValues: If no stored metric, or more than one, matches `metric`.
    """
    if table is None and column is not None:
        raise ValueError("Invalid combination of `table` and `column`")
    level: TMetricLevel = "dataset"
    if table is not None:
        level = "table" if column is None else "column"

    results = ResultsTable(dataset, DLT_METRICS_TABLE_NAME)

    def _lit(value: str) -> sge.Literal:
        return sge.Literal.string(value)

    conditions = [
        results.column(METRIC_LEVEL_COL).eq(_lit(level)),
        *results.build_conditions(
            table_names=list_result_names(dataset, table, True) if table is not None else None,
            schema_names=resolve_schema_names(dataset, schema_names),
            load_ids=load_ids,
        ),
    ]
    if column is not None:
        column_names = list_result_names(dataset, column, False)
        conditions.append(results.column(COLUMN_NAME_COL).isin(*map(_lit, column_names)))
    where = sge.and_(*conditions)

    stored_query = (
        sge.select(results.column(METRIC_NAME_COL), results.column(METRIC_DATA_TYPE_COL))
        .distinct()
        .from_(results.table_name)
        .where(where.copy())
    )
    stored = results.results.query(stored_query).fetchall()
    names = sorted({name for name, _ in stored})
    if not names:
        target = ".".join(filter(None, (table, column))) or dataset.dataset_name
        raise ValueError(f"No metric values are stored for `{target}`.")
    matches = [metric] if metric in names else [n for n in names if n.startswith(f"{metric}__")]
    if len(matches) != 1:
        raise ValueErrorWithKnownValues("metric", metric, matches or names)
    (qualified_name,) = matches
    data_types = sorted({
        data_type for name, data_type in stored if name == qualified_name and data_type
    })
    if not data_types:
        raise ValueError(
            f"Values of metric `{qualified_name}` were written by an earlier version of dlthub"
            " without a data type, read them with `read_metrics`."
        )
    if len(data_types) > 1:
        raise ValueError(
            f"Values of metric `{qualified_name}` have data types {data_types}, read them with"
            " `read_metrics`."
        )
    data_type: TDataType = data_types[0]
    # `json` and `wei` values are stored as text. values of other types were stored by older
    # versions in columns that are not declared anymore and read as null
    value_type = get_value_column_data_type(data_type) or data_type

    value = results.column_or_null(metric_value_column_name(results.naming, value_type), value_type)
    if data_type in ("double", "decimal"):
        # whole numbers of these types were coerced into the base column by older versions
        precision, scale = (
            results.results.sql_client.capabilities.decimal_precision
            if data_type == "decimal"
            else (None, None)
        )
        value = sge.Coalesce(
            this=value,
            expressions=[
                sge.Cast(
                    this=results.column(METRIC_VALUE_COL),
                    to=to_sqlglot_type(data_type, precision=precision, scale=scale),
                )
            ],
        )

    where = where.and_(results.column(METRIC_NAME_COL).eq(_lit(qualified_name)))
    selection = [
        results.column(TABLE_NAME_COL),
        results.column(COLUMN_NAME_COL),
        results.column(METRIC_NAME_COL),
        value.as_(results.naming.normalize_identifier(METRIC_VALUE_COL)),
        results.selected_or_null(CHECKED_LOAD_ID_COL, "text"),
        results.selected_or_null(SCHEMA_NAME_COL, "text"),
        results.selected_or_null(METRIC_ID_COL, "text"),
        results.selected_or_null(METRIC_DESCRIPTION_COL, "text"),
    ]
    return results.query(selection, where, completed_loads_only=completed_loads_only)


def read_metrics(
    dataset: dlt.Dataset,
    *,
    table: Optional[str] = None,
    schema_names: Union[str, Sequence[str], None] = None,
    load_ids: Optional[Sequence[str]] = None,
    completed_loads_only: bool = True,
) -> dlt.Relation:
    """Read values of all metrics computed on `dataset`, most recent first.

    Values of a metric are stored in the value column of its data type: `metric_value` or one
    of its variant columns. `json` and `wei` values are stored as text. The other value columns
    are null.

    Args:
        dataset (dlt.Dataset): Dataset on which metrics were computed.
        table (Optional[str]): Read values of table and column metrics of this table.
        schema_names (Union[str, Sequence[str], None]): Read values computed on these schemas.
            By default on the schemas of `dataset`, or on all schemas when it has none ie. it
            belongs to a pipeline that loads only results. Values stored without a schema name
            are always read.
        load_ids (Optional[Sequence[str]]): Read values written by these loads only.
        completed_loads_only (bool): Read values of completed loads only. When `False`, also
            reads values of loads that did not complete.

    Returns:
        dlt.Relation: Rows with load id, creation time, level, table, column, metric name, data
            type and the value columns.
    """
    return select_metric_values(
        dataset,
        table=table,
        schema_names=resolve_schema_names(dataset, schema_names),
        load_ids=load_ids,
        completed_loads_only=completed_loads_only,
    )


def select_metric_values(
    dataset: dlt.Dataset,
    *,
    table: Optional[str] = None,
    schema_names: Optional[Sequence[str]] = None,
    load_ids: Optional[Sequence[str]] = None,
    completed_loads_only: bool = True,
) -> dlt.Relation:
    """Values of all metrics computed on `dataset`, see `read_metrics`. Values of all schemas
    when `schema_names` is `None`."""
    results = ResultsTable(dataset, DLT_METRICS_TABLE_NAME)
    selection = [
        results.column(METRIC_LEVEL_COL),
        results.column(TABLE_NAME_COL),
        results.column(COLUMN_NAME_COL),
        results.column(METRIC_NAME_COL),
        results.selected_or_null(CHECKED_LOAD_ID_COL, "text"),
        results.selected_or_null(SCHEMA_NAME_COL, "text"),
        results.selected_or_null(METRIC_ID_COL, "text"),
        results.selected_or_null(METRIC_DESCRIPTION_COL, "text"),
        results.column(METRIC_DATA_TYPE_COL),
        *(
            results.column(metric_value_column_name(results.naming, data_type))
            for data_type in METRIC_VALUE_DATA_TYPES
        ),
    ]
    conditions = results.build_conditions(
        table_names=list_result_names(dataset, table, True) if table else None,
        schema_names=schema_names,
        load_ids=load_ids,
    )
    return results.query(
        selection,
        sge.and_(*conditions) if conditions else None,
        completed_loads_only=completed_loads_only,
    )
