"""Runs over the in-memory ledger whose reader allows an upstream's failure (s.AllowFailure)."""

from datetime import date

import pytest
from test_engine_orchestration import ScriptedRunner, engine, started

from segmentstream.engine import orchestration
from segmentstream.engine.core import Asset, DailyCalendar, Graph, Job, RetryPolicy
from segmentstream.engine.runner import StepOutcome, StepRequest

CALENDAR = DailyCalendar(date(2026, 1, 1))
DAY = date(2026, 1, 2)
ADS = "bronze/ads@2026-01-02"
SPEND = "silver/spend@2026-01-02"


class FailingRunner(ScriptedRunner):
    """Gives up on the steps in ``fail`` at once; succeeds otherwise."""

    def __init__(self) -> None:
        super().__init__()
        self.fail: set[str] = set()

    async def run(self, request: StepRequest) -> StepOutcome:
        if request.step.id in self.fail:
            self.requests.append(request)
            return StepOutcome(error="source refused", retryable=False)
        return await super().run(request)


def graph() -> Graph:
    return Graph(
        {
            "bronze/ads": Asset("bronze/ads", "ingestion", calendar=CALENDAR, retry=RetryPolicy(0)),
            "silver/spend": Asset(
                "silver/spend",
                "model",
                ("bronze/ads",),
                calendar=CALENDAR,
                allow_failure=frozenset({"bronze/ads"}),
            ),
        },
        jobs={"daily": Job("daily", ("bronze/ads", "silver/spend"))},
    )


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def run_day(runtime):
    """Runs the daily job for DAY to its end; returns the run's view."""
    record, _, launch = await started(runtime, job="daily", assets=None, start=DAY, end=DAY)
    for _ in range(6):
        tick = await orchestration.advance(runtime, record.id, launcher=launch)
        if tick.terminal:
            break
        for step_id in tick.launched:
            await orchestration.execute_attempt(runtime, record.id, step_id, 1)
    return await orchestration.run_view(runtime, record.id)


def states(view):
    return {step["id"]: step["state"] for step in view["steps"]}


@pytest.mark.anyio
async def test_a_reader_runs_on_the_stored_table_only_once_it_was_built():
    runtime = engine(graph(), tick_seconds=5.0)
    runner = FailingRunner()
    runtime.runner = runner
    runner.fail.add(ADS)
    # The day was never built: the reader must not run on a partition that does not exist.
    view = await run_day(runtime)
    assert view["state"] == "failed"
    assert states(view) == {ADS: "failed", SPEND: "pending"}

    runner.fail.clear()
    assert (await run_day(runtime))["state"] == "succeeded"

    # Built once, the same day's reader runs after the upstream failed, and the run still fails.
    runner.fail.add(ADS)
    view = await run_day(runtime)
    assert view["state"] == "failed"
    assert states(view) == {ADS: "failed", SPEND: "succeeded"}
    assert [request.step.id for request in runner.requests][-2:] == [ADS, SPEND]
