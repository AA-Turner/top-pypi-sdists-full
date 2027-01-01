"""The engine graph: reading the manifest fixture and validating hand-built graphs."""

import json
from datetime import date
from pathlib import Path

import pytest

from segmentstream.engine.core import (
    Asset,
    Backfill,
    Check,
    DailyCalendar,
    Graph,
    GraphError,
    Job,
    RetryPolicy,
    graph_from_manifest,
)

FIXTURE = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "pipeline-manifest.json"
LONDON = DailyCalendar(date(2026, 1, 1), timezone="Europe/London")


def test_reads_the_manifest_fixture():
    manifest = json.loads(FIXTURE.read_text())
    graph = graph_from_manifest(manifest, retry_policies={"silver/costs": RetryPolicy(0)})
    assert sorted(graph.assets) == ["bronze/ad_costs", "destinations/costs_sheet", "silver/costs"]
    costs = graph.assets["silver/costs"]
    assert costs.kind == "model"
    assert costs.deps == ("bronze/ad_costs",)
    assert costs.calendar == LONDON
    assert costs.backfill == Backfill(1)
    assert costs.retry == RetryPolicy(0)
    assert graph.assets["bronze/ad_costs"].retry == RetryPolicy()
    assert graph.assets["bronze/ad_costs"].pool == "ads_api"
    # The manifest names the dependencies whose failure an asset allows, not which it reads.
    sheet = graph.assets["destinations/costs_sheet"]
    assert (sheet.allow_failure, sheet.order_only) == (frozenset({"silver/costs"}), frozenset())
    assert costs.allow_failure == frozenset()
    assert graph.checks == (Check("silver/costs", "non_negative"),)
    assert graph.jobs["daily_costs"] == Job("daily_costs", ("bronze/ad_costs", "silver/costs"))
    assert graph.pool_limits == {"ads_api": 2}
    assert graph.upstream({"destinations/costs_sheet"}) == {
        "bronze/ad_costs",
        "silver/costs",
        "destinations/costs_sheet",
    }


def test_an_earlier_manifest_version_allows_no_failure():
    manifest = {**json.loads(FIXTURE.read_text()), "version": 14}
    graph = graph_from_manifest(manifest)
    assert graph.assets["destinations/costs_sheet"].allow_failure == frozenset()


def test_another_engine_cannot_allow_a_failure():
    manifest = {**json.loads(FIXTURE.read_text()), "engine": "dagster"}
    with pytest.raises(GraphError) as refused:
        graph_from_manifest(manifest)
    assert refused.value.code == "invalid_manifest"
    assert refused.value.asset == "destinations/costs_sheet"


def test_external_tables_are_not_executable():
    graph = Graph(
        {
            "bronze/orders": Asset("bronze/orders", "external_table"),
            "silver/orders": Asset("silver/orders", "model", ("bronze/orders",)),
        }
    )
    graph.validate()
    assert not graph.assets["bronze/orders"].executable
    assert graph.upstream({"silver/orders"}) == {"silver/orders"}


@pytest.mark.parametrize(
    ("assets", "code"),
    [
        ({"a": Asset("a", "model", ("b",))}, "unknown_dependency"),
        ({"a": Asset("a", "model", ("a",))}, "dependency_cycle"),
        (
            {"a": Asset("a", "model", ("b",)), "b": Asset("b", "model", ("a",))},
            "dependency_cycle",
        ),
        ({"a": Asset("a", "model", (), frozenset({"b"}))}, "unknown_dependency"),
        ({"a b": Asset("a b", "model")}, "invalid_key"),
        ({"a": Asset("b", "model")}, "invalid_key"),
        ({"a": Asset("a", "model", pool="Ads API")}, "invalid_pool"),
        (
            {
                "bronze/x": Asset("bronze/x", "ingestion", calendar=LONDON),
                "gold/x": Asset("gold/x", "model", ("bronze/x",)),
            },
            "all_partitions_required",
        ),
        (
            {
                "bronze/x": Asset("bronze/x", "ingestion", calendar=LONDON),
                "gold/x": Asset(
                    "gold/x", "model", ("bronze/x",), calendar=DailyCalendar(date(2026, 1, 1))
                ),
            },
            "incompatible_partitioning",
        ),
        (
            {
                "bronze/x": Asset("bronze/x", "ingestion", calendar=LONDON),
                "gold/x": Asset(
                    "gold/x",
                    "model",
                    ("bronze/x",),
                    calendar=DailyCalendar(date(2025, 1, 1), timezone="Europe/London"),
                ),
            },
            "incompatible_partitioning",
        ),
    ],
)
def test_validate_rejects(assets, code):
    with pytest.raises(GraphError) as error:
        Graph(assets).validate()
    assert error.value.code == code


