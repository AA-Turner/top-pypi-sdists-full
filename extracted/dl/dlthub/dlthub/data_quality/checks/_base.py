from __future__ import annotations

import abc
import dataclasses
from collections.abc import Collection, Mapping, Sequence
from typing import Any, Dict, List, NamedTuple, Optional, Tuple

from dlt.common.data_types import TDataType
from dlt.common.schema import Schema
from dlt.common.utils import digest128, simple_repr, without_none
from sqlglot import exp as sge

from dlthub.data_quality._engine import MeasureContext
from dlthub.data_quality.metrics._base import (
    RowCountMetric,
    _BaseMetricDefinition,
    format_description,
)
from dlthub.data_quality.typing import TCheckOutcome


@dataclasses.dataclass(frozen=True)
class CheckContext:
    """Table a check is evaluated on"""

    table_name: str
    checked_load_id: Optional[str]
    """Latest completed load of the checked dataset"""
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

    # TODO instead of qualitied name, we can hash the check name and arguments deduplicate them
    # `qualified_name` can be explicitly set by user for readability / uniqueness

    @property
    def qualified_name(self) -> str:
        qualified = self.name
        for key in sorted(self.parameters):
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

    The check value is the number of failing rows, the sum of the counts, and the check passes
    when no row fails. A row fails when any of the metrics counts it, so failing and succeeding
    rows can be selected with `predicate`.
    """

    @abc.abstractmethod
    def metrics(self) -> Sequence[RowCountMetric]:
        """Metrics that count failing rows, a row is counted by at most one of them"""

    def evaluate(self, values: Sequence[Any], ctx: CheckContext) -> CheckEvaluation:
        failed = sum(int(value or 0) for value in values)
        return CheckEvaluation(failed, 0, "pass" if failed <= 0 else "fail", "bigint")

    def predicate(self, ctx: MeasureContext) -> sge.Expression:
        """Condition that is true for rows of `ctx` relation that succeed the check: rows that
        none of `metrics` counts"""
        conditions = [metric_def.build_row_condition(ctx) for metric_def in self.metrics()]
        return sge.Not(this=sge.Paren(this=sge.or_(*conditions)))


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
    check bound from several declarations runs once."""
    bound: Dict[str, Dict[str, LazyCheck]] = {}
    for table_name, checks in checks_by_table.items():
        ensure_unique_names(checks, table_name)
        for check in checks:
            for bound_table_name, bound_check in check.bind(schema, table_name):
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
