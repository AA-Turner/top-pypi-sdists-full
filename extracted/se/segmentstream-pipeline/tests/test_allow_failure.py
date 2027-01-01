"""s.AllowFailure: the reader declares, per dependency, that it runs after that upstream failed."""

from typing import Annotated

import ibis
import ibis.expr.types as ir
import pytest

import segmentstream as s
from segmentstream.authoring._native_inspection import describe_definitions
from segmentstream.engine.project import PROJECT_ATTRIBUTE

U = s.Partitioning.Unpartitioned
DAILY = s.Partitioning.Daily(column="day", start_date="2026-01-01")
ENGINE = s.Engine.SegmentStream


def source(key, partitioning=U, **kwargs):
    @s.ingestion(tier=s.Tier.Bronze, key=key, partitioning=partitioning, **kwargs)
    def extract() -> ir.Table:
        raise AssertionError("Definition loading must not execute provider code")

    return extract


ADS = source("ads")
ORDERS = source("orders")


def issues(error):
    return [(issue.code, issue.asset_key, issue.parameter) for issue in error.value.issues]


def manifest_asset(definitions, key):
    (item,) = (a for a in describe_definitions(definitions)["assets"] if a["key"] == key)
    return item


def project_asset(definitions, key):
    return getattr(definitions, PROJECT_ATTRIBUTE).assets[key]


# ---- the two spellings ---------------------------------------------------------------------


def test_the_short_form_is_annotated_and_the_argument_stays_a_table():
    assert s.AllowFailure[ir.Table] == Annotated[ir.Table, s.AllowFailure]

    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"n": "int64"})
    def report(orders: ir.Table, ads: s.AllowFailure[ir.Table]) -> ir.Table:
        return ads.select(n=ads.n)

    assert report.signature.inputs == ("orders", "ads")
    assert report.signature.allow_failure == frozenset({"ads"})
    # Inside the function the argument is the plain table it always was.
    assert report.signature.signature.parameters["ads"].annotation is ir.Table
    table = ibis.table({"n": "int64"}, name="ads")
    assert report.function(orders=table, ads=table).schema() == table.schema()


@pytest.mark.parametrize(
    "annotation", [s.AllowFailure[ir.Table], Annotated[ir.Table, s.AllowFailure]]
)
def test_both_spellings_reach_the_manifest_and_the_engine(annotation):
    def report(orders: ir.Table, ads) -> ir.Table:
        return orders

    report.__annotations__["ads"] = annotation
    declared = s.model(tier=s.Tier.Gold, partitioning=U, schema={"n": "int64"})(report)
    definitions = s.definitions(assets=[ADS, ORDERS, declared], engine=ENGINE)
    item = manifest_asset(definitions, "gold/report")
    assert item["dependencies"] == ["bronze/ads", "bronze/orders"]
    assert item["allowFailureDependencies"] == ["bronze/ads"]
    assert "allowFailureDependencies" not in manifest_asset(definitions, "bronze/ads")
    asset = project_asset(definitions, "gold/report")
    assert asset.allow_failure == frozenset({"bronze/ads"})
    assert asset.order_only == frozenset()
    graph = getattr(definitions, PROJECT_ATTRIBUTE).graph()
    assert graph.assets["gold/report"].allow_failure == frozenset({"bronze/ads"})
    assert graph.assets["gold/report"].order_only == frozenset()


