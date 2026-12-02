import asyncio
import time
import uuid
from datetime import UTC, date, datetime
from typing import Any

import pytest
from pydantic import BaseModel
from pydantic.types import JsonValue

from mistralai.evaluations.execution import (
    _get_progress,
    _update_generation_statistics,
    _update_record_statistics,
    _update_run_statistics,
    execute_evaluation_in_place,
    execute_scoring_in_place,
    resolve_run_metadata,
)
from mistralai.evaluations.models import (
    EvaluationRun,
    EvaluationRunRecord,
    Evaluator,
    Generation,
    InputRecord,
    RecordMetadataContext,
    RunEvaluator,
    RunEvaluatorContext,
    RunMetadataContext,
    Score,
    ScorerContext,
    System,
    TaskContext,
    _Score,
)
from mistralai.evaluations.statistics import CategoricalStatistics, NumericStatistics, UnsupportedStatistics

# --- Reusable helpers ---


def _output_task(ctx: TaskContext) -> str:
    return "output"


def _always_one(ctx: ScorerContext) -> int:
    return 1


@pytest.fixture
def evaluator() -> Evaluator:
    return Evaluator(
        name="test_eval",
        scorer=_always_one,
        num_scores=2,
    )


def test_generation_statistics_are_updated(evaluator: Evaluator) -> None:
    generation = Generation(
        output="test output",
        scores={evaluator.name: [_Score(value=1), _Score(value=2)]},
    )
    _update_generation_statistics(generation, evaluator)
    stat = generation.statistics[evaluator.name]
    assert isinstance(stat, NumericStatistics)
    assert stat.avg == 1.5
    assert stat.min == 1.0
    assert stat.max == 2.0
    assert stat.count == 2


def test_record_statistics_are_updated(evaluator: Evaluator) -> None:
    generation1 = Generation(
        output="output1",
        scores={evaluator.name: [_Score(value=1), _Score(value=2)]},
    )
    generation2 = Generation(
        output="output2",
        scores={evaluator.name: [_Score(value=3)]},
    )
    run_record = EvaluationRunRecord(
        input_record={"input": "test"},
        generations=[generation1, generation2],
    )
    _update_record_statistics(run_record, evaluator)
    stat = run_record.statistics[evaluator.name]
    assert isinstance(stat, NumericStatistics)
    assert stat.avg == 2.0
    assert stat.count == 3


def test_run_statistics_are_updated(evaluator: Evaluator) -> None:
    record1 = EvaluationRunRecord(
        input_record={"input": "test1"},
        generations=[Generation(output="o1", scores={evaluator.name: [_Score(value=10), _Score(value=20)]})],
    )
    record2 = EvaluationRunRecord(
        input_record={"input": "test2"},
        generations=[Generation(output="o2", scores={evaluator.name: [_Score(value=30)]})],
    )
    run = EvaluationRun(
        name="test run",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[],
        output_records=[record1, record2],
        num_generations=1,
    )
    _update_run_statistics(run, evaluator)
    stat = run.statistics[evaluator.name]
    assert isinstance(stat, NumericStatistics)
    assert stat.avg == 20.0
    assert stat.count == 3


@pytest.mark.asyncio
async def test_on_record_complete_callback_is_called_for_each_record(evaluator: Evaluator) -> None:
    completed: list[tuple[int, EvaluationRunRecord]] = []

    async def on_record_complete(index: int, record: EvaluationRunRecord) -> None:
        completed.append((index, record))

    def task(ctx: TaskContext) -> str:
        return f"output for {ctx.input_record['input']}"

    run = EvaluationRun(
        name="callback test",
        task=task,
        evaluators=[evaluator],
        dataset=[{"input": "a"}, {"input": "b"}, {"input": "c"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run, on_record_complete=on_record_complete)

    assert len(completed) == 3
    assert [idx for idx, _ in completed] == [0, 1, 2]
    # Each record should be fully processed when the callback fires
    for _, record in completed:
        assert len(record.generations) == 1
        assert len(record.generations[0].scores[evaluator.name]) == evaluator.num_scores


@pytest.mark.asyncio
async def test_execute_uses_preallocated_run_records(evaluator: Evaluator) -> None:
    run = EvaluationRun(
        name="managed dataset run",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "a"}],
        output_records=[EvaluationRunRecord(input_record={"input": "a"}, dataset_record_id="record-1")],
    )

    await execute_evaluation_in_place(run)

    assert run.output_records[0].dataset_record_id == "record-1"
    assert len(run.output_records[0].generations) == 1


@pytest.mark.asyncio
async def test_execute_rejects_preallocated_records_that_do_not_match_dataset(evaluator: Evaluator) -> None:
    run = EvaluationRun(
        name="mismatched dataset run",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "expected"}],
        output_records=[EvaluationRunRecord(input_record={"input": "different"})],
    )

    with pytest.raises(ValueError, match="Evaluation run records must match its dataset"):
        await execute_evaluation_in_place(run)


