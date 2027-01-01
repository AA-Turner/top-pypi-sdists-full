from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from .models import (
    CohortDefinition,
    CohortQuery,
    CrossModuleMetric,
    Dimension,
    Filter,
    FormulaInput,
    FormulaRelationship,
    InfluenceRelationship,
    JoinEndpoint,
    JoinPath,
    Metric,
    MetricQueryDefaults,
    MetricRelationships,
    Module,
    QueryFilter,
    QueryRequest,
    Relationship,
    RollingComparison,
    Slice,
)


class SemanticConfigError(ValueError):
    pass


_ALLOWED_CALCULATIONS = {
    "sum",
    "count",
    "ratio",
    "count-distinct",
    "custom-value",
    "custom-ratio",
    "metric-variant",
}
_ALLOWED_OPERATORS = {
    "equals",
    "not-equals",
    "less-than",
    "less-than-or-equal",
    "greater-than",
    "greater-than-or-equal",
    "in",
    "not-in",
    "is",
    "is-not",
    "like",
    "not-like",
}
_ALLOWED_TIME_GRAINS = {"none", "daily", "weekly", "monthly", "quarterly", "yearly"}
_ALLOWED_RELATIONSHIP_TYPES = {
    "one-to-one",
    "one-to-many",
    "many-to-one",
    "many-to-many",
}
_ALLOWED_RELATIONSHIP_JOIN_TYPES = {"left", "inner", "full", "right"}
_ALLOWED_FORMULA_KINDS = {"sum", "product", "ratio", "difference", "custom"}
_ALLOWED_INFLUENCE_DIRECTIONS = {"positive", "negative", "mixed", "unknown"}
_ALLOWED_INFLUENCE_STRENGTHS = {"weak", "medium", "strong"}
_ALLOWED_INFLUENCE_CONFIDENCE = {"low", "medium", "high"}
_TIME_GRAIN_ALIASES = {
    "all": "none",  # backwards compatibility
}
_TIME_COMPARISON_ALIASES = {
    "yoy": "yoy",
    "year-over-year": "yoy",
    "mom": "mom",
    "month-over-month": "mom",
    "last-year": "last-year",
    "last year": "last-year",
    "last-month": "last-month",
    "last month": "last-month",
    "yoy-match-weekday": "yoy-match-weekday",
    "yoy (match weekday)": "yoy-match-weekday",
}
_CUMULATIVE_MODE_ALIASES = {
    "mtd": "mtd",
    "month_to_date": "mtd",
    "month-to-date": "mtd",
    "ytd": "ytd",
    "year_to_date": "ytd",
    "year-to-date": "ytd",
    "rolling_days": "rolling_days",
    "rolling-days": "rolling_days",
    "rolling_months": "rolling_months",
    "rolling-months": "rolling_months",
}
_TARGET_COMPARISON_MODE_ALIASES = {
    "both": "both",
    "value": "value",
    "percentage": "percentage",
}
_COHORT_TIME_CALCULATIONS = {"calendar", "rolling"}


def _require(obj: dict, key: str):
    if key not in obj:
        raise SemanticConfigError(f"Missing required key: {key}")
    return obj[key]


def _parse_optional_boolean(raw: dict, key: str, *, owner: str) -> bool:
    value = raw.get(key, False)
    if type(value) is not bool:
        raise SemanticConfigError(f"{owner} field '{key}' must be a boolean")
    return value


def parse_filter(raw: dict) -> Filter:
    return Filter(
        column=_require(raw, "column"),
        operator=_require(raw, "operator"),
        expression=str(_require(raw, "expression")),
        table=raw.get("table"),
        schema=raw.get("schema"),
    )


def parse_formula_input(raw: dict) -> FormulaInput:
    if not isinstance(raw, dict):
        raise SemanticConfigError("relationship formula inputs must be objects")
    return FormulaInput(metric=_require(raw, "metric"))


