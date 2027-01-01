"""Check results on the engine: a check that ran succeeds with its answer, passed or not; the
ledger keeps each check's newest result per partition, and every read carries it."""

import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from engine_fakes import Children
from starlette.responses import JSONResponse

from segmentstream.engine import assets, orchestration
from segmentstream.engine.core import (
    MAX_CHECK_DESCRIPTION_CHARS,
    Asset,
    AttemptId,
    Backfill,
    Check,
    CheckResult,
    DailyCalendar,
    Graph,
    Output,
    Run,
    Selection,
    StepSucceeded,
    event_from_dict,
    event_to_dict,
    plan,
)
from segmentstream.engine.core._graph import MAX_ASSETS
from segmentstream.engine.ledger import (
    CheckEvaluation,
    CheckRecord,
    Ledger,
    MemoryLedger,
    RunRecord,
)
from segmentstream.engine.limits import READ_BUDGET_BYTES
from segmentstream.engine.runner import StepOutcome, StepRequest
from segmentstream.engine.runtime import Runtime

NOW = datetime(2026, 1, 10, 9, 0, tzinfo=UTC)
DAY = "bronze/a"
WHOLE = "gold/u"


class Clock:
    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> datetime:
        return self.now


class Runner:
    """Builds every asset; each check answers as ``answers`` says, by check name, or raises
    when its name is in ``raising``."""

    def __init__(self) -> None:
        self.answers: dict[str, CheckResult] = {}
        self.raising: set[str] = set()

    async def run(self, request: StepRequest) -> StepOutcome:
        step = request.step
        if step.check is None:
            return StepOutcome((Output(step.asset, f"acme.{step.asset}", 3),))
        if step.check in self.raising:
            return StepOutcome(error="RuntimeError: no table", retryable=False)
        answer = self.answers.get(step.check, CheckResult(passed=True, severity="ERROR"))
        return StepOutcome((Output(step.check, step.asset, None),), check=answer)


def graph() -> Graph:
    calendar = DailyCalendar(date(2026, 1, 1))
    return Graph(
        {
            DAY: Asset(DAY, "ingestion", calendar=calendar, backfill=Backfill(max_partitions=2)),
            WHOLE: Asset(WHOLE, "model", (DAY,), frozenset({DAY})),
        },
        checks=(Check(DAY, "positive"), Check(DAY, "not_null"), Check(WHOLE, "fresh")),
    )


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def runtime():
    return Runtime(
        MemoryLedger(),
        Runner(),
        graph(),
        tick_seconds=5.0,
        clock=Clock(),
        workflow_status=Children(),
    )


async def run(runtime: Runtime, assets_: list[str], start=None, end=None) -> str:
    """Starts a run a minute after the last and executes it to its end."""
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
    tick = await orchestration.advance(runtime, record.id, launcher=children)
    done = 0
    while not tick.terminal:
        launched = children.launched(record.id)
        for step_id, attempt in launched[done:]:
            await orchestration.execute_attempt(runtime, record.id, step_id, attempt)
        done = len(launched)
        tick = await orchestration.advance(runtime, record.id, launcher=children)
    return record.id


def step_of(view: dict, step_id: str) -> dict:
    return next(step for step in view["steps"] if step["id"] == step_id)


FAILED = CheckResult(
    passed=False, severity="WARN", description="2 negative amounts", metadata={"rows": 2}
)


