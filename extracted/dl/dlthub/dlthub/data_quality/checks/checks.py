"""Off-the-shelf data quality checks"""

from __future__ import annotations

import datetime
from collections.abc import Collection
from typing import Any, List, Literal, Optional, Sequence, Tuple, Union, get_args

import sqlglot
from dlt.common.exceptions import ValueErrorWithKnownValues
from dlt.common.schema import Schema
from dlt.common.schema.typing import TTableReference
from dlt.common.time import ensure_datetime_in_tz
from sqlglot import exp as sge
from sqlglot.errors import ParseError

from dlthub.data_quality._engine import MeasureContext
from dlthub.data_quality.checks._base import (
    CheckContext,
    CheckEvaluation,
    LazyCheck,
    RowCheck,
    build_check_options,
)
from dlthub.data_quality.metrics import column as column_metrics
from dlthub.data_quality.metrics import table as table_metrics
from dlthub.data_quality.metrics._base import (
    RowCountMetric,
    _BaseMetricDefinition,
    format_description,
)
from dlthub.data_quality.typing import TCheckSeverity


__all__ = (
    "is_unique",
    "is_in",
    "is_not_null",
    "is_primary_key",
    "case",
    "freshness",
    "references",
)

TFreshnessReference = Literal["load_package_timestamp", "now"]


class is_unique(RowCheck):
    """Check that non-null values of `{column}` are unique."""

    version: int = 1

    def __init__(
        self,
        column: str,
        *,
        threshold: Optional[float] = None,
        severity: Optional[TCheckSeverity] = None,
        name: Optional[str] = None,
    ) -> None:
        self._arguments = dict(column=column, **build_check_options(threshold, severity, name))

    def metrics(self) -> Sequence[RowCountMetric]:
        return (column_metrics.duplicate_count(self.arguments["column"]),)


class is_not_null(RowCheck):
    """Check that `{column}` has no null values."""

    version: int = 1

    def __init__(
        self,
        column: str,
        *,
        threshold: Optional[float] = None,
        severity: Optional[TCheckSeverity] = None,
        name: Optional[str] = None,
    ) -> None:
        self._arguments = dict(column=column, **build_check_options(threshold, severity, name))

    def metrics(self) -> Sequence[RowCountMetric]:
        return (column_metrics.null_count(self.arguments["column"]),)


class is_primary_key(RowCheck):
    """Check that `{columns}` have no null values and their combined values are unique."""

    version: int = 1

    def __init__(
        self,
        columns: str | Sequence[str],
        *,
        threshold: Optional[float] = None,
        severity: Optional[TCheckSeverity] = None,
        name: Optional[str] = None,
    ) -> None:
        if isinstance(columns, str):
            columns = [columns]
        self._arguments = dict(
            columns=list(columns), **build_check_options(threshold, severity, name)
        )

    def metrics(self) -> Sequence[RowCountMetric]:
        columns = self.arguments["columns"]
        if len(columns) == 1:
            # the same metrics as `is_not_null` and `is_unique` on the column
            return (
                column_metrics.duplicate_count(columns[0]),
                column_metrics.null_count(columns[0]),
            )
        return (table_metrics.duplicate_count(columns), table_metrics.null_count(columns))


class is_in(RowCheck):
    """Check if `{column}` values are IN `{values}`."""

    version: int = 1

    # use more specific type annotation than `Any`
    def __init__(
        self,
        column: str,
        values: Collection[Any],
        true_is_success: bool = True,
        *,
        threshold: Optional[float] = None,
        severity: Optional[TCheckSeverity] = None,
        name: Optional[str] = None,
    ):
        if not values:
            raise ValueError("`values` of `is_in` check must not be empty.")
        if isinstance(values, (set, frozenset)):
            # keep check arguments serializable and deterministic in schema hints
            values = sorted(values, key=repr)
        self._arguments = dict(
            column=column,
            values=list(values),
            true_is_success=true_is_success,
            **build_check_options(threshold, severity, name),
        )

    @property
    def qualified_name(self) -> str:
        # one `is_in` per column by default, `name` tells apart more of them
        return str(self.arguments.get("name") or f"{self.arguments['column']}__is_in")

    def metrics(self) -> Sequence[RowCountMetric]:
        column, values = self.arguments["column"], self.arguments["values"]
        if self.arguments["true_is_success"]:
            invalid = column_metrics.invalid_count(column, valid_values=values)
            if None in values:
                return (invalid,)
        else:
            invalid = column_metrics.invalid_count(column, invalid_values=values)
        # nulls fail unless they are listed as valid
        return (invalid, column_metrics.null_count(column))


