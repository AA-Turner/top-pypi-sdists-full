"""The service's large answers within their byte budget: a run's read, its logs and the lineage.

Each worst case is built with the engine's own runs and projections and measured as the service
serializes it (Starlette's ``JSONResponse``). An ordinary answer carries everything whole; one
over the budget slims or leaves out steps and says it is incomplete.
"""

from __future__ import annotations

import random
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import pytest
from engine_fakes import Children
from starlette.responses import JSONResponse

from segmentstream.engine import assets, budget, orchestration, service
from segmentstream.engine.core import (
    MAX_ERROR_CHARS,
    Asset,
    Backfill,
    Check,
    CheckResult,
    DailyCalendar,
    Graph,
    Output,
    RetryPolicy,
)
from segmentstream.engine.ledger import Ledger, MemoryLedger
from segmentstream.engine.limits import LOG_TAIL_LINES, MAX_LOG_LINE_BYTES, READ_BUDGET_BYTES
from segmentstream.engine.runner import StepOutcome, StepRequest
from segmentstream.engine.runtime import Runtime

NOW = datetime(2027, 1, 1, 9, 0, tzinfo=UTC)
#: The first and last day of the issue's 1,000-day chunks.
FIRST, LAST = date(2024, 1, 1), date(2026, 9, 26)
#: Every step's error in the failing run: as long as an event keeps, six bytes of JSON a
#: character.
LONGEST_ERROR = "\x01" * MAX_ERROR_CHARS


@pytest.fixture
def anyio_backend():
    return "asyncio"


class Clock:
    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> datetime:
        return self.now


class Runner:
    """Builds every asset and passes every check; with ``error``, fails every step with it after
    printing ``tail``."""

    def __init__(self, *, error: str | None = None, tail: tuple[str, ...] = ()) -> None:
        self.error = error
        self.tail = tail
        self.last_log: object = None

    async def run(self, request: StepRequest) -> StepOutcome:
        self.last_log = SimpleNamespace(lines=self.tail)
        step = request.step
        if self.error is not None:
            return StepOutcome(error=self.error, retryable=True)
        if step.check is None:
            return StepOutcome((Output(step.asset, f"acme.{step.asset}", 3),))
        return StepOutcome((Output(step.check, step.asset, None),), check=CheckResult(True, "WARN"))


def runtime_of(graph: Graph, runner: Runner) -> Runtime:
    return Runtime(
        MemoryLedger(), runner, graph, tick_seconds=5.0, clock=Clock(), workflow_status=Children()
    )


async def started(runtime: Runtime, assets_: list[str], start=None, end=None) -> str:
    runtime.clock.now += timedelta(minutes=1)  # type: ignore[attr-defined]
    children = runtime.workflow_status
    assert isinstance(children, Children)
    record = await orchestration.start_run(
        runtime,
        starter=children.coordinators,
        checks=True,
        job=None,
        assets=assets_,
        start=start,
        end=end,
    )
    return record.id


async def finished(runtime: Runtime, assets_: list[str], start=None, end=None) -> str:
    """Starts a run and executes it to its end."""
    run_id = await started(runtime, assets_, start, end)
    children = runtime.workflow_status
    assert isinstance(children, Children)
    tick = await orchestration.advance(runtime, run_id, launcher=children)
    done = 0
    while not tick.terminal:
        launched = children.launched(run_id)
        for step_id, attempt in launched[done:]:
            await orchestration.execute_attempt(runtime, run_id, step_id, attempt)
        done = len(launched)
        tick = await orchestration.advance(runtime, run_id, launcher=children)
    return run_id


def sent(answer: object) -> int:
    """The bytes the service sends for an answer."""
    return len(JSONResponse(answer).body)


def wide_graph(name: str = "a") -> Graph:
    """The issue's plan: 26 daily assets with 20 checks each, 1,000 days to a chunk."""
    calendar = DailyCalendar(FIRST)
    keys = [f"bronze/{name}{index:02}" for index in range(26)]
    return Graph(
        {
            key: Asset(key, "ingestion", calendar=calendar, backfill=Backfill(max_partitions=1_000))
            for key in keys
        },
        checks=tuple(Check(key, f"{name}_check_{index:02}") for key in keys for index in range(20)),
    )


