"""The Postgres ledger against a real server.

Runs when SEGMENTSTREAM_ENGINE_TEST_DATABASE_URL is set.
"""

import asyncio
import json
import os
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import pytest
from engine_fakes import Children
from test_engine_check_results import overlapping_builds_checked_late
from test_engine_orchestration import runs_keep_their_tick_and_earliest_start
from test_engine_read_budgets import tails_that_grow_after_they_are_indexed
from test_warehouse_publication import COMMIT_FAULTS

from segmentstream.engine import orchestration
from segmentstream.engine.core import (
    MAX_ERROR_CHARS,
    MAX_STEPS_PER_RUN,
    Asset,
    AttemptId,
    CheckResult,
    DailyCalendar,
    Graph,
    Output,
    RetryPolicy,
    Run,
    RunAbandoned,
    Selection,
    StepFailed,
    StepReady,
    StepStarted,
    StepSucceeded,
    plan,
)
from segmentstream.engine.ledger import (
    ASSET_LOCK_SQL,
    AttemptState,
    CheckEvaluation,
    Claim,
    PostgresLedger,
    RunPage,
    RunRecord,
    RunSchedule,
    TailRead,
    to_milliseconds,
)

URL = os.environ.get("SEGMENTSTREAM_ENGINE_TEST_DATABASE_URL")
#: The warehouse table the test steps commit into.
TARGET = "ss-test-workspace.bronze.a"
pytestmark = pytest.mark.skipif(
    URL is None, reason="SEGMENTSTREAM_ENGINE_TEST_DATABASE_URL is not set"
)


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_runs_events_launches_and_materializations():
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    await ledger.migrate()  # idempotent
    graph = Graph(
        {"bronze/a": Asset("bronze/a", "ingestion", calendar=DailyCalendar(date(2026, 1, 1)))}
    )
    selection = Selection(("bronze/a",), date(2026, 1, 1), date(2026, 1, 2))
    built = plan(graph, selection, now=datetime(2026, 1, 10, tzinfo=UTC))
    run_id = str(uuid.uuid4())
    run, events = Run.new(run_id, built)
    record = RunRecord(run_id, selection, datetime.now(UTC), "daily")
    await ledger.create_run(record, events)
    stored = await ledger.get_run(run_id)
    assert stored is not None and stored.selection == selection and stored.job == "daily"
    assert stored.steps == len(built.steps) == 2
    assert await ledger.events(run_id) == events
    assert [r.id for r in await ledger.list_runs(RunPage(5))][0] == run_id
    assert run_id in [r.id for r in await ledger.list_runs(RunPage(5, job="daily"))]
    assert run_id not in [r.id for r in await ledger.list_runs(RunPage(5, kind="assets"))]
    after = await ledger.list_runs(RunPage(5, before=(to_milliseconds(record.created_at), run_id)))
    assert run_id not in [r.id for r in after]

    now = datetime.now(UTC)
    seen = len(events)
    claim = await ledger.claim_launch(
        run_id, "bronze/a@2026-01-01", 1, "wrun_child", as_of=seen, at=now
    )
    assert claim == Claim("claimed", "wrun_child")
    again = await ledger.claim_launch(
        run_id, "bronze/a@2026-01-01", 1, "wrun_other", as_of=seen, at=now
    )
    assert again == Claim("launched", "wrun_child"), "the first claim's workflow stands"
    assert await ledger.launches(run_id) == {("bronze/a@2026-01-01", 1): "wrun_child"}

    started = StepStarted(AttemptId("bronze/a@2026-01-01", 1), datetime.now(UTC))
    assert await ledger.append(run_id, len(events), [started])
    assert not await ledger.append(run_id, len(events), [started]), "a stale append must fail"
    done = StepSucceeded(
        AttemptId("bronze/a@2026-01-01", 1), (Output("a", "t", 1),), datetime.now(UTC)
    )
    assert await ledger.append(
        run_id,
        len(events) + 1,
        [done],
        materialized=[("bronze/a", "2026-01-01", "bronze/a@2026-01-01")],
        state="running",
    )
    assert (await ledger.events(run_id))[-1] == done
    index = await ledger.materializations(["bronze/a", "silver/b"])
    assert index.has_partition("bronze/a", "2026-01-01") and not index.has_partition(
        "bronze/a", "2026-01-02"
    )
    assert await ledger.materializations(["silver/b"]) == await ledger.materializations([])
    # A run recorded without a coordinator claims one once; a stale observation swaps nothing.
    assert await ledger.replace_coordinator(run_id, None, "wrun_x")
    assert not await ledger.replace_coordinator(run_id, None, "wrun_y")
    assert (await ledger.get_run(run_id)).workflow_run_id == "wrun_x"

    await ledger.write_log(run_id, "s1", 1, "line 1\nline 2")
    assert await ledger.read_log(run_id, "s1", 1) == "line 1\nline 2"
    assert await ledger.read_log(run_id, "s1", 2) is None
    await ledger.write_log(run_id, "s1", 2, "line 3 é")
    # The index tells which attempts left a tail and its size in bytes, without its text.
    assert [(log.step_id, log.attempt, log.size) for log in await ledger.log_index(run_id)] == [
        ("s1", 1, 13),
        ("s1", 2, 9),
    ]
    assert await ledger.read_logs_of(run_id, [("s1", 2, 9), ("s1", 3, 9)]) == {
        ("s1", 2): TailRead("line 3 é", 9)
    }
    # A tail larger than the caller budgeted comes back without its text, with its size now.
    assert await ledger.read_logs_of(run_id, [("s1", 2, 8)]) == {("s1", 2): TailRead(None, 9)}
    assert await ledger.read_logs_of(run_id, []) == {}


@pytest.mark.anyio
async def test_on_postgres_a_tail_that_grows_after_it_is_indexed_never_costs_a_read_more():
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    await tails_that_grow_after_they_are_indexed(ledger)


@pytest.mark.anyio
async def test_a_lost_coordinator_is_replaced_once_and_never_for_an_ended_run():
    """The compare-and-set a read replaces a lost coordinator through, under the run's lock."""
    assert URL is not None
    import asyncio

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    graph = Graph(
        {"bronze/a": Asset("bronze/a", "ingestion", calendar=DailyCalendar(date(2026, 1, 1)))}
    )
    selection = Selection(("bronze/a",), date(2026, 1, 1), date(2026, 1, 1))
    run_id = str(uuid.uuid4())
    _, events = Run.new(run_id, plan(graph, selection, now=datetime(2026, 1, 10, tzinfo=UTC)))
    record = RunRecord(run_id, selection, datetime.now(UTC), workflow_run_id="wrun_lost")
    await ledger.create_run(record, events)
    assert (await ledger.get_run(run_id)).workflow_run_id == "wrun_lost", "claimed with the run"

    # Readers that saw the same lost coordinator: exactly one swap lands.
    swaps = await asyncio.gather(
        *(ledger.replace_coordinator(run_id, "wrun_lost", f"wrun_new_{n}") for n in range(5))
    )
    assert sorted(swaps) == [False, False, False, False, True]
    winner = f"wrun_new_{swaps.index(True)}"
    assert (await ledger.get_run(run_id)).workflow_run_id == winner
    assert not await ledger.replace_coordinator(run_id, "wrun_lost", "wrun_late")
    # The replaced coordinator's late give-up abandons nothing: the fence reads the row.
    from segmentstream.engine import orchestration
    from segmentstream.engine.runtime import Runtime

    runtime = Runtime(ledger, None, graph)  # recording runs no step
    late = await orchestration.abandon(runtime, run_id, "late", coordinator="wrun_lost")
    assert late is not None and late.reason == "stale_coordinator"
    assert (await ledger.get_run(run_id)).state == "running"

    # A swap waits for the run's lock, so it sees the end an append holding it records.
    async with ledger.exclusive(run_id) as log:
        pending = asyncio.ensure_future(ledger.replace_coordinator(run_id, winner, "wrun_after"))
        await asyncio.sleep(0.3)
        assert not pending.done(), "the swap did not wait for the run's lock"
        ended = RunAbandoned("coordinator gave up: test", datetime.now(UTC))
        assert await log.append(len(events), [ended], state="failed")
    assert not await pending
    stored = await ledger.get_run(run_id)
    assert (stored.state, stored.workflow_run_id) == ("failed", winner)
    assert not await ledger.replace_coordinator(run_id, winner, "wrun_ended")


@pytest.mark.anyio
async def test_on_postgres_a_follow_up_stalled_on_the_run_lock_answers_its_read_in_time():
    """The budget cancels a swap waiting for the run's lock, and the swap never lands later."""
    assert URL is not None
    import asyncio
    import time

    from segmentstream.engine import orchestration
    from segmentstream.engine.runtime import Runtime

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    run_id, _, _ = await _run_with_steps(ledger, 1)
    lost = f"wrun_{run_id}"
    fake = Children()
    fake.status[lost] = "failed"
    runtime = Runtime(ledger, None, Graph({}), workflow_status=fake, recovery_budget_seconds=0.3)
    record = await ledger.get_run(run_id)
    held, release = asyncio.Event(), asyncio.Event()

    async def hold_the_run_lock() -> None:
        async with ledger.exclusive(run_id):
            held.set()
            await release.wait()

    holder = asyncio.create_task(hold_the_run_lock())
    await held.wait()
    began = time.monotonic()
    follow_up = await orchestration.reconcile_coordinators(runtime, [record], fake.coordinators)
    assert follow_up == [record] and time.monotonic() - began < 2.0
    release.set()
    await holder
    await asyncio.sleep(0.3)
    assert (await ledger.get_run(run_id)).workflow_run_id == lost, "the cancelled swap landed"
    [replaced] = await orchestration.reconcile_coordinators(runtime, [record], fake.coordinators)
    assert replaced.workflow_run_id not in (None, lost)
    assert fake.coordinators.of(run_id) == [replaced.workflow_run_id]


@pytest.mark.anyio
async def test_asset_reads_of_materializations_and_runs():
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    # The database is shared between runs of this test: every asset key is new.
    asset = f"bronze/t{uuid.uuid4().hex[:12]}"
    other = f"bronze/u{uuid.uuid4().hex[:12]}"
    graph = Graph({asset: Asset(asset, "ingestion", calendar=DailyCalendar(date(2026, 1, 1)))})
    selection = Selection((asset,), date(2026, 1, 1), date(2026, 1, 2))
    built = plan(graph, selection, now=datetime(2026, 1, 10, tzinfo=UTC))
    older, newer = str(uuid.uuid4()), str(uuid.uuid4())
    for index, run_id in enumerate((older, newer)):
        _, events = Run.new(run_id, built)
        created = datetime(2026, 1, 10, 9, index, tzinfo=UTC)
        await ledger.create_run(RunRecord(run_id, selection, created, None), events)
    step = f"{asset}@2026-01-01"
    _, events = Run.new(older, built)
    assert await ledger.append(
        older,
        len(events),
        [StepStarted(AttemptId(step, 1), datetime.now(UTC))],
        materialized=[(asset, "2026-01-01", step)],
        state="succeeded",
    )

    latest = await ledger.latest_materializations([asset, other])
    assert list(latest) == [asset]
    assert (latest[asset].partition_key, latest[asset].run_id, latest[asset].step_id) == (
        "2026-01-01",
        older,
        step,
    )
    assert await ledger.latest_materializations([other]) == {}
    assert await ledger.latest_materializations([]) == {}
    rows = await ledger.asset_materializations(asset, ["2026-01-01", "2026-01-02"])
    assert [row.partition_key for row in rows] == ["2026-01-01"]
    assert await ledger.asset_materializations(asset, []) == []

    assert await ledger.latest_runs([asset, other]) == {}
    active = [record.id for record in await ledger.active_runs(500)]
    assert newer in active and older not in active
    assert {record.id: record.steps for record in await ledger.list_runs(RunPage(500))}[
        newer
    ] == len(built.steps)

    logs = await ledger.events_of([older, newer, str(uuid.uuid4())])
    assert sorted(logs) == sorted([older, newer])
    assert logs[newer] == await ledger.events(newer)
    assert len(logs[older]) == len(events) + 1


