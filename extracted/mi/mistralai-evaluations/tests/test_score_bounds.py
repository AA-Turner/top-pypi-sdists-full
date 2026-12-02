import math

import pytest
from pydantic.types import JsonValue

from mistralai.evaluations._score_value import score_value_error
from mistralai.evaluations.execution import execute_evaluation_in_place
from mistralai.evaluations.models import (
    EvaluationRun,
    Evaluator,
    EvaluatorGroup,
    RunEvaluator,
    RunEvaluatorContext,
    Score,
    ScorerContext,
    TaskContext,
)
from mistralai.evaluations.statistics import NumericStatistics

_BOUND = "a numeric score must be between -1e+100 and 1e+100"


def _output_task(ctx: TaskContext) -> str:
    return "output"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (1e200, f"{_BOUND}, got 1e+200"),
        (-1e101, f"{_BOUND}, got -1e+101"),
        (math.inf, "a numeric score must be a finite number between -1e+100 and 1e+100, got inf"),
        (math.nan, "a numeric score must be a finite number between -1e+100 and 1e+100, got nan"),
        (10**400, f"{_BOUND}, got an integer too large for a float"),
    ],
    ids=["huge-float", "huge-negative", "infinity", "nan", "huge-int"],
)
def test_out_of_bounds_values_are_rejected(value: float, expected: str) -> None:
    assert score_value_error(value) == expected


@pytest.mark.parametrize(
    "value",
    [0, 0.5, -3, 1e100, -1e100, 10**100, True, None, "1e200", {"x": 1e200}, [math.inf]],
    ids=["zero", "float", "negative", "bound", "negative-bound", "int-at-bound", "bool", "none", "str", "dict", "list"],
)
def test_in_bounds_and_non_numeric_values_pass(value: JsonValue) -> None:
    assert score_value_error(value) is None


async def test_out_of_bounds_score_is_recorded_as_failed_and_the_run_continues() -> None:
    results: list[JsonValue | Score] = [0.5, 1e200, 1.0, Score(value=math.nan, rationale="bad")]
    scores = iter(results)

    def scorer(ctx: ScorerContext) -> JsonValue | Score:
        return next(scores)

    run = EvaluationRun(
        name="score bounds",
        task=_output_task,
        evaluators=[Evaluator(name="judge", scorer=scorer, num_scores=4)],
        dataset=[{"input": "a"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    generation = run.output_records[0].generations[0]
    assert generation.status == "success"
    statuses = [(s.status, s.value) for s in generation.scores["judge"]]
    assert statuses == [("success", 0.5), ("error", None), ("success", 1.0), ("error", None)]
    assert generation.scores["judge"][1].error == f"ValueError: {_BOUND}, got 1e+200"
    assert "finite number" in (generation.scores["judge"][3].error or "")
    stats = run.statistics["judge"]
    assert isinstance(stats, NumericStatistics)
    assert stats.count == 2
    assert stats.avg == pytest.approx(0.75)


async def test_out_of_bounds_score_in_a_group_fails_only_that_evaluator() -> None:
    def scorer(ctx: ScorerContext) -> dict[str, JsonValue]:
        return {"ok": 1, "bad": math.inf}

    group = EvaluatorGroup(name="g", scorer=scorer, evaluators=[Evaluator(name="ok"), Evaluator(name="bad")])
    run = EvaluationRun(
        name="group score bounds",
        task=_output_task,
        evaluators=[group],
        dataset=[{"input": "a"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    generation = run.output_records[0].generations[0]
    assert generation.scores["ok"][0].status == "success"
    bad = generation.scores["bad"][0]
    assert bad.status == "error"
    assert bad.value is None
    assert bad.error == "a numeric score must be a finite number between -1e+100 and 1e+100, got inf"


async def test_out_of_bounds_run_score_is_recorded_as_failed() -> None:
    def huge(ctx: RunEvaluatorContext) -> Score:
        return Score(value=-1e300)

    run = EvaluationRun(
        name="run score bounds",
        task=_output_task,
        evaluators=[Evaluator(name="judge", scorer=lambda ctx: 1)],
        run_evaluators=[RunEvaluator(name="huge", scorer=huge), RunEvaluator(name="fine", scorer=lambda ctx: 2.5)],
        dataset=[{"input": "a"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    assert run.run_scores["huge"].status == "error"
    assert run.run_scores["huge"].value is None
    assert run.run_scores["huge"].error == f"ValueError: {_BOUND}, got -1e+300"
    assert run.run_scores["fine"].value == 2.5
