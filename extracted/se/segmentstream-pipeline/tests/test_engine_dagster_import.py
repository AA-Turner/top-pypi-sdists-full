"""Folding Dagster's materializations into the ledger at start-up.

@legacy pipeline-engine.dagster-materialization-import
"""

from datetime import UTC, date, datetime, timedelta

import pytest
from engine_fakes import Children

from segmentstream.engine import orchestration
from segmentstream.engine import runtime as engine_runtime
from segmentstream.engine.core import Asset, DailyCalendar, Graph, Job, PlanError
from segmentstream.engine.ledger import MaterializationRecord, MemoryLedger
from segmentstream.engine.runner import StepOutcome, StepRequest
from segmentstream.engine.runtime import Runtime
from segmentstream.engine.service import create_app
from segmentstream.warehouse._configuration import WAREHOUSE_NAMESPACE_PREFIX_ENV

NOW = datetime(2026, 1, 10, 9, 0, tzinfo=UTC)
DAGSTER_AT = datetime(2026, 1, 5, 3, 0, tzinfo=UTC)


@pytest.fixture
def anyio_backend():
    return "asyncio"


def row(asset: str, key: str = "", at: datetime = DAGSTER_AT, run: str = "dagster-run"):
    return MaterializationRecord(asset, key, run, asset, at)


def engine_built(ledger: MemoryLedger, asset: str, key: str, at: datetime) -> None:
    """A materialization the engine recorded, as its runs' appends leave one."""
    ledger._materialized[(asset, key)] = MaterializationRecord(asset, key, "engine-run", asset, at)


async def materialized(ledger: MemoryLedger, asset: str, *keys: str) -> dict[str, datetime]:
    return {
        record.partition_key: record.recorded_at
        for record in await ledger.asset_materializations(asset, keys)
    }


@pytest.mark.anyio
async def test_without_an_import_the_fold_is_a_no_op():
    ledger = MemoryLedger()
    await ledger.migrate()
    assert ledger.folded_imports == {}
    assert (await ledger.materializations(["silver/costs"])).has_table("silver/costs") is False


@pytest.mark.anyio
async def test_an_import_is_folded_once_and_a_cold_start_folds_nothing_more():
    ledger = MemoryLedger()
    ledger.stage_dagster_import("snapshot-1", [row("silver/costs"), row("bronze/a", "2026-01-01")])
    await ledger.migrate()
    assert ledger.folded_imports == {"snapshot-1": 2}
    index = await ledger.materializations(["silver/costs", "bronze/a"])
    assert index.has_table("silver/costs")
    assert index.has_partition("bronze/a", "2026-01-01")

    # A row the snapshot would win again, were it folded again: later starts leave it alone and
    # read nothing of the snapshot's rows.
    read = ledger.imported_rows_read
    engine_built(ledger, "bronze/a", "2026-01-01", DAGSTER_AT - timedelta(days=1))
    await ledger.migrate()
    await ledger.migrate()
    assert ledger.folded_imports == {"snapshot-1": 2}
    assert ledger.imported_rows_read == read
    assert await materialized(ledger, "bronze/a", "2026-01-01") == {
        "2026-01-01": DAGSTER_AT - timedelta(days=1)
    }


@pytest.mark.anyio
async def test_a_retried_activation_with_new_contents_is_folded():
    """The same deployment's activation writes a new snapshot after Dagster recorded more."""
    ledger = MemoryLedger()
    ledger.stage_dagster_import("snapshot-1", [row("bronze/a", "2026-01-01")], "deployment-1")
    await ledger.migrate()
    ledger.stage_dagster_import(
        "snapshot-2",
        [row("bronze/a", "2026-01-01"), row("bronze/a", "2026-01-02")],
        "deployment-1",
    )
    await ledger.migrate()
    assert ledger.folded_imports == {"snapshot-1": 1, "snapshot-2": 1}
    assert (await ledger.materializations(["bronze/a"])).has_partition("bronze/a", "2026-01-02")


@pytest.mark.anyio
async def test_a_newer_imported_fact_wins_and_a_newer_engine_row_is_kept():
    ledger = MemoryLedger()
    older = DAGSTER_AT - timedelta(days=2)
    newer = DAGSTER_AT + timedelta(days=2)
    engine_built(ledger, "bronze/a", "2026-01-01", older)
    engine_built(ledger, "bronze/a", "2026-01-02", newer)
    ledger.stage_dagster_import(
        "snapshot-1", [row("bronze/a", "2026-01-01"), row("bronze/a", "2026-01-02")]
    )
    await ledger.migrate()
    assert await materialized(ledger, "bronze/a", "2026-01-01", "2026-01-02") == {
        "2026-01-01": DAGSTER_AT,
        "2026-01-02": newer,
    }
    assert ledger.folded_imports == {"snapshot-1": 1}