def parse_formula_relationship(raw: dict) -> FormulaRelationship:
    if not isinstance(raw, dict):
        raise SemanticConfigError("relationship formulas must be objects")
    inputs = raw.get("inputs", []) or []
    if not isinstance(inputs, list):
        raise SemanticConfigError("relationship formula inputs must be an array")

    return FormulaRelationship(
        id=_require(raw, "id"),
        kind=_require(raw, "kind"),
        expression=_require(raw, "expression"),
        inputs=[parse_formula_input(item) for item in inputs],
        machine_expression=raw.get("machine_expression") or raw.get("machineExpression"),
    )


def parse_influence_relationship(raw: dict) -> InfluenceRelationship:
    if not isinstance(raw, dict):
        raise SemanticConfigError("relationship influences must be objects")
    return InfluenceRelationship(
        metric=_require(raw, "metric"),
        direction=_require(raw, "direction"),
        strength=raw.get("strength"),
        confidence=raw.get("confidence"),
        note=raw.get("note"),
    )


def parse_metric_relationships(raw: dict | None) -> MetricRelationships | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise SemanticConfigError("relationships must be an object")

    formulas = raw.get("formulas", []) or []
    influences = raw.get("influences", []) or []
    if not isinstance(formulas, list):
        raise SemanticConfigError("relationships.formulas must be an array")
    if not isinstance(influences, list):
        raise SemanticConfigError("relationships.influences must be an array")

    return MetricRelationships(
        formulas=[parse_formula_relationship(item) for item in formulas],
        influences=[parse_influence_relationship(item) for item in influences],
    )


def parse_metric_query_defaults(raw: dict | None) -> MetricQueryDefaults | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise SemanticConfigError("query_defaults must be an object")

    cumulative_mode = _normalize_cumulative_mode(raw.get("cumulative_mode") or raw.get("cumulativeMode"))
    rolling_days_raw = raw.get("rolling_days") or raw.get("rollingDays")
    rolling_days = int(rolling_days_raw) if rolling_days_raw is not None else None
    rolling_months_raw = raw.get("rolling_months") or raw.get("rollingMonths")
    rolling_months = int(rolling_months_raw) if rolling_months_raw is not None else None

    if cumulative_mode == "rolling_days" and (rolling_days is None or rolling_days <= 0):
        raise SemanticConfigError("rolling_days must be a positive integer when query_defaults.cumulative_mode=rolling_days")
    if cumulative_mode != "rolling_days" and rolling_days is not None:
        raise SemanticConfigError("rolling_days is only supported when query_defaults.cumulative_mode=rolling_days")
    if cumulative_mode == "rolling_months" and (rolling_months is None or rolling_months <= 0):
        raise SemanticConfigError("rolling_months must be a positive integer when query_defaults.cumulative_mode=rolling_months")
    if cumulative_mode != "rolling_months" and rolling_months is not None:
        raise SemanticConfigError("rolling_months is only supported when query_defaults.cumulative_mode=rolling_months")

    return MetricQueryDefaults(
        time_grain=_normalize_time_grain(raw.get("time_grain") or raw.get("timeGrain")),
        cumulative_mode=cumulative_mode,
        rolling_days=rolling_days,
        rolling_months=rolling_months,
    )


