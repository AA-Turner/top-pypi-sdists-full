import hashlib
from typing import ClassVar, List, Optional, Sequence, Union

import sqlglot
from dlt.common.data_types import TDataType
from dlt.common.utils import without_none
from sqlglot import exp as sge
from sqlglot.errors import ParseError

from dlthub.data_quality import _engine
from dlthub.data_quality.metrics import _base


def _as_columns(columns: Union[str, Sequence[str]]) -> List[str]:
    if isinstance(columns, str):
        return [columns]
    if not columns:
        raise ValueError("`columns` must not be empty.")
    return list(columns)


def get_condition_columns(condition: str) -> List[str]:
    """Sorted names of columns in a SQL `condition`, empty if it parses only in the destination
    dialect ie. with backtick quoted identifiers"""
    try:
        return sorted({column.name for column in sqlglot.parse_one(condition).find_all(sge.Column)})
    except ParseError:
        return []


def build_condition_digest(condition: str, true_is_success: bool = True) -> str:
    """Digest of a SQL `condition`, another one when rows that meet it fail."""
    if not true_is_success:
        condition = f"NOT ({condition})"
    return hashlib.sha256(condition.encode()).hexdigest()[:8]


class failed_rows(_base.RowCountMetric, _base.TableMetricDefinition):
    """Number of rows for which `{condition}` is not true"""

    def __init__(
        self, condition: str, true_is_success: bool = True, name: Optional[str] = None
    ) -> None:
        """Counts rows for which a SQL `condition` in the destination dialect is false or NULL.

        Args:
            condition (str): SQL condition, true for rows that succeed.
            true_is_success (bool): When `False`, rows for which `condition` is true fail.
            name (Optional[str]): Name of the metric, by default columns in `condition` and its
                hash.
        """
        self._arguments = without_none(
            dict(condition=condition, true_is_success=true_is_success, name=name)
        )

    @property
    def description(self) -> str:
        template = (
            self.__doc__
            if self.arguments["true_is_success"]
            else "Number of rows for which `{condition}` is true or null"
        )
        return _base.format_description(template, **self.arguments)

    @property
    def qualified_name(self) -> str:
        if self.arguments.get("name"):
            return f"{self.name}__{self.arguments['name']}"
        condition = self.arguments["condition"]
        return "__".join([
            self.name,
            *get_condition_columns(condition),
            build_condition_digest(condition, self.arguments["true_is_success"]),
        ])

    def build_row_condition(self, ctx: _engine.MeasureContext) -> sge.Expression:
        condition = _engine.bind_columns(
            sqlglot.parse_one(self.arguments["condition"], dialect=ctx.dialect), ctx
        )
        if not self.arguments["true_is_success"]:
            condition = sge.Not(this=sge.Paren(this=condition))
        return _engine.build_not_true_condition(condition)


class row_count(_base.TableMetricDefinition):
    """Row count in table"""

    return_type: ClassVar[Optional[TDataType]] = "bigint"

    def measure(self, ctx: _engine.MeasureContext) -> _engine.Measure:
        return _engine.AggregateMeasure(
            data_type={"data_type": "bigint"}, aggregate=sge.Count(this=sge.Star())
        )


class null_row_count(_base.TableMetricDefinition):
    """Number of rows where all data columns are null"""

    return_type: ClassVar[Optional[TDataType]] = "bigint"

    def measure(self, ctx: _engine.MeasureContext) -> _engine.Measure:
        is_null = [
            sge.Is(this=sge.column(name), expression=sge.Null()) for name in ctx.data_column_names()
        ]
        # without data columns all of them are null in every row
        return _engine.count_where(sge.and_(*is_null) if is_null else sge.true())


class null_count(_base.RowCountMetric, _base.TableMetricDefinition):
    """Number of rows with a null in any of {columns}"""

    def __init__(self, columns: Union[str, Sequence[str]]) -> None:
        self._arguments = {"columns": _as_columns(columns)}

    @property
    def qualified_name(self) -> str:
        return "__".join([self.name, *self.arguments["columns"]])

    def build_row_condition(self, ctx: _engine.MeasureContext) -> sge.Expression:
        return sge.or_(
            *(
                sge.Is(this=ctx.column(name), expression=sge.Null())
                for name in self.arguments["columns"]
            )
        )


class duplicate_count(_base.RowCountMetric, _base.TableMetricDefinition):
    """Number of extra copies of keys made of {columns}: rows minus unique keys. Keys with a null
    are not counted."""

    def __init__(self, columns: Union[str, Sequence[str]]) -> None:
        self._arguments = {"columns": _as_columns(columns)}

    @property
    def qualified_name(self) -> str:
        return "__".join([self.name, *self.arguments["columns"]])

    def build_row_condition(self, ctx: _engine.MeasureContext) -> sge.Expression:
        return _engine.build_extra_copy_condition(
            ctx, [ctx.column(name) for name in self.arguments["columns"]]
        )

    def measure(self, ctx: _engine.MeasureContext) -> _engine.Measure:
        return _engine.duplicate_count(
            ctx, [ctx.column(name) for name in self.arguments["columns"]]
        )


class unmatched_count(_base.RowCountMetric, _base.TableMetricDefinition):
    """Number of rows whose {columns} have no match in {other_columns} of {other_table}. Keys
    with a null are not counted."""

    def __init__(
        self,
        columns: Union[str, Sequence[str]],
        other_table: str,
        other_columns: Union[str, Sequence[str]],
    ) -> None:
        """Counts rows whose key has no row with the same key in another table of the dataset.

        Args:
            columns (Union[str, Sequence[str]]): Columns of the key.
            other_table (str): Table to match the key in.
            other_columns (Union[str, Sequence[str]]): Columns of the key in `other_table`, in the
                order of `columns`.
        """
        columns, other_columns = _as_columns(columns), _as_columns(other_columns)
        if len(columns) != len(other_columns):
            raise ValueError("`columns` and `other_columns` must have the same length.")
        self._arguments = {
            "columns": columns,
            "other_table": other_table,
            "other_columns": other_columns,
        }

    @property
    def qualified_name(self) -> str:
        return "__".join([self.name, *self.arguments["columns"], self.arguments["other_table"]])

    def build_row_condition(self, ctx: _engine.MeasureContext) -> sge.Expression:
        return _engine.build_unmatched_condition(
            ctx,
            self.arguments["columns"],
            ctx.dataset.table(ctx.naming.normalize_tables_path(self.arguments["other_table"])),
            self.arguments["other_columns"],
        )

    def measure(self, ctx: _engine.MeasureContext) -> _engine.Measure:
        # a join does not belong to the shared scan of the table
        return _engine.count_where_query(self.build_row_condition(ctx))


class unique_count(_base.TableMetricDefinition):
    """Number of unique rows in table, dlt columns are not compared"""

    return_type: ClassVar[Optional[TDataType]] = "bigint"

    def measure(self, ctx: _engine.MeasureContext) -> _engine.Measure:
        columns = [sge.column(name) for name in ctx.data_column_names()]
        if columns:
            # rows with nulls are equal like in `SELECT DISTINCT`
            return _engine.distinct_count(ctx, columns, skip_null_keys=False)
        # without data columns all rows are the same
        return _engine.AggregateMeasure(
            data_type={"data_type": "bigint"},
            aggregate=sge.Case(
                ifs=[
                    sge.If(
                        this=sge.GT(
                            this=sge.Count(this=sge.Star()), expression=sge.Literal.number(0)
                        ),
                        true=sge.Literal.number(1),
                    )
                ],
                default=sge.Literal.number(0),
            ),
        )
