from datetime import date
import json
import re
import sqlite3

import pytest

from engel_semantic_layer import CompilationError, QueryRequest, RollingComparison, SemanticLayer, parse_query_request
from engel_semantic_layer.rolling import window_start


@pytest.fixture
def ratio_layer(tmp_path):
    model = tmp_path / "semantic_layer.yml"
    model.write_text("""
semantic_layer:
  modules:
    - identifier: profit
      schema: analytics
      table: profit
      dimensions:
        - column: country
          type: categorical
      metrics:
        - identifier: gross_profit
          name: Gross profit
          calculation: sum
          time: profit.date
          value: profit.amount
          dimensions: [country]
        - identifier: booking_count
          name: Booking count
          calculation: count
          time: profit.date
    - identifier: spend
      schema: analytics
      table: spend
      dimensions:
        - column: country
          type: categorical
      metrics:
        - identifier: ad_spend
          name: Ad spend
          calculation: sum
          time: spend.date
          value: spend.amount
          dimensions: [country]
  cross_module_metrics:
    - identifier: roas
      name: ROAS
      calculation: derived-ratio
      numerator_metric: gross_profit
      denominator_metric: ad_spend
      join_on: time
      join_type: inner
    - identifier: roas_full
      name: ROAS full
      calculation: derived-ratio
      numerator_metric: gross_profit
      denominator_metric: ad_spend
      join_on: time
      join_type: full
    - identifier: bookings_per_dkk
      name: Bookings per DKK
      calculation: derived-ratio
      numerator_metric: booking_count
      denominator_metric: ad_spend
      join_on: time
""")
    return SemanticLayer.from_path(model)


@pytest.fixture
def sparse_facts():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.create_function("UNIX_DATE", 1, lambda value: date.fromisoformat(value).toordinal())
    db.create_function("SAFE_DIVIDE", 2, lambda n, d: None if n is None or d in (None, 0) else n / d)
    db.create_function("IF", 3, lambda test, yes, no: yes if test else no)
    db.create_function("ARRAY_CONCAT", 2, lambda left, right: json.dumps(json.loads(left) + json.loads(right)))
    db.executescript("""
        CREATE TABLE profit(date TEXT, amount INTEGER);
        CREATE TABLE spend(date TEXT, amount INTEGER);
        INSERT INTO profit VALUES ('2024-12-10', 100), ('2025-01-03', 80), ('2025-01-04', 100), ('2025-01-05', 900);
        INSERT INTO spend VALUES ('2024-12-10', 20), ('2025-01-02', 100), ('2025-01-04', 20), ('2025-01-05', 100);
        ALTER TABLE profit ADD COLUMN country TEXT;
        ALTER TABLE spend ADD COLUMN country TEXT;
    """)
    yield db
    db.close()


def execute_daily_fixture(db, sql):
    """Adapt only BigQuery syntax SQLite lacks, leaving the joins and frames intact."""
    sql = sql.replace("`analytics.", "`")
    sql = re.sub(r"DATE_TRUNC\((DATE\([^)]*\)), DAY\)", r"\1", sql)
    sql = re.sub(r"\bDATE ('[^']*')", r"\1", sql)
    sql = sql.replace("* EXCEPT(numerator, denominator)", "time, metric")
    columns = "time, country, numerator, denominator" if "PARTITION BY country" in sql else "time, numerator, denominator"
    sql = sql.replace("* EXCEPT(metric), metric AS metric_base", f"{columns}, rolling_actual, metric AS metric_base")
    sql = sql.replace("* EXCEPT(rolling_actual)", "time, numerator, denominator, metric_base, metric") if "REPLACE(" not in sql else sql
    sql = sql.replace("ARRAY<STRING>[]", "'[]'")
    sql = re.sub(r"\['([a-z]+)'\]", lambda match: "'" + json.dumps([match[1]]) + "'", sql)
    sql = sql.replace("rolled.* EXCEPT(rolling_actual) REPLACE(", "time, country, metric_base, metric, ")
    sql = sql.replace("AS denominator) FROM rolled CROSS JOIN UNNEST(rolling_actual) AS side", "AS denominator FROM rolled CROSS JOIN json_each(rolling_actual)")
    sql = sql.replace("IF(side =", "IF(json_each.value =")
    return [dict(row) for row in db.execute(sql)]


def test_sparse_cross_module_windows_match_exact_totals(ratio_layer, sparse_facts):
    request = parse_query_request({
        "fromDate": "2025-01-04", "toDate": "2025-01-05", "timeGrain": "daily",
        "rollingComparisons": [{"unit": "day", "periods": 7}, {"unit": "day", "periods": 30}],
    })
    sql = ratio_layer.compile_sql("roas", request)
    assert sql.count("FROM `analytics.profit`") == sql.count("FROM `analytics.spend`") == 1
    rows = execute_daily_fixture(sparse_facts, sql)
    assert [row["time"] for row in rows] == ["2025-01-04", "2025-01-05"]
    assert rows[0]["metric"] == 5
    assert rows[0]["rolling_7_day"] == 0.8
    for row in rows:
        for window in request.rolling_comparisons:
            time = date.fromisoformat(row["time"])
            preceding = date.fromordinal(time.toordinal() - 1)
            exact = ratio_layer.compile_sql("roas", QueryRequest(
                from_date=window_start(time, window).isoformat(), to_date=preceding.isoformat(), time_grain="none",
            ))
            assert row[f"rolling_{window.periods}_day"] == execute_daily_fixture(sparse_facts, exact)[0]["metric"]