def unbudgeted(runtime: Runtime):
    """The run's view and its lineage as they would be with no budget at all."""

    async def view(run_id: str) -> dict[str, object]:
        timeline = await orchestration._with_timeline(runtime, run_id)
        return orchestration._run_view_of(*timeline, checks=True, limit=10**12)

    return view


# ---- the parts ------------------------------------------------------------------------------


def test_partitions_read_as_ranges_of_consecutive_days():
    days = [(FIRST + timedelta(days=offset)).isoformat() for offset in range(1_000)]
    assert orchestration.partition_ranges(days) == ([["2024-01-01", "2026-09-26"]], True)
    # Gaps make a range of each run of days, in order, whatever order the keys come in.
    scattered = ["2026-01-05", "2026-01-01", "2026-01-02", "2026-01-04", "2026-01-09"]
    assert orchestration.partition_ranges(scattered) == (
        [["2026-01-01", "2026-01-02"], ["2026-01-04", "2026-01-05"], ["2026-01-09", "2026-01-09"]],
        True,
    )
    assert orchestration.partition_ranges([]) == ([], True)
    # A key that is not a day is a range of itself.
    assert orchestration.partition_ranges(["", "2026-01-01"]) == (
        [["", ""], ["2026-01-01", "2026-01-01"]],
        True,
    )


def test_a_step_lists_at_most_ten_ranges_and_says_when_it_lists_fewer():
    every_other = [(FIRST + timedelta(days=2 * offset)).isoformat() for offset in range(11)]
    ranges, listed = orchestration.partition_ranges(every_other)
    assert len(ranges) == orchestration.MAX_STEP_PARTITION_RANGES and not listed
    assert ranges[0] == ["2024-01-01", "2024-01-01"] and ranges[-1] == ["2024-01-19", "2024-01-19"]
    assert orchestration.partition_ranges(every_other[:10])[1] is True


def test_the_budget_slims_steps_that_did_not_fail_first_from_the_last_then_leaves_out_the_last():
    pieces = [
        budget.Piece((100, 60, 10), kept_longest=True),
        budget.Piece((100, 60, 10)),
        budget.Piece((100, 60, 10)),
    ]
    # Whole when they fit.
    assert budget.fit(0, pieces, 300) == ([0, 0, 0], True)
    # The last step that did not fail loses its detail first, one kind at a time, then the one
    # before it.
    assert budget.fit(0, pieces, 260) == ([0, 0, 1], False)
    assert budget.fit(0, pieces, 210) == ([0, 0, 2], False)
    assert budget.fit(0, pieces, 170) == ([0, 1, 2], False)
    assert budget.fit(0, pieces, 150) == ([0, 2, 2], False)
    # The failed step keeps its detail until the others have none.
    assert budget.fit(0, pieces, 100) == ([1, 2, 2], False)
    assert budget.fit(0, pieces, 30) == ([2, 2, 2], False)
    # Then whole steps go, from the last.
    assert budget.fit(0, pieces, 20) == ([2, 2, None], False)
    assert budget.fit(5, pieces, 20) == ([2, None, None], False)
    # A core over the budget by itself leaves every piece out, and the answer incomplete.
    assert budget.fit(400, pieces, 300) == ([None, None, None], False)


@pytest.mark.anyio
async def test_reading_pieces_in_keep_order_fits_them_as_the_budget_does():
    # Pieces whose sizes are dear to learn (a tail is read to be measured) fit as fit() fits
    # them all, whatever their sizes, order and budget.
    chooser = random.Random(1708)
    for _ in range(2_000):
        count = chooser.randint(0, 8)
        pieces = []
        for _ in range(count):
            sizes = sorted((chooser.randint(1, 60) for _ in range(4)), reverse=True)
            pieces.append(budget.Piece(tuple(sizes), kept_longest=chooser.random() < 0.3))
        core = chooser.randint(0, 40)
        limit = chooser.randint(0, 260)
        asked: list[int] = []

        async def sizes(index: int, pieces=pieces, asked=asked) -> tuple[int, ...]:
            asked.append(index)
            return pieces[index].sizes

        lazily = await budget.fit_kept_first(
            core,
            [piece.sizes[-1] for piece in pieces],
            [piece.kept_longest for piece in pieces],
            sizes,
            limit,
            depth=3,
        )
        assert lazily == budget.fit(core, pieces, limit)
        # It learns a piece's sizes in keep order, and stops at the first that is not whole.
        order = budget.keep_order([piece.kept_longest for piece in pieces])
        assert asked == order[: len(asked)]
        levels = lazily[0]
        assert all(levels[index] == 0 for index in asked[:-1])