def parse_metric(raw: dict) -> Metric:
    identifier = _require(raw, "identifier")
    return Metric(
        identifier=identifier,
        name=_require(raw, "name"),
        calculation=_require(raw, "calculation"),
        time=raw.get("time"),
        description=raw.get("description"),
        target_name=raw.get("target_name") or raw.get("targetName"),
        ai_context=raw.get("ai_context"),
        relationships=parse_metric_relationships(raw.get("relationships")),
        category=raw.get("category"),
        dimensions=list(raw.get("dimensions", []) or []),
        owner_emails=list(raw.get("owner_emails", []) or []),
        is_private=bool(raw.get("is_private", False)),
        is_unlisted=bool(raw.get("is_unlisted", False)),
        down_is_good=_parse_optional_boolean(
            raw,
            "down_is_good",
            owner=f"Metric '{identifier}'",
        ),
        time_grains=list(raw.get("time_grains", []) or []),
        time_resampling=raw.get("time_resampling"),
        filters=[parse_filter(f) for f in (raw.get("filters", []) or [])],
        slices=[
            Slice(name=s["name"], filter=parse_filter(s["filter"]))
            for s in (raw.get("slices", []) or [])
        ],
        value=raw.get("value"),
        numerator=raw.get("numerator"),
        denominator=raw.get("denominator"),
        format=raw.get("format"),
        distinct_on=raw.get("distinct_on"),
        sql_expression=raw.get("sql_expression"),
        numerator_sql=raw.get("numerator_sql"),
        denominator_sql=raw.get("denominator_sql"),
        base_metric=raw.get("base_metric") or raw.get("baseMetric"),
        query_defaults=parse_metric_query_defaults(raw.get("query_defaults") or raw.get("queryDefaults")),
        cohort=parse_cohort_definition(raw.get("cohort")),
    )


def parse_cohort_definition(raw: dict | None) -> CohortDefinition | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise SemanticConfigError("cohort must be an object")
    time = _require(raw, "time")
    if not isinstance(time, str) or not time.strip():
        raise SemanticConfigError("cohort.time must be a non-empty table.column string")
    return CohortDefinition(time=time)


def parse_cross_module_metric(raw: dict, *, source_file: Path | None = None) -> CrossModuleMetric:
    identifier = _require(raw, "identifier")
    calculation = raw.get("calculation", "derived-ratio")
    return CrossModuleMetric(
        identifier=identifier,
        name=_require(raw, "name"),
        calculation=calculation,
        numerator_metric=_require(raw, "numerator_metric"),
        denominator_metric=_require(raw, "denominator_metric"),
        join_on=raw.get("join_on", "time"),
        join_type=raw.get("join_type", "inner"),
        description=raw.get("description"),
        format=raw.get("format"),
        target_name=raw.get("target_name") or raw.get("targetName"),
        down_is_good=_parse_optional_boolean(
            raw,
            "down_is_good",
            owner=f"Cross module metric '{identifier}'",
        ),
        relationships=parse_metric_relationships(raw.get("relationships")),
        source_file=source_file,
    )


def parse_relationship(raw: dict) -> Relationship:
    from_column = raw.get("from_column") or raw.get("fromColumn")
    if not from_column and isinstance(raw.get("from"), dict):
        from_column = raw["from"].get("column")

    to_column = raw.get("to_column") or raw.get("toColumn")
    if not to_column and isinstance(raw.get("to"), dict):
        to_column = raw["to"].get("column")

    to_module = raw.get("to_module") or raw.get("toModule")
    to_table = raw.get("to_table") or raw.get("toTable")
    if not to_module and isinstance(raw.get("to"), dict):
        to_table = to_table or raw["to"].get("table")

    if not from_column or not to_column:
        raise SemanticConfigError("Relationship must include from_column and to_column")
    if not to_module and not to_table:
        raise SemanticConfigError("Relationship must include to_module or to_table")

    relationship_type = (
        raw.get("relationship_type")
        or raw.get("relationshipType")
        or raw.get("cardinality")
        or "many-to-one"
    )
    join_type = raw.get("join_type") or raw.get("joinType") or "left"

    relationship_type_normalized = str(relationship_type).strip().lower().replace("_", "-")
    join_type_normalized = str(join_type).strip().lower().replace("_", "-")

    return Relationship(
        from_column=from_column,
        to_column=to_column,
        to_module=to_module,
        to_table=to_table,
        relationship_type=relationship_type_normalized,
        join_type=join_type_normalized,
        name=raw.get("name"),
    )


