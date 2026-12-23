"""Data quality source and run: metrics and checks of a dataset computed together."""

from __future__ import annotations

import datetime
import functools
import warnings
from collections.abc import Collection, Hashable, Mapping, Sequence
from typing import (
    Any,
    Callable,
    Dict,
    Iterator,
    List,
    NamedTuple,
    Optional,
    Tuple,
    TypeVar,
    Union,
    cast,
    overload,
)

import dlt
from dlt.common.data_types import TDataType
from dlt.common.data_types.type_helpers import coerce_value, py_type_to_sc_type
from dlt.common.destination import AnyDestination
from dlt.common.destination.capabilities import DestinationCapabilitiesContext
from dlt.common.exceptions import DltException, ValueErrorWithKnownValues
from dlt.common.normalizers.naming import NamingConvention
from dlt.common.schema.utils import new_table
from dlt.common.storages.exceptions import CurrentLoadPackageStateNotAvailable
from dlt.destinations.job_client_impl import SqlJobClientBase
from dlt.extract import DltResource

import dlthub
from dlthub.common.license.decorators import require_license
from dlthub.common.naming import find_storage_name, make_storage_name, select_direct_naming
from dlthub.data_quality import _engine
from dlthub.data_quality._info import DataQualityInfo, _get_data_quality_load_ids
from dlthub.data_quality._pipeline import get_checked_schemas, run_dq_source
from dlthub.data_quality.checks._base import (
    CheckContext,
    LazyCheck,
    RowCheck,
    bind_checks,
    check_id,
)
from dlthub.data_quality.checks._definitions import (
    ensure_check_columns,
    get_check_definitions_from_schema,
    get_check_definitions_from_schema_hints,
    rename_check,
)
from dlthub.data_quality.metrics._base import (
    DatasetMetricDefinition,
    TRenameName,
    TTableMetricDefinition,
    _BaseMetricDefinition,
    metric_id,
)
from dlthub.data_quality.metrics._definitions import (
    flatten_metric_definitions,
    get_metric_definitions_from_schema,
    rename_metric,
)
from dlthub.data_quality.metrics.table import row_count
from dlthub.data_quality.storage import (
    CREATED_AT_COL,
    CHECK_SEVERITY_COL,
    CHECK_DATA_TYPE_COL,
    CHECK_DESCRIPTION_COL,
    CHECK_ID_COL,
    CHECK_OUTCOME_COL,
    CHECK_SUCCESS_COUNT_COL,
    CHECK_SUCCESS_RATE_COL,
    CHECK_THRESHOLD_COL,
    CHECK_VALUE_COL,
    DLT_CHECKS_TABLE_NAME,
    DLT_DATASET_METRICS_RESOURCE_NAME,
    DLT_METRICS_TABLE_NAME,
    METRIC_ID_COL,
    METRIC_IDS_COL,
    METRIC_TEXT_VALUE_DATA_TYPES,
    METRIC_VALUE_DATA_TYPES,
    QUALIFIED_CHECK_NAME_COL,
    ROW_COUNT_COL,
    SCHEMA_NAME_COL,
    TABLE_NAME_COL,
    TABLE_QUALITY_RESOURCE_NAME_TEMPLATE,
    build_metric_row,
    dq_schema,
    get_value_column_data_type,
    mark_results_seen_data,
)
from dlthub.data_quality.typing import TMetricsResult
from dlthub.transformations import DltTransformationResource

TMetricKey = Tuple[str, Optional[str], str]
"""Identifies a metric of a table: level, column and qualified name"""
TDefinition = TypeVar("TDefinition", bound=Union[LazyCheck, _BaseMetricDefinition])


class UnsupportedMetricTypeException(DltException, ValueError):
    def __init__(self, metric_types: Mapping[str, TDataType]) -> None:
        self.metric_types = dict(metric_types)
        described = ", ".join(
            f"`{name}` of type `{data_type}`" for name, data_type in self.metric_types.items()
        )
        stored = ", ".join(
            f"`{data_type}`"
            for data_type in (*METRIC_VALUE_DATA_TYPES, *METRIC_TEXT_VALUE_DATA_TYPES)
        )
        super().__init__(
            f"Values of metrics {described} can't be stored. Metric values must be of type"
            f" {stored}."
        )


def compute_metrics(
    dataset: dlt.Dataset,
    table_name: str,
    metric_defs: Sequence[Tuple[Optional[str], TTableMetricDefinition]],
) -> List[TMetricsResult]:
    """Computes `metric_defs`, pairs of column name and metric, in a single scan of `table_name`.

    Returns results in the order of `metric_defs`.

    Raises:
        UnsupportedMeasureException: If any of the metrics can't be computed on the destination.
    """
    if not metric_defs:
        return []
    relation = dataset.table(table_name)
    measures = _build_measures(_engine.MeasureContext(relation), table_name, metric_defs)
    with dataset:
        values = _engine.compute(relation, measures)
    return [
        _metric_result(
            metric_def,
            values[idx],
            measures[idx].data_type["data_type"],
            dataset.schema.name,
            table_name,
            column_name,
        )
        for idx, (column_name, metric_def) in enumerate(metric_defs)
    ]


