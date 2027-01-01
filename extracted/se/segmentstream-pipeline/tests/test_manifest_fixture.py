"""The SDK owns tests/fixtures/pipeline-manifest.json, the shared manifest contract.

Every manifest consumer (backend-next, control-plane, CLI) parses this fixture in its
tests, so a manifest change that a consumer cannot read fails CI in the same pull
request instead of breaking Lineage and Jobs in production. Regenerate it with:

    SEGMENTSTREAM_UPDATE_FIXTURES=1 npm run test:pipeline-sdk -- tests/test_manifest_fixture.py
"""

import json
import os
from pathlib import Path

import ibis.expr.types as ir

import segmentstream as s
from segmentstream.authoring._native_inspection import describe_definitions

FIXTURE = Path(__file__).resolve().parents[3] / "tests/fixtures/pipeline-manifest.json"
DAILY = s.Partitioning.Daily(
    column="date",
    start_date="2026-01-01",
    timezone="Europe/London",
    backfill_policy=s.PerPartitionBackfillPolicy(),
)


@s.ingestion(
    tier=s.Tier.Bronze,
    key="ad_costs",
    partitioning=DAILY,
    connections=["google_ads"],
    pool="ads_api",
    description="Daily advertising costs.",
)
def ad_costs() -> ir.Table:
    raise AssertionError("Manifest inspection must not execute provider code")


@s.model(
    tier=s.Tier.Silver,
    key="costs",
    partitioning=DAILY,
    schema={"date": "date", "cost": "decimal(38,9)", "currency": "string"},
)
def costs(ad_costs: ir.Table) -> ir.Table:
    return ad_costs


@s.destination(
    connection="google_sheets",
    partitioning=DAILY,
    description="Daily costs to the finance sheet.",
)
def costs_sheet(costs: s.AllowFailure[ir.Table]) -> s.Delivery:
    raise AssertionError("Manifest inspection must not send rows")


@s.asset_check(asset=costs)
def non_negative(costs: ir.Table) -> s.CheckResult:
    raise AssertionError("Manifest inspection must not execute checks")


def manifest() -> dict[str, object]:
    daily_costs = s.job(
        "daily_costs",
        assets=[costs],
        include_upstream=True,
        allow_app_runs=True,
        description="Costs.",
    )
    definitions = s.definitions(
        assets=[ad_costs, costs, costs_sheet],
        checks=[non_negative],
        jobs=[daily_costs],
        schedules=[
            s.schedule(
                "daily_costs_morning",
                job=daily_costs,
                cron="0 6 * * *",
                partitions=s.LatestPartitions(3),
                description="After overnight imports.",
            )
        ],
        pools={"ads_api": 2},
        # The engine, since only it runs an asset after a failed upstream (s.AllowFailure).
        engine=s.Engine.SegmentStream,
    )
    # The SDK release changes on every publish; the fixture pins the contract, not the release.
    return {**describe_definitions(definitions), "segmentstreamVersion": "0.0.0"}


def test_shared_manifest_fixture_matches_the_sdk():
    rendered = json.dumps(manifest(), indent=2, sort_keys=True) + "\n"
    if os.environ.get("SEGMENTSTREAM_UPDATE_FIXTURES") == "1":
        FIXTURE.write_text(rendered)
    assert FIXTURE.read_text() == rendered, (
        "The SDK manifest changed. Regenerate tests/fixtures/pipeline-manifest.json "
        "(see this module's docstring) and make every consumer accept it."
    )
