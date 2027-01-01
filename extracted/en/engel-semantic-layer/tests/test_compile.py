import pytest

from engel_semantic_layer import CohortQuery, ColumnRegistry, QueryFilter, QueryRequest, SemanticLayer
from engel_semantic_layer.compiler import CompilationError


def _percentage_target_layer(tmp_path):
    model_file = tmp_path / "percentage_targets.yml"
    model_file.write_text(
        """
semantic_layer:
  modules:
    - identifier: booking_metrics
      schema: analytics
      table: booking_metrics
      metrics:
        - identifier: gross_booking_value
          name: Gross booking value
          calculation: sum
          time: booking_metrics.date
          value: booking_metrics.gross_booking_value
        - identifier: host_revenue
          name: Host revenue
          calculation: sum
          time: booking_metrics.date
          value: booking_metrics.host_revenue
        - identifier: organic_gbv_share
          name: Organic GBV share
          calculation: custom-ratio
          time: booking_metrics.date
          numerator_sql: SUM(IF(channel = 'organic', gross_booking_value, 0))
          denominator_sql: SUM(gross_booking_value)
          format: percentage
        - identifier: booking_conversion_rate
          name: Booking conversion rate
          calculation: ratio
          time: booking_metrics.date
          numerator: booking_metrics.completed_bookings
          denominator: booking_metrics.sessions
          format: percentage
          cohort:
            time: booking_metrics.date
        - identifier: representative_custom_share
          name: Representative custom share
          calculation: custom-ratio
          time: booking_metrics.date
          numerator_sql: "5536"
          denominator_sql: "10000"
          format: percentage
          cohort:
            time: booking_metrics.date
        - identifier: average_booking_value
          name: Average booking value
          calculation: ratio
          time: booking_metrics.date
          numerator: booking_metrics.gross_booking_value
          denominator: booking_metrics.completed_bookings
          format: number
        - identifier: future_take_rate
          name: Future take rate
          calculation: ratio
          time: booking_metrics.date
          numerator: booking_metrics.host_revenue
          denominator: booking_metrics.gross_booking_value
          format: percentage
        - identifier: future_take_rate_ttm
          name: Future take rate TTM
          calculation: metric-variant
          base_metric: future_take_rate
          query_defaults:
            time_grain: monthly
            cumulative_mode: rolling_months
            rolling_months: 12
        - identifier: organic_gbv_share_ttm
          name: Organic GBV share TTM
          calculation: metric-variant
          base_metric: organic_gbv_share
          query_defaults:
            time_grain: monthly
            cumulative_mode: rolling_months
            rolling_months: 12

    - identifier: acquisition_metrics
      schema: analytics
      table: acquisition_metrics
      metrics:
        - identifier: ad_spend
          name: Ad spend
          calculation: sum
          time: acquisition_metrics.date
          value: acquisition_metrics.ad_spend

  cross_module_metrics:
    - identifier: contribution_roas
      name: Contribution ROAS
      calculation: derived-ratio
      numerator_metric: host_revenue
      denominator_metric: ad_spend
      join_on: time
      format: percentage
""".strip(),
        encoding="utf-8",
    )
    return SemanticLayer.from_path(model_file)


def test_compile_count_metric_with_filter_and_breakdown():
    layer = SemanticLayer.from_path("examples/model")

    sql = layer.compile_sql(
        metric_id="metric_event_count",
        request=QueryRequest(
            from_date="2026-02-01T00:00:00Z",
            to_date="2026-02-28T23:59:59Z",
            time_grain="daily",
            breakdown_dimension_ids=["user_email"],
            filters=[
                QueryFilter(
                    dimension_id="user_email",
                    filter_values=["demo-user@example.com"],
                )
            ],
        ),
    )

    assert "COUNT(*) AS metric" in sql
    assert "`analytics_prod.event_log`.`user_email` AS user_email" in sql
    assert "NOT LIKE '%INFORMATION_SCHEMA.COLUMNS%'" in sql
    assert "IN ('demo-user@example.com')" in sql


def test_compile_query_filter_with_is_not_operator():
    layer = SemanticLayer.from_path("examples/model")

    sql = layer.compile_sql(
        metric_id="metric_event_count",
        request=QueryRequest(
            from_date="2026-02-01T00:00:00Z",
            to_date="2026-02-28T23:59:59Z",
            filters=[
                QueryFilter(
                    dimension_id="user_email",
                    filter_values=[
                        "blocked@example.com",
                        "internal@example.com",
                    ],
                    operator="is-not",
                )
            ],
        ),
    )

    assert (
        "`analytics_prod.event_log`.`user_email` NOT IN "
        "('blocked@example.com', "
        "'internal@example.com')"
        in sql
    )


def test_compile_rejects_unknown_query_filter_operator():
    layer = SemanticLayer.from_path("examples/model")

    with pytest.raises(CompilationError, match="Unsupported query filter operator 'contains'"):
        layer.compile_sql(
            metric_id="metric_event_count",
            request=QueryRequest(
                from_date="2026-02-01T00:00:00Z",
                to_date="2026-02-28T23:59:59Z",
                filters=[
                    QueryFilter(
                        dimension_id="user_email",
                        filter_values=["example.com"],
                        operator="contains",
                    )
                ],
            ),
        )


def test_compile_count_distinct_metric():
    layer = SemanticLayer.from_path("examples/model")

    sql = layer.compile_sql(
        metric_id="metric_event_distinct_count",
        request=QueryRequest(
            from_date="2026-02-01T00:00:00Z",
            to_date="2026-02-28T23:59:59Z",
        ),
    )

    assert "COUNT(DISTINCT `analytics_prod.event_log`.`query`) AS metric" in sql


def test_compile_all_wide_record_metrics():
    layer = SemanticLayer.from_path("examples/model")

    metric_ids = [
        "metric_average_primary",
        "metric_count_a",
        "metric_future_delta",
        "metric_actual_primary",
        "metric_count_b",
        "metric_actual_secondary",
        "metric_distinct_users",
        "metric_duration_sum",
    ]

    for metric_id in metric_ids:
        sql = layer.compile_sql(
            metric_id=metric_id,
            request=QueryRequest(
                from_date="2026-01-01T00:00:00Z",
                to_date="2026-12-31T23:59:59Z",
            ),
        )
        assert "FROM `demo-project-123456.analytics_wide.wide_metric_count_a`" in sql
        assert "AS metric" in sql


def test_compile_wide_record_slice():
    layer = SemanticLayer.from_path("examples/model")

    sql = layer.compile_sql(
        metric_id="metric_future_delta",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
            slice_name="SegmentA",
            breakdown_dimension_ids=["segment_group"],
        ),
    )

    assert "`demo-project-123456.analytics_wide.wide_metric_count_a`.`segment_group` AS segment_group" in sql
    assert "`demo-project-123456.analytics_wide.wide_metric_count_a`.`segment_group` = 'SegmentA'" in sql


def test_custom_expression_is_normalized_to_bigquery_string_literals():
    layer = SemanticLayer.from_path("examples/model")
    sql = layer.compile_sql(
        metric_id="metric_average_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
        ),
    )

    assert "status IN ('completed','confirmed','cancelled')" in sql


