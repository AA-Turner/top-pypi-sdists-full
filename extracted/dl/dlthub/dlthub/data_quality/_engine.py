"""Computes data quality metrics and checks over a `dlt.Relation` with sqlglot queries.

Aggregates of a table are computed in a single `SELECT` over an inner projection that evaluates
row-level expressions (ie. check predicates). Aggregates of window values share a second
`SELECT`. Measures over groups of rows run one query per grouping key, and a few measures run in
a query of their own.
"""

from __future__ import annotations

import dataclasses
import datetime
import functools
from typing import (
    Any,
    Callable,
    Dict,
    List,
    Mapping,
    Optional,
    Sequence,
    Tuple,
    TypeVar,
)

import dlt
from dlt.common.data_types.type_helpers import coerce_value, py_type_to_sc_type
from dlt.common.destination.capabilities import DestinationCapabilitiesContext, TNullSafeAggregate
from dlt.common.exceptions import DltException, ValueErrorWithKnownValues
from dlt.common.libs.sqlglot import (
    aliased_subquery,
    build_column_literal,
    build_literal_sqlglot_type,
    migrate_order_and_limit,
)
from dlt.common.schema.typing import (
    C_DLT_ID,
    C_DLT_LOAD_ID,
    TColumnSchema,
    TColumnType,
    TTableSchemaColumns,
)
from dlt.common.schema.utils import get_dlt_prefix_by_naming_convetion, is_dlt_table_or_column
from sqlglot import exp as sge


TKey = TypeVar("TKey")

TSQL_DIALECTS = ("tsql", "fabric")
"""Dialects without boolean expressions in projections"""

SOURCE_ALIAS = "_dq_src"
OTHER_ALIAS = "_dq_other"
ROWS_ALIAS = "_dq_rows"
GROUPS_ALIAS = "_dq_groups"
GROUP_ROWS_COLUMN = "_dq_n"
ROW_LEVEL_ALIAS_TEMPLATE = "_dq_r{idx}"
MEASURE_ALIAS_TEMPLATE = "_dq_m{idx}"

# dialects where `PERCENTILE_CONT(q) WITHIN GROUP (ORDER BY x)` is an exact aggregate
_WITHIN_GROUP_PERCENTILE_DIALECTS = {"duckdb", "snowflake", "postgres", "dremio"}
# dialects where a sort based aggregate can't share a query with other aggregates
_STANDALONE_PERCENTILE_DIALECTS = {"redshift"}
# dialects that count distinct keys of several columns in one aggregate
_MULTI_COLUMN_COUNT_DISTINCT_DIALECTS = {"duckdb", "postgres", "snowflake", "clickhouse"}
# dialects where grouping by the key is cheaper than counting distinct keys in a shared query
_GROUPED_DISTINCT_DIALECTS = {"databricks", "spark"}
# dialects that don't support the correlated subquery of a match in another table in all places
_UNCORRELATED_MATCH_DIALECTS = {"clickhouse", "redshift"}


class UnsupportedMeasureException(DltException, ValueError):
    def __init__(self, measure_names: Sequence[str], dialect: str) -> None:
        self.measure_names = list(measure_names)
        self.dialect = dialect
        names = ", ".join(f"`{name}`" for name in self.measure_names)
        super().__init__(f"{names} can't be computed on `{dialect}` destinations.")


@dataclasses.dataclass(frozen=True)
class Measure:
    """A single value computed over a relation"""

    data_type: TColumnType
    """dlt data type of the value; values returned by the destination are coerced to it"""


@dataclasses.dataclass(frozen=True)
class AggregateMeasure(Measure):
    """Aggregate over the rows of a relation, computed in one query with all aggregates over the
    same relation"""

    aggregate: sge.Expression
    """Aggregate over relation columns and names declared in `row_level`"""
    row_level: Mapping[str, sge.Expression] = dataclasses.field(default_factory=dict)
    """Expressions evaluated per row before aggregation, may contain window functions"""


