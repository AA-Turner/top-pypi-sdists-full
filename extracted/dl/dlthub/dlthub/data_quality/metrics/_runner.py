from __future__ import annotations

import functools
from collections.abc import Sequence
from typing import Any, List, Mapping, Optional, Tuple, Union

import dlt
from dlt.common.pipeline import LoadInfo
from dlt.common.warnings import deprecated
from dlt.extract import DltResource

from dlthub.common.warnings import Dlt133DeprecationWarning
from dlthub.data_quality._pipeline import run_dq_source
from dlthub.data_quality._runner import (
    compute_metrics,
    data_quality_resources,
    data_quality_source,
)
from dlthub.data_quality.storage import dq_schema
from dlthub.data_quality.typing import TSourceMetricsDefinitions, TMetricsResult
from dlthub.data_quality.metrics._base import (
    ColumnMetricDefinition,
    TableMetricDefinition,
    TTableMetricDefinition,
)
from dlthub.data_quality.metrics._definitions import flatten_metric_definitions


def compute_table_metrics(
    dataset: dlt.Dataset,
    table_name: str,
    *,
    column_metrics: Mapping[str, Sequence[ColumnMetricDefinition]],
    table_metrics: Sequence[TableMetricDefinition],
) -> List[TMetricsResult]:
    """Computes column and table metrics of `table_name` in a single scan of the table.

    Raises:
        UnsupportedMeasureException: If any of the metrics can't be computed on the destination.
    """
    metric_defs: List[Tuple[Optional[str], TTableMetricDefinition]] = [
        (column_name, metric_def)
        for column_name, metric_defs in column_metrics.items()
        for metric_def in metric_defs
    ]
    metric_defs.extend((None, metric_def) for metric_def in table_metrics)
    return compute_metrics(dataset, table_name, metric_defs)


@dlt.source(schema=dq_schema())
@deprecated(
    "`data_quality_metrics` is deprecated, use `data_quality_source`. It computes metrics and"
    " checks in one run, so a metric that a check uses is computed and stored once."
    " `data_quality_source(dataset, include_checks=False)` computes only metrics",
    category=Dlt133DeprecationWarning,
)
def data_quality_metrics(
    dataset: dlt.Dataset,
    *,
    metrics_definitions: TSourceMetricsDefinitions | None = None,
) -> List[DltResource]:
    metrics, dataset_metrics = (
        flatten_metric_definitions(metrics_definitions)
        if metrics_definitions is not None
        else (None, None)
    )
    return data_quality_resources(
        dataset,
        metrics=metrics,
        dataset_metrics=dataset_metrics,
        include_checks=False,
        include_registered=metrics_definitions is None,
    )


@functools.singledispatch
def run_metrics(obj: Any, **kwargs: Any) -> LoadInfo:
    raise NotImplementedError(
        f"No implementation of `run_metrics` found for type `{type(obj).__name__}`"
    )


@run_metrics.register(dlt.Pipeline)
def run_metrics__pipeline(
    obj: dlt.Pipeline,
    *,
    metrics_definitions: TSourceMetricsDefinitions | None = None,
) -> LoadInfo:
    """Execute the metrics against the dataset produced by the input `dlt.Pipeline`
    and write metrics results to it.
    """
    return _run_definitions(obj, metrics_definitions)


@run_metrics.register(dlt.Dataset)
def run_metrics__dataset(
    obj: dlt.Dataset,
    *,
    metrics_definitions: TSourceMetricsDefinitions | None = None,
) -> LoadInfo:
    """Execute the metrics against the input `dlt.Dataset` and write metrics results to it."""
    return _run_definitions(obj, metrics_definitions)


run_metrics = deprecated(
    "`run_metrics` is deprecated, use `dq.run()`. It computes metrics and checks in one run, so"
    " a metric that a check uses is computed and stored once. `dq.run(obj, include_checks=False)`"
    " computes only metrics",
    category=Dlt133DeprecationWarning,
)(run_metrics)


def _run_definitions(
    obj: Union[dlt.Pipeline, dlt.Dataset], metrics_definitions: Optional[TSourceMetricsDefinitions]
) -> LoadInfo:
    """Runs only `metrics_definitions` when passed, else the registered metrics"""
    metrics, dataset_metrics = (
        flatten_metric_definitions(metrics_definitions)
        if metrics_definitions is not None
        else (None, None)
    )
    if isinstance(obj, dlt.Pipeline):
        dataset, staging = obj.dataset(), obj.staging
    else:
        dataset, staging = obj, None
    source = data_quality_source(
        dataset,
        metrics=metrics,
        dataset_metrics=dataset_metrics,
        include_checks=False,
        include_registered=metrics_definitions is None,
    )
    # like older versions, a run with nothing to compute loads an empty package
    return run_dq_source(dataset, source, staging=staging)