@pytest.mark.anyio
async def test_partition_attempts_and_the_newest_run_of_an_asset():
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    asset = f"bronze/t{uuid.uuid4().hex[:12]}"
    other = f"bronze/u{uuid.uuid4().hex[:12]}"
    graph = Graph({asset: Asset(asset, "ingestion", calendar=DailyCalendar(date(2026, 1, 1)))})
    selection = Selection((asset,), date(2026, 1, 1), date(2026, 1, 2))
    built = plan(graph, selection, now=datetime(2026, 1, 10, tzinfo=UTC))
    older, newer = str(uuid.uuid4()), str(uuid.uuid4())
    _, events = Run.new(older, built)
    for run_id in (older, newer):
        await ledger.create_run(RunRecord(run_id, selection, datetime.now(UTC)), events)
    days = ("2026-01-01", "2026-01-02")
    at = datetime(2026, 1, 10, 9, 0, tzinfo=UTC)

    def change(state: str, minutes: int, keys: tuple[str, ...] = days) -> AttemptState:
        return AttemptState(
            asset, keys, f"{asset}@chunk", 1, state, at + timedelta(minutes=minutes)
        )

    seq = len(events)
    assert await ledger.append(older, seq, [], attempts=[change("running", 1)])
    assert await ledger.append(newer, seq, [], attempts=[change("running", 2, days[:1])])
    # The older attempt's outcome and a late report of its start leave the newer one in place.
    assert await ledger.append(older, seq, [], attempts=[change("failed", 3)])
    assert await ledger.append(older, seq, [], attempts=[change("running", 0)])

    held = {row.partition_key: row for row in await ledger.partition_attempts(asset, days)}
    assert (held[days[0]].run_id, held[days[0]].state) == (newer, "running")
    assert (held[days[1]].run_id, held[days[1]].state) == (older, "failed")
    assert held[days[0]].started_at == at + timedelta(minutes=2)
    assert await ledger.partition_attempts(asset, []) == []
    runs = await ledger.latest_runs([asset, other])
    assert list(runs) == [asset] and runs[asset].id == newer
    assert runs[asset].steps == len(built.steps)

    assert await ledger.append(newer, seq, [], attempts=[change("succeeded", 4, days[:1])])
    [row] = await ledger.partition_attempts(asset, days[:1])
    assert (row.state, row.recorded_at) == ("succeeded", at + timedelta(minutes=4))


@pytest.mark.anyio
async def test_check_results_keep_the_newest_per_check_and_day_on_postgres():
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    await ledger.migrate()  # the table and its index are created once
    asset = f"bronze/t{uuid.uuid4().hex[:12]}"
    graph = Graph({asset: Asset(asset, "ingestion", calendar=DailyCalendar(date(2026, 1, 1)))})
    selection = Selection((asset,), date(2026, 1, 1), date(2026, 1, 2))
    built = plan(graph, selection, now=datetime(2026, 1, 10, tzinfo=UTC))
    older, newer = str(uuid.uuid4()), str(uuid.uuid4())
    _, events = Run.new(older, built)
    for run_id in (older, newer):
        await ledger.create_run(RunRecord(run_id, selection, datetime.now(UTC)), events)
    days = ("2026-01-01", "2026-01-02")
    at = datetime(2026, 1, 10, 9, 0, tzinfo=UTC)
    failed = CheckResult(False, "WARN", "2 negative amounts", {"rows": 2, "ids": [1, 2]}, True)

    def evaluation(result: CheckResult, minutes: int, keys=days) -> CheckEvaluation:
        step = f"{asset}:check:positive@{keys[0]}"
        return CheckEvaluation(
            asset, "positive", keys, step, 1, result, at + timedelta(minutes=minutes)
        )

    seq = len(events)
    assert await ledger.append(older, seq, [], checked=[evaluation(failed, 1)])
    # A newer pass of one day replaces that day's failure; an older one recorded late does not.
    assert await ledger.append(
        newer, seq, [], checked=[evaluation(CheckResult(True, "WARN"), 2, days[:1])]
    )
    assert await ledger.append(older, seq, [], checked=[evaluation(failed, 0, days[:1])])

    rows = await ledger.check_results(asset, ["positive", "other"], days)
    held = {row.partition_key: row for row in rows}
    assert (held[days[0]].run_id, held[days[0]].passed) == (newer, True)
    assert (held[days[1]].run_id, held[days[1]].passed, held[days[1]].severity) == (
        older,
        False,
        "WARN",
    )
    assert all(row.result is None for row in rows)
    assert await ledger.check_results(asset, [], days) == []
    assert await ledger.check_results(asset, ["positive"], []) == []

    latest = await ledger.latest_check_results([(asset, "positive"), (asset, "other")], whole=True)
    assert list(latest) == [(asset, "positive")]
    record = latest[(asset, "positive")]
    assert (record.partition_key, record.run_id) == (days[0], newer)
    assert record.result == CheckResult(True, "WARN")
    assert record.evaluated_at == at + timedelta(minutes=2)
    lean = await ledger.latest_check_results([(asset, "positive")])
    assert lean[(asset, "positive")].result is None
    assert await ledger.latest_check_results([]) == {}

    # The failure's text, metadata and cut flag survive the round trip through the database.
    third = str(uuid.uuid4())
    await ledger.create_run(RunRecord(third, selection, datetime.now(UTC)), events)
    assert await ledger.append(third, seq, [], checked=[evaluation(failed, 3, days[1:])])
    whole = await ledger.latest_check_results([(asset, "positive")], whole=True)
    assert whole[(asset, "positive")].result == failed


@pytest.mark.anyio
@pytest.mark.parametrize("daily", [True, False], ids=["daily", "unpartitioned"])
@pytest.mark.parametrize("older_check_last", [True, False], ids=["late-older", "early-older"])
async def test_on_postgres_a_late_check_of_an_older_build_never_displaces_the_newest_builds(
    daily, older_check_last
):
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    row = await overlapping_builds_checked_late(
        ledger, daily=daily, older_check_last=older_check_last
    )
    assert row.passed is True


@pytest.mark.anyio
async def test_on_postgres_a_check_held_up_mid_write_never_overwrites_a_newer_builds_result():
    """Run A built days 1 and 2 and its check covers both. While another transaction holds day
    1's result, A's write waits; run B builds day 2 again and records its passing check. Once
    the holder lets go, A's write must not replace B's result for day 2."""
    import psycopg

    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    asset = f"bronze/t{uuid.uuid4().hex[:12]}"
    days = ("2026-01-01", "2026-01-02")
    graph = Graph({asset: Asset(asset, "ingestion", calendar=DailyCalendar(date(2026, 1, 1)))})
    selection = Selection((asset,), date(2026, 1, 1), date(2026, 1, 2))
    built = plan(graph, selection, now=datetime(2026, 1, 10, tzinfo=UTC))
    run_a, run_b = str(uuid.uuid4()), str(uuid.uuid4())
    for run_id in (run_a, run_b):
        _, events = Run.new(run_id, built)
        await ledger.create_run(RunRecord(run_id, selection, datetime.now(UTC)), events)
    seq = len(events)
    at = datetime(2026, 1, 10, 9, 0, tzinfo=UTC)

    def evaluation(passed: bool, minutes: int, keys: tuple[str, ...]) -> CheckEvaluation:
        return CheckEvaluation(
            asset,
            "c",
            keys,
            f"{asset}:check:c",
            1,
            CheckResult(passed, "ERROR"),
            at + timedelta(minutes=minutes),
        )

    assert await ledger.append(run_a, seq, [], materialized=[(asset, day, "a") for day in days])
    # Day 1 has a result already, so a transaction can hold its row.
    assert await ledger.append(run_a, seq, [], checked=[evaluation(True, 0, days[:1])])
    async with await psycopg.AsyncConnection.connect(URL) as holder:
        await holder.execute(
            "UPDATE pipeline_engine.check_results SET evaluated_at = evaluated_at "
            "WHERE asset = %s AND partition_key = %s",
            (asset, days[0]),
        )
        checked_a = asyncio.create_task(
            ledger.append(run_a, seq, [], checked=[evaluation(False, 3, days)])
        )
        await asyncio.sleep(0.5)

        async def build_and_check_b() -> None:
            assert await ledger.append(run_b, seq, [], materialized=[(asset, days[1], "b")])
            assert await ledger.append(run_b, seq, [], checked=[evaluation(True, 2, days[1:])])

        built_b = asyncio.create_task(build_and_check_b())
        await asyncio.sleep(0.5)
        await holder.rollback()
        assert await asyncio.wait_for(checked_a, 30)
        await asyncio.wait_for(built_b, 30)

    held = {row.partition_key: row for row in await ledger.check_results(asset, ["c"], days)}
    assert (held[days[0]].run_id, held[days[0]].passed) == (run_a, False)
    assert (held[days[1]].run_id, held[days[1]].passed) == (run_b, True)


@pytest.mark.anyio
async def test_the_ledgers_connections_read_committed_whatever_the_default():
    """The asset lock's guarantee needs each statement to see what was committed while it
    waited, so the ledger sets READ COMMITTED itself, over a database or role default."""
    from urllib.parse import quote

    import psycopg

    assert URL is not None
    options = quote("-c default_transaction_isolation=repeatable\\ read", safe="")
    url = f"{URL}{'&' if '?' in URL else '?'}options={options}"
    async with await psycopg.AsyncConnection.connect(url) as plain:
        row = await (await plain.execute("SHOW transaction_isolation")).fetchone()
        assert row is not None and row[0] == "repeatable read"
    async with await PostgresLedger(url)._connect() as connection:
        row = await (await connection.execute("SHOW transaction_isolation")).fetchone()
    assert row is not None and row[0] == "read committed"