@pytest.mark.anyio
async def test_a_failed_check_succeeds_its_step_and_leaves_the_run_succeeded(runtime):
    runtime.runner.answers["positive"] = FAILED
    run_id = await run(runtime, [DAY], date(2026, 1, 1), date(2026, 1, 2))

    view = await orchestration.run_view(runtime, run_id)
    assert view["state"] == "succeeded"
    step = step_of(view, f"{DAY}:check:positive@2026-01-01..2026-01-02")
    assert step["state"] == "succeeded" and step["error"] is None
    # A list of steps carries a check's answer without its text.
    assert step["checkResult"] == {"passed": False, "severity": "WARN"}
    passing = step_of(view, f"{DAY}:check:not_null@2026-01-01..2026-01-02")["checkResult"]
    assert passing == {"passed": True, "severity": "ERROR"}
    # A step that is not a check carries none.
    assert step_of(view, f"{DAY}@2026-01-01..2026-01-02")["checkResult"] is None
    steps = await orchestration.steps_view(runtime, run_id)
    assert step_of(steps, step["id"])["checkResult"] == step["checkResult"]
    # The run's own read summarizes its checks, the failed ones with their whole result.
    assert view["checks"] == {
        "counts": {"passed": 1, "failed": 1},
        "failed": [
            {
                "id": step["id"],
                "asset": DAY,
                "check": "positive",
                "result": {
                    "passed": False,
                    "severity": "WARN",
                    "description": "2 negative amounts",
                    "metadata": {"rows": 2},
                    "truncated": False,
                },
            }
        ],
    }

    # The ledger keeps the result for each key of the chunk the step checked.
    rows = await runtime.ledger.check_results(DAY, ["positive"], ["2026-01-01", "2026-01-02"])
    assert sorted((row.partition_key, row.passed, row.run_id) for row in rows) == [
        ("2026-01-01", False, run_id),
        ("2026-01-02", False, run_id),
    ]
    assert all(row.result is None for row in rows), "the day read leaves the text out"


@pytest.mark.anyio
async def test_every_read_carries_the_newest_result_and_a_later_pass_replaces_a_failure(runtime):
    runtime.runner.answers["positive"] = FAILED
    first = await run(runtime, [DAY], date(2026, 1, 1), date(2026, 1, 2))

    partitions = await assets.partitions_view(runtime, DAY)
    assert [check["name"] for check in partitions["checks"]] == ["not_null", "positive"]
    latest = {check["name"]: check["latest"] for check in partitions["checks"]}
    assert latest["positive"] == {
        "partition": "2026-01-02",
        "passed": False,
        "severity": "WARN",
        "current": True,
        "runId": first,
        "stepId": f"{DAY}:check:positive@2026-01-01..2026-01-02",
        "evaluatedAt": latest["positive"]["evaluatedAt"],
        "description": "2 negative amounts",
        "metadata": {"rows": 2},
        "truncated": False,
    }
    days = {day["key"]: day for day in partitions["partitions"]}
    # Each day answers for the declared checks in their order: not_null, then positive.
    assert days["2026-01-01"]["checks"] == [True, False]
    # A day no check step covered has no result yet.
    assert days["2026-01-05"]["checks"] == [None, None]
    lineage = await assets.execution_view(runtime)
    summary = next(asset for asset in lineage["assets"] if asset["key"] == DAY)
    lean = {check["name"]: check["latest"] for check in summary["checks"]}
    assert lean["positive"]["passed"] is False and "description" not in lean["positive"]
    assert next(a for a in lineage["assets"] if a["key"] == WHOLE)["checks"] == [
        {"name": "fresh", "latest": None}
    ]

    # The next evaluation of the same day replaces the failure; the other day keeps it.
    del runtime.runner.answers["positive"]
    second = await run(runtime, [DAY], date(2026, 1, 2), date(2026, 1, 2))
    partitions = await assets.partitions_view(runtime, DAY)
    days = {day["key"]: day for day in partitions["partitions"]}
    assert days["2026-01-01"]["checks"] == [True, False]
    assert days["2026-01-02"]["checks"] == [True, True]
    latest = {check["name"]: check["latest"] for check in partitions["checks"]}
    assert (latest["positive"]["passed"], latest["positive"]["runId"]) == (True, second)
    assert latest["positive"]["description"] is None


@pytest.mark.anyio
async def test_a_result_from_before_its_partition_was_built_again_is_not_current(runtime):
    runtime.runner.answers["positive"] = FAILED
    checked = await run(runtime, [DAY], date(2026, 1, 1), date(2026, 1, 2))
    # The days are built again without their checks: the failure speaks for the old table.
    await run_unchecked(runtime, [DAY], date(2026, 1, 2), date(2026, 1, 2))

    partitions = await assets.partitions_view(runtime, DAY)
    days = {day["key"]: day for day in partitions["partitions"]}
    assert days["2026-01-01"]["checks"] == [True, False]
    assert days["2026-01-02"]["checks"] == [None, None]
    latest = {check["name"]: check["latest"] for check in partitions["checks"]}
    assert (latest["positive"]["runId"], latest["positive"]["partition"]) == (
        checked,
        "2026-01-02",
    )
    assert latest["positive"]["current"] is False
    lineage = await assets.execution_view(runtime)
    summary = next(asset for asset in lineage["assets"] if asset["key"] == DAY)
    assert {c["name"]: c["latest"]["current"] for c in summary["checks"]} == {
        "not_null": False,
        "positive": False,
    }