def test_is_not_null_filter_is_rendered_without_quotes():
    layer = SemanticLayer.from_path("examples/model")
    sql = layer.compile_sql(
        metric_id="metric_actual_secondary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
        ),
    )

    assert "`demo-project-123456.analytics_wide.wide_metric_count_a`.`settled_at` IS NOT NULL" in sql


def test_disallow_unknown_query_filter_dimension():
    layer = SemanticLayer.from_path("examples/model")

    with pytest.raises(CompilationError):
        layer.compile_sql(
            metric_id="metric_actual_secondary",
            request=QueryRequest(
                from_date="2026-01-01T00:00:00Z",
                to_date="2026-12-31T23:59:59Z",
                filters=[QueryFilter(dimension_id="unknown_dimension", filter_values=["x"])],
            ),
        )


def test_disallow_duplicate_breakdown_dimensions():
    layer = SemanticLayer.from_path("examples/model")

    with pytest.raises(CompilationError, match="Duplicate breakdown dimensions"):
        layer.compile_sql(
            metric_id="metric_event_count",
            request=QueryRequest(
                from_date="2026-01-01T00:00:00Z",
                to_date="2026-01-31T23:59:59Z",
                breakdown_dimension_ids=["user_email", "user_email"],
            ),
        )


def test_query_filter_supports_boolean_values(tmp_path):
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    (model_dir / "events.yml").write_text(
        """
module:
  identifier: "events"
  schema: "analytics"
  table: "events"
  dimensions:
    - column: "is_branded"
      type: "categorical"
  metrics:
    - identifier: "event_count"
      name: "Events"
      calculation: "count"
      time: "events.created_at"
      dimensions:
        - "is_branded"
""".strip(),
        encoding="utf-8",
    )

    layer = SemanticLayer.from_path(model_dir)
    sql = layer.compile_sql(
        metric_id="event_count",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-01-31T23:59:59Z",
            filters=[QueryFilter(dimension_id="is_branded", filter_values=["true"])],
        ),
    )

    assert "`analytics.events`.`is_branded` IN (TRUE)" in sql


def test_disallow_unknown_table_reference_in_custom_sql(tmp_path):
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    (model_dir / "records.yml").write_text(
        """
module:
  identifier: "records"
  schema: "analytics"
  table: "records"
  dimensions:
    - column: "country"
      type: "categorical"
  metrics:
    - identifier: "bad_metric"
      name: "Bad metric"
      calculation: "custom-value"
      time: "records.recorded_at"
      sql_expression: "SUM(ghost_table.amount)"
      dimensions:
        - "country"
""".strip()
    )

    layer = SemanticLayer.from_path(model_dir)
    with pytest.raises(CompilationError, match="Unknown table"):
        layer.compile_sql(
            metric_id="bad_metric",
            request=QueryRequest(
                from_date="2026-01-01T00:00:00Z",
                to_date="2026-01-31T23:59:59Z",
            ),
        )


def test_strict_column_lint_fails_for_missing_column():
    registry = ColumnRegistry.from_dict(
        {
            "analytics_wide": {
                "wide_metric_count_a": [
                    "recorded_at",
                    "status",
                    "settled_at",
                    # deliberately missing value_secondary_amount
                ]
            }
        }
    )

    layer = SemanticLayer.from_path(
        "examples/model",
        strict_column_lint=True,
        column_registry=registry,
    )

    with pytest.raises(CompilationError, match="unknown column"):
        layer.compile_sql(
            metric_id="metric_actual_secondary",
            request=QueryRequest(
                from_date="2026-01-01T00:00:00Z",
                to_date="2026-01-31T23:59:59Z",
            ),
        )


def test_strict_column_lint_passes_with_complete_registry():
    registry = ColumnRegistry.from_dict(
        {
            "analytics_wide": {
                "wide_metric_count_a": [
                    "recorded_at",
                    "fulfilled_at",
                    "value_secondary_amount",
                    "status",
                    "settled_at",
                    "segment_group",
                    "value_delta_amount",
                    "outcome",
                ]
            }
        }
    )

    layer = SemanticLayer.from_path(
        "examples/model",
        strict_column_lint=True,
        column_registry=registry,
    )

    sql = layer.compile_sql(
        metric_id="metric_actual_secondary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-01-31T23:59:59Z",
        ),
    )

    assert "SUM(`demo-project-123456.analytics_wide.wide_metric_count_a`.`value_secondary_amount`) AS metric" in sql


def test_compile_mart_entities_metrics():
    layer = SemanticLayer.from_path("examples/model")

    sql = layer.compile_sql(
        metric_id="metric_entities_active",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
            time_grain="monthly",
            breakdown_dimension_ids=["has_last_minute_promotion"],
        ),
    )

    assert "COUNT(DISTINCT `analytics_marts.entity_snapshots`.`dim_entity_id`) AS metric" in sql
    assert "`analytics_marts.entity_snapshots`.`is_live` IS TRUE" in sql
    assert "AS has_last_minute_promotion" in sql


def test_compile_cross_module_derived_ratio_from_single_file():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="ratio_primary_per_entity",
        request=QueryRequest(
            from_date="2025-02-26T00:00:00Z",
            to_date="2025-12-31T23:59:59Z",
            time_grain="monthly",
        ),
    )

    assert "WITH numerator AS (" in sql
    assert "denominator AS (" in sql
    assert "SAFE_DIVIDE(n.metric, NULLIF(d.metric, 0)) AS metric" in sql
    assert "legacy_metric_alias" not in sql  # resolved to compiled SQL, not identifier refs


def test_compile_cross_module_derived_ratio_for_exact_period():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="ratio_primary_per_entity",
        request=QueryRequest(
            from_date="2025-02-26T00:00:00Z",
            to_date="2025-12-31T23:59:59Z",
            time_grain="none",
        ),
    )

    assert "SAFE_DIVIDE(n.metric, NULLIF(d.metric, 0)) AS metric" in sql
    assert "ON 1=1" in sql
    assert "COALESCE(n.time, d.time)" not in sql
    assert "ORDER BY" not in sql


def test_compile_pct_distributed_listings_for_exact_period(tmp_path):
    model_file = tmp_path / "listing_metrics.yml"
    model_file.write_text(
        """
semantic_layer:
  modules:
    - identifier: distributed_listings
      schema: analytics
      table: distributed_listings
      dimensions:
        - column: country
          type: categorical
      metrics:
        - identifier: distributed_listing_count
          name: Distributed listings
          calculation: count-distinct
          time: distributed_listings.date
          distinct_on: distributed_listings.listing_id
          dimensions:
            - country
    - identifier: published_listings
      schema: analytics
      table: published_listings
      dimensions:
        - column: country
          type: categorical
      metrics:
        - identifier: published_listing_count
          name: Published listings
          calculation: count-distinct
          time: published_listings.date
          distinct_on: published_listings.listing_id
          dimensions:
            - country
  cross_module_metrics:
    - identifier: pct_distributed_listings
      name: Percentage of distributed listings
      calculation: derived-ratio
      numerator_metric: distributed_listing_count
      denominator_metric: published_listing_count
      join_on: time
      format: percentage
""".strip(),
        encoding="utf-8",
    )
    layer = SemanticLayer.from_path(model_file)

    sql = layer.compile_sql(
        metric_id="pct_distributed_listings",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-01-31T23:59:59Z",
            time_grain="none",
        ),
    )

    assert "COUNT(DISTINCT `analytics.distributed_listings`.`listing_id`) AS metric" in sql
    assert "COUNT(DISTINCT `analytics.published_listings`.`listing_id`) AS metric" in sql
    assert "SAFE_DIVIDE(n.metric, NULLIF(d.metric, 0)) AS metric" in sql
    assert "ON 1=1" in sql

    breakdown_sql = layer.compile_sql(
        metric_id="pct_distributed_listings",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-01-31T23:59:59Z",
            time_grain="none",
            breakdown_dimension_ids=["country"],
        ),
    )

    assert "COALESCE(n.country, d.country) AS country" in breakdown_sql
    assert "ON n.country IS NOT DISTINCT FROM d.country" in breakdown_sql
    assert "ORDER BY 1" in breakdown_sql
    assert "n.time" not in breakdown_sql

    transformed_sql = layer.compile_sql(
        metric_id="pct_distributed_listings",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-01-31T23:59:59Z",
            time_grain="none",
            time_comparison="yoy",
            target_series="budget",
            breakdown_dimension_ids=["country"],
        ),
    )

    assert "curr.country IS NOT DISTINCT FROM prev.country" in transformed_sql
    assert "curr.country IS NOT DISTINCT FROM nt.country" in transformed_sql
    assert "curr.country IS NOT DISTINCT FROM dt.country" in transformed_sql


