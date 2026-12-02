import pytest

from mistralai.evaluations.execution import execute_evaluation_in_place, execute_scoring_in_place
from mistralai.evaluations.models import (
    EvaluationRun,
    EvaluationRunRecord,
    Evaluator,
    Generation,
    ScorerContext,
    TaskContext,
)


@pytest.mark.asyncio
@pytest.mark.parametrize("max_concurrency", [1, 4])
async def test_generation_index_reaches_task_and_scorer(max_concurrency: int) -> None:
    task_calls: list[tuple[str, int]] = []
    scorer_calls: list[tuple[str, int, str]] = []

    def task(ctx: TaskContext) -> str:
        task_calls.append((ctx.input_record["id"], ctx.generation_index))
        return f"{ctx.input_record['id']}-{ctx.generation_index}"

    def scorer(ctx: ScorerContext) -> float:
        scorer_calls.append((ctx.input_record["id"], ctx.generation_index, ctx.output))
        return float(ctx.generation_index)

    run = EvaluationRun(
        name="generation index",
        task=task,
        evaluators=[Evaluator(name="index", scorer=scorer)],
        dataset=[{"id": "a"}, {"id": "b"}],
        num_generations=3,
    )
    await execute_evaluation_in_place(run, max_concurrency=max_concurrency)

    for record_id in ("a", "b"):
        assert [i for rid, i in task_calls if rid == record_id] == [0, 1, 2]
        assert sorted((i, out) for rid, i, out in scorer_calls if rid == record_id) == [
            (0, f"{record_id}-0"),
            (1, f"{record_id}-1"),
            (2, f"{record_id}-2"),
        ]
    for record in run.output_records:
        assert [g.scores["index"][0].value for g in record.generations] == [0.0, 1.0, 2.0]


@pytest.mark.asyncio
async def test_generation_index_skips_failed_generations_without_shifting() -> None:
    def task(ctx: TaskContext) -> str:
        if ctx.generation_index == 1:
            msg = "boom"
            raise RuntimeError(msg)
        return "same output"

    seen: list[int] = []

    def scorer(ctx: ScorerContext) -> int:
        seen.append(ctx.generation_index)
        return 1

    run = EvaluationRun(
        name="generation index with a failure",
        task=task,
        evaluators=[Evaluator(name="eval", scorer=scorer)],
        dataset=[{"id": "a"}],
        num_generations=3,
    )
    await execute_evaluation_in_place(run, max_concurrency=1)

    assert [g.status for g in run.output_records[0].generations] == ["success", "error", "success"]
    assert seen == [0, 2]


@pytest.mark.asyncio
async def test_generation_index_on_rescore_matches_generation_position() -> None:
    seen: list[tuple[int, str]] = []

    def scorer(ctx: ScorerContext) -> int:
        seen.append((ctx.generation_index, ctx.output))
        return 1

    run = EvaluationRun(
        name="rescore",
        task=lambda ctx: None,
        evaluators=[Evaluator(name="eval", scorer=scorer)],
        dataset=[],
        output_records=[
            EvaluationRunRecord(
                input_record={"id": "a"},
                # Equal outputs: the index must come from the position, not from equality.
                generations=[Generation(output="x"), Generation(output="x"), Generation(output="y")],
            )
        ],
        num_generations=3,
    )
    await execute_scoring_in_place(run, max_concurrency=1)

    assert seen == [(0, "x"), (1, "x"), (2, "y")]


def test_generation_index_defaults_to_zero() -> None:
    assert TaskContext(input_record={}).generation_index == 0
    assert ScorerContext(input_record={}).generation_index == 0