@dataclasses.dataclass(frozen=True)
class GroupedMeasure(Measure):
    """Aggregate over the groups of rows with the same `keys`, computed in one query with all
    aggregates over the same groups"""

    keys: Tuple[sge.Expression, ...]
    aggregate: sge.Expression
    """Aggregate over the groups, the number of rows of a group is the `_dq_n` column"""
    skip_null_keys: bool = True
    """Rows with a null in any of `keys` are not grouped"""


@dataclasses.dataclass(frozen=True)
class QueryMeasure(Measure):
    """A value computed by a query of its own"""

    build_query: Callable[[sge.Expression], sge.Select]
    """Builds a query over the relation, passed as subquery, that returns the value"""


class MeasureContext:
    """Relation-bound helpers to build measures with normalized identifiers and typed literals."""

    def __init__(self, relation: dlt.Relation) -> None:
        self.relation = relation
        self.dataset: dlt.Dataset = relation.dataset
        self.naming = self.dataset.schema.naming
        self.capabilities: DestinationCapabilitiesContext = self.dataset.sql_client.capabilities
        self.dialect: str = self.capabilities.sqlglot_dialect
        self.columns_schema: TTableSchemaColumns = relation.columns_schema

    def column_name(self, name: str) -> str:
        """Returns normalized name of a relation column, raises if column does not exist."""
        normalized = self.naming.normalize_path(name)
        if normalized not in self.columns_schema:
            raise ValueErrorWithKnownValues("column", name, list(self.columns_schema))
        return normalized

    def column(self, name: str) -> sge.Column:
        return sge.column(self.column_name(name))

    def column_schema(self, name: str) -> TColumnSchema:
        return self.columns_schema[self.column_name(name)]

    def data_column_names(self) -> List[str]:
        """Relation columns without dlt system columns."""
        prefix = get_dlt_prefix_by_naming_convetion(self.naming)
        return [name for name in self.columns_schema if not is_dlt_table_or_column(name, prefix)]

    def literal(self, value: Any, column_name: str) -> sge.Expression:
        sqlglot_type = build_literal_sqlglot_type(
            self.column_schema(column_name), self.capabilities
        )
        return build_column_literal(value, sqlglot_type, self.capabilities)


def build_success_flag(predicate: sge.Expression) -> sge.Case:
    """1 for rows for which `predicate` is true, 0 otherwise."""
    return sge.Case(
        ifs=[sge.If(this=predicate, true=sge.Literal.number(1))], default=sge.Literal.number(0)
    )


def count_where(predicate: sge.Expression) -> AggregateMeasure:
    """Counts rows for which `predicate` is true. NULL predicate is not counted."""
    return AggregateMeasure(
        data_type={"data_type": "bigint"},
        row_level={"_is_true": build_success_flag(predicate)},
        aggregate=sge.Coalesce(
            this=sge.Sum(this=sge.column("_is_true")), expressions=[sge.Literal.number(0)]
        ),
    )


def build_not_true_condition(predicate: sge.Expression) -> sge.Expression:
    """True for rows for which `predicate` is false or NULL, never NULL itself"""
    return sge.EQ(
        this=sge.Case(
            ifs=[sge.If(this=predicate, true=sge.Literal.number(0))],
            default=sge.Literal.number(1),
        ),
        expression=sge.Literal.number(1),
    )


def bind_columns(expression: sge.Expression, ctx: MeasureContext) -> sge.Expression:
    """Replaces column identifiers in `expression` with normalized columns of `ctx` relation"""
    return expression.transform(functools.partial(_bind_column, ctx=ctx))


def _bind_column(node: sge.Expression, ctx: MeasureContext) -> sge.Expression:
    if isinstance(node, sge.Column) and not node.table:
        return ctx.column(node.name)
    return node