def test_compile_all_calculation_types_from_semantic_layer_example():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    metric_ids = [
        "metric_actual_primary",  # sum
        "metric_filtered_count",  # count
        "ratio_value_over_primary",  # ratio
        "metric_average_filtered",  # custom-value
        "ratio_custom_value",  # custom-ratio
        "metric_entities_active",  # count-distinct
        "ratio_primary_per_entity",  # derived-ratio
    ]

    for metric_id in metric_ids:
        sql = layer.compile_sql(
            metric_id=metric_id,
            request=QueryRequest(
                from_date="2025-02-26T00:00:00Z",
                to_date="2025-12-31T23:59:59Z",
                time_grain="monthly",
            ),
        )
        assert "SELECT" in sql


def test_cross_module_breakdown_must_be_allowed_on_both_sides():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    with pytest.raises(CompilationError, match="incompatible breakdowns"):
        layer.compile_sql(
            metric_id="ratio_primary_per_entity",
            request=QueryRequest(
                from_date="2025-02-26T00:00:00Z",
                to_date="2025-12-31T23:59:59Z",
                time_grain="monthly",
                breakdown_dimension_ids=["has_last_minute_promotion"],
            ),
        )


def test_time_comparison_yoy_adds_comparison_columns():
    layer = SemanticLayer.from_path("examples/model")

    sql = layer.compile_sql(
        metric_id="metric_event_count",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-01-31T23:59:59Z",
            time_grain="monthly",
            time_comparison="yoy",
            breakdown_dimension_ids=["user_email"],
        ),
    )

    assert "WITH base AS (" in sql
    assert "prev.metric AS comparison_value" in sql
    assert "AS comparison_percentage" in sql
    assert "DATE_SUB(curr.time, INTERVAL 1 YEAR)" in sql
    assert "DATE(`analytics_prod.event_log`.`creation_time`) >= DATE('2025-01-01')" in sql
    assert "curr.time >= DATE_TRUNC(DATE('2026-01-01'), MONTH)" in sql


def test_time_comparison_yoy_weekly_uses_52_week_shift():
    layer = SemanticLayer.from_path("examples/model")

    sql = layer.compile_sql(
        metric_id="metric_event_count",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-15T23:59:59Z",
            time_grain="weekly",
            time_comparison="yoy",
        ),
    )

    assert "DATE_SUB(curr.time, INTERVAL 52 WEEK)" in sql
    assert "DATE_SUB(curr.time, INTERVAL 1 YEAR)" not in sql


def test_time_comparison_match_weekday_requires_daily_grain():
    layer = SemanticLayer.from_path("examples/model")

    with pytest.raises(CompilationError, match="requires daily timeGrain"):
        layer.compile_sql(
            metric_id="metric_event_count",
            request=QueryRequest(
                from_date="2026-01-01T00:00:00Z",
                to_date="2026-01-31T23:59:59Z",
                time_grain="monthly",
                time_comparison="yoy-match-weekday",
            ),
        )


def test_exclude_open_period_clips_to_previous_month_for_monthly_grain():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-27T23:59:59Z",
            time_grain="monthly",
            exclude_open_period=True,
        ),
    )

    assert "<= DATE('2026-01-31')" in sql


def test_exclude_today_clips_to_previous_day():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-02-01T00:00:00Z",
            to_date="2026-02-27T23:59:59Z",
            time_grain="daily",
            exclude_today=True,
        ),
    )

    assert "<= DATE('2026-02-26')" in sql


def test_time_grain_none_with_yoy_compares_two_windows_without_time_grouping():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-26T23:59:59Z",
            time_grain="none",
            time_comparison="yoy",
        ),
    )

    assert "WITH curr AS (" in sql
    assert "prev AS (" in sql
    assert "prev.metric AS comparison_value" in sql
    assert "comparison_percentage" in sql
    assert "DATE(`demo-project-123456.analytics_wide.wide_metric_count_a`.`recorded_at`) >= DATE('2026-01-01')" in sql
    assert "DATE(`demo-project-123456.analytics_wide.wide_metric_count_a`.`recorded_at`) >= DATE('2025-01-01')" in sql
    assert "DATE_SUB(curr.time" not in sql


def test_time_grain_none_yoy_with_exclude_today_does_not_double_clip_previous_period():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-27T23:59:59Z",
            time_grain="none",
            time_comparison="yoy",
            exclude_today=True,
        ),
    )

    assert "<= DATE('2026-02-26')" in sql
    assert "<= DATE('2025-02-26')" in sql
    assert "<= DATE('2025-02-25')" not in sql


def test_cumulative_mtd_daily_adds_window_sum():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-01-31T23:59:59Z",
            time_grain="daily",
            cumulative_mode="mtd",
        ),
    )

    assert "base.metric AS metric_base" in sql
    assert "SUM(base.metric) OVER" in sql
    assert "DATE_TRUNC(base.time, MONTH)" in sql


def test_cumulative_rolling_days_requires_daily_grain():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    with pytest.raises(CompilationError, match="requires timeGrain='daily'"):
        layer.compile_sql(
            metric_id="metric_future_primary",
            request=QueryRequest(
                from_date="2026-01-01T00:00:00Z",
                to_date="2026-01-31T23:59:59Z",
                time_grain="monthly",
                cumulative_mode="rolling_days",
                rolling_days=30,
            ),
        )


def test_metric_variant_applies_default_rolling_months():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    variant_sql = layer.compile_sql(
        metric_id="metric_future_primary_ttm",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
        ),
    )
    explicit_sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
            time_grain="monthly",
            cumulative_mode="rolling_months",
            rolling_months=12,
        ),
    )

    assert variant_sql == explicit_sql


def test_metric_variant_accepts_time_comparison_on_top_of_defaults():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="ratio_value_over_primary_ttm",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
            time_comparison="yoy",
        ),
    )

    assert "SAFE_DIVIDE((SELECT SUM(hist.metric_numerator)" in sql
    assert "prev.metric AS comparison_value" in sql
    assert "prev.time = DATE_SUB(curr.time, INTERVAL 1 YEAR)" in sql