def compute_dataset_metrics(
    dataset: dlt.Dataset,
    metric_defs: Sequence[DatasetMetricDefinition],
) -> List[TMetricsResult]:
    """Computes dataset-level `metric_defs` of `dataset`."""
    results: List[TMetricsResult] = []
    if not metric_defs:
        return results
    with dataset:
        for metric_def in metric_defs:
            value = metric_def.expr(dataset)
            data_type = metric_def.return_type
            if data_type is not None:
                value = _engine.coerce_measure_value(value, {"data_type": data_type})
            elif value is not None:
                data_type = py_type_to_sc_type(type(value))
            if data_type is not None and get_value_column_data_type(data_type) is None:
                raise UnsupportedMetricTypeException({
                    _build_metric_path(None, None, metric_def): data_type
                })
            results.append(_metric_result(metric_def, value, data_type, dataset.schema.name))
    return results


def compute_table_quality(
    dataset: dlt.Dataset,
    table_name: str,
    *,
    metric_defs: Sequence[Tuple[Optional[str], TTableMetricDefinition]] = (),
    checks: Collection[LazyCheck] = (),
    load_package_created_at: Optional[datetime.datetime] = None,
    storage_caps: Optional[DestinationCapabilitiesContext] = None,
) -> Tuple[List[Dict[str, Any]], List[TMetricsResult]]:
    """Computes metrics and checks of `table_name`.

    A metric that is declared and used by a check, or used by several checks, is computed and
    returned once. Checks that bind to other tables are not computed. Returns rows of the checks
    results table and the metrics. Checks measure time from `load_package_created_at` and store
    it in their rows; by default it is the creation time of the load package being extracted, or
    the current time outside of a pipeline. `storage_caps` are passed for a reflected table: its
    columns are found as the destination resolves them.
    """
    if load_package_created_at is None:
        load_package_created_at = _get_load_package_created_at()
    naming = dataset.schema.naming
    rename_column = _create_rename_column(dataset.schema, table_name, storage_caps)
    checks = [rename_check(check, rename_column, naming.normalize_tables_path) for check in checks]
    checks = bind_checks(dataset.schema, {table_name: checks}).get(table_name, [])
    unique: Dict[TMetricKey, Tuple[Optional[str], TTableMetricDefinition]] = {}

    def _add(column_name: Optional[str], metric_def: _BaseMetricDefinition) -> TMetricKey:
        # built-in metrics requested by custom checks are named as the schema names them
        metric_def = rename_metric(metric_def, rename_column, naming.normalize_tables_path)
        column_name = rename_column(column_name) if column_name else None
        key: TMetricKey = (metric_def.level, column_name, metric_def.qualified_name)
        _, existing = unique.setdefault(key, (column_name, metric_def))  # type: ignore[arg-type]
        if dict(existing.arguments) != dict(metric_def.arguments):
            raise ValueError(
                f"Metrics `{existing!r}` and `{metric_def!r}` have the same"
                f" `qualified_name={metric_def.qualified_name}` on table `{table_name}`."
            )
        return key

    for column_name, metric_def in metric_defs:
        _add(column_name, metric_def)
    if not checks:
        return [], compute_metrics(dataset, table_name, list(unique.values()))

    # success counts of row checks need the number of rows, checks on values don't
    row_count_key = (
        _add(None, row_count()) if any(isinstance(check, RowCheck) for check in checks) else None
    )
    check_keys = [
        [_add(_metric_column_name(metric_def), metric_def) for metric_def in check.metrics()]
        for check in checks
    ]
    metric_results = compute_metrics(dataset, table_name, list(unique.values()))
    result_by_key = dict(zip(unique, metric_results))

    total: Optional[int] = (
        result_by_key[row_count_key]["metric_value"] if row_count_key is not None else None
    )
    schema_name = dataset.schema.name
    ctx = CheckContext(
        table_name=table_name, load_package_created_at=load_package_created_at, row_count=total
    )
    check_rows: List[Dict[str, Any]] = []
    for check, keys in zip(checks, check_keys):
        values = [result_by_key[key]["metric_value"] for key in keys]
        evaluation = check.evaluate(values, ctx)
        success_count: Optional[int] = None
        if isinstance(check, RowCheck) and total is not None:
            success_count = total - check.count_failed_rows(values)
        # never null: results tables of older versions declare it not nullable
        success_rate = (
            success_count / total
            if success_count is not None and total
            else float(evaluation.outcome == "pass")
        )
        metric_ids = [result_by_key[key].get("metric_id") for key in keys]
        check_rows.append({
            TABLE_NAME_COL: table_name,
            QUALIFIED_CHECK_NAME_COL: check.qualified_name,
            ROW_COUNT_COL: total,
            CHECK_SUCCESS_COUNT_COL: success_count,
            CHECK_SUCCESS_RATE_COL: success_rate,
            SCHEMA_NAME_COL: schema_name,
            CHECK_ID_COL: check_id(schema_name, table_name, check),
            METRIC_ID_COL: metric_ids[0],
            METRIC_IDS_COL: metric_ids if len(metric_ids) > 1 else None,
            CHECK_OUTCOME_COL: evaluation.outcome,
            CHECK_VALUE_COL: _to_text(evaluation.check_value),
            CHECK_THRESHOLD_COL: _to_text(evaluation.threshold),
            CHECK_DATA_TYPE_COL: evaluation.data_type,
            CHECK_DESCRIPTION_COL: check.description,
            CHECK_SEVERITY_COL: check.severity,
            CREATED_AT_COL: load_package_created_at,
        })
    return check_rows, metric_results