def test_inputs_still_name_the_table_and_all_partitions_composes():
    daily_ads = source("ad_costs", DAILY)

    @s.model(
        tier=s.Tier.Gold,
        partitioning=U,
        schema={"n": "int64"},
        inputs={"spend": s.AllPartitions("bronze/ad_costs"), "orders": ORDERS},
    )
    def report(orders: ir.Table, spend: s.AllowFailure[ir.Table]) -> ir.Table:
        return orders

    definitions = s.definitions(assets=[daily_ads, ORDERS, report], engine=ENGINE)
    asset = project_asset(definitions, "gold/report")
    assert asset.inputs == {"orders": "bronze/orders", "spend": "bronze/ad_costs"}
    assert asset.all_partition_deps == frozenset({"bronze/ad_costs"})
    assert asset.allow_failure == frozenset({"bronze/ad_costs"})
    described = s.describe(definitions)
    (item,) = (a for a in described["assets"] if a["key"] == "gold/report")
    assert item["allowFailureDependencies"] == ["bronze/ad_costs"]
    assert item["inputs"]["spend"]["partitionMapping"] == {"type": "all"}


@pytest.mark.parametrize("reference", ["bronze/ads", ADS])
def test_an_order_only_dependency_wraps_its_key_in_deps(reference):
    orders = source("orders", deps=(s.AllowFailure(reference),))
    definitions = s.definitions(assets=[ADS, orders], engine=ENGINE)
    assert manifest_asset(definitions, "bronze/orders")["allowFailureDependencies"] == [
        "bronze/ads"
    ]
    asset = project_asset(definitions, "bronze/orders")
    assert asset.allow_failure == asset.order_only == frozenset({"bronze/ads"})


def test_a_destination_reads_with_allow_failure_too():
    @s.destination(connection="google_sheets", partitioning=U)
    def sheet(ads: s.AllowFailure[ir.Table]) -> s.Delivery:
        raise AssertionError("Definition loading must not send rows")

    definitions = s.definitions(assets=[ADS, sheet], engine=ENGINE)
    assert manifest_asset(definitions, "destinations/sheet")["allowFailureDependencies"] == [
        "bronze/ads"
    ]


def test_without_allow_failure_nothing_changes():
    definitions = s.definitions(assets=[ADS, source("orders", deps=["bronze/ads"])], engine=ENGINE)
    assert "allowFailureDependencies" not in manifest_asset(definitions, "bronze/orders")
    asset = project_asset(definitions, "bronze/orders")
    assert asset.allow_failure == frozenset()
    assert asset.order_only == frozenset({"bronze/ads"})


# ---- refusals ------------------------------------------------------------------------------


def test_dagster_refuses_allow_failure():
    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"n": "int64"})
    def report(ads: s.AllowFailure[ir.Table]) -> ir.Table:
        return ads

    orders = source("orders", deps=(s.AllowFailure("bronze/ads"),))
    with pytest.raises(s.AuthoringError) as error:
        s.definitions(assets=[ADS, orders, report], engine=s.Engine.Dagster)
    assert issues(error) == [
        ("invalid_option", "bronze/orders", "engine"),
        ("invalid_option", "gold/report", "engine"),
    ]
    assert "removes engine=s.Engine.Dagster" in str(error.value)
    assert "docs/pipeline-engine-migration.md" in str(error.value)
    # The default engine is the SegmentStream engine, which honours it.
    definitions = s.definitions(assets=[ADS, orders, report])
    assert manifest_asset(definitions, "gold/report")["allowFailureDependencies"] == ["bronze/ads"]


@pytest.mark.parametrize(
    "inputs",
    [
        {"ads": s.AllowFailure("bronze/ads")},
        {"ads": s.AllPartitions(s.AllowFailure("bronze/ads"))},
    ],
)
def test_inputs_only_name_tables(inputs):
    with pytest.raises(s.AuthoringError) as error:

        @s.model(tier=s.Tier.Gold, partitioning=U, schema={"n": "int64"}, inputs=inputs)
        def report(ads: ir.Table) -> ir.Table:
            return ads

    assert issues(error) == [("invalid_option", "gold/report", "inputs")]
    assert "ads: s.AllowFailure[ir.Table]" in str(error.value)


@pytest.mark.parametrize(
    "dependency",
    [s.AllowFailure(s.AllPartitions("bronze/ads")), s.AllowFailure(s.AllowFailure("bronze/ads"))],
)
def test_deps_wrap_one_asset(dependency):
    with pytest.raises(s.AuthoringError) as error:
        source("orders", deps=(dependency,))
    assert issues(error) == [("invalid_option", "bronze/orders", "deps")]


