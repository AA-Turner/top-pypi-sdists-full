import json
import subprocess
from pathlib import Path

import pytest

from engel_semantic_layer import ColumnRegistry, QueryRequest, SemanticLayer, parse_query_request
from engel_semantic_layer.compiler import CompilationError
from engel_semantic_layer.loader import SemanticConfigError


def _snapshot(name: str) -> str:
    return Path("tests/snapshots").joinpath(name).read_text(encoding="utf-8")


def test_compile_monthly_cohort_sql_snapshot():
    layer = SemanticLayer.from_path("examples/cohorts.yml")

    sql = layer.compile_sql(
        "future_gbv",
        parse_query_request(
            {
                "cohort": {
                    "startDate": "2025-09-01",
                    "timeGrain": "monthly",
                    "deltaGrain": "monthly",
                }
            }
        ),
    )

    assert sql + "\n" == _snapshot("future_gbv_cohort_monthly.sql")


def test_compile_weekly_cohort_sql_snapshot():
    layer = SemanticLayer.from_path("examples/cohorts.yml")

    sql = layer.compile_sql(
        "future_gbv",
        parse_query_request(
            {
                "cohort": {
                    "startDate": "2025-09-08",
                    "timeGrain": "weekly",
                    "deltaGrain": "weekly",
                }
            }
        ),
    )

    assert sql + "\n" == _snapshot("future_gbv_cohort_weekly.sql")


def test_compile_monthly_cohort_with_rolling_month_delta_sql_snapshot():
    layer = SemanticLayer.from_path("examples/cohorts.yml")

    sql = layer.compile_sql(
        "future_gbv",
        parse_query_request(
            {
                "cohort": {
                    "startDate": "2025-09-01",
                    "timeGrain": "monthly",
                    "deltaGrain": "monthly",
                    "timeCalculation": "rolling",
                }
            }
        ),
    )

    assert sql + "\n" == _snapshot("future_gbv_cohort_monthly_rolling.sql")


def test_compile_monthly_cohort_with_weekly_delta_sql_snapshot():
    layer = SemanticLayer.from_path("examples/cohorts.yml")

    sql = layer.compile_sql(
        "future_gbv",
        parse_query_request(
            {
                "cohort": {
                    "startDate": "2025-09-01",
                    "timeGrain": "monthly",
                    "deltaGrain": "weekly",
                }
            }
        ),
    )

    assert sql + "\n" == _snapshot("future_gbv_cohort_monthly_by_week.sql")


@pytest.mark.parametrize(
    ("grain", "unit", "start_date"),
    [
        ("daily", "DAY", "2025-09-01"),
        ("weekly", "ISOWEEK", "2025-09-01"),
        ("monthly", "MONTH", "2025-09-01"),
        ("quarterly", "QUARTER", "2025-07-01"),
        ("yearly", "YEAR", "2025-01-01"),
    ],
)
def test_compile_cohort_supports_calendar_grains(grain, unit, start_date):
    layer = SemanticLayer.from_path("examples/cohorts.yml")

    sql = layer.compile_sql(
        "future_gbv",
        parse_query_request(
            {
                "cohort": {
                    "startDate": start_date,
                    "timeGrain": grain,
                    "deltaGrain": grain,
                }
            }
        ),
    )

    assert f"AS DATE), {unit}) AS `time`" in sql
    assert f"    {unit}\n  ) AS INT64) AS `delta`" in sql


@pytest.mark.parametrize(
    ("grain", "days"),
    [
        ("daily", 1),
        ("weekly", 7),
        ("monthly", 30),
        ("quarterly", 90),
        ("yearly", 365),
    ],
)
def test_compile_cohort_supports_steep_rolling_periods(grain, days):
    layer = SemanticLayer.from_path("examples/cohorts.yml")

    sql = layer.compile_sql(
        "future_gbv",
        parse_query_request(
            {
                "cohort": {
                    "startDate": "2025-09-01",
                    "timeGrain": "monthly",
                    "deltaGrain": grain,
                    "timeCalculation": "rolling",
                }
            }
        ),
    )

    assert "CAST(DIV(DATE_DIFF(" in sql
    assert "    DAY\n" in sql
    assert f"  ), {days}) AS INT64) AS `delta`" in sql
    assert "DATE_TRUNC(CAST(`wide_bookings`.`created_at` AS DATE)" not in sql