class TableQuality(NamedTuple):
    """Metrics and checks computed on a table of a schema in a data quality run"""

    schema: dlt.Schema
    table_name: str
    metric_defs: List[TTableMetricDefinition]
    checks: List[LazyCheck]
    dataset_name: str
    """Name of the dataset to compute the table in, as the destination stores it for a table that
    dlt did not load"""
    storage_caps: Optional[DestinationCapabilitiesContext]
    """Capabilities to find stored names with, only for a table that dlt did not load"""


class DatasetQuality(NamedTuple):
    """Dataset metrics computed on the tables of a schema in a data quality run"""

    schema: dlt.Schema
    metric_defs: List[DatasetMetricDefinition]


def resolve_data_quality(
    dataset: dlt.Dataset,
    *,
    checks: Optional[Mapping[str, Collection[LazyCheck]]] = None,
    metrics: Optional[Mapping[str, Collection[TTableMetricDefinition]]] = None,
    dataset_metrics: Optional[Collection[DatasetMetricDefinition]] = None,
    include_metrics: bool = True,
    include_checks: bool = True,
    include_registered: bool = True,
    include_schema_derived_hints: bool = False,
) -> Tuple[List[TableQuality], List[DatasetQuality]]:
    """Metrics and checks to compute per table and dataset metrics per schema of `dataset`.

    Each schema of `dataset` is resolved on its own, see `data_quality_source` for the
    arguments. A table passed in `checks` or `metrics` belongs to the first schema that has it.
    A passed table that no schema has is reflected from the destination into a schema of its own
    with the names the destination stores. Passed `dataset_metrics` are computed on the default
    schema. Names of columns and tables in built-in checks and metrics are normalized with the
    naming convention of their schema.

    Raises:
        ValueErrorWithKnownValues: If a passed table is not found or a built-in check names a
            column that its table does not have.
    """
    passed_tables = [
        *((checks or {}) if include_checks else {}),
        *((metrics or {}) if include_metrics else {}),
    ]
    caps = dataset.destination.capabilities()
    checked_schemas = get_checked_schemas(dataset)
    reflected = reflect_tables(dataset, checked_schemas, passed_tables, caps)
    schemas = [*checked_schemas, reflected] if reflected else checked_schemas
    passed_checks = _assign_to_schemas(schemas, checks, reflected, caps) if include_checks else {}
    passed_metrics = (
        _assign_to_schemas(schemas, metrics, reflected, caps) if include_metrics else {}
    )
    tables: List[TableQuality] = []
    datasets: List[DatasetQuality] = []
    for idx, schema in enumerate(schemas):
        storage_caps = caps if schema is reflected else None
        bound_checks: Dict[str, List[LazyCheck]] = {}
        if include_checks:
            # derived checks first, registered and passed ones replace them by the name they
            # are bound with: checks declared on a table may run on other tables of the schema
            # ie. references
            for checks_by_table in (
                (
                    get_check_definitions_from_schema_hints(schema)["tables"]
                    if include_schema_derived_hints
                    else {}
                ),
                get_check_definitions_from_schema(schema)["tables"] if include_registered else {},
                passed_checks.get(idx, {}),
            ):
                renamed_checks = rename_definitions(
                    schema, checks_by_table, rename_check, storage_caps
                )
                _merge_by_table(
                    bound_checks, bind_checks(schema, renamed_checks), _get_qualified_name
                )

        table_metrics: Dict[str, List[TTableMetricDefinition]] = {}
        schema_dataset_metrics: List[DatasetMetricDefinition] = []
        if include_metrics:
            metric_key = functools.partial(_build_metric_key, schema.naming)
            if include_registered:
                registered, schema_dataset_metrics = flatten_metric_definitions(
                    get_metric_definitions_from_schema(schema)
                )
                renamed_metrics = rename_definitions(
                    schema, registered, rename_metric, storage_caps
                )
                _merge_by_table(table_metrics, renamed_metrics, metric_key)
            renamed_metrics = rename_definitions(
                schema, passed_metrics.get(idx, {}), rename_metric, storage_caps
            )
            _merge_by_table(table_metrics, renamed_metrics, metric_key)
            if dataset_metrics and schema is schemas[0] and schema is not reflected:
                schema_dataset_metrics = _merge_definitions(
                    schema_dataset_metrics, dataset_metrics, metric_key
                )

        for table_name, table_bound_checks in bound_checks.items():
            for check in table_bound_checks:
                ensure_check_columns(check, schema, table_name)
        table_names = [
            name
            for name in dict.fromkeys([*table_metrics, *bound_checks])
            if table_metrics.get(name) or bound_checks.get(name)
        ]
        # the destination stores a dataset of tables that dlt did not load under its own name
        dataset_name = (
            get_storage_dataset_name(dataset, caps) if schema is reflected else dataset.dataset_name
        )
        for name in table_names:
            tables.append(
                TableQuality(
                    schema,
                    name,
                    table_metrics.get(name, []),
                    bound_checks.get(name, []),
                    dataset_name,
                    storage_caps,
                )
            )
        if schema_dataset_metrics:
            datasets.append(DatasetQuality(schema, schema_dataset_metrics))
    return tables, datasets