async def run_unchecked(runtime: Runtime, assets_: list[str], start, end) -> str:
    """Builds the days again without their checks, as a run that leaves checks out does."""
    runtime.clock.now += timedelta(minutes=1)  # type: ignore[attr-defined]
    children = runtime.workflow_status
    assert isinstance(children, Children)
    record = await orchestration.start_run(
        runtime,
        starter=children.coordinators,
        checks=False,
        job=None,
        assets=assets_,
        start=start,
        end=end,
    )
    tick = await orchestration.advance(runtime, record.id, launcher=children)
    done = 0
    while not tick.terminal:
        launched = children.launched(record.id)
        for step_id, attempt in launched[done:]:
            await orchestration.execute_attempt(runtime, record.id, step_id, attempt)
        done = len(launched)
        tick = await orchestration.advance(runtime, record.id, launcher=children)
    return record.id


@pytest.mark.anyio
async def test_an_unpartitioned_assets_checks_read_without_days(runtime):
    runtime.runner.answers["fresh"] = CheckResult(False, "ERROR", "stale by 2 days")
    await run(runtime, [DAY, WHOLE], date(2026, 1, 1), date(2026, 1, 1))
    partitions = await assets.partitions_view(runtime, WHOLE)
    assert partitions["partitioning"] == "unpartitioned" and partitions["partitions"] == []
    [check] = partitions["checks"]
    assert check["name"] == "fresh"
    assert check["latest"]["partition"] is None and check["latest"]["passed"] is False
    assert check["latest"]["description"] == "stale by 2 days"


@pytest.mark.anyio
async def test_a_check_that_raises_fails_its_step_and_run_and_records_no_result(runtime):
    runtime.runner.raising.add("positive")
    run_id = await run(runtime, [DAY], date(2026, 1, 1), date(2026, 1, 1))
    view = await orchestration.run_view(runtime, run_id)
    assert view["state"] == "failed"
    step = step_of(view, f"{DAY}:check:positive@2026-01-01")
    assert step["state"] == "failed" and step["checkResult"] is None
    assert step["error"] == "RuntimeError: no table"
    assert await runtime.ledger.check_results(DAY, ["positive"], ["2026-01-01"]) == []
    partitions = await assets.partitions_view(runtime, DAY)
    assert {c["name"]: c["latest"] for c in partitions["checks"]}["positive"] is None


@pytest.mark.anyio
async def test_an_older_evaluation_recorded_late_never_replaces_a_newer_one():
    ledger = MemoryLedger()
    result = CheckResult(passed=True, severity="ERROR")

    def evaluation(passed: bool, minutes: int) -> CheckEvaluation:
        return CheckEvaluation(
            DAY,
            "positive",
            ("2026-01-01",),
            f"{DAY}:check:positive@2026-01-01",
            1,
            CheckResult(passed, result.severity),
            NOW + timedelta(minutes=minutes),
        )

    for run_id, change in (("r1", evaluation(False, 5)), ("r2", evaluation(True, 1))):
        ledger._runs[run_id] = None  # type: ignore[assignment]
        ledger._events[run_id] = []
        assert await ledger.append(run_id, 0, [], checked=[change])
    [row] = await ledger.check_results(DAY, ["positive"], ["2026-01-01"])
    assert (row.run_id, row.passed) == ("r1", False)
    latest = await ledger.latest_check_results([(DAY, "positive")], whole=True)
    assert latest[(DAY, "positive")].result == CheckResult(False, "ERROR")


def test_a_success_logged_before_results_reads_back_with_none():
    """An event stored before this change has no result; it reads as before."""
    stored = {
        "type": "step_succeeded",
        "attempt": {"step": f"{DAY}:check:positive@2026-01-01", "attempt": 1},
        "outputs": [{"name": "positive", "table": DAY, "rows": None}],
        "at": NOW.isoformat(),
    }
    event = event_from_dict(stored)
    assert isinstance(event, StepSucceeded) and event.check is None
    assert event_to_dict(event) == {"type": "step_succeeded", **stored}