def test_a_long_line_keeps_its_start_and_a_tail_its_last_lines():
    line = "é" * MAX_LOG_LINE_BYTES
    cut, whole = orchestration.bounded_tail(line)
    assert not whole and cut.endswith("…") and cut.startswith("éé")
    assert budget.json_size(cut) - 2 <= MAX_LOG_LINE_BYTES
    escaped, _ = orchestration.bounded_tail("\x01" * MAX_LOG_LINE_BYTES)
    assert MAX_LOG_LINE_BYTES - 6 < budget.json_size(escaped) - 2 <= MAX_LOG_LINE_BYTES
    lines = [f"line {index}" for index in range(3 * LOG_TAIL_LINES)]
    tail, whole = orchestration.bounded_tail("\n".join(lines))
    assert not whole and tail.split("\n") == lines[-orchestration.MAX_TAIL_LINES :]
    ordinary = "\n".join(lines[:LOG_TAIL_LINES] + ["RuntimeError: boom"])
    assert orchestration.bounded_tail(ordinary) == (ordinary, True)


# ---- the worst cases ------------------------------------------------------------------------


@pytest.mark.anyio
async def test_the_issues_run_of_546_steps_with_1000_day_chunks_is_read_whole_and_small():
    graph = wide_graph()
    runtime = runtime_of(graph, Runner())
    run_id = await finished(runtime, sorted(graph.assets), FIRST, LAST)

    view = await orchestration.run_view(runtime, run_id)
    assert len(view["steps"]) == 546 and view["complete"] is True
    assert {tuple(map(tuple, step["partitionRanges"])) for step in view["steps"]} == {
        (("2024-01-01", "2026-09-26"),)
    }
    assert all("keys" not in step for step in view["steps"])
    # Ranges in place of a thousand keys a step: the answer that was 7.3 MB is a few hundred KB.
    assert sent(view) < 1_000_000
    # Nothing is lost: the view is what it would be with no budget at all.
    assert view == await unbudgeted(runtime)(run_id)
    steps = await orchestration.steps_view(runtime, run_id)
    assert steps["complete"] is True and steps["steps"] == view["steps"]


@pytest.mark.anyio
async def test_two_such_runs_in_the_lineage_are_carried_whole():
    graph = wide_graph()
    runtime = runtime_of(graph, Runner())
    finished_id = await finished(runtime, sorted(graph.assets), FIRST, LAST)
    active_id = await started(runtime, sorted(graph.assets), FIRST, LAST)

    lineage = await assets.execution_view(runtime)
    assert [run["id"] for run in lineage["runs"]] == [active_id, finished_id]
    assert [len(run["steps"]) for run in lineage["runs"]] == [546, 546]
    assert all(run["complete"] is True for run in lineage["runs"])
    assert lineage["complete"] is True
    # It was 14.5 MB with every key; now well within the budget.
    assert sent(lineage) < 2_000_000