def _get_load_package_created_at() -> datetime.datetime:
    """Creation time of the load package being extracted, the current time when a resource is
    iterated outside of a pipeline"""
    try:
        return dlt.current.load_package_state()["state"]["created_at"]
    except CurrentLoadPackageStateNotAvailable:
        return datetime.datetime.now(datetime.timezone.utc)


def _create_table_quality_resource(
    table_dataset: dlt.Dataset, table: TableQuality
) -> DltTransformationResource:
    @dlthub.transformation(
        name=TABLE_QUALITY_RESOURCE_NAME_TEMPLATE.format(
            schema_name=table.schema.name, table_name=table.table_name
        ),
        parallelized=True,
    )
    def table_quality_resource(dataset: dlt.Dataset, *, table: TableQuality) -> Iterator[Any]:
        created_at = _get_load_package_created_at()
        check_rows, metric_rows = compute_table_quality(
            dataset,
            table.table_name,
            metric_defs=[(_metric_column_name(m), m) for m in table.metric_defs],
            checks=table.checks,
            load_package_created_at=created_at,
            storage_caps=table.storage_caps,
        )
        if metric_rows:
            yield dlt.mark.with_table_name(
                [build_metric_row(row, created_at) for row in metric_rows],
                DLT_METRICS_TABLE_NAME,
                _resource_name=DLT_METRICS_TABLE_NAME,
            )
        if check_rows:
            yield dlt.mark.with_table_name(
                check_rows, DLT_CHECKS_TABLE_NAME, _resource_name=DLT_CHECKS_TABLE_NAME
            )

    return table_quality_resource(table_dataset, table=table)


def _create_dataset_quality_resource(
    dataset: dlt.Dataset, schema_datasets: Sequence[Tuple[dlt.Dataset, DatasetQuality]]
) -> DltTransformationResource:
    @dlthub.transformation(name=DLT_DATASET_METRICS_RESOURCE_NAME, parallelized=True)
    def dataset_quality_resource(
        dataset: dlt.Dataset, *, schema_datasets: Sequence[Tuple[dlt.Dataset, DatasetQuality]]
    ) -> Iterator[Any]:
        created_at = _get_load_package_created_at()
        # `dataset` is the input of the transformation. dataset metrics of a schema count the
        # tables of that schema only, so each schema is computed on a dataset of its own
        for schema_dataset, dataset_quality in schema_datasets:
            metric_rows = compute_dataset_metrics(schema_dataset, dataset_quality.metric_defs)
            yield dlt.mark.with_table_name(
                [build_metric_row(row, created_at) for row in metric_rows],
                DLT_METRICS_TABLE_NAME,
                _resource_name=DLT_METRICS_TABLE_NAME,
            )

    return dataset_quality_resource(dataset, schema_datasets=schema_datasets)


def data_quality_resources(
    dataset: dlt.Dataset,
    *,
    checks: Optional[Mapping[str, Collection[LazyCheck]]] = None,
    metrics: Optional[Mapping[str, Collection[TTableMetricDefinition]]] = None,
    dataset_metrics: Optional[Collection[DatasetMetricDefinition]] = None,
    include_metrics: bool = True,
    include_checks: bool = True,
    include_registered: bool = True,
    include_schema_derived_hints: bool = False,
) -> List[DltResource]:
    """Resources of `data_quality_source`, see its arguments."""
    tables, dataset_qualities = resolve_data_quality(
        dataset,
        checks=checks,
        metrics=metrics,
        dataset_metrics=dataset_metrics,
        include_metrics=include_metrics,
        include_checks=include_checks,
        include_registered=include_registered,
        include_schema_derived_hints=include_schema_derived_hints,
    )
    if not tables and not dataset_qualities:
        return []
    destination = dataset.destination

    def _create_schema_dataset(schema: dlt.Schema, dataset_name: str) -> dlt.Dataset:
        # resources run in parallel, a dataset of their own does not share a connection
        return dlt.dataset(destination, dataset_name, schema=schema)

    # the stored results schema must not depend on which results tables a run writes
    mark_results_seen_data(dlt.current.source_schema())
    resources: List[DltResource] = [
        _create_table_quality_resource(
            _create_schema_dataset(table.schema, table.dataset_name), table
        )
        for table in tables
    ]
    if dataset_qualities:
        schema_datasets = [
            (_create_schema_dataset(quality.schema, dataset.dataset_name), quality)
            for quality in dataset_qualities
        ]
        resources.append(_create_dataset_quality_resource(dataset, schema_datasets))
    # deselected resources that own the results tables. rows are marked with them, so the stored
    # results schema does not depend on which resources write them
    resources.extend(
        dlt.resource([], name=table_name, table_name=table_name, selected=False)
        for table_name in (DLT_METRICS_TABLE_NAME, DLT_CHECKS_TABLE_NAME)
    )
    return resources