class case(RowCheck):
    """Check that `{condition}` is true for every row."""

    version: int = 1

    def __init__(
        self,
        condition: str,
        true_is_success: bool = True,
        name: Optional[str] = None,
        *,
        threshold: Optional[float] = None,
        severity: Optional[TCheckSeverity] = None,
    ) -> None:
        """Checks a SQL `condition` in the destination dialect on every row.

        Args:
            condition (str): SQL condition, true for rows that succeed.
            true_is_success (bool): When `False`, rows for which `condition` is true fail.
            name (Optional[str]): Qualified name of the check. By default the columns of
                `condition` and its operator ie. `amount__case__GT` for `amount > 0`. Set it to
                tell apart checks on the same columns with the same operator.
            threshold (Optional[float]): Share of rows that may fail, from 0 to 1. 0 by default.
            severity (Optional[TCheckSeverity]): `error` (default) or `warn`.
        """
        self._arguments = dict(
            condition=condition,
            true_is_success=true_is_success,
            **build_check_options(threshold, severity, name),
        )

    @property
    def description(self) -> str:
        template = (
            self.__doc__
            if self.arguments["true_is_success"]
            else "Check that `{condition}` is false for every row."
        )
        return format_description(template, **self.arguments)

    @property
    def qualified_name(self) -> str:
        if self.arguments.get("name"):
            return str(self.arguments["name"])
        condition = self.arguments["condition"]
        try:
            parsed = sqlglot.parse_one(condition)
        except ParseError:
            # parses only in the destination dialect ie. with backtick quoted identifiers
            digest = table_metrics.build_condition_digest(
                condition, self.arguments["true_is_success"]
            )
            return f"case__{digest}"
        # columns in the order of the condition and its operator, names of dlthub 0.32
        columns = [str(column) for column in parsed.find_all(sge.Column)]
        return "__".join([*columns, "case", type(parsed).__name__])

    def metrics(self) -> Sequence[RowCountMetric]:
        return (
            table_metrics.failed_rows(
                self.arguments["condition"],
                self.arguments["true_is_success"],
                name=self.qualified_name,
            ),
        )


