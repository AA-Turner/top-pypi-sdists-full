from __future__ import annotations

import functools
from collections.abc import Collection, Mapping
from typing import Any, Dict, List, Optional, Sequence, Tuple, overload
from typing_extensions import Self

import dlt
from dlt.common.destination import AnyDestination, DestinationCapabilitiesContext
from dlt.common.exceptions import ValueErrorWithKnownValues
from dlt.common.pipeline import LoadInfo
from dlt.common.warnings import deprecated
from dlt.extract import DltResource
from sqlglot import exp as sge

from dlthub.common.naming import find_storage_name
from dlthub.common.warnings import Dlt133DeprecationWarning
from dlthub.common.license.decorators import require_license
from dlthub.data_quality import _engine
from dlthub.data_quality._pipeline import run_dq_source
from dlthub.data_quality._runner import (
    find_table,
    get_storage_dataset_name,
    reflect_tables,
    rename_definitions,
    compute_table_quality,
    data_quality_resources,
    data_quality_source,
)
from dlthub.data_quality.storage import dq_schema
from dlthub.data_quality.checks._base import LazyCheck, bind_checks, ensure_unique_names
from dlthub.data_quality.checks._definitions import ensure_check_columns, rename_check
from dlthub.data_quality.typing import TMetricsResult, TSourceChecksDefinitions


_SUCCESS_FLAG_COL = "_dq_success"


# TODO chose better name
class CheckSuite:
    def __init__(self, dataset: dlt.Dataset, *, checks: dict[str, Sequence[LazyCheck]]) -> None:
        self.dataset = dataset
        self._checks: dict[str, list[LazyCheck]] = {}
        self._reflected_datasets: Dict[str, dlt.Dataset] = {}
        """Datasets of tables that dlt did not load, by the name the destination stores"""
        for table_name, table_checks in checks.items():
            self.add_checks(table_name=table_name, checks=table_checks)

    @property
    def checks(self) -> dict[str, list[LazyCheck]]:
        """Get all registered checks per table."""
        return self._checks

    def add_checks(self, table_name: str, checks: Sequence[LazyCheck]) -> Self:
        """Add checks for a specific table to the CheckSuite. A table that no schema of the
        dataset has is read from the destination, like in `dq.run`."""
        caps = self.dataset.destination.capabilities()
        storage_caps: Optional[DestinationCapabilitiesContext] = None
        normalized_name = self.dataset.schema.naming.normalize_tables_path(table_name)
        if normalized_name in self.dataset.tables:
            table_name = normalized_name
            schema = self.dataset.find_table_schema(table_name)
        else:
            reflected = reflect_tables(self.dataset, self.dataset.schemas, [table_name], caps)
            stored_name = find_table(reflected, table_name, caps) if reflected else None
            if reflected is None or stored_name is None:
                raise ValueErrorWithKnownValues("table_name", table_name, self.dataset.tables)
            table_name, schema, storage_caps = stored_name, reflected, caps
            self._reflected_datasets[table_name] = dlt.dataset(
                self.dataset.destination,
                get_storage_dataset_name(self.dataset, caps),
                schema=reflected,
            )

        checks = rename_definitions(schema, {table_name: checks}, rename_check, storage_caps)[
            table_name
        ]
        ensure_unique_names([*self.checks.get(table_name, []), *checks], table_name)
        # checks may run on other tables of the schema of the table, a check bound from several
        # declarations runs once
        for bound_table_name, bound_checks in bind_checks(schema, {table_name: checks}).items():
            table_checks = {
                check.qualified_name: check for check in self.checks.get(bound_table_name, [])
            }
            for check in bound_checks:
                ensure_check_columns(check, schema, bound_table_name)
                table_checks[check.qualified_name] = check
            self._checks[bound_table_name] = list(table_checks.values())
        return self

    def get_successes(self, table_name: str, check: str) -> dlt.Relation:
        """Retrieve records that succeeded the row-level check specified by (table_name, check)"""
        return self._records(table_name, check, succeeded=True)

    def get_failures(self, table_name: str, check: str) -> dlt.Relation:
        """Retrieve records that failed the row-level check specified by (table_name, check)"""
        return self._records(table_name, check, succeeded=False)

    def _records(self, table_name: str, check_name: str, *, succeeded: bool) -> dlt.Relation:
        dataset = self.dataset
        stored_name = find_storage_name(
            table_name, list(self._reflected_datasets), self.dataset.destination.capabilities()
        )
        if stored_name:
            table_name, dataset = stored_name, self._reflected_datasets[stored_name]
        else:
            table_name = self.dataset.schema.naming.normalize_tables_path(table_name)
        table_checks = self._checks.get(table_name, [])
        check = next((c for c in table_checks if c.qualified_name == check_name), None)
        if check is None:
            raise ValueErrorWithKnownValues(
                "check", check_name, [c.qualified_name for c in table_checks]
            )
        relation = dataset.table(table_name)
        ctx = _engine.MeasureContext(relation)
        success_flag = _engine.build_success_flag(check.predicate(ctx))
        rows = _engine.build_row_level_query(relation, [(_SUCCESS_FLAG_COL, success_flag)])
        query = (
            sge.select(*(sge.column(name) for name in relation.columns))
            .from_(rows.subquery("_dq_rows"))
            .where(
                sge.EQ(
                    this=sge.column(_SUCCESS_FLAG_COL),
                    expression=sge.Literal.number(int(succeeded)),
                )
            )
        )
        return dataset.query(query)