def percentile(ctx: MeasureContext, column: sge.Expression, quantile: float) -> Measure:
    """Exact continuous percentile (linear interpolation) of `column`."""
    q = sge.Literal.number(quantile)
    data_type: TColumnType = {"data_type": "double"}
    if ctx.dialect in _WITHIN_GROUP_PERCENTILE_DIALECTS:
        return AggregateMeasure(
            data_type=data_type, aggregate=_build_within_group_percentile(column, q)
        )
    if ctx.dialect in _STANDALONE_PERCENTILE_DIALECTS:
        return QueryMeasure(
            data_type=data_type,
            build_query=functools.partial(
                _build_standalone_aggregate, _build_within_group_percentile(column, q)
            ),
        )
    if ctx.dialect in ("databricks", "spark"):
        return AggregateMeasure(
            data_type=data_type, aggregate=sge.Quantile(this=column, quantile=q)
        )
    if ctx.dialect == "clickhouse":
        # quantile functions reject decimals
        return AggregateMeasure(
            data_type=data_type,
            aggregate=sge.ParameterizedAgg(
                this="quantileExactInclusive", expressions=[q], params=[sge.cast(column, "DOUBLE")]
            ),
        )
    # exact percentiles below are analytic (window) functions only
    window: Optional[sge.Expression] = None
    if ctx.dialect == "bigquery":
        window = sge.PercentileCont(this=column, expression=q)
    elif ctx.dialect in TSQL_DIALECTS:
        # NULLS FIRST is the tsql default, sqlglot does not emulate it with an extra sort key
        window = _build_within_group_percentile(column, q, nulls_first=True)
    if window is None:
        raise UnsupportedMeasureException([f"percentile({quantile})"], ctx.dialect)
    return AggregateMeasure(
        data_type=data_type,
        row_level={"_percentile": sge.Window(this=window, over="OVER")},
        aggregate=sge.Max(this=sge.column("_percentile")),
    )


def build_sample_stddev(ctx: MeasureContext, column: sge.Expression) -> sge.Expression:
    """Sample standard deviation of `column`."""
    if ctx.dialect in TSQL_DIALECTS:
        # renders `STDEV`, the sample standard deviation
        return sge.Stddev(this=column)
    if ctx.dialect == "sqlite":
        raise UnsupportedMeasureException(["standard_deviation"], ctx.dialect)
    return sge.StddevSamp(this=column)


def _build_within_group_percentile(
    column: sge.Expression, q: sge.Expression, nulls_first: Optional[bool] = None
) -> sge.WithinGroup:
    ordered = sge.Ordered(this=column.copy())
    if nulls_first is not None:
        ordered.set("nulls_first", nulls_first)
    return sge.WithinGroup(
        this=sge.PercentileCont(this=q.copy()), expression=sge.Order(expressions=[ordered])
    )


def _build_standalone_aggregate(aggregate: sge.Expression, source: sge.Expression) -> sge.Select:
    return sge.select(aggregate.copy()).from_(source)


def duplicate_count(ctx: MeasureContext, columns: Sequence[sge.Expression]) -> Measure:
    """Number of extra copies of keys made of `columns`: rows minus distinct keys. Keys with a
    null are not counted."""
    data_type: TColumnType = {"data_type": "bigint"}
    if _is_shared_count_distinct(ctx, columns):
        keys = sge.Coalesce(
            this=sge.Sum(
                this=sge.Case(
                    ifs=[sge.If(this=_build_not_null(columns), true=sge.Literal.number(1))],
                    default=sge.Literal.number(0),
                )
            ),
            expressions=[sge.Literal.number(0)],
        )
        return AggregateMeasure(
            data_type=data_type,
            aggregate=sge.Sub(this=keys, expression=_build_count_distinct(columns)),
        )
    extra_copies = sge.Sub(
        this=sge.Sum(this=sge.column(GROUP_ROWS_COLUMN)), expression=sge.Count(this=sge.Star())
    )
    return GroupedMeasure(
        data_type=data_type,
        keys=tuple(columns),
        aggregate=sge.Coalesce(this=extra_copies, expressions=[sge.Literal.number(0)]),
    )


