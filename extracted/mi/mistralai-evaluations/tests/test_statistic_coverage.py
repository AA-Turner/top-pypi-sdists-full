"""Coverage counters on evaluator statistics, Goal min_coverage and how run.show() reports them."""

import re

import pytest
from _pytest.capture import CaptureFixture
from pydantic import ValidationError

from mistralai.evaluations import Goal, Statistic
from mistralai.evaluations.execution import execute_evaluation_in_place
from mistralai.evaluations.goal import GoalSpec
from mistralai.evaluations.models import EvaluationRun, Evaluator, RunEvaluator, ScorerContext, TaskContext
from mistralai.evaluations.statistics import NumericStatistics, UnsupportedStatistics, coverage_ratio

_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def _task(ctx: TaskContext) -> str:
    if ctx.input_record["x"] == "bad":
        msg = "504"
        raise RuntimeError(msg)
    return "ok"


def _one(ctx: ScorerContext) -> int:
    return 1


def _judge_down(ctx: ScorerContext) -> int:
    msg = "401"
    raise RuntimeError(msg)


def _shown(run: EvaluationRun, capsys: CaptureFixture[str]) -> str:
    run.show()
    return _ANSI.sub("", capsys.readouterr().out)


@pytest.mark.asyncio
async def test_counters_split_missing_scores_by_cause() -> None:
    run = EvaluationRun(
        name="coverage",
        task=_task,
        evaluators=[Evaluator(name="exact", scorer=_one), Evaluator(name="judge", scorer=_judge_down, num_scores=3)],
        dataset=[{"x": "a"}, {"x": "b"}, {"x": "c"}, {"x": "bad"}],
    )
    await execute_evaluation_in_place(run)

    exact = run.statistics["exact"]
    assert isinstance(exact, NumericStatistics)
    assert (exact.count, exact.expected_count, exact.task_error_count, exact.scorer_error_count) == (3, 4, 1, 0)
    assert coverage_ratio(exact) == 0.75
    # A failed generation's scores count as task errors only, never also as scorer errors.
    assert run.statistics["judge"] == UnsupportedStatistics(
        count=0, expected_count=12, task_error_count=3, scorer_error_count=9
    )
    failed = next(record for record in run.output_records if record.input_record["x"] == "bad")
    assert failed.statistics["exact"].expected_count == 1
    assert failed.generations[0].statistics["exact"].task_error_count == 1


@pytest.mark.asyncio
async def test_show_prints_counters_and_fails_goal_below_min_coverage(capsys: CaptureFixture[str]) -> None:
    run = EvaluationRun(
        name="gate",
        task=_task,
        evaluators=[
            Evaluator(name="exact", scorer=_one, statistics=[Statistic.avg(goal=Goal.gte(0.8, min_coverage=0.95))])
        ],
        dataset=[{"x": "a"}, {"x": "b"}, {"x": "c"}, {"x": "bad"}],
    )
    await execute_evaluation_in_place(run)

    out = _shown(run, capsys)
    assert "scored 3 / expected 4 (task errors 1, scorer errors 0)" in out
    assert "FAIL (coverage 75% < 95%)" in out
    assert "PASS" not in out


@pytest.mark.asyncio
async def test_goal_without_value_fails_below_min_coverage(capsys: CaptureFixture[str]) -> None:
    run = EvaluationRun(
        name="judge down",
        task=_task,
        evaluators=[
            Evaluator(
                name="judge", scorer=_judge_down, statistics=[Statistic.avg(goal=Goal.gte(0.8, min_coverage=0.5))]
            )
        ],
        dataset=[{"x": "a"}, {"x": "b"}],
    )
    await execute_evaluation_in_place(run)

    # Failed tasks or scorers: the "no successful score" reason wins over the coverage one.
    assert "FAIL (0/2 scores, 2 scorer errors)" in _shown(run, capsys)


def _no_value(ctx: ScorerContext) -> None:
    return None


@pytest.mark.asyncio
async def test_unscorable_goal_fails_below_min_coverage(capsys: CaptureFixture[str]) -> None:
    run = EvaluationRun(
        name="unscorable",
        task=_task,
        evaluators=[
            Evaluator(name="judge", scorer=_no_value, statistics=[Statistic.avg(goal=Goal.gte(0.8, min_coverage=0.5))])
        ],
        dataset=[{"x": "a"}, {"x": "b"}],
    )
    await execute_evaluation_in_place(run)

    assert "FAIL (coverage 0% < 50%)" in _shown(run, capsys)


@pytest.mark.asyncio
async def test_goal_passes_when_coverage_meets_min_coverage(capsys: CaptureFixture[str]) -> None:
    run = EvaluationRun(
        name="covered",
        task=_task,
        evaluators=[
            Evaluator(name="exact", scorer=_one, statistics=[Statistic.avg(goal=Goal.gte(0.8, min_coverage=0.5))])
        ],
        dataset=[{"x": "a"}, {"x": "bad"}],
    )
    await execute_evaluation_in_place(run)

    out = _shown(run, capsys)
    assert "PASS" in out
    assert "coverage" not in out


@pytest.mark.asyncio
async def test_coverage_reason_shows_a_decimal_when_rounding_collides(capsys: CaptureFixture[str]) -> None:
    dataset = [{"x": "a"}] * 999 + [{"x": "bad"}]
    run = EvaluationRun(
        name="rounding",
        task=_task,
        evaluators=[
            Evaluator(name="exact", scorer=_one, statistics=[Statistic.avg(goal=Goal.gte(0.8, min_coverage=0.9995))])
        ],
        dataset=dataset,
    )
    await execute_evaluation_in_place(run)

    assert "FAIL (coverage 99.9% < 100.0%)" in _shown(run, capsys)


def test_min_coverage_must_be_a_share() -> None:
    assert Goal.gte(0.8, min_coverage=0.95).min_coverage == 0.95
    with pytest.raises(ValidationError, match="min_coverage must be between 0 and 1"):
        GoalSpec(operator="gte", value=0.8, min_coverage=1.5)


def test_run_evaluator_rejects_min_coverage() -> None:
    with pytest.raises(ValidationError, match="min_coverage"):
        RunEvaluator(name="gate", scorer=lambda ctx: 1.0, goal=Goal.gte(0.8, min_coverage=0.9))


def test_old_statistics_have_unknown_coverage() -> None:
    stats = NumericStatistics(avg=1.0, min=1.0, max=1.0, std=0.0, count=2)
    assert coverage_ratio(stats) is None
    assert Goal.gte(0.8, min_coverage=0.95).covers(None)