def test_legacy_ratio_includes_current_day_without_adding_output_rows(ratio_layer, sparse_facts):
    request = QueryRequest(from_date="2025-01-02", to_date="2025-01-05", time_grain="daily",
                           cumulative_mode="rolling_days", rolling_days=3)
    rows = execute_daily_fixture(sparse_facts, ratio_layer.compile_sql("roas", request))
    assert [row["time"] for row in rows] == ["2025-01-04", "2025-01-05"]
    assert rows[0]["metric_base"] == 5
    assert rows[0]["metric"] == 180 / 120
    assert rows[1]["metric"] == 1080 / 120


def test_legacy_ratio_preserves_separate_actuals_for_full_join_null_keys(ratio_layer, sparse_facts):
    request = QueryRequest(from_date="2025-01-04", to_date="2025-01-04", time_grain="daily",
                           breakdown_dimension_ids=["country"], cumulative_mode="rolling_days", rolling_days=1)
    rows = execute_daily_fixture(sparse_facts, ratio_layer.compile_sql("roas_full", request))
    assert {(row["numerator"], row["denominator"], row["metric_base"], row["metric"]) for row in rows} == {
        (100, None, None, 5), (None, 20, None, 5),
    }


def test_new_comparison_can_return_a_baseline_where_actual_is_missing(ratio_layer, sparse_facts):
    request = QueryRequest(from_date="2025-01-02", to_date="2025-01-03", time_grain="daily",
                           rolling_comparisons=[RollingComparison("day", 30)])
    rows = execute_daily_fixture(sparse_facts, ratio_layer.compile_sql("roas", request))
    assert [(row["time"], row["metric"], row["rolling_30_day"]) for row in rows] == [
        ("2025-01-02", None, 5), ("2025-01-03", None, 100 / 120),
    ]


def test_legacy_same_module_ratios_use_component_frames():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")
    sql = layer.compile_sql("ratio_value_over_primary", QueryRequest(
        from_date="2025-01-02", to_date="2025-01-05", time_grain="daily",
        cumulative_mode="rolling_days", rolling_days=3,
    ))
    assert "SUM(metric_numerator) OVER" in sql and "SUM(metric_denominator) OVER" in sql
    assert "RANGE BETWEEN 2 PRECEDING AND CURRENT ROW" in sql
    assert "SUM(base.metric) OVER" not in sql


def test_ungrouped_count_component_preserves_exact_empty_window_semantics(ratio_layer, sparse_facts):
    sparse_facts.execute("DELETE FROM profit WHERE date < '2025-01-04'")
    sql = ratio_layer.compile_sql("bookings_per_dkk", QueryRequest(
        from_date="2025-01-04", to_date="2025-01-04", time_grain="daily",
        rolling_comparisons=[RollingComparison("day", 7)],
    ))
    assert execute_daily_fixture(sparse_facts, sql)[0]["rolling_7_day"] == 0


def test_zero_spend_returns_null(ratio_layer, sparse_facts):
    sparse_facts.execute("UPDATE spend SET amount = 0 WHERE date < '2025-01-04'")
    sql = ratio_layer.compile_sql("roas", QueryRequest(
        from_date="2025-01-04", to_date="2025-01-04", time_grain="daily",
        rolling_comparisons=[RollingComparison("day", 7)],
    ))
    assert execute_daily_fixture(sparse_facts, sql)[0]["rolling_7_day"] is None


@pytest.mark.parametrize(("unit", "grain", "start", "history", "order"), [
    ("week", "weekly", "2025-01-06", "2024-12-30", "WEEK(MONDAY)"),
    ("week", "daily", "2025-01-08", "2024-12-30", "WEEK(MONDAY)"),
    ("month", "monthly", "2024-03-01", "2024-02-01", "EXTRACT(MONTH FROM time)"),
    ("month", "daily", "2024-03-15", "2024-02-01", "EXTRACT(MONTH FROM time)"),
])
def test_calendar_lookback_excludes_current_calendar_period(unit, grain, start, history, order):
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")
    request = QueryRequest(from_date=start, to_date=start, time_grain=grain,
                           rolling_comparisons=[RollingComparison(unit, 1, "average")])
    sql = layer.compile_sql("metric_filtered_count", request)
    assert f"DATE('{history}')" in sql
    assert order in sql
    assert f"RANGE BETWEEN 1 PRECEDING AND 1 PRECEDING) AS rolling_1_{unit}_average" in sql
    assert "AVG(metric) OVER" in sql


@pytest.mark.parametrize(("metric", "grain", "start", "window", "message"), [
    ("metric_actual_primary", "weekly", "2025-01-06", RollingComparison("day", 7), "does not support"),
    ("metric_actual_primary", "monthly", "2025-01-06", RollingComparison("month", 1), "aligned"),
    ("metric_actual_primary", "daily", "2025-01-06", RollingComparison("day", 367), "periods must be"),
    ("metric_entities_active", "daily", "2025-01-06", RollingComparison("day", 7), "cannot be safely rolled"),
    ("ratio_custom_value", "daily", "2025-01-06", RollingComparison("day", 7), "cannot be safely rolled"),
    ("ratio_primary_per_entity", "daily", "2025-01-06", RollingComparison("day", 7), "additive rolling components"),
    ("ratio_value_over_primary", "daily", "2025-01-06", RollingComparison("day", 7, "average"), "do not accept aggregation"),
])
def test_rolling_comparisons_fail_closed(metric, grain, start, window, message):
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")
    with pytest.raises(CompilationError, match=message):
        layer.compile_sql(metric, QueryRequest(from_date=start, to_date=start, time_grain=grain, rolling_comparisons=[window]))