def distinct_count(
    ctx: MeasureContext, columns: Sequence[sge.Expression], *, skip_null_keys: bool = True
) -> Measure:
    """Number of distinct keys made of `columns`. Keys with a null are not counted unless
    `skip_null_keys` is False, then nulls are equal like in `SELECT DISTINCT`."""
    data_type: TColumnType = {"data_type": "bigint"}
    if skip_null_keys and _is_shared_count_distinct(ctx, columns):
        return AggregateMeasure(data_type=data_type, aggregate=_build_count_distinct(columns))
    return GroupedMeasure(
        data_type=data_type,
        keys=tuple(columns),
        aggregate=sge.Count(this=sge.Star()),
        skip_null_keys=skip_null_keys,
    )


def _is_shared_count_distinct(ctx: MeasureContext, columns: Sequence[sge.Expression]) -> bool:
    """Distinct keys are counted in the shared query, otherwise rows are grouped by the key"""
    return ctx.dialect not in _GROUPED_DISTINCT_DIALECTS and (
        len(columns) == 1 or ctx.dialect in _MULTI_COLUMN_COUNT_DISTINCT_DIALECTS
    )


def _build_count_distinct(columns: Sequence[sge.Expression]) -> sge.Expression:
    return sge.Count(this=sge.Distinct(expressions=[c.copy() for c in columns]))


def build_extra_copy_condition(
    ctx: MeasureContext, columns: Sequence[sge.Expression]
) -> sge.Expression:
    """True for extra copies of keys made of `columns`: all but the first row of each key without
    nulls. The first row is the earliest loaded when the relation has dlt load and row ids.

    Uses a window function, `duplicate_count` counts the same rows with aggregates.
    """
    order = [c.copy() for c in columns]
    dlt_columns = [ctx.naming.normalize_path(name) for name in (C_DLT_LOAD_ID, C_DLT_ID)]
    if all(name in ctx.columns_schema for name in dlt_columns):
        order = [sge.column(name) for name in dlt_columns]
    row_number = sge.Window(
        this=sge.RowNumber(),
        partition_by=[c.copy() for c in columns],
        order=sge.Order(expressions=[sge.Ordered(this=expression) for expression in order]),
    )
    return sge.and_(
        _build_not_null(columns), sge.GT(this=row_number, expression=sge.Literal.number(1))
    )


def build_unmatched_condition(
    ctx: MeasureContext,
    columns: Sequence[str],
    other: dlt.Relation,
    other_columns: Sequence[str],
) -> sge.Expression:
    """True for rows of `ctx` relation whose key made of `columns` has no null and no row with
    the same key in `other`. Refers to `ctx` relation by its source alias."""
    keys = [sge.column(ctx.column_name(name), table=SOURCE_ALIAS) for name in columns]
    other_keys = [
        sge.column(ctx.naming.normalize_path(name), table=OTHER_ALIAS) for name in other_columns
    ]
    if ctx.dialect in _UNCORRELATED_MATCH_DIALECTS:
        # compare with the keys of `other` instead of a correlated subquery
        other_rows = (
            sge.select(*(key.copy() for key in other_keys))
            .from_(build_source_subquery(other, OTHER_ALIAS))
            .where(_build_not_null(other_keys))
        )
        key: sge.Expression = keys[0] if len(keys) == 1 else sge.Tuple(expressions=keys)
        unmatched: sge.Expression = sge.Not(
            this=sge.In(this=key.copy(), query=other_rows.subquery())
        )
    else:
        matching_rows = (
            sge.select(sge.Literal.number(1))
            .from_(build_source_subquery(other, OTHER_ALIAS))
            .where(
                sge.and_(
                    *(
                        sge.EQ(this=other_key.copy(), expression=key.copy())
                        for key, other_key in zip(keys, other_keys)
                    )
                )
            )
        )
        unmatched = sge.Not(this=sge.Exists(this=matching_rows))
    return sge.and_(_build_not_null(keys), unmatched)


def count_where_query(predicate: sge.Expression) -> QueryMeasure:
    """Counts rows for which `predicate` is true in a query of its own"""
    return QueryMeasure(
        data_type={"data_type": "bigint"},
        build_query=functools.partial(_build_count_where_query, predicate),
    )


def _build_count_where_query(predicate: sge.Expression, source: sge.Expression) -> sge.Select:
    return sge.select(sge.Count(this=sge.Star())).from_(source).where(predicate.copy())