@dlt.source(schema=dq_schema())
def data_quality_source(
    dataset: dlt.Dataset,
    *,
    checks: Optional[Mapping[str, Collection[LazyCheck]]] = None,
    metrics: Optional[Mapping[str, Collection[TTableMetricDefinition]]] = None,
    dataset_metrics: Optional[Collection[DatasetMetricDefinition]] = None,
    include_metrics: bool = True,
    include_checks: bool = True,
    include_registered: bool = True,
    include_schema_derived_hints: bool = False,
) -> List[DltResource]:
    """Computes metrics and checks of `dataset` and returns their results.

    Each schema of `dataset` is computed on its own. Each table is scanned once in a resource of
    its own, and resources run in parallel. A metric that is declared and used by a check is
    computed and stored once. The source has no resources when there is nothing to compute.
    Names of columns and tables in built-in checks and metrics are normalized with the naming
    convention of their schema.

    Args:
        dataset (dlt.Dataset): Dataset to compute metrics and checks on.
        checks (Optional[Mapping[str, Collection[LazyCheck]]]): Checks to run per table with the
            registered checks. A check replaces the registered one with the same qualified name.
            A table that no schema has is read from the destination.
        metrics (Optional[Mapping[str, Collection[TTableMetricDefinition]]]): Column and table
            metrics to compute per table with the registered metrics. A metric replaces the
            registered one with the same qualified name. A table that no schema has is read from
            the destination.
        dataset_metrics (Optional[Collection[DatasetMetricDefinition]]): Dataset metrics to
            compute on the default schema of `dataset` with the registered ones.
        include_metrics (bool): Compute metrics. When `False`, only the metrics that checks are
            evaluated on are computed.
        include_checks (bool): Run checks.
        include_registered (bool): Compute the metrics and checks registered with
            `with_metrics` and `with_checks`.
        include_schema_derived_hints (bool): Run checks derived from schema hints: not nullable,
            unique and primary key columns, and references that require a match.

    Returns:
        List[DltResource]: Resources writing metrics and checks results.
    """
    return data_quality_resources(
        dataset,
        checks=checks,
        metrics=metrics,
        dataset_metrics=dataset_metrics,
        include_metrics=include_metrics,
        include_checks=include_checks,
        include_registered=include_registered,
        include_schema_derived_hints=include_schema_derived_hints,
    )


@overload
def run(
    obj: dlt.Pipeline,
    *,
    checks: Optional[Mapping[str, Collection[LazyCheck]]] = None,
    metrics: Optional[Mapping[str, Collection[TTableMetricDefinition]]] = None,
    dataset_metrics: Optional[Collection[DatasetMetricDefinition]] = None,
    include_metrics: bool = True,
    include_checks: bool = True,
    include_registered: bool = True,
    include_schema_derived_hints: bool = False,
    results_pipeline: Optional[dlt.Pipeline] = None,
    raise_on_failed_checks: bool = False,
) -> DataQualityInfo: ...


@overload
def run(
    obj: dlt.Dataset,
    *,
    checks: Optional[Mapping[str, Collection[LazyCheck]]] = None,
    metrics: Optional[Mapping[str, Collection[TTableMetricDefinition]]] = None,
    dataset_metrics: Optional[Collection[DatasetMetricDefinition]] = None,
    include_metrics: bool = True,
    include_checks: bool = True,
    include_registered: bool = True,
    include_schema_derived_hints: bool = False,
    results_pipeline: Optional[dlt.Pipeline] = None,
    raise_on_failed_checks: bool = False,
) -> DataQualityInfo: ...


# NOTE the license check must wrap "above" the `functools.singledispatch`
@require_license("dlthub.data_quality")
def run(obj: Any, **kwargs: Any) -> DataQualityInfo:
    """Computes metrics and checks of a pipeline or a dataset and writes results to its dataset."""
    raise NotImplementedError(f"No implementation of `run` found for type `{type(obj).__name__}`")


