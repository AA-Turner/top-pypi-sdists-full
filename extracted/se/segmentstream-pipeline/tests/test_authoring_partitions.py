"""Daily input mappings preserve dates while allowing different historical coverage."""

from datetime import UTC, datetime

import dagster as dg
import ibis.expr.types as ir
import pytest

import segmentstream as s

NOW = datetime(2026, 9, 28, tzinfo=UTC)


def daily(start="2026-01-01", end=None, timezone="UTC", column="day"):
    return s.Partitioning.Daily(column=column, start_date=start, end_date=end, timezone=timezone)


def declarations(upstream, downstream, *, ordering=False, external=False):
    if external:
        orders = s.external_table(tier=s.Tier.Bronze, key="orders", partitioning=upstream)
    else:

        @s.ingestion(tier=s.Tier.Bronze, partitioning=upstream)
        def orders() -> ir.Table:
            raise AssertionError("Validation must not execute assets")

    schema = {downstream.column: "date", "amount": "int64"}
    if ordering:

        @s.model(tier=s.Tier.Silver, partitioning=downstream, schema=schema, deps=[orders])
        def report() -> ir.Table:
            raise AssertionError("Validation must not execute assets")

    else:

        @s.model(tier=s.Tier.Silver, partitioning=downstream, schema=schema)
        def report(orders: ir.Table) -> ir.Table:
            return orders

    return orders, report


@pytest.mark.parametrize("ordering", [False, True])
@pytest.mark.parametrize(
    ("upstream", "downstream", "error"),
    [
        (daily(), daily(), None),
        (daily("2020-10-14"), daily("2025-03-04"), None),
        (daily("2020-10-14"), daily("2025-03-04", "2026-09-01"), None),
        (daily("2020-10-14", "2026-09-01"), daily("2025-03-04", "2026-09-01"), None),
        (daily("2020-10-14", "2026-10-01"), daily("2025-03-04", "2026-09-01"), None),
        (daily("2026-01-02"), daily(), "starts on 2026-01-02"),
        (daily(end="2026-09-01"), daily(), "ends on 2026-09-01"),
        (daily(end="2026-09-01"), daily(end="2026-09-02"), "ends on 2026-09-01"),
        (daily(timezone="Europe/London"), daily(), "same timezone"),
    ],
)
def test_daily_dependency_coverage(upstream, downstream, error, ordering):
    orders, report = declarations(upstream, downstream, ordering=ordering)
    if error is not None:
        with pytest.raises(s.AuthoringError, match=error) as failure:
            s.definitions(assets=[orders, report])
        issue = failure.value.issues[0]
        assert issue.code == "incompatible_partitioning"
        assert issue.asset_key == "silver/report"
        assert issue.parameter == "partitioning"
        assert "bronze/orders" in issue.message
        return

    defs = s.definitions(assets=[orders, report], jobs=[s.job("report", assets=[report])])
    native = defs.resolve_assets_def(report.key)
    mapping = native.get_partition_mapping(orders.key)
    assert isinstance(mapping, dg.TimeWindowPartitionMapping)
    assert (mapping.start_offset, mapping.end_offset) == (0, 0)
    assert mapping.allow_nonexistent_upstream_partitions is False
    if not ordering:
        described = next(
            asset for asset in s.describe(defs)["assets"] if asset["key"] == "silver/report"
        )
        assert described["inputs"]["orders"] == {
            "assetKey": "bronze/orders",
            "resolution": "inferred",
            "partitionMapping": {"type": "sameDay"},
        }


@pytest.mark.parametrize("external", [False, True])
@pytest.mark.parametrize("timezone", ["UTC", "Europe/London", "America/New_York"])
@pytest.mark.parametrize(
    "days",
    [
        ["2026-03-29"],
        ["2026-03-28", "2026-03-29", "2026-03-30"],
        ["2026-03-08", "2026-03-30"],
    ],
)
def test_mapping_preserves_selected_dates_including_gaps_and_dst(external, timezone, days):
    upstream = daily("2020-10-14", timezone=timezone, column="event_day")
    downstream = daily("2025-03-04", timezone=timezone, column="report_day")
    orders, report = declarations(upstream, downstream, external=external)
    defs = s.definitions(assets=[orders, report], engine=s.Engine.Dagster)
    native = defs.resolve_assets_def(report.key)
    graph = defs.resolve_asset_graph()
    source_calendar = graph.get(orders.key).partitions_def
    calendar = native.partitions_def
    mapping = native.get_partition_mapping(orders.key)
    selected = calendar.empty_subset().with_partition_keys(days)
    result = mapping.get_upstream_mapped_partitions_result_for_partitions(
        selected, calendar, source_calendar, current_time=NOW
    )
    assert set(result.partitions_subset.get_partition_keys()) == set(days)
    assert not result.required_but_nonexistent_subset.get_partition_keys()


