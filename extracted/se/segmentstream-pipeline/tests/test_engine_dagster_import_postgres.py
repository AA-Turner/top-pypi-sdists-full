"""Folding the platform's snapshot of Dagster's materializations into the Postgres ledger at
start-up.

Runs when SEGMENTSTREAM_ENGINE_TEST_DATABASE_URL is set. The snapshot is written as the platform
writes it (``apps/backend-next/src/applications/adapters/pipeline-engine-database.ts``): a one-row
header and the rows, replaced together under an ACCESS EXCLUSIVE lock.

@legacy pipeline-engine.dagster-materialization-import
"""

import asyncio
import os
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from engine_fakes import Children

from segmentstream.engine import orchestration
from segmentstream.engine.core import Asset, DailyCalendar, Graph, Job, PlanError
from segmentstream.engine.ledger import (
    DAGSTER_IMPORT_HEADER,
    DAGSTER_IMPORT_TABLE,
    FOLDED_IMPORTS_TABLE,
    SCHEMA,
    PostgresLedger,
)
from segmentstream.engine.runtime import Runtime

URL = os.environ.get("SEGMENTSTREAM_ENGINE_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    URL is None, reason="SEGMENTSTREAM_ENGINE_TEST_DATABASE_URL is not set"
)
HEADER = f"{SCHEMA}.{DAGSTER_IMPORT_HEADER}"
ROWS = f"{SCHEMA}.{DAGSTER_IMPORT_TABLE}"
#: The tables as the platform creates them.
IMPORT_TABLES_SQL = (
    f"""CREATE TABLE IF NOT EXISTS {ROWS} (
        asset text NOT NULL,
        partition_key text NOT NULL,
        run_id text NOT NULL,
        step_id text NOT NULL,
        recorded_at timestamptz NOT NULL,
        PRIMARY KEY (asset, partition_key)
    )""",
    f"""CREATE TABLE IF NOT EXISTS {HEADER} (
        snapshot_id text PRIMARY KEY,
        deployment_id text NOT NULL,
        imported_at timestamptz NOT NULL
    )""",
)
DAGSTER_AT = datetime(2026, 1, 5, 3, 0, tzinfo=UTC)

Row = tuple[str, str, datetime]


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def connect():
    import psycopg

    assert URL is not None
    return await psycopg.AsyncConnection.connect(URL, autocommit=True)


async def execute(sql: str, *params: object) -> list[tuple]:
    async with await connect() as connection:
        cursor = await connection.execute(sql, params or None)
        return await cursor.fetchall() if cursor.description else []


async def write_snapshot(connection, deployment_id: str, rows: list[Row]) -> str:
    """The platform's write, inside a transaction the caller opened; returns the snapshot's id."""
    for statement in IMPORT_TABLES_SQL:
        await connection.execute(statement)
    await connection.execute(f"LOCK TABLE {HEADER}, {ROWS} IN ACCESS EXCLUSIVE MODE")
    await connection.execute(f"DELETE FROM {ROWS}")
    await connection.execute(f"DELETE FROM {HEADER}")
    for asset, key, at in rows:
        await connection.execute(
            f"INSERT INTO {ROWS} VALUES (%s, %s, 'dagster-run', 'dagster-step', %s)",
            (asset, key, at),
        )
    snapshot_id = str(uuid.uuid4())
    await connection.execute(
        f"INSERT INTO {HEADER} VALUES (%s, %s, now())", (snapshot_id, deployment_id)
    )
    return snapshot_id


async def stage(deployment_id: str, rows: list[Row]) -> str:
    async with await connect() as connection:
        async with connection.transaction():
            return await write_snapshot(connection, deployment_id, rows)


async def engine_built(asset: str, key: str, at: datetime) -> None:
    await execute(
        f"INSERT INTO {SCHEMA}.materializations VALUES (%s, %s, 'engine-run', 'step', %s) "
        "ON CONFLICT (asset, partition_key) DO UPDATE SET recorded_at = EXCLUDED.recorded_at",
        asset,
        key,
        at,
    )


async def recorded(asset: str) -> dict[str, tuple[str, datetime]]:
    rows = await execute(
        f"SELECT partition_key, run_id, recorded_at FROM {SCHEMA}.materializations "
        "WHERE asset = %s",
        asset,
    )
    return {key: (run, at) for key, run, at in rows}


async def receipts(snapshot_id: str) -> list[tuple[str, int]]:
    return [
        (deployment, count)
        for deployment, count in await execute(
            f"SELECT deployment_id, rows FROM {SCHEMA}.{FOLDED_IMPORTS_TABLE} "
            "WHERE snapshot_id = %s",
            snapshot_id,
        )
    ]


def unique(name: str) -> str:
    return f"{name}_{uuid.uuid4().hex[:12]}"


@pytest.mark.anyio
async def test_on_postgres_without_the_import_tables_the_fold_is_a_no_op():
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    await execute(f"DROP TABLE IF EXISTS {HEADER}, {ROWS}")
    await ledger.migrate()
    await ledger.migrate()