@pytest.mark.anyio
async def test_on_postgres_the_asset_lock_has_a_key_space_of_its_own():
    """An append that records an asset's materializations waits for the asset's lock, in the
    two-integer advisory lock space, and for no lock of the one-integer space the run and pool
    locks use, so no asset key can ever collide with one of those."""
    import psycopg

    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    asset = f"bronze/t{uuid.uuid4().hex[:12]}"
    graph = Graph({asset: Asset(asset, "ingestion", calendar=DailyCalendar(date(2026, 1, 1)))})
    selection = Selection((asset,), date(2026, 1, 1), date(2026, 1, 1))
    built = plan(graph, selection, now=datetime(2026, 1, 10, tzinfo=UTC))
    run_id = str(uuid.uuid4())
    _, events = Run.new(run_id, built)
    await ledger.create_run(RunRecord(run_id, selection, datetime.now(UTC)), events)
    built_once = [(asset, "2026-01-01", "a")]
    async with await psycopg.AsyncConnection.connect(URL) as holder:
        # The one-integer key the lock used to be: holding it no longer holds the append up.
        await holder.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
            (f"pipeline_engine.asset.{asset}",),
        )
        assert await asyncio.wait_for(
            ledger.append(run_id, len(events), [], materialized=built_once), 10
        )
        await holder.rollback()
        await holder.execute(ASSET_LOCK_SQL, (asset,))
        waiting = asyncio.create_task(
            ledger.append(run_id, len(events), [], materialized=built_once)
        )
        await asyncio.sleep(0.5)
        assert not waiting.done(), "the append waits for the asset's lock"
        await holder.rollback()
        assert await asyncio.wait_for(waiting, 10)


@pytest.mark.anyio
async def test_materializations_of_named_partitions_read_through_the_primary_key():
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    asset = f"bronze/t{uuid.uuid4().hex[:12]}"
    graph = Graph({asset: Asset(asset, "ingestion", calendar=DailyCalendar(date(2026, 1, 1)))})
    selection = Selection((asset,), date(2026, 1, 1), date(2026, 1, 2))
    built = plan(graph, selection, now=datetime(2026, 1, 10, tzinfo=UTC))
    run_id = str(uuid.uuid4())
    _, events = Run.new(run_id, built)
    await ledger.create_run(RunRecord(run_id, selection, datetime.now(UTC)), events)
    assert await ledger.append(
        run_id, len(events), [], materialized=[(asset, "2026-01-01", f"{asset}@2026-01-01")]
    )

    found = await ledger.materializations_of(
        [(asset, "2026-01-01"), (asset, "2026-01-02"), (f"{asset}x", "2026-01-01")]
    )
    assert list(found) == [(asset, "2026-01-01")]
    assert found[(asset, "2026-01-01")].run_id == run_id
    assert await ledger.materializations_of([]) == {}


@pytest.mark.anyio
async def test_a_run_recorded_before_step_counts_reads_its_count_off_its_plan():
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    asset = f"bronze/t{uuid.uuid4().hex[:12]}"
    graph = Graph({asset: Asset(asset, "ingestion", calendar=DailyCalendar(date(2026, 1, 1)))})
    selection = Selection((asset,), date(2026, 1, 1), date(2026, 1, 3))
    built = plan(graph, selection, now=datetime(2026, 1, 10, tzinfo=UTC))
    run_id = str(uuid.uuid4())
    _, events = Run.new(run_id, built)
    await ledger.create_run(RunRecord(run_id, selection, datetime.now(UTC)), events)
    connection = await ledger._connect()
    async with connection:
        await connection.execute(
            "UPDATE pipeline_engine.runs SET steps = NULL WHERE id = %s", (run_id,)
        )
        await connection.commit()

    stored = await ledger.get_run(run_id)
    assert stored is not None and stored.steps == len(built.steps) == 3


@pytest.mark.anyio
async def test_on_postgres_a_run_keeps_its_tick_and_its_earliest_start():
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    await runs_keep_their_tick_and_earliest_start(ledger, f"job_{uuid.uuid4().hex[:12]}")


# @legacy pipeline-engine.runs-before-start-and-schedule
@pytest.mark.anyio
async def test_a_run_without_its_start_recorded_reads_it_off_its_log():
    """A run recorded before the column, or whose steps an earlier release's writers started,
    reads its start as its views do: the earliest step start of its log."""
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    job = f"job_{uuid.uuid4().hex[:12]}"
    run_id = await runs_keep_their_tick_and_earliest_start(ledger, job)
    kept = await ledger.get_run(run_id)
    connection = await ledger._connect()
    async with connection:
        await connection.execute(
            "UPDATE pipeline_engine.runs SET started_at = NULL WHERE job = %s", (job,)
        )
        await connection.commit()

    assert kept is not None and await ledger.get_run(run_id) == kept
    listed = {record.id: record.started_at for record in await ledger.list_runs(RunPage(job=job))}
    assert listed == {run_id: kept.started_at, f"{job}-manual": None}


# @legacy pipeline-engine.runs-before-start-and-schedule
@pytest.mark.anyio
async def test_a_run_started_before_its_start_was_recorded_keeps_its_logged_start():
    """A run in flight across the upgrade has no start recorded but one in its log: a later
    step start, such as a coordinator's retry, records the log's earlier one."""
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    job = f"job_{uuid.uuid4().hex[:12]}"
    run_id = await runs_keep_their_tick_and_earliest_start(ledger, job)
    kept = await ledger.get_run(run_id)
    assert kept is not None and kept.started_at is not None
    connection = await ledger._connect()
    async with connection:
        await connection.execute(
            "UPDATE pipeline_engine.runs SET started_at = NULL WHERE id = %s", (run_id,)
        )
        cursor = await connection.execute(
            "SELECT max(seq) FROM pipeline_engine.run_events WHERE run_id = %s", (run_id,)
        )
        row = await cursor.fetchone()
        await connection.commit()
    assert row is not None and isinstance(row[0], int)
    retried = StepStarted(AttemptId("bronze/a@2026-01-01", 2), kept.started_at + timedelta(hours=1))
    assert await ledger.append(run_id, row[0], [retried])

    listed = {record.id: record for record in await ledger.list_runs(RunPage(job=job))}
    assert listed[run_id].started_at == kept.started_at


@pytest.mark.anyio
async def test_concurrent_starts_migrate_one_after_another():
    """Service instances starting together must not deadlock on index and table locks."""
    assert URL is not None
    import asyncio

    await asyncio.gather(*(PostgresLedger(URL).migrate() for _ in range(4)))
    ledger = PostgresLedger(URL)
    record = RunRecord(str(uuid.uuid4()), Selection(("bronze/a",), None, None), datetime.now(UTC))
    await ledger.create_run(record, [])
    stored = await ledger.get_run(record.id)
    assert stored is not None and stored.created_at == to_milliseconds(record.created_at)


@pytest.mark.anyio
async def test_concurrent_writers_of_one_run_take_turns(monkeypatch):
    """Forty attempts record their start at once: none conflicts, all forty are appended."""
    assert URL is not None
    import asyncio

    from segmentstream.engine import orchestration
    from segmentstream.engine.runtime import Runtime

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    asset = f"bronze/t{uuid.uuid4().hex[:12]}"
    graph = Graph({asset: Asset(asset, "ingestion", calendar=DailyCalendar(date(2026, 1, 1)))})
    now = datetime(2026, 3, 1, tzinfo=UTC)
    runtime = Runtime(ledger, None, graph, clock=lambda: now)  # recording runs no step

    starter = Children().coordinators

    record = await orchestration.start_run(
        runtime,
        job=None,
        assets=[asset],
        start=date(2026, 1, 1),
        end=date(2026, 2, 9),
        checks=True,
        starter=starter,
    )
    _, run = await orchestration.load(runtime, record.id)
    ready = run.ready()
    assert len(ready) == 40
    before = len(await ledger.events(record.id))
    # One append attempt each: a writer that lost a race would raise RunConflict.
    monkeypatch.setattr(orchestration, "MAX_APPEND_ATTEMPTS", 1)
    results = await asyncio.gather(
        *(
            orchestration.record(runtime, record.id, StepStarted(AttemptId(step, 1), now))
            for step in ready
        )
    )
    assert results == [None] * 40
    events = await ledger.events(record.id)
    assert len(events) == before + 40
    assert sorted(event.attempt.step for event in events[before:]) == sorted(ready)


@asynccontextmanager
async def _scratch_database() -> AsyncIterator[str]:
    """A database of its own, for a schema an earlier version left; dropped afterwards."""
    assert URL is not None
    import psycopg
    from psycopg.conninfo import conninfo_to_dict, make_conninfo

    name = f"engine_upgrade_{uuid.uuid4().hex[:12]}"
    try:
        async with await psycopg.AsyncConnection.connect(URL, autocommit=True) as admin:
            await admin.execute(f'CREATE DATABASE "{name}"')
    except psycopg.Error as error:
        pytest.skip(f"cannot create a scratch database: {error}")
    try:
        yield make_conninfo(**{**conninfo_to_dict(URL), "dbname": name})
    finally:
        async with await psycopg.AsyncConnection.connect(URL, autocommit=True) as admin:
            await admin.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


LEGACY_RUNS_SQL = (
    "CREATE TABLE pipeline_engine.runs (id text PRIMARY KEY, job text, "
    "selection jsonb NOT NULL, state text NOT NULL DEFAULT 'running', "
    "workflow_run_id text, created_at timestamptz NOT NULL, "
    "updated_at timestamptz NOT NULL, steps integer)"
)
LEGACY_RUN_SQL = (
    "INSERT INTO pipeline_engine.runs (id, selection, created_at, updated_at, steps) "
    "VALUES ('legacy', '{\"assets\": []}', now(), now(), 1)"
)


def _legacy_publish_jobs_sql(location: str) -> str:
    return (
        "CREATE TABLE pipeline_engine.publish_jobs (run_id text NOT NULL REFERENCES "
        "pipeline_engine.runs (id) ON DELETE CASCADE, step_id text NOT NULL, "
        "attempt integer NOT NULL, ordinal integer NOT NULL, job_id text NOT NULL, "
        f"{location}submitted_at timestamptz NOT NULL, "
        "PRIMARY KEY (run_id, step_id, attempt, ordinal))"
    )


@pytest.mark.anyio
async def test_a_database_from_before_launch_workflows_gains_the_column():
    """Tables recorded before workflow ids and job locations are altered once, then left alone.

    No released version wrote `publish_jobs`; a table from this change's earlier versions loses
    its rows, which name no location, and gains the column NOT NULL.
    """
    import psycopg

    async with _scratch_database() as url:
        async with await psycopg.AsyncConnection.connect(url) as connection:
            await connection.execute("CREATE SCHEMA pipeline_engine")
            await connection.execute(LEGACY_RUNS_SQL)
            await connection.execute(
                "CREATE TABLE pipeline_engine.launches (run_id text NOT NULL REFERENCES "
                "pipeline_engine.runs (id) ON DELETE CASCADE, step_id text NOT NULL, "
                "attempt integer NOT NULL, launched_at timestamptz NOT NULL, "
                "PRIMARY KEY (run_id, step_id, attempt))"
            )
            await connection.execute(LEGACY_RUN_SQL)
            await connection.execute(
                "INSERT INTO pipeline_engine.launches VALUES ('legacy', 's', 1, now())"
            )
            await connection.execute(_legacy_publish_jobs_sql(""))
            await connection.execute(
                "INSERT INTO pipeline_engine.publish_jobs VALUES "
                "('legacy', 's', 1, 0, 'located_nowhere', now())"
            )
            await connection.commit()
        ledger = PostgresLedger(url)
        await ledger.migrate()
        await ledger.migrate()
        assert await ledger.launches("legacy") == {("s", 1): None}, "no workflow to ask about"
        async with ledger.publishing("legacy", "s") as handle:
            assert await handle.publish_jobs() == [], "a row without a location is gone"
            at = datetime.now(UTC)
            assert await handle.register_job(1, 0, "job", "EU", at, lambda events: True)
            assert await handle.publish_jobs() == [(1, "job", "EU")], "jobs gain their location"
        async with await psycopg.AsyncConnection.connect(url) as connection:
            cursor = await connection.execute(
                "SELECT is_nullable FROM information_schema.columns WHERE table_schema = "
                "'pipeline_engine' AND table_name = 'publish_jobs' AND column_name = 'location'"
            )
            assert await cursor.fetchone() == ("NO",)
        record = RunRecord(
            str(uuid.uuid4()), Selection(("bronze/a",), None, None), datetime.now(UTC)
        )
        await ledger.create_run(record, [])
        claim = await ledger.claim_launch(
            record.id, "s", 1, "wrun_child", as_of=0, at=datetime.now(UTC)
        )
        assert claim == Claim("claimed", "wrun_child")
        assert await ledger.launches(record.id) == {("s", 1): "wrun_child"}


