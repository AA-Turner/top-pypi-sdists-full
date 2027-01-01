from __future__ import annotations

import re
from dataclasses import dataclass, replace
from datetime import date
from typing import Iterable

from .models import CompiledQuery, CrossModuleMetric, Filter, Metric, Module, QueryFilter, QueryRequest
from .rolling import comparison_column, rolling_ratio, validate_windows, window_frame, window_start
from .schema_registry import ColumnRegistry


class CompilationError(ValueError):
    pass


_TIME_GRAIN_SQL = {
    "daily": "DATE_TRUNC({day}, DAY)",
    "weekly": "DATE_TRUNC({day}, WEEK(MONDAY))",
    "monthly": "DATE_TRUNC({day}, MONTH)",
    "quarterly": "DATE_TRUNC({day}, QUARTER)",
    "yearly": "DATE_TRUNC({day}, YEAR)",
}

_COHORT_GRAIN_SQL = {
    "daily": "DAY",
    "weekly": "ISOWEEK",
    "monthly": "MONTH",
    "quarterly": "QUARTER",
    "yearly": "YEAR",
}
_COHORT_ROLLING_DAYS = {
    "daily": 1,
    "weekly": 7,
    "monthly": 30,
    "quarterly": 90,
    "yearly": 365,
}
_COHORT_ROW_LIMIT = 500_000

_OPERATOR_SQL = {
    "equals": "=",
    "not-equals": "!=",
    "less-than": "<",
    "less-than-or-equal": "<=",
    "greater-than": ">",
    "greater-than-or-equal": ">=",
    "in": "IN",
    "not-in": "NOT IN",
    "is": "IS",
    "is-not": "IS NOT",
    "like": "LIKE",
    "not-like": "NOT LIKE",
}

_TIME_COMPARISON_INTERVAL_SQL = {
    "yoy": "INTERVAL 1 YEAR",
    "mom": "INTERVAL 1 MONTH",
    "last-year": "INTERVAL 1 YEAR",
    "last-month": "INTERVAL 1 MONTH",
    "yoy-match-weekday": "INTERVAL 364 DAY",
}

_DEFAULT_TARGET_PROJECT = "demo-project-123456"
_DEFAULT_TARGET_SCHEMA = "analytics_prod"
_DEFAULT_TARGET_TABLE = "fct_targets_monthly"


def _bq_quote_identifier(identifier: str) -> str:
    # BigQuery expects project.dataset.table (or ...column) wrapped as one identifier
    # when project IDs include hyphens.
    return f"`{identifier}`"


def _bq_table_ref(schema: str, table: str, project: str | None = None) -> str:
    if project:
        return _bq_quote_identifier(f"{project}.{schema}.{table}")
    return _bq_quote_identifier(f"{schema}.{table}")


def _bq_quoted_path(*parts: str | None) -> str:
    return ".".join(f"`{part}`" for part in parts if part)


def _bq_column_ref(schema: str, table: str, column: str, project: str | None = None) -> str:
    # BigQuery column refs should be `<project.dataset.table>`.`column`
    return f"{_bq_table_ref(schema, table, project)}.`{column}`"


def _bq_string(value: object) -> str:
    text = str(value)
    return "'" + text.replace("'", "\\'") + "'"


def _sql_literal(value: object) -> str:
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if value is None:
        return "NULL"

    text = str(value).strip()
    upper = text.upper()
    if upper in {"TRUE", "FALSE", "NULL"}:
        return upper
    return _bq_string(text)


def _query_filter_sql(column: str, query_filter: QueryFilter, separator: str = ", ") -> str:
    operators = {"is": "IN", "is-not": "NOT IN"}
    operator = operators.get(query_filter.operator)
    if operator is None:
        raise CompilationError(
            f"Unsupported query filter operator '{query_filter.operator}'. Allowed: is, is-not"
        )
    values = separator.join(_sql_literal(value) for value in query_filter.filter_values)
    return f"{column} {operator} ({values})"


def _iso_date(value: str) -> str:
    # Accepts ISO timestamps (e.g. 2026-01-01T00:00:00Z) and plain YYYY-MM-DD.
    return value.split("T", 1)[0]


def _parse_iso_date(value: str) -> date:
    return date.fromisoformat(_iso_date(value))


def _month_last_day(year: int, month: int) -> int:
    if month == 2:
        leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
        return 29 if leap else 28
    if month in {4, 6, 9, 11}:
        return 30
    return 31


def _month_start(d: date) -> date:
    return date(d.year, d.month, 1)


