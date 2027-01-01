from pathlib import Path

from engel_semantic_layer.models import (
    CohortDefinition,
    CrossModuleMetric,
    Filter,
    Metric,
    MetricQueryDefaults,
    MetricRelationships,
    Slice,
)


def test_metric_preserves_legacy_positional_arguments():
    relationships = MetricRelationships()
    filters = [Filter("state", "is", "confirmed")]
    slices = [Slice("confirmed", filters[0])]
    query_defaults = MetricQueryDefaults(time_grain="monthly")
    cohort = CohortDefinition("listings.created_at")

    metric = Metric(
        "booking_value",
        "Booking value",
        "sum",
        "bookings.created_at",
        "Total booking value",
        "booking_value_target",
        {"synonyms": ["GBV"]},
        relationships,
        "revenue",
        ["country"],
        ["owner@example.com"],
        True,
        False,
        ["daily", "monthly"],
        "sum",
        filters,
        slices,
        "bookings.amount",
        "bookings.revenue",
        "bookings.count",
        "currency",
        "bookings.id",
        "SUM(amount)",
        "SUM(revenue)",
        "COUNT(*)",
        "base_booking_value",
        query_defaults,
        cohort,
    )

    assert metric == Metric(
        identifier="booking_value",
        name="Booking value",
        calculation="sum",
        time="bookings.created_at",
        description="Total booking value",
        target_name="booking_value_target",
        ai_context={"synonyms": ["GBV"]},
        relationships=relationships,
        category="revenue",
        dimensions=["country"],
        owner_emails=["owner@example.com"],
        is_private=True,
        is_unlisted=False,
        time_grains=["daily", "monthly"],
        time_resampling="sum",
        filters=filters,
        slices=slices,
        value="bookings.amount",
        numerator="bookings.revenue",
        denominator="bookings.count",
        format="currency",
        distinct_on="bookings.id",
        sql_expression="SUM(amount)",
        numerator_sql="SUM(revenue)",
        denominator_sql="COUNT(*)",
        base_metric="base_booking_value",
        query_defaults=query_defaults,
        cohort=cohort,
    )
    assert metric.down_is_good is False


def test_cross_module_metric_preserves_legacy_positional_arguments():
    relationships = MetricRelationships()
    source_file = Path("model/ratios.yml")

    metric = CrossModuleMetric(
        "conversion",
        "Conversion rate",
        "derived-ratio",
        "bookings",
        "sessions",
        "time",
        "left",
        "Bookings per session",
        "percentage",
        "conversion_target",
        relationships,
        source_file,
    )

    assert metric == CrossModuleMetric(
        identifier="conversion",
        name="Conversion rate",
        calculation="derived-ratio",
        numerator_metric="bookings",
        denominator_metric="sessions",
        join_on="time",
        join_type="left",
        description="Bookings per session",
        format="percentage",
        target_name="conversion_target",
        relationships=relationships,
        source_file=source_file,
    )
    assert metric.down_is_good is False