run = run_ = functools.singledispatch(run)  # type: ignore[assignment]


@run_.register(dlt.Pipeline)
@require_license("dlthub.data_quality")
def run__pipeline(
    obj: dlt.Pipeline,
    *,
    checks: Optional[Mapping[str, Collection[LazyCheck]]] = None,
    metrics: Optional[Mapping[str, Collection[TTableMetricDefinition]]] = None,
    dataset_metrics: Optional[Collection[DatasetMetricDefinition]] = None,
    include_metrics: bool = True,
    include_checks: bool = True,
    include_registered: bool = True,
    include_schema_derived_hints: bool = False,
    results_pipeline: Optional[dlt.Pipeline] = None,
    raise_on_failed_checks: bool = False,
) -> DataQualityInfo:
    """Computes metrics and checks of the dataset of `obj` and writes results to it.

    Args:
        obj (dlt.Pipeline): Pipeline whose dataset is checked, with the tables of all its
            schemas.
        checks (Optional[Mapping[str, Collection[LazyCheck]]]): Checks to run per table with the
            registered checks. A check replaces the registered one with the same qualified name.
            A table that no schema has is read from the destination.
        metrics (Optional[Mapping[str, Collection[TTableMetricDefinition]]]): Column and table
            metrics to compute per table with the registered metrics. A metric replaces the
            registered one with the same qualified name. A table that no schema has is read from
            the destination.
        dataset_metrics (Optional[Collection[DatasetMetricDefinition]]): Dataset metrics to
            compute on the default schema with the registered ones.
        include_metrics (bool): Compute metrics. When `False`, only the metrics that checks are
            evaluated on are computed.
        include_checks (bool): Run checks.
        include_registered (bool): Compute the metrics and checks registered with
            `with_metrics` and `with_checks`.
        include_schema_derived_hints (bool): Run checks derived from schema hints: not nullable,
            unique and primary key columns, and references that require a match.
        results_pipeline (Optional[dlt.Pipeline]): Pipeline that loads the results to its
            destination and dataset. By default an internal pipeline writes them to the dataset
            of `obj`.
        raise_on_failed_checks (bool): Raise when a check of severity `error` fails.

    Returns:
        DataQualityInfo: Checks and metrics results of the run.

    Raises:
        DataQualityChecksFailed: If a check of severity `error` failed and
            `raise_on_failed_checks` is set. Results are written before it is raised.
    """
    dataset = obj.dataset()
    return _run_dq_source(
        dataset,
        data_quality_source(
            dataset,
            checks=checks,
            metrics=metrics,
            dataset_metrics=dataset_metrics,
            include_metrics=include_metrics,
            include_checks=include_checks,
            include_registered=include_registered,
            include_schema_derived_hints=include_schema_derived_hints,
        ),
        include_schema_derived_hints=include_schema_derived_hints,
        raise_on_failed_checks=raise_on_failed_checks,
        results_pipeline=results_pipeline,
        staging=obj.staging,
    )


@run_.register(dlt.Dataset)
@require_license("dlthub.data_quality")
def run__dataset(
    obj: dlt.Dataset,
    *,
    checks: Optional[Mapping[str, Collection[LazyCheck]]] = None,
    metrics: Optional[Mapping[str, Collection[TTableMetricDefinition]]] = None,
    dataset_metrics: Optional[Collection[DatasetMetricDefinition]] = None,
    include_metrics: bool = True,
    include_checks: bool = True,
    include_registered: bool = True,
    include_schema_derived_hints: bool = False,
    results_pipeline: Optional[dlt.Pipeline] = None,
    raise_on_failed_checks: bool = False,
) -> DataQualityInfo:
    """Computes metrics and checks of `obj` and writes results to it. See `run` of a pipeline
    for the arguments."""
    return _run_dq_source(
        obj,
        data_quality_source(
            obj,
            checks=checks,
            metrics=metrics,
            dataset_metrics=dataset_metrics,
            include_metrics=include_metrics,
            include_checks=include_checks,
            include_registered=include_registered,
            include_schema_derived_hints=include_schema_derived_hints,
        ),
        include_schema_derived_hints=include_schema_derived_hints,
        raise_on_failed_checks=raise_on_failed_checks,
        results_pipeline=results_pipeline,
    )


def _run_dq_source(
    dataset: dlt.Dataset,
    source: Any,
    *,
    include_schema_derived_hints: bool,
    raise_on_failed_checks: bool,
    results_pipeline: Optional[dlt.Pipeline],
    staging: Optional[AnyDestination] = None,
) -> DataQualityInfo:
    # a pipeline loads a source without resources as an empty load package
    if not source.resources:
        warnings.warn(
            _build_nothing_to_compute_message(dataset, include_schema_derived_hints),
            UserWarning,
            stacklevel=2,
        )
        results_dataset = results_pipeline.dataset() if results_pipeline is not None else dataset
        return DataQualityInfo(results_dataset, [])
    load_info = run_dq_source(dataset, source, staging=staging, results_pipeline=results_pipeline)
    results_dataset = results_pipeline.dataset() if results_pipeline is not None else dataset
    info = DataQualityInfo(results_dataset, _get_data_quality_load_ids(load_info), load_info)
    if raise_on_failed_checks:
        info.raise_on_failed_checks()
    return info