def test_a_result_read_back_from_a_log_is_bounded_as_when_it_was_made():
    attempt = AttemptId(f"{DAY}:check:positive@2026-01-01", 1)
    stored = event_to_dict(StepSucceeded(attempt, (), NOW, FAILED))
    assert stored["check"] == FAILED.to_dict()
    assert event_from_dict(stored) == StepSucceeded(attempt, (), NOW, FAILED)
    stored["check"]["description"] = "x" * (MAX_CHECK_DESCRIPTION_CHARS + 1)
    read = event_from_dict(stored)
    assert isinstance(read, StepSucceeded) and read.check is not None
    assert len(read.check.description or "") == MAX_CHECK_DESCRIPTION_CHARS
    assert read.check.truncated
    for malformed in ({"passed": "no"}, {"passed": False, "severity": "INFO"}, []):
        stored["check"] = malformed
        with pytest.raises(ValueError):
            event_from_dict(stored)


@pytest.mark.anyio
async def test_a_check_step_that_succeeded_in_an_older_log_reads_as_passed(runtime):
    # @legacy pipeline-engine.check-results-before-recording
    class Older(Runner):
        """The runner of a release before results: a success carried none."""

        async def run(self, request: StepRequest) -> StepOutcome:
            outcome = await super().run(request)
            return StepOutcome(outcome.outputs, outcome.error, outcome.retryable)

    runtime.runner = Older()
    run_id = await run(runtime, [DAY], date(2026, 1, 1), date(2026, 1, 1))
    step = step_of(
        await orchestration.run_view(runtime, run_id), f"{DAY}:check:positive@2026-01-01"
    )
    assert step["checkResult"] == {"passed": True, "severity": None}
    # Nothing was recorded for it: the asset reads know no result of the check.
    assert await runtime.ledger.check_results(DAY, ["positive"], ["2026-01-01"]) == []


class _Unprintable:
    """A value whose text cannot be had: its ``__str__`` and ``__repr__`` raise."""

    def __str__(self) -> str:
        raise RuntimeError("no text")

    def __repr__(self) -> str:
        raise RuntimeError("no repr")


def _cyclic() -> list[object]:
    value: list[object] = [1]
    value.append(value)
    return value


def _nested(depth: int) -> object:
    value: object = 0
    for _ in range(depth):
        value = [value]
    return value


@pytest.mark.parametrize(
    ("metadata", "kept"),
    [
        # Python cannot write an integer this long as text, as JSON or with str().
        ({"n": 10**5000, "ok": 1}, {"ok": 1}),
        # A lone surrogate cannot be encoded; NUL cannot be stored by the ledger's database.
        ({"s": "\ud800", "ok": 1}, {"ok": 1}),
        ({"s": "a\x00b", "ok": 1}, {"ok": 1}),
        ({"\ud800": 1, "ok": 1}, {"ok": 1}),
        ({"o": _Unprintable(), "ok": 1}, {"ok": 1}),
        ({"deep": _nested(33), "ok": 1}, {"ok": 1}),
    ],
)
def test_a_value_that_cannot_be_kept_is_dropped_and_the_result_says_so(metadata, kept):
    result = CheckResult(passed=False, metadata=metadata)
    assert result.metadata == kept and result.truncated


def test_values_that_are_not_json_are_kept_as_their_text_and_keys_as_theirs():
    result = CheckResult(
        passed=False,
        metadata={
            "nan": float("nan"),
            "inf": float("inf"),
            "-inf": float("-inf"),
            7: "seven",
            "cycle": _cyclic(),
            "deep": _nested(32),
        },
    )
    assert result.metadata == {
        "nan": "nan",
        "inf": "inf",
        "-inf": "-inf",
        "7": "seven",
        "cycle": "[1, [...]]",
        "deep": _nested(32),
    }
    assert not result.truncated