def _quarter_start(d: date) -> date:
    q_start_month = ((d.month - 1) // 3) * 3 + 1
    return date(d.year, q_start_month, 1)


def _year_start(d: date) -> date:
    return date(d.year, 1, 1)


def _week_start(d: date) -> date:
    # Monday start (matches DATE_TRUNC(..., WEEK(MONDAY)))
    return date.fromordinal(d.toordinal() - d.weekday())


def _shift_months(d: date, delta_months: int) -> date:
    idx = (d.year * 12 + (d.month - 1)) + delta_months
    year = idx // 12
    month = (idx % 12) + 1
    day = min(d.day, _month_last_day(year, month))
    return date(year, month, day)


def _shift_for_comparison(d: date, comparison: str) -> date:
    if comparison in {"yoy", "last-year"}:
        year = d.year - 1
        day = min(d.day, _month_last_day(year, d.month))
        return date(year, d.month, day)
    if comparison in {"mom", "last-month"}:
        return _shift_months(d, -1)
    if comparison == "yoy-match-weekday":
        return date.fromordinal(d.toordinal() - 364)
    return d


def _interval_sql_for_comparison(comparison: str, time_grain: str | None) -> str | None:
    # Weekly buckets are DATE_TRUNC(..., WEEK(MONDAY)); YoY should align week-to-week.
    # A calendar year shift can miss matching buckets, so use a 52-week shift.
    if comparison in {"yoy", "last-year"} and time_grain == "weekly":
        return "INTERVAL 52 WEEK"
    return _TIME_COMPARISON_INTERVAL_SQL.get(comparison)


def _effective_to_date(request: QueryRequest) -> date:
    to_d = _parse_iso_date(request.to_date)

    if request.exclude_today:
        to_d = date.fromordinal(to_d.toordinal() - 1)

    if not request.exclude_open_period:
        return to_d

    grain = request.time_grain
    if grain in {None, "none"}:
        return to_d
    if grain == "daily":
        return date.fromordinal(to_d.toordinal() - 1)
    if grain == "weekly":
        return date.fromordinal(_week_start(to_d).toordinal() - 1)
    if grain == "monthly":
        return date.fromordinal(_month_start(to_d).toordinal() - 1)
    if grain == "quarterly":
        return date.fromordinal(_quarter_start(to_d).toordinal() - 1)
    if grain == "yearly":
        return date.fromordinal(_year_start(to_d).toordinal() - 1)
    return to_d


def _normalize_sql_expression(expression: str) -> str:
    # Engel examples often use double quotes for string literals.
    # Convert them to BigQuery-safe single quotes.
    return re.sub(r'"([^"\\]*(?:\\.[^"\\]*)*)"', lambda m: _bq_string(m.group(1)), expression)


def _cte_body(sql: str) -> str:
    stripped = sql.lstrip()
    if stripped.upper().startswith("WITH "):
        return "SELECT *\nFROM (\n" + sql + "\n)"
    return sql


def _strip_string_literals(expression: str) -> str:
    expression = re.sub(r"'(?:\\'|[^'])*'", "''", expression)
    expression = re.sub(r'"(?:\\"|[^"])*"', '""', expression)
    return expression


def _extract_column_refs(expression: str) -> list[str]:
    cleaned = _strip_string_literals(expression)
    pattern = r"`?[A-Za-z_][A-Za-z0-9_]*`?(?:\.`?[A-Za-z_][A-Za-z0-9_]*`?){1,3}"
    refs = re.findall(pattern, cleaned)
    return [ref.replace("`", "") for ref in refs]


def _alias_from_dimension_id(dimension_id: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_]", "_", dimension_id)


@dataclass(slots=True)
class MetricRef:
    module: Module
    metric: Metric


@dataclass(slots=True)
class ResolvedReference:
    raw: str
    schema: str
    table: str
    column: str
    project: str | None = None

    @property
    def table_key(self) -> str:
        return self.table

    @property
    def quoted(self) -> str:
        return _bq_column_ref(self.schema, self.table, self.column, self.project)


@dataclass(slots=True)
class RelationshipEdge:
    from_table: str
    to_table: str
    from_column: str
    to_column: str
    relationship_type: str
    join_type: str
    source: str


@dataclass(slots=True)
class PathStep:
    edge: RelationshipEdge
    from_table: str
    to_table: str


class SemanticCompiler:
    def __init__(
        self,
        modules: list[Module],
        cross_module_metrics: list[CrossModuleMetric],
        source_files: list,
        *,
        reporting_timezone: str | None = None,
        strict_column_lint: bool = False,
        strict_relationships: bool = False,
        column_registry: ColumnRegistry | None = None,
        target_project: str = _DEFAULT_TARGET_PROJECT,
        target_schema: str = _DEFAULT_TARGET_SCHEMA,
        target_table: str = _DEFAULT_TARGET_TABLE,
    ):
        self.modules = modules
        self.cross_module_metrics = cross_module_metrics
        self.source_files = source_files
        self.reporting_timezone = reporting_timezone
        self.strict_column_lint = strict_column_lint
        self.strict_relationships = strict_relationships
        self.column_registry = column_registry
        self.target_project = target_project
        self.target_schema = target_schema
        self.target_table = target_table
        self.by_module_id = {m.identifier: m for m in modules}
        self.by_table = {m.table: m for m in modules}
        self.by_metric = {
            metric.identifier: MetricRef(module=m, metric=metric)
            for m in modules
            for metric in m.metrics
        }
        self.by_cross_metric = {m.identifier: m for m in cross_module_metrics}
        self.relationship_edges = self._build_relationship_edges()

    def _reporting_date(self, expr: str, *, legacy_cast: bool = False) -> str:
        if self.reporting_timezone is None:
            return f"CAST({expr} AS DATE)" if legacy_cast else f"DATE({expr})"
        zone = _bq_string(self.reporting_timezone)
        return (
            f"CASE TYPEOF({expr}) WHEN 'TIMESTAMP' THEN DATE(CAST({expr} AS TIMESTAMP), {zone}) "
            f"ELSE CAST({expr} AS DATE) END"
        )

    def compile_metric(
        self,
        metric_id: str,
        request: QueryRequest,
        _variant_stack: tuple[str, ...] = (),
    ) -> CompiledQuery:
        if request.cohort:
            if request.rolling_comparisons:
                raise CompilationError("rollingComparisons cannot be combined with cohort")
            return self._compile_cohort_metric(metric_id, request)

        if request.from_date is None or request.to_date is None:
            raise CompilationError("Non-cohort requests require fromDate and toDate")

        if metric_id in self.by_metric and self.by_metric[metric_id].metric.calculation == "metric-variant":
            return self._compile_metric_variant(metric_id, request, _variant_stack)

        if request.rolling_comparisons:
            base_request = self._rolling_comparison_request(metric_id, request)
        else:
            self._validate_legacy_daily_ratio(metric_id, request)
            base_request = self._expanded_request_for_time_comparison(request)
        base_request = self._expanded_request_for_rolling_window(base_request, request)

        if metric_id in self.by_cross_metric:
            compiled = self._compile_cross_metric(self.by_cross_metric[metric_id], base_request)
            return self._apply_request_transforms(compiled, request)

        if metric_id not in self.by_metric:
            raise CompilationError(f"Unknown metric: {metric_id}")

        if len(request.breakdown_dimension_ids) > 2:
            raise CompilationError("Maximum 2 breakdown dimensions are supported")
        if len(set(request.breakdown_dimension_ids)) != len(request.breakdown_dimension_ids):
            raise CompilationError("Duplicate breakdown dimensions are not allowed")

        ref = self.by_metric[metric_id]
        module = ref.module
        metric = ref.metric

        metric_expr = self._metric_expression(module, metric)
        metric_component_exprs = self._metric_component_expressions(module, metric)

        required_table_sources = self._required_table_sources(module, metric, base_request)
        join_clauses, relationship_warnings, relationship_paths = self._build_join_clauses(
            module,
            metric,
            required_table_sources,
        )
        where_clauses = self._build_where_clauses(module, metric, base_request)

        select_clauses: list[str] = []
        group_by_exprs: list[str] = []

        time_expr = self._parse_field_ref(metric.time, module)
        if base_request.time_grain:
            if base_request.time_grain == "none":
                pass
            else:
                if base_request.time_grain not in _TIME_GRAIN_SQL:
                    raise CompilationError(f"Unsupported time grain: {base_request.time_grain}")
                grain_expr = _TIME_GRAIN_SQL[base_request.time_grain].format(day=self._reporting_date(time_expr))
                select_clauses.append(f"  {grain_expr} AS time")
                group_by_exprs.append(grain_expr)

        breakdown_exprs = self._resolve_breakdowns(module, metric, base_request.breakdown_dimension_ids)
        seen_aliases: set[str] = set()
        for dim_id, dim_expr in breakdown_exprs:
            alias = _alias_from_dimension_id(dim_id)
            if alias in seen_aliases:
                raise CompilationError(
                    f"Breakdown alias collision for dimension '{dim_id}' -> '{alias}'. Use non-colliding dimensions."
                )
            seen_aliases.add(alias)
            select_clauses.append(f"  {dim_expr} AS {alias}")
            group_by_exprs.append(dim_expr)

        select_clauses.append(f"  {metric_expr} AS metric")
        include_components = bool(metric_component_exprs and (
            request.cumulative_mode in {"rolling_days", "rolling_months"} or request.rolling_comparisons
        ))
        if include_components:
            numerator_expr, denominator_expr = metric_component_exprs or ("", "")
            select_clauses.append(f"  {numerator_expr} AS metric_numerator")
            select_clauses.append(f"  {denominator_expr} AS metric_denominator")

        from_table = _bq_table_ref(module.schema, module.table, module.project)
        sql_lines = ["SELECT", ",\n".join(select_clauses), f"FROM {from_table}"]

        if join_clauses:
            sql_lines.extend(join_clauses)

        if where_clauses:
            sql_lines.append("WHERE")
            sql_lines.append("  " + "\n  AND ".join(where_clauses))

        if group_by_exprs:
            sql_lines.append("GROUP BY")
            sql_lines.append("  " + ",\n  ".join(group_by_exprs))
            sql_lines.append("ORDER BY")
            sql_lines.append("  " + ", ".join(group_by_exprs))

        compiled = CompiledQuery(
            sql="\n".join(sql_lines),
            metric_id=metric.identifier,
            module_id=module.identifier,
            source_files=self.source_files,
            metadata={
                "calculation": metric.calculation,
                "time_grain": request.time_grain,
                "time_comparison": request.time_comparison,
                "target_series": request.target_series,
                "target_comparison_mode": request.target_comparison_mode,
                "cumulative_mode": request.cumulative_mode,
                "rolling_days": request.rolling_days,
                "rolling_months": request.rolling_months,
                "metric_format": metric.format,
                "has_metric_components": include_components,
                "exclude_open_period": request.exclude_open_period,
                "exclude_today": request.exclude_today,
                "breakdowns": request.breakdown_dimension_ids,
                "required_tables": sorted(required_table_sources.keys()),
                "required_table_sources": {
                    table: sorted(refs) for table, refs in sorted(required_table_sources.items())
                },
                "join_count": len(join_clauses),
                "relationship_paths": relationship_paths,
                "relationship_warning_count": len(relationship_warnings),
                "relationship_warnings": relationship_warnings,
                "where_clause_count": len(where_clauses),
            },
        )
        return self._apply_request_transforms(compiled, request)

    def _compile_cohort_metric(self, metric_id: str, request: QueryRequest) -> CompiledQuery:
        cohort_query = request.cohort
        if cohort_query is None:
            raise CompilationError("Cohort request is missing cohort configuration")
        if metric_id in self.by_cross_metric:
            raise CompilationError("Cohort queries do not support cross-module derived metrics")
        if metric_id not in self.by_metric:
            raise CompilationError(f"Unknown metric: {metric_id}")

        ref = self.by_metric[metric_id]
        module = ref.module
        metric = ref.metric
        if metric.calculation == "metric-variant":
            raise CompilationError("Cohort queries do not support metric-variant metrics")
        if metric.cohort is None:
            raise CompilationError(f"Metric '{metric.identifier}' does not define cohort.time")

        incompatible = []
        if request.from_date is not None or request.to_date is not None:
            incompatible.append("fromDate/toDate")
        if request.time_grain is not None:
            incompatible.append("timeGrain")
        if request.time_comparison is not None:
            incompatible.append("timeComparison")
        if request.target_series is not None:
            incompatible.append("targetSeries")
        if request.target_comparison_mode != "both":
            incompatible.append("targetComparisonMode")
        if request.cumulative_mode is not None:
            incompatible.append("cumulativeMode")
        if request.rolling_days is not None or request.rolling_months is not None:
            incompatible.append("rollingDays/rollingMonths")
        if request.exclude_open_period or request.exclude_today:
            incompatible.append("excludeOpenPeriod/excludeToday")
        if request.breakdown_dimension_ids:
            incompatible.append("breakdownDimensionIds")
        if incompatible:
            raise CompilationError(
                "Cohort requests do not support top-level transforms: " + ", ".join(incompatible)
            )

        try:
            cohort_start_date = _parse_iso_date(cohort_query.start_date)
        except ValueError as exc:
            raise CompilationError(
                f"Invalid cohort startDate '{cohort_query.start_date}'; expected ISO date"
            ) from exc
        expected_start = self._cohort_bucket_start(
            cohort_start_date,
            cohort_query.time_grain,
        )
        if cohort_start_date != expected_start:
            raise CompilationError(
                f"Cohort startDate '{cohort_start_date.isoformat()}' must align to the start "
                f"of a {cohort_query.time_grain} cohort bucket "
                f"('{expected_start.isoformat()}')"
            )
        cohort_start = cohort_start_date.isoformat()

        cohort_unit = self._cohort_grain_unit(cohort_query.time_grain)
        delta_unit = self._cohort_grain_unit(cohort_query.delta_grain)
        if cohort_query.time_calculation not in {"calendar", "rolling"}:
            raise CompilationError(
                "Unsupported cohort timeCalculation "
                f"'{cohort_query.time_calculation}'. Allowed: calendar, rolling"
            )
        rolling_days = None
        if cohort_query.time_calculation == "rolling":
            rolling_days = _COHORT_ROLLING_DAYS[cohort_query.delta_grain]
        cohort_time_ref = self._resolve_reference(
            metric.cohort.time,
            module,
            allow_plain_column=False,
        )
        self._assert_column_exists(cohort_time_ref)

        required_table_sources = self._required_table_sources(module, metric, request)
        if cohort_time_ref.table != module.table:
            required_table_sources.setdefault(cohort_time_ref.table, set()).add("cohort.time")
        join_clauses, relationship_paths = self._build_cohort_join_clauses(
            module,
            metric,
            required_table_sources,
        )

        metric_expr = self._cohort_metric_expression(module, metric)
        activity_time = self._cohort_field_ref(metric.time or "", module)
        cohort_time = self._cohort_column_ref(cohort_time_ref)
        activity_date = self._reporting_date(activity_time, legacy_cast=True)
        cohort_date = self._reporting_date(cohort_time, legacy_cast=True)
        cohort_bucket = f"DATE_TRUNC({cohort_date}, {cohort_unit})"
        if rolling_days is None:
            delta_lines = [
                "  CAST(DATE_DIFF(",
                f"    DATE_TRUNC({activity_date}, {delta_unit}),",
                f"    DATE_TRUNC({cohort_date}, {delta_unit}),",
                f"    {delta_unit}",
                "  ) AS INT64) AS `delta`",
            ]
        else:
            delta_lines = [
                "  CAST(DIV(DATE_DIFF(",
                f"    {activity_date},",
                f"    {cohort_date},",
                "    DAY",
                f"  ), {rolling_days}) AS INT64) AS `delta`",
            ]

        where_clauses = [
            f"{cohort_date} >= {_bq_string(cohort_start)}",
            *self._build_cohort_metric_filters(module, metric, request),
        ]
        base_table = self._cohort_table_ref(module)
        sql_lines = [
            "SELECT",
            f"  {metric_expr} AS `metric`,",
            f"  {cohort_bucket} AS `time`,",
            *delta_lines,
            "FROM",
            f"  {base_table}",
            *join_clauses,
            "WHERE",
            "  " + "\n  AND ".join(where_clauses),
            "GROUP BY",
            "  2, 3",
            "ORDER BY",
            "  2, 3",
            f"LIMIT {_COHORT_ROW_LIMIT}",
        ]

        return CompiledQuery(
            sql="\n".join(sql_lines),
            metric_id=metric.identifier,
            module_id=module.identifier,
            source_files=self.source_files,
            metadata={
                "calculation": metric.calculation,
                "query_type": "cohort",
                "cohort_time": metric.cohort.time,
                "cohort_start_date": cohort_start,
                "cohort_time_grain": cohort_query.time_grain,
                "cohort_delta_grain": cohort_query.delta_grain,
                "cohort_time_calculation": cohort_query.time_calculation,
                "cohort_rolling_days": rolling_days,
                "cohort_row_limit": _COHORT_ROW_LIMIT,
                "required_tables": sorted(required_table_sources.keys()),
                "required_table_sources": {
                    table: sorted(sources)
                    for table, sources in sorted(required_table_sources.items())
                },
                "join_count": len(join_clauses),
                "relationship_paths": relationship_paths,
                "where_clause_count": len(where_clauses),
            },
        )

    @staticmethod
    def _cohort_grain_unit(grain: str) -> str:
        unit = _COHORT_GRAIN_SQL.get(grain)
        if not unit:
            raise CompilationError(
                f"Unsupported cohort grain '{grain}'. Allowed: daily, weekly, monthly, quarterly, yearly"
            )
        return unit

    @staticmethod
    def _cohort_bucket_start(value: date, grain: str) -> date:
        if grain == "daily":
            return value
        if grain == "weekly":
            return _week_start(value)
        if grain == "monthly":
            return _month_start(value)
        if grain == "quarterly":
            return _quarter_start(value)
        if grain == "yearly":
            return _year_start(value)
        raise CompilationError(f"Unsupported cohort grain '{grain}'")

    @staticmethod
    def _cohort_column_ref(ref: ResolvedReference) -> str:
        return _bq_quoted_path(ref.table, ref.column)

    @staticmethod
    def _cohort_table_ref(module: Module) -> str:
        return f"{_bq_quoted_path(module.project, module.schema, module.table)} `{module.table}`"

    def _cohort_field_ref(
        self,
        field: str,
        module: Module,
        *,
        allow_plain_column: bool = False,
    ) -> str:
        resolved = self._resolve_reference(
            field,
            module,
            allow_plain_column=allow_plain_column,
        )
        self._assert_column_exists(resolved)
        return self._cohort_column_ref(resolved)

    def _cohort_metric_expression(self, module: Module, metric: Metric) -> str:
        if metric.calculation == "sum":
            expression = f"SUM({self._cohort_field_ref(metric.value or '', module)})"
        elif metric.calculation == "count":
            expression = "COUNT(*)"
        elif metric.calculation == "count-distinct":
            expression = f"COUNT(DISTINCT {self._cohort_field_ref(metric.distinct_on or '', module)})"
        elif metric.calculation == "ratio":
            numerator = f"SUM({self._cohort_field_ref(metric.numerator or '', module)})"
            denominator = f"SUM({self._cohort_field_ref(metric.denominator or '', module)})"
            expression = f"SAFE_DIVIDE({numerator}, NULLIF({denominator}, 0))"
        elif metric.calculation == "custom-value":
            expression = self._cohort_custom_expression(
                metric.sql_expression or "",
                module,
                metric.identifier,
            )
        elif metric.calculation == "custom-ratio":
            numerator = self._cohort_custom_expression(
                metric.numerator_sql or "",
                module,
                metric.identifier,
            )
            denominator = self._cohort_custom_expression(
                metric.denominator_sql or "",
                module,
                metric.identifier,
            )
            expression = f"SAFE_DIVIDE(({numerator}), NULLIF(({denominator}), 0))"
        else:
            raise CompilationError(
                f"Cohort queries do not support calculation '{metric.calculation}'"
            )

        return f"CAST({expression} AS FLOAT64)"

    def _cohort_custom_expression(
        self,
        expression: str,
        module: Module,
        metric_id: str,
    ) -> str:
        self._lint_custom_expression_references(expression, module, metric_id)
        normalized = _normalize_sql_expression(expression)
        for raw_ref in sorted(_extract_column_refs(expression), key=len, reverse=True):
            resolved = self._resolve_reference(raw_ref, module, allow_plain_column=False)
            parts = raw_ref.split(".")
            quoted_pattern = r"\s*\.\s*".join(
                rf"`?{re.escape(part)}`?" for part in parts
            )
            normalized = re.sub(
                quoted_pattern,
                lambda _: self._cohort_column_ref(resolved),
                normalized,
            )
        return normalized

    def _build_cohort_metric_filters(
        self,
        module: Module,
        metric: Metric,
        request: QueryRequest,
    ) -> list[str]:
        where: list[str] = []
        if request.slice_name:
            matched = [item for item in metric.slices if item.name == request.slice_name]
            if not matched:
                raise CompilationError(
                    f"Unknown slice '{request.slice_name}' for metric '{metric.identifier}'"
                )
            where.append(self._to_cohort_sql_filter(matched[0].filter, module))

        where.extend(self._to_cohort_sql_filter(item, module) for item in metric.filters)

        allowed_dimensions = self._allowed_dimension_ids(module, metric)
        for item in request.filters:
            if item.dimension_id not in allowed_dimensions:
                raise CompilationError(
                    f"Filter dimension '{item.dimension_id}' is not allowed for metric '{metric.identifier}'"
                )
            column = self._cohort_field_ref(
                item.dimension_id,
                module,
                allow_plain_column=True,
            )
            where.append(_query_filter_sql(column, item, separator=","))
        return where

    def _to_cohort_sql_filter(self, item: Filter, module: Module) -> str:
        field = f"{item.table}.{item.column}" if item.table else f"{module.table}.{item.column}"
        column = self._cohort_field_ref(field, module, allow_plain_column=True)
        operator = _OPERATOR_SQL.get(item.operator)
        if not operator:
            raise CompilationError(f"Unsupported operator: {item.operator}")

        if item.operator in {"in", "not-in"}:
            values = [value.strip() for value in item.expression.split(",") if value.strip()]
            return f"{column} {operator} ({','.join(_bq_string(value) for value in values)})"
        if item.operator in {"is", "is-not"}:
            expression = item.expression.strip().upper()
            if expression in {"NULL", "TRUE", "FALSE"}:
                return f"{column} {operator} {expression}"
            return f"{column} {operator} {_bq_string(item.expression.strip())}"
        return f"{column} {operator} {_bq_string(item.expression)}"

    def _build_cohort_join_clauses(
        self,
        module: Module,
        metric: Metric,
        required_table_sources: dict[str, set[str]],
    ) -> tuple[list[str], dict[str, str]]:
        selected_steps: list[PathStep] = []
        relationship_paths: dict[str, str] = {}
        for target_table in sorted(required_table_sources):
            paths = self._find_shortest_paths(module.table, target_table)
            if not paths:
                refs = ", ".join(sorted(required_table_sources[target_table]))
                raise CompilationError(
                    f"Missing relationship path for cohort metric '{metric.identifier}' to "
                    f"table '{target_table}' (referenced by: {refs})"
                )
            if len(paths) > 1:
                signatures = sorted({self._path_signature(path) for path in paths})
                raise CompilationError(
                    f"Ambiguous relationship path for table '{target_table}' in cohort metric "
                    f"'{metric.identifier}': {' | '.join(signatures)}"
                )
            path = paths[0]
            relationship_paths[target_table] = self._path_signature(path)
            selected_steps.extend(path)

        unique_steps: list[PathStep] = []
        seen: set[tuple[str, str, str, str]] = set()
        for step in selected_steps:
            key = (
                step.edge.from_table,
                step.edge.to_table,
                step.from_table,
                step.to_table,
            )
            if key not in seen:
                seen.add(key)
                unique_steps.append(step)

        joins: list[str] = []
        connected = {module.table}
        pending = list(unique_steps)
        while pending:
            progressed = False
            for step in list(pending):
                if step.from_table not in connected or step.to_table in connected:
                    continue

                traversed_from_edge_from = step.from_table == step.edge.from_table
                if step.edge.join_type not in {"left", "inner"}:
                    raise CompilationError(
                        "Cohort queries support left and inner relationship joins; "
                        f"'{step.edge.join_type}' is not supported"
                    )
                if self._is_fanout_risk(step.edge.relationship_type, traversed_from_edge_from):
                    raise CompilationError(
                        "Cohort queries require fanout-safe relationship traversal; "
                        f"'{step.from_table}' -> '{step.to_table}' is "
                        f"'{step.edge.relationship_type}'"
                    )

                from_module = self.by_table[step.from_table]
                to_module = self.by_table[step.to_table]
                from_column = (
                    step.edge.from_column if traversed_from_edge_from else step.edge.to_column
                )
                to_column = (
                    step.edge.to_column if step.to_table == step.edge.to_table else step.edge.from_column
                )
                self._assert_column_exists(
                    ResolvedReference(
                        raw=f"{from_module.table}.{from_column}",
                        project=from_module.project,
                        schema=from_module.schema,
                        table=from_module.table,
                        column=from_column,
                    )
                )
                self._assert_column_exists(
                    ResolvedReference(
                        raw=f"{to_module.table}.{to_column}",
                        project=to_module.project,
                        schema=to_module.schema,
                        table=to_module.table,
                        column=to_column,
                    )
                )
                joins.append(
                    f"{self._join_sql_keyword(step.edge.join_type)} "
                    f"{self._cohort_table_ref(to_module)} ON "
                    f"{_bq_quoted_path(from_module.table, from_column)} = "
                    f"{_bq_quoted_path(to_module.table, to_column)}"
                )
                connected.add(step.to_table)
                pending.remove(step)
                progressed = True

            if not progressed:
                unresolved = ", ".join(sorted({step.to_table for step in pending}))
                raise CompilationError(
                    f"Could not build a connected cohort join plan for metric "
                    f"'{metric.identifier}'. Remaining tables: {unresolved}."
                )

        return joins, relationship_paths

    def _compile_cross_metric(self, cross_metric: CrossModuleMetric, request: QueryRequest) -> CompiledQuery:
        if request.slice_name:
            raise CompilationError("slice_name is not supported for cross module derived-ratio metrics")
        if not request.time_grain:
            raise CompilationError("Cross module derived-ratio metrics require timeGrain")
        if cross_metric.join_on != "time":
            raise CompilationError(
                f"Cross module metric '{cross_metric.identifier}' only supports join_on='time'"
            )
        if cross_metric.numerator_metric in self.by_cross_metric or cross_metric.denominator_metric in self.by_cross_metric:
            raise CompilationError("Nested cross module metrics are not supported")

        numerator_ref = self.by_metric.get(cross_metric.numerator_metric)
        denominator_ref = self.by_metric.get(cross_metric.denominator_metric)
        if not numerator_ref or not denominator_ref:
            raise CompilationError(
                f"Cross module metric '{cross_metric.identifier}' references unknown base metrics"
            )

        if request.breakdown_dimension_ids:
            num_allowed = self._allowed_dimension_ids(numerator_ref.module, numerator_ref.metric)
            den_allowed = self._allowed_dimension_ids(denominator_ref.module, denominator_ref.metric)

            not_in_num = [d for d in request.breakdown_dimension_ids if d not in num_allowed]
            not_in_den = [d for d in request.breakdown_dimension_ids if d not in den_allowed]

            if not_in_num or not_in_den:
                parts = []
                if not_in_num:
                    parts.append(
                        f"not allowed in numerator '{cross_metric.numerator_metric}': {', '.join(not_in_num)}"
                    )
                if not_in_den:
                    parts.append(
                        f"not allowed in denominator '{cross_metric.denominator_metric}': {', '.join(not_in_den)}"
                    )
                raise CompilationError(
                    f"Cross module metric '{cross_metric.identifier}' has incompatible breakdowns: "
                    + "; ".join(parts)
                )

        component_request = QueryRequest(
            from_date=request.from_date,
            to_date=request.to_date,
            time_grain=request.time_grain,
            time_comparison=None,
            target_series=None,
            cumulative_mode=None,
            rolling_days=None,
            rolling_months=None,
            exclude_open_period=request.exclude_open_period,
            exclude_today=request.exclude_today,
            breakdown_dimension_ids=list(request.breakdown_dimension_ids),
            slice_name=request.slice_name,
            filters=list(request.filters),
        )

        numerator = self.compile_metric(cross_metric.numerator_metric, component_request)
        denominator = self.compile_metric(cross_metric.denominator_metric, component_request)

        dim_aliases = [_alias_from_dimension_id(d) for d in request.breakdown_dimension_ids]
        has_time_bucket = request.time_grain != "none"
        legacy_daily_ratio = request.cumulative_mode == "rolling_days"
        independent_components = bool(request.rolling_comparisons) or legacy_daily_ratio
        join_conditions = [
            *(["n.time = d.time"] if has_time_bucket else []),
            *[
                f"n.{a} = d.{a}"
                if has_time_bucket and not independent_components
                else f"n.{a} IS NOT DISTINCT FROM d.{a}"
                for a in dim_aliases
            ],
        ]
        if not join_conditions:
            join_conditions = ["1=1"]

        daily_ratio = "SAFE_DIVIDE(n.metric, NULLIF(d.metric, 0))"
        key_match = " AND ".join(f"n.{alias} IS NOT NULL" for alias in dim_aliases)
        if independent_components and key_match:
            # The ordinary actual does not join null keys. The null partition
            # can still have a valid exact-period comparison.
            daily_ratio = f"IF({key_match}, {daily_ratio}, NULL)"
        visibility = []
        if legacy_daily_ratio:
            visible = {"inner": "n.time IS NOT NULL AND d.time IS NOT NULL", "left": "n.time IS NOT NULL"}.get(cross_metric.join_type, "TRUE")
            if dim_aliases:
                # Null breakdown keys can be combined for exact-period history,
                # but the legacy bucketed actual's ordinary join never matches them.
                nonnull_key = " AND ".join(f"COALESCE(n.{alias}, d.{alias}) IS NOT NULL" for alias in dim_aliases)
                null_sides = {
                    "inner": "ARRAY<STRING>[]",
                    "left": "IF(n.time IS NOT NULL, ['numerator'], ARRAY<STRING>[])",
                    "full": "ARRAY_CONCAT(IF(n.time IS NOT NULL, ['numerator'], ARRAY<STRING>[]), "
                            "IF(d.time IS NOT NULL, ['denominator'], ARRAY<STRING>[]))",
                }[cross_metric.join_type]
                visibility.append(f"  IF({nonnull_key}, IF({visible}, ['both'], ARRAY<STRING>[]), {null_sides}) AS rolling_actual")
            else:
                visibility.append(f"  {visible} AS rolling_actual")
        select_lines = [
            *(["  COALESCE(n.time, d.time) AS time"] if has_time_bucket else []),
            *[f"  COALESCE(n.{a}, d.{a}) AS {a}" for a in dim_aliases],
            f"  {daily_ratio} AS metric",
            "  n.metric AS numerator",
            "  d.metric AS denominator",
            *visibility,
        ]

        order_by = [
            *(["1"] if has_time_bucket else []),
            *[
                str(i + 2) if has_time_bucket else str(i + 1)
                for i in range(len(dim_aliases))
            ],
        ]

        join_sql = {
            "inner": "JOIN",
            "left": "LEFT JOIN",
            "full": "FULL OUTER JOIN",
        }.get(cross_metric.join_type)
        if not join_sql:
            raise CompilationError(
                f"Cross module metric '{cross_metric.identifier}' has unsupported join_type '{cross_metric.join_type}'"
            )

        sql = "\n".join(
            [
                "WITH numerator AS (",
                numerator.sql,
                "),",
                "denominator AS (",
                denominator.sql,
                ")",
                "SELECT",
                ",\n".join(select_lines),
                "FROM numerator n",
                f"{'FULL OUTER JOIN' if independent_components else join_sql} denominator d",
                f"  ON {' AND '.join(join_conditions)}",
                *([f"ORDER BY {', '.join(order_by)}"] if order_by else []),
            ]
        )

        return CompiledQuery(
            sql=sql,
            metric_id=cross_metric.identifier,
            module_id="cross_module_metrics",
            source_files=self.source_files,
            metadata={
                "calculation": cross_metric.calculation,
                "join_on": cross_metric.join_on,
                "join_type": cross_metric.join_type,
                "time_grain": request.time_grain,
                "time_comparison": request.time_comparison,
                "target_series": request.target_series,
                "target_comparison_mode": request.target_comparison_mode,
                "cumulative_mode": request.cumulative_mode,
                "rolling_days": request.rolling_days,
                "rolling_months": request.rolling_months,
                "metric_format": cross_metric.format,
                "has_metric_components": True,
                "exclude_open_period": request.exclude_open_period,
                "exclude_today": request.exclude_today,
                "breakdowns": request.breakdown_dimension_ids,
                "numerator_metric": cross_metric.numerator_metric,
                "denominator_metric": cross_metric.denominator_metric,
            },
        )

    def _build_relationship_edges(self) -> list[RelationshipEdge]:
        edges: list[RelationshipEdge] = []
        for module in self.modules:
            for rel in module.relationships:
                target_module = None
                if rel.to_module:
                    target_module = self.by_module_id.get(rel.to_module)
                if not target_module and rel.to_table:
                    target_module = self.by_table.get(rel.to_table)
                if not target_module:
                    continue

                edges.append(
                    RelationshipEdge(
                        from_table=module.table,
                        to_table=target_module.table,
                        from_column=rel.from_column,
                        to_column=rel.to_column,
                        relationship_type=rel.relationship_type,
                        join_type=rel.join_type,
                        source=rel.name or f"{module.identifier}->{target_module.identifier}",
                    )
                )
        return edges

    def _adjacent_steps(self, table: str) -> list[PathStep]:
        steps: list[PathStep] = []
        for edge in self.relationship_edges:
            if edge.from_table == table:
                steps.append(PathStep(edge=edge, from_table=edge.from_table, to_table=edge.to_table))
            elif edge.to_table == table:
                steps.append(PathStep(edge=edge, from_table=edge.to_table, to_table=edge.from_table))
        return steps

    def _find_shortest_paths(self, base_table: str, target_table: str) -> list[list[PathStep]]:
        if base_table == target_table:
            return [[]]

        dist: dict[str, int] = {base_table: 0}
        parents: dict[str, list[tuple[str, PathStep]]] = {}
        queue = [base_table]

        for current in queue:
            next_dist = dist[current] + 1
            for step in self._adjacent_steps(current):
                nxt = step.to_table
                if nxt not in dist:
                    dist[nxt] = next_dist
                    parents[nxt] = [(current, step)]
                    queue.append(nxt)
                elif dist[nxt] == next_dist:
                    parents.setdefault(nxt, []).append((current, step))

        if target_table not in dist:
            return []

        def build(node: str) -> list[list[PathStep]]:
            if node == base_table:
                return [[]]
            out: list[list[PathStep]] = []
            for prev, step in parents.get(node, []):
                for prefix in build(prev):
                    out.append([*prefix, step])
            return out

        return build(target_table)

    @staticmethod
    def _path_signature(path: list[PathStep]) -> str:
        if not path:
            return "(base)"
        tables = [path[0].from_table, *[step.to_table for step in path]]
        return " -> ".join(tables)

    @staticmethod
    def _join_sql_keyword(join_type: str) -> str:
        mapping = {
            "left": "LEFT JOIN",
            "inner": "JOIN",
            "full": "FULL OUTER JOIN",
            "right": "RIGHT JOIN",
        }
        out = mapping.get(join_type)
        if not out:
            raise CompilationError(f"Unsupported relationship join_type '{join_type}'")
        return out

    @staticmethod
    def _is_fanout_risk(relationship_type: str, traversed_from_edge_from: bool) -> bool:
        if relationship_type == "many-to-many":
            return True
        if relationship_type == "one-to-many":
            return traversed_from_edge_from
        if relationship_type == "many-to-one":
            return not traversed_from_edge_from
        return False

    def _variant_request(self, metric: Metric, request: QueryRequest) -> QueryRequest:
        defaults = metric.query_defaults
        if defaults is None:
            raise CompilationError(f"Metric variant '{metric.identifier}' is missing query_defaults")

        def choose(field: str, requested, default):
            if default is None:
                return requested
            if requested is None:
                return default
            if requested != default:
                raise CompilationError(
                    f"Metric variant '{metric.identifier}' requires {field}={default!r}; got {requested!r}"
                )
            return requested

        return QueryRequest(
            from_date=request.from_date,
            to_date=request.to_date,
            time_grain=choose("timeGrain", request.time_grain, defaults.time_grain),
            time_comparison=request.time_comparison,
            target_series=request.target_series,
            target_comparison_mode=request.target_comparison_mode,
            cumulative_mode=choose("cumulativeMode", request.cumulative_mode, defaults.cumulative_mode),
            rolling_days=choose("rollingDays", request.rolling_days, defaults.rolling_days),
            rolling_months=choose("rollingMonths", request.rolling_months, defaults.rolling_months),
            exclude_open_period=request.exclude_open_period,
            exclude_today=request.exclude_today,
            breakdown_dimension_ids=list(request.breakdown_dimension_ids),
            slice_name=request.slice_name,
            filters=list(request.filters),
            rolling_comparisons=request.rolling_comparisons,
        )

    def _compile_metric_variant(
        self,
        metric_id: str,
        request: QueryRequest,
        variant_stack: tuple[str, ...],
    ) -> CompiledQuery:
        if metric_id in variant_stack:
            cycle = " -> ".join([*variant_stack, metric_id])
            raise CompilationError(f"Metric variant cycle detected: {cycle}")

        ref = self.by_metric[metric_id]
        metric = ref.metric
        if not metric.base_metric:
            raise CompilationError(f"Metric variant '{metric_id}' is missing base_metric")

        compiled = self.compile_metric(
            metric.base_metric,
            self._variant_request(metric, request),
            (*variant_stack, metric_id),
        )
        metadata = dict(compiled.metadata)
        metadata["variant_metric"] = metric_id
        metadata["base_metric"] = metric.base_metric
        return CompiledQuery(
            sql=compiled.sql,
            metric_id=metric_id,
            module_id=ref.module.identifier,
            source_files=compiled.source_files,
            metadata=metadata,
        )

    def _apply_request_transforms(self, compiled: CompiledQuery, request: QueryRequest) -> CompiledQuery:
        if request.rolling_comparisons:
            return self._apply_rolling_comparisons(compiled, request)
        if request.cumulative_mode == "rolling_days" and compiled.metadata["calculation"] in {"ratio", "derived-ratio"}:
            return self._apply_legacy_daily_ratio(compiled, request)
        if request.cumulative_mode == "rolling_months":
            compiled = self._apply_target_comparison(compiled, request)
            compiled = self._apply_cumulative(compiled, request)
            return self._apply_time_comparison(compiled, request)

        compiled = self._apply_time_comparison(compiled, request)
        compiled = self._apply_target_comparison(compiled, request)
        return self._apply_cumulative(compiled, request)

    def _validate_legacy_daily_ratio(self, metric_id: str, request: QueryRequest) -> None:
        if request.cumulative_mode != "rolling_days":
            return
        cross_metric = self.by_cross_metric.get(metric_id)
        ref = self.by_metric.get(metric_id)
        calculation = cross_metric.calculation if cross_metric else ref.metric.calculation if ref else None
        if calculation not in {"ratio", "custom-ratio", "derived-ratio"}:
            return
        if request.time_grain != "daily":
            raise CompilationError("cumulativeMode 'rolling_days' requires timeGrain='daily'")
        if type(request.rolling_days) is not int or request.rolling_days <= 0:
            raise CompilationError("rollingDays must be a positive integer for cumulativeMode='rolling_days'")
        if calculation == "custom-ratio":
            raise CompilationError("rolling_days cannot safely roll arbitrary custom-ratio expressions")
        if request.time_comparison or request.target_series:
            raise CompilationError("rolling_days ratios cannot be combined with timeComparison or targets")
        if cross_metric:
            self._require_additive_ratio_components(cross_metric)
        self._rolling_breakdown_aliases(request)

    def _apply_legacy_daily_ratio(self, compiled: CompiledQuery, request: QueryRequest) -> CompiledQuery:
        cross_ratio = compiled.metadata["calculation"] == "derived-ratio"
        components = self._rolling_component_columns(compiled.metadata["calculation"])
        assert components is not None and request.rolling_days is not None
        dimensions = [_alias_from_dimension_id(dimension) for dimension in request.breakdown_dimension_ids]
        frame = window_frame("day", request.rolling_days, dimensions, include_current=True)
        excludes = "metric" if cross_ratio else "metric, metric_numerator, metric_denominator"
        ratio_sql = self._rolling_ratio_sql(compiled, components, frame)
        if cross_ratio and dimensions:
            projection = (
                "SELECT rolled.* EXCEPT(rolling_actual) REPLACE("
                "IF(side = 'denominator', NULL, numerator) AS numerator, "
                "IF(side = 'numerator', NULL, denominator) AS denominator) "
                "FROM rolled CROSS JOIN UNNEST(rolling_actual) AS side"
            )
        elif cross_ratio:
            projection = "SELECT * EXCEPT(rolling_actual) FROM rolled WHERE rolling_actual"
        else:
            projection = "SELECT * FROM rolled"
        lines = [
            "WITH base AS (", _cte_body(compiled.sql), "),", "rolled AS (",
            f"  SELECT * EXCEPT({excludes}), metric AS metric_base,",
            f"    {ratio_sql} AS metric",
            "  FROM base", ")",
            projection,
            f"ORDER BY {', '.join(['time', *dimensions])}",
        ]
        return replace(compiled, sql="\n".join(lines))

    def _rolling_comparison_request(self, metric_id: str, request: QueryRequest) -> QueryRequest:
        if request.cumulative_mode or request.target_series or request.time_comparison:
            raise CompilationError("rollingComparisons cannot be combined with cumulativeMode, targets, or timeComparison")
        start = _parse_iso_date(request.from_date)
        try:
            validate_windows(request.rolling_comparisons, request.time_grain, start)
            history_start = min(window_start(start, window) for window in request.rolling_comparisons)
        except (ValueError, OverflowError) as exc:
            raise CompilationError(str(exc)) from exc
        self._rolling_breakdown_aliases(request)
        cross_metric = self.by_cross_metric.get(metric_id)
        metric_ref = self.by_metric.get(metric_id)
        if cross_metric:
            self._require_additive_ratio_components(cross_metric)
        elif not metric_ref or metric_ref.metric.calculation not in {"sum", "count", "ratio"}:
            raise CompilationError(f"Metric '{metric_id}' cannot be safely rolled from pre-aggregated buckets")
        if (cross_metric or metric_ref.metric.calculation == "ratio") and any(
            window.aggregation is not None for window in request.rolling_comparisons
        ):
            raise CompilationError("rollingComparisons ratios use component totals and do not accept aggregation")
        return replace(request, from_date=history_start.isoformat())

    @staticmethod
    def _rolling_breakdown_aliases(request: QueryRequest) -> None:
        if len(request.breakdown_dimension_ids) > 2:
            raise CompilationError("Maximum 2 breakdown dimensions are supported")
        aliases = [_alias_from_dimension_id(dimension).casefold() for dimension in request.breakdown_dimension_ids]
        reserved = {"time", "metric", "metric_base", "metric_numerator", "metric_denominator", "numerator", "denominator", "rolling_actual", "side"}
        reserved.update(comparison_column(window) for window in request.rolling_comparisons)
        if len(aliases) != len(set(aliases)) or reserved.intersection(aliases):
            raise CompilationError("Rolling windows require unique, non-reserved breakdown aliases")

    def _require_additive_ratio_components(self, metric: CrossModuleMetric) -> None:
        for component_id in (metric.numerator_metric, metric.denominator_metric):
            component = self.by_metric.get(component_id)
            if not component or component.metric.calculation not in {"sum", "count"}:
                raise CompilationError(f"Ratio '{metric.identifier}' requires additive rolling components: '{component_id}'")

    def _apply_rolling_comparisons(self, compiled: CompiledQuery, request: QueryRequest) -> CompiledQuery:
        calculation = compiled.metadata["calculation"]
        dimensions = [_alias_from_dimension_id(dimension) for dimension in request.breakdown_dimension_ids]
        components = self._rolling_component_columns(calculation)
        excludes = f" EXCEPT({', '.join(components)})" if components else ""
        projections = []
        for window in request.rolling_comparisons:
            frame = window_frame(window.unit, window.periods, dimensions)
            if components:
                expression = self._rolling_ratio_sql(compiled, components, frame)
            else:
                reducer = "AVG" if window.aggregation == "average" else "SUM"
                expression = f"{reducer}(metric) OVER ({frame})"
            projections.append(f"    {expression} AS {comparison_column(window)}")
        start = _iso_date(request.from_date)
        order_by = ", ".join(["time", *dimensions])
        return replace(
            compiled,
            sql="\n".join([
                "WITH base AS (", _cte_body(compiled.sql), "),", "compared AS (",
                f"  SELECT *{excludes},", ",\n".join(projections), "  FROM base", ")",
                "SELECT * FROM compared", f"WHERE time >= DATE '{start}'", f"ORDER BY {order_by}",
            ]),
            metadata={**compiled.metadata, "rolling_comparisons": [comparison_column(window) for window in request.rolling_comparisons]},
        )

    def _rolling_ratio_sql(self, compiled: CompiledQuery, components: tuple[str, str], frame: str) -> str:
        metadata = compiled.metadata
        empty_count_columns = ()
        if metadata["calculation"] == "derived-ratio" and not metadata["breakdowns"]:
            # Exact-period aggregates without GROUP BY return COUNT(*) = 0
            # even if every input bucket is absent. Grouped counts have no row.
            empty_count_columns = tuple(column for column in components
                                        if self.by_metric[metadata[f"{column}_metric"]].metric.calculation == "count")
        return rolling_ratio(*components, frame, empty_count_columns)

    @staticmethod
    def _rolling_component_columns(calculation: str) -> tuple[str, str] | None:
        if calculation == "derived-ratio":
            return "numerator", "denominator"
        if calculation in {"ratio", "custom-ratio"}:
            return "metric_numerator", "metric_denominator"
        return None

    def _expanded_request_for_rolling_window(
        self,
        base_request: QueryRequest,
        original_request: QueryRequest,
    ) -> QueryRequest:
        if original_request.cumulative_mode != "rolling_months":
            return base_request

        months = original_request.rolling_months or 0
        if months <= 1:
            return base_request

        from_d = _parse_iso_date(base_request.from_date)
        shifted_from = _shift_months(_month_start(from_d), -(months - 1))
        return QueryRequest(
            from_date=f"{shifted_from.isoformat()}T00:00:00Z",
            to_date=base_request.to_date,
            time_grain=base_request.time_grain,
            time_comparison=base_request.time_comparison,
            target_series=base_request.target_series,
            cumulative_mode=base_request.cumulative_mode,
            rolling_days=base_request.rolling_days,
            rolling_months=base_request.rolling_months,
            exclude_open_period=base_request.exclude_open_period,
            exclude_today=base_request.exclude_today,
            breakdown_dimension_ids=list(base_request.breakdown_dimension_ids),
            slice_name=base_request.slice_name,
            filters=list(base_request.filters),
        )

    def _expanded_request_for_time_comparison(self, request: QueryRequest) -> QueryRequest:
        comparison = request.time_comparison
        if not comparison:
            return request

        # For time_grain='none', we compare two separately compiled windows (current vs shifted).
        # No expanded base window is needed.
        if request.time_grain == "none":
            return request

        from_d = _parse_iso_date(request.from_date)
        shifted_from = _shift_for_comparison(from_d, comparison)

        return QueryRequest(
            from_date=f"{shifted_from.isoformat()}T00:00:00Z",
            to_date=request.to_date,
            time_grain=request.time_grain,
            time_comparison=None,
            target_series=None,
            cumulative_mode=None,
            rolling_days=None,
            rolling_months=None,
            exclude_open_period=request.exclude_open_period,
            exclude_today=request.exclude_today,
            breakdown_dimension_ids=list(request.breakdown_dimension_ids),
            slice_name=request.slice_name,
            filters=list(request.filters),
        )

    def _apply_time_comparison(self, compiled: CompiledQuery, request: QueryRequest) -> CompiledQuery:
        comparison = request.time_comparison
        if not comparison:
            return compiled

        if not request.time_grain:
            raise CompilationError("timeComparison requires timeGrain")

        if comparison == "yoy-match-weekday" and request.time_grain != "daily":
            raise CompilationError("timeComparison 'YoY (Match Weekday)' requires daily timeGrain")

        interval_sql = _interval_sql_for_comparison(comparison, request.time_grain)
        if not interval_sql:
            raise CompilationError(f"Unsupported timeComparison '{comparison}'")

        dim_aliases = [_alias_from_dimension_id(d) for d in request.breakdown_dimension_ids]

        if request.time_grain == "none":
            from_d = _parse_iso_date(request.from_date)
            to_d = _effective_to_date(request)
            prev_from = _shift_for_comparison(from_d, comparison)
            prev_to = _shift_for_comparison(to_d, comparison)
            prev_request = QueryRequest(
                from_date=f"{prev_from.isoformat()}T00:00:00Z",
                to_date=f"{prev_to.isoformat()}T23:59:59Z",
                time_grain="none",
                time_comparison=None,
                target_series=None,
                cumulative_mode=None,
                rolling_days=None,
                rolling_months=None,
                # Dates are already shifted/clipped above; avoid applying exclusion flags twice.
                exclude_open_period=False,
                exclude_today=False,
                breakdown_dimension_ids=list(request.breakdown_dimension_ids),
                slice_name=request.slice_name,
                filters=list(request.filters),
            )
            prev_compiled = self.compile_metric(compiled.metric_id, prev_request)

            select_lines = ["  curr.*", "  prev.metric AS comparison_value"]
            if comparison in {"yoy", "mom", "yoy-match-weekday"}:
                select_lines.append(
                    "  SAFE_MULTIPLY(SAFE_DIVIDE(curr.metric - prev.metric, NULLIF(prev.metric, 0)), 100) "
                    "AS comparison_percentage"
                )

            join_conditions = [
                *[f"curr.{a} IS NOT DISTINCT FROM prev.{a}" for a in dim_aliases]
            ]
            if not join_conditions:
                join_conditions = ["1=1"]

            order_by = [*[f"curr.{a}" for a in dim_aliases]]

            sql_lines = [
                "WITH curr AS (",
                compiled.sql,
                "),",
                "prev AS (",
                prev_compiled.sql,
                ")",
                "SELECT",
                ",\n".join(select_lines),
                "FROM curr",
                "LEFT JOIN prev",
                f"  ON {' AND '.join(join_conditions)}",
            ]
            if order_by:
                sql_lines.append(f"ORDER BY {', '.join(order_by)}")
            sql = "\n".join(sql_lines)
        else:
            join_conditions = [f"prev.time = DATE_SUB(curr.time, {interval_sql})"]
            join_conditions.extend([f"curr.{a} = prev.{a}" for a in dim_aliases])

            start_bucket = _TIME_GRAIN_SQL[request.time_grain].format(day=f"DATE('{_iso_date(request.from_date)}')")
            end_bucket = _TIME_GRAIN_SQL[request.time_grain].format(day=f"DATE('{_effective_to_date(request).isoformat()}')")

            select_lines = ["  curr.*", "  prev.metric AS comparison_value"]
            if comparison in {"yoy", "mom", "yoy-match-weekday"}:
                select_lines.append(
                    "  SAFE_MULTIPLY(SAFE_DIVIDE(curr.metric - prev.metric, NULLIF(prev.metric, 0)), 100) "
                    "AS comparison_percentage"
                )

            order_by = ["curr.time", *[f"curr.{a}" for a in dim_aliases]]

            sql = "\n".join(
                [
                    "WITH base AS (",
                    compiled.sql,
                    ")",
                    "SELECT",
                    ",\n".join(select_lines),
                    "FROM base curr",
                    "LEFT JOIN base prev",
                    f"  ON {' AND '.join(join_conditions)}",
                    "WHERE",
                    f"  curr.time >= {start_bucket}",
                    f"  AND curr.time <= {end_bucket}",
                    f"ORDER BY {', '.join(order_by)}",
                ]
            )

        metadata = dict(compiled.metadata)
        metadata["time_comparison"] = comparison
        metadata["time_comparison_interval"] = interval_sql

        return CompiledQuery(
            sql=sql,
            metric_id=compiled.metric_id,
            module_id=compiled.module_id,
            source_files=compiled.source_files,
            metadata=metadata,
        )

    def _target_dimensions_for_request(self, compiled: CompiledQuery, request: QueryRequest) -> list[dict[str, str]]:
        dims = []
        for dim_id in request.breakdown_dimension_ids:
            dim_col = dim_id.split(".")[-1]
            dims.append(
                {
                    "dimension_id": dim_id,
                    "dimension_column": dim_col,
                    "alias": _alias_from_dimension_id(dim_id),
                    "target_column": self._target_column_for_dimension_id(compiled, dim_id),
                }
            )
        return dims

    def _target_column_for_dimension_id(self, compiled: CompiledQuery, dimension_id: str) -> str:
        dim_col = dimension_id.split(".")[-1]

        module = self.by_module_id.get(compiled.module_id)
        if not module:
            return dim_col

        for dim in module.dimensions:
            if dim.column == dim_col:
                return dim.target_column or dim.column

        return dim_col

    def _target_metric_name(self, compiled: CompiledQuery) -> str:
        module = self.by_module_id.get(compiled.module_id)
        if module:
            for metric in module.metrics:
                if metric.identifier == compiled.metric_id:
                    return metric.target_name or metric.identifier

        cross_metric = self.by_cross_metric.get(compiled.metric_id)
        if cross_metric:
            return cross_metric.target_name or cross_metric.identifier

        return compiled.metric_id

    def _same_module_ratio_component_refs(self, compiled: CompiledQuery) -> tuple[MetricRef, MetricRef] | None:
        module = self.by_module_id.get(compiled.module_id)
        if not module:
            return None

        ratio_metric = next((metric for metric in module.metrics if metric.identifier == compiled.metric_id), None)
        if not ratio_metric or ratio_metric.calculation != "ratio":
            return None
        if not ratio_metric.numerator or not ratio_metric.denominator:
            return None

        numerator_ref = self._resolve_reference(ratio_metric.numerator, module, allow_plain_column=False)
        denominator_ref = self._resolve_reference(ratio_metric.denominator, module, allow_plain_column=False)

        def matching_sum_metric(target_ref: ResolvedReference) -> MetricRef | None:
            matches = []
            for candidate in module.metrics:
                if candidate.identifier == ratio_metric.identifier:
                    continue
                if candidate.calculation != "sum" or not candidate.value:
                    continue
                if candidate.time != ratio_metric.time:
                    continue
                if candidate.filters != ratio_metric.filters:
                    continue
                candidate_ref = self._resolve_reference(candidate.value, module, allow_plain_column=False)
                if (
                    candidate_ref.project == target_ref.project
                    and candidate_ref.schema == target_ref.schema
                    and candidate_ref.table == target_ref.table
                    and candidate_ref.column == target_ref.column
                ):
                    matches.append(MetricRef(module=module, metric=candidate))

            if len(matches) == 1:
                return matches[0]
            return None

        numerator_metric_ref = matching_sum_metric(numerator_ref)
        denominator_metric_ref = matching_sum_metric(denominator_ref)
        if not numerator_metric_ref or not denominator_metric_ref:
            return None

        return numerator_metric_ref, denominator_metric_ref

    def _target_join_conditions(self, request: QueryRequest, target_alias: str) -> list[str]:
        join_conditions = []
        if request.time_grain and request.time_grain != "none":
            join_conditions.append(f"curr.time = {target_alias}.time")
        dimension_operator = (
            "IS NOT DISTINCT FROM" if request.time_grain == "none" else "="
        )
        join_conditions.extend(
            [
                f"curr.{_alias_from_dimension_id(dim_id)} {dimension_operator} "
                f"{target_alias}.{_alias_from_dimension_id(dim_id)}"
                for dim_id in request.breakdown_dimension_ids
            ]
        )
        if not join_conditions:
            return ["1=1"]
        return join_conditions

    def _target_order_by(self, request: QueryRequest) -> list[str]:
        order_by = []
        if request.time_grain and request.time_grain != "none":
            order_by.append("curr.time")
        order_by.extend([f"curr.{_alias_from_dimension_id(dim_id)}" for dim_id in request.breakdown_dimension_ids])
        return order_by

    def _target_expanded_from(self, request: QueryRequest) -> date | None:
        """Expand the target query's start date so joined monthly target rows cover
        the rolling-months history window. Mirrors ``_expanded_request_for_rolling_window``."""
        if request.cumulative_mode != "rolling_months":
            return None
        months = request.rolling_months or 0
        if months <= 1:
            return None
        return _shift_months(_month_start(_parse_iso_date(request.from_date)), -(months - 1))

    def _build_target_query(
        self,
        compiled: CompiledQuery,
        request: QueryRequest,
        expanded_from: date | None = None,
    ) -> tuple[str, list[dict[str, str]], str]:
        target_metric_name = self._target_metric_name(compiled)
        target_table = _bq_table_ref(self.target_schema, self.target_table, self.target_project)
        target_time = _bq_column_ref(self.target_schema, self.target_table, "time", self.target_project)
        target_metric = _bq_column_ref(self.target_schema, self.target_table, "metric", self.target_project)
        target_series = _bq_column_ref(self.target_schema, self.target_table, "series", self.target_project)
        target_value = _bq_column_ref(self.target_schema, self.target_table, "value", self.target_project)

        target_dims = self._target_dimensions_for_request(compiled, request)

        from_date = (expanded_from or _parse_iso_date(request.from_date)).isoformat()
        to_date = _effective_to_date(request).isoformat()

        target_filter_clauses = []
        target_filter_columns: list[str] = []
        for f in request.filters:
            target_col_name = self._target_column_for_dimension_id(compiled, f.dimension_id)
            target_filter_columns.append(target_col_name)
            target_col = _bq_column_ref(self.target_schema, self.target_table, target_col_name, self.target_project)
            target_filter_clauses.append(_query_filter_sql(target_col, f))

        target_required_columns = {
            "time",
            "metric",
            "series",
            "value",
            *(d["target_column"] for d in target_dims),
            *target_filter_columns,
        }
        for col in sorted(target_required_columns):
            self._assert_column_exists(
                ResolvedReference(
                    raw=f"{self.target_schema}.{self.target_table}.{col}",
                    project=self.target_project,
                    schema=self.target_schema,
                    table=self.target_table,
                    column=col,
                )
            )

        target_select = []
        target_group = []
        target_day = self._reporting_date(target_time)

        if request.time_grain and request.time_grain != "none":
            if request.time_grain not in _TIME_GRAIN_SQL:
                raise CompilationError(f"Unsupported time grain for targets: {request.time_grain}")
            target_grain_expr = _TIME_GRAIN_SQL[request.time_grain].format(day=target_day)
            target_select.append(f"  {target_grain_expr} AS time")
            target_group.append(target_grain_expr)

        for dim in target_dims:
            col = _bq_column_ref(
                self.target_schema,
                self.target_table,
                dim["target_column"],
                self.target_project,
            )
            target_select.append(f"  {col} AS {dim['alias']}")
            target_group.append(col)

        target_select.append(f"  SUM({target_value}) AS target_value")

        target_sql_lines = [
            "SELECT",
            ",\n".join(target_select),
            f"FROM {target_table}",
            "WHERE",
            f"  {target_series} = {_bq_string(request.target_series)}",
            f"  AND {target_metric} = {_bq_string(target_metric_name)}",
            f"  AND {target_day} >= DATE('{from_date}')",
            f"  AND {target_day} <= DATE('{to_date}')",
            *[f"  AND {c}" for c in target_filter_clauses],
        ]
        if target_group:
            target_sql_lines.extend(["GROUP BY", "  " + ",\n  ".join(target_group)])
        return "\n".join(target_sql_lines), target_dims, target_metric_name

    def _apply_target_comparison(self, compiled: CompiledQuery, request: QueryRequest) -> CompiledQuery:
        if not request.target_series:
            return compiled

        output_mode = request.target_comparison_mode
        order_by = self._target_order_by(request)
        ratio_component_refs = self._same_module_ratio_component_refs(compiled)
        cross_metric = self.by_cross_metric.get(compiled.metric_id)

        if ratio_component_refs:
            numerator_ref, denominator_ref = ratio_component_refs
            numerator_compiled = CompiledQuery(
                sql="",
                metric_id=numerator_ref.metric.identifier,
                module_id=numerator_ref.module.identifier,
                source_files=compiled.source_files,
            )
            denominator_compiled = CompiledQuery(
                sql="",
                metric_id=denominator_ref.metric.identifier,
                module_id=denominator_ref.module.identifier,
                source_files=compiled.source_files,
            )

            expanded_from = self._target_expanded_from(request)
            numerator_target_sql, _, numerator_target_metric_name = self._build_target_query(numerator_compiled, request, expanded_from)
            denominator_target_sql, _, denominator_target_metric_name = self._build_target_query(denominator_compiled, request, expanded_from)

            numerator_join_conditions = self._target_join_conditions(request, "nt")
            denominator_join_conditions = self._target_join_conditions(request, "dt")
            target_value_expr = "SAFE_DIVIDE(nt.target_value, NULLIF(dt.target_value, 0))"

            select_lines = ["  curr.*"]
            if output_mode in {"value", "both"}:
                select_lines.append(f"  {target_value_expr} AS target_value")
            if output_mode in {"percentage", "both"}:
                select_lines.append(
                    "  SAFE_MULTIPLY(SAFE_DIVIDE(curr.metric - ("
                    + target_value_expr
                    + "), NULLIF(("
                    + target_value_expr
                    + "), 0)), 100) AS target_comparison_percentage"
                )

            sql_lines = [
                "WITH curr AS (",
                compiled.sql,
                "),",
                "numerator_targets AS (",
                numerator_target_sql,
                "),",
                "denominator_targets AS (",
                denominator_target_sql,
                ")",
                "SELECT",
                ",\n".join(select_lines),
                "FROM curr",
                "LEFT JOIN numerator_targets nt",
                f"  ON {' AND '.join(numerator_join_conditions)}",
                "LEFT JOIN denominator_targets dt",
                f"  ON {' AND '.join(denominator_join_conditions)}",
            ]
            if order_by:
                sql_lines.append("ORDER BY " + ", ".join(order_by))
            sql = "\n".join(sql_lines)

            metadata = dict(compiled.metadata)
            metadata["target_series"] = request.target_series
            metadata["target_comparison_mode"] = output_mode
            metadata["target_table"] = f"{self.target_project}.{self.target_schema}.{self.target_table}"
            metadata["target_metric_name"] = None
            metadata["target_numerator_metric_name"] = numerator_target_metric_name
            metadata["target_denominator_metric_name"] = denominator_target_metric_name

            return CompiledQuery(
                sql=sql,
                metric_id=compiled.metric_id,
                module_id=compiled.module_id,
                source_files=compiled.source_files,
                metadata=metadata,
            )

        if cross_metric and cross_metric.calculation == "derived-ratio":
            numerator_ref = self.by_metric.get(cross_metric.numerator_metric)
            denominator_ref = self.by_metric.get(cross_metric.denominator_metric)
            if not numerator_ref or not denominator_ref:
                raise CompilationError(
                    f"Cross module metric '{cross_metric.identifier}' references unknown base metrics"
                )

            numerator_compiled = CompiledQuery(
                sql="",
                metric_id=cross_metric.numerator_metric,
                module_id=numerator_ref.module.identifier,
                source_files=compiled.source_files,
            )
            denominator_compiled = CompiledQuery(
                sql="",
                metric_id=cross_metric.denominator_metric,
                module_id=denominator_ref.module.identifier,
                source_files=compiled.source_files,
            )

            expanded_from = self._target_expanded_from(request)
            numerator_target_sql, _, numerator_target_metric_name = self._build_target_query(numerator_compiled, request, expanded_from)
            denominator_target_sql, _, denominator_target_metric_name = self._build_target_query(denominator_compiled, request, expanded_from)

            numerator_join_conditions = self._target_join_conditions(request, "nt")
            denominator_join_conditions = self._target_join_conditions(request, "dt")
            target_value_expr = "SAFE_DIVIDE(nt.target_value, NULLIF(dt.target_value, 0))"

            select_lines = ["  curr.*"]
            if output_mode in {"value", "both"}:
                select_lines.append(f"  {target_value_expr} AS target_value")
            if output_mode in {"percentage", "both"}:
                select_lines.append(
                    "  SAFE_MULTIPLY(SAFE_DIVIDE(curr.metric - ("
                    + target_value_expr
                    + "), NULLIF(("
                    + target_value_expr
                    + "), 0)), 100) AS target_comparison_percentage"
                )

            sql_lines = [
                "WITH curr AS (",
                compiled.sql,
                "),",
                "numerator_targets AS (",
                numerator_target_sql,
                "),",
                "denominator_targets AS (",
                denominator_target_sql,
                ")",
                "SELECT",
                ",\n".join(select_lines),
                "FROM curr",
                "LEFT JOIN numerator_targets nt",
                f"  ON {' AND '.join(numerator_join_conditions)}",
                "LEFT JOIN denominator_targets dt",
                f"  ON {' AND '.join(denominator_join_conditions)}",
            ]
            if order_by:
                sql_lines.append("ORDER BY " + ", ".join(order_by))
            sql = "\n".join(sql_lines)

            metadata = dict(compiled.metadata)
            metadata["target_series"] = request.target_series
            metadata["target_comparison_mode"] = output_mode
            metadata["target_table"] = f"{self.target_project}.{self.target_schema}.{self.target_table}"
            metadata["target_metric_name"] = None
            metadata["target_numerator_metric_name"] = numerator_target_metric_name
            metadata["target_denominator_metric_name"] = denominator_target_metric_name

            return CompiledQuery(
                sql=sql,
                metric_id=compiled.metric_id,
                module_id=compiled.module_id,
                source_files=compiled.source_files,
                metadata=metadata,
            )

        target_sql, target_dims, target_metric_name = self._build_target_query(compiled, request, self._target_expanded_from(request))
        join_conditions = self._target_join_conditions(request, "t")

        select_lines = ["  curr.*"]
        if output_mode in {"value", "both"}:
            select_lines.append("  t.target_value")
        if output_mode in {"percentage", "both"}:
            select_lines.append(
                "  SAFE_MULTIPLY(SAFE_DIVIDE(curr.metric - t.target_value, NULLIF(t.target_value, 0)), 100) "
                "AS target_comparison_percentage"
            )

        sql_lines = [
            "WITH curr AS (",
            compiled.sql,
            "),",
            "targets AS (",
            target_sql,
            ")",
            "SELECT",
            ",\n".join(select_lines),
            "FROM curr",
            "LEFT JOIN targets t",
            f"  ON {' AND '.join(join_conditions)}",
        ]
        if order_by:
            sql_lines.append("ORDER BY " + ", ".join(order_by))
        sql = "\n".join(sql_lines)

        metadata = dict(compiled.metadata)
        metadata["target_series"] = request.target_series
        metadata["target_comparison_mode"] = output_mode
        metadata["target_table"] = f"{self.target_project}.{self.target_schema}.{self.target_table}"
        metadata["target_metric_name"] = target_metric_name

        return CompiledQuery(
            sql=sql,
            metric_id=compiled.metric_id,
            module_id=compiled.module_id,
            source_files=compiled.source_files,
            metadata=metadata,
        )

    def _rolling_months_metric_sql(
        self,
        months: int,
        request: QueryRequest,
        compiled: CompiledQuery,
    ) -> tuple[str, list[str]]:
        dim_aliases = [_alias_from_dimension_id(d) for d in request.breakdown_dimension_ids]
        dimension_match = " AND ".join(
            f"hist.{a} IS NOT DISTINCT FROM curr.{a}" for a in dim_aliases
        )
        if dimension_match:
            dimension_match = "\n    AND " + dimension_match

        window_predicate = (
            f"hist.time BETWEEN DATE_SUB(curr.time, INTERVAL {months - 1} MONTH) AND curr.time"
            + dimension_match
        )

        has_components = bool(compiled.metadata.get("has_metric_components"))
        except_cols = ["metric"]
        select_lines = ["  curr.metric AS metric_base"]

        if has_components:
            component_cols = ["metric_numerator", "metric_denominator"]
            if compiled.metadata.get("calculation") == "derived-ratio":
                component_cols = ["numerator", "denominator"]
            except_cols.extend(component_cols)
            numerator_col, denominator_col = component_cols
            ratio_expr = (
                "SAFE_DIVIDE((SELECT SUM(hist."
                + numerator_col
                + ") FROM base hist WHERE "
                + window_predicate
                + "), NULLIF((SELECT SUM(hist."
                + denominator_col
                + ") FROM base hist WHERE "
                + window_predicate
                + "), 0))"
            )
            select_lines.append(f"  {ratio_expr} AS metric")
        else:
            calculation = str(compiled.metadata.get("calculation", ""))
            if calculation in {"count-distinct", "custom-value"}:
                raise CompilationError(
                    "cumulativeMode 'rolling_months' supports additive metrics and ratios; "
                    f"'{calculation}' cannot be safely rolled from pre-aggregated buckets"
                )
            select_lines.append(
                "  (SELECT SUM(hist.metric) FROM base hist WHERE " + window_predicate + ") AS metric"
            )

        # Roll target_value with the same trailing window, mirroring how
        # _apply_cumulative (mtd/ytd) cumulates joined targets alongside the metric.
        target_mode = str(compiled.metadata.get("target_comparison_mode", "both"))
        has_target = bool(compiled.metadata.get("target_series"))
        if has_target:
            if target_mode not in {"value", "both"}:
                raise CompilationError(
                    "cumulativeMode 'rolling_months' with targetSeries requires "
                    "targetComparisonMode 'value' or 'both'"
                )
            except_cols.append("target_value")
            rolled_target = (
                "(SELECT SUM(hist.target_value) FROM base hist WHERE " + window_predicate + ")"
            )
            select_lines.append("  curr.target_value AS target_value_base")
            select_lines.append(f"  {rolled_target} AS target_value")
            if target_mode == "both":
                except_cols.append("target_comparison_percentage")
                rolled_metric = "(SELECT SUM(hist.metric) FROM base hist WHERE " + window_predicate + ")"
                select_lines.append(
                    "  SAFE_MULTIPLY(SAFE_DIVIDE("
                    + rolled_metric
                    + " - "
                    + rolled_target
                    + ", NULLIF("
                    + rolled_target
                    + ", 0)), 100) AS target_comparison_percentage"
                )

        return f"curr.* EXCEPT({', '.join(except_cols)})", select_lines

    def _apply_rolling_months(self, compiled: CompiledQuery, request: QueryRequest) -> CompiledQuery:
        if request.time_grain != "monthly":
            raise CompilationError("cumulativeMode 'rolling_months' requires timeGrain='monthly'")

        months = request.rolling_months or 0
        if months <= 0:
            raise CompilationError("rollingMonths must be a positive integer for cumulativeMode='rolling_months'")

        curr_except, select_lines = self._rolling_months_metric_sql(months, request, compiled)
        dim_aliases = [_alias_from_dimension_id(d) for d in request.breakdown_dimension_ids]
        order_by = ["curr.time", *[f"curr.{a}" for a in dim_aliases]]
        output_start = _TIME_GRAIN_SQL["monthly"].format(day=f"DATE('{_iso_date(request.from_date)}')")
        output_end = _TIME_GRAIN_SQL["monthly"].format(day=f"DATE('{_effective_to_date(request).isoformat()}')")

        sql_lines = [
            "WITH base AS (",
            _cte_body(compiled.sql),
            ")",
            "SELECT",
            f"  {curr_except},",
            ",\n".join(select_lines),
            "FROM base curr",
        ]
        if not request.time_comparison:
            sql_lines.extend(
                [
                    "WHERE",
                    f"  curr.time BETWEEN {output_start} AND {output_end}",
                ]
            )
        sql_lines.append(f"ORDER BY {', '.join(order_by)}")
        sql = "\n".join(sql_lines)

        metadata = dict(compiled.metadata)
        metadata["cumulative_mode"] = "rolling_months"
        metadata["rolling_months"] = request.rolling_months

        return CompiledQuery(
            sql=sql,
            metric_id=compiled.metric_id,
            module_id=compiled.module_id,
            source_files=compiled.source_files,
            metadata=metadata,
        )

    def _apply_cumulative(self, compiled: CompiledQuery, request: QueryRequest) -> CompiledQuery:
        mode = request.cumulative_mode
        if not mode:
            return compiled

        if not request.time_grain or request.time_grain == "none":
            raise CompilationError("cumulativeMode requires a timeGrain (not 'none')")

        if mode == "mtd" and request.time_grain != "daily":
            raise CompilationError("cumulativeMode 'mtd' requires timeGrain='daily'")
        if mode == "rolling_days" and request.time_grain != "daily":
            raise CompilationError("cumulativeMode 'rolling_days' requires timeGrain='daily'")
        if mode == "rolling_months":
            return self._apply_rolling_months(compiled, request)

        dim_aliases = [_alias_from_dimension_id(d) for d in request.breakdown_dimension_ids]
        partition_exprs = [f"base.{a}" for a in dim_aliases]

        frame_sql = "ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW"
        if mode == "mtd":
            partition_exprs.append("DATE_TRUNC(base.time, MONTH)")
        elif mode == "ytd":
            partition_exprs.append("DATE_TRUNC(base.time, YEAR)")
        elif mode == "rolling_days":
            days = request.rolling_days or 0
            if days <= 0:
                raise CompilationError("rollingDays must be a positive integer for cumulativeMode='rolling_days'")
            frame_sql = f"RANGE BETWEEN INTERVAL {days - 1} DAY PRECEDING AND CURRENT ROW"
        else:
            raise CompilationError(f"Unsupported cumulativeMode '{mode}'")

        partition_sql = f"PARTITION BY {', '.join(partition_exprs)} " if partition_exprs else ""
        window_sql = f"{partition_sql}ORDER BY base.time {frame_sql}"

        order_by = ["base.time", *[f"base.{a}" for a in dim_aliases]]
        target_mode = str(compiled.metadata.get("target_comparison_mode", "both"))
        has_target = bool(compiled.metadata.get("target_series"))
        has_target_value = has_target and target_mode in {"value", "both"}
        has_target_percentage = has_target and target_mode in {"percentage", "both"}

        if has_target and not has_target_value:
            raise CompilationError(
                "cumulativeMode with targetSeries requires targetComparisonMode 'value' or 'both'"
            )

        except_cols = ["metric"]
        select_lines = ["  base.metric AS metric_base", f"  SUM(base.metric) OVER ({window_sql}) AS metric"]

        if has_target:
            if has_target_value:
                except_cols.append("target_value")
                select_lines.extend(
                    [
                        "  base.target_value AS target_value_base",
                        f"  SUM(base.target_value) OVER ({window_sql}) AS target_value",
                    ]
                )
            if has_target_percentage:
                except_cols.append("target_comparison_percentage")
                select_lines.append(
                    "  SAFE_MULTIPLY(SAFE_DIVIDE((SUM(base.metric) OVER ("
                    + window_sql
                    + ")) - (SUM(base.target_value) OVER ("
                    + window_sql
                    + ")), NULLIF((SUM(base.target_value) OVER ("
                    + window_sql
                    + ")), 0)), 100) AS target_comparison_percentage"
                )

        sql = "\n".join(
            [
                "WITH base AS (",
                _cte_body(compiled.sql),
                ")",
                "SELECT",
                f"  base.* EXCEPT({', '.join(except_cols)}),",
                ",\n".join(select_lines),
                "FROM base",
                f"ORDER BY {', '.join(order_by)}",
            ]
        )

        metadata = dict(compiled.metadata)
        metadata["cumulative_mode"] = mode
        metadata["rolling_days"] = request.rolling_days
        metadata["rolling_months"] = request.rolling_months

        return CompiledQuery(
            sql=sql,
            metric_id=compiled.metric_id,
            module_id=compiled.module_id,
            source_files=compiled.source_files,
            metadata=metadata,
        )

    def _resolve_breakdowns(self, module: Module, metric: Metric, breakdowns: list[str]) -> list[tuple[str, str]]:
        if not breakdowns:
            return []

        allowed = self._allowed_dimension_ids(module, metric)
        resolved = []
        for dim in breakdowns:
            if dim not in allowed:
                raise CompilationError(
                    f"Dimension '{dim}' is not allowed for metric '{metric.identifier}'"
                )
            resolved.append((dim, self._parse_field_ref(dim, module, allow_plain_column=True)))
        return resolved

    def _allowed_dimension_ids(self, module: Module, metric: Metric) -> set[str]:
        allow = set()

        for token in metric.dimensions:
            if token == "this.*":
                allow.update(d.column for d in module.dimensions)
                continue

            if token.endswith(".*"):
                table = token.split(".")[-2] if token.count(".") >= 1 else module.table
                other = self.by_table.get(table)
                if not other:
                    raise CompilationError(
                        f"Dimension wildcard '{token}' references unknown table '{table}'"
                    )
                allow.update(f"{other.table}.{d.column}" for d in other.dimensions)
                continue

            allow.add(token)

        return allow

    def _metric_component_expressions(self, module: Module, metric: Metric) -> tuple[str, str] | None:
        calc = metric.calculation

        if calc == "ratio":
            numerator = f"SUM({self._parse_field_ref(metric.numerator or '', module)})"
            denominator = f"SUM({self._parse_field_ref(metric.denominator or '', module)})"
            return numerator, denominator

        if calc == "custom-ratio":
            numerator_raw = metric.numerator_sql or ""
            denominator_raw = metric.denominator_sql or ""
            self._lint_custom_expression_references(numerator_raw, module, metric.identifier)
            self._lint_custom_expression_references(denominator_raw, module, metric.identifier)
            return _normalize_sql_expression(numerator_raw), _normalize_sql_expression(denominator_raw)

        return None

    def _metric_expression(self, module: Module, metric: Metric) -> str:
        calc = metric.calculation

        if calc == "metric-variant":
            raise CompilationError("metric-variant should be resolved before metric expression compilation")

        if calc == "sum":
            expr = f"SUM({self._parse_field_ref(metric.value or '', module)})"
        elif calc == "count":
            expr = "COUNT(*)"
        elif calc == "ratio":
            n, d = self._metric_component_expressions(module, metric) or ("", "")
            expr = f"SAFE_DIVIDE({n}, NULLIF({d}, 0))"
        elif calc == "count-distinct":
            expr = f"COUNT(DISTINCT {self._parse_field_ref(metric.distinct_on or '', module)})"
        elif calc == "custom-value":
            raw = metric.sql_expression or ""
            self._lint_custom_expression_references(raw, module, metric.identifier)
            expr = _normalize_sql_expression(raw)
        elif calc == "custom-ratio":
            numerator, denominator = self._metric_component_expressions(module, metric) or ("", "")
            expr = f"SAFE_DIVIDE(({numerator}), NULLIF(({denominator}), 0))"
        else:
            raise CompilationError(f"Unsupported calculation type: {calc}")

        return expr

    def _lint_custom_expression_references(self, expression: str, module: Module, metric_id: str) -> None:
        for ref in _extract_column_refs(expression):
            try:
                resolved = self._resolve_reference(ref, module, allow_plain_column=False)
            except CompilationError as exc:
                raise CompilationError(
                    f"Metric '{metric_id}' has invalid custom SQL reference '{ref}': {exc}"
                ) from exc
            self._assert_column_exists(resolved)

    def _resolve_reference(
        self,
        ref: str,
        module: Module,
        *,
        allow_plain_column: bool,
    ) -> ResolvedReference:
        parts = ref.split(".")
        if len(parts) == 1:
            if not allow_plain_column:
                raise CompilationError(f"Expected table.column reference, got '{ref}'")
            return ResolvedReference(
                raw=ref,
                schema=module.schema,
                table=module.table,
                column=parts[0],
                project=module.project,
            )

        if len(parts) == 2:
            table, column = parts
            mod = self.by_table.get(table)
            if not mod:
                raise CompilationError(
                    f"Unknown table reference '{table}' in '{ref}'. "
                    "If this is an external table, use schema.table.column format."
                )
            return ResolvedReference(
                raw=ref,
                schema=mod.schema,
                table=mod.table,
                column=column,
                project=mod.project,
            )

        if len(parts) == 3:
            schema, table, column = parts
            return ResolvedReference(raw=ref, schema=schema, table=table, column=column)

        if len(parts) == 4:
            project, schema, table, column = parts
            return ResolvedReference(raw=ref, project=project, schema=schema, table=table, column=column)

        raise CompilationError(f"Unsupported reference: {ref}")

    def _assert_column_exists(self, resolved: ResolvedReference) -> None:
        if not self.strict_column_lint or not self.column_registry:
            return
        if not self.column_registry.has_table(resolved.schema, resolved.table):
            raise CompilationError(
                f"Strict column lint: unknown table '{resolved.schema}.{resolved.table}' for reference '{resolved.raw}'"
            )
        if not self.column_registry.has_column(resolved.schema, resolved.table, resolved.column):
            raise CompilationError(
                f"Strict column lint: unknown column '{resolved.column}' on '{resolved.schema}.{resolved.table}' for reference '{resolved.raw}'"
            )

    def _build_join_clauses(
        self,
        module: Module,
        metric: Metric,
        required_table_sources: dict[str, set[str]],
    ) -> tuple[list[str], list[str], dict[str, str]]:
        required_tables = set(required_table_sources.keys())
        if not required_tables:
            return [], [], {}

        selected_steps: list[PathStep] = []
        relationship_paths: dict[str, str] = {}

        for target_table in sorted(required_tables):
            paths = self._find_shortest_paths(module.table, target_table)
            if not paths:
                refs = sorted(required_table_sources.get(target_table, set()))
                ref_text = ", ".join(refs) if refs else "unknown"
                raise CompilationError(
                    "Missing relationship path(s) for metric "
                    f"'{metric.identifier}' in module '{module.identifier}' (table '{module.table}'). "
                    f"Unreachable table '{target_table}' (referenced by: {ref_text}). "
                    "Define relationships/joinPaths so this table is reachable from the base module."
                )

            if len(paths) > 1:
                signatures = sorted({self._path_signature(p) for p in paths})
                raise CompilationError(
                    f"Ambiguous relationship path for table '{target_table}' in metric '{metric.identifier}'. "
                    f"Found {len(signatures)} shortest paths: {' | '.join(signatures)}. "
                    "Declare a direct relationship or remove ambiguity."
                )

            path = paths[0]
            relationship_paths[target_table] = self._path_signature(path)
            selected_steps.extend(path)

        # De-duplicate path steps by oriented edge traversal.
        unique_steps: list[PathStep] = []
        seen_step_keys: set[tuple[str, str, str, str]] = set()
        for step in selected_steps:
            key = (
                step.edge.from_table,
                step.edge.to_table,
                step.from_table,
                step.to_table,
            )
            if key in seen_step_keys:
                continue
            seen_step_keys.add(key)
            unique_steps.append(step)

        joins: list[str] = []
        relationship_warnings: list[str] = []
        connected = {module.table}
        pending = list(unique_steps)

        while pending:
            progressed = False
            for step in list(pending):
                if step.from_table not in connected or step.to_table in connected:
                    continue

                from_mod = self.by_table[step.from_table]
                to_mod = self.by_table[step.to_table]

                left = _bq_column_ref(
                    from_mod.schema,
                    from_mod.table,
                    step.edge.from_column if step.from_table == step.edge.from_table else step.edge.to_column,
                    from_mod.project,
                )
                right = _bq_column_ref(
                    to_mod.schema,
                    to_mod.table,
                    step.edge.to_column if step.to_table == step.edge.to_table else step.edge.from_column,
                    to_mod.project,
                )

                join_keyword = self._join_sql_keyword(step.edge.join_type)
                joins.append(
                    f"{join_keyword} {_bq_table_ref(to_mod.schema, to_mod.table, to_mod.project)} ON {left} = {right}"
                )

                traversed_from_edge_from = step.from_table == step.edge.from_table
                if self._is_fanout_risk(step.edge.relationship_type, traversed_from_edge_from):
                    warning = (
                        "Potential fanout risk while joining "
                        f"'{step.from_table}' -> '{step.to_table}' via relationship type "
                        f"'{step.edge.relationship_type}'"
                    )
                    relationship_warnings.append(warning)
                    if self.strict_relationships:
                        raise CompilationError(
                            warning + ". In strict relationship mode this is disallowed."
                        )

                connected.add(step.to_table)
                pending.remove(step)
                progressed = True

            if not progressed:
                unresolved = ", ".join(sorted({s.to_table for s in pending}))
                raise CompilationError(
                    "Could not build a connected join plan for metric "
                    f"'{metric.identifier}'. Remaining tables: {unresolved}."
                )

        return joins, relationship_warnings, relationship_paths

    def _required_table_sources(self, module: Module, metric: Metric, request: QueryRequest) -> dict[str, set[str]]:
        refs = [metric.time]

        for attr in [metric.value, metric.numerator, metric.denominator, metric.distinct_on]:
            if attr:
                refs.append(attr)

        for attr in [metric.sql_expression, metric.numerator_sql, metric.denominator_sql]:
            if attr:
                refs.extend(self._extract_table_refs(attr))

        for f in metric.filters:
            refs.append(self._filter_ref(f, module))
        if request.slice_name:
            selected_slice = next(
                (item for item in metric.slices if item.name == request.slice_name),
                None,
            )
            if selected_slice:
                refs.append(self._filter_ref(selected_slice.filter, module))
        for qf in request.filters:
            refs.append(qf.dimension_id)

        if request.breakdown_dimension_ids:
            refs.extend(request.breakdown_dimension_ids)

        out: dict[str, set[str]] = {}
        for ref in refs:
            try:
                resolved = self._resolve_reference(ref, module, allow_plain_column=True)
            except CompilationError:
                # keep join inference best-effort for non-column tokens in custom SQL extraction
                continue
            if resolved.table_key == module.table:
                continue
            out.setdefault(resolved.table_key, set()).add(ref)

        return out

    def _filter_ref(self, f: Filter, module: Module) -> str:
        if f.table:
            return f"{f.table}.{f.column}"
        return f"{module.table}.{f.column}"

    def _build_where_clauses(self, module: Module, metric: Metric, request: QueryRequest) -> list[str]:
        where = []
        time_ref = self._parse_field_ref(metric.time, module)
        from_date = _iso_date(request.from_date)
        to_date = _effective_to_date(request).isoformat()
        reporting_date = self._reporting_date(time_ref)
        where.append(f"{reporting_date} >= DATE({_bq_string(from_date)})")
        where.append(f"{reporting_date} <= DATE({_bq_string(to_date)})")

        if request.slice_name:
            matched = [s for s in metric.slices if s.name == request.slice_name]
            if not matched:
                raise CompilationError(f"Unknown slice '{request.slice_name}' for metric '{metric.identifier}'")
            where.append(self._to_sql_filter(matched[0].filter, module))

        for f in metric.filters:
            where.append(self._to_sql_filter(f, module))

        allowed_dimensions = self._allowed_dimension_ids(module, metric)
        for f in request.filters:
            if f.dimension_id not in allowed_dimensions:
                raise CompilationError(
                    f"Filter dimension '{f.dimension_id}' is not allowed for metric '{metric.identifier}'"
                )
            col = self._parse_field_ref(f.dimension_id, module, allow_plain_column=True)
            where.append(_query_filter_sql(col, f))

        return where

    def _to_sql_filter(self, f: Filter, module: Module) -> str:
        ref_name = f"{f.table}.{f.column}" if f.table else f"{module.table}.{f.column}"
        col = self._parse_field_ref(ref_name, module, allow_plain_column=True)
        op = _OPERATOR_SQL.get(f.operator)
        if not op:
            raise CompilationError(f"Unsupported operator: {f.operator}")

        if f.operator in {"in", "not-in"}:
            vals = [v.strip() for v in f.expression.split(",") if v.strip()]
            formatted = ", ".join(_bq_string(v) for v in vals)
            return f"{col} {op} ({formatted})"

        if f.operator in {"is", "is-not"}:
            expr = f.expression.strip().upper()
            if expr in {"NULL", "TRUE", "FALSE"}:
                return f"{col} {op} {expr}"
            return f"{col} {op} {_bq_string(f.expression.strip())}"

        return f"{col} {op} {_bq_string(f.expression)}"

    def _parse_field_ref(self, ref: str, module: Module, allow_plain_column: bool = False) -> str:
        resolved = self._resolve_reference(
            ref,
            module,
            allow_plain_column=allow_plain_column,
        )
        self._assert_column_exists(resolved)
        return resolved.quoted

    @staticmethod
    def _extract_table_refs(expression: str) -> Iterable[str]:
        refs: list[str] = []
        for ref in _extract_column_refs(expression):
            parts = ref.split(".")
            if len(parts) == 2:
                refs.append(f"{parts[0]}.{parts[1]}")
            elif len(parts) == 3:
                refs.append(f"{parts[1]}.{parts[2]}")
            elif len(parts) == 4:
                refs.append(f"{parts[2]}.{parts[3]}")
        return refs
