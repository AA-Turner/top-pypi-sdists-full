from __future__ import annotations

import abc
import dataclasses
import datetime
from collections.abc import Collection, Mapping, Sequence
from typing import Any, Dict, List, NamedTuple, Optional, Tuple, cast, get_args

from dlt.common.data_types import TDataType
from dlt.common.exceptions import ValueErrorWithKnownValues
from dlt.common.schema import Schema
from dlt.common.utils import digest128, simple_repr, without_none
from sqlglot import exp as sge

from dlthub.data_quality._engine import MeasureContext
from dlthub.data_quality.metrics._base import (
    RowCountMetric,
    _BaseMetricDefinition,
    format_description,
)
from dlthub.data_quality.typing import TCheckOutcome, TCheckSeverity

CHECK_OPTIONS = ("threshold", "severity", "name")
"""Arguments that set the threshold, severity and name of a check, left out of its default
qualified name"""


@dataclasses.dataclass(frozen=True)
class CheckContext:
    """Table a check is evaluated on"""

    table_name: str
    load_package_created_at: Optional[datetime.datetime]
    """Creation time of the load package that stores the results, the current time outside of a
    pipeline run"""
    row_count: Optional[int]


class CheckEvaluation(NamedTuple):
    check_value: Any
    """Value compared with `threshold`"""
    threshold: Any
    outcome: TCheckOutcome
    data_type: TDataType
    """dlt data type of `check_value` and `threshold`"""


class _BaseCheck(abc.ABC):
    @property
    @abc.abstractmethod
    def name(cls) -> str:
        """Name of the check"""

    @property
    @abc.abstractmethod
    def description(self) -> str:
        """Description of the check"""

    @property
    @abc.abstractmethod
    def parameters(self) -> Sequence[str]:
        """Parameters used by the check"""

    @property
    @abc.abstractmethod
    def qualified_name(self) -> str:
        """Name that uniquely identifies a check.

        This typically involves namespacing `{check_name}.{param1_value}.{param2_value}`,
        and can include some check parameters.
        """


class LazyCheck(_BaseCheck):
    """A check evaluated on metrics of a table. Checks on rows subclass `RowCheck`."""

    @abc.abstractmethod
    def __init__(self, **kwargs: Any):
        """Initialize the check with the given arguments"""
        self._arguments = without_none(kwargs)

    @property
    def name(self) -> str:
        return self.__class__.__name__

    @property
    def description(self) -> str:
        return format_description(self.__doc__, **self.arguments)

    @property
    def parameters(self) -> Sequence[str]:
        return tuple(
            [k for k in self.__init__.__annotations__.keys() if k != "return"]  # type: ignore[misc]
        )

    @property
    def arguments(self) -> Mapping[str, Any]:
        return self._arguments

    @property
    def severity(self) -> TCheckSeverity:
        return cast(TCheckSeverity, self.arguments.get("severity", "error"))

    # TODO instead of qualitied name, we can hash the check name and arguments deduplicate them
    # `qualified_name` can be explicitly set by user for readability / uniqueness

    @property
    def qualified_name(self) -> str:
        if self.arguments.get("name"):
            return str(self.arguments["name"])
        qualified = self.name
        for key in sorted(self.parameters):
            if key in CHECK_OPTIONS:
                continue
            argument = self.arguments[key]
            # use `column` value as prefix instead of suffix
            if key == "column":
                qualified = argument + f"__{qualified}"
                continue

            if not isinstance(argument, str) and isinstance(argument, Sequence):
                argument = "_".join(argument)

            qualified += f"__{argument}"

        return qualified

    @abc.abstractmethod
    def metrics(self) -> Sequence[_BaseMetricDefinition]:
        """Metrics the check is evaluated on, the first one is stored with the check result"""

    @abc.abstractmethod
    def evaluate(self, values: Sequence[Any], ctx: CheckContext) -> CheckEvaluation:
        """Evaluates values of `metrics` computed on `ctx` table"""

    def predicate(self, ctx: MeasureContext) -> sge.Expression:
        """Condition that is true for rows of `ctx` relation that succeed the check"""
        raise ValueError(
            f"Check `{self.qualified_name}` is evaluated on values of metrics and has no result"
            " per row. Run it with `dq.run()`."
        )

    def bind(self, schema: Schema, table_name: str) -> Sequence[Tuple[str, LazyCheck]]:
        """Checks to run for this check declared on `table_name` of `schema`, paired with the
        tables they run on"""
        return ((table_name, self),)

    def __repr__(self) -> str:
        return simple_repr(
            self.name, **{k: v for k, v in self.arguments.items() if k != "true_is_success"}
        )

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, LazyCheck):
            return False
        return (self.name, self.qualified_name, dict(self.arguments)) == (
            other.name,
            other.qualified_name,
            dict(other.arguments),
        )