def parse_module(raw: dict, *, source_file: Path | None = None) -> Module:
    module_raw = _require(raw, "module")

    joins = []
    for join in module_raw.get("joinPaths", []) or []:
        joins.append(
            JoinPath(
                from_=JoinEndpoint(column=join["from"]["column"], table=join["from"].get("table")),
                to=JoinEndpoint(column=join["to"]["column"], table=join["to"].get("table")),
                type=join["type"],
            )
        )

    relationships = [parse_relationship(r) for r in (module_raw.get("relationships", []) or [])]
    for join in joins:
        relationships.append(
            Relationship(
                from_column=join.from_.column,
                to_column=join.to.column,
                to_table=join.to.table,
                relationship_type="many-to-one",
                join_type=join.type,
                name="legacy_join_path",
            )
        )

    return Module(
        identifier=_require(module_raw, "identifier"),
        schema=_require(module_raw, "schema"),
        table=_require(module_raw, "table"),
        project=module_raw.get("project"),
        label=module_raw.get("label"),
        description=module_raw.get("description"),
        source_file=source_file,
        dimensions=[
            Dimension(
                column=d["column"],
                type=d["type"],
                label=d.get("label"),
                description=d.get("description"),
                target_column=d.get("target_column") or d.get("targetColumn"),
            )
            for d in (module_raw.get("dimensions", []) or [])
        ],
        metrics=[parse_metric(m) for m in (module_raw.get("metrics", []) or [])],
        join_paths=joins,
        relationships=relationships,
    )


def _validate_metric_relationships(owner_id: str, relationships: MetricRelationships | None) -> None:
    if relationships is None:
        return

    formula_ids: set[str] = set()
    for formula in relationships.formulas:
        if formula.id in formula_ids:
            raise SemanticConfigError(
                f"Metric '{owner_id}' has duplicate relationship formula id '{formula.id}'"
            )
        formula_ids.add(formula.id)

        if formula.kind not in _ALLOWED_FORMULA_KINDS:
            raise SemanticConfigError(
                f"Metric '{owner_id}' formula '{formula.id}' has invalid kind '{formula.kind}'"
            )

        if not formula.inputs:
            raise SemanticConfigError(
                f"Metric '{owner_id}' formula '{formula.id}' must have at least one input"
            )

    for influence in relationships.influences:
        if influence.direction not in _ALLOWED_INFLUENCE_DIRECTIONS:
            raise SemanticConfigError(
                f"Metric '{owner_id}' influence '{influence.metric}' has invalid direction '{influence.direction}'"
            )

        if influence.strength and influence.strength not in _ALLOWED_INFLUENCE_STRENGTHS:
            raise SemanticConfigError(
                f"Metric '{owner_id}' influence '{influence.metric}' has invalid strength '{influence.strength}'"
            )

        if influence.confidence and influence.confidence not in _ALLOWED_INFLUENCE_CONFIDENCE:
            raise SemanticConfigError(
                f"Metric '{owner_id}' influence '{influence.metric}' has invalid confidence '{influence.confidence}'"
            )


def _validate_metric_relationship_references(
    owner_id: str,
    relationships: MetricRelationships | None,
    metric_ids: set[str],
) -> None:
    if relationships is None:
        return

    for formula in relationships.formulas:
        for input_ref in formula.inputs:
            if input_ref.metric not in metric_ids:
                raise SemanticConfigError(
                    f"Metric '{owner_id}' formula '{formula.id}' references unknown metric '{input_ref.metric}'"
                )

    for influence in relationships.influences:
        if influence.metric not in metric_ids:
            raise SemanticConfigError(
                f"Metric '{owner_id}' influence references unknown metric '{influence.metric}'"
            )


