import hashlib
from collections.abc import Collection
from typing import Any, ClassVar, List, Optional

from dlt.common.data_types import TDataType
from dlt.common.json import json
from dlt.common.utils import without_none
from sqlglot import exp as sge

from dlthub.data_quality import _engine
from dlthub.data_quality.metrics import _base


def _is_null(column: sge.Expression) -> sge.Expression:
    return sge.Is(this=column, expression=sge.Null())


def _as_list(values: Optional[Collection[Any]]) -> Optional[List[Any]]:
    if values is None:
        return None
    if isinstance(values, (set, frozenset)):
        # keep arguments serializable and deterministic in schema hints
        return sorted(values, key=repr)
    return list(values)


def _null_indicator(column: sge.Expression) -> sge.Expression:
    return sge.Case(
        ifs=[sge.If(this=_is_null(column), true=sge.Literal.number(1))],
        default=sge.Literal.number(0),
    )


class maximum(_base.ColumnMetricDefinition):
    """Maximum value in {column}"""

    def expr(self, column: sge.Expression) -> sge.Expression:
        return sge.Max(this=column)


class minimum(_base.ColumnMetricDefinition):
    """Minimum value in {column}"""

    def expr(self, column: sge.Expression) -> sge.Expression:
        return sge.Min(this=column)


class null_count(_base.RowCountMetric, _base.ColumnMetricDefinition):
    """Number of nulls in {column}"""

    def build_row_condition(self, ctx: _engine.MeasureContext) -> sge.Expression:
        return _is_null(ctx.column(self.column))


class null_rate(_base.ColumnMetricDefinition):
    """Rate of nulls in {column}"""

    return_type: ClassVar[Optional[TDataType]] = "double"

    def expr(self, column: sge.Expression) -> sge.Expression:
        return sge.Avg(this=sge.cast(_null_indicator(column), "DOUBLE"))


class unique_count(_base.ColumnMetricDefinition):
    """Number of unique values in {column}"""

    return_type: ClassVar[Optional[TDataType]] = "bigint"

    def measure(self, ctx: _engine.MeasureContext) -> _engine.Measure:
        return _engine.distinct_count(ctx, [ctx.column(self.column)])


class duplicate_count(_base.RowCountMetric, _base.ColumnMetricDefinition):
    """Number of extra copies of non-null values of {column}: non-null rows minus unique values"""

    def build_row_condition(self, ctx: _engine.MeasureContext) -> sge.Expression:
        return _engine.build_extra_copy_condition(ctx, [ctx.column(self.column)])

    def measure(self, ctx: _engine.MeasureContext) -> _engine.Measure:
        return _engine.duplicate_count(ctx, [ctx.column(self.column)])


class invalid_count(_base.RowCountMetric, _base.ColumnMetricDefinition):
    """Number of non-null values of {column} that are not valid"""

    def __init__(
        self,
        column: str,
        *,
        valid_values: Optional[Collection[Any]] = None,
        invalid_values: Optional[Collection[Any]] = None,
    ) -> None:
        """Counts non-null values of `column` that are not valid.

        Args:
            column (str): Name of the column.
            valid_values (Optional[Collection[Any]]): Valid values, other values are counted.
            invalid_values (Optional[Collection[Any]]): Invalid values, these values are counted.

        Raises:
            ValueError: If none or both of `valid_values` and `invalid_values` are passed.
        """
        if (valid_values is None) == (invalid_values is None):
            raise ValueError(
                "Pass exactly one of `valid_values` or `invalid_values` to `invalid_count`."
            )
        self._column = column
        self._arguments = without_none(
            dict(valid_values=_as_list(valid_values), invalid_values=_as_list(invalid_values))
        )

    @property
    def description(self) -> str:
        if "valid_values" in self.arguments:
            template = "Number of non-null values of {column} not in {valid_values}"
        else:
            template = "Number of non-null values of {column} in {invalid_values}"
        return _base.format_description(template, column=self.column, **self.arguments)

    @property
    def qualified_name(self) -> str:
        # values may be long, they are identified by a digest
        digest = hashlib.sha256(json.dumps(self.arguments, sort_keys=True).encode()).hexdigest()
        return f"{self.name}__{digest[:8]}"

    def build_row_condition(self, ctx: _engine.MeasureContext) -> sge.Expression:
        column = ctx.column(self.column)
        is_valid = "valid_values" in self.arguments
        values = self.arguments["valid_values" if is_valid else "invalid_values"]
        literals: List[sge.Expression] = [
            ctx.literal(value, self.column) for value in values if value is not None
        ]
        in_values: sge.Expression = (
            sge.In(this=column.copy(), expressions=literals) if literals else sge.false()
        )
        return sge.and_(
            sge.Not(this=_is_null(column)),
            sge.Not(this=sge.Paren(this=in_values)) if is_valid else in_values,
        )


class mean(_base.ColumnMetricDefinition):
    """Mean value in {column}"""

    return_type: ClassVar[Optional[TDataType]] = "double"

    def expr(self, column: sge.Expression) -> sge.Expression:
        return sge.Avg(this=column)


class median(_base.ColumnMetricDefinition):
    """Median value in {column}"""

    return_type: ClassVar[Optional[TDataType]] = "double"

    def measure(self, ctx: _engine.MeasureContext) -> _engine.Measure:
        return _engine.percentile(ctx, ctx.column(self.column), 0.5)


class mode(_base.ColumnMetricDefinition):
    """Most frequent value in {column}"""

    def measure(self, ctx: _engine.MeasureContext) -> _engine.Measure:
        return _engine.most_frequent(ctx.column(self.column), self.data_type(ctx))


class quantile(_base.ColumnMetricDefinition):
    """Quantile {quantile} value in {column}"""

    return_type: ClassVar[Optional[TDataType]] = "double"

    def __init__(self, column: str, *, quantile: float) -> None:
        self._column = column
        self._arguments = {"quantile": quantile}

    def measure(self, ctx: _engine.MeasureContext) -> _engine.Measure:
        return _engine.percentile(ctx, ctx.column(self.column), self._arguments["quantile"])


class standard_deviation(_base.ColumnMetricDefinition):
    """Standard deviation of {column}"""

    return_type: ClassVar[Optional[TDataType]] = "double"

    def measure(self, ctx: _engine.MeasureContext) -> _engine.Measure:
        return _engine.AggregateMeasure(
            data_type=self.data_type(ctx),
            aggregate=_engine.build_sample_stddev(ctx, ctx.column(self.column)),
        )


class sum(_base.ColumnMetricDefinition):
    """Sum of {column}"""

    def expr(self, column: sge.Expression) -> sge.Expression:
        return sge.Sum(this=column)


class average_length(_base.ColumnMetricDefinition):
    """Average length of {column}"""

    return_type: ClassVar[Optional[TDataType]] = "double"

    def expr(self, column: sge.Expression) -> sge.Expression:
        return sge.Avg(this=sge.Length(this=column))


class minimum_length(_base.ColumnMetricDefinition):
    """Minimum length of {column}"""

    return_type: ClassVar[Optional[TDataType]] = "bigint"

    def expr(self, column: sge.Expression) -> sge.Expression:
        return sge.Min(this=sge.Length(this=column))


class maximum_length(_base.ColumnMetricDefinition):
    """Maximum length of {column}"""

    return_type: ClassVar[Optional[TDataType]] = "bigint"

    def expr(self, column: sge.Expression) -> sge.Expression:
        return sge.Max(this=sge.Length(this=column))