# @legacy pipeline-engine.runs-before-start-and-schedule
@pytest.mark.anyio
async def test_a_database_from_before_run_starts_and_ticks_gains_the_columns():
    """A run recorded before them reads its start off its log and no tick; later runs keep both."""
    import psycopg

    async with _scratch_database() as url:
        async with await psycopg.AsyncConnection.connect(url) as connection:
            await connection.execute("CREATE SCHEMA pipeline_engine")
            await connection.execute(LEGACY_RUNS_SQL)
            await connection.execute(LEGACY_RUN_SQL)
            await connection.commit()
        ledger = PostgresLedger(url)
        await ledger.migrate()
        await ledger.migrate()
        started = datetime(2026, 12, 1, 16, 5, 40, tzinfo=UTC)
        async with await psycopg.AsyncConnection.connect(url) as connection:
            for seq, event in enumerate(
                (
                    {"type": "run_created"},
                    {"type": "step_started", "at": (started + timedelta(seconds=1)).isoformat()},
                    {"type": "step_started", "at": started.isoformat()},
                ),
                start=1,
            ):
                await connection.execute(
                    "INSERT INTO pipeline_engine.run_events (run_id, seq, event, recorded_at) "
                    "VALUES ('legacy', %s, %s, now())",
                    (seq, json.dumps(event)),
                )
            await connection.commit()
        legacy = await ledger.get_run("legacy")
        assert legacy is not None
        assert (legacy.started_at, legacy.schedule) == (started, None)

        tick = RunSchedule("morning", datetime(2026, 12, 14, 18, 40, tzinfo=UTC))
        record = RunRecord(
            str(uuid.uuid4()), Selection((), None, None), datetime.now(UTC), schedule=tick
        )
        await ledger.create_run(record, [])
        stored = await ledger.get_run(record.id)
        assert stored is not None and (stored.started_at, stored.schedule) == (None, tick)


@pytest.mark.anyio
async def test_a_registered_job_without_a_location_is_refused_not_looked_for_elsewhere():
    """Round 6: a row with no location reaches settlement as such, which refuses it.

    A scratch database from an earlier version of this change kept a nullable column and a row
    whose job runs outside the US. Read through the ledger, the row is refused before anything
    is claimed, rather than looked for, and filled, in the US.
    """
    import psycopg
    from test_warehouse_publication import Client

    from segmentstream import WarehouseMaterializationError
    from segmentstream.warehouse import _publication

    async with _scratch_database() as url:
        async with await psycopg.AsyncConnection.connect(url) as connection:
            await connection.execute("CREATE SCHEMA pipeline_engine")
            await connection.execute(LEGACY_RUNS_SQL)
            await connection.execute(LEGACY_RUN_SQL)
            await connection.execute(_legacy_publish_jobs_sql("location text, "))
            await connection.execute(
                "INSERT INTO pipeline_engine.publish_jobs (run_id, step_id, attempt, ordinal, "
                "job_id, submitted_at) VALUES ('legacy', 's', 1, 0, 'regional_job', now())"
            )
            await connection.commit()
        ledger = PostgresLedger(url)
        await ledger.migrate()
        async with ledger.publishing("legacy", "s") as handle:
            prior = [(job, location) for _, job, location in await handle.publish_jobs()]
        assert prior == [("regional_job", "")]
    client = Client(dataset_location="asia-northeast1")
    client.hold.add("regional_job")
    client.query("CREATE TABLE x AS 1", location="asia-northeast1", job_id="regional_job")
    with pytest.raises(WarehouseMaterializationError, match="registered without a location"):
        _publication.await_prior(client, SimpleNamespace(prior=lambda: prior))
    assert ("US", "regional_job") not in client.jobs, "nothing claimed in the US"
    assert client.submitted == [("asia-northeast1", "regional_job")]


async def _seats(ledger: PostgresLedger, pool: str, at: datetime) -> list[tuple[str, str, int]]:
    connection = await ledger._connect()
    async with connection:
        cursor = await connection.execute(
            "SELECT run_id, step_id, attempt FROM pipeline_engine.pool_leases "
            "WHERE pool = %s AND expires_at > %s ORDER BY run_id, step_id, attempt",
            (pool, at),
        )
        return [
            (str(run), str(step), int(attempt)) for run, step, attempt in await cursor.fetchall()
        ]


async def _run_with_steps(ledger: PostgresLedger, days: int) -> tuple[str, list[str], int]:
    """A run of one daily asset over ``days`` ready days; its id, steps and log length."""
    asset = f"bronze/t{uuid.uuid4().hex[:12]}"
    graph = Graph({asset: Asset(asset, "ingestion", calendar=DailyCalendar(date(2026, 1, 1)))})
    selection = Selection((asset,), date(2026, 1, 1), date(2026, 1, days))
    built = plan(graph, selection, now=datetime(2026, 3, 1, tzinfo=UTC))
    run_id = str(uuid.uuid4())
    _, events = Run.new(run_id, built)
    record = RunRecord(run_id, selection, datetime.now(UTC), workflow_run_id=f"wrun_{run_id}")
    await ledger.create_run(record, events)
    return run_id, [step.id for step in built.steps], len(events)


@pytest.mark.anyio
async def test_a_launch_and_its_seat_are_claimed_together():
    """A full pool records no launch; an attempt launched already takes no seat."""
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    pool = f"pool-{uuid.uuid4().hex[:12]}"
    run_id, (s1, s2), seen = await _run_with_steps(ledger, 2)
    now = datetime.now(UTC)

    def claim(step: str, attempt: int, child: str, *, replacing: str | None = None):
        return ledger.claim_launch(
            run_id,
            step,
            attempt,
            child,
            as_of=seen,
            at=now,
            pool=pool,
            limit=1,
            ttl_seconds=60,
            replacing=replacing,
        )

    assert await claim(s1, 1, "wrun_1") == Claim("claimed", "wrun_1")
    assert await claim(s2, 1, "wrun_2") == Claim("full"), "the pool is full"
    assert (s2, 1) not in await ledger.launches(run_id), "a refused claim records no launch"
    await ledger.release_lease(run_id, s1, 1)
    # A claim of the launched attempt finds it launched and leaves the free seat alone.
    assert await claim(s1, 1, "wrun_again") == Claim("launched", "wrun_1")
    assert await _seats(ledger, pool, now) == []
    assert await claim(s2, 1, "wrun_2") == Claim("claimed", "wrun_2")
    assert await _seats(ledger, pool, now) == [(run_id, s2, 1)]
    # Dispatching the first again waits for a seat; its renewal keeps a held one.
    assert await claim(s1, 1, "wrun_1b", replacing="wrun_1") == Claim("full")
    assert await claim(s2, 1, "wrun_2b", replacing="wrun_2") == Claim("claimed", "wrun_2b")
    assert (await ledger.launches(run_id))[(s2, 1)] == "wrun_2b"
    # Admission renews a held seat and refuses another while the pool is full.
    admit = dict(at=now, pool=pool, limit=1, ttl_seconds=60)
    assert await ledger.admit(run_id, s2, 1, **admit)
    assert not await ledger.admit(run_id, s1, 1, **admit)
    # A run's terminal state leaves its seats to their leases: its workers may still run.
    assert await ledger.append(run_id, seen, [], state="failed")
    assert await _seats(ledger, pool, now) == [(run_id, s2, 1)]
    later = now + timedelta(seconds=61)
    assert await _seats(ledger, pool, later) == []
    assert await ledger.admit(run_id, s1, 1, **{**admit, "at": later})


@pytest.mark.anyio
async def test_a_claim_blocked_on_its_pool_while_the_run_ends_records_nothing():
    """Round 2, review 4: the claim checks the run under its lock, after the pool's."""
    assert URL is not None
    import asyncio

    import psycopg

    from segmentstream.engine import orchestration
    from segmentstream.engine.ledger import POOL_LOCK_SQL
    from segmentstream.engine.runtime import Runtime

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    pool = f"pool-{uuid.uuid4().hex[:12]}"
    run_id, (step,), seen = await _run_with_steps(ledger, 1)
    holder = await psycopg.AsyncConnection.connect(URL)
    try:
        await holder.execute(POOL_LOCK_SQL, (f"pipeline_engine.pool.{pool}",))
        claiming = asyncio.create_task(
            ledger.claim_launch(
                run_id,
                step,
                1,
                "wrun_late",
                as_of=seen,
                at=datetime.now(UTC),
                pool=pool,
                limit=1,
                ttl_seconds=60,
            )
        )
        await asyncio.sleep(0.3)
        assert not claiming.done(), "the claim waits for the pool"
        runtime = Runtime(ledger, None, Graph({}))  # recording runs no step
        abandoned = await orchestration.abandon(
            runtime, run_id, "FatalError: ticks failed", coordinator=f"wrun_{run_id}"
        )
        assert abandoned is None
        await holder.rollback()
        assert await claiming == Claim("stale")
    finally:
        await holder.close()
    assert await ledger.launches(run_id) == {}
    assert await _seats(ledger, pool, datetime.now(UTC)) == []