def _validate_metric(module: Module, metric: Metric) -> None:
    if metric.calculation not in _ALLOWED_CALCULATIONS:
        raise SemanticConfigError(
            f"Metric '{metric.identifier}' has unsupported calculation '{metric.calculation}'"
        )

    required_by_calc = {
        "sum": ["time", "value"],
        "count": ["time"],
        "ratio": ["time", "numerator", "denominator", "format"],
        "count-distinct": ["time", "distinct_on"],
        "custom-value": ["time", "sql_expression"],
        "custom-ratio": ["time", "numerator_sql", "denominator_sql", "format"],
        "metric-variant": ["base_metric", "query_defaults"],
    }

    for field_name in required_by_calc[metric.calculation]:
        if not getattr(metric, field_name):
            raise SemanticConfigError(
                f"Metric '{metric.identifier}' missing required field '{field_name}' for calculation '{metric.calculation}'"
            )

    if metric.format and metric.format not in {"number", "percentage"}:
        raise SemanticConfigError(
            f"Metric '{metric.identifier}' has invalid format '{metric.format}'"
        )

    if metric.format and metric.calculation not in {"ratio", "custom-ratio", "metric-variant"}:
        raise SemanticConfigError(
            f"Metric '{metric.identifier}' uses format with unsupported calculation '{metric.calculation}'"
        )

    if metric.cohort:
        if metric.calculation == "metric-variant":
            raise SemanticConfigError(
                f"Metric '{metric.identifier}' cannot define cohort on a metric-variant"
            )
        if len(metric.cohort.time.split(".")) < 2:
            raise SemanticConfigError(
                f"Metric '{metric.identifier}' cohort.time must be a table.column reference"
            )

    if metric.calculation == "metric-variant":
        defaults = metric.query_defaults
        if defaults is None:
            raise SemanticConfigError(f"Metric '{metric.identifier}' missing query_defaults for metric-variant")
        if not defaults.time_grain:
            raise SemanticConfigError(f"Metric '{metric.identifier}' metric-variant requires query_defaults.time_grain")
        if defaults.cumulative_mode == "rolling_days" and defaults.time_grain != "daily":
            raise SemanticConfigError(f"Metric '{metric.identifier}' rolling_days variant requires daily time_grain")
        if defaults.cumulative_mode == "rolling_months" and defaults.time_grain != "monthly":
            raise SemanticConfigError(f"Metric '{metric.identifier}' rolling_months variant requires monthly time_grain")

    if metric.ai_context is not None:
        if not isinstance(metric.ai_context, dict):
            raise SemanticConfigError(
                f"Metric '{metric.identifier}' has invalid ai_context (must be an object)"
            )
        synonyms = metric.ai_context.get("synonyms")
        if synonyms is not None:
            if not isinstance(synonyms, list) or not all(isinstance(s, str) for s in synonyms):
                raise SemanticConfigError(
                    f"Metric '{metric.identifier}' has invalid ai_context.synonyms (must be an array of strings)"
                )

    _validate_metric_relationships(metric.identifier, metric.relationships)

    for grain in metric.time_grains:
        if grain not in _ALLOWED_TIME_GRAINS:
            raise SemanticConfigError(
                f"Metric '{metric.identifier}' has unsupported time_grain '{grain}'"
            )

    if metric.calculation == "metric-variant":
        return

    dim_columns = {d.column for d in module.dimensions}
    for dim in metric.dimensions:
        if dim.endswith(".*") or "." in dim:
            continue
        if dim not in dim_columns:
            raise SemanticConfigError(
                f"Metric '{metric.identifier}' references unknown dimension '{dim}' in module '{module.identifier}'"
            )

    slice_names = set()
    for sl in metric.slices:
        if sl.name in slice_names:
            raise SemanticConfigError(
                f"Metric '{metric.identifier}' has duplicate slice name '{sl.name}'"
            )
        slice_names.add(sl.name)

    for f in [*metric.filters, *(s.filter for s in metric.slices)]:
        if f.operator not in _ALLOWED_OPERATORS:
            raise SemanticConfigError(
                f"Metric '{metric.identifier}' has unsupported operator '{f.operator}'"
            )