def _build_not_null(columns: Sequence[sge.Expression]) -> sge.Expression:
    return sge.and_(*(sge.Not(this=sge.Is(this=c.copy(), expression=sge.Null())) for c in columns))


def most_frequent(column: sge.Expression, data_type: TColumnType) -> QueryMeasure:
    """Most frequent non-null value of `column`, ties resolved by the smallest value."""
    return QueryMeasure(
        data_type=data_type, build_query=functools.partial(_most_frequent_query, column)
    )


def _most_frequent_query(column: sge.Expression, source: sge.Expression) -> sge.Select:
    return (
        sge.select(column.copy())
        .from_(source)
        .where(sge.Not(this=sge.Is(this=column.copy(), expression=sge.Null())))
        .group_by(column.copy())
        .order_by(
            sge.Ordered(this=sge.Count(this=sge.Star()), desc=True), sge.Ordered(this=column.copy())
        )
        .limit(1)
    )


def build_source_subquery(relation: dlt.Relation, alias: str = SOURCE_ALIAS) -> sge.Subquery:
    """`relation` as a subquery to aggregate. Its order is dropped unless it limits the rows."""
    query = relation.sqlglot_expression.copy()
    if not any(query.args.get(key) for key in ("limit", "offset")):
        # tsql does not allow ORDER BY in a subquery without TOP
        query.set("order", None)
    return aliased_subquery(query, alias)


def build_aggregate_query(
    relation: dlt.Relation,
    measures: Sequence[Tuple[str, AggregateMeasure]],
    capabilities: DestinationCapabilitiesContext,
    *,
    selection: Sequence[sge.Expression] = (),
) -> sge.Select:
    """Builds a query that computes `measures` in a single scan of `relation`.

    Each measure value is aliased with the name it is paired with; `selection` is prepended.
    """
    row_level: List[sge.Expression] = [sge.Star()]
    aggregates: List[sge.Expression] = []
    for alias, measure in measures:
        renames: Dict[str, str] = {}
        for name, expression in measure.row_level.items():
            renames[name] = ROW_LEVEL_ALIAS_TEMPLATE.format(idx=len(row_level) - 1)
            row_level.append(expression.copy().as_(renames[name]))
        aggregate = measure.aggregate.copy().transform(functools.partial(_rename_columns, renames))
        # a second pass: transform does not visit nodes inside a replaced node
        if capabilities.null_safe_aggregate:
            aggregate = aggregate.transform(
                functools.partial(_make_null_safe, capabilities.null_safe_aggregate)
            )
        aggregates.append(aggregate.as_(alias))

    rows = sge.select(*row_level).from_(build_source_subquery(relation))
    return sge.select(*selection, *aggregates).from_(rows.subquery(ROWS_ALIAS))


def build_grouped_query(
    relation: dlt.Relation,
    measures: Sequence[Tuple[str, GroupedMeasure]],
    capabilities: DestinationCapabilitiesContext,
) -> sge.Select:
    """Builds a query that groups rows of `relation` once and computes all `measures` over the
    groups. Measures must group by the same keys.

    Each measure value is aliased with the name it is paired with.
    """
    group_ids = {_build_group_id(grouped) for _, grouped in measures}
    if len(group_ids) != 1:
        raise ValueError("Grouped measures computed in one query must have the same keys.")
    keys, skip_null_keys = measures[0][1].keys, measures[0][1].skip_null_keys
    groups = sge.select(sge.Count(this=sge.Star()).as_(GROUP_ROWS_COLUMN)).from_(
        build_source_subquery(relation)
    )
    if skip_null_keys:
        groups = groups.where(_build_not_null(keys))
    groups = groups.group_by(*(key.copy() for key in keys))
    aggregates: List[sge.Expression] = []
    for alias, grouped in measures:
        aggregate = grouped.aggregate.copy()
        if capabilities.null_safe_aggregate:
            aggregate = aggregate.transform(
                functools.partial(_make_null_safe, capabilities.null_safe_aggregate)
            )
        aggregates.append(aggregate.as_(alias))
    return sge.select(*aggregates).from_(groups.subquery(GROUPS_ALIAS))


