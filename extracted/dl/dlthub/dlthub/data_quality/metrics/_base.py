"""Implement base classes for metric definitions"""

from __future__ import annotations

import abc
from collections.abc import Callable, Mapping, Sequence
from typing import Any, ClassVar, Dict, Optional, Union

from dlt.common.data_types import TDataType
from dlt.common.schema.typing import TColumnType
from dlt.common.utils import digest128, simple_repr, without_none
from sqlglot import exp as sge

from dlthub.data_quality._engine import AggregateMeasure, Measure, MeasureContext, count_where
from dlthub.data_quality.typing import TMetricLevel

MAX_DESCRIBED_VALUES = 10
"""Values of an argument shown in a description"""
COLUMN_ARGUMENTS = ("column", "columns", "other_columns")
"""Arguments of built-in checks and metrics that hold names of columns"""
TABLE_ARGUMENTS = ("other_table",)
"""Arguments of built-in checks and metrics that hold names of tables"""

TRenameName = Callable[[str], str]


def rename_arguments(
    arguments: Mapping[str, Any], rename_column: TRenameName, rename_table: TRenameName
) -> Dict[str, Any]:
    """`arguments` of a built-in check or metric with the names of columns and tables renamed"""
    renamed = dict(arguments)
    for key, value in arguments.items():
        if value is None:
            continue
        if key in COLUMN_ARGUMENTS:
            if isinstance(value, str):
                renamed[key] = rename_column(value)
            else:
                renamed[key] = [rename_column(name) for name in value]
        elif key in TABLE_ARGUMENTS:
            renamed[key] = rename_table(value)
    return renamed


def format_description(template: str, **arguments: Any) -> str:
    """Formats `template` with `arguments` on one line, long lists of values are shortened."""
    shortened = {name: _shorten_values(value) for name, value in arguments.items()}
    return " ".join(template.format(**shortened).split())


def _shorten_values(value: Any) -> Any:
    if isinstance(value, (list, tuple)) and len(value) > MAX_DESCRIBED_VALUES:
        shown = ", ".join(repr(item) for item in value[:MAX_DESCRIBED_VALUES])
        return f"[{shown}, ... {len(value) - MAX_DESCRIBED_VALUES} more]"
    return value


class _BaseMetricDefinition:
    return_type: ClassVar[Optional[TDataType]] = None
    """dlt data type of the metric value. `None` means the type of the input column"""

    def __init__(self, **kwargs: Any):
        """Initialize the metric with the given arguments"""
        self._arguments = without_none(kwargs)

    @property
    @abc.abstractmethod
    def level(self) -> TMetricLevel:
        """Metric level"""

    @property
    def name(self) -> str:
        return self.__class__.__name__

    @property
    def qualified_name(self) -> str:
        """Name that identifies the metric together with its arguments ie. `quantile__0.9`"""
        if not self.arguments:
            return self.name
        return "__".join([self.name, *(str(self.arguments[k]) for k in sorted(self.arguments))])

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

    def __repr__(self) -> str:
        return simple_repr(self.name, **self.arguments)

    def _identity(self) -> tuple[Any, ...]:
        return (self.qualified_name, self.level)

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, _BaseMetricDefinition):
            return False
        return self._identity() == other._identity()

    def __hash__(self) -> int:
        return hash(self._identity())


class ColumnMetricDefinition(_BaseMetricDefinition):
    def __init__(self, column: str) -> None:
        self._column = column
        self._arguments = {}

    @property
    def column(self) -> str:
        return self._column

    @property
    def level(self) -> TMetricLevel:
        return "column"

    @property
    def description(self) -> str:
        return format_description(self.__doc__, column=self.column, **self.arguments)

    def data_type(self, ctx: MeasureContext) -> TColumnType:
        """Data type of the metric value computed on `ctx` relation"""
        if self.return_type is not None:
            return {"data_type": self.return_type}
        column_schema = ctx.column_schema(self.column)
        data_type: TColumnType = {"data_type": column_schema["data_type"]}
        for hint in ("precision", "scale", "timezone"):
            if hint in column_schema:
                data_type[hint] = column_schema[hint]  # type: ignore[literal-required]
        return data_type

    def expr(self, column: sge.Expression) -> sge.Expression:
        """Aggregate over `column` that computes the metric"""
        raise NotImplementedError()

    def measure(self, ctx: MeasureContext) -> Measure:
        return AggregateMeasure(
            data_type=self.data_type(ctx), aggregate=self.expr(ctx.column(self.column))
        )

    def __repr__(self) -> str:
        return simple_repr(self.name, column=self.column, **self.arguments)

    def _identity(self) -> tuple[Any, ...]:
        return (*super()._identity(), self.column)


class TableMetricDefinition(_BaseMetricDefinition):
    @property
    def level(self) -> TMetricLevel:
        return "table"

    @abc.abstractmethod
    def measure(self, ctx: MeasureContext) -> Measure:
        """Measure that computes the metric on `ctx` relation"""


class RowCountMetric(_BaseMetricDefinition):
    """Metric that counts rows for which `build_row_condition` is true. Combined with the level
    of the metric ie. `class null_count(RowCountMetric, ColumnMetricDefinition)`."""

    return_type: ClassVar[Optional[TDataType]] = "bigint"

    def build_row_condition(self, ctx: MeasureContext) -> sge.Expression:
        """Condition that is true for counted rows of `ctx` relation, never NULL"""
        raise NotImplementedError()

    def measure(self, ctx: MeasureContext) -> Measure:
        return count_where(self.build_row_condition(ctx))


class DatasetMetricDefinition(_BaseMetricDefinition):
    @property
    def level(self) -> TMetricLevel:
        return "dataset"

    @abc.abstractmethod
    def expr(self, dataset: Any) -> Any:
        """Computes the metric value on `dataset`"""


TTableMetricDefinition = Union[ColumnMetricDefinition, TableMetricDefinition]
"""Metric computed on one table: a column or a table metric"""


def metric_id(
    schema_name: str,
    table_name: Optional[str],
    column_name: Optional[str],
    metric_def: _BaseMetricDefinition,
) -> str:
    """Identifies `metric_def` computed on a column, table or dataset of `schema_name` across
    runs."""
    return digest128(
        "|".join((
            schema_name,
            table_name or "",
            column_name or "",
            metric_def.level,
            metric_def.qualified_name,
        ))
    )