def test_compile_cohort_applies_is_not_query_filter(tmp_path):
    model_file = tmp_path / "cohort_filters.yml"
    model_file.write_text(
        """
module:
  identifier: events
  schema: analytics
  table: events
  dimensions:
    - column: country
      type: categorical
  metrics:
    - identifier: event_count
      name: Event count
      calculation: count
      time: events.created_at
      cohort:
        time: events.first_seen_at
      dimensions:
        - country
""".strip(),
        encoding="utf-8",
    )
    layer = SemanticLayer.from_path(model_file)

    sql = layer.compile_sql(
        "event_count",
        parse_query_request(
            {
                "cohort": {
                    "startDate": "2025-09-01",
                    "timeGrain": "monthly",
                    "deltaGrain": "monthly",
                },
                "filters": [
                    {
                        "dimensionId": "country",
                        "filterValues": ["DK", "SE"],
                        "operator": "is-not",
                    }
                ],
            }
        ),
    )

    assert "`events`.`country` NOT IN ('DK','SE')" in sql


def test_cohort_request_does_not_require_activity_date_range():
    request = parse_query_request(
        {
            "cohort": {
                "startDate": "2025-09-01",
                "timeGrain": "monthly",
                "deltaGrain": "weekly",
            }
        }
    )

    assert request.from_date is None
    assert request.to_date is None
    assert request.cohort is not None
    assert request.cohort.delta_grain == "weekly"
    assert request.cohort.time_calculation == "calendar"


@pytest.mark.parametrize("value", ["calendar", "rolling"])
def test_cohort_request_parses_time_calculation(value):
    request = parse_query_request(
        {
            "cohort": {
                "startDate": "2025-09-01",
                "timeGrain": "monthly",
                "deltaGrain": "monthly",
                "timeCalculation": value,
            }
        }
    )

    assert request.cohort is not None
    assert request.cohort.time_calculation == value


def test_query_filter_defaults_to_is_and_rejects_unknown_operator():
    request = parse_query_request(
        {
            "fromDate": "2026-01-01",
            "toDate": "2026-01-31",
            "filters": [{"dimensionId": "country", "filterValues": ["DK"]}],
        }
    )

    assert request.filters[0].operator == "is"

    with pytest.raises(SemanticConfigError, match="Allowed: is, is-not"):
        parse_query_request(
            {
                "fromDate": "2026-01-01",
                "toDate": "2026-01-31",
                "filters": [
                    {
                        "dimensionId": "country",
                        "filterValues": ["DK"],
                        "operator": "contains",
                    }
                ],
            }
        )


def test_cohort_request_rejects_unknown_time_calculation():
    with pytest.raises(SemanticConfigError, match="timeCalculation"):
        parse_query_request(
            {
                "cohort": {
                    "startDate": "2025-09-01",
                    "timeGrain": "monthly",
                    "deltaGrain": "monthly",
                    "timeCalculation": "fiscal",
                }
            }
        )


@pytest.mark.parametrize("missing", ["startDate", "timeGrain", "deltaGrain"])
def test_cohort_request_requires_explicit_contract_fields(missing):
    cohort = {
        "startDate": "2025-09-01",
        "timeGrain": "monthly",
        "deltaGrain": "weekly",
    }
    del cohort[missing]

    with pytest.raises(SemanticConfigError, match=f"Missing required key: {missing}"):
        parse_query_request({"cohort": cohort})


def test_cohort_request_rejects_none_grain():
    with pytest.raises(SemanticConfigError, match="calendar grains"):
        parse_query_request(
            {
                "cohort": {
                    "startDate": "2025-09-01",
                    "timeGrain": "none",
                    "deltaGrain": "monthly",
                }
            }
        )


def test_non_cohort_request_still_requires_dates():
    with pytest.raises(SemanticConfigError, match="fromDate/toDate"):
        parse_query_request({})