# type overloads for run_checks to preserve signatures for type checkers
@overload
def run_checks(
    obj: dlt.Pipeline, *, checks: Optional[Mapping[str, Collection[LazyCheck]]] = None
) -> LoadInfo: ...


@overload
def run_checks(
    obj: dlt.Dataset, *, checks: Optional[Mapping[str, Collection[LazyCheck]]] = None
) -> LoadInfo: ...


@require_license("dlthub.data_quality")
def run_checks(
    obj: Any, *, checks: Optional[Mapping[str, Collection[LazyCheck]]] = None, **kwargs: Any
) -> LoadInfo:
    """Execute the checks and write results to a `dlt.Dataset`."""
    raise NotImplementedError(
        f"No implementation of `run_checks` found for type `{type(obj).__name__}`"
    )


# export overloaded run_checks, keep dispatch for register
run_checks = run_checks_ = functools.singledispatch(run_checks)  # type: ignore[assignment]


@run_checks_.register(dlt.Pipeline)
@require_license("dlthub.data_quality")
def run_checks__pipeline(
    obj: dlt.Pipeline, *, checks: Optional[Mapping[str, Collection[LazyCheck]]] = None
) -> LoadInfo:
    """Execute the checks against the dataset produced by the input `dlt.Pipeline`
    and write checks results to it. Without `checks`, runs the checks registered with
    `with_checks` on the pipeline resources.
    """
    return _run_checks(obj.dataset(), checks, staging=obj.staging)


@run_checks_.register(dlt.Dataset)
@require_license("dlthub.data_quality")
def run_checks__dataset(
    obj: dlt.Dataset, *, checks: Optional[Mapping[str, Collection[LazyCheck]]] = None
) -> LoadInfo:
    """Execute the checks against the input `dlt.Dataset` and write checks results to it.
    Without `checks`, runs the checks registered with `with_checks` in the dataset schema.
    """
    return _run_checks(obj, checks)


def _run_checks(
    dataset: dlt.Dataset,
    checks: Optional[Mapping[str, Collection[LazyCheck]]],
    staging: Optional[AnyDestination] = None,
) -> LoadInfo:
    source = data_quality_source(
        dataset, checks=checks, include_metrics=False, include_registered=checks is None
    )
    # like older versions, a run with nothing to compute loads an empty package
    return run_dq_source(dataset, source, staging=staging)


run_checks = deprecated(  # type: ignore[assignment]
    "`run_checks` is deprecated, use `dq.run()`. It computes metrics and checks in one run, so"
    " a metric that a check uses is computed and stored once. `dq.run(obj, include_metrics=False)`"
    " runs only checks",
    category=Dlt133DeprecationWarning,
)(run_checks_)


def compute_table_checks(
    dataset: dlt.Dataset, table_name: str, checks: Collection[LazyCheck]
) -> Tuple[List[Dict[str, Any]], List[TMetricsResult]]:
    """Computes `checks` on `table_name` in a single scan. Returns rows of the checks results
    table and the metrics the checks were evaluated on."""
    return compute_table_quality(dataset, table_name, checks=checks)


@dlt.source(schema=dq_schema())
@deprecated(
    "`data_quality_checks` is deprecated, use `data_quality_source`. It computes metrics and"
    " checks in one run, so a metric that a check uses is computed and stored once."
    " `data_quality_source(dataset, include_metrics=False)` runs only checks",
    category=Dlt133DeprecationWarning,
)
def data_quality_checks(
    dataset: dlt.Dataset,
    *,
    checks_definitions: TSourceChecksDefinitions | None = None,
) -> List[DltResource]:
    return data_quality_resources(
        dataset,
        checks=checks_definitions["tables"] if checks_definitions is not None else None,
        include_metrics=False,
        include_registered=checks_definitions is None,
    )
