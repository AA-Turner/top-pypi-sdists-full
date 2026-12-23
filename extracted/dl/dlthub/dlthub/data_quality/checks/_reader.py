from typing import Optional, Sequence, Union

import dlt
from sqlglot import expressions as sge

from dlthub.data_quality.storage import (
    CHECKED_LOAD_ID_COL,
    CHECK_DATA_TYPE_COL,
    CHECK_DESCRIPTION_COL,
    CHECK_ID_COL,
    CHECK_OUTCOME_COL,
    CHECK_SEVERITY_COL,
    CHECK_THRESHOLD_COL,
    CHECK_VALUE_COL,
    DLT_CHECKS_TABLE_NAME,
    METRIC_ID_COL,
    METRIC_IDS_COL,
    SCHEMA_NAME_COL,
    TABLE_NAME_COL,
    QUALIFIED_CHECK_NAME_COL,
    ROW_COUNT_COL,
    CHECK_SUCCESS_COUNT_COL,
    CHECK_SUCCESS_RATE_COL,
)
from dlthub.data_quality._pipeline import ResultsTable, list_result_names, resolve_schema_names


def read_check(
    dataset: dlt.Dataset,
    *,
    table: Optional[str] = None,
    schema_names: Union[str, Sequence[str], None] = None,
    load_ids: Optional[Sequence[str]] = None,
    completed_loads_only: bool = True,
) -> dlt.Relation:
    """Read check results computed on `dataset`, most recent first.

    A check result points to the metric values it was evaluated on: `metric_id` and
    `_dlt_load_id` identify them in `read_metrics`.

    Args:
        dataset (dlt.Dataset): Dataset on which checks were computed.
        table (Optional[str]): Read results of checks on this table.
        schema_names (Union[str, Sequence[str], None]): Read results computed on these
            schemas. By default on the schemas of `dataset`, or on all schemas when it has none
            ie. it belongs to a pipeline that loads only results. Results stored without a
            schema name are always read.
        load_ids (Optional[Sequence[str]]): Read results written by these loads only.
        completed_loads_only (bool): Read results of completed loads only. When `False`, also
            reads results of loads that did not complete.

    Returns:
        dlt.Relation: Rows with load id, creation time and the columns of the check results
            table.
    """
    return select_check_results(
        dataset,
        table=table,
        schema_names=resolve_schema_names(dataset, schema_names),
        load_ids=load_ids,
        completed_loads_only=completed_loads_only,
    )


def select_check_results(
    dataset: dlt.Dataset,
    *,
    table: Optional[str] = None,
    schema_names: Optional[Sequence[str]] = None,
    load_ids: Optional[Sequence[str]] = None,
    completed_loads_only: bool = True,
) -> dlt.Relation:
    """Check results computed on `dataset`, see `read_check`. Results of all schemas when
    `schema_names` is `None`."""
    results = ResultsTable(dataset, DLT_CHECKS_TABLE_NAME)
    selection = [
        results.column(TABLE_NAME_COL),
        results.column(QUALIFIED_CHECK_NAME_COL),
        results.column(ROW_COUNT_COL),
        results.column(CHECK_SUCCESS_COUNT_COL),
        results.column(CHECK_SUCCESS_RATE_COL),
        results.selected_or_null(CHECKED_LOAD_ID_COL, "text"),
        results.selected_or_null(SCHEMA_NAME_COL, "text"),
        results.selected_or_null(CHECK_ID_COL, "text"),
        results.selected_or_null(METRIC_ID_COL, "text"),
        # a json column, a text NULL stands in tables that do not have it
        results.selected_or_null(METRIC_IDS_COL, "text"),
        results.selected_or_null(CHECK_OUTCOME_COL, "text"),
        results.selected_or_null(CHECK_VALUE_COL, "text"),
        results.selected_or_null(CHECK_THRESHOLD_COL, "text"),
        results.selected_or_null(CHECK_DATA_TYPE_COL, "text"),
        results.selected_or_null(CHECK_DESCRIPTION_COL, "text"),
        results.selected_or_null(CHECK_SEVERITY_COL, "text"),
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