def _build_nothing_to_compute_message(
    dataset: dlt.Dataset, include_schema_derived_hints: bool
) -> str:
    message = (
        f"No metrics or checks to compute on dataset `{dataset.dataset_name}`: none are"
        " registered with `with_metrics` or `with_checks`, or passed to `run`."
    )
    if not include_schema_derived_hints:
        message += (
            " To run checks derived from schema hints (not nullable, unique and primary key"
            " columns, and references) without declaring them, pass"
            " `include_schema_derived_hints=True`."
        )
    return message


def _build_measures(
    ctx: _engine.MeasureContext,
    table_name: str,
    metric_defs: Sequence[Tuple[Optional[str], TTableMetricDefinition]],
) -> Dict[int, _engine.Measure]:
    """Measures of `metric_defs`, raises once for all metrics the destination can't compute and
    once for all metrics whose values can't be stored."""
    measures: Dict[int, _engine.Measure] = {}
    unsupported: List[str] = []
    not_stored: Dict[str, TDataType] = {}
    for idx, (column_name, metric_def) in enumerate(metric_defs):
        try:
            measures[idx] = metric_def.measure(ctx)
        except _engine.UnsupportedMeasureException:
            unsupported.append(_build_metric_path(table_name, column_name, metric_def))
            continue
        data_type = measures[idx].data_type["data_type"]
        if get_value_column_data_type(data_type) is None:
            not_stored[_build_metric_path(table_name, column_name, metric_def)] = data_type
    if unsupported:
        raise _engine.UnsupportedMeasureException(unsupported, ctx.dialect)
    if not_stored:
        raise UnsupportedMetricTypeException(not_stored)
    return measures


def _build_metric_path(
    table_name: Optional[str], column_name: Optional[str], metric_def: _BaseMetricDefinition
) -> str:
    return ".".join(filter(None, (table_name, column_name, metric_def.qualified_name)))


def _metric_result(
    metric_def: _BaseMetricDefinition,
    value: Any,
    data_type: Optional[TDataType],
    schema_name: str,
    table_name: Optional[str] = None,
    column_name: Optional[str] = None,
) -> TMetricsResult:
    if data_type in METRIC_TEXT_VALUE_DATA_TYPES:
        value = _to_text(value)
    return {
        "level": metric_def.level,
        "table_name": table_name,
        "column_name": column_name,
        "metric_name": metric_def.qualified_name,
        "metric_value": value,
        "schema_name": schema_name,
        "metric_id": metric_id(schema_name, table_name, column_name, metric_def),
        "metric_description": metric_def.description,
        "metric_data_type": data_type,
    }


def _metric_column_name(metric_def: _BaseMetricDefinition) -> Optional[str]:
    column = getattr(metric_def, "column", None)
    return column if isinstance(column, str) else None


def _to_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    return coerce_value("text", py_type_to_sc_type(type(value)), value)  # type: ignore[no-any-return]


def _get_qualified_name(definition: Union[LazyCheck, _BaseMetricDefinition]) -> Hashable:
    return definition.qualified_name


def _build_metric_key(naming: NamingConvention, metric_def: _BaseMetricDefinition) -> Hashable:
    """Identifies `metric_def` among the metrics of a table: level, column and qualified name"""
    column_name = _metric_column_name(metric_def)
    return (
        metric_def.level,
        naming.normalize_path(column_name) if column_name else None,
        metric_def.qualified_name,
    )


def _merge_definitions(
    earlier: Collection[TDefinition],
    later: Collection[TDefinition],
    key: Callable[[TDefinition], Hashable],
) -> List[TDefinition]:
    """`earlier` followed by `later`, without the earlier definitions that a later one replaces:
    those with the same `key`"""
    later_keys = {key(definition) for definition in later}
    kept = [definition for definition in earlier if key(definition) not in later_keys]
    return [*kept, *later]


def _merge_by_table(
    merged: Dict[str, List[TDefinition]],
    definitions: Mapping[str, Collection[TDefinition]],
    key: Callable[[TDefinition], Hashable],
) -> None:
    """Merges `definitions` per table into `merged`, see `_merge_definitions`"""
    for table_name, table_definitions in definitions.items():
        merged[table_name] = _merge_definitions(merged.get(table_name, []), table_definitions, key)


def get_storage_dataset_name(dataset: dlt.Dataset, caps: DestinationCapabilitiesContext) -> str:
    """Name of `dataset` as the destination stores it. dlt normalizes the name of a dataset it
    loads, another tool creates it unquoted."""
    # a dataset where dlt finds no schema gets a new one
    if all(schema.is_new for schema in get_checked_schemas(dataset)):
        return make_storage_name(dataset.dataset_name, False, caps)
    client = dataset.sql_client
    return client.capabilities.casefold_identifier(client.dataset_name)