class references(LazyCheck):
    """Check that keys of the references selected by `{columns}` have a match in the other table,
    as the cardinality of each reference requires."""

    version: int = 1

    def __init__(
        self,
        columns: Optional[Union[str, Sequence[str]]] = None,
        foreign: bool = False,
        *,
        threshold: Optional[float] = None,
        severity: Optional[TCheckSeverity] = None,
    ) -> None:
        """Checks references declared with the `references` table hint.

        A reference from a table to a referenced table has a cardinality `X_to_Y`: X rows of the
        table per referenced row and Y referenced rows per row of the table. An end `one` means
        exactly one, so the rows on the other end must have a match: `many_to_one` (the
        default) checks rows of the table, `one_to_many` checks referenced rows and `one_to_one`
        checks both. Each direction runs as a check on the table whose rows it checks.

        Args:
            columns (Optional[Union[str, Sequence[str]]]): Selects references made only of these
                columns. All references when not passed.
            foreign (bool): Selects references that other tables declare to this table instead
                of the references this table declares. `columns` are then referenced columns.
            threshold (Optional[float]): Share of rows without a match that may fail, from 0 to
                1. 0 by default.
            severity (Optional[TCheckSeverity]): `error` (default) or `warn`.
        """
        if isinstance(columns, str):
            columns = [columns]
        self._arguments = dict(
            columns=list(columns) if columns else None,
            foreign=foreign,
            **build_check_options(threshold, severity),
        )

    @property
    def qualified_name(self) -> str:
        return "__".join([
            *(self.arguments["columns"] or []),
            self.name,
            *(["foreign"] if self.arguments["foreign"] else []),
        ])

    def metrics(self) -> Sequence[_BaseMetricDefinition]:
        raise ValueError(f"Check `{self.qualified_name}` must be bound to a schema to run.")

    def evaluate(self, values: Sequence[Any], ctx: CheckContext) -> CheckEvaluation:
        raise ValueError(f"Check `{self.qualified_name}` must be bound to a schema to run.")

    def predicate(self, ctx: MeasureContext) -> sge.Expression:
        raise ValueError(f"Check `{self.qualified_name}` must be bound to a schema to run.")

    def bind(self, schema: Schema, table_name: str) -> Sequence[Tuple[str, LazyCheck]]:
        if table_name not in schema.tables:
            raise ValueErrorWithKnownValues("table_name", table_name, list(schema.tables))
        columns = self.arguments["columns"]
        listed = {schema.naming.normalize_path(name) for name in columns} if columns else None
        candidates = self._get_candidates(schema, table_name)
        selected = [
            (declaring_table, reference)
            for declaring_table, reference in candidates
            if listed is None
            or set(
                reference["referenced_columns"]
                if self.arguments["foreign"]
                else reference["columns"]
            )
            <= listed
        ]
        if not selected:
            available = ", ".join(_describe_reference(*candidate) for candidate in candidates)
            raise ValueError(
                f"Check `{self.qualified_name}` on table `{table_name}` selects no reference."
                f" Available references: {available or 'none'}."
            )
        threshold, severity = self.arguments.get("threshold"), self.arguments.get("severity")
        bound: List[Tuple[str, LazyCheck]] = []
        for declaring_table, reference in selected:
            x_end, y_end = get_cardinality_ends(reference)
            if y_end == "one":
                bound.append((
                    declaring_table,
                    _table_reference(
                        reference["columns"],
                        reference["referenced_table"],
                        reference["referenced_columns"],
                        threshold=threshold,
                        severity=severity,
                    ),
                ))
            if x_end == "one":
                bound.append((
                    reference["referenced_table"],
                    _table_reference(
                        reference["referenced_columns"],
                        declaring_table,
                        reference["columns"],
                        threshold=threshold,
                        severity=severity,
                    ),
                ))
        if not bound:
            described = ", ".join(_describe_reference(*reference) for reference in selected)
            raise ValueError(
                f"Check `{self.qualified_name}` on table `{table_name}` selects references that"
                f" do not require a match: {described}. Only the `one` end of a cardinality does."
            )
        return bound

    def _get_candidates(self, schema: Schema, table_name: str) -> List[Tuple[str, TTableReference]]:
        """References declared on `table_name` or, for `foreign`, declared to it, with the tables
        that declare them"""
        if not self.arguments["foreign"]:
            return [
                (table_name, reference)
                for reference in schema.tables[table_name].get("references") or []
            ]
        return [
            (declaring_table, reference)
            for declaring_table, table_schema in schema.tables.items()
            for reference in table_schema.get("references") or []
            if reference["referenced_table"] == table_name
        ]


class _table_reference(RowCheck):
    """Check that `{columns}` have a match in `{other_columns}` of `{other_table}`."""

    version: int = 1

    def __init__(
        self,
        columns: Sequence[str],
        other_table: str,
        other_columns: Sequence[str],
        *,
        threshold: Optional[float] = None,
        severity: Optional[TCheckSeverity] = None,
    ) -> None:
        self._arguments = dict(
            columns=list(columns),
            other_table=other_table,
            other_columns=list(other_columns),
            **build_check_options(threshold, severity),
        )

    @property
    def qualified_name(self) -> str:
        return "__".join([*self.arguments["columns"], "references", self.arguments["other_table"]])

    def metrics(self) -> Sequence[RowCountMetric]:
        return (
            table_metrics.unmatched_count(
                self.arguments["columns"],
                self.arguments["other_table"],
                self.arguments["other_columns"],
            ),
        )