def test_metadata_that_is_not_a_mapping_and_a_description_that_is_not_text_are_dropped():
    assert CheckResult(False, metadata=[1, 2]).metadata == {}  # type: ignore[arg-type]
    assert CheckResult(False, metadata=[1, 2]).truncated  # type: ignore[arg-type]
    for description in (42, b"bytes", _Unprintable()):
        result = CheckResult(False, description=description)  # type: ignore[arg-type]
        assert result.description is None and result.truncated
    # Characters the ledger cannot store are cut from a description, which says so.
    result = CheckResult(False, description="a\x00b\ud800c")
    assert (result.description, result.truncated) == ("abc", True)
    assert CheckResult(False, severity=["ERROR"]).severity is None  # type: ignore[arg-type]


#: A check's answer at every bound: a description whose 8,000 characters each take six bytes of
#: JSON, and metadata of nearly 16 KiB.
AT_THE_BOUNDS = CheckResult(
    passed=False,
    severity="ERROR",
    description="\x01" * 8_000,
    metadata={"m": "\x01" * 2_700},
)


def size(view: object) -> int:
    """The bytes of an answer as the service sends it."""
    return len(JSONResponse(view).body)


@pytest.mark.anyio
async def test_every_answer_stays_whole_within_its_budget_when_400_checks_fail_at_the_bounds():
    calendar = DailyCalendar(date(2026, 1, 1))
    runtime = Runtime(
        MemoryLedger(),
        Runner(),
        Graph({DAY: Asset(DAY, "ingestion", calendar=calendar)}, checks=(Check(DAY, "positive"),)),
        tick_seconds=5.0,
        clock=Clock(),
        workflow_status=Children(),
    )
    runtime.clock.now = datetime(2027, 3, 1, tzinfo=UTC)  # type: ignore[attr-defined]
    runtime.runner.answers["positive"] = AT_THE_BOUNDS
    run_id = await run(runtime, [DAY], date(2026, 1, 1), date(2027, 2, 4))

    view = await orchestration.run_view(runtime, run_id)
    assert len([step for step in view["steps"] if step["check"]]) == 400
    checks = view["checks"]
    assert checks["counts"] == {"passed": 0, "failed": 400}
    assert len(checks["failed"]) == orchestration.MAX_SUMMARY_FAILED_CHECKS
    assert checks["failed"][0]["result"] == AT_THE_BOUNDS.to_dict()
    for answer in (
        view,
        await orchestration.steps_view(runtime, run_id),
        await orchestration.logs_view(runtime, run_id),
        await assets.execution_view(runtime),
        await assets.partitions_view(runtime, DAY),
    ):
        assert size(answer) < READ_BUDGET_BYTES
        assert answer.get("complete", True) is True


@pytest.mark.anyio
async def test_an_asset_read_carries_at_most_100_checks_and_text_for_at_most_40():
    names = [f"c{index:03}" for index in range(120)]
    runtime = Runtime(
        MemoryLedger(),
        Runner(),
        Graph(
            {WHOLE: Asset(WHOLE, "model")},
            checks=tuple(Check(WHOLE, name) for name in names),
        ),
        tick_seconds=5.0,
        clock=Clock(),
        workflow_status=Children(),
    )
    # Every other check fails, at the bounds; the rest pass with some text.
    for index, name in enumerate(names):
        runtime.runner.answers[name] = (
            AT_THE_BOUNDS if index % 2 else CheckResult(True, "ERROR", "fine", {"n": index})
        )
    await run(runtime, [WHOLE])

    view = await assets.partitions_view(runtime, WHOLE)
    assert [check["name"] for check in view["checks"]] == names[: assets.MAX_CHECKS]
    with_text = [check for check in view["checks"] if "description" in check["latest"]]
    assert len(with_text) == assets.MAX_CHECKS_WITH_TEXT
    # Failed results are the ones that carry their text first.
    assert all(check["latest"]["passed"] is False for check in with_text)
    assert size(view) < READ_BUDGET_BYTES