def test_metric_variant_rejects_conflicting_request_transform():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    with pytest.raises(CompilationError, match="requires rollingMonths=12"):
        layer.compile_sql(
            metric_id="metric_future_primary_ttm",
            request=QueryRequest(
                from_date="2026-01-01T00:00:00Z",
                to_date="2026-12-31T23:59:59Z",
                rolling_months=6,
            ),
        )


def test_cumulative_rolling_months_adds_monthly_trailing_window():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
            time_grain="monthly",
            cumulative_mode="rolling_months",
            rolling_months=12,
        ),
    )

    assert "curr.metric AS metric_base" in sql
    assert "DATE('2025-02-01')" in sql
    assert "curr.time BETWEEN DATE_TRUNC(DATE('2026-01-01'), MONTH)" in sql
    assert "DATE_SUB(curr.time, INTERVAL 11 MONTH)" in sql
    assert "SELECT SUM(hist.metric) FROM base hist" in sql


def test_cumulative_rolling_months_recomputes_ratio_from_window_components():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="ratio_value_over_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
            time_grain="monthly",
            cumulative_mode="rolling_months",
            rolling_months=6,
        ),
    )

    assert "SUM(`demo-project-123456.analytics_wide.wide_metric_count_a`.`value_delta_amount`) AS metric_numerator" in sql
    assert "SUM(`demo-project-123456.analytics_wide.wide_metric_count_a`.`value_primary_amount`) AS metric_denominator" in sql
    assert "SUM(hist.metric_numerator)" in sql
    assert "SUM(hist.metric_denominator)" in sql
    assert "AVG(hist.metric)" not in sql


def test_cumulative_rolling_months_requires_monthly_grain():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    with pytest.raises(CompilationError, match="requires timeGrain='monthly'"):
        layer.compile_sql(
            metric_id="metric_future_primary",
            request=QueryRequest(
                from_date="2026-01-01T00:00:00Z",
                to_date="2026-12-31T23:59:59Z",
                time_grain="daily",
                cumulative_mode="rolling_months",
                rolling_months=12,
            ),
        )


def test_cumulative_rolling_months_supports_yoy_comparison_after_rolling():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="ratio_value_over_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
            time_grain="monthly",
            time_comparison="yoy",
            cumulative_mode="rolling_months",
            rolling_months=12,
        ),
    )

    assert "DATE('2024-02-01')" in sql
    assert "SAFE_DIVIDE((SELECT SUM(hist.metric_numerator)" in sql
    assert "LEFT JOIN base prev" in sql
    assert "prev.time = DATE_SUB(curr.time, INTERVAL 1 YEAR)" in sql
    assert "prev.metric AS comparison_value" in sql
    assert "curr.time >= DATE_TRUNC(DATE('2026-01-01'), MONTH)" in sql


def test_rolling_months_supports_target_series():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
            time_grain="monthly",
            cumulative_mode="rolling_months",
            rolling_months=12,
            target_series="budget",
        ),
    )

    # Monthly targets are joined first (expanded window so history is available),
    # then rolling wraps both metric and target_value — same pattern as YTD.
    assert "LEFT JOIN targets t" in sql
    assert "DATE('2025-02-01')" in sql  # expanded target from-date

    # The rolled metric still uses the trailing 12-month window.
    assert "DATE_SUB(curr.time, INTERVAL 11 MONTH)" in sql
    assert "SELECT SUM(hist.metric) FROM base hist" in sql

    # target_value gets the same trailing-window sum.
    assert "curr.target_value AS target_value_base" in sql
    assert "SELECT SUM(hist.target_value) FROM base hist" in sql

    # target_comparison_percentage is recomputed from rolled sums, not monthly.
    assert "target_comparison_percentage" in sql


def test_rolling_months_target_series_preserves_breakdown_dimension():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-06-30T23:59:59Z",
            time_grain="monthly",
            cumulative_mode="rolling_months",
            rolling_months=6,
            target_series="budget",
            breakdown_dimension_ids=["segment_group"],
        ),
    )

    # The rolling target window must match on the breakdown dimension too.
    assert "hist.segment_group IS NOT DISTINCT FROM curr.segment_group" in sql
    assert "curr.segment_group = t.segment_group" in sql


def test_rolling_months_target_series_supports_yoy_comparison():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
            time_grain="monthly",
            cumulative_mode="rolling_months",
            rolling_months=12,
            time_comparison="yoy",
            target_series="budget",
        ),
    )

    # YoY comparison is applied to the rolled metric, then the rolled target join
    # is layered on top so all three outputs coexist.
    assert "prev.metric AS comparison_value" in sql
    assert "SELECT SUM(hist.target_value) FROM base hist" in sql
    assert "target_comparison_percentage" in sql


def test_rolling_months_target_series_matches_ytd_pattern_for_ratio_targets():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    ytd_sql = layer.compile_sql(
        metric_id="ratio_primary_per_entity",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-06-30T23:59:59Z",
            time_grain="monthly",
            cumulative_mode="ytd",
            target_series="budget",
        ),
    )
    rolling_sql = layer.compile_sql(
        metric_id="ratio_primary_per_entity",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-06-30T23:59:59Z",
            time_grain="monthly",
            cumulative_mode="rolling_months",
            rolling_months=6,
            target_series="budget",
        ),
    )

    # Both modes join numerator/denominator targets as a ratio, then cumulate
    # that target_value the same way — YTD via window, rolling via correlated sum.
    assert "numerator_targets" in ytd_sql
    assert "numerator_targets" in rolling_sql
    assert "SAFE_DIVIDE(nt.target_value, NULLIF(dt.target_value, 0)) AS target_value" in ytd_sql
    assert "SAFE_DIVIDE(nt.target_value, NULLIF(dt.target_value, 0)) AS target_value" in rolling_sql
    assert "SUM(base.target_value) OVER" in ytd_sql
    assert "SELECT SUM(hist.target_value) FROM base hist" in rolling_sql


def test_metric_variant_ttm_supports_target_series():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="metric_future_primary_ttm",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
            target_series="budget",
        ),
    )

    assert "DATE_SUB(curr.time, INTERVAL 11 MONTH)" in sql
    assert "SELECT SUM(hist.target_value) FROM base hist" in sql
    assert "target_comparison_percentage" in sql


@pytest.mark.parametrize(
    ("metric_id", "metric_expression"),
    [
        (
            "organic_gbv_share",
            "SAFE_DIVIDE((SUM(IF(channel = 'organic', gross_booking_value, 0))), "
            "NULLIF((SUM(gross_booking_value)), 0))",
        ),
        (
            "booking_conversion_rate",
            "SAFE_DIVIDE(SUM(`analytics.booking_metrics`.`completed_bookings`), "
            "NULLIF(SUM(`analytics.booking_metrics`.`sessions`), 0))",
        ),
    ],
)
def test_percentage_direct_actuals_and_targets_use_canonical_ratios(
    tmp_path, metric_id, metric_expression
):
    layer = _percentage_target_layer(tmp_path)

    sql = layer.compile_sql(
        metric_id=metric_id,
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-28T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
        ),
    )

    assert f"{metric_expression} AS metric" in sql
    assert f"= '{metric_id}'" in sql
    assert "\n  t.target_value," in sql
    assert (
        "SAFE_MULTIPLY(SAFE_DIVIDE(curr.metric - t.target_value, "
        "NULLIF(t.target_value, 0)), 100) AS target_comparison_percentage"
    ) in sql
    assert "* 100" not in sql