@pytest.mark.anyio
async def test_attempts_lost_before_they_started_reach_the_partition_reads(monkeypatch):
    """A loss before start is projected as of its launch, never over a later competing start."""
    assert URL is not None
    from segmentstream.engine import orchestration
    from segmentstream.engine.runtime import Runtime

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    asset = f"bronze/t{uuid.uuid4().hex[:12]}"
    retry = RetryPolicy(1, 10.0, 10.0, False)
    graph = Graph(
        {asset: Asset(asset, "ingestion", calendar=DailyCalendar(date(2026, 1, 1)), retry=retry)}
    )
    clock = {"now": datetime(2026, 3, 1, tzinfo=UTC)}
    runtime = Runtime(ledger, None, graph, clock=lambda: clock["now"])  # recording runs no step
    step = f"{asset}@2026-01-01"

    starter = Children().coordinators

    async def run_of_one_day() -> str:
        record = await orchestration.start_run(
            runtime,
            job=None,
            assets=[asset],
            start=date(2026, 1, 1),
            end=date(2026, 1, 1),
            checks=True,
            starter=starter,
        )
        seen = len(await ledger.events(record.id))
        claim = await ledger.claim_launch(
            record.id, step, 1, f"wrun_{uuid.uuid4().hex}", as_of=seen, at=clock["now"]
        )
        assert claim.claimed
        return record.id

    # Attempt 1 ran and failed; attempt 2 was lost before it started and gave up.
    first = await run_of_one_day()
    await orchestration.record(runtime, first, StepStarted(AttemptId(step, 1), clock["now"]))
    failed = StepFailed(AttemptId(step, 1), "boom", True, clock["now"])
    assert await orchestration.record(runtime, first, failed) is None
    [held] = await ledger.partition_attempts(asset, ["2026-01-01"])
    assert (held.attempt, held.state) == (1, "retrying")
    clock["now"] += timedelta(seconds=11)
    await orchestration.record(runtime, first, StepReady(step))
    seen = len(await ledger.events(first))
    await ledger.claim_launch(first, step, 2, "wrun_two", as_of=seen, at=clock["now"])
    assert await orchestration.report_lost(runtime, first, step, 2, "gone") is not None
    [held] = await ledger.partition_attempts(asset, ["2026-01-01"])
    assert (held.run_id, held.attempt, held.state) == (first, 2, "failed")
    assert held.started_at == clock["now"]
    assert (await ledger.latest_runs([asset]))[asset].id == first

    # An older launch lost after a newer run's attempt started leaves the newer one in place.
    clock["now"] += timedelta(minutes=1)
    older = await run_of_one_day()
    clock["now"] += timedelta(minutes=1)
    newer = await run_of_one_day()
    await orchestration.record(runtime, newer, StepStarted(AttemptId(step, 1), clock["now"]))
    assert await orchestration.report_lost(runtime, older, step, 1, "gone") is not None
    [held] = await ledger.partition_attempts(asset, ["2026-01-01"])
    assert (held.run_id, held.state) == (newer, "running")


@pytest.mark.anyio
async def test_a_steps_commits_take_turns_and_a_dead_holder_frees_them():
    """Round 3, review 1: one attempt of a step commits at a time; other steps do not wait."""
    assert URL is not None
    import asyncio

    import psycopg

    from segmentstream.engine.ledger import PUBLISH_LOCK_SQL

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    run_id, (first, second), seen = await _run_with_steps(ledger, 2)
    order: list[str] = []
    release = asyncio.Event()

    async def commit(name: str, step: str, hold: bool = False) -> None:
        async with ledger.publishing(run_id, step) as log:
            assert (await log.run_state()).seq == seen
            order.append(f"{name} in")
            if hold:
                await release.wait()
            order.append(f"{name} out")

    holder = asyncio.create_task(commit("a", first, hold=True))
    while "a in" not in order:
        await asyncio.sleep(0.01)
    waiter = asyncio.create_task(commit("b", first))
    await commit("c", second)  # another step's commit does not wait
    await asyncio.sleep(0.2)
    assert order == ["a in", "c in", "c out"] and not waiter.done()
    release.set()
    await asyncio.gather(holder, waiter)
    assert order[3:] == ["a out", "b in", "b out"]

    # A holder that dies mid-commit drops its connection, and the lock with it.
    dying = await psycopg.AsyncConnection.connect(URL)
    await dying.execute(PUBLISH_LOCK_SQL, (f"pipeline_engine.publish.{run_id}.{first}",))
    after = asyncio.create_task(commit("d", first))
    await asyncio.sleep(0.2)
    assert not after.done()
    await dying.close()
    await asyncio.wait_for(after, 5)


@pytest.mark.anyio
async def test_two_recovery_claims_of_one_attempt_swap_its_workflow_once():
    """Round 3, review 2: each claim swaps the workflow it saw; only one can."""
    assert URL is not None
    import asyncio

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    pool = f"pool-{uuid.uuid4().hex[:12]}"
    run_id, (step,), seen = await _run_with_steps(ledger, 1)
    options = dict(as_of=seen, pool=pool, limit=1, ttl_seconds=60)
    first = await ledger.claim_launch(run_id, step, 1, "wrun_c", at=datetime.now(UTC), **options)
    assert first.claimed
    claims = await asyncio.gather(
        *(
            ledger.claim_launch(
                run_id, step, 1, child, at=datetime.now(UTC), replacing="wrun_c", **options
            )
            for child in ("wrun_a", "wrun_b")
        )
    )
    winners = [claim for claim in claims if claim.claimed]
    assert len(winners) == 1 and sorted(claim.outcome for claim in claims) == ["claimed", "stale"]
    assert await ledger.launches(run_id) == {(step, 1): winners[0].workflow_run_id}
    late = await ledger.claim_launch(
        run_id, step, 1, "wrun_d", at=datetime.now(UTC), replacing="wrun_c", **options
    )
    assert late == Claim("stale")


class _CommittingRunner:
    """Commits its attempt into one target inside the publish fence, held while told to."""

    def __init__(self) -> None:
        import asyncio

        self.holds: dict[tuple[str, int], asyncio.Event] = {}
        self.committing: set[tuple[str, int]] = set()
        self.target: dict[str, int] = {}
        self.writes: list[tuple[str, int]] = []

    async def run(self, request):
        from segmentstream.engine.runner import StepOutcome

        key = (request.step.id, request.attempt)
        async with request.publish(TARGET):
            self.committing.add(key)
            if key in self.holds:
                await self.holds[key].wait()
            self.target[request.step.id] = request.attempt
            self.writes.append(key)
        return StepOutcome((Output(request.step.asset, "acme.t", 1),))


async def _engine_run(
    ledger: PostgresLedger, runner, clock: dict, retry: RetryPolicy = RetryPolicy(0)
) -> tuple:
    from segmentstream.engine import orchestration
    from segmentstream.engine.runtime import Runtime

    asset = f"bronze/t{uuid.uuid4().hex[:12]}"
    graph = Graph(
        {asset: Asset(asset, "ingestion", calendar=DailyCalendar(date(2026, 1, 1)), retry=retry)}
    )
    fake = Children()
    runtime = Runtime(ledger, runner, graph, clock=lambda: clock["now"], workflow_status=fake)
    starter = fake.coordinators

    record = await orchestration.start_run(
        runtime,
        job=None,
        assets=[asset],
        start=date(2026, 1, 1),
        end=date(2026, 1, 1),
        checks=True,
        starter=starter,
    )
    return runtime, fake, record.id, f"{asset}@2026-01-01"


@pytest.mark.anyio
async def test_recovered_by_two_ticks_on_postgres_the_attempt_runs_once_and_the_run_succeeds():
    """Round 3, review 2 on Postgres: a zero-retry run is not failed by a second recovery."""
    assert URL is not None
    import asyncio

    from segmentstream.engine import orchestration

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    clock = {"now": datetime(2026, 3, 1, tzinfo=UTC)}
    runtime, fake, run_id, step = await _engine_run(ledger, _CommittingRunner(), clock)
    await orchestration.advance(runtime, run_id, launcher=fake)
    fake.status[fake.child(step, 1)] = "completed"
    ticks = await asyncio.gather(
        orchestration.advance(runtime, run_id, launcher=fake),
        orchestration.advance(runtime, run_id, launcher=fake),
    )
    assert sorted(len(tick.redispatched) for tick in ticks) == [0, 1]
    assert len(fake.dispatched) == 2
    assert await orchestration.execute_attempt(runtime, run_id, step, 1) is not None
    tick = await orchestration.advance(runtime, run_id, launcher=fake)
    assert (tick.state, tick.lost) == ("succeeded", ())


@pytest.mark.anyio
async def test_on_postgres_the_newest_attempts_commit_is_the_last():
    """Round 3, review 1 on Postgres: a stale commit in progress finishes before the newer one."""
    assert URL is not None
    import asyncio

    from segmentstream.engine import orchestration

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    clock = {"now": datetime(2026, 3, 1, tzinfo=UTC)}
    runner = _CommittingRunner()
    runtime, fake, run_id, step = await _engine_run(
        ledger, runner, clock, RetryPolicy(1, 1.0, 1.0, False)
    )
    runner.holds[(step, 1)] = asyncio.Event()
    await orchestration.advance(runtime, run_id, launcher=fake)
    first = asyncio.create_task(orchestration.execute_attempt(runtime, run_id, step, 1))
    while (step, 1) not in runner.committing:
        await asyncio.sleep(0.01)
    assert await orchestration.report_lost(runtime, run_id, step, 1, "stalled") is not None
    clock["now"] += timedelta(seconds=2)
    await orchestration.advance(runtime, run_id, launcher=fake)
    second = asyncio.create_task(orchestration.execute_attempt(runtime, run_id, step, 2))
    await asyncio.sleep(0.3)
    assert not second.done() and runner.writes == []
    runner.holds[(step, 1)].set()
    assert await first is None
    assert (await second).outcome == "succeeded"
    assert (runner.target, runner.writes) == ({step: 2}, [(step, 1), (step, 2)])


def _deployed_role_url() -> str:
    """The test database as the deployed role meets it: short statement, lock and idle limits.

    The role's limits are 30 s, 5 s and 60 s; scaled down to 1 s, 0.5 s and 1 s here so each
    can be exceeded in a test. The ledger must lift them for its own transactions alone.
    """
    from psycopg.conninfo import make_conninfo

    assert URL is not None
    limits = (
        "-c statement_timeout=1s -c lock_timeout=500ms -c idle_in_transaction_session_timeout=1s"
    )
    return make_conninfo(URL, options=limits)


@pytest.mark.anyio
async def test_under_the_roles_limits_a_commit_holds_its_lock_and_a_sibling_waits():
    """Round 4, review 1: idle through a commit past the role's limits, and waited on past them."""
    assert URL is not None
    import asyncio

    ledger = PostgresLedger(_deployed_role_url())
    await PostgresLedger(URL).migrate()
    run_id, (step,), seen = await _run_with_steps(PostgresLedger(URL), 1)
    order: list[str] = []

    async def holder() -> None:
        async with ledger.publishing(run_id, step) as log:
            order.append("holder in")
            await asyncio.sleep(2.5)  # idle in its transaction past the role's 1 s
            assert (await log.run_state()).seq == seen, "its transaction, and lock, are still there"
            order.append("holder out")

    async def sibling() -> None:
        while "holder in" not in order:
            await asyncio.sleep(0.01)
        async with ledger.publishing(run_id, step):  # waits past the role's 0.5 s and 1 s
            order.append("sibling in")

    await asyncio.gather(holder(), sibling())
    assert order == ["holder in", "holder out", "sibling in"]
    # Every other transaction keeps the role's limits.
    connection = await ledger._connect()
    async with connection:
        cursor = await connection.execute("SHOW lock_timeout")
        assert (await cursor.fetchone())[0] == "500ms"