def validate_modules(modules: list[Module], cross_module_metrics: list[CrossModuleMetric]) -> None:
    module_ids = set()
    module_tables = set()
    metric_ids = set()

    for module in modules:
        if module.identifier in module_ids:
            raise SemanticConfigError(f"Duplicate module identifier '{module.identifier}'")
        module_ids.add(module.identifier)

        if module.table in module_tables:
            raise SemanticConfigError(
                f"Duplicate module table '{module.table}' (table names must be unique in this compiler)"
            )
        module_tables.add(module.table)

        dim_cols = set()
        for dim in module.dimensions:
            if dim.column in dim_cols:
                raise SemanticConfigError(
                    f"Module '{module.identifier}' has duplicate dimension column '{dim.column}'"
                )
            dim_cols.add(dim.column)

        for relationship in module.relationships:
            if relationship.relationship_type not in _ALLOWED_RELATIONSHIP_TYPES:
                raise SemanticConfigError(
                    f"Module '{module.identifier}' has unsupported relationship_type '{relationship.relationship_type}'"
                )
            if relationship.join_type not in _ALLOWED_RELATIONSHIP_JOIN_TYPES:
                raise SemanticConfigError(
                    f"Module '{module.identifier}' has unsupported relationship join_type '{relationship.join_type}'"
                )

        for metric in module.metrics:
            if metric.identifier in metric_ids:
                raise SemanticConfigError(f"Duplicate metric identifier '{metric.identifier}'")
            metric_ids.add(metric.identifier)
            _validate_metric(module, metric)

    for cm in cross_module_metrics:
        if cm.identifier in metric_ids:
            raise SemanticConfigError(f"Duplicate metric identifier '{cm.identifier}'")
        metric_ids.add(cm.identifier)

        if cm.calculation != "derived-ratio":
            raise SemanticConfigError(
                f"Cross module metric '{cm.identifier}' has unsupported calculation '{cm.calculation}'"
            )
        if cm.join_on != "time":
            raise SemanticConfigError(
                f"Cross module metric '{cm.identifier}' currently only supports join_on='time'"
            )
        if cm.join_type not in {"inner", "left", "full"}:
            raise SemanticConfigError(
                f"Cross module metric '{cm.identifier}' has unsupported join_type '{cm.join_type}'"
            )
        if cm.numerator_metric not in metric_ids:
            raise SemanticConfigError(
                f"Cross module metric '{cm.identifier}' references unknown numerator_metric '{cm.numerator_metric}'"
            )
        if cm.denominator_metric not in metric_ids:
            raise SemanticConfigError(
                f"Cross module metric '{cm.identifier}' references unknown denominator_metric '{cm.denominator_metric}'"
            )
        _validate_metric_relationships(cm.identifier, cm.relationships)

    for module in modules:
        for metric in module.metrics:
            if metric.calculation == "metric-variant":
                if metric.base_metric not in metric_ids:
                    raise SemanticConfigError(
                        f"Metric '{metric.identifier}' references unknown base_metric '{metric.base_metric}'"
                    )
                if metric.base_metric == metric.identifier:
                    raise SemanticConfigError(f"Metric '{metric.identifier}' cannot reference itself as base_metric")
            _validate_metric_relationship_references(metric.identifier, metric.relationships, metric_ids)

    for cm in cross_module_metrics:
        _validate_metric_relationship_references(cm.identifier, cm.relationships, metric_ids)


def _extract_from_document(
    data: dict,
    *,
    source_file: Path | None = None,
) -> tuple[list[Module], list[CrossModuleMetric]]:
    if "semantic_layer" in data and isinstance(data["semantic_layer"], dict):
        data = data["semantic_layer"]

    modules: list[Module] = []
    cross: list[CrossModuleMetric] = []

    if "module" in data:
        modules.append(parse_module(data, source_file=source_file))

    for module_raw in data.get("modules", []) or []:
        modules.append(parse_module({"module": module_raw}, source_file=source_file))

    for cm_raw in data.get("cross_module_metrics", []) or []:
        cross.append(parse_cross_module_metric(cm_raw, source_file=source_file))

    return modules, cross