async def overlapping_builds_checked_late(
    ledger: Ledger, *, daily: bool, older_check_last: bool
) -> CheckRecord:
    """Run A builds a partition and starts a slow check; run B builds it again and checks it;
    the two checks end in the order given. Returns what the ledger keeps for the partition.

    Shared with the PostgreSQL ledger's tests, so both ledgers keep the same result.
    """
    asset = f"bronze/t{uuid.uuid4().hex[:12]}"
    calendar = DailyCalendar(date(2026, 1, 1)) if daily else None
    graph = Graph(
        {asset: Asset(asset, "ingestion", calendar=calendar)}, checks=(Check(asset, "c"),)
    )
    start, end = (date(2026, 1, 1), date(2026, 1, 1)) if daily else (None, None)
    selection = Selection((asset,), start, end)
    built = plan(graph, selection, now=NOW)
    key = "2026-01-01" if daily else ""
    step = built.steps[0].id
    runs = {name: str(uuid.uuid4()) for name in ("a", "b")}
    sequences: dict[str, int] = {}
    for name, run_id in runs.items():
        _, events = Run.new(run_id, built)
        await ledger.create_run(RunRecord(run_id, selection, NOW), events)
        sequences[name] = len(events)
    # A builds the partition, then B builds it again.
    for name in ("a", "b"):
        assert await ledger.append(
            runs[name], sequences[name], [], materialized=[(asset, key, step)]
        )

    def evaluation(name: str, passed: bool, minutes: int) -> CheckEvaluation:
        return CheckEvaluation(
            asset,
            "c",
            (key,),
            f"{asset}:check:c",
            1,
            CheckResult(passed, "ERROR"),
            NOW + timedelta(minutes=minutes),
        )

    # B's check passes; A's slow check fails, before or after it.
    ends = (
        [("b", True, 2), ("a", False, 3)] if older_check_last else [("a", False, 1), ("b", True, 2)]
    )
    for name, passed, minutes in ends:
        assert await ledger.append(
            runs[name], sequences[name], [], checked=[evaluation(name, passed, minutes)]
        )
    [row] = await ledger.check_results(asset, ["c"], [key])
    assert (row.run_id == runs["b"]) is True, "the newest build's own result is kept"
    return row


@pytest.mark.anyio
@pytest.mark.parametrize("daily", [True, False], ids=["daily", "unpartitioned"])
@pytest.mark.parametrize("older_check_last", [True, False], ids=["late-older", "early-older"])
async def test_a_late_check_of_an_older_build_never_displaces_the_newest_builds_result(
    daily, older_check_last
):
    row = await overlapping_builds_checked_late(
        MemoryLedger(), daily=daily, older_check_last=older_check_last
    )
    assert row.passed is True


@pytest.mark.anyio
async def test_the_lineage_carries_a_bounded_total_of_check_results_and_says_it_is_incomplete():
    # The engine's widest graph: its asset limit, each asset with an answer read's 100 checks,
    # every check with a stored result whose names and keys are long.
    keys = [f"bronze/a_{'x' * 40}_{index:04}" for index in range(MAX_ASSETS)]
    names = [f"check_{'y' * 40}_{index:03}" for index in range(assets.MAX_CHECKS)]
    graph = Graph(
        {key: Asset(key, "ingestion") for key in keys},
        checks=tuple(Check(key, name) for key in keys for name in names),
    )
    ledger = MemoryLedger()
    runtime = Runtime(
        ledger, Runner(), graph, tick_seconds=5.0, clock=Clock(), workflow_status=Children()
    )
    selection = Selection((keys[0],))
    run_id = str(uuid.uuid4())
    _, events = Run.new(run_id, plan(graph, selection, now=NOW))
    await ledger.create_run(RunRecord(run_id, selection, NOW), events)
    evaluations = [
        CheckEvaluation(
            key, name, ("",), f"{key}:check:{name}", 1, CheckResult(False, "ERROR"), NOW
        )
        for key in keys
        for name in names
    ]
    assert await ledger.append(run_id, len(events), [], checked=evaluations)

    view = await assets.execution_view(runtime)
    carried = [check for asset in view["assets"] for check in asset.get("checks", [])]
    assert 0 < len(carried) <= assets.MAX_EXECUTION_CHECKS
    assert all(check["latest"] is not None for check in carried)
    # An asset either carries all its checks or none, and the answer says some were left out.
    assert {len(asset.get("checks", [])) for asset in view["assets"]} == {0, assets.MAX_CHECKS}
    assert view["complete"] is False
    assert size(view) < READ_BUDGET_BYTES / 2