@pytest.mark.anyio
async def test_a_run_whose_every_step_failed_at_full_length_fits_and_keeps_errors_longest():
    # 120 daily steps, each failing four times with an error as long as an event keeps, and
    # each attempt leaving a full tail of long lines.
    calendar = DailyCalendar(FIRST)
    retry = RetryPolicy(max_retries=3, base_seconds=0.0, jitter=False)
    graph = Graph({"bronze/d": Asset("bronze/d", "ingestion", calendar=calendar, retry=retry)})
    tail = tuple("x" * 2_000 for _ in range(LOG_TAIL_LINES))
    runtime = runtime_of(graph, Runner(error=LONGEST_ERROR, tail=tail))
    run_id = await finished(runtime, ["bronze/d"], FIRST, FIRST + timedelta(days=119))

    whole = await unbudgeted(runtime)(run_id)
    assert len(whole["steps"]) == 120 and sent(whole) > READ_BUDGET_BYTES
    view = await orchestration.run_view(runtime, run_id)
    assert sent(view) <= READ_BUDGET_BYTES and view["complete"] is False
    # Every step is there, with what identifies it; the first keep their whole detail.
    assert [step["id"] for step in view["steps"]] == [step["id"] for step in whole["steps"]]
    for step in view["steps"]:
        assert {"id", "asset", "check", "state", "partitionRanges"} <= step.keys()
    assert view["steps"][0] == whole["steps"][0]
    assert "attempts" not in view["steps"][-1] and "error" not in view["steps"][-1]
    # The steps that keep their attempts are the first ones, in plan order.
    kept = ["attempts" in step for step in view["steps"]]
    assert kept == sorted(kept, reverse=True)

    logs = await orchestration.logs_view(runtime, run_id)
    assert sent(logs) <= READ_BUDGET_BYTES and logs["complete"] is False
    assert logs["run"]["complete"] is False
    assert [entry["stepId"] for entry in logs["steps"]] == [step["id"] for step in whole["steps"]]
    assert logs == await logs_fitted_whole(runtime, run_id)
    # The first step keeps its tail, its error line cut to the line bound (the error is six
    # bytes of JSON a character), and its whole error beside it.
    first = logs["steps"][0]
    assert first["tail"].split("\n")[0] == tail[0] and first["tail"].endswith("\x01…")
    assert first["error"] == LONGEST_ERROR
    assert "tail" not in logs["steps"][-1]

    lineage = await assets.execution_view(runtime)
    assert sent(lineage) <= READ_BUDGET_BYTES and lineage["complete"] is True
    assert len(lineage["runs"][0]["steps"]) == 120


@pytest.mark.anyio
async def test_a_run_with_very_long_names_fits_by_leaving_out_its_last_steps():
    graph = wide_graph("n" * 5_000)
    runtime = runtime_of(graph, Runner())
    run_id = await finished(runtime, sorted(graph.assets), FIRST, LAST)

    whole = await unbudgeted(runtime)(run_id)
    assert len(whole["steps"]) == 546 and sent(whole) > READ_BUDGET_BYTES
    view = await orchestration.run_view(runtime, run_id)
    assert sent(view) <= READ_BUDGET_BYTES and view["complete"] is False
    carried = [step["id"] for step in view["steps"]]
    assert 0 < len(carried) < 546
    assert carried == [step["id"] for step in whole["steps"]][: len(carried)]
    assert all("outputs" not in step for step in view["steps"])

    # The lineage leaves runs out before checks: its 520 checks with such names fill it.
    lineage = await assets.execution_view(runtime)
    assert sent(lineage) <= READ_BUDGET_BYTES and lineage["complete"] is False
    assert lineage["runs"] == []
    carrying = ["checks" in asset for asset in lineage["assets"]]
    assert carrying == sorted(carrying, reverse=True) and carrying[0]
    # The logs carry the run's view, which does not fit whole either.
    logs = await orchestration.logs_view(runtime, run_id)
    assert sent(logs) <= READ_BUDGET_BYTES and logs["complete"] is False


@pytest.mark.anyio
async def test_an_ordinary_run_and_its_lineage_lose_nothing():
    calendar = DailyCalendar(FIRST)
    graph = Graph(
        {
            "bronze/a": Asset("bronze/a", "ingestion", calendar=calendar),
            "silver/b": Asset("silver/b", "model", ("bronze/a",), calendar=calendar),
        },
        checks=(Check("bronze/a", "positive"), Check("silver/b", "fresh")),
    )
    runtime = runtime_of(graph, Runner())
    run_id = await finished(runtime, ["bronze/a", "silver/b"], FIRST, FIRST + timedelta(days=6))

    view = await orchestration.run_view(runtime, run_id)
    assert view["complete"] is True and view == await unbudgeted(runtime)(run_id)
    for step in view["steps"]:
        [[first, last]] = step["partitionRanges"]
        assert first == last and str(step["id"]).endswith(f"@{first}")
    assert all(step["attempts"] and step["outputs"] for step in view["steps"])
    lineage = await assets.execution_view(runtime)
    assert lineage["complete"] is True and lineage["runs"][0]["complete"] is True
    assert [step["id"] for step in lineage["runs"][0]["steps"]] == [
        step["id"] for step in view["steps"]
    ]
    assert all(asset["checks"] for asset in lineage["assets"])


