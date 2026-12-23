"""Internal pipeline that writes data quality results to the checked dataset, and reads them."""

from __future__ import annotations

import tempfile
from typing import Any, List, Optional, Sequence, Union

import dlt
from dlt.common.configuration.container import Container
from dlt.common.data_types import TDataType
from dlt.common.destination import AnyDestination
from dlt.common.exceptions import DltException, TerminalException
from dlt.common.libs.sqlglot import to_sqlglot_type
from dlt.common.normalizers.naming.snake_case import NamingConvention
from dlt.common.pipeline import LoadInfo, PipelineContext
from dlt.common.schema.normalizers import naming_from_reference
from dlt.common.schema.typing import C_DLT_LOAD_ID, C_DLT_LOADS_TABLE_LOAD_ID
from sqlglot import exp as sge

from dlthub.common.naming import make_storage_name, select_direct_naming
from dlthub.data_quality.storage import (
    CREATED_AT_COL,
    DLT_CHECKS_TABLE_NAME,
    DLT_DATA_QUALITY_PIPELINE_NAME_TEMPLATE,
    DLT_DATA_QUALITY_SCHEMA_NAME,
    DLT_METRICS_TABLE_NAME,
    SCHEMA_NAME_COL,
    TABLE_NAME_COL,
    dq_schema,
)

MAX_PIPELINE_NAME_LENGTH = 64


def get_checked_schemas(dataset: dlt.Dataset) -> List[dlt.Schema]:
    """Schemas of `dataset` whose tables are checked, default schema first. The schema of data
    quality results is left out."""
    return [schema for schema in dataset.schemas if schema.name != DLT_DATA_QUALITY_SCHEMA_NAME]


def resolve_schema_names(
    dataset: dlt.Dataset, schema_names: Union[str, Sequence[str], None] = None
) -> Optional[List[str]]:
    """Names of the schemas whose results are read from `dataset`: `schema_names` when passed,
    else the checked schemas of `dataset`. `None` reads results of all schemas, when `dataset`
    has no checked schemas ie. it belongs to a pipeline that loads only results."""
    if isinstance(schema_names, str):
        return [schema_names]
    if schema_names is not None:
        if not schema_names:
            raise ValueError("`schema_names` must not be empty.")
        return list(schema_names)
    return [schema.name for schema in get_checked_schemas(dataset)] or None


def list_result_names(dataset: dlt.Dataset, name: str, is_table: bool) -> List[str]:
    """Names under which results store the table or column `name`: normalized with the naming
    convention of `dataset` or, for a table that dlt did not load, as the destination stores it,
    written as stored or unquoted"""
    caps = dataset.destination.capabilities()
    direct_naming = naming_from_reference(select_direct_naming(caps))
    names: List[str] = []
    for naming in (dataset.schema.naming, direct_naming):
        normalize = naming.normalize_tables_path if is_table else naming.normalize_path
        names.extend((normalize(name), normalize(make_storage_name(name, False, caps))))
    return list(dict.fromkeys(names))


class DataQualityResultsOutdated(DltException, TerminalException):
    def __init__(self, dataset_name: str) -> None:
        self.dataset_name = dataset_name
        super().__init__(
            f"Data quality results in dataset `{dataset_name}` were written by an older version of"
            " dlthub. Run data quality, ie. `dq.run()`, at least once to upgrade them."
        )


def get_results_dataset(dataset: dlt.Dataset) -> dlt.Dataset:
    """Dataset that reads the data quality results stored in `dataset`, with the schema stored
    with the results.

    Raises:
        DataQualityResultsOutdated: If the results were written by an older version and no run
            of this version upgraded them.
    """
    destination = dataset.destination
    stored = dlt.dataset(destination, dataset.dataset_name, schema=DLT_DATA_QUALITY_SCHEMA_NAME)
    current = dq_schema()
    table_names = [
        current.naming.normalize_table_identifier(name)
        for name in (DLT_CHECKS_TABLE_NAME, DLT_METRICS_TABLE_NAME)
    ]
    stored_tables = stored.schema.tables
    if not any(name in stored_tables for name in table_names):
        # no results were written yet
        return dlt.dataset(destination, dataset.dataset_name, schema=current)
    # every run stores the schema with both tables, and the load adds new columns to them
    for name in table_names:
        if name not in stored_tables or not set(current.get_table_columns(name)).issubset(
            stored.schema.get_table_columns(name)
        ):
            raise DataQualityResultsOutdated(dataset.dataset_name)
    return stored