def get_cardinality_ends(reference: TTableReference) -> Tuple[str, str]:
    """Ends X and Y of the `X_to_Y` cardinality of `reference`: X rows of the declaring table per
    referenced row and Y referenced rows per row of the declaring table. `many_to_one` when not
    set."""
    x_end, y_end = (reference.get("cardinality") or "many_to_one").split("_to_")
    return x_end, y_end


def requires_match(reference: TTableReference) -> bool:
    """True when rows on one end of `reference` must have a match on the other end"""
    return "one" in get_cardinality_ends(reference)


def _describe_reference(declaring_table: str, reference: TTableReference) -> str:
    return (
        f"{declaring_table}({', '.join(reference['columns'])}) ->"
        f" {reference['referenced_table']}({', '.join(reference['referenced_columns'])})"
        f" {reference.get('cardinality') or 'many_to_one'}"
    )


class freshness(LazyCheck):
    """Check that the latest value of `{column}` is at most `{max_age}` seconds older than
    `{reference}`."""

    version: int = 1

    def __init__(
        self,
        column: str,
        max_age: Union[datetime.timedelta, float],
        *,
        reference: TFreshnessReference = "load_package_timestamp",
        name: Optional[str] = None,
        severity: Optional[TCheckSeverity] = None,
    ) -> None:
        """Checks that `column` has data not older than `max_age`.

        Args:
            column (str): A `timestamp` or `date` column, ie. the time a record was updated.
            max_age (Union[datetime.timedelta, float]): Maximum age of the latest value, a
                number is in seconds.
            reference (TFreshnessReference): Time the age is measured at:
                `load_package_timestamp` is the creation time of the load package that stores
                the results, `now` is the time the check runs.
            name (Optional[str]): Qualified name of the check, by default `<column>__freshness`.
            severity (Optional[TCheckSeverity]): `error` (default) or `warn`.
        """
        if reference not in get_args(TFreshnessReference):
            raise ValueErrorWithKnownValues("reference", reference, get_args(TFreshnessReference))
        if isinstance(max_age, datetime.timedelta):
            max_age = max_age.total_seconds()
        self._arguments = dict(
            column=column,
            max_age=float(max_age),
            reference=reference,
            **build_check_options(severity=severity, name=name),
        )

    @property
    def qualified_name(self) -> str:
        return str(self.arguments.get("name") or f"{self.arguments['column']}__freshness")

    def metrics(self) -> Sequence[_BaseMetricDefinition]:
        return (column_metrics.maximum(self.arguments["column"]),)

    def bind(self, schema: Schema, table_name: str) -> Sequence[Tuple[str, LazyCheck]]:
        if table_name not in schema.tables:
            raise ValueErrorWithKnownValues("table_name", table_name, list(schema.tables))
        columns = schema.get_table_columns(table_name)
        column = self.arguments["column"]
        column_name = schema.naming.normalize_path(column)
        if column_name not in columns:
            raise ValueErrorWithKnownValues("column", column, list(columns))
        data_type = columns[column_name].get("data_type")
        if data_type not in ("timestamp", "date"):
            raise ValueError(
                f"`freshness` needs a `timestamp` or `date` column. Column `{column}` of table"
                f" `{table_name}` is `{data_type}`."
            )
        return ((table_name, self),)

    def evaluate(self, values: Sequence[Any], ctx: CheckContext) -> CheckEvaluation:
        (value,) = values
        threshold = self.arguments["max_age"]
        if value is None:
            return CheckEvaluation(None, threshold, "fail", "double")
        latest = ensure_datetime_in_tz(value, datetime.timezone.utc)
        age = (self._reference_time(ctx) - latest).total_seconds()
        return CheckEvaluation(age, threshold, "pass" if age <= threshold else "fail", "double")

    def _reference_time(self, ctx: CheckContext) -> datetime.datetime:
        if (
            self.arguments["reference"] == "load_package_timestamp"
            and ctx.load_package_created_at is not None
        ):
            return ensure_datetime_in_tz(ctx.load_package_created_at, datetime.timezone.utc)
        return datetime.datetime.now(datetime.timezone.utc)
