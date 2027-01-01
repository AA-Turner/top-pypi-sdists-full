"""How often the Postgres ledger reads a run's plan, against a recording connection."""

import asyncio
import uuid
from datetime import UTC, date, datetime

from segmentstream.engine.core import (
    Asset,
    DailyCalendar,
    Graph,
    Run,
    Selection,
    event_to_dict,
    plan,
)
from segmentstream.engine.ledger import PostgresLedger


class _Cursor:
    def __init__(self, rows: list[tuple[object, ...]]) -> None:
        self._rows = rows

    async def fetchone(self) -> tuple[object, ...] | None:
        return self._rows[0] if self._rows else None

    async def fetchall(self) -> list[tuple[object, ...]]:
        return self._rows


class _StoredRun:
    """A connection to one stored run that records whether each read asked for its first event."""

    def __init__(self, run_id: str, events: list[object]) -> None:
        self.snapshot = Run.replay(run_id, events).snapshot()
        self.rows = [(seq, event_to_dict(event)) for seq, event in enumerate(events, 1)]
        self.first_event_reads: list[bool] = []

    async def execute(self, query: str, params: tuple[object, ...] = ()) -> _Cursor:
        if "run_snapshots" in query:
            return _Cursor([(self.snapshot,)])
        if "run_events" not in query:
            return _Cursor([])
        _, first, _, since = params
        self.first_event_reads.append(bool(first))
        return _Cursor([row for row in self.rows if (row[0] == 1 and first) or row[0] > int(since)])

    async def __aenter__(self) -> "_StoredRun":
        return self

    async def __aexit__(self, *exception: object) -> None:
        return None


def test_a_process_reads_a_runs_plan_once():
    graph = Graph(
        {"bronze/a": Asset("bronze/a", "ingestion", calendar=DailyCalendar(date(2026, 1, 1)))}
    )
    built = plan(
        graph,
        Selection(("bronze/a",), date(2026, 1, 1), date(2026, 1, 3)),
        now=datetime(2026, 1, 10, tzinfo=UTC),
    )
    run_id = str(uuid.uuid4())
    _, events = Run.new(run_id, built)
    stored = _StoredRun(run_id, events)
    ledger = PostgresLedger("postgresql://unused")

    async def connect() -> _StoredRun:
        return stored

    ledger._connect = connect  # type: ignore[method-assign]

    async def reads() -> list[Run]:
        states = [await ledger.run_state(run_id), await ledger.run_state(run_id)]
        async with ledger.exclusive(run_id) as log:
            states.append(await log.run_state())
        return states

    states = asyncio.run(reads())

    assert states == [Run.replay(run_id, events)] * 3
    # The first event carries the plan and never changes: later reads take only the tail.
    assert stored.first_event_reads == [True, False, False]