async def logs_fitted_whole(runtime: Runtime, run_id: str) -> dict[str, object]:
    """The run's logs answer as fit() gives it with every tail read first: what the logs read,
    which reads tails only as it may keep them, must answer."""
    record_, run, timeline = await orchestration._with_timeline(runtime, run_id)
    latest: dict[str, object] = {}
    for log in await runtime.ledger.log_index(run_id):
        known = latest.get(log.step_id)
        if known is None or known.attempt < log.attempt:  # type: ignore[attr-defined]
            latest[log.step_id] = log
    parts = orchestration._run_parts(record_, run, timeline)
    steps = orchestration._log_steps(run, parts.steps, latest)  # type: ignore[arg-type]
    whole_tails = True
    for step in steps:
        if step.log is not None:
            key = (step.log.step_id, step.log.attempt)
            read = await runtime.ledger.read_logs_of(run_id, [(*key, step.log.size)])
            stored = read[key].tail
            assert stored is not None, "the ledger did not change since it was indexed"
            text, whole = orchestration.bounded_tail(stored)
            whole_tails = whole_tails and whole
            step.read(text)
    answer: dict[str, object] = {
        "runId": run_id,
        "state": run.state.value,
        "run": parts.view,
        "steps": [],
        "complete": False,
    }
    levels, whole = budget.fit(
        budget.json_size(answer),
        [budget.Piece(step.sizes(), step.failed) for step in steps],
        READ_BUDGET_BYTES,
    )
    kept = [
        step.variant(level) for step, level in zip(steps, levels, strict=True) if level is not None
    ]
    parts.view["steps"] = [view for view, _ in kept]
    parts.view["complete"] = whole and parts.listed
    answer["steps"] = [entry for _, entry in kept if entry is not None]
    answer["complete"] = whole and parts.listed and whole_tails
    return answer


@pytest.mark.anyio
async def test_the_logs_read_reads_tails_only_while_the_answer_may_keep_them():
    # Sixty steps that each failed leaving a tail of 200 lines of 8 KiB: 98 MB of tails for an
    # answer of 4 MB.
    calendar = DailyCalendar(FIRST)
    retry = RetryPolicy(max_retries=0)
    graph = Graph({"bronze/d": Asset("bronze/d", "ingestion", calendar=calendar, retry=retry)})
    tail = tuple("y" * MAX_LOG_LINE_BYTES for _ in range(LOG_TAIL_LINES))
    runtime = runtime_of(graph, Runner(error="RuntimeError: boom", tail=tail))
    run_id = await finished(runtime, ["bronze/d"], FIRST, FIRST + timedelta(days=59))
    stored = sum(log.size for log in await runtime.ledger.log_index(run_id))
    assert stored > 90_000_000
    read: list[int] = []
    read_logs_of = runtime.ledger.read_logs_of

    async def counted(run: str, attempts):  # type: ignore[no-untyped-def]
        tails = await read_logs_of(run, attempts)
        read.extend(len(found.tail.encode()) for found in tails.values() if found.tail is not None)
        return tails

    runtime.ledger.read_logs_of = counted  # type: ignore[method-assign]
    logs = await orchestration.logs_view(runtime, run_id)
    assert sent(logs) <= READ_BUDGET_BYTES and logs["complete"] is False
    # It read the tails it kept and one more read's worth, not all 60.
    assert 0 < sum(read) <= 3 * READ_BUDGET_BYTES
    assert len(read) < 10
    runtime.ledger.read_logs_of = read_logs_of  # type: ignore[method-assign]
    assert logs == await logs_fitted_whole(runtime, run_id)