@pytest.mark.anyio
async def test_under_the_roles_limits_writers_and_claims_wait_behind_a_slow_one():
    """A writer or claim queued behind siblings for longer than the role's lock limit waits."""
    assert URL is not None
    import asyncio

    from segmentstream.engine import orchestration
    from segmentstream.engine.ledger import POOL_LOCK_SQL
    from segmentstream.engine.runtime import Runtime

    ledger = PostgresLedger(_deployed_role_url())
    await PostgresLedger(URL).migrate()
    run_id, (step,), seen = await _run_with_steps(PostgresLedger(URL), 1)
    runtime = Runtime(ledger, None, Graph({}))  # recording runs no step
    async with ledger.exclusive(run_id) as log:
        writer = asyncio.create_task(
            orchestration.record(
                runtime, run_id, StepStarted(AttemptId(step, 1), datetime.now(UTC))
            )
        )
        # A busy writer holds the run's lock for 2 s, past the role's lock and statement limits.
        await log._connection.execute("SELECT pg_sleep(2)")
    assert await writer is None
    pool = f"pool-{uuid.uuid4().hex[:12]}"
    import psycopg

    holder = await psycopg.AsyncConnection.connect(URL)
    try:
        await holder.execute(POOL_LOCK_SQL, (f"pipeline_engine.pool.{pool}",))
        claiming = asyncio.create_task(
            ledger.claim_launch(
                run_id,
                f"{step}-other",
                1,
                "wrun_waits",
                as_of=seen + 1,
                at=datetime.now(UTC),
                pool=pool,
                limit=2,
                ttl_seconds=60,
            )
        )
        admitting = asyncio.create_task(
            ledger.admit(run_id, step, 1, at=datetime.now(UTC), pool=pool, limit=2, ttl_seconds=60)
        )
        await asyncio.sleep(2)
        await holder.rollback()
        assert (await claiming).claimed and await admitting
    finally:
        await holder.close()


@pytest.mark.anyio
async def test_on_postgres_a_job_that_outlived_its_worker_delays_the_next_commit():
    """Round 4, review 2 on Postgres: the recorded job survives the lock, and is waited for."""
    assert URL is not None
    import asyncio

    from segmentstream.engine import orchestration

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    clock = {"now": datetime(2026, 3, 1, tzinfo=UTC)}
    # Its own table: attempt 1's seat stays held past this test, as its job may still run.
    target = f"ss-test-workspace.bronze.t{uuid.uuid4().hex[:12]}"

    class Warehouse:
        def __init__(self) -> None:
            self.done: dict[str, asyncio.Event] = {}
            self.held: set[str] = set()
            self.target: dict[str, int] = {}
            self.submitted: list[str] = []
            self.writes: dict[str, tuple[str, int]] = {}

        def finish(self, job_id: str) -> None:
            step_id, attempt = self.writes.pop(job_id)
            self.target[step_id] = attempt
            self.done[job_id].set()

    warehouse = Warehouse()

    class Runner:
        submitting: set[tuple[str, int]] = set()

        async def run(self, request):
            from segmentstream.engine.runner import StepOutcome

            async with request.publish(target) as publication:
                for job_id, _location in publication.prior:
                    if job_id in warehouse.done:
                        await warehouse.done[job_id].wait()
                job_id = await publication.next_id("EU")
                warehouse.done[job_id] = asyncio.Event()
                warehouse.submitted.append(job_id)
                warehouse.writes[job_id] = (request.step.id, request.attempt)
                self.submitting.add((request.step.id, request.attempt))
                if job_id not in warehouse.held:
                    warehouse.finish(job_id)
                await warehouse.done[job_id].wait()
                publication.ended(job_id)
            return StepOutcome((Output(request.step.asset, "acme.t", 1),))

    runner = Runner()
    runtime, fake, run_id, step = await _engine_run(
        ledger, runner, clock, RetryPolicy(1, 1.0, 1.0, False)
    )
    await orchestration.advance(runtime, run_id, launcher=fake)
    surviving = orchestration.publish_job_id(run_id, step, 1, 0)
    warehouse.held.add(surviving)
    first = asyncio.create_task(orchestration.execute_attempt(runtime, run_id, step, 1))
    while (step, 1) not in runner.submitting:
        await asyncio.sleep(0.01)
    first.cancel()  # the worker stops at the function limit; the database frees its lock
    with pytest.raises(asyncio.CancelledError):
        await first
    await orchestration.report_lost(runtime, run_id, step, 1, "function stopped")
    clock["now"] += timedelta(seconds=2)
    await orchestration.advance(runtime, run_id, launcher=fake)
    second = asyncio.create_task(orchestration.execute_attempt(runtime, run_id, step, 2))
    await asyncio.sleep(0.5)
    assert not second.done() and warehouse.submitted == [surviving]
    warehouse.finish(surviving)
    assert (await second).outcome == "succeeded"
    newer = orchestration.publish_job_id(run_id, step, 2, 0)
    assert warehouse.submitted == [surviving, newer] and warehouse.target == {step: 2}
    async with ledger.publishing(run_id, step) as log:
        assert await log.publish_jobs() == [(1, surviving, "EU"), (2, newer, "EU")]


@pytest.mark.anyio
async def test_on_postgres_a_dropped_lock_connection_authorizes_no_later_registration():
    """Round 5, finding 1: entering the fence earlier never authorizes a later registration.

    Attempt 1 enters publication and pauses; its lock connection drops, so the lock is gone.
    The run moves on to attempt 2, which publishes and commits. Attempt 1 resumes: it registers
    nothing and submits nothing, since registration runs on the lock's own connection.
    """
    assert URL is not None
    import asyncio

    import psycopg

    from segmentstream.engine import orchestration
    from segmentstream.engine.runner import StepOutcome

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    clock = {"now": datetime(2026, 3, 1, tzinfo=UTC)}
    entered, resume = asyncio.Event(), asyncio.Event()
    submitted: list[tuple[int, str]] = []

    class Runner:
        async def run(self, request):
            async with request.publish(TARGET) as publication:
                if request.attempt == 1:
                    entered.set()
                    await resume.wait()
                job_id = await publication.next_id("EU")
                submitted.append((request.attempt, job_id))
                publication.ended(job_id)
            return StepOutcome((Output(request.step.asset, "acme.t", 1),))

    runtime, fake, run_id, step = await _engine_run(
        ledger, Runner(), clock, RetryPolicy(1, 1.0, 1.0, False)
    )
    await orchestration.advance(runtime, run_id, launcher=fake)
    first = asyncio.create_task(orchestration.execute_attempt(runtime, run_id, step, 1))
    await entered.wait()
    key = f"pipeline_engine.publish.{run_id}.{step}"
    async with await psycopg.AsyncConnection.connect(URL, autocommit=True) as admin:
        cursor = await admin.execute(
            "SELECT pid FROM pg_locks WHERE locktype = 'advisory' AND granted "
            "AND classid = ((hashtextextended(%s, 0) >> 32) & 4294967295)::oid "
            "AND objid = (hashtextextended(%s, 0) & 4294967295)::oid",
            (key, key),
        )
        (holder,) = await cursor.fetchone()
        await admin.execute("SELECT pg_terminate_backend(%s)", (holder,))
    await orchestration.report_lost(runtime, run_id, step, 1, "lock connection dropped")
    clock["now"] += timedelta(seconds=2)
    await orchestration.advance(runtime, run_id, launcher=fake)
    second = await orchestration.execute_attempt(runtime, run_id, step, 2)
    assert second is not None and second.outcome == "succeeded"
    newer = orchestration.publish_job_id(run_id, step, 2, 0)
    assert submitted == [(2, newer)]
    resume.set()
    assert await first is None, "the superseded attempt records nothing"
    assert submitted == [(2, newer)], "attempt 1 submitted nothing"
    async with ledger.publishing(run_id, step) as handle:
        assert await handle.publish_jobs() == [(2, newer, "EU")], "and registered nothing"


@pytest.mark.anyio
async def test_on_postgres_registration_judges_the_run_afresh_on_the_lock_connection():
    """A live lock is no licence either: a registration refused by a fresh read writes nothing."""
    assert URL is not None
    from segmentstream.engine import orchestration

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    run_id, (step,), _ = await _run_with_steps(ledger, 1)
    async with ledger.publishing(run_id, step) as handle:
        at = datetime(2026, 3, 1, tzinfo=UTC)
        job = orchestration.publish_job_id(run_id, step, 1, 0)
        assert not await handle.register_job(1, 0, job, "EU", at, lambda events: False)
        assert await handle.publish_jobs() == []
        assert await handle.register_job(1, 0, job, "EU", at, lambda events: True)
        assert await handle.publish_jobs() == [(1, job, "EU")]


class _TableRunner:
    """Pulls at once with every other step, then commits into ``target`` inside the fence."""

    def __init__(self, target: str, steps: int = 1, *, commit_seconds: float = 0.01) -> None:
        import asyncio

        self.target = target
        self.commit_seconds = commit_seconds
        self.pulls = asyncio.Barrier(steps)
        self.holds: dict[str, asyncio.Event] = {}
        self.committing: set[str] = set()
        self.most = 0
        self.commits: list[str] = []

    async def run(self, request):
        import asyncio

        from segmentstream.engine.runner import StepOutcome

        await self.pulls.wait()
        async with request.publish(self.target):
            self.committing.add(request.step.id)
            self.most = max(self.most, len(self.committing))
            if request.step.id in self.holds:
                await self.holds[request.step.id].wait()
            await asyncio.sleep(self.commit_seconds)
            self.committing.discard(request.step.id)
            self.commits.append(request.step.id)
        return StepOutcome((Output(request.step.asset, self.target, 1),))


async def _table_run(ledger: PostgresLedger, runner, clock: dict, days: int, **options) -> tuple:
    """A run of ``days`` day steps of one ingestion, each launched; its runtime and steps."""
    from segmentstream.engine import orchestration
    from segmentstream.engine.runtime import Runtime

    asset = f"bronze/t{uuid.uuid4().hex[:12]}"
    graph = Graph({asset: Asset(asset, "ingestion", calendar=DailyCalendar(date(2025, 11, 1)))})
    fake = Children()
    runtime = Runtime(
        ledger, runner, graph, clock=lambda: clock["now"], workflow_status=fake, **options
    )
    starter = fake.coordinators

    record = await orchestration.start_run(
        runtime,
        job=None,
        assets=[asset],
        start=date(2025, 12, 1),
        end=date(2025, 12, 1) + timedelta(days=days - 1),
        checks=False,
        starter=starter,
    )
    tick = await orchestration.advance(runtime, record.id, launcher=fake)
    assert len(tick.launched) == days
    return runtime, fake, record.id, tick.launched


async def _live_publication_seats(pool: str, at: datetime) -> list[tuple[str, str, int]]:
    import psycopg

    assert URL is not None
    async with await psycopg.AsyncConnection.connect(URL) as connection:
        cursor = await connection.execute(
            "SELECT run_id, step_id, attempt FROM pipeline_engine.publication_leases "
            "WHERE pool = %s AND expires_at > %s",
            (pool, at),
        )
        return [(str(r), str(s), int(a)) for r, s, a in await cursor.fetchall()]


@pytest.mark.anyio
async def test_on_postgres_38_concurrent_publications_on_one_table_never_exceed_its_bound():
    """The live 30-day backfill on Postgres: every pull at once, ten commits at a time."""
    assert URL is not None
    import asyncio

    from segmentstream.engine import orchestration

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    clock = {"now": datetime(2026, 3, 1, tzinfo=UTC)}
    target = f"ss-test-workspace.bronze.t{uuid.uuid4().hex[:12]}"
    pool = orchestration.publication_pool(target)
    runner = _TableRunner(target, 38, commit_seconds=0.3)
    runtime, fake, run_id, steps = await _table_run(
        ledger, runner, clock, 38, publication_poll_seconds=0.02
    )
    held: list[int] = []
    done = asyncio.Event()

    async def sample() -> None:
        # The seats the database holds for the table, while the commits run.
        while not done.is_set():
            held.append(len(await _live_publication_seats(pool, clock["now"])))
            await asyncio.sleep(0.02)

    sampler = asyncio.create_task(sample())
    async with asyncio.timeout(120):
        reports = await asyncio.gather(
            *(orchestration.execute_attempt(runtime, run_id, step, 1) for step in steps)
        )
    done.set()
    await sampler
    assert [report.outcome for report in reports] == ["succeeded"] * 38
    assert runner.most == runtime.table_publication_limit == 10
    assert max(held) == 10, held
    assert sorted(runner.commits) == sorted(steps)
    assert await _live_publication_seats(pool, clock["now"]) == [], "no seat leaks"
    assert (await orchestration.advance(runtime, run_id, launcher=fake)).state == "succeeded"