def test_model_rejects_invalid_cohort_definition(tmp_path):
    model_file = tmp_path / "invalid.yml"
    model_file.write_text(
        """
module:
  identifier: "events"
  schema: "analytics"
  table: "events"
  metrics:
    - identifier: "event_count"
      name: "Events"
      calculation: "count"
      time: "events.created_at"
      cohort:
        time: "created_at"
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(SemanticConfigError, match="table.column"):
        SemanticLayer.from_path(model_file)


def test_cohort_compile_requires_metric_definition():
    layer = SemanticLayer.from_path("examples/model")

    with pytest.raises(CompilationError, match="does not define cohort.time"):
        layer.compile_sql(
            "metric_event_count",
            parse_query_request(
                {
                    "cohort": {
                        "startDate": "2025-09-01",
                        "timeGrain": "monthly",
                        "deltaGrain": "monthly",
                    }
                }
            ),
        )


def test_cohort_compile_rejects_top_level_time_transforms():
    layer = SemanticLayer.from_path("examples/cohorts.yml")

    with pytest.raises(CompilationError, match="top-level transforms: timeGrain"):
        layer.compile_sql(
            "future_gbv",
            parse_query_request(
                {
                    "timeGrain": "monthly",
                    "cohort": {
                        "startDate": "2025-09-01",
                        "timeGrain": "monthly",
                        "deltaGrain": "monthly",
                    },
                }
            ),
        )


def test_cohort_compile_rejects_target_comparison_mode():
    layer = SemanticLayer.from_path("examples/cohorts.yml")

    with pytest.raises(CompilationError, match="targetComparisonMode"):
        layer.compile_sql(
            "future_gbv",
            parse_query_request(
                {
                    "targetComparisonMode": "value",
                    "cohort": {
                        "startDate": "2025-09-01",
                        "timeGrain": "monthly",
                        "deltaGrain": "monthly",
                    },
                }
            ),
        )


def test_cohort_compile_rejects_start_date_inside_bucket():
    layer = SemanticLayer.from_path("examples/cohorts.yml")

    with pytest.raises(CompilationError, match="must align to the start"):
        layer.compile_sql(
            "future_gbv",
            parse_query_request(
                {
                    "cohort": {
                        "startDate": "2025-09-15",
                        "timeGrain": "monthly",
                        "deltaGrain": "weekly",
                    }
                }
            ),
        )


def test_cohort_compile_rejects_invalid_start_date():
    layer = SemanticLayer.from_path("examples/cohorts.yml")

    with pytest.raises(CompilationError, match="Invalid cohort startDate"):
        layer.compile_sql(
            "future_gbv",
            parse_query_request(
                {
                    "cohort": {
                        "startDate": "September 2025",
                        "timeGrain": "monthly",
                        "deltaGrain": "monthly",
                    }
                }
            ),
        )


def test_cohort_compile_rejects_fanout_relationship(tmp_path):
    model_file = tmp_path / "cohorts.yml"
    model_file.write_text(
        """
semantic_layer:
  modules:
    - identifier: "customers"
      schema: "analytics"
      table: "customers"
      relationships:
        - to_module: "orders"
          from_column: "id"
          to_column: "customer_id"
          relationship_type: "one-to-many"
          join_type: "left"
      metrics:
        - identifier: "customer_value"
          name: "Customer value"
          calculation: "sum"
          time: "customers.created_at"
          value: "customers.value"
          cohort:
            time: "orders.first_order_at"
    - identifier: "orders"
      schema: "analytics"
      table: "orders"
""".strip(),
        encoding="utf-8",
    )
    layer = SemanticLayer.from_path(model_file)

    with pytest.raises(CompilationError, match="fanout-safe"):
        layer.compile_sql(
            "customer_value",
            parse_query_request(
                {
                    "cohort": {
                        "startDate": "2025-01-01",
                        "timeGrain": "monthly",
                        "deltaGrain": "monthly",
                    }
                }
            ),
        )


def test_cohort_slice_adds_required_remote_join(tmp_path):
    model_file = tmp_path / "cohorts.yml"
    model_file.write_text(
        """
semantic_layer:
  modules:
    - identifier: "orders"
      schema: "analytics"
      table: "orders"
      relationships:
        - to_module: "customers"
          from_column: "customer_id"
          to_column: "id"
          relationship_type: "many-to-one"
          join_type: "left"
      metrics:
        - identifier: "order_value"
          name: "Order value"
          calculation: "sum"
          time: "orders.created_at"
          value: "orders.value"
          cohort:
            time: "orders.first_order_at"
          slices:
            - name: "Sweden"
              filter:
                table: "customers"
                column: "country"
                operator: "equals"
                expression: "SE"
    - identifier: "customers"
      schema: "analytics"
      table: "customers"
""".strip(),
        encoding="utf-8",
    )
    layer = SemanticLayer.from_path(model_file)

    sql = layer.compile_sql(
        "order_value",
        QueryRequest(
            slice_name="Sweden",
            cohort=parse_query_request(
                {
                    "cohort": {
                        "startDate": "2025-01-01",
                        "timeGrain": "monthly",
                        "deltaGrain": "monthly",
                    }
                }
            ).cohort,
        ),
    )

    assert "LEFT JOIN `analytics`.`customers` `customers`" in sql
    assert "`customers`.`country` = 'SE'" in sql


def test_strict_column_lint_checks_cohort_time():
    registry = ColumnRegistry.from_dict(
        {
            "landfolk_prod_wide": {
                "wide_bookings": [
                    "created_at",
                    "gross_booking_value",
                    "dim_listing_id",
                    "state",
                ],
                "wide_listings": ["dim_listing_id"],
            }
        }
    )
    layer = SemanticLayer.from_path(
        "examples/cohorts.yml",
        strict_column_lint=True,
        column_registry=registry,
    )

    with pytest.raises(CompilationError, match="first_successful_booking_at"):
        layer.compile_sql(
            "future_gbv",
            parse_query_request(
                {
                    "cohort": {
                        "startDate": "2025-09-01",
                        "timeGrain": "monthly",
                        "deltaGrain": "monthly",
                    }
                }
            ),
        )


def test_strict_column_lint_checks_cohort_join_columns():
    registry = ColumnRegistry.from_dict(
        {
            "landfolk_prod_wide": {
                "wide_bookings": ["created_at", "gross_booking_value", "state"],
                "wide_listings": ["dim_listing_id", "first_successful_booking_at"],
            }
        }
    )
    layer = SemanticLayer.from_path(
        "examples/cohorts.yml",
        strict_column_lint=True,
        column_registry=registry,
    )

    with pytest.raises(CompilationError, match="dim_listing_id"):
        layer.compile_sql(
            "future_gbv",
            parse_query_request(
                {
                    "cohort": {
                        "startDate": "2025-09-01",
                        "timeGrain": "monthly",
                        "deltaGrain": "monthly",
                    }
                }
            ),
        )


def test_metrics_and_catalog_expose_cohort_definition(tmp_path):
    metrics_result = subprocess.run(
        [
            "python",
            "-m",
            "engel_semantic_layer.cli",
            "metrics",
            "--model-path",
            "examples/cohorts.yml",
            "--format",
            "json",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    metric = next(item for item in json.loads(metrics_result.stdout) if item["id"] == "future_gbv")
    assert metric["cohort"] == {"time": "wide_listings.first_successful_booking_at"}

    from engel_semantic_layer.catalog import build_catalog_payload

    payload = build_catalog_payload("examples/cohorts.yml", tmp_path / "catalog.html")
    catalog_metric = next(item for item in payload["metrics"] if item["id"] == "future_gbv")
    assert catalog_metric["cohort"] == {"time": "wide_listings.first_successful_booking_at"}
    assert catalog_metric["compilePreview"]["metadata"]["query_type"] == "cohort"


def test_validate_check_compilable_checks_cohort_path():
    result = subprocess.run(
        [
            "python",
            "-m",
            "engel_semantic_layer.cli",
            "validate",
            "--model-path",
            "examples/cohorts.yml",
            "--check-compilable",
            "--json",
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    payload = json.loads(result.stdout)
    assert payload["compileFailureCount"] == 0
    assert payload["compileCheckedMetrics"] == 1


def test_cohort_explain_output_includes_governed_contract(tmp_path):
    request_file = tmp_path / "request.json"
    request_file.write_text(
        json.dumps(
            {
                "cohort": {
                    "startDate": "2025-09-01",
                    "timeGrain": "monthly",
                    "deltaGrain": "weekly",
                }
            }
        ),
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            "python",
            "-m",
            "engel_semantic_layer.cli",
            "compile",
            "--model-path",
            "examples/cohorts.yml",
            "--metric-id",
            "future_gbv",
            "--request",
            str(request_file),
            "--format",
            "explain",
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    payload = json.loads(result.stdout)
    metadata = payload["explain"]["metadata"]
    assert metadata["query_type"] == "cohort"
    assert metadata["cohort_time"] == "wide_listings.first_successful_booking_at"
    assert metadata["cohort_time_grain"] == "monthly"
    assert metadata["cohort_delta_grain"] == "weekly"
    assert metadata["cohort_time_calculation"] == "calendar"
    assert metadata["cohort_rolling_days"] is None
    assert metadata["cohort_row_limit"] == 500000
    assert metadata["relationship_paths"] == {
        "wide_listings": "wide_bookings -> wide_listings"
    }