class RowCheck(LazyCheck):
    """A check on rows of a table, evaluated on metrics that count failing rows.

    The check value is the share of failing rows, and the check passes when it is not above
    `threshold`, 0 by default. A row fails when any of the metrics counts it, so failing and
    succeeding rows can be selected with `predicate`.
    """

    @abc.abstractmethod
    def metrics(self) -> Sequence[RowCountMetric]:
        """Metrics that count failing rows, a row is counted by at most one of them"""

    def count_failed_rows(self, values: Sequence[Any]) -> int:
        """Failing rows counted by values of `metrics`"""
        return sum(int(value or 0) for value in values)

    def evaluate(self, values: Sequence[Any], ctx: CheckContext) -> CheckEvaluation:
        failed = self.count_failed_rows(values)
        failed_share = failed / ctx.row_count if ctx.row_count else float(failed > 0)
        threshold = self.arguments.get("threshold") or 0.0
        outcome: TCheckOutcome = "pass" if failed_share <= threshold else "fail"
        return CheckEvaluation(failed_share, threshold, outcome, "double")

    def predicate(self, ctx: MeasureContext) -> sge.Expression:
        """Condition that is true for rows of `ctx` relation that succeed the check: rows that
        none of `metrics` counts"""
        conditions = [metric_def.build_row_condition(ctx) for metric_def in self.metrics()]
        return sge.Not(this=sge.Paren(this=sge.or_(*conditions)))


def build_check_options(
    threshold: Optional[float] = None,
    severity: Optional[TCheckSeverity] = None,
    name: Optional[str] = None,
) -> Dict[str, Any]:
    """Arguments of a check that set its `threshold`, `severity` and `name`, the passed ones only

    Raises:
        ValueError: If `threshold` is not a share of rows from 0 to 1.
        ValueErrorWithKnownValues: If `severity` is not known.
    """
    if threshold is not None:
        threshold = ensure_threshold(threshold)
    if severity is not None and severity not in get_args(TCheckSeverity):
        raise ValueErrorWithKnownValues("severity", severity, get_args(TCheckSeverity))
    return dict(without_none(dict(threshold=threshold, severity=severity, name=name)))


def ensure_threshold(threshold: Any) -> float:
    """Threshold of a row check as a float.

    Raises:
        ValueError: If `threshold` is not an int or a float from 0 to 1.
    """
    # a decimal or string would be stored in the schema hints as a string
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
        raise ValueError(
            "`threshold` of a row check is the share of rows that may fail, an int or a float"
            f" from 0 to 1, got `{threshold!r}`."
        )
    if not 0 <= threshold <= 1:
        raise ValueError(
            "`threshold` of a row check is the share of rows that may fail, from 0 to 1, got"
            f" `{threshold}`."
        )
    return float(threshold)


def ensure_unique_names(checks: Collection[LazyCheck], table_name: Optional[str] = None) -> None:
    seen: set[str] = set()
    for check in checks:
        if check.qualified_name in seen:
            raise ValueError(
                f"Check with `qualified_name={check.qualified_name}` is registered more than once"
                + (f" for table `{table_name}`." if table_name else ".")
            )
        seen.add(check.qualified_name)


def bind_checks(
    schema: Schema, checks_by_table: Mapping[str, Collection[LazyCheck]]
) -> Dict[str, List[LazyCheck]]:
    """Binds checks declared on tables of `schema` and groups them by the table they run on. A
    check bound from several declarations runs once.

    Raises:
        ValueError: If two different checks have the same qualified name on a table or a row
            check has a `threshold` that is not a share of rows.
    """
    bound: Dict[str, Dict[str, LazyCheck]] = {}
    for table_name, checks in checks_by_table.items():
        ensure_unique_names(checks, table_name)
        for check in checks:
            for bound_table_name, bound_check in check.bind(schema, table_name):
                # custom row checks do not validate their threshold
                if isinstance(bound_check, RowCheck) and "threshold" in bound_check.arguments:
                    ensure_threshold(bound_check.arguments["threshold"])
                table_checks = bound.setdefault(bound_table_name, {})
                existing = table_checks.setdefault(bound_check.qualified_name, bound_check)
                if existing != bound_check:
                    raise ValueError(
                        f"Checks `{existing!r}` and `{bound_check!r}` have the same"
                        f" `qualified_name={bound_check.qualified_name}` on table"
                        f" `{bound_table_name}`."
                    )
    return {table_name: list(checks.values()) for table_name, checks in bound.items()}


def check_id(schema_name: str, table_name: str, check: LazyCheck) -> str:
    """Identifies `check` on `table_name` of `schema_name` across runs"""
    return digest128("|".join((schema_name, table_name, check.qualified_name)))
