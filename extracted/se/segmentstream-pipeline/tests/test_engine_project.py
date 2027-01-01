"""s.definitions attaches the engine's project; load_project reads it from a workspace."""

from collections.abc import Iterator
from datetime import date
from pathlib import Path

import ibis.expr.types as ir
import pytest

import segmentstream as s
from segmentstream.engine.core import Backfill, DailyCalendar, RetryPolicy
from segmentstream.engine.project import (
    DEFAULT_RETRY,
    PROJECT_ATTRIBUTE,
    Project,
    ProjectError,
    load_project,
)


def declare():
    @s.ingestion(
        tier=s.Tier.Bronze,
        partitioning=s.Partitioning.Daily(column="day", start_date="2026-01-01"),
        schema={"day": "date", "amount": "float64"},
        pool="ads_api",
        retry_policy=s.RetryPolicy(max_retries=1, delay=2),
    )
    def orders(context: s.Context) -> Iterator[s.IngestionRow]:
        raise AssertionError("never executed")

    @s.ingestion(
        tier=s.Tier.Bronze, partitioning=s.Partitioning.Unpartitioned, schema={"id": "int64"}
    )
    def customers() -> Iterator[s.IngestionRow]:
        raise AssertionError("never executed")

    @s.model(
        tier=s.Tier.Gold,
        partitioning=s.Partitioning.Daily(
            column="day", start_date="2026-01-01", backfill_policy=s.SingleRunBackfillPolicy()
        ),
        schema={"day": "date", "total": "float64"},
    )
    def revenue(orders: ir.Table, customers: ir.Table) -> ir.Table:
        raise AssertionError("never executed")

    @s.model(
        tier=s.Tier.Gold,
        partitioning=s.Partitioning.Unpartitioned,
        schema={"total": "float64"},
        inputs={"history": s.AllPartitions(orders)},
    )
    def lifetime(history: ir.Table) -> ir.Table:
        raise AssertionError("never executed")

    @s.asset_check(asset=orders, name="positive")
    def positive(orders: ir.Table) -> s.CheckResult:
        raise AssertionError("never executed")

    return orders, customers, revenue, lifetime, positive


def test_definitions_attach_a_project():
    orders, customers, revenue, lifetime, positive = declare()
    defs = s.definitions(
        assets=[orders, customers, revenue, lifetime],
        checks=[positive],
        jobs=[
            s.job("daily", assets=[revenue], include_upstream=True),
            s.job("all", assets=[lifetime]),
        ],
        pools={"ads_api": 2},
        engine=s.Engine.SegmentStream,
    )
    project = getattr(defs, PROJECT_ATTRIBUTE)
    assert isinstance(project, Project)
    assert project.engine is s.Engine.SegmentStream
    assert sorted(project.assets) == [
        "bronze/customers",
        "bronze/orders",
        "gold/lifetime",
        "gold/revenue",
    ]
    orders_asset = project.assets["bronze/orders"]
    assert orders_asset.kind == "ingestion"
    assert orders_asset.calendar == DailyCalendar(date(2026, 1, 1))
    assert orders_asset.backfill == Backfill(1)
    assert orders_asset.retry == RetryPolicy(1, 2.0, 2.0, False)  # no backoff: constant
    assert orders_asset.pool == "ads_api"
    revenue_asset = project.assets["gold/revenue"]
    assert revenue_asset.deps == ("bronze/customers", "bronze/orders")
    assert revenue_asset.inputs == {"orders": "bronze/orders", "customers": "bronze/customers"}
    assert revenue_asset.backfill == Backfill(None)
    assert revenue_asset.retry == DEFAULT_RETRY
    lifetime_asset = project.assets["gold/lifetime"]
    assert lifetime_asset.all_partition_inputs == frozenset({"history"})
    assert lifetime_asset.all_partition_deps == frozenset({"bronze/orders"})
    assert [(check.asset, check.name) for check in project.checks] == [
        ("bronze/orders", "positive")
    ]
    assert project.jobs == {
        "daily": ("bronze/customers", "bronze/orders", "gold/revenue"),
        "all": ("gold/lifetime",),
    }
    assert project.pool_limits == {"ads_api": 2}
    graph = project.graph()
    assert graph.assets["gold/lifetime"].all_partition_deps == frozenset({"bronze/orders"})
    assert graph.jobs["daily"].assets == ("bronze/customers", "bronze/orders", "gold/revenue")
    assert graph.assets["gold/revenue"].backfill == Backfill(None)
    # Models batch seven days by default; ingestions take one.
    assert graph.assets["bronze/orders"].backfill == Backfill(1)


def test_dagster_projects_carry_the_project_too():
    orders, customers, revenue, lifetime, positive = declare()
    defs = s.definitions(
        assets=[orders, customers, revenue, lifetime],
        checks=[positive],
        pools={"ads_api": 2},
        engine=s.Engine.Dagster,
    )
    assert getattr(defs, PROJECT_ATTRIBUTE).engine is s.Engine.Dagster


def test_a_project_that_declares_no_engine_runs_on_the_segmentstream_engine():
    orders, customers, revenue, lifetime, positive = declare()
    defs = s.definitions(
        assets=[orders, customers, revenue, lifetime], checks=[positive], pools={"ads_api": 2}
    )
    assert getattr(defs, PROJECT_ATTRIBUTE).engine is s.Engine.SegmentStream


def write_project(directory: Path, engine: str | None, module: str) -> None:
    declared = "" if engine is None else f", engine=s.Engine.{engine}"
    (directory / f"{module}.py").write_text(
        "from collections.abc import Iterator\n"
        "import segmentstream as s\n"
        "@s.ingestion(tier=s.Tier.Bronze, partitioning=s.Partitioning.Unpartitioned, "
        "schema={'id': 'int64'})\n"
        "def rows() -> Iterator[s.IngestionRow]:\n"
        "    yield {'id': 1}\n"
        f"defs = s.definitions(assets=[rows]{declared})\n"
    )


def test_load_project_from_a_directory(tmp_path):
    write_project(tmp_path, "SegmentStream", "defs_engine")
    project = load_project(tmp_path, module="defs_engine")
    assert list(project.assets) == ["bronze/rows"]
    assert project.assets["bronze/rows"].declaration.function() is not None


def test_load_project_runs_a_project_that_declares_no_engine(tmp_path):
    write_project(tmp_path, None, "defs_default")
    project = load_project(tmp_path, module="defs_default")
    assert project.engine is s.Engine.SegmentStream
    assert list(project.assets) == ["bronze/rows"]


def test_load_project_refuses_dagster_projects_and_missing_modules(tmp_path):
    write_project(tmp_path, "Dagster", "defs_dagster")
    with pytest.raises(ProjectError, match="engine=s.Engine.Dagster"):
        load_project(tmp_path, module="defs_dagster", attribute="defs")
    with pytest.raises(ProjectError, match="Cannot import"):
        load_project(tmp_path, module="no_such_module")
    (tmp_path / "plain.py").write_text("defs = 42\n")
    with pytest.raises(ProjectError, match="not the result of s.definitions"):
        load_project(tmp_path, module="plain")