@pytest.mark.anyio
async def test_on_postgres_a_worker_stopped_mid_commit_frees_its_seat_only_by_expiry():
    assert URL is not None
    import asyncio

    from segmentstream.engine import orchestration

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    clock = {"now": datetime(2026, 3, 1, tzinfo=UTC)}
    target = f"ss-test-workspace.bronze.t{uuid.uuid4().hex[:12]}"
    pool = orchestration.publication_pool(target)
    runner = _TableRunner(target)
    options = dict(lease_seconds=60.0, table_publication_limit=1, publication_poll_seconds=0.01)
    runtime, _, dying, [day] = await _table_run(ledger, runner, clock, 1, **options)
    runner.holds[day] = asyncio.Event()
    worker = asyncio.create_task(orchestration.execute_attempt(runtime, dying, day, 1))
    async with asyncio.timeout(10):
        while day not in runner.committing:
            await asyncio.sleep(0.01)
    worker.cancel()  # the function limit, in the middle of the commit
    with pytest.raises(asyncio.CancelledError):
        await worker
    assert await _live_publication_seats(pool, clock["now"]) == [(dying, day, 1)]
    await orchestration.report_lost(runtime, dying, day, 1, "function stopped")
    coordinator = (await ledger.get_run(dying)).workflow_run_id
    assert (
        await orchestration.abandon(runtime, dying, "coordinator gave up", coordinator=coordinator)
        is None
    )
    assert await _live_publication_seats(pool, clock["now"]) == [(dying, day, 1)]

    other_runtime, _, other, [other_day] = await _table_run(ledger, runner, clock, 1, **options)
    waiting = asyncio.create_task(orchestration.execute_attempt(other_runtime, other, other_day, 1))
    await asyncio.sleep(0.3)
    assert not waiting.done() and runner.commits == [], "it waits for the dead worker's seat"
    clock["now"] += timedelta(seconds=61)
    report = await asyncio.wait_for(waiting, 10)
    assert report is not None and report.outcome == "succeeded"
    assert await _live_publication_seats(pool, clock["now"]) == []


def _warehouse_runner(client, target: str):
    """The in-memory suite's runner: commits through the warehouse's own job submission."""
    from test_engine_orchestration import WarehouseRunner

    return WarehouseRunner(client, target)


@pytest.mark.anyio
@pytest.mark.parametrize("fault", COMMIT_FAULTS.keys())
async def test_on_postgres_a_failed_commit_frees_its_seat_only_when_its_job_ended(fault):
    """Review of #1128, P2, on Postgres: a job BigQuery may still run keeps its seat."""
    assert URL is not None
    from test_warehouse_publication import FaultyClient

    from segmentstream.engine import orchestration

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    clock = {"now": datetime(2026, 3, 1, tzinfo=UTC)}
    target = f"ss-test-workspace.bronze.t{uuid.uuid4().hex[:12]}"
    runner = _warehouse_runner(FaultyClient(fault), target)
    runtime, _, run_id, [day] = await _table_run(ledger, runner, clock, 1, lease_seconds=60.0)
    report = await orchestration.execute_attempt(runtime, run_id, day, 1)
    assert report is not None and report.outcome == "failed"
    held = await _live_publication_seats(orchestration.publication_pool(target), clock["now"])
    assert held == ([] if COMMIT_FAULTS[fault] else [(run_id, day, 1)])


@pytest.mark.anyio
async def test_on_postgres_a_seat_kept_for_a_running_job_is_reclaimed_once_it_expires():
    assert URL is not None
    import asyncio

    from test_warehouse_publication import FaultyClient

    from segmentstream.engine import orchestration

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    clock = {"now": datetime(2026, 3, 1, tzinfo=UTC)}
    target = f"ss-test-workspace.bronze.t{uuid.uuid4().hex[:12]}"
    pool = orchestration.publication_pool(target)
    client = FaultyClient("polling")
    runner = _warehouse_runner(client, target)
    options = dict(lease_seconds=60.0, table_publication_limit=1, publication_poll_seconds=0.01)
    runtime, _, polled, [day] = await _table_run(ledger, runner, clock, 1, **options)
    report = await orchestration.execute_attempt(runtime, polled, day, 1)
    assert report is not None and report.outcome == "failed"
    assert await _live_publication_seats(pool, clock["now"]) == [(polled, day, 1)]

    other_runtime, _, other, [other_day] = await _table_run(ledger, runner, clock, 1, **options)
    waiting = asyncio.create_task(orchestration.execute_attempt(other_runtime, other, other_day, 1))
    await asyncio.sleep(0.3)
    assert not waiting.done() and len(client.submitted) == 1, "the bound counts the running job"
    client.finish()
    clock["now"] += timedelta(seconds=61)
    report = await asyncio.wait_for(waiting, 10)
    assert report is not None and report.outcome == "succeeded"
    assert await _live_publication_seats(pool, clock["now"]) == []


@pytest.mark.anyio
async def test_on_postgres_a_refused_retry_of_an_accepted_insert_keeps_the_seat():
    """Review of #1128, round 2, on Postgres: the 403 answers a retry of an accepted insert."""
    assert URL is not None
    import asyncio

    from test_warehouse_publication import RetriedInsert

    from segmentstream.engine import orchestration

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    clock = {"now": datetime(2026, 3, 1, tzinfo=UTC)}
    target = f"ss-test-workspace.bronze.t{uuid.uuid4().hex[:12]}"
    bigquery_api = RetriedInsert()
    runner = _warehouse_runner(bigquery_api.client(), target)
    runtime, _, run_id, [day] = await _table_run(ledger, runner, clock, 1, lease_seconds=60.0)
    worker = asyncio.create_task(orchestration.execute_attempt(runtime, run_id, day, 1))
    async with asyncio.timeout(10):
        while bigquery_api.polls < 2:
            await asyncio.sleep(0.01)
    assert len(bigquery_api.inserts) == 2 and len(set(bigquery_api.inserts)) == 1
    pool = orchestration.publication_pool(target)
    assert not worker.done(), "the worker waits on the running job"
    assert await _live_publication_seats(pool, clock["now"]) == [(run_id, day, 1)]
    bigquery_api.finish()
    report = await asyncio.wait_for(worker, 10)
    assert report is not None and report.outcome == "succeeded"
    assert await _live_publication_seats(pool, clock["now"]) == []


# ---- a run's state: its snapshot and the events after it -------------------------------------


async def _snapshot_seq(run_id: str) -> int | None:
    import psycopg

    assert URL is not None
    async with await psycopg.AsyncConnection.connect(URL) as connection:
        cursor = await connection.execute(
            "SELECT seq FROM pipeline_engine.run_snapshots WHERE run_id = %s", (run_id,)
        )
        row = await cursor.fetchone()
    return None if row is None else int(row[0])


@pytest.mark.anyio
async def test_each_append_writes_the_snapshot_its_reads_fold_the_tail_onto():
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    run_id, (first, second, third), seen = await _run_with_steps(ledger, 3)
    assert await _snapshot_seq(run_id) == seen, "written with the run"
    async with ledger.exclusive(run_id) as log:
        run = await log.run_state()
        started = StepStarted(AttemptId(first, 1), datetime.now(UTC))
        run.apply(started)
        assert await log.append(seen, [started], snapshot=run)
    assert await _snapshot_seq(run_id) == seen + 1
    # A writer that leaves the snapshot where it was, as a release before snapshots does: the
    # reader folds the longer tail onto it.
    later = StepStarted(AttemptId(second, 1), datetime.now(UTC))
    assert await ledger.append(run_id, seen + 1, [later])
    assert await _snapshot_seq(run_id) == seen + 1
    whole = Run.replay(run_id, await ledger.events(run_id))
    assert await ledger.run_state(run_id) == whole and whole.seq == seen + 2
    # A snapshot whose seq is not the log's length after the append is refused, and nothing
    # is appended.
    with pytest.raises(ValueError, match="snapshot"):
        await ledger.append(
            run_id, seen + 2, [StepStarted(AttemptId(third, 1), datetime.now(UTC))], snapshot=whole
        )
    assert len(await ledger.events(run_id)) == seen + 2


@pytest.mark.anyio
async def test_a_run_recorded_before_the_snapshot_table_is_adopted_by_its_next_append():
    """The upgrade adds the table under the migration lock; an older run has no snapshot, is
    folded from its whole log, and gets one with its next append."""
    import psycopg

    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    run_id, (step,), seen = await _run_with_steps(ledger, 1)
    async with await psycopg.AsyncConnection.connect(URL) as connection:
        await connection.execute("DROP TABLE pipeline_engine.run_snapshots")
    await ledger.migrate()
    await ledger.migrate()  # idempotent
    assert await _snapshot_seq(run_id) is None
    log = await ledger.events(run_id)
    assert await ledger.run_state(run_id) == Run.replay(run_id, log)
    rt = SimpleNamespace(ledger=ledger, clock=lambda: datetime.now(UTC))
    assert (
        await orchestration.record(rt, run_id, StepStarted(AttemptId(step, 1), rt.clock())) is None
    )
    assert await _snapshot_seq(run_id) == seen + 1
    assert await ledger.run_state(run_id) == Run.replay(run_id, await ledger.events(run_id))


class _CountingLedger(PostgresLedger):
    """Counts the statements its connections execute."""

    def __init__(self, url: str) -> None:
        super().__init__(url)
        self.statements: list[str] = []

    async def _connect(self):  # type: ignore[override]
        connection = await super()._connect()
        execute = connection.execute

        async def counted(query, params=None, **options):
            self.statements.append(" ".join(str(query).split())[:60])
            return await execute(query, params, **options)

        connection.execute = counted  # type: ignore[method-assign]
        return connection


@pytest.mark.anyio
async def test_creating_a_run_of_two_thousand_steps_takes_a_few_statements():
    """Live, a 2,000-step start outlived the platform's 20-second forwarding timeout: it read every
    materialization and inserted its first events one by one."""
    assert URL is not None
    await PostgresLedger(URL).migrate()
    ledger = _CountingLedger(URL)
    asset = f"bronze/w{uuid.uuid4().hex[:12]}"
    calendar = DailyCalendar(date(2020, 1, 1))
    graph = Graph({asset: Asset(asset, "ingestion", calendar=calendar)})
    rt = SimpleNamespace(
        ledger=ledger, graph=graph, clock=lambda: datetime(2026, 11, 9, tzinfo=UTC)
    )
    starter = Children().coordinators
    end = date(2020, 1, 1) + timedelta(days=MAX_STEPS_PER_RUN - 1)
    record = await orchestration.start_run(
        rt, job=None, assets=[asset], start=date(2020, 1, 1), end=end, checks=True, starter=starter
    )
    assert record.steps == MAX_STEPS_PER_RUN
    inserts = [statement for statement in ledger.statements if statement.startswith("INSERT")]
    assert len(inserts) == 3, inserts  # the run, its first 2,001 events, their snapshot
    assert len(ledger.statements) == 3, "and the selection consults no materialization"
    events = await ledger.events(record.id)
    assert len(events) == MAX_STEPS_PER_RUN + 1
    assert await ledger.run_state(record.id) == Run.replay(record.id, events)
    assert await _snapshot_seq(record.id) == len(events)