def test_annotations_that_do_not_mark_a_table_argument_are_refused():
    def bare(ads: s.AllowFailure) -> ir.Table:  # type: ignore[type-arg]
        return ads

    def instance(ads: Annotated[ir.Table, s.AllowFailure("bronze/ads")]) -> ir.Table:
        return ads

    def result(ads: ir.Table) -> s.AllowFailure[ir.Table]:
        return ads

    for function, message in (
        (bare, "needs the argument's type"),
        (instance, "wraps an order-only dependency in deps="),
        (result, "not its result"),
    ):
        with pytest.raises(s.AuthoringError, match=message):
            s.model(tier=s.Tier.Gold, partitioning=U, schema={"n": "int64"})(function)


class Settings(s.Config):
    days: int = 1


def test_injected_parameters_cannot_allow_failure():
    def with_context(context: s.AllowFailure[s.Context], ads: ir.Table) -> ir.Table:
        return ads

    def with_config(config: s.AllowFailure[Settings], ads: ir.Table) -> ir.Table:
        return ads

    def with_warehouse(warehouse: s.AllowFailure[s.WarehouseResource], ads: ir.Table) -> ir.Table:
        return ads

    for function in (with_context, with_config, with_warehouse):
        with pytest.raises(s.AuthoringError, match="is injected, not read from a table"):
            s.model(tier=s.Tier.Gold, partitioning=U, schema={"n": "int64"})(function)


def test_checks_cannot_allow_failure():
    with pytest.raises(s.AuthoringError, match="does not apply to checks"):

        @s.asset_check(asset=ADS)
        def annotated(ads: s.AllowFailure[ir.Table]) -> s.CheckResult:
            raise AssertionError

    with pytest.raises(s.AuthoringError, match="does not apply to checks"):

        @s.asset_check(asset=ADS, inputs={"table": s.AllowFailure("bronze/ads")})
        def named(table: ir.Table) -> s.CheckResult:
            raise AssertionError


def test_an_asset_this_pipeline_does_not_build_cannot_fail():
    external = s.external_table(tier=s.Tier.Bronze, key="ads", partitioning=U)

    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"n": "int64"})
    def report(ads: s.AllowFailure[ir.Table]) -> ir.Table:
        return ads

    orders = source("orders", deps=(s.AllowFailure(external),))
    with pytest.raises(s.AuthoringError) as error:
        s.definitions(assets=[external, orders, report], engine=ENGINE)
    assert issues(error) == [
        ("invalid_option", "bronze/orders", None),
        ("invalid_option", "gold/report", None),
    ]
    assert "not built by this pipeline" in str(error.value)


def test_every_name_for_one_upstream_must_agree():
    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"n": "int64"}, inputs={"also": "bronze/ads"})
    def two_arguments(ads: s.AllowFailure[ir.Table], also: ir.Table) -> ir.Table:
        return ads

    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"n": "int64"}, deps=["bronze/ads"])
    def argument_and_deps(ads: s.AllowFailure[ir.Table]) -> ir.Table:
        return ads

    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"n": "int64"}, deps=[s.AllowFailure(ADS)])
    def deps_and_argument(ads: ir.Table) -> ir.Table:
        return ads

    for declared in (two_arguments, argument_and_deps, deps_and_argument):
        with pytest.raises(s.AuthoringError, match="both with and without s.AllowFailure"):
            s.definitions(assets=[ADS, declared], engine=ENGINE)


def test_an_unregistered_dependency_is_reported_as_any_other():
    orders = source("orders", deps=(s.AllowFailure("bronze/missing"),))
    with pytest.raises(s.AuthoringError) as error:
        s.definitions(assets=[orders], engine=ENGINE)
    assert issues(error) == [("missing_input", "bronze/orders", "deps")]