@pytest.mark.anyio
async def test_an_answer_whose_kept_core_alone_is_over_the_budget_says_so_and_carries_no_step():
    # The budget bounds steps, their detail, tails and runs. A run's selection and the
    # lineage's assets are carried whole, so 900 assets of 5,000-character names exceed it: the
    # answers carry nothing the budget may leave out, and say they are incomplete.
    keys = [f"bronze/{'n' * 5_000}{index:03}" for index in range(900)]
    graph = Graph({key: Asset(key, "ingestion") for key in keys})
    runtime = runtime_of(graph, Runner())
    run_id = await started(runtime, keys)

    view = await orchestration.run_view(runtime, run_id)
    assert sent(view) > READ_BUDGET_BYTES
    assert view["steps"] == [] and view["complete"] is False
    logs = await orchestration.logs_view(runtime, run_id)
    assert logs["run"]["steps"] == [] and logs["complete"] is False
    lineage = await assets.execution_view(runtime)
    assert sent(lineage) > READ_BUDGET_BYTES
    assert lineage["runs"] == [] and lineage["complete"] is False


@pytest.mark.anyio
async def test_a_start_with_duplicate_assets_records_each_once_and_plans_the_same_run():
    # The selection every read of a run carries is then at most the graph's assets.
    calendar = DailyCalendar(FIRST)
    graph = Graph(
        {
            "bronze/a": Asset("bronze/a", "ingestion", calendar=calendar),
            "silver/b": Asset("silver/b", "model", ("bronze/a",), calendar=calendar),
        },
        checks=(Check("silver/b", "fresh"),),
    )
    runtime = runtime_of(graph, Runner())
    end = FIRST + timedelta(days=2)
    repeated = await started(runtime, ["silver/b", "bronze/a", "silver/b"] * 1_000, FIRST, end)
    distinct = await started(runtime, ["silver/b", "bronze/a"], FIRST, end)

    record = await runtime.ledger.get_run(repeated)
    assert record is not None and record.selection.assets == ("silver/b", "bronze/a")
    view = await orchestration.run_view(runtime, repeated)
    assert view["selection"]["assets"] == ["silver/b", "bronze/a"]
    _, first = await orchestration.load(runtime, repeated)
    _, second = await orchestration.load(runtime, distinct)
    assert first.plan.to_dict() == second.plan.to_dict()
    # Asking again with the same assets, duplicates or not, asks for the same run.
    again = ["bronze/a", "silver/b", "bronze/a"]
    assert service.StartRun(assets=again, startDate=FIRST, endDate=end).matches(record)
    assert not service.StartRun(assets=["bronze/a"], startDate=FIRST, endDate=end).matches(record)


#: A tail of 200 lines of 8 KiB each, as a later leg of an attempt may write over a short one.
GROWN_TAIL = "\n".join("z" * MAX_LOG_LINE_BYTES for _ in range(LOG_TAIL_LINES))


