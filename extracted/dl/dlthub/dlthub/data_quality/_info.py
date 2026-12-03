"""Report of one data quality run: its checks and metrics results."""

from __future__ import annotations

import functools
from typing import Any, Callable, Dict, List, Optional, Sequence, cast

import dlt
from dlt.common.destination.exceptions import DestinationUndefinedEntity
from dlt.common.exceptions import DltException, TerminalException
from dlt.common.pipeline import LoadInfo

from dlthub.data_quality.checks._reader import select_check_results
from dlthub.data_quality.metrics._reader import select_metric_values
from dlthub.data_quality.storage import (
    CHECK_DESCRIPTION_COL,
    CHECK_OUTCOME_COL,
    CHECK_SUCCESS_COUNT_COL,
    CHECK_THRESHOLD_COL,
    CHECK_VALUE_COL,
    COLUMN_NAME_COL,
    DLT_DATA_QUALITY_SCHEMA_NAME,
    METRIC_DESCRIPTION_COL,
    METRIC_NAME_COL,
    METRIC_VALUE_COL,
    QUALIFIED_CHECK_NAME_COL,
    ROW_COUNT_COL,
    TABLE_NAME_COL,
    get_declared_column_names,
)


class DataQualityChecksFailed(DltException, TerminalException):
    def __init__(self, info: DataQualityInfo) -> None:
        self.info = info
        failed_checks = info.failed_checks
        lines = "\n".join(_format_check(row) for row in failed_checks)
        super().__init__(
            f"{len(failed_checks)} data quality check(s) failed on dataset"
            f" `{info.dataset.dataset_name}`:\n{lines}"
        )


class DataQualityInfo:
    """Checks and metrics results of a data quality run, written to `dataset` by `load_ids`.

    Returned by `dq.run`. Use `from_load_info` for a pipeline that loads `data_quality_source`.
    """

    def __init__(
        self,
        dataset: dlt.Dataset,
        load_ids: Sequence[str],
        load_info: Optional[LoadInfo] = None,
    ) -> None:
        self.dataset = dataset
        """Dataset where the results are stored."""
        self.load_ids = list(load_ids)
        """Loads that wrote the results."""
        self.load_info = load_info

    @classmethod
    def from_load_info(
        cls, load_info: LoadInfo, dataset: Optional[dlt.Dataset] = None
    ) -> DataQualityInfo:
        """Creates a report of the data quality results loaded by `load_info`.

        Args:
            load_info (LoadInfo): Info of a load that included `data_quality_source` results.
            dataset (Optional[dlt.Dataset]): Dataset where the results were loaded. By default the
                dataset of the pipeline of `load_info`.

        Returns:
            DataQualityInfo: Report of the data quality results of the load.

        Raises:
            ValueError: If `load_info` has no data quality results.
        """
        load_ids = _get_data_quality_load_ids(load_info)
        if not load_ids:
            raise ValueError(
                f"Load info of pipeline `{load_info.pipeline.pipeline_name}` has no load package"
                f" of schema `{DLT_DATA_QUALITY_SCHEMA_NAME}` with data quality results."
            )
        if dataset is None:
            dataset = cast(dlt.Pipeline, load_info.pipeline).dataset()
        return cls(dataset, load_ids, load_info)

    @property
    def checks(self) -> dlt.Relation:
        """Checks results of the run, see `read_check` for the columns."""
        return select_check_results(self.dataset, load_ids=self.load_ids)

    @property
    def metrics(self) -> dlt.Relation:
        """Metric values of the run, see `read_metrics` for the columns."""
        return select_metric_values(self.dataset, load_ids=self.load_ids)

    @functools.cached_property
    def _check_rows(self) -> List[Dict[str, Any]]:
        return sorted(
            _fetch_rows(lambda: self.checks),
            key=lambda row: (
                row[CHECK_OUTCOME_COL] != "fail",
                row[TABLE_NAME_COL] or "",
                row[QUALIFIED_CHECK_NAME_COL],
            ),
        )

    @property
    def failed_checks(self) -> List[Dict[str, Any]]:
        """Results of failed checks."""
        return [row for row in self._check_rows if row[CHECK_OUTCOME_COL] == "fail"]

    @property
    def has_failed_checks(self) -> bool:
        return len(self.failed_checks) > 0

    def raise_on_failed_checks(self) -> None:
        """Raises `DataQualityChecksFailed` if any check failed."""
        if self.has_failed_checks:
            raise DataQualityChecksFailed(self)

    def checks_report(self, verbosity: int = 0) -> str:
        """One line per check result, failed checks first. Adds descriptions when `verbosity`
        is above 0."""
        return "\n".join(_format_check(row, verbosity) for row in self._check_rows)

    def metrics_report(self, verbosity: int = 0) -> str:
        """One line per metric value. Adds descriptions when `verbosity` is above 0."""
        rows = sorted(
            _fetch_rows(lambda: self.metrics),
            key=lambda row: (
                row[TABLE_NAME_COL] or "",
                row[COLUMN_NAME_COL] or "",
                row[METRIC_NAME_COL],
            ),
        )
        return "\n".join(_format_metric(row, verbosity) for row in rows)

    def asstr(self, verbosity: int = 0) -> str:
        """Checks report and, with `verbosity` above 0, descriptions and metrics report."""
        msg = (
            f"Data quality results of {len(self._check_rows)} check(s) in dataset"
            f" {self.dataset.dataset_name}, {len(self.failed_checks)} failed"
        )
        if self._check_rows:
            msg += "\n" + self.checks_report(verbosity)
        if verbosity > 0:
            msg += "\nMetrics:\n" + self.metrics_report(verbosity)
        return msg

    def __str__(self) -> str:
        return self.asstr()


def _get_data_quality_load_ids(load_info: LoadInfo) -> List[str]:
    return [
        package.load_id
        for package in load_info.load_packages
        if package.schema_name == DLT_DATA_QUALITY_SCHEMA_NAME
    ]


def _fetch_rows(read: Callable[[], dlt.Relation]) -> List[Dict[str, Any]]:
    """Rows of the relation returned by `read`, none if its results table was not created."""
    try:
        relation = read()
        names = get_declared_column_names(
            relation.dataset.schema.naming, relation.sqlglot_expression.named_selects
        )
        return [dict(zip(names, row)) for row in relation.fetchall()]
    except DestinationUndefinedEntity:
        return []


def _format_check(row: Dict[str, Any], verbosity: int = 0) -> str:
    line = f"[{row[CHECK_OUTCOME_COL]}] {row[TABLE_NAME_COL]}.{row[QUALIFIED_CHECK_NAME_COL]}: "
    if row[CHECK_SUCCESS_COUNT_COL] is not None:
        line += f"{row[CHECK_VALUE_COL]} of {row[ROW_COUNT_COL]} rows failed"
    else:
        line += f"{row[CHECK_VALUE_COL]}, threshold {row[CHECK_THRESHOLD_COL]}"
    return _add_description(line, row[CHECK_DESCRIPTION_COL], verbosity)


def _format_metric(row: Dict[str, Any], verbosity: int = 0) -> str:
    path = ".".join(
        name for name in (row[TABLE_NAME_COL], row[COLUMN_NAME_COL], row[METRIC_NAME_COL]) if name
    )
    value = next(
        (v for k, v in row.items() if k.startswith(METRIC_VALUE_COL) and v is not None), None
    )
    return _add_description(f"{path} = {value}", row[METRIC_DESCRIPTION_COL], verbosity)


def _add_description(line: str, description: Optional[str], verbosity: int) -> str:
    if verbosity > 0 and description:
        return f"{line}\n    {description}"
    return line