@pytest.mark.anyio
async def test_a_wide_run_of_maximal_failures_still_appends_and_cancels():
    """Review of #1148: 1,999 failures with 134,319-byte errors fit in the log one by one, then
    the next append's snapshot passed Postgres's limit on a jsonb value, and every append,
    cancellation included, rolled back. An event's error is cut to its bound as it is made, so
    the log's events and the snapshot stay small."""
    import psycopg

    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    asset = f"bronze/f{uuid.uuid4().hex[:12]}"
    retry = RetryPolicy(1, 3_600.0, 3_600.0, False)
    graph = Graph(
        {asset: Asset(asset, "ingestion", calendar=DailyCalendar(date(2020, 1, 1)), retry=retry)}
    )
    at = datetime(2026, 11, 9, tzinfo=UTC)
    rt = SimpleNamespace(ledger=ledger, graph=graph, clock=lambda: at)
    end = date(2020, 1, 1) + timedelta(days=MAX_STEPS_PER_RUN - 1)
    record = await orchestration.start_run(
        rt,
        job=None,
        assets=[asset],
        start=date(2020, 1, 1),
        end=end,
        checks=True,
        starter=Children().coordinators,
    )
    error = "x" * 134_319
    async with ledger.exclusive(record.id) as log:
        run = await log.run_state()
        steps = list(run.steps)
        failures = [
            event
            for step_id in steps[:-1]
            for event in (
                StepStarted(AttemptId(step_id, 1), at),
                StepFailed(AttemptId(step_id, 1), error, True, at),
            )
        ]
        seq = run.seq
        accepted, rejection, _ = orchestration._apply(run, failures)
        assert rejection is None and len(accepted) == 3 * (MAX_STEPS_PER_RUN - 1)
        assert await log.append(seq, accepted, snapshot=run)
    last = AttemptId(steps[-1], 1)
    assert await orchestration.record(rt, record.id, StepStarted(last, at)) is None
    assert await orchestration.record(rt, record.id, StepFailed(last, error, True, at)) is None
    assert await orchestration.cancel(rt, record.id) is None
    async with await psycopg.AsyncConnection.connect(URL) as connection:
        cursor = await connection.execute(
            "SELECT max(length(event ->> 'error')) FROM pipeline_engine.run_events "
            "WHERE run_id = %s",
            (record.id,),
        )
        longest = (await cursor.fetchone())[0]
        cursor = await connection.execute(
            "SELECT seq, length(snapshot::text) FROM pipeline_engine.run_snapshots "
            "WHERE run_id = %s",
            (record.id,),
        )
        snapshot_seq, snapshot_size = await cursor.fetchone()
    run = await ledger.run_state(record.id)
    assert longest == MAX_ERROR_CHARS and run.state.value == "cancelled"
    assert snapshot_seq == run.seq and snapshot_size < MAX_STEPS_PER_RUN * (MAX_ERROR_CHARS + 300)
    assert run == Run.replay(record.id, await ledger.events(record.id))


@pytest.mark.anyio
async def test_a_ready_step_with_room_never_waits_behind_steps_in_full_pools_on_postgres():
    """Review of #1148, round 3, on Postgres: the pools' refusals come from its seat counts."""
    from test_engine_orchestration import full_pools_graph, ready_behind_full_pools

    from segmentstream.engine.runtime import Runtime

    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    prefix = f"r{uuid.uuid4().hex[:8]}"
    runtime = Runtime(
        ledger,
        None,  # type: ignore[arg-type]
        full_pools_graph(prefix),
        tick_seconds=6.0,
        clock=lambda: datetime.now(UTC),
        workflow_status=Children(),
    )
    ticks = await ready_behind_full_pools(runtime)
    tail = f"bronze/{prefix}z"
    assert ticks == [((), tail, True, 1.0), ((tail,), None, False, 2.0)]


@pytest.mark.anyio
@pytest.mark.parametrize(("interval", "wake_after"), [(1.0, 1.0), (15.0, 16.0)])
async def test_the_coordinator_gives_the_launches_the_budget_after_every_round_on_postgres(
    interval, wake_after
):
    """Review of #1148, round 4, on Postgres: wake-ups as long as the interval, and longer."""
    from test_engine_orchestration import (
        coordinated,
        engine,
        launched_after_one_round,
        pending_behind_a_round,
        wide_graph,
    )

    assert URL is not None
    runtime = engine(wide_graph(), tick_seconds=interval)
    runtime.ledger = PostgresLedger(URL)
    await runtime.ledger.migrate()
    record, launch, last = await pending_behind_a_round(runtime)
    ticks = await coordinated(runtime, record, launch, wake_after=wake_after)
    launched_after_one_round(ticks, last)


# ---- attempts that run as legs ----------------------------------------------------------------


async def _publication_expiry(run_id: str, step_id: str, attempt: int) -> datetime | None:
    import psycopg

    assert URL is not None
    async with await psycopg.AsyncConnection.connect(URL) as connection:
        cursor = await connection.execute(
            "SELECT expires_at FROM pipeline_engine.publication_leases "
            "WHERE run_id = %s AND step_id = %s AND attempt = %s",
            (run_id, step_id, attempt),
        )
        row = await cursor.fetchone()
    return None if row is None else row[0]


@pytest.mark.anyio
async def test_on_postgres_a_publication_seat_is_renewed_only_while_it_lives():
    assert URL is not None
    ledger = PostgresLedger(URL)
    await ledger.migrate()
    run_id, step = str(uuid.uuid4()), "bronze/a@2026-01-01"
    pool = f"table:ss-test-workspace.bronze.t{uuid.uuid4().hex[:12]}"
    at = datetime(2026, 3, 1, tzinfo=UTC)
    options = dict(pool=pool, limit=1, ttl_seconds=900.0)
    assert await ledger.seat_publication(run_id, step, 1, at=at, **options)
    later = at + timedelta(seconds=600)
    assert await ledger.renew_publication(run_id, step, 1, at=later, ttl_seconds=900.0)
    assert await _publication_expiry(run_id, step, 1) == later + timedelta(seconds=900)
    gone = later + timedelta(seconds=901)
    assert not await ledger.renew_publication(run_id, step, 1, at=gone, ttl_seconds=900.0)
    assert await _publication_expiry(run_id, step, 1) == later + timedelta(seconds=900)
    assert not await ledger.renew_publication(run_id, step, 2, at=later, ttl_seconds=900.0)
    assert await _publication_expiry(run_id, step, 2) is None, "a renewal never takes a seat"
    await ledger.release_publication(run_id, step, 1)


class _LegCommitter:
    """Commits across two legs: leg 1 submits its job and its budget ends while it waits; leg 2
    asks for the job's id again, as a replay does, and reports it ended."""

    def __init__(self, target: str) -> None:
        self.target = target
        self.ids: list[tuple[int, str]] = []
        self.prior: list[tuple] = []

    async def run(self, request):
        from segmentstream.engine.runner import Carried, LegEnded, StepOutcome

        try:
            async with request.publish(self.target) as publication:
                self.prior.append(publication.prior)
                job_id = await publication.next_id("EU")
                self.ids.append((request.leg, job_id))
                if request.leg == 1:
                    raise LegEnded()
                publication.ended(job_id)
        except LegEnded:
            return StepOutcome(continuation=Carried(engine={"job": job_id}))
        return StepOutcome((Output(request.step.asset, self.target, 1),))


@pytest.mark.anyio
async def test_on_postgres_a_leg_ended_in_its_fence_keeps_its_seat_for_the_next_leg():
    assert URL is not None
    from segmentstream.engine import orchestration

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    clock = {"now": datetime(2026, 3, 1, tzinfo=UTC)}
    target = f"ss-test-workspace.bronze.t{uuid.uuid4().hex[:12]}"
    runner = _LegCommitter(target)
    runtime, fake, run_id, step = await _engine_run(ledger, runner, clock)
    await orchestration.advance(runtime, run_id, launcher=fake)
    first = await orchestration.execute_attempt(runtime, run_id, step, 1)
    assert isinstance(first, orchestration.Continued)
    assert await _publication_expiry(run_id, step, 1) == clock["now"] + timedelta(seconds=900)
    pool = orchestration.publication_pool(target)
    assert await _live_publication_seats(pool, clock["now"]) == [(run_id, step, 1)]
    clock["now"] += timedelta(seconds=600)
    second = await orchestration.execute_attempt(
        runtime, run_id, step, 1, leg=2, carried=first.carried
    )
    assert second is not None and second.outcome == "succeeded"
    job = orchestration.publish_job_id(run_id, step, 1, 0)
    assert runner.ids == [(1, job), (2, job)] and runner.prior == [(), ()]
    async with ledger.publishing(run_id, step) as handle:
        assert await handle.publish_jobs() == [(1, job, "EU")], "registered once"
    assert await _live_publication_seats(pool, clock["now"]) == [], "freed once its job ended"


class _TwoLegs:
    """Continues after its first leg and succeeds in its second."""

    def __init__(self) -> None:
        self.legs: list[int] = []

    async def run(self, request):
        from segmentstream.engine.runner import Carried, StepOutcome

        self.legs.append(request.leg)
        if request.leg == 1:
            return StepOutcome(continuation=Carried({"page": 2}), progress="10 rows staged")
        return StepOutcome((Output(request.step.asset, "acme.t", 20),))


@pytest.mark.anyio
async def test_on_postgres_a_run_cancelled_between_legs_ends_cancelled():
    """The stop at the leg boundary is a failure marked cancelled, kept through the ledger's log
    and snapshot, so the step and its run end cancelled however the run is read back."""
    assert URL is not None
    from segmentstream.engine.core import Run

    ledger = PostgresLedger(URL)
    await ledger.migrate()
    clock = {"now": datetime(2026, 3, 1, tzinfo=UTC)}
    runner = _TwoLegs()
    runtime, fake, run_id, step = await _engine_run(ledger, runner, clock)
    await orchestration.advance(runtime, run_id, launcher=fake)
    first = await orchestration.execute_attempt(runtime, run_id, step, 1)
    assert isinstance(first, orchestration.Continued)
    assert await orchestration.cancel(runtime, run_id) is None
    stopped = await orchestration.execute_attempt(
        runtime, run_id, step, 1, leg=2, carried=first.carried
    )
    assert stopped is not None and stopped.outcome == "failed" and runner.legs == [1]
    events = await ledger.events(run_id)
    failed = [event for event in events if isinstance(event, StepFailed)]
    assert len(failed) == 1 and failed[0].cancelled and not failed[0].retryable
    assert (await ledger.get_run(run_id)).state == "cancelled"
    _, run = await orchestration.load(runtime, run_id)
    assert run.state.value == "cancelled" and run.steps[step].state.value == "cancelled"
    assert Run.replay(run_id, events).state == run.state, "the log alone folds to the same"