@pytest.mark.parametrize("time_grain", ["monthly", "none"])
def test_custom_ratio_percentage_compiles_to_canonical_ratio(tmp_path, time_grain):
    layer = _percentage_target_layer(tmp_path)

    sql = layer.compile_sql(
        metric_id="representative_custom_share",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-28T23:59:59Z",
            time_grain=time_grain,
            time_comparison="yoy",
        ),
    )

    # 5536 / 10000 is canonically 0.5536; consumers present it as 55.36%.
    assert "SAFE_DIVIDE((5536), NULLIF((10000), 0)) AS metric" in sql
    assert "(SAFE_DIVIDE((5536), NULLIF((10000), 0))) * 100 AS metric" not in sql
    assert (
        "SAFE_MULTIPLY(SAFE_DIVIDE(curr.metric - prev.metric, "
        "NULLIF(prev.metric, 0)), 100) AS comparison_percentage"
    ) in sql


@pytest.mark.parametrize(
    ("metric_id", "metric_expression"),
    [
        (
            "booking_conversion_rate",
            "SAFE_DIVIDE(SUM(`booking_metrics`.`completed_bookings`), "
            "NULLIF(SUM(`booking_metrics`.`sessions`), 0))",
        ),
        (
            "representative_custom_share",
            "SAFE_DIVIDE((5536), NULLIF((10000), 0))",
        ),
    ],
)
def test_percentage_cohort_actual_uses_canonical_ratio(tmp_path, metric_id, metric_expression):
    layer = _percentage_target_layer(tmp_path)

    sql = layer.compile_sql(
        metric_id=metric_id,
        request=QueryRequest(
            cohort=CohortQuery(
                start_date="2026-01-01",
                time_grain="monthly",
                delta_grain="monthly",
            )
        ),
    )

    assert f"CAST({metric_expression} AS FLOAT64) AS `metric`" in sql
    assert "* 100" not in sql


def test_percentage_same_module_component_actual_and_target_use_canonical_ratios(tmp_path):
    layer = _percentage_target_layer(tmp_path)

    sql = layer.compile_sql(
        metric_id="future_take_rate",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-28T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
        ),
    )

    assert (
        "SAFE_DIVIDE(SUM(`analytics.booking_metrics`.`host_revenue`), "
        "NULLIF(SUM(`analytics.booking_metrics`.`gross_booking_value`), 0)) AS metric"
    ) in sql
    assert "numerator_targets AS (" in sql
    assert "denominator_targets AS (" in sql
    assert "= 'host_revenue'" in sql
    assert "= 'gross_booking_value'" in sql
    target_expression = "SAFE_DIVIDE(nt.target_value, NULLIF(dt.target_value, 0))"
    assert f"{target_expression} AS target_value" in sql
    assert f"curr.metric - ({target_expression})" in sql
    assert "* 100" not in sql


def test_percentage_cross_module_actual_and_target_use_canonical_ratios(tmp_path):
    layer = _percentage_target_layer(tmp_path)

    sql = layer.compile_sql(
        metric_id="contribution_roas",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-28T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
        ),
    )

    assert "SAFE_DIVIDE(n.metric, NULLIF(d.metric, 0)) AS metric" in sql
    target_expression = "SAFE_DIVIDE(nt.target_value, NULLIF(dt.target_value, 0))"
    assert f"{target_expression} AS target_value" in sql
    assert f"curr.metric - ({target_expression})" in sql
    assert "* 100" not in sql


def test_percentage_cumulative_actuals_and_targets_remain_ratios(tmp_path):
    layer = _percentage_target_layer(tmp_path)

    sql = layer.compile_sql(
        metric_id="organic_gbv_share",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
            cumulative_mode="ytd",
        ),
    )

    assert "SUM(base.metric) OVER" in sql
    assert "base.target_value AS target_value_base" in sql
    assert "SUM(base.target_value) OVER" in sql
    assert "AS target_comparison_percentage" in sql
    assert "* 100" not in sql


@pytest.mark.parametrize(
    ("metric_id", "target_expression"),
    [
        ("organic_gbv_share_ttm", "t.target_value"),
        (
            "future_take_rate_ttm",
            "SAFE_DIVIDE(nt.target_value, NULLIF(dt.target_value, 0)) AS target_value",
        ),
    ],
)
def test_percentage_rolling_variants_preserve_ratios_and_relative_comparisons(
    tmp_path, metric_id, target_expression
):
    layer = _percentage_target_layer(tmp_path)

    sql = layer.compile_sql(
        metric_id=metric_id,
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
            target_series="budget",
            time_comparison="yoy",
        ),
    )

    assert "SAFE_DIVIDE((SELECT SUM(hist.metric_numerator)" in sql
    assert target_expression in sql
    assert "SELECT SUM(hist.target_value) FROM base hist" in sql
    assert "prev.metric AS comparison_value" in sql
    assert (
        "SAFE_MULTIPLY(SAFE_DIVIDE(curr.metric - prev.metric, "
        "NULLIF(prev.metric, 0)), 100) AS comparison_percentage"
    ) in sql
    assert "AS target_comparison_percentage" in sql
    assert "* 100" not in sql


def test_percentage_cross_module_rolling_ratio_is_not_scaled(tmp_path):
    layer = _percentage_target_layer(tmp_path)

    sql = layer.compile_sql(
        metric_id="contribution_roas",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
            time_grain="monthly",
            cumulative_mode="rolling_months",
            rolling_months=12,
        ),
    )

    assert "SAFE_DIVIDE(n.metric, NULLIF(d.metric, 0)) AS metric" in sql
    assert "SAFE_DIVIDE((SELECT SUM(hist.numerator)" in sql
    assert "NULLIF((SELECT SUM(hist.denominator)" in sql
    assert "* 100" not in sql


def test_number_actuals_targets_and_component_targets_are_unchanged(tmp_path):
    percentage_layer = _percentage_target_layer(tmp_path)
    number_ratio_sql = percentage_layer.compile_sql(
        metric_id="average_booking_value",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-28T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
        ),
    )
    example_layer = SemanticLayer.from_path("examples/semantic_layer.yml")
    component_sql = example_layer.compile_sql(
        metric_id="ratio_primary_per_entity",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-28T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
        ),
    )

    assert (
        "SAFE_DIVIDE(SUM(`analytics.booking_metrics`.`gross_booking_value`), "
        "NULLIF(SUM(`analytics.booking_metrics`.`completed_bookings`), 0)) AS metric"
    ) in number_ratio_sql
    assert "\n  t.target_value," in number_ratio_sql
    assert (
        "SAFE_MULTIPLY(SAFE_DIVIDE(curr.metric - t.target_value, "
        "NULLIF(t.target_value, 0)), 100) AS target_comparison_percentage"
    ) in number_ratio_sql
    assert "SAFE_DIVIDE(nt.target_value, NULLIF(dt.target_value, 0)) AS target_value" in component_sql
    assert "* 100" not in number_ratio_sql
    assert "* 100" not in component_sql