@pytest.mark.anyio
async def test_on_postgres_a_snapshot_is_folded_once_newer_facts_win_and_engine_rows_stay():
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    asset = f"bronze/{unique('a')}"
    table = f"silver/{unique('t')}"
    newer = DAGSTER_AT + timedelta(days=2)
    await engine_built(asset, "2026-01-01", DAGSTER_AT - timedelta(days=2))
    await engine_built(asset, "2026-01-02", newer)
    snapshot = await stage(
        "deployment-1",
        [
            (asset, "2026-01-01", DAGSTER_AT),
            (asset, "2026-01-02", DAGSTER_AT),
            (table, "", DAGSTER_AT),
        ],
    )

    await ledger.migrate()
    assert await recorded(asset) == {
        "2026-01-01": ("dagster-run", DAGSTER_AT),
        "2026-01-02": ("engine-run", newer),
    }
    assert await recorded(table) == {"": ("dagster-run", DAGSTER_AT)}
    assert await receipts(snapshot) == [("deployment-1", 2)]

    # A folded snapshot is not read again: a row changed under its unchanged header, which a
    # second fold would land, stays out of the ledger.
    await execute(f"UPDATE {ROWS} SET recorded_at = %s WHERE asset = %s", newer, table)
    await ledger.migrate()
    await ledger.migrate()
    assert await recorded(table) == {"": ("dagster-run", DAGSTER_AT)}
    assert await receipts(snapshot) == [("deployment-1", 2)]


@pytest.mark.anyio
async def test_on_postgres_a_retried_activation_with_new_contents_is_folded():
    """Folded, then retried by the same deployment after Dagster recorded another day."""
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    asset = f"bronze/{unique('a')}"
    first = await stage("deployment-1", [(asset, "2026-01-01", DAGSTER_AT)])
    await ledger.migrate()
    second = await stage(
        "deployment-1", [(asset, "2026-01-01", DAGSTER_AT), (asset, "2026-01-02", DAGSTER_AT)]
    )
    await ledger.migrate()
    assert set(await recorded(asset)) == {"2026-01-01", "2026-01-02"}
    assert await receipts(first) == [("deployment-1", 1)]
    assert await receipts(second) == [("deployment-1", 1)]


@pytest.mark.anyio
async def test_on_postgres_a_fold_during_a_replace_sees_the_new_snapshot_whole():
    """The platform swaps the snapshot while a start-up migrates: the fold waits for its commit."""
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    old, new = f"silver/{unique('old')}", f"silver/{unique('new')}"
    await stage("deployment-1", [(old, "", DAGSTER_AT)])

    async with await connect() as cloud:
        async with cloud.transaction():
            snapshot = await write_snapshot(cloud, "deployment-2", [(new, "", DAGSTER_AT)])
            folding = asyncio.create_task(ledger.migrate())
            await asyncio.sleep(0.5)
            assert not folding.done()  # waiting on the platform's lock
        await asyncio.wait_for(folding, 10)

    assert await recorded(new) == {"": ("dagster-run", DAGSTER_AT)}
    assert await recorded(old) == {}
    assert await receipts(snapshot) == [("deployment-2", 1)]


@pytest.mark.anyio
async def test_on_postgres_a_replace_during_a_fold_waits_for_it():
    """A start-up holding the snapshot: the platform's replace waits until its transaction ends."""
    assert URL is not None
    await PostgresLedger(URL).migrate()
    await stage("deployment-1", [(f"silver/{unique('t')}", "", DAGSTER_AT)])
    async with await connect() as engine:
        async with engine.transaction():
            await engine.execute(f"LOCK TABLE {HEADER}, {ROWS} IN ACCESS SHARE MODE")
            replacing = asyncio.create_task(stage("deployment-2", []))
            await asyncio.sleep(0.5)
            assert not replacing.done()
        await asyncio.wait_for(replacing, 10)


@pytest.mark.anyio
async def test_on_postgres_a_development_session_folds_nothing():
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    table = f"silver/{unique('t')}"
    snapshot = await stage("deployment-1", [(table, "", DAGSTER_AT)])
    await ledger.migrate(adopt_dagster=False)
    assert await recorded(table) == {}
    assert await receipts(snapshot) == []


@pytest.mark.anyio
async def test_on_postgres_jobs_are_admitted_after_the_fold_whichever_activation_wrote_last():
    """Refused on an empty ledger; admitted after the winner's snapshot and after a superseded
    deployment's activation resumes and writes its own snapshot of the same record."""
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    ads, rates, costs = f"bronze/{unique('ads')}", f"bronze/{unique('rates')}", unique("costs")
    calendar = DailyCalendar(date(2026, 1, 1))
    graph = Graph(
        {
            ads: Asset(ads, "ingestion", calendar=calendar),
            rates: Asset(rates, "ingestion"),
            f"silver/{costs}": Asset(f"silver/{costs}", "model", (ads, rates), calendar=calendar),
        },
        jobs={"costs": Job("costs", (f"silver/{costs}",))},
    )
    rt = Runtime(
        ledger,
        Children(),  # type: ignore[arg-type]  # no step runs
        graph,
        clock=lambda: datetime(2026, 1, 10, tzinfo=UTC),
        workflow_status=Children(),
    )
    start = {
        "job": "costs",
        "assets": None,
        "checks": False,
        "start": date(2026, 1, 1),
        "end": date(2026, 1, 2),
    }
    with pytest.raises(PlanError) as refused:
        await orchestration.start_run(rt, starter=Children().coordinators, **start)
    assert refused.value.code == "unselected_upstream"

    # Dagster's record: the second day held zero rows, a materialization all the same.
    record = [
        (rates, "", DAGSTER_AT),
        (ads, "2026-01-01", DAGSTER_AT),
        (ads, "2026-01-02", DAGSTER_AT),
    ]
    await stage("deployment-winner", record)
    await ledger.migrate()
    await stage("deployment-superseded", record)
    await ledger.migrate()
    run = await orchestration.start_run(rt, starter=Children().coordinators, **start)
    assert run.job == "costs"