@dataclass(frozen=True)
class LoadedModel:
    modules: list[Module]
    cross_module_metrics: list[CrossModuleMetric]
    files: list[Path]
    reporting_timezone: str | None


def load_model(path: str | Path) -> LoadedModel:
    root = Path(path)
    if root.is_file():
        files = [root]
    else:
        files = sorted(
            [*root.rglob("*.yml"), *root.rglob("*.yaml")],
            key=lambda p: str(p),
        )
    if not files:
        raise SemanticConfigError(f"No YAML files found in: {root}")

    modules: list[Module] = []
    cross_module_metrics: list[CrossModuleMetric] = []
    reporting_timezone = None
    for file in files:
        with file.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        config = data.get("semantic_layer", data)
        if isinstance(config, dict) and "reporting_timezone" in config:
            tz = config["reporting_timezone"]
            if not isinstance(tz, str) or not re.fullmatch(r"[A-Za-z0-9_+-]+(?:/[A-Za-z0-9_+-]+)*", tz):
                raise SemanticConfigError(f"{file}: reporting_timezone must be an IANA timezone name")
            if reporting_timezone is not None and reporting_timezone != tz:
                raise SemanticConfigError(f"{file}: conflicting reporting_timezone settings")
            reporting_timezone = tz
        file_modules, file_cross = _extract_from_document(data, source_file=file)
        modules.extend(file_modules)
        cross_module_metrics.extend(file_cross)

    if not modules:
        raise SemanticConfigError("No modules found in provided YAML input")

    validate_modules(modules, cross_module_metrics)
    return LoadedModel(modules, cross_module_metrics, files, reporting_timezone)


def load_modules(path: str | Path) -> tuple[list[Module], list[CrossModuleMetric], list[Path]]:
    model = load_model(path)
    return model.modules, model.cross_module_metrics, model.files


def _normalize_time_grain(value: str | None) -> str | None:
    if value is None:
        return None
    grain = str(value).strip().lower()
    grain = _TIME_GRAIN_ALIASES.get(grain, grain)
    if grain not in _ALLOWED_TIME_GRAINS:
        raise SemanticConfigError(
            f"Unsupported timeGrain '{value}'. Allowed: none, daily, weekly, monthly, quarterly, yearly"
        )
    return grain


def _normalize_time_comparison(value: str | None) -> str | None:
    if value is None:
        return None
    key = str(value).strip().lower()
    normalized = _TIME_COMPARISON_ALIASES.get(key)
    if not normalized:
        raise SemanticConfigError(
            "Unsupported timeComparison. Allowed: YoY, MoM, Last Year, Last Month, YoY (Match Weekday)"
        )
    return normalized


def _normalize_cumulative_mode(value: str | None) -> str | None:
    if value is None:
        return None
    key = str(value).strip().lower()
    normalized = _CUMULATIVE_MODE_ALIASES.get(key)
    if not normalized:
        raise SemanticConfigError(
            "Unsupported cumulativeMode. Allowed: mtd, ytd, rolling_days, rolling_months"
        )
    return normalized


def _normalize_target_comparison_mode(value: str | None) -> str:
    if value is None:
        return "both"
    key = str(value).strip().lower()
    normalized = _TARGET_COMPARISON_MODE_ALIASES.get(key)
    if not normalized:
        raise SemanticConfigError(
            "Unsupported targetComparisonMode. Allowed: both, value, percentage"
        )
    return normalized


def _normalize_query_filter_operator(value: object) -> str:
    operator = str(value if value is not None else "is").strip().lower()
    if operator not in {"is", "is-not"}:
        raise SemanticConfigError("Unsupported query filter operator. Allowed: is, is-not")
    return operator