@pytest.mark.anyio
async def test_a_new_import_is_folded_again_and_only_its_newer_facts_land():
    ledger = MemoryLedger()
    ledger.stage_dagster_import("snapshot-1", [row("silver/costs")])
    await ledger.migrate()
    later = DAGSTER_AT + timedelta(hours=1)
    ledger.stage_dagster_import(
        "snapshot-2", [row("silver/costs", at=later), row("silver/other", at=later)]
    )
    await ledger.migrate()
    assert ledger.folded_imports == {"snapshot-1": 1, "snapshot-2": 2}
    assert await materialized(ledger, "silver/costs", "") == {"": later}


@pytest.mark.anyio
async def test_a_development_session_folds_nothing():
    ledger = MemoryLedger()
    ledger.stage_dagster_import("snapshot-1", [row("silver/costs")])
    await ledger.migrate(adopt_dagster=False)
    assert ledger.folded_imports == {}
    assert not (await ledger.materializations(["silver/costs"])).has_table("silver/costs")


def test_only_a_development_session_skips_the_fold(monkeypatch, tmp_path):
    monkeypatch.setenv(engine_runtime.PIPELINE_DIR_ENV, str(tmp_path))
    monkeypatch.delenv(engine_runtime.DATABASE_URL_ENV, raising=False)
    monkeypatch.setattr(engine_runtime, "load_project", lambda _: _Project())
    monkeypatch.setattr(
        "segmentstream.engine.execution.DefinitionsRunner", lambda project: object()
    )
    monkeypatch.delenv(WAREHOUSE_NAMESPACE_PREFIX_ENV, raising=False)
    assert engine_runtime.from_environment().adopt_dagster is True
    monkeypatch.setenv(WAREHOUSE_NAMESPACE_PREFIX_ENV, "")
    assert engine_runtime.from_environment().adopt_dagster is True
    monkeypatch.setenv(WAREHOUSE_NAMESPACE_PREFIX_ENV, "dev_feat_invoices_")
    assert engine_runtime.from_environment().adopt_dagster is False


class _Project:
    def graph(self) -> Graph:
        return Graph({})


@pytest.mark.anyio
@pytest.mark.parametrize("adopt", [True, False])
async def test_the_service_folds_at_start_up_unless_in_a_development_session(adopt):
    from fastapi.testclient import TestClient

    ledger = MemoryLedger()
    ledger.stage_dagster_import("snapshot-1", [row("silver/costs")])
    rt = Runtime(ledger, _Runner(), Graph({}), migrate=True, adopt_dagster=adopt)
    with TestClient(create_app(rt)):
        pass
    assert ledger.folded_imports == ({"snapshot-1": 1} if adopt else {})


class _Runner:
    async def run(self, request: StepRequest) -> StepOutcome:
        raise AssertionError("no step runs")


def reading_graph() -> Graph:
    calendar = DailyCalendar(date(2026, 1, 1))
    return Graph(
        {
            "bronze/ads": Asset("bronze/ads", "ingestion", calendar=calendar),
            "bronze/rates": Asset("bronze/rates", "ingestion"),
            "silver/costs": Asset(
                "silver/costs", "model", ("bronze/ads", "bronze/rates"), calendar=calendar
            ),
        },
        jobs={"costs": Job("costs", ("silver/costs",))},
    )


class _Clock:
    def __call__(self) -> datetime:
        return NOW


@pytest.mark.anyio
async def test_a_job_refused_on_an_empty_ledger_is_admitted_after_the_fold():
    ledger = MemoryLedger()
    rt = Runtime(ledger, _Runner(), reading_graph(), clock=_Clock(), workflow_status=Children())
    starter = Children().coordinators
    window = {"start": date(2026, 1, 1), "end": date(2026, 1, 3)}

    with pytest.raises(PlanError) as refused:
        await orchestration.start_run(
            rt, starter=starter, job="costs", assets=None, checks=False, **window
        )
    assert refused.value.code == "unselected_upstream"

    # Dagster built the unpartitioned table and each day read, the second one with zero rows:
    # Dagster records a materialization for an empty day as for any other.
    ledger.stage_dagster_import(
        "snapshot-1",
        [
            row("bronze/rates"),
            row("bronze/ads", "2026-01-01"),
            row("bronze/ads", "2026-01-02"),
            row("bronze/ads", "2026-01-03"),
        ],
    )
    await ledger.migrate()
    record = await orchestration.start_run(
        rt, starter=starter, job="costs", assets=None, checks=False, **window
    )
    assert record.job == "costs"


@pytest.mark.anyio
async def test_a_day_dagster_never_built_is_still_refused_after_the_fold():
    ledger = MemoryLedger()
    rt = Runtime(ledger, _Runner(), reading_graph(), clock=_Clock(), workflow_status=Children())
    ledger.stage_dagster_import(
        "snapshot-1",
        [row("bronze/rates"), row("bronze/ads", "2026-01-01"), row("bronze/ads", "2026-01-03")],
    )
    await ledger.migrate()
    with pytest.raises(PlanError) as refused:
        await orchestration.start_run(
            rt,
            starter=Children().coordinators,
            job="costs",
            assets=None,
            checks=False,
            start=date(2026, 1, 1),
            end=date(2026, 1, 3),
        )
    assert refused.value.code == "unselected_upstream"
    assert refused.value.keys == ("2026-01-02",)