@pytest.mark.asyncio
async def test_execute_evaluation_complete_pipeline_with_minimal_setup(evaluator: Evaluator) -> None:
    def task(ctx: TaskContext) -> str:
        return f"output for {ctx.input_record['input']}"

    run = EvaluationRun(
        name="minimal test",
        task=task,
        evaluators=[evaluator],
        dataset=[{"input": "test"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    # Verify generations
    assert len(run.output_records) == 1
    assert len(run.output_records[0].generations) == 1
    generation = run.output_records[0].generations[0]
    assert generation.output == "output for test"

    # Verify scores
    assert len(generation.scores[evaluator.name]) == 2
    assert all(s.value == 1 for s in generation.scores[evaluator.name])

    # Verify statistics at all levels
    gen_stat = generation.statistics[evaluator.name]
    assert isinstance(gen_stat, NumericStatistics)
    assert gen_stat.avg == 1.0

    record_stat = run.output_records[0].statistics[evaluator.name]
    assert isinstance(record_stat, NumericStatistics)
    assert record_stat.avg == 1.0

    run_stat = run.statistics[evaluator.name]
    assert isinstance(run_stat, NumericStatistics)
    assert run_stat.avg == 1.0


@pytest.mark.asyncio
async def test_execute_evaluation_works_with_async_generation_and_score_functions() -> None:
    async def async_task(ctx: TaskContext) -> str:
        await asyncio.sleep(0.0001)
        return f"async output for {ctx.input_record['input']}"

    async def async_scorer(ctx: ScorerContext) -> int:
        await asyncio.sleep(0.0001)
        return 42

    evaluator = Evaluator(
        name="async_eval",
        scorer=async_scorer,
    )
    run = EvaluationRun(
        name="async test",
        task=async_task,
        evaluators=[evaluator],
        dataset=[{"input": "test"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    assert run.output_records[0].generations[0].output == "async output for test"
    assert run.output_records[0].generations[0].scores[evaluator.name][0].value == 42
    stat = run.output_records[0].generations[0].statistics[evaluator.name]
    assert isinstance(stat, NumericStatistics)
    assert stat.avg == 42.0


@pytest.mark.asyncio
async def test_execute_evaluation_with_multiple_evaluators_keeps_scores_separate() -> None:
    def scorer_10(ctx: ScorerContext) -> int:
        return 10

    def scorer_20(ctx: ScorerContext) -> int:
        return 20

    evaluator1 = Evaluator(name="eval1", scorer=scorer_10)
    evaluator2 = Evaluator(name="eval2", scorer=scorer_20)
    run = EvaluationRun(
        name="multi evaluator test",
        task=_output_task,
        evaluators=[evaluator1, evaluator2],
        dataset=[{"input": "test"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    generation = run.output_records[0].generations[0]
    assert generation.scores["eval1"][0].value == 10
    assert generation.scores["eval2"][0].value == 20

    gen_stat1 = generation.statistics["eval1"]
    assert isinstance(gen_stat1, NumericStatistics)
    assert gen_stat1.avg == 10
    gen_stat2 = generation.statistics["eval2"]
    assert isinstance(gen_stat2, NumericStatistics)
    assert gen_stat2.avg == 20

    record_stat1 = run.output_records[0].statistics["eval1"]
    assert isinstance(record_stat1, NumericStatistics)
    assert record_stat1.avg == 10
    record_stat2 = run.output_records[0].statistics["eval2"]
    assert isinstance(record_stat2, NumericStatistics)
    assert record_stat2.avg == 20

    run_stat1 = run.statistics["eval1"]
    assert isinstance(run_stat1, NumericStatistics)
    assert run_stat1.avg == 10
    run_stat2 = run.statistics["eval2"]
    assert isinstance(run_stat2, NumericStatistics)
    assert run_stat2.avg == 20


@pytest.mark.asyncio
async def test_execute_evaluation_with_categorical_scores() -> None:
    def scorer(ctx: ScorerContext) -> str:
        return "high"

    evaluator = Evaluator(
        name="confidence",
        scorer=scorer,
        num_scores=3,
    )
    run = EvaluationRun(
        name="categorical test",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "test"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    stat = run.statistics["confidence"]
    assert isinstance(stat, CategoricalStatistics)
    assert stat.frequencies == {"high": 3}
    assert stat.count == 3


@pytest.mark.asyncio
async def test_execute_evaluation_handles_empty_inputs_without_error(evaluator: Evaluator) -> None:
    run = EvaluationRun(
        name="empty test",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    assert len(run.output_records) == 0
    assert len(run.statistics) == 0


@pytest.mark.asyncio
async def test_execute_evaluation_creates_correct_number_of_generations_and_scores(evaluator: Evaluator) -> None:
    num_inputs = 2
    num_generations = 3
    num_scores = 5
    evaluator.num_scores = num_scores

    run = EvaluationRun(
        name="count test",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": f"test{i}"} for i in range(num_inputs)],
        num_generations=num_generations,
    )
    await execute_evaluation_in_place(run)

    # Total generations: num_inputs * num_generations
    total_generations = sum(len(record.generations) for record in run.output_records)
    assert total_generations == num_inputs * num_generations

    # Total scores (per evaluator): num_inputs * num_generations * num_scores
    total_scores = sum(
        len(generation.scores[evaluator.name]) for record in run.output_records for generation in record.generations
    )
    assert total_scores == num_inputs * num_generations * num_scores


def test_get_progress_returns_zero_for_empty_run(evaluator: Evaluator) -> None:
    run = EvaluationRun(
        name="empty run",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[],
        num_generations=1,
    )
    assert _get_progress(run) == "0%"


def test_get_progress_returns_zero_at_start(evaluator: Evaluator) -> None:
    run = EvaluationRun(
        name="test run",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "test"}],
        num_generations=2,
    )
    assert _get_progress(run) == "0%"


def test_get_progress_calculates_correctly_with_partial_completion(evaluator: Evaluator) -> None:
    run = EvaluationRun(
        name="test run",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "test1"}, {"input": "test2"}],
        num_generations=2,
    )

    # Total work = 4 generations + 8 scores = 12
    # Add one record with 1 generation having 1 score
    record1 = EvaluationRunRecord(
        input_record={"input": "test1"},
        generations=[Generation(output="output1", scores={evaluator.name: [_Score(value=1)]})],
    )
    run.output_records.append(record1)

    # Done: 1 generations + 1 scores = 2 out of 12 = 16,7%
    assert _get_progress(run) == "16%"


def test_get_progress_calculates_correctly_with_completed_run(sample_complex_run: EvaluationRun) -> None:
    assert _get_progress(sample_complex_run) == "100%"


def test_get_progress_reaches_100_when_all_generations_fail(evaluator: Evaluator) -> None:
    run = EvaluationRun(
        name="all fail",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "a"}, {"input": "b"}],
        num_generations=1,
        output_records=[
            EvaluationRunRecord(
                input_record={"input": "a"},
                generations=[Generation(output=None, status="error", error="boom")],
            ),
            EvaluationRunRecord(
                input_record={"input": "b"},
                generations=[Generation(output=None, status="error", error="boom")],
            ),
        ],
    )
    assert _get_progress(run) == "100%"


def test_get_progress_with_mixed_success_and_failure(evaluator: Evaluator) -> None:
    run = EvaluationRun(
        name="mixed",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "a"}, {"input": "b"}],
        num_generations=1,
    )
    # Total work = 2 generations + 2*2 scores = 6
    # Record 1: successful generation with 2 scores done -> 1 + 2 = 3
    # Record 2: failed generation -> 1 + 2 phantom scores = 3
    # Total done = 6 -> 100%
    run.output_records = [
        EvaluationRunRecord(
            input_record={"input": "a"},
            generations=[Generation(output="ok", scores={evaluator.name: [_Score(value=1), _Score(value=2)]})],
        ),
        EvaluationRunRecord(
            input_record={"input": "b"},
            generations=[Generation(output=None, status="error", error="boom")],
        ),
    ]
    assert _get_progress(run) == "100%"


# --- Failure handling tests ---


@pytest.mark.asyncio
async def test_failing_generator_records_error_and_continues() -> None:
    def flaky_generator(ctx: TaskContext) -> str:
        if ctx.input_record["input"] == "bad":
            msg = "generation exploded"
            raise RuntimeError(msg)
        return f"output for {ctx.input_record['input']}"

    evaluator = Evaluator(name="eval", scorer=_always_one)
    run = EvaluationRun(
        name="failing gen test",
        task=flaky_generator,
        evaluators=[evaluator],
        dataset=[{"input": "good"}, {"input": "bad"}, {"input": "also good"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    assert len(run.output_records) == 3

    # First record: success
    gen0 = run.output_records[0].generations[0]
    assert gen0.status == "success"
    assert gen0.output == "output for good"
    assert len(gen0.scores["eval"]) == 1

    # Second record: failed generation, no scores
    gen1 = run.output_records[1].generations[0]
    assert gen1.status == "error"
    assert gen1.output is None
    assert "generation exploded" in (gen1.error or "")
    assert len(gen1.scores) == 0

    # Third record: success (run continued past failure)
    gen2 = run.output_records[2].generations[0]
    assert gen2.status == "success"
    assert gen2.output == "output for also good"


@pytest.mark.asyncio
async def test_failing_scorer_records_error_and_other_evaluators_still_run() -> None:
    def bad_scorer(ctx: ScorerContext) -> JsonValue:
        msg = "scorer broke"
        raise ValueError(msg)

    eval_ok = Evaluator(name="ok_eval", scorer=_always_one)
    eval_bad = Evaluator(name="bad_eval", scorer=bad_scorer)
    run = EvaluationRun(
        name="failing scorer test",
        task=_output_task,
        evaluators=[eval_ok, eval_bad],
        dataset=[{"input": "test"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    generation = run.output_records[0].generations[0]
    assert generation.status == "success"

    # ok_eval scored successfully
    assert len(generation.scores["ok_eval"]) == 1
    assert generation.scores["ok_eval"][0].status == "success"
    assert generation.scores["ok_eval"][0].value == 1

    # bad_eval recorded a failure
    assert len(generation.scores["bad_eval"]) == 1
    assert generation.scores["bad_eval"][0].status == "error"
    assert generation.scores["bad_eval"][0].value is None
    assert "scorer broke" in (generation.scores["bad_eval"][0].error or "")


@pytest.mark.asyncio
async def test_statistics_exclude_failed_scores() -> None:
    call_count = 0

    def sometimes_failing_scorer(ctx: ScorerContext) -> int:
        nonlocal call_count
        call_count += 1
        if call_count % 2 == 0:
            msg = "flaky"
            raise RuntimeError(msg)
        return 10

    evaluator = Evaluator(name="flaky", scorer=sometimes_failing_scorer, num_scores=4)
    run = EvaluationRun(
        name="stats exclude failed test",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "test"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    generation = run.output_records[0].generations[0]
    scores = generation.scores["flaky"]
    assert len(scores) == 4
    assert sum(1 for s in scores if s.status == "success") == 2
    assert sum(1 for s in scores if s.status == "error") == 2

    # Statistics should only reflect successful scores
    stat = generation.statistics["flaky"]
    assert isinstance(stat, NumericStatistics)
    assert stat.count == 2
    assert stat.avg == 10.0


# --- Score return type tests ---


@pytest.mark.asyncio
async def test_scorer_returning_score_object_preserves_value_and_rationale() -> None:
    def scorer_with_rationale(ctx: ScorerContext) -> Score:
        return Score(value=0.8, rationale="The answer is factually correct", metadata={"source": "llm-judge"})

    evaluator = Evaluator(name="judge", scorer=scorer_with_rationale)
    run = EvaluationRun(
        name="score return test",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "test"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    score = run.output_records[0].generations[0].scores["judge"][0]
    assert score.value == 0.8
    assert score.rationale == "The answer is factually correct"
    assert score.metadata == {"source": "llm-judge"}
    assert score.status == "success"


@pytest.mark.asyncio
async def test_all_generations_fail_run_completes_with_only_coverage_counters() -> None:
    def always_failing_generator(ctx: TaskContext) -> str:
        msg = "always fails"
        raise RuntimeError(msg)

    evaluator = Evaluator(name="eval", scorer=_always_one)
    run = EvaluationRun(
        name="all fail test",
        task=always_failing_generator,
        evaluators=[evaluator],
        dataset=[{"input": "a"}, {"input": "b"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    assert len(run.output_records) == 2
    for record in run.output_records:
        assert record.generations[0].status == "error"
        assert len(record.generations[0].scores) == 0
    # Nothing was scored, but the statistics still say why: every expected score was lost to the task.
    assert run.statistics == {
        "eval": UnsupportedStatistics(count=0, expected_count=2, task_error_count=2, scorer_error_count=0)
    }


# --- Run evaluator tests ---


@pytest.mark.asyncio
async def test_run_evaluators_receive_all_context_fields() -> None:
    """Run evaluator scorer receives records, statistics, and metadata."""
    captured_context: list[RunEvaluatorContext] = []

    def capture_scorer(ctx: RunEvaluatorContext) -> Score:
        captured_context.append(ctx)
        return Score(value=True, rationale="All checks passed", metadata={"source": "test"})

    def acc_scorer(ctx: ScorerContext) -> int:
        return 1 if ctx.output == "yes" else 0

    def task(ctx: TaskContext) -> str:
        return "yes"

    evaluator = Evaluator(name="acc", scorer=acc_scorer)
    run = EvaluationRun(
        name="run eval context test",
        task=task,
        evaluators=[evaluator],
        run_evaluators=[RunEvaluator(name="check_context", scorer=capture_scorer)],
        dataset=[{"input": "a", "expected": "yes"}, {"input": "b", "expected": "no"}],
        num_generations=1,
        metadata={"version": "1.0"},
    )
    await execute_evaluation_in_place(run)

    assert len(captured_context) == 1
    ctx = captured_context[0]

    # records: list of {input, output} pairs
    assert len(ctx.records) == 2
    assert ctx.records[0].input["input"] == "a"
    assert ctx.records[1].input["input"] == "b"
    assert len(ctx.records[0].output.generations) == 1
    assert ctx.records[0].output.generations[0].output == "yes"

    # statistics: run-level stats from evaluators
    assert "acc" in ctx.statistics
    assert isinstance(ctx.statistics["acc"], NumericStatistics)
    assert ctx.statistics["acc"].avg == 1.0

    # metadata
    assert ctx.metadata["version"] == "1.0"

    # run_scores should contain the Score result with rationale and metadata
    assert run.run_scores["check_context"].value is True
    assert run.run_scores["check_context"].rationale == "All checks passed"
    assert run.run_scores["check_context"].metadata == {"source": "test"}
    assert run.run_scores["check_context"].status == "success"


@pytest.mark.asyncio
async def test_run_evaluators_can_access_individual_record_scores() -> None:
    """Run evaluator that iterates over records to compute a custom metric."""

    def count_perfect_records(ctx: RunEvaluatorContext) -> int:
        count = 0
        for record in ctx.records:
            for gen in record.output.generations:
                for scores in gen.scores.values():
                    if all(s.status == "success" and s.value == 1 for s in scores):
                        count += 1
        return count

    def correct_scorer(ctx: ScorerContext) -> int:
        return 1 if ctx.input_record["expected"] == ctx.output else 0

    def task(ctx: TaskContext) -> str:
        return str(ctx.input_record["expected"])

    evaluator = Evaluator(name="correct", scorer=correct_scorer)
    run = EvaluationRun(
        name="record access test",
        task=task,
        evaluators=[evaluator],
        run_evaluators=[RunEvaluator(name="perfect_count", scorer=count_perfect_records)],
        dataset=[
            {"input": "a", "expected": "yes"},
            {"input": "b", "expected": "no"},
        ],
        num_generations=2,
    )
    await execute_evaluation_in_place(run)

    # All generations return expected value, so all 4 generations are perfect
    assert run.run_scores["perfect_count"].value == 4


@pytest.mark.asyncio
async def test_run_evaluators_execute_after_regular_evaluators() -> None:
    """Run evaluators see fully computed statistics from regular evaluators."""

    def check_stats(ctx: RunEvaluatorContext) -> bool:
        stat = ctx.statistics.get("score")
        return stat is not None and isinstance(stat, NumericStatistics) and stat.avg == 5.0

    def scorer_5(ctx: ScorerContext) -> int:
        return 5

    evaluator = Evaluator(name="score", scorer=scorer_5)
    run = EvaluationRun(
        name="ordering test",
        task=_output_task,
        evaluators=[evaluator],
        run_evaluators=[RunEvaluator(name="stats_check", scorer=check_stats)],
        dataset=[{"input": "test"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    assert run.run_scores["stats_check"].value is True


@pytest.mark.asyncio
async def test_multiple_run_evaluators() -> None:
    """Multiple run evaluators each produce independent results."""

    def above_5_scorer(ctx: RunEvaluatorContext) -> bool:
        stat = ctx.statistics.get("val")
        return isinstance(stat, NumericStatistics) and stat.avg is not None and stat.avg > 5

    def below_20_scorer(ctx: RunEvaluatorContext) -> bool:
        stat = ctx.statistics.get("val")
        return isinstance(stat, NumericStatistics) and stat.avg is not None and stat.avg < 20

    def scorer_10(ctx: ScorerContext) -> int:
        return 10

    evaluator = Evaluator(name="val", scorer=scorer_10)
    run = EvaluationRun(
        name="multi run eval test",
        task=_output_task,
        evaluators=[evaluator],
        run_evaluators=[
            RunEvaluator(name="above_5", scorer=above_5_scorer),
            RunEvaluator(name="below_20", scorer=below_20_scorer),
        ],
        dataset=[{"input": "test"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    assert run.run_scores["above_5"].value is True
    assert run.run_scores["below_20"].value is True


@pytest.mark.asyncio
async def test_failing_run_evaluator_does_not_block_others() -> None:
    """A failing run evaluator logs a warning but other run evaluators still execute."""

    def bad_scorer(ctx: RunEvaluatorContext) -> JsonValue:
        msg = "run evaluator exploded"
        raise RuntimeError(msg)

    evaluator = Evaluator(name="val", scorer=_always_one)
    run = EvaluationRun(
        name="failing run eval test",
        task=_output_task,
        evaluators=[evaluator],
        run_evaluators=[
            RunEvaluator(name="bad", scorer=bad_scorer),
            RunEvaluator(name="good", scorer=lambda ctx: True),
        ],
        dataset=[{"input": "test"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    assert run.run_scores["bad"].status == "error"
    assert "run evaluator exploded" in (run.run_scores["bad"].error or "")
    assert run.run_scores["bad"].value is None
    assert run.run_scores["good"].value is True


@pytest.mark.asyncio
async def test_async_run_evaluator() -> None:
    """Run evaluators can be async functions."""

    async def async_scorer(ctx: RunEvaluatorContext) -> float:
        await asyncio.sleep(0.0001)
        stat = ctx.statistics.get("val")
        if isinstance(stat, NumericStatistics) and stat.avg is not None:
            return stat.avg * 2
        return 0.0

    def scorer_7(ctx: ScorerContext) -> int:
        return 7

    evaluator = Evaluator(name="val", scorer=scorer_7)
    run = EvaluationRun(
        name="async run eval test",
        task=_output_task,
        evaluators=[evaluator],
        run_evaluators=[RunEvaluator(name="doubled", scorer=async_scorer)],
        dataset=[{"input": "test"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    assert run.run_scores["doubled"].value == 14.0


@pytest.mark.asyncio
async def test_run_evaluators_skipped_when_none_defined() -> None:
    """When no run evaluators are defined, run_scores stays empty."""
    evaluator = Evaluator(name="val", scorer=_always_one)
    run = EvaluationRun(
        name="no run eval test",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "test"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    assert len(run.run_scores) == 0


# --- Concurrency tests ---


@pytest.mark.asyncio
async def test_concurrent_execution_produces_same_results_as_sequential() -> None:
    """Concurrent and sequential execution should produce identical final results."""
    dataset = [{"input": f"test{i}"} for i in range(10)]

    def task(ctx: TaskContext) -> str:
        return f"output for {ctx.input_record['input']}"

    def len_scorer(ctx: ScorerContext) -> int:
        return len(str(ctx.output))

    def make_run() -> EvaluationRun:
        return EvaluationRun(
            name="concurrency test",
            task=task,
            evaluators=[Evaluator(name="eval", scorer=len_scorer, num_scores=2)],
            dataset=dataset,
            num_generations=2,
        )

    sequential_run = make_run()
    await execute_evaluation_in_place(sequential_run, max_concurrency=1)

    concurrent_run = make_run()
    await execute_evaluation_in_place(concurrent_run, max_concurrency=5)

    assert len(sequential_run.output_records) == len(concurrent_run.output_records) == 10
    for seq_rec, conc_rec in zip(sequential_run.output_records, concurrent_run.output_records, strict=True):
        assert len(seq_rec.generations) == len(conc_rec.generations)
        for seq_gen, conc_gen in zip(seq_rec.generations, conc_rec.generations, strict=True):
            assert seq_gen.output == conc_gen.output
            assert seq_gen.scores.keys() == conc_gen.scores.keys()
            for name in seq_gen.scores:
                seq_values = [s.value for s in seq_gen.scores[name]]
                conc_values = [s.value for s in conc_gen.scores[name]]
                assert seq_values == conc_values

    # Run-level statistics and metrics should match
    assert sequential_run.statistics == concurrent_run.statistics


@pytest.mark.asyncio
async def test_concurrent_execution_is_faster_than_sequential() -> None:
    """With async tasks, concurrent execution should be meaningfully faster."""
    num_records = 10
    sleep_time = 0.05  # 50ms per record

    async def slow_task(ctx: TaskContext) -> str:
        await asyncio.sleep(sleep_time)
        return "done"

    evaluator = Evaluator(name="eval", scorer=_always_one)
    dataset = [{"input": f"test{i}"} for i in range(num_records)]

    run = EvaluationRun(
        name="speed test",
        task=slow_task,
        evaluators=[evaluator],
        dataset=dataset,
        num_generations=1,
    )
    start = time.monotonic()
    await execute_evaluation_in_place(run, max_concurrency=num_records)
    concurrent_time = time.monotonic() - start

    # Sequential would take ~num_records * sleep_time = 0.5s
    # Concurrent should take ~sleep_time = 0.05s (plus overhead)
    # Assert it's at least 3x faster than sequential estimate
    sequential_estimate = num_records * sleep_time
    assert concurrent_time < sequential_estimate / 3


# --- Native Python types tests (OFFEV-12) ---


class _Doc(BaseModel):
    title: str
    word_count: int


@pytest.mark.asyncio
async def test_native_python_types_in_dataset() -> None:
    """InputRecord accepts datetime, UUID, Pydantic models, and other native Python types."""
    dataset: list[InputRecord] = [
        {
            "query": "What is ML?",
            "doc": _Doc(title="ML Intro", word_count=1500),
            "created_at": datetime(2025, 6, 15, 10, 30, tzinfo=UTC),
            "due_date": date(2025, 7, 1),
            "record_id": uuid.UUID("12345678-1234-5678-1234-567812345678"),
            "groundtruth": "machine learning",
        },
    ]

    def task(ctx: TaskContext) -> str:
        doc = ctx.input_record["doc"]
        return f"Answer about {ctx.input_record['query']}: {doc.title}"

    def scorer(ctx: ScorerContext) -> int:
        return 1 if str(ctx.input_record["groundtruth"]) in str(ctx.output).lower() else 0

    run = EvaluationRun(
        name="native types test",
        task=task,
        evaluators=[Evaluator(name="containment", scorer=scorer)],
        dataset=dataset,
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    assert len(run.output_records) == 1
    gen = run.output_records[0].generations[0]
    assert gen.status == "success"
    assert "ML Intro" in str(gen.output)
    # Scorer can access native types from input_record
    assert gen.scores["containment"][0].value == 0  # "machine learning" not in output


# --- Native output types tests (OFFEV-184) ---


class _Extraction(BaseModel):
    facts: list[str]
    confidence: float


@pytest.mark.asyncio
async def test_pydantic_model_output() -> None:
    """Task can return a Pydantic model -- stored as-is in memory, serialized at upload."""
    dataset: list[InputRecord] = [{"text": "Python was created in 1991."}]

    def task(ctx: TaskContext) -> _Extraction:
        return _Extraction(facts=["created in 1991"], confidence=0.95)

    def scorer(ctx: ScorerContext) -> float:
        return float(ctx.output.confidence)

    run = EvaluationRun(
        name="pydantic output",
        task=task,
        evaluators=[Evaluator(name="confidence", scorer=scorer)],
        dataset=dataset,
    )
    await execute_evaluation_in_place(run)

    gen = run.output_records[0].generations[0]
    assert gen.status == "success"
    assert isinstance(gen.output, _Extraction)
    assert gen.output.facts == ["created in 1991"]
    assert gen.output.confidence == 0.95
    assert gen.scores["confidence"][0].value == 0.95


# --- Legacy positional-args tests (ensure backward compatibility) ---


@pytest.mark.asyncio
async def test_legacy_task_with_system_positional_arg() -> None:
    """Legacy task(input_record, system) receives system as second positional arg."""

    def task(input_record: dict[str, Any], system: System) -> str:
        return f"model={system.params['model']}, input={input_record['input']}"

    evaluator = Evaluator(name="eval", scorer=lambda input_record, output: 1)
    run = EvaluationRun(
        name="legacy system test",
        task=task,
        evaluators=[evaluator],
        dataset=[{"input": "hello"}],
        num_generations=1,
        system=System(name="test-system", params={"model": "mistral-small"}),
    )
    await execute_evaluation_in_place(run)
    assert run.output_records[0].generations[0].output == "model=mistral-small, input=hello"


@pytest.mark.asyncio
async def test_legacy_task_without_system() -> None:
    """Legacy task(input_record) works without system."""

    def task(input_record: dict[str, Any]) -> str:
        return f"output for {input_record['input']}"

    evaluator = Evaluator(name="eval", scorer=lambda input_record, output: 1)
    run = EvaluationRun(
        name="legacy no system test",
        task=task,
        evaluators=[evaluator],
        dataset=[{"input": "test"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)
    assert run.output_records[0].generations[0].output == "output for test"


@pytest.mark.asyncio
async def test_legacy_scorer_positional_args() -> None:
    """Legacy scorer(input_record, output) receives both args."""

    def scorer(input_record: dict[str, Any], output: Any) -> int:
        return 1 if input_record["expected"] in str(output) else 0

    run = EvaluationRun(
        name="legacy scorer test",
        task=lambda input_record: input_record["expected"],
        evaluators=[Evaluator(name="accuracy", scorer=scorer)],
        dataset=[{"input": "test", "expected": "yes"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)
    # Task returns "yes", scorer checks "yes" in "yes" -> 1
    assert run.output_records[0].generations[0].scores["accuracy"][0].value == 1


# --- Context objects tests (TaskContext / ScorerContext) ---


@pytest.mark.asyncio
async def test_context_style_task_receives_input_record() -> None:
    """TaskContext-style task receives the input record."""

    def task(ctx: TaskContext) -> str:
        return f"output for {ctx.input_record['input']}"

    evaluator = Evaluator(name="eval", scorer=_always_one)
    run = EvaluationRun(
        name="context task test",
        task=task,
        evaluators=[evaluator],
        dataset=[{"input": "hello"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    assert run.output_records[0].generations[0].output == "output for hello"


@pytest.mark.asyncio
async def test_context_style_task_accesses_system_params() -> None:
    """TaskContext-style task can read system.params without assertion."""

    def task(ctx: TaskContext) -> str:
        return f"model={ctx.system.params['model']}"

    evaluator = Evaluator(name="eval", scorer=_always_one)
    run = EvaluationRun(
        name="context system test",
        task=task,
        evaluators=[evaluator],
        dataset=[{"input": "test"}],
        num_generations=1,
        system=System(name="test-system", params={"model": "mistral-small"}),
    )
    await execute_evaluation_in_place(run)

    assert run.output_records[0].generations[0].output == "model=mistral-small"


@pytest.mark.asyncio
async def test_context_style_scorer_receives_input_and_output() -> None:
    """ScorerContext-style scorer receives input_record and output."""

    def scorer(ctx: ScorerContext) -> int:
        return 1 if ctx.input_record["expected"] in str(ctx.output) else 0

    def task(ctx: TaskContext) -> str:
        return str(ctx.input_record["expected"])

    evaluator = Evaluator(name="accuracy", scorer=scorer)
    run = EvaluationRun(
        name="context scorer test",
        task=task,
        evaluators=[evaluator],
        dataset=[{"input": "test", "expected": "yes"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    assert run.output_records[0].generations[0].scores["accuracy"][0].value == 1


@pytest.mark.asyncio
async def test_context_style_scorer_accesses_system_params() -> None:
    """ScorerContext-style scorer can read system.params (e.g. judge model config)."""

    def scorer(ctx: ScorerContext) -> str:
        return f"judged_by={ctx.system.params['judge_model']}"

    evaluator = Evaluator(name="judge", scorer=scorer)
    run = EvaluationRun(
        name="context scorer system test",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "test"}],
        num_generations=1,
        system=System(name="test", params={"model": "small", "judge_model": "large"}),
    )
    await execute_evaluation_in_place(run)

    assert run.output_records[0].generations[0].scores["judge"][0].value == "judged_by=large"


@pytest.mark.asyncio
async def test_context_style_task_without_system_works_when_not_accessed() -> None:
    """TaskContext-style task works without system if it doesn't access ctx.system."""

    def task(ctx: TaskContext) -> str:
        return f"output for {ctx.input_record['input']}"

    evaluator = Evaluator(name="eval", scorer=_always_one)
    run = EvaluationRun(
        name="no system test",
        task=task,
        evaluators=[evaluator],
        dataset=[{"input": "test"}],
        num_generations=1,
        # no system= passed
    )
    await execute_evaluation_in_place(run)

    assert run.output_records[0].generations[0].output == "output for test"


@pytest.mark.asyncio
async def test_context_style_full_pipeline_with_system() -> None:
    """Full pipeline: context-style task + scorer + system + multiple evaluators."""

    def task(ctx: TaskContext) -> str:
        model = ctx.system.params["model"]
        return f"{model}: output for {ctx.input_record['input']}"

    def contains_scorer(ctx: ScorerContext) -> int:
        return 1 if ctx.input_record["expected"] in str(ctx.output) else 0

    def length_scorer(ctx: ScorerContext) -> int:
        return len(str(ctx.output))

    system = System(name="small", params={"model": "mistral-small"})
    run = EvaluationRun(
        name="full context pipeline",
        task=task,
        evaluators=[
            Evaluator(name="contains", scorer=contains_scorer),
            Evaluator(name="length", scorer=length_scorer),
        ],
        dataset=[
            {"input": "hello", "expected": "hello"},
            {"input": "bye", "expected": "bye"},
        ],
        num_generations=1,
        system=system,
    )
    await execute_evaluation_in_place(run)

    assert len(run.output_records) == 2
    assert run.output_records[0].generations[0].output == "mistral-small: output for hello"
    assert run.output_records[0].generations[0].scores["contains"][0].value == 1
    assert "contains" in run.statistics
    assert "length" in run.statistics


@pytest.mark.asyncio
async def test_context_style_async_task_and_scorer() -> None:
    """Context-style works with async task and async scorer."""

    async def async_task(ctx: TaskContext) -> str:
        await asyncio.sleep(0.0001)
        return f"async output for {ctx.input_record['input']}"

    async def async_scorer(ctx: ScorerContext) -> int:
        await asyncio.sleep(0.0001)
        return 42

    evaluator = Evaluator(name="async_eval", scorer=async_scorer)
    run = EvaluationRun(
        name="async context test",
        task=async_task,
        evaluators=[evaluator],
        dataset=[{"input": "test"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run)

    assert run.output_records[0].generations[0].output == "async output for test"
    assert run.output_records[0].generations[0].scores["async_eval"][0].value == 42


@pytest.mark.asyncio
async def test_context_style_task_without_system_fails_fast_when_accessed() -> None:
    """Accessing ctx.system.params without system= raises AttributeError at runtime."""

    def task(ctx: TaskContext) -> str:
        return f"model={ctx.system.params['model']}"

    evaluator = Evaluator(name="eval", scorer=_always_one)
    run = EvaluationRun(
        name="fail fast system test",
        task=task,
        evaluators=[evaluator],
        dataset=[{"input": "test"}],
        num_generations=1,
        # no system= passed
    )
    await execute_evaluation_in_place(run)

    gen = run.output_records[0].generations[0]
    assert gen.status == "error"
    assert "AttributeError" in (gen.error or "")


@pytest.mark.asyncio
async def test_context_style_metadata_defaults_to_empty_dict() -> None:
    """TaskContext and ScorerContext metadata is {} when no metadata is passed to the run."""
    captured_task_metadata: list[dict[str, Any]] = []
    captured_scorer_metadata: list[dict[str, Any]] = []

    def task(ctx: TaskContext) -> str:
        captured_task_metadata.append(ctx.metadata)
        return "output"

    def scorer(ctx: ScorerContext) -> int:
        captured_scorer_metadata.append(ctx.metadata)
        return 1

    evaluator = Evaluator(name="eval", scorer=scorer)
    run = EvaluationRun(
        name="metadata default test",
        task=task,
        evaluators=[evaluator],
        dataset=[{"input": "test"}],
        num_generations=1,
        # no metadata= passed
    )
    await execute_evaluation_in_place(run)

    assert captured_task_metadata == [{}]
    assert captured_scorer_metadata == [{}]


@pytest.mark.asyncio
async def test_context_style_run_evaluator_receives_system() -> None:
    """RunEvaluatorContext receives system when passed."""
    captured_system: list[System | None] = []

    def run_scorer(ctx: RunEvaluatorContext) -> bool:
        captured_system.append(ctx.system)
        return True

    system = System(name="test-sys", params={"model": "small"})
    evaluator = Evaluator(name="acc", scorer=_always_one)
    run = EvaluationRun(
        name="run eval system test",
        task=_output_task,
        evaluators=[evaluator],
        run_evaluators=[RunEvaluator(name="check", scorer=run_scorer)],
        dataset=[{"input": "test"}],
        num_generations=1,
        system=system,
    )
    await execute_evaluation_in_place(run)

    assert len(captured_system) == 1
    assert captured_system[0] is not None
    assert captured_system[0].name == "test-sys"
    assert captured_system[0].params["model"] == "small"


# --- Metadata callbacks (record_metadata + run metadata) ---


@pytest.mark.asyncio
async def test_record_metadata_callback_sets_record_metadata(evaluator: Evaluator) -> None:
    def record_metadata(ctx: RecordMetadataContext) -> dict[str, JsonValue]:
        generation = ctx.record.generations[0]
        return {
            "input_seen": ctx.input_record["input"],
            "output_len": len(str(generation.output)),
            "num_scores": len(generation.scores.get(evaluator.name, [])),
        }

    run = EvaluationRun(
        name="record metadata test",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "hello"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run, record_metadata=record_metadata)

    metadata = run.output_records[0].metadata
    assert metadata["input_seen"] == "hello"
    assert metadata["output_len"] == len("output")
    assert metadata["num_scores"] == 2


@pytest.mark.asyncio
async def test_record_metadata_callback_async(evaluator: Evaluator) -> None:
    async def record_metadata(ctx: RecordMetadataContext) -> dict[str, JsonValue]:
        await asyncio.sleep(0.0001)
        return {"async": True}

    run = EvaluationRun(
        name="async record metadata test",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "a"}, {"input": "b"}],
        num_generations=1,
    )
    await execute_evaluation_in_place(run, record_metadata=record_metadata)

    assert all(r.metadata == {"async": True} for r in run.output_records)


@pytest.mark.asyncio
async def test_record_metadata_callback_failure_is_swallowed(evaluator: Evaluator) -> None:
    def record_metadata(ctx: RecordMetadataContext) -> dict[str, JsonValue]:
        msg = "boom"
        raise RuntimeError(msg)

    run = EvaluationRun(
        name="record metadata failure test",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "a"}],
        num_generations=1,
    )
    # Must not raise; the record metadata stays empty.
    await execute_evaluation_in_place(run, record_metadata=record_metadata)
    assert run.output_records[0].metadata == {}


@pytest.mark.asyncio
async def test_resolve_run_metadata_merges_into_run(evaluator: Evaluator) -> None:
    def run_metadata(ctx: RunMetadataContext) -> dict[str, JsonValue]:
        stat = ctx.statistics[evaluator.name]
        avg = stat.avg if isinstance(stat, NumericStatistics) else None
        return {"num_records": len(ctx.records), "avg": avg}

    run = EvaluationRun(
        name="run metadata test",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "a"}, {"input": "b"}],
        num_generations=1,
        metadata={"static": "kept"},
    )
    await execute_evaluation_in_place(run)
    resolved = await resolve_run_metadata(run, run_metadata)

    assert resolved["static"] == "kept"
    assert resolved["num_records"] == 2
    assert resolved["avg"] == 1.0
    assert run.metadata == resolved


@pytest.mark.asyncio
async def test_resolve_run_metadata_failure_keeps_existing(evaluator: Evaluator) -> None:
    def run_metadata(ctx: RunMetadataContext) -> dict[str, JsonValue]:
        msg = "boom"
        raise RuntimeError(msg)

    run = EvaluationRun(
        name="run metadata failure test",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"input": "a"}],
        num_generations=1,
        metadata={"static": "kept"},
    )
    await execute_evaluation_in_place(run)
    resolved = await resolve_run_metadata(run, run_metadata)
    assert resolved == {"static": "kept"}


# --- Fail-fast when on_record_complete raises ---


class _UploadRejectedError(Exception):
    pass


async def _reject_upload(index: int, record: EvaluationRunRecord) -> None:
    raise _UploadRejectedError


async def _reject_first_upload(index: int, record: EvaluationRunRecord) -> None:
    if index == 0:
        raise _UploadRejectedError


@pytest.mark.asyncio
async def test_sequential_execution_stops_when_record_complete_raises(evaluator: Evaluator) -> None:
    executed: list[int] = []

    def task(ctx: TaskContext) -> str:
        executed.append(ctx.input_record["n"])
        return "output"

    run = EvaluationRun(
        name="fail fast",
        task=task,
        evaluators=[evaluator],
        dataset=[{"n": i} for i in range(5)],
        num_generations=1,
    )
    with pytest.raises(_UploadRejectedError):
        await execute_evaluation_in_place(run, on_record_complete=_reject_upload, max_concurrency=1)

    assert executed == [0]


@pytest.mark.asyncio
async def test_concurrent_execution_raises_the_original_error_and_cancels_siblings(evaluator: Evaluator) -> None:
    started: list[int] = []
    cancelled: list[int] = []
    gate = asyncio.Event()

    async def task(ctx: TaskContext) -> str:
        index = ctx.input_record["n"]
        started.append(index)
        if index == 0:
            return "output"
        try:
            await gate.wait()
        except asyncio.CancelledError:
            cancelled.append(index)
            raise
        return "output"

    run = EvaluationRun(
        name="fail fast",
        task=task,
        evaluators=[evaluator],
        dataset=[{"n": i} for i in range(6)],
        num_generations=1,
    )
    with pytest.raises(_UploadRejectedError):
        await execute_evaluation_in_place(run, on_record_complete=_reject_upload, max_concurrency=3)

    # The gate never opens, so every sibling that started could only end by being cancelled. Which siblings
    # got to start before the failure depends on scheduling, but none can have completed after it.
    assert set(started) - {0} == set(cancelled)
    # Releasing the failing record's slot may let one queued record start; nothing past that ever does.
    assert max(started) <= 3


@pytest.mark.asyncio
async def test_concurrent_execution_keeps_several_errors_grouped(evaluator: Evaluator) -> None:
    barrier = asyncio.Barrier(2)

    async def on_record_complete(index: int, record: EvaluationRunRecord) -> None:
        await barrier.wait()
        raise _UploadRejectedError

    run = EvaluationRun(
        name="fail fast",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[{"n": 0}, {"n": 1}],
        num_generations=1,
    )
    with pytest.raises(ExceptionGroup) as raised:
        await execute_evaluation_in_place(run, on_record_complete=on_record_complete, max_concurrency=2)

    assert len(raised.value.exceptions) == 2


@pytest.mark.asyncio
async def test_concurrent_scoring_raises_the_original_error(evaluator: Evaluator) -> None:
    run = EvaluationRun(
        name="rescore",
        task=_output_task,
        evaluators=[evaluator],
        dataset=[],
        output_records=[
            EvaluationRunRecord(input_record={"n": i}, generations=[Generation(output="o")]) for i in range(4)
        ],
        num_generations=1,
    )
    with pytest.raises(_UploadRejectedError):
        await execute_scoring_in_place(run, on_record_complete=_reject_first_upload, max_concurrency=2)