class ResultsTable:
    """Results table of `dataset` read with the loads that wrote its rows."""

    def __init__(self, dataset: dlt.Dataset, table_name: str) -> None:
        self.results = get_results_dataset(dataset)
        self.naming = self.results.schema.naming
        self.table_name = self.naming.normalize_table_identifier(table_name)
        self.columns = list(self.results.schema.get_table_columns(self.table_name))

    def column(self, name: str) -> sge.Column:
        return sge.column(self.naming.normalize_path(name), table=self.table_name)

    def column_or_null(self, name: str, data_type: TDataType) -> sge.Expression:
        """Column `name`, NULL of `data_type` if the table does not have it."""
        if self.naming.normalize_path(name) in self.columns:
            return self.column(name)
        return sge.Cast(this=sge.Null(), to=to_sqlglot_type(data_type))

    def selected_or_null(self, name: str, data_type: TDataType) -> sge.Expression:
        """Column `name` to select, NULL of `data_type` if the table does not have it."""
        return self.column_or_null(name, data_type).as_(self.naming.normalize_identifier(name))

    def of_schemas(self, schema_names: Sequence[str]) -> sge.Expression:
        """Rows of results computed on `schema_names` and rows stored without a schema name."""
        column = self.column_or_null(SCHEMA_NAME_COL, "text")
        stored_without_schema = sge.Is(this=column.copy(), expression=sge.Null())
        if not schema_names:
            return stored_without_schema
        return sge.or_(
            column.isin(*(sge.Literal.string(name) for name in schema_names)),
            stored_without_schema,
        )

    def of_loads(self, load_ids: Sequence[str]) -> sge.Expression:
        """Rows written by the loads `load_ids`."""
        if not load_ids:
            return sge.false()
        return self.column(C_DLT_LOAD_ID).isin(*(sge.Literal.string(id_) for id_ in load_ids))

    def build_conditions(
        self,
        *,
        table_names: Optional[Sequence[str]] = None,
        schema_names: Optional[Sequence[str]] = None,
        load_ids: Optional[Sequence[str]] = None,
    ) -> List[sge.Expression]:
        """Conditions on rows of results of a table stored under one of `table_names`, computed
        on `schema_names` and written by `load_ids`. A condition is left out when its argument is
        `None`."""
        conditions: List[sge.Expression] = []
        if table_names is not None:
            literals = [sge.Literal.string(name) for name in table_names]
            conditions.append(self.column(TABLE_NAME_COL).isin(*literals))
        if schema_names is not None:
            conditions.append(self.of_schemas(schema_names))
        if load_ids is not None:
            conditions.append(self.of_loads(load_ids))
        return conditions

    def query(
        self,
        selection: Sequence[sge.Expression],
        where: Optional[sge.Expression] = None,
        completed_loads_only: bool = True,
    ) -> dlt.Relation:
        """Rows with load id, creation time as `created_at` and `selection`, most recent first.
        Rows of loads that did not complete are read when `completed_loads_only` is `False`."""
        load_id = self.column(C_DLT_LOAD_ID)
        query = (
            sge.select(load_id, self.column(CREATED_AT_COL), *selection)
            .from_(self.table_name)
            .order_by(load_id.copy().desc())
        )
        if completed_loads_only:
            loads_table = self.results.schema.loads_table_name
            loads_load_id = sge.column(
                self.naming.normalize_identifier(C_DLT_LOADS_TABLE_LOAD_ID), table=loads_table
            )
            query = query.join(loads_table, on=loads_load_id.eq(load_id.copy()), join_type="inner")
        if where is not None:
            query = query.where(where)
        return self.results.query(query)


# TODO use `dlt.Dataset.write (see https://github.com/dlt-hub/dlt/pull/3092)
def get_dq_pipeline(
    dataset_name: str,
    destination: AnyDestination,
    pipelines_dir: Optional[str] = None,
    staging: Optional[AnyDestination] = None,
) -> dlt.Pipeline:
    # long dataset names (ie. with `dev_mode`) would exceed the maximum pipeline name length
    pipeline_name = NamingConvention(max_length=MAX_PIPELINE_NAME_LENGTH).normalize_identifier(
        DLT_DATA_QUALITY_PIPELINE_NAME_TEMPLATE.format(dataset_name=dataset_name)
    )
    pipeline = dlt.pipeline(
        pipeline_name=pipeline_name,
        dataset_name=dataset_name,
        destination=destination,
        staging=staging,
        pipelines_dir=pipelines_dir,
    )
    # the internal write pipeline should be stateless; it is limited to the data passed
    # it shouldn't persist state (e.g. incremental cursor) and interfere with other `pipeline.run()`
    pipeline.config.restore_from_destination = False
    # no trace, so the internal pipeline sends no telemetry
    pipeline.config.enable_runtime_trace = False
    return pipeline


def run_dq_source(
    dataset: dlt.Dataset,
    source: Any,
    staging: Optional[AnyDestination] = None,
    results_pipeline: Optional[dlt.Pipeline] = None,
) -> LoadInfo:
    """Runs a data quality `source` computed on `dataset` with `results_pipeline`, or writes
    results to `dataset` with an internal pipeline. The active pipeline stays active."""
    pipeline_context = Container()[PipelineContext]
    active_pipeline = pipeline_context.pipeline() if pipeline_context.is_active() else None
    try:
        if results_pipeline is not None:
            return results_pipeline.run(source)
        # resolve destination in the config section of the caller, so results are written where
        # the user pipeline reads from
        destination = dataset.destination
        with tempfile.TemporaryDirectory() as tmp_dir:
            # `dlt.pipeline` activates the internal pipeline, its working dir is deleted after the
            # run
            dq_pipeline = get_dq_pipeline(
                dataset_name=dataset.dataset_name,
                destination=destination,
                pipelines_dir=tmp_dir,
                staging=staging,
            )
            return dq_pipeline.run(source)
    finally:
        if active_pipeline is not None:
            pipeline_context.activate(active_pipeline)
        else:
            pipeline_context.deactivate()