def _parse_cohort_query(raw: object) -> CohortQuery | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise SemanticConfigError("cohort must be an object")

    time_grain = _normalize_time_grain(_require(raw, "timeGrain"))
    delta_grain = _normalize_time_grain(_require(raw, "deltaGrain"))
    if time_grain == "none" or delta_grain == "none":
        raise SemanticConfigError("cohort timeGrain and deltaGrain must be calendar grains, not 'none'")

    time_calculation = str(raw.get("timeCalculation", "calendar")).strip().lower()
    if time_calculation not in _COHORT_TIME_CALCULATIONS:
        raise SemanticConfigError(
            "Unsupported cohort timeCalculation. Allowed: calendar, rolling"
        )

    return CohortQuery(
        start_date=str(_require(raw, "startDate")),
        time_grain=time_grain or "",
        delta_grain=delta_grain or "",
        time_calculation=time_calculation,
    )


def _parse_rolling_comparisons(raw: object) -> list[RollingComparison]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise SemanticConfigError("rollingComparisons must be a list")
    windows = []
    for item in raw:
        if (
            not isinstance(item, dict)
            or set(item) - {"unit", "periods", "aggregation"}
            or not isinstance(item.get("unit"), str)
            or type(item.get("periods")) is not int
            or (item.get("aggregation") is not None and not isinstance(item["aggregation"], str))
        ):
            raise SemanticConfigError("rollingComparisons entries require unit, integer periods, and optional aggregation")
        windows.append(RollingComparison(item["unit"], item["periods"], item.get("aggregation")))
    return windows


def parse_query_request(raw: dict) -> QueryRequest:
    cohort = _parse_cohort_query(raw.get("cohort"))
    if cohort is None and ("fromDate" not in raw or "toDate" not in raw):
        raise SemanticConfigError("Request must include fromDate/toDate or a cohort request")

    cumulative_mode = _normalize_cumulative_mode(raw.get("cumulativeMode"))
    rolling_days_raw = raw.get("rollingDays")
    rolling_days = int(rolling_days_raw) if rolling_days_raw is not None else None
    rolling_months_raw = raw.get("rollingMonths")
    rolling_months = int(rolling_months_raw) if rolling_months_raw is not None else None

    if cumulative_mode == "rolling_days" and (rolling_days is None or rolling_days <= 0):
        raise SemanticConfigError("rollingDays must be a positive integer when cumulativeMode=rolling_days")
    if cumulative_mode != "rolling_days" and rolling_days is not None:
        raise SemanticConfigError("rollingDays is only supported when cumulativeMode=rolling_days")
    if cumulative_mode == "rolling_months" and (rolling_months is None or rolling_months <= 0):
        raise SemanticConfigError("rollingMonths must be a positive integer when cumulativeMode=rolling_months")
    if cumulative_mode != "rolling_months" and rolling_months is not None:
        raise SemanticConfigError("rollingMonths is only supported when cumulativeMode=rolling_months")

    return QueryRequest(
        from_date=raw.get("fromDate"),
        to_date=raw.get("toDate"),
        time_grain=_normalize_time_grain(raw.get("timeGrain")),
        time_comparison=_normalize_time_comparison(raw.get("timeComparison")),
        target_series=raw.get("targetSeries"),
        target_comparison_mode=_normalize_target_comparison_mode(raw.get("targetComparisonMode")),
        cumulative_mode=cumulative_mode,
        rolling_days=rolling_days,
        rolling_months=rolling_months,
        exclude_open_period=bool(raw.get("excludeOpenPeriod", False)),
        exclude_today=bool(raw.get("excludeToday", False)),
        breakdown_dimension_ids=raw.get("breakdownDimensionIds", []) or [],
        slice_name=raw.get("sliceName"),
        filters=[
            QueryFilter(
                dimension_id=f["dimensionId"],
                filter_values=f["filterValues"],
                operator=_normalize_query_filter_operator(f.get("operator")),
            )
            for f in (raw.get("filters", []) or [])
        ],
        cohort=cohort,
        rolling_comparisons=_parse_rolling_comparisons(raw.get("rollingComparisons")),
    )
