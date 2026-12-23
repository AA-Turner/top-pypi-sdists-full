"""Report of one data quality run: its checks and metrics results."""

from __future__ import annotations

import datetime
import functools
import uuid
from typing import Any, Callable, Dict, List, Optional, Sequence, cast

import dlt
from dlt.common.destination.exceptions import DestinationUndefinedEntity
from dlt.common.exceptions import DltException, TerminalException
from dlt.common.pipeline import LoadInfo
from dlt.common.utils import without_none

from dlthub.data_quality.checks._reader import select_check_results
from dlthub.data_quality.metrics._reader import select_metric_values
from dlthub.data_quality.storage import (
    CHECK_DESCRIPTION_COL,
    CHECK_OUTCOME_COL,
    CHECK_SEVERITY_COL,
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
from dlthub.data_quality.typing import TCheckSeverity

OPENLINEAGE_PRODUCER = "https://github.com/dlt-hub/dlthub"
OPENLINEAGE_RUN_EVENT_SCHEMA_URL = (
    "https://openlineage.io/spec/2-0-2/OpenLineage.json#/$defs/RunEvent"
)
OPENLINEAGE_ASSERTIONS_SCHEMA_URL = (
    "https://openlineage.io/spec/facets/1-1-0/DataQualityAssertionsDatasetFacet.json"
    "#/$defs/DataQualityAssertionsDatasetFacet"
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
        """Results of failed checks of severity `error`."""
        return [row for row in self._check_rows if get_failure_severity(row) == "error"]

    @property
    def warned_checks(self) -> List[Dict[str, Any]]:
        """Results of failed checks of severity `warn`."""
        return [row for row in self._check_rows if get_failure_severity(row) == "warn"]

    @property
    def has_failed_checks(self) -> bool:
        return len(self.failed_checks) > 0

    def raise_on_failed_checks(self) -> None:
        """Raises `DataQualityChecksFailed` if any check of severity `error` failed."""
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
        if self.warned_checks:
            msg += f", {len(self.warned_checks)} warned"
        if self._check_rows:
            msg += "\n" + self.checks_report(verbosity)
        if verbosity > 0:
            msg += "\nMetrics:\n" + self.metrics_report(verbosity)
        return msg

    def __str__(self) -> str:
        return self.asstr()

    def to_openlineage_event(
        self,
        dataset: Optional[dlt.Dataset] = None,
        job_namespace: Optional[str] = None,
        job_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """OpenLineage run event of the run, with the check results of each checked table as its
        `dataQualityAssertions` input facet.

        Tables are named like in the dlt pipeline trace: the namespace is the data location of
        the destination, or its name when the location is unknown, and the name is
        `<physical dataset name>.<table name>`.

        Args:
            dataset (Optional[dlt.Dataset]): The checked dataset, by default the dataset where the
                results are stored.
            job_namespace (Optional[str]): Namespace of the job, by default the namespace of the
                checked tables.
            job_name (Optional[str]): Name of the job, by default
                `data_quality.<physical dataset name>`.

        Returns:
            Dict[str, Any]: A `COMPLETE` run event, serializable to JSON.
        """
        dataset = dataset or self.dataset
        try:
            namespace = (
                dataset.destination_client.config.data_location()
                or dataset.destination.destination_name
            )
        except ValueError:
            namespace = dataset.destination.destination_name
        physical_dataset_name = dataset.sql_client.dataset_name
        assertions_by_table: Dict[str, List[Dict[str, Any]]] = {}
        for row in self._check_rows:
            assertion = {
                "assertion": row[QUALIFIED_CHECK_NAME_COL],
                "name": row[QUALIFIED_CHECK_NAME_COL],
                "success": row[CHECK_OUTCOME_COL] == "pass",
                "severity": "warn" if row.get(CHECK_SEVERITY_COL) == "warn" else "error",
                "expected": row[CHECK_THRESHOLD_COL],
                "actual": row[CHECK_VALUE_COL],
                "description": row[CHECK_DESCRIPTION_COL],
            }
            assertions_by_table.setdefault(row[TABLE_NAME_COL], []).append(
                dict(without_none(assertion))
            )
        inputs = [
            {
                "namespace": namespace,
                "name": f"{physical_dataset_name}.{table_name}",
                "inputFacets": {
                    "dataQualityAssertions": {
                        "_producer": OPENLINEAGE_PRODUCER,
                        "_schemaURL": OPENLINEAGE_ASSERTIONS_SCHEMA_URL,
                        "assertions": assertions,
                    }
                },
            }
            for table_name, assertions in assertions_by_table.items()
        ]
        return {
            "eventType": "COMPLETE",
            "eventTime": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "producer": OPENLINEAGE_PRODUCER,
            "schemaURL": OPENLINEAGE_RUN_EVENT_SCHEMA_URL,
            # a run without loads gets a random id, not one shared by all such runs
            "run": {
                "runId": str(
                    uuid.uuid5(uuid.NAMESPACE_URL, "|".join(self.load_ids))
                    if self.load_ids
                    else uuid.uuid4()
                )
            },
            "job": {
                "namespace": job_namespace or namespace,
                "name": job_name or f"data_quality.{physical_dataset_name}",
            },
            "inputs": inputs,
            "outputs": [],
        }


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


def get_failure_severity(row: Dict[str, Any]) -> Optional[TCheckSeverity]:
    """Severity of a failed check result, `None` when the check passed. Any severity other than
    `warn`, including none in results of older versions, counts as `error`."""
    if row[CHECK_OUTCOME_COL] != "fail":
        return None
    return "warn" if row.get(CHECK_SEVERITY_COL) == "warn" else "error"


def _format_check(row: Dict[str, Any], verbosity: int = 0) -> str:
    label = "warn" if get_failure_severity(row) == "warn" else row[CHECK_OUTCOME_COL]
    line = f"[{label}] {row[TABLE_NAME_COL]}.{row[QUALIFIED_CHECK_NAME_COL]}: "
    threshold = row[CHECK_THRESHOLD_COL]
    if row[CHECK_SUCCESS_COUNT_COL] is not None:
        failed = row[ROW_COUNT_COL] - row[CHECK_SUCCESS_COUNT_COL]
        line += f"{failed} of {row[ROW_COUNT_COL]} rows failed"
        if threshold and float(threshold) > 0:
            line += f", threshold {threshold}"
    else:
        line += f"{row[CHECK_VALUE_COL]}, threshold {threshold}"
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