def reflect_tables(
    dataset: dlt.Dataset,
    schemas: Sequence[dlt.Schema],
    table_names: Collection[str],
    caps: DestinationCapabilitiesContext,
) -> Optional[dlt.Schema]:
    """Schema of the tables of `table_names` that no schema of `schemas` has, read from the
    destination under the names it stores. It is named like the first of `schemas`, or after the
    dataset when there is none, and lives only for the run. None when no table is missing or the
    destination can't read the columns of a table."""
    missing = [
        table_name
        for table_name in dict.fromkeys(table_names)
        if not any(find_table(schema, table_name) for schema in schemas)
    ]
    if not missing:
        return None
    # tables that can't be read are reported as unknown by `_assign_to_schemas`
    if not isinstance(dataset.destination_client, SqlJobClientBase):
        return None
    schema = dlt.Schema(
        schemas[0].name if schemas else dataset.dataset_name,
        normalizers={"names": select_direct_naming(caps)},
    )
    reflection_dataset = dlt.dataset(
        dataset.destination, get_storage_dataset_name(dataset, caps), schema=schema
    )
    client = cast(SqlJobClientBase, reflection_dataset.destination_client)
    with client:
        for table_name in missing:
            # as written or as the destination stores the name unquoted
            for storage_name in dict.fromkeys((
                table_name,
                make_storage_name(table_name, False, caps),
            )):
                ((_, storage_columns),) = client.get_storage_tables([storage_name])
                if storage_columns:
                    schema.update_table(
                        new_table(storage_name, columns=list(storage_columns.values()))
                    )
                    break
    return schema


def find_table(
    schema: dlt.Schema,
    table_name: str,
    storage_caps: Optional[DestinationCapabilitiesContext] = None,
) -> Optional[str]:
    """The table of `schema` that `table_name` names: normalized with the naming convention of
    `schema` or, with `storage_caps` of a reflected schema, as the destination resolves it."""
    if storage_caps is not None:
        return find_storage_name(table_name, schema.data_table_names(), storage_caps)
    normalized = schema.naming.normalize_tables_path(table_name)
    return normalized if normalized in schema.data_table_names() else None


def _find_reflected_column(
    column_name: str,
    storage_names: Sequence[str],
    naming: NamingConvention,
    caps: DestinationCapabilitiesContext,
) -> str:
    """The column of a reflected table that `column_name` names, `column_name` normalized when
    none does"""
    return find_storage_name(column_name, storage_names, caps) or naming.normalize_path(column_name)


def _create_rename_column(
    schema: dlt.Schema, table_name: str, storage_caps: Optional[DestinationCapabilitiesContext]
) -> TRenameName:
    """Function that names a column of `table_name` as `schema` does or, with `storage_caps` of a
    reflected schema, as the destination resolves it"""
    if storage_caps is None:
        return schema.naming.normalize_path
    return functools.partial(
        _find_reflected_column,
        storage_names=list(schema.get_table_columns(table_name)),
        naming=schema.naming,
        caps=storage_caps,
    )


def rename_definitions(
    schema: dlt.Schema,
    definitions: Mapping[str, Collection[TDefinition]],
    rename: Callable[[TDefinition, TRenameName, TRenameName], TDefinition],
    storage_caps: Optional[DestinationCapabilitiesContext],
) -> Dict[str, List[TDefinition]]:
    """`definitions` per table with names of columns and tables renamed as `schema` names them.
    With `storage_caps`, columns of a reflected table are renamed as the destination resolves
    them."""
    renamed: Dict[str, List[TDefinition]] = {}
    for table_name, table_definitions in definitions.items():
        rename_column = _create_rename_column(schema, table_name, storage_caps)
        renamed[table_name] = [
            rename(definition, rename_column, schema.naming.normalize_tables_path)
            for definition in table_definitions
        ]
    return renamed


def _assign_to_schemas(
    schemas: Sequence[dlt.Schema],
    definitions: Optional[Mapping[str, Collection[TDefinition]]],
    reflected: Optional[dlt.Schema],
    caps: DestinationCapabilitiesContext,
) -> Dict[int, Dict[str, List[TDefinition]]]:
    """Definitions per table of the first schema that has the table, by the position of the
    schema in `schemas`. Definitions of tables that name the same table are merged."""
    assigned: Dict[int, Dict[str, List[TDefinition]]] = {}
    for table_name, table_definitions in (definitions or {}).items():
        for idx, schema in enumerate(schemas):
            found = find_table(schema, table_name, caps if schema is reflected else None)
            if found:
                assigned.setdefault(idx, {}).setdefault(found, []).extend(table_definitions)
                break
        else:
            known = [name for schema in schemas for name in schema.data_table_names()]
            raise ValueErrorWithKnownValues("table_name", table_name, known)
    return assigned