@pytest.mark.parametrize(
    "options",
    [
        {"timezone": "Europe/London"},
        {"hour_offset": 1},
        {"fmt": "%Y%m%d"},
        {"end_offset": 1},
        {"exclusions": ["0 0 * * 0"]},
    ],
)
def test_native_upstreams_must_use_the_same_day_grid(options):
    orders = dg.AssetSpec(
        key=["bronze", "orders"],
        partitions_def=dg.DailyPartitionsDefinition(start_date=datetime(2020, 1, 1), **options),
        metadata=s.warehouse_asset_metadata(partition_by_date="day"),
    )
    _, report = declarations(daily(), daily())
    with pytest.raises(s.AuthoringError, match="same timezone") as failure:
        s.definitions(assets=[orders, report], engine=s.Engine.Dagster)
    assert failure.value.issues[0].code == "incompatible_partitioning"


def test_missing_upstream_dates_are_reported_by_compiled_mapping():
    orders, report = declarations(daily("2020-01-01"), daily("2025-01-01"))
    defs = s.definitions(assets=[orders, report], engine=s.Engine.Dagster)
    native = defs.resolve_assets_def(report.key)
    calendar = native.partitions_def
    # Even if a caller bypasses graph validation, the compiled mapping must not
    # silently accept a requested date outside the actual upstream coverage.
    shortened = dg.DailyPartitionsDefinition(start_date="2026-01-02")
    result = native.get_partition_mapping(
        orders.key
    ).get_upstream_mapped_partitions_result_for_partitions(
        calendar.empty_subset().with_partition_keys(["2026-01-01"]),
        calendar,
        shortened,
        current_time=NOW,
    )
    assert list(result.required_but_nonexistent_subset.get_partition_keys()) == ["2026-01-01"]


@pytest.mark.parametrize("include_upstream", [False, True])
def test_jobs_reject_multiple_selected_calendars_with_sdk_diagnostic(include_upstream):
    orders, report = declarations(daily("2020-01-01"), daily("2025-01-01"))
    selected = [report] if include_upstream else [orders, report]
    with pytest.raises(s.AuthoringError, match="Select one calendar per job") as failure:
        s.definitions(
            assets=[orders, report],
            jobs=[s.job("combined", assets=selected, include_upstream=include_upstream)],
        )
    issue = failure.value.issues[0]
    assert issue.code == "incompatible_job_partitioning"
    assert issue.parameter == "jobs.combined.assets"
    assert issue.candidates == ("bronze/orders", "silver/report")


def test_job_can_leave_other_calendar_unselected_or_external():
    for external in (False, True):
        orders, report = declarations(daily("2020-01-01"), daily("2025-01-01"), external=external)
        defs = s.definitions(
            assets=[orders, report],
            jobs=[s.job("report", assets=[report], include_upstream=external)],
        )
        job = defs.resolve_job_def("report")
        assert job.asset_layer.executable_asset_keys == {report.key}
        assert job.partitions_def.start.date().isoformat() == "2025-01-01"


def test_matching_job_calendars_ignore_columns_and_batch_sizes():
    upstream = s.Partitioning.Daily(
        column="event_day", start_date="2026-01-01", backfill_policy=s.SingleRunBackfillPolicy()
    )
    downstream = s.Partitioning.Daily(
        column="report_day", start_date="2026-01-01", backfill_policy=s.BatchBackfillPolicy(7)
    )
    orders, report = declarations(upstream, downstream)
    defs = s.definitions(
        assets=[orders, report], jobs=[s.job("combined", assets=[report], include_upstream=True)]
    )
    assert defs.resolve_job_def("combined").asset_layer.executable_asset_keys == {
        orders.key,
        report.key,
    }


@pytest.mark.parametrize("partitioned_consumer", [False, True])
def test_explicit_all_partitions_input_reads_retained_history(partitioned_consumer):
    events = s.external_table(tier=s.Tier.Silver, key="events", partitioning=daily())

    @s.model(
        tier=s.Tier.Silver,
        partitioning=daily("2025-01-01") if partitioned_consumer else s.Partitioning.Unpartitioned,
        inputs={"history": s.AllPartitions(events)},
        schema={"day": "date", "count": "int64"},
    )
    def identities(history: ir.Table) -> ir.Table:
        return history

    defs = s.definitions(
        assets=[events, identities], jobs=[s.job("identities", assets=[identities])]
    )
    s.validate(defs)
    compiled = defs.resolve_assets_def(identities.key)
    assert isinstance(compiled.get_partition_mapping(events.key), dg.AllPartitionMapping)
    input_def = compiled.node_def.input_def_named("history")
    assert input_def.metadata["segmentstream/input_scope"] == "all"
    described = next(row for row in s.describe(defs)["assets"] if row["key"] == "silver/identities")
    assert described["inputs"]["history"]["partitionMapping"] == {"type": "all"}


def test_one_upstream_cannot_have_conflicting_input_scopes():
    events = s.external_table(tier=s.Tier.Silver, key="events", partitioning=daily())

    @s.model(
        tier=s.Tier.Silver,
        partitioning=daily(),
        schema={"day": "date"},
        inputs={"history": s.AllPartitions(events), "today": events},
    )
    def identities(history: ir.Table, today: ir.Table) -> ir.Table:
        return history

    with pytest.raises(s.AuthoringError, match="both all-partition and same-day"):
        s.definitions(assets=[events, identities])