def test_validate_accepts_all_partition_and_unpartitioned_inputs():
    Graph(
        {
            "bronze/x": Asset("bronze/x", "ingestion", calendar=LONDON),
            "bronze/dim": Asset("bronze/dim", "ingestion"),
            "gold/x": Asset("gold/x", "model", ("bronze/x", "bronze/dim"), frozenset({"bronze/x"})),
            "gold/y": Asset(
                "gold/y",
                "model",
                ("bronze/x", "bronze/dim"),
                calendar=DailyCalendar(date(2026, 2, 1), timezone="Europe/London"),
            ),
        }
    ).validate()


@pytest.mark.parametrize(
    ("checks", "jobs", "limits", "code"),
    [
        ((Check("nope", "c"),), {}, {}, "unknown_asset"),
        ((Check("a", "not valid"),), {}, {}, "invalid_check"),
        ((Check("a", "c"), Check("a", "c")), {}, {}, "duplicate_check"),
        ((), {"j": Job("j", ())}, {}, "invalid_job"),
        ((), {"j": Job("j", ("nope",))}, {}, "invalid_job"),
        ((), {"j": Job("k", ("a",))}, {}, "invalid_job"),
        ((), {}, {"p": 0}, "invalid_pool_limit"),
    ],
)
def test_validate_checks_jobs_and_pools(checks, jobs, limits, code):
    with pytest.raises(GraphError) as error:
        Graph({"a": Asset("a", "model")}, checks, jobs, limits).validate()
    assert error.value.code == code


@pytest.mark.parametrize(
    "manifest",
    [
        {},
        {"version": 11, "assets": []},
        {"version": 14, "assets": {}},
        {"version": 14, "assets": [1]},
        {"version": 14, "assets": [{"key": "a", "kind": "model"}]},
        {
            "version": 14,
            "assets": [{"key": "a", "kind": "model", "partitioning": {"type": "weekly"}}],
        },
        {
            "version": 14,
            "assets": [{"key": "a", "kind": "model", "partitioning": {"type": "daily"}}],
        },
        {
            "version": 14,
            "assets": [
                {
                    "key": "a",
                    "kind": "model",
                    "partitioning": {"type": "unpartitioned"},
                    "backfillPolicy": {"type": "multiRun", "maxPartitionsPerRun": "7"},
                }
            ],
        },
        {
            "version": 14,
            "assets": [{"key": "a", "kind": "model", "partitioning": {"type": "unpartitioned"}}]
            * 2,
        },
        {"version": 14, "assets": [], "assetChecks": [{"assetKey": "a"}]},
        {"version": 14, "assets": [], "jobs": [{"name": "j", "assetKeys": "a"}]},
        {"version": 14, "assets": [], "poolLimits": []},
    ],
)
def test_malformed_manifests_are_graph_errors(manifest):
    with pytest.raises(GraphError):
        graph_from_manifest(manifest)


def test_backfill_roundtrip():
    assert Backfill.from_dict({"type": "singleRun"}) == Backfill(None)
    assert Backfill.from_dict(Backfill(7).to_dict()) == Backfill(7)
    assert Backfill(None).to_dict() == {"type": "singleRun"}
    with pytest.raises(ValueError):
        Backfill(0)