def test_target_series_comparison_adds_target_join():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-26T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
        ),
    )

    assert "WITH curr AS (" in sql
    assert "targets AS (" in sql
    assert "fct_targets_monthly" in sql
    assert "target_value" in sql
    assert "target_comparison_percentage" in sql
    assert "= 'budget'" in sql
    assert "= 'metric_future_primary'" in sql


def test_target_series_comparison_supports_metric_target_name_mapping(tmp_path):
    model_file = tmp_path / "semantic_layer.yml"
    model_file.write_text(
        """
semantic_layer:
  modules:
    - identifier: "m"
      project: "demo-project-123456"
      schema: "analytics_wide"
      table: "wide_metric_count_a"
      metrics:
        - identifier: "metric_future_primary"
          target_name: "metric_future_primary_target"
          name: "Future Primary"
          calculation: "sum"
          time: "wide_metric_count_a.recorded_at"
          value: "wide_metric_count_a.value_primary_amount"
  cross_module_metrics: []
""".strip(),
        encoding="utf-8",
    )

    layer = SemanticLayer.from_path(model_file)
    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-26T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
        ),
    )

    assert "= 'metric_future_primary_target'" in sql
    assert "= 'metric_future_primary'" not in sql


def test_same_module_ratio_target_series_uses_component_targets(tmp_path):
    model_file = tmp_path / "semantic_layer.yml"
    model_file.write_text(
        """
semantic_layer:
  modules:
    - identifier: "wide_metric_count_a"
      schema: "analytics_wide"
      table: "wide_metric_count_a"
      metrics:
        - identifier: "metric_future_primary"
          name: "Primary Metric, Future"
          calculation: "sum"
          time: "wide_metric_count_a.recorded_at"
          value: "wide_metric_count_a.value_primary_amount"
          filters:
            - column: "status"
              operator: "in"
              expression: "confirmed,completed"
        - identifier: "metric_duration_units"
          name: "Duration Units"
          calculation: "sum"
          time: "wide_metric_count_a.recorded_at"
          value: "wide_metric_count_a.duration_units"
          filters:
            - column: "status"
              operator: "in"
              expression: "confirmed,completed"
        - identifier: "ratio_per_unit"
          target_name: "dedicated_ratio_target_should_not_be_used"
          name: "Average Unit Rate, Future"
          calculation: "ratio"
          time: "wide_metric_count_a.recorded_at"
          numerator: "wide_metric_count_a.value_primary_amount"
          denominator: "wide_metric_count_a.duration_units"
          format: "number"
          filters:
            - column: "status"
              operator: "in"
              expression: "confirmed,completed"
  cross_module_metrics: []
""".strip(),
        encoding="utf-8",
    )

    layer = SemanticLayer.from_path(model_file)
    sql = layer.compile_sql(
        metric_id="ratio_per_unit",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-26T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
        ),
    )

    assert "numerator_targets AS (" in sql
    assert "denominator_targets AS (" in sql
    assert "= 'metric_future_primary'" in sql
    assert "= 'metric_duration_units'" in sql
    assert "dedicated_ratio_target_should_not_be_used" not in sql
    assert "SAFE_DIVIDE(nt.target_value, NULLIF(dt.target_value, 0)) AS target_value" in sql


def test_same_module_ratio_target_series_uses_component_target_name_mapping(tmp_path):
    model_file = tmp_path / "semantic_layer.yml"
    model_file.write_text(
        """
semantic_layer:
  modules:
    - identifier: "wide_metric_count_a"
      schema: "analytics_wide"
      table: "wide_metric_count_a"
      metrics:
        - identifier: "metric_future_primary"
          target_name: "metric_future_primary_target"
          name: "Primary Metric, Future"
          calculation: "sum"
          time: "wide_metric_count_a.recorded_at"
          value: "wide_metric_count_a.value_primary_amount"
        - identifier: "metric_duration_units"
          target_name: "metric_duration_units_target"
          name: "Duration Units"
          calculation: "sum"
          time: "wide_metric_count_a.recorded_at"
          value: "wide_metric_count_a.duration_units"
        - identifier: "ratio_per_unit"
          name: "Average Unit Rate, Future"
          calculation: "ratio"
          time: "wide_metric_count_a.recorded_at"
          numerator: "wide_metric_count_a.value_primary_amount"
          denominator: "wide_metric_count_a.duration_units"
          format: "number"
  cross_module_metrics: []
""".strip(),
        encoding="utf-8",
    )

    layer = SemanticLayer.from_path(model_file)
    sql = layer.compile_sql(
        metric_id="ratio_per_unit",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-26T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
        ),
    )

    assert "= 'metric_future_primary_target'" in sql
    assert "= 'metric_duration_units_target'" in sql
    assert "= 'ratio_per_unit'" not in sql


def test_same_module_ratio_target_series_falls_back_when_components_are_ambiguous(tmp_path):
    model_file = tmp_path / "semantic_layer.yml"
    model_file.write_text(
        """
semantic_layer:
  modules:
    - identifier: "wide_metric_count_a"
      schema: "analytics_wide"
      table: "wide_metric_count_a"
      metrics:
        - identifier: "metric_future_primary_a"
          name: "Primary Metric, Future A"
          calculation: "sum"
          time: "wide_metric_count_a.recorded_at"
          value: "wide_metric_count_a.value_primary_amount"
        - identifier: "metric_future_primary_b"
          name: "Primary Metric, Future B"
          calculation: "sum"
          time: "wide_metric_count_a.recorded_at"
          value: "wide_metric_count_a.value_primary_amount"
        - identifier: "metric_duration_units"
          name: "Duration Units"
          calculation: "sum"
          time: "wide_metric_count_a.recorded_at"
          value: "wide_metric_count_a.duration_units"
        - identifier: "ratio_per_unit"
          name: "Average Unit Rate, Future"
          calculation: "ratio"
          time: "wide_metric_count_a.recorded_at"
          numerator: "wide_metric_count_a.value_primary_amount"
          denominator: "wide_metric_count_a.duration_units"
          format: "number"
  cross_module_metrics: []
""".strip(),
        encoding="utf-8",
    )

    layer = SemanticLayer.from_path(model_file)
    sql = layer.compile_sql(
        metric_id="ratio_per_unit",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-26T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
        ),
    )

    assert "numerator_targets AS (" not in sql
    assert "targets AS (" in sql
    assert "= 'ratio_per_unit'" in sql


def test_derived_ratio_target_series_uses_component_targets():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="ratio_primary_per_entity",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-26T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
        ),
    )

    assert "numerator_targets AS (" in sql
    assert "denominator_targets AS (" in sql
    assert "= 'metric_actual_primary'" in sql
    assert "= 'metric_entities_active'" in sql
    assert "= 'ratio_primary_per_entity'" not in sql
    assert "SAFE_DIVIDE(nt.target_value, NULLIF(dt.target_value, 0)) AS target_value" in sql