def build_row_level_query(
    relation: dlt.Relation, expressions: Sequence[Tuple[str, sge.Expression]]
) -> sge.Select:
    """Builds a query returning all relation columns and `expressions` evaluated per row."""
    inner = relation.sqlglot_expression.copy()
    outer = sge.select(
        sge.Star(), *(expression.copy().as_(alias) for alias, expression in expressions)
    ).from_(aliased_subquery(inner, SOURCE_ALIAS))
    migrate_order_and_limit(inner, outer, SOURCE_ALIAS)
    return outer


def compute(relation: dlt.Relation, measures: Mapping[TKey, Measure]) -> Dict[TKey, Any]:
    """Computes `measures` over `relation` and returns values coerced to measure data types."""
    dataset = relation.dataset
    capabilities = dataset.sql_client.capabilities
    keys = list(measures)
    aliases = {key: MEASURE_ALIAS_TEMPLATE.format(idx=idx) for idx, key in enumerate(keys)}
    raw_values: Dict[TKey, Any] = {}
    aggregated: List[Tuple[TKey, AggregateMeasure]] = []
    # one query for all grouped measures on the same keys
    groups: Dict[Tuple[Tuple[str, ...], bool], List[Tuple[TKey, GroupedMeasure]]] = {}
    for key, measure in measures.items():
        if isinstance(measure, AggregateMeasure):
            aggregated.append((key, measure))
        elif isinstance(measure, GroupedMeasure):
            groups.setdefault(_build_group_id(measure), []).append((key, measure))
        elif isinstance(measure, QueryMeasure):
            rows = dataset.query(measure.build_query(build_source_subquery(relation))).fetchall()
            raw_values[key] = rows[0][0] if rows else None
        else:
            raise TypeError(f"Can't compute measure of type `{type(measure).__name__}`.")
    # a window over all rows carries the columns of every aggregate of its query, so aggregates
    # of window values (ie. percentiles on bigquery) get a query of their own
    windowed = [(key, measure) for key, measure in aggregated if _has_window(measure)]
    plain = [(key, measure) for key, measure in aggregated if not _has_window(measure)]
    for shared in (plain, windowed):
        if shared:
            query = build_aggregate_query(
                relation, [(aliases[key], measure) for key, measure in shared], capabilities
            )
            raw_values.update(zip((key for key, _ in shared), dataset.query(query).fetchone()))
    for group in groups.values():
        query = build_grouped_query(
            relation, [(aliases[key], measure) for key, measure in group], capabilities
        )
        raw_values.update(zip((key for key, _ in group), dataset.query(query).fetchone()))

    return {key: coerce_measure_value(raw_values[key], measures[key].data_type) for key in keys}


def coerce_measure_value(value: Any, data_type: TColumnType) -> Any:
    """Coerces a value returned by a destination to `data_type`. Naive timestamps are UTC."""
    if value is None:
        return None
    to_type = data_type["data_type"]
    value = coerce_value(to_type, py_type_to_sc_type(type(value)), value)
    if (
        to_type == "timestamp"
        and isinstance(value, datetime.datetime)
        and value.tzinfo is None
        and data_type.get("timezone", True)
    ):
        value = value.replace(tzinfo=datetime.timezone.utc)
    return value


def _has_window(measure: AggregateMeasure) -> bool:
    return any(expression.find(sge.Window) for expression in measure.row_level.values())


def _build_group_id(grouped: GroupedMeasure) -> Tuple[Tuple[str, ...], bool]:
    return tuple(key.sql() for key in grouped.keys), grouped.skip_null_keys


def _rename_columns(renames: Mapping[str, str], node: sge.Expression) -> sge.Expression:
    if isinstance(node, sge.Column) and not node.table and node.name in renames:
        return sge.column(renames[node.name])
    return node


def _make_null_safe(
    null_safe_aggregate: TNullSafeAggregate, node: sge.Expression
) -> sge.Expression:
    if isinstance(node, sge.AggFunc):
        return null_safe_aggregate(node)
    return node