async def tails_that_grow_after_they_are_indexed(ledger: Ledger) -> None:
    """Sixty steps index short tails, which later legs rewrite at 1.6 MB each before the logs
    read reads them. Shared with the PostgreSQL ledger's tests, so both ledgers behave alike.

    No read returns more than it budgeted (one tail of 1.6 MB, or the batch's 4 MB); a tail that
    grew once is read again at its new size and carried while it fits, and one that grows again
    is left out, the answer incomplete.
    """
    calendar = DailyCalendar(FIRST)
    graph = Graph({"bronze/g": Asset("bronze/g", "ingestion", calendar=calendar)})
    runtime = runtime_of(graph, Runner())
    runtime.ledger = ledger  # type: ignore[misc]
    run_id = await started(runtime, ["bronze/g"], FIRST, FIRST + timedelta(days=59))
    _, run = await orchestration.load(runtime, run_id)
    steps = list(run.steps)
    assert len(steps) == 60
    for step_id in steps:
        await ledger.write_log(run_id, step_id, 1, "short")
    index = ledger.log_index
    read_logs_of = ledger.read_logs_of
    returned: list[int] = []
    budgeted: list[int] = []

    async def indexed_then_rewritten(run: str):  # type: ignore[no-untyped-def]
        entries = await index(run)
        for step_id in steps:
            await ledger.write_log(run, step_id, 1, GROWN_TAIL)
        return entries

    async def measured(run: str, attempts):  # type: ignore[no-untyped-def]
        tails = await read_logs_of(run, attempts)
        budgeted.append(sum(size for _, _, size in attempts))
        returned.append(
            sum(len(found.tail.encode()) for found in tails.values() if found.tail is not None)
        )
        return tails

    ledger.log_index = indexed_then_rewritten  # type: ignore[method-assign]
    ledger.read_logs_of = measured  # type: ignore[method-assign]
    logs = await orchestration.logs_view(runtime, run_id)
    grown = len(GROWN_TAIL.encode())
    # Every read returned at most what it budgeted, never the 98 MB the tails hold together.
    assert all(got <= asked for got, asked in zip(returned, budgeted, strict=True))
    assert max(returned) <= READ_BUDGET_BYTES and sum(returned) < 8 * grown
    # The tails that fit are carried, read at their new size; the rest go to the budget.
    assert logs["steps"][0]["tail"] == orchestration.bounded_tail(GROWN_TAIL)[0]
    assert sent(logs) <= READ_BUDGET_BYTES and logs["complete"] is False

    # One step whose tail grows before each of two reads is left out.
    ledger.log_index = index  # type: ignore[method-assign]
    one = await started(runtime, ["bronze/g"], FIRST, FIRST)
    [step_id] = list((await orchestration.load(runtime, one))[1].steps)
    await ledger.write_log(one, step_id, 1, "short")
    sizes = iter(["x" * 1_000, "x" * 2_000])

    async def growing(run: str, attempts):  # type: ignore[no-untyped-def]
        await ledger.write_log(run, step_id, 1, next(sizes))
        return await read_logs_of(run, attempts)

    ledger.read_logs_of = growing  # type: ignore[method-assign]
    logs = await orchestration.logs_view(runtime, one)
    assert logs["steps"][0]["tail"] == "" and logs["complete"] is False
    # Grown once, it is still carried: indexed short, refused at the first read, read at the second.
    await ledger.write_log(one, step_id, 1, "short")
    sizes = iter(["x" * 1_000, "x" * 1_000])
    logs = await orchestration.logs_view(runtime, one)
    assert logs["steps"][0]["tail"] == "x" * 1_000 and logs["complete"] is True
    assert next(sizes, None) is None
    ledger.read_logs_of = read_logs_of  # type: ignore[method-assign]


@pytest.mark.anyio
async def test_a_tail_that_grows_after_it_is_indexed_never_costs_a_read_more_than_it_budgeted():
    await tails_that_grow_after_they_are_indexed(MemoryLedger())


@pytest.mark.anyio
async def test_a_page_of_runs_lists_a_bounded_selection_and_counts_the_rest():
    from segmentstream.engine.core import Selection
    from segmentstream.engine.ledger import RunRecord

    now = datetime(2026, 11, 30, tzinfo=UTC)
    wide = Selection(tuple(f"silver/{'k' * 120}_{i:04d}" for i in range(1_000)))
    narrow = Selection(("bronze/a", "bronze/b"), date(2026, 1, 1), date(2026, 1, 2))
    records = [
        *(RunRecord(f"wide-{i}", wide, now - timedelta(minutes=i)) for i in range(100)),
        RunRecord("narrow", narrow, now - timedelta(days=1), job="daily"),
    ]

    listed = await orchestration.list_view_of(records)

    first = listed[0]["selection"]
    assert first["assets"] == list(wide.assets[: orchestration.MAX_LISTED_ASSETS])
    assert first["assetCount"] == 1_000
    assert first["assetsComplete"] is False
    assert listed[-1]["selection"] == {
        "assets": ["bronze/a", "bronze/b"],
        "assetCount": 2,
        "start": "2026-01-01",
        "end": "2026-01-02",
        "checks": True,
    }
    # 101 runs of 1,000 keys of 130 characters: 13 MB listed whole, now within the read budget.
    assert len(JSONResponse({"runs": listed}).body) < READ_BUDGET_BYTES // 10