def test_derived_ratio_target_series_uses_component_target_name_mapping(tmp_path):
    model_file = tmp_path / "semantic_layer.yml"
    model_file.write_text(
        """
semantic_layer:
  modules:
    - identifier: "m1"
      schema: "s"
      table: "metric_count_a"
      metrics:
        - identifier: "num"
          target_name: "gross_profit"
          name: "Numerator"
          calculation: "sum"
          time: "metric_count_a.recorded_at"
          value: "metric_count_a.amount"

    - identifier: "m2"
      schema: "s"
      table: "entities"
      metrics:
        - identifier: "den"
          target_name: "ad_spend"
          name: "Denominator"
          calculation: "sum"
          time: "entities.recorded_at"
          value: "entities.amount"

  cross_module_metrics:
    - identifier: "ratio"
      target_name: "ratio_target_should_not_be_used"
      name: "Ratio"
      calculation: "derived-ratio"
      numerator_metric: "num"
      denominator_metric: "den"
      join_on: "time"
""".strip(),
        encoding="utf-8",
    )

    layer = SemanticLayer.from_path(model_file)
    sql = layer.compile_sql(
        metric_id="ratio",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-26T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
        ),
    )

    assert "= 'gross_profit'" in sql
    assert "= 'ad_spend'" in sql
    assert "ratio_target_should_not_be_used" not in sql


def test_target_series_comparison_applies_dimension_filters_to_targets():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-26T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
            filters=[QueryFilter(dimension_id="segment_group", filter_values=["SegmentA"])],
        ),
    )

    assert "`demo-project-123456.analytics_wide.wide_metric_count_a`.`segment_group` IN ('SegmentA')" in sql
    assert "`demo-project-123456.analytics_prod.fct_targets_monthly`.`segment_group` IN ('SegmentA')" in sql


def test_target_series_comparison_applies_is_not_filters_to_actuals_and_targets():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-26T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
            filters=[
                QueryFilter(
                    dimension_id="segment_group",
                    filter_values=["SegmentA"],
                    operator="is-not",
                )
            ],
        ),
    )

    assert (
        "`demo-project-123456.analytics_wide.wide_metric_count_a`.`segment_group` "
        "NOT IN ('SegmentA')"
        in sql
    )
    assert (
        "`demo-project-123456.analytics_prod.fct_targets_monthly`.`segment_group` "
        "NOT IN ('SegmentA')"
        in sql
    )


def test_target_series_comparison_supports_dimension_target_column_mapping(tmp_path):
    model_file = tmp_path / "semantic_layer.yml"
    model_file.write_text(
        """
semantic_layer:
  modules:
    - identifier: "m"
      project: "demo-project-123456"
      schema: "analytics_wide"
      table: "wide_metric_count_a"
      dimensions:
        - column: "geo_country"
          type: "categorical"
          target_column: "booker_destination"
      metrics:
        - identifier: "metric_future_primary"
          name: "Future Primary"
          calculation: "sum"
          time: "wide_metric_count_a.recorded_at"
          value: "wide_metric_count_a.value_primary_amount"
          dimensions:
            - "geo_country"
  cross_module_metrics: []
""".strip(),
        encoding="utf-8",
    )

    layer = SemanticLayer.from_path(model_file)
    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-26T23:59:59Z",
            time_grain="monthly",
            target_series="budget",
            breakdown_dimension_ids=["geo_country"],
            filters=[QueryFilter(dimension_id="geo_country", filter_values=["DK"])],
        ),
    )

    assert "`demo-project-123456.analytics_prod.fct_targets_monthly`.`booker_destination` AS geo_country" in sql
    assert "curr.geo_country = t.geo_country" in sql
    assert "`demo-project-123456.analytics_prod.fct_targets_monthly`.`booker_destination` IN ('DK')" in sql


def test_strict_lint_validates_target_columns_for_target_comparison():
    registry = ColumnRegistry.from_dict(
        {
            "analytics_wide": {
                "wide_metric_count_a": [
                    "recorded_at",
                    "value_primary_amount",
                    "status",
                    "segment_group",
                ]
            },
            "analytics_prod": {
                "fct_targets_monthly": [
                    "time",
                    "metric",
                    "series",
                    "value",
                    # segment_group intentionally missing
                ]
            },
        }
    )

    layer = SemanticLayer.from_path(
        "examples/semantic_layer.yml",
        strict_column_lint=True,
        column_registry=registry,
    )

    with pytest.raises(CompilationError, match="fct_targets_monthly"):
        layer.compile_sql(
            metric_id="metric_future_primary",
            request=QueryRequest(
                from_date="2026-01-01T00:00:00Z",
                to_date="2026-02-26T23:59:59Z",
                time_grain="monthly",
                target_series="budget_current",
                filters=[QueryFilter(dimension_id="segment_group", filter_values=["SegmentA"])],
            ),
        )


def test_strict_lint_uses_mapped_target_column_for_target_comparison(tmp_path):
    model_file = tmp_path / "strict_lint_target_mapping_model.yml"
    model_file.write_text(
        """
semantic_layer:
  modules:
    - identifier: "m"
      schema: "analytics_wide"
      table: "wide_metric_count_a"
      dimensions:
        - column: "geo_country"
          type: "categorical"
          target_column: "booker_destination"
      metrics:
        - identifier: "metric_future_primary"
          name: "Future Primary"
          calculation: "sum"
          time: "wide_metric_count_a.recorded_at"
          value: "wide_metric_count_a.value_primary_amount"
          dimensions:
            - "geo_country"
  cross_module_metrics: []
""".strip(),
        encoding="utf-8",
    )

    registry = ColumnRegistry.from_dict(
        {
            "analytics_wide": {"wide_metric_count_a": ["recorded_at", "value_primary_amount", "geo_country"]},
            "analytics_prod": {
                "fct_targets_monthly": [
                    "time",
                    "metric",
                    "series",
                    "value",
                    # booker_destination intentionally missing
                ]
            },
        }
    )

    layer = SemanticLayer.from_path(
        model_file,
        strict_column_lint=True,
        column_registry=registry,
    )

    with pytest.raises(CompilationError, match="booker_destination"):
        layer.compile_sql(
            metric_id="metric_future_primary",
            request=QueryRequest(
                from_date="2026-01-01T00:00:00Z",
                to_date="2026-02-26T23:59:59Z",
                time_grain="monthly",
                target_series="budget_current",
                breakdown_dimension_ids=["geo_country"],
            ),
        )



def test_cumulative_mode_applies_to_target_values_too():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-12-31T23:59:59Z",
            time_grain="monthly",
            target_series="budget_current",
            cumulative_mode="ytd",
        ),
    )

    assert "target_value_base" in sql
    assert "SUM(base.target_value) OVER" in sql
    assert "AS target_value" in sql


def test_kitchen_sink_query_composition_works_together():
    layer = SemanticLayer.from_path("examples/semantic_layer.yml")

    sql = layer.compile_sql(
        metric_id="metric_future_primary",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-02-27T23:59:59Z",
            time_grain="monthly",
            time_comparison="yoy",
            target_series="budget_current",
            cumulative_mode="ytd",
            exclude_open_period=True,
            exclude_today=True,
            breakdown_dimension_ids=["segment_group"],
            filters=[QueryFilter(dimension_id="segment_group", filter_values=["SegmentA"])],
        ),
    )

    assert "comparison_value" in sql
    assert "comparison_percentage" in sql
    assert "target_value" in sql
    assert "target_comparison_percentage" in sql
    assert "metric_base" in sql
    assert "target_value_base" in sql
    assert "DATE_SUB(curr.time, INTERVAL 1 YEAR)" in sql


def test_cross_module_join_type_full_outer(tmp_path):
    model_file = tmp_path / "semantic_layer.yml"
    model_file.write_text(
        """
semantic_layer:
  modules:
    - identifier: "metric_count_a"
      schema: "s"
      table: "metric_count_a"
      metrics:
        - identifier: "num"
          name: "Numerator"
          calculation: "sum"
          time: "metric_count_a.recorded_at"
          value: "metric_count_a.amount"

    - identifier: "entities"
      schema: "s"
      table: "entities"
      metrics:
        - identifier: "den"
          name: "Denominator"
          calculation: "count"
          time: "entities.recorded_at"

  cross_module_metrics:
    - identifier: "ratio"
      name: "Ratio"
      calculation: "derived-ratio"
      numerator_metric: "num"
      denominator_metric: "den"
      join_on: "time"
      join_type: "full"
""".strip(),
        encoding="utf-8",
    )

    layer = SemanticLayer.from_path(model_file)
    sql = layer.compile_sql(
        "ratio",
        QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-01-31T23:59:59Z",
            time_grain="monthly",
        ),
    )

    assert "FULL OUTER JOIN denominator d" in sql


def test_missing_join_path_error_is_actionable(tmp_path):
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    (model_dir / "records.yml").write_text(
        """
module:
  identifier: "records"
  schema: "analytics"
  table: "records"
  dimensions:
    - column: "id"
      type: "categorical"
  metrics:
    - identifier: "records_count"
      name: "Records count"
      calculation: "count"
      time: "records.recorded_at"
      dimensions:
        - "customers.country"
""".strip()
    )
    (model_dir / "customers.yml").write_text(
        """
module:
  identifier: "customers"
  schema: "analytics"
  table: "customers"
  dimensions:
    - column: "country"
      type: "categorical"
""".strip()
    )

    layer = SemanticLayer.from_path(model_dir)

    with pytest.raises(CompilationError) as exc:
        layer.compile_sql(
            metric_id="records_count",
            request=QueryRequest(
                from_date="2026-01-01T00:00:00Z",
                to_date="2026-01-31T23:59:59Z",
                breakdown_dimension_ids=["customers.country"],
            ),
        )

    msg = str(exc.value)
    assert "Missing relationship path" in msg
    assert "customers" in msg
    assert "referenced by" in msg


def test_relationship_allows_cross_module_dimension_breakdown(tmp_path):
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    (model_dir / "bookings.yml").write_text(
        """
module:
  identifier: "bookings"
  schema: "analytics"
  table: "bookings"
  dimensions:
    - column: "listing_id"
      type: "categorical"
  relationships:
    - to_module: "listings"
      from_column: "listing_id"
      to_column: "id"
      relationship_type: "many-to-one"
      join_type: "left"
  metrics:
    - identifier: "booking_count"
      name: "Booking count"
      calculation: "count"
      time: "bookings.created_at"
      dimensions:
        - "listings.country"
""".strip(),
        encoding="utf-8",
    )
    (model_dir / "listings.yml").write_text(
        """
module:
  identifier: "listings"
  schema: "analytics"
  table: "listings"
  dimensions:
    - column: "id"
      type: "categorical"
    - column: "country"
      type: "categorical"
""".strip(),
        encoding="utf-8",
    )

    layer = SemanticLayer.from_path(model_dir)
    sql = layer.compile_sql(
        metric_id="booking_count",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-01-31T23:59:59Z",
            breakdown_dimension_ids=["listings.country"],
        ),
    )

    assert "LEFT JOIN `analytics.listings`" in sql
    assert "`analytics.listings`.`country` AS listings_country" in sql


def test_ambiguous_relationship_path_is_actionable(tmp_path):
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    (model_dir / "a.yml").write_text(
        """
module:
  identifier: "a"
  schema: "analytics"
  table: "a"
  dimensions:
    - column: "b_id"
      type: "categorical"
    - column: "c_id"
      type: "categorical"
  relationships:
    - to_module: "b"
      from_column: "b_id"
      to_column: "id"
      relationship_type: "many-to-one"
    - to_module: "c"
      from_column: "c_id"
      to_column: "id"
      relationship_type: "many-to-one"
  metrics:
    - identifier: "a_count"
      name: "A count"
      calculation: "count"
      time: "a.created_at"
      dimensions:
        - "d.segment"
""".strip(),
        encoding="utf-8",
    )
    (model_dir / "b.yml").write_text(
        """
module:
  identifier: "b"
  schema: "analytics"
  table: "b"
  dimensions:
    - column: "id"
      type: "categorical"
    - column: "d_id"
      type: "categorical"
  relationships:
    - to_module: "d"
      from_column: "d_id"
      to_column: "id"
      relationship_type: "many-to-one"
""".strip(),
        encoding="utf-8",
    )
    (model_dir / "c.yml").write_text(
        """
module:
  identifier: "c"
  schema: "analytics"
  table: "c"
  dimensions:
    - column: "id"
      type: "categorical"
    - column: "d_id"
      type: "categorical"
  relationships:
    - to_module: "d"
      from_column: "d_id"
      to_column: "id"
      relationship_type: "many-to-one"
""".strip(),
        encoding="utf-8",
    )
    (model_dir / "d.yml").write_text(
        """
module:
  identifier: "d"
  schema: "analytics"
  table: "d"
  dimensions:
    - column: "id"
      type: "categorical"
    - column: "segment"
      type: "categorical"
""".strip(),
        encoding="utf-8",
    )

    layer = SemanticLayer.from_path(model_dir)
    with pytest.raises(CompilationError, match="Ambiguous relationship path"):
        layer.compile_sql(
            metric_id="a_count",
            request=QueryRequest(
                from_date="2026-01-01T00:00:00Z",
                to_date="2026-01-31T23:59:59Z",
                breakdown_dimension_ids=["d.segment"],
            ),
        )


def test_strict_relationships_blocks_fanout_risk(tmp_path):
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    (model_dir / "orders.yml").write_text(
        """
module:
  identifier: "orders"
  schema: "analytics"
  table: "orders"
  dimensions:
    - column: "id"
      type: "categorical"
  relationships:
    - to_module: "order_lines"
      from_column: "id"
      to_column: "order_id"
      relationship_type: "one-to-many"
  metrics:
    - identifier: "orders_count"
      name: "Orders count"
      calculation: "count"
      time: "orders.created_at"
      dimensions:
        - "order_lines.sku"
""".strip(),
        encoding="utf-8",
    )
    (model_dir / "order_lines.yml").write_text(
        """
module:
  identifier: "order_lines"
  schema: "analytics"
  table: "order_lines"
  dimensions:
    - column: "order_id"
      type: "categorical"
    - column: "sku"
      type: "categorical"
""".strip(),
        encoding="utf-8",
    )

    relaxed = SemanticLayer.from_path(model_dir)
    compiled = relaxed.compile(
        metric_id="orders_count",
        request=QueryRequest(
            from_date="2026-01-01T00:00:00Z",
            to_date="2026-01-31T23:59:59Z",
            breakdown_dimension_ids=["order_lines.sku"],
        ),
    )
    assert compiled.metadata["relationship_warning_count"] > 0

    strict = SemanticLayer.from_path(model_dir, strict_relationships=True)
    with pytest.raises(CompilationError, match="fanout risk"):
        strict.compile_sql(
            metric_id="orders_count",
            request=QueryRequest(
                from_date="2026-01-01T00:00:00Z",
                to_date="2026-01-31T23:59:59Z",
                breakdown_dimension_ids=["order_lines.sku"],
            ),
        )
