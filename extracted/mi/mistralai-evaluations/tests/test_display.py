import json
import re

from pytest import CaptureFixture, mark

from mistralai.evaluations.display import Level, Mode
from mistralai.evaluations.goal import Goal, GoalSpec
from mistralai.evaluations.models import (
    EvaluationRun,
    EvaluationRunRecord,
    Evaluator,
    Generation,
    RunEvaluator,
    _Score,
)


@mark.parametrize("mode", ["text", "json"])
def test_show_output_increases_with_level(
    sample_complex_run: EvaluationRun, mode: Mode, capsys: CaptureFixture
) -> None:
    outputs: dict[Level, str] = {}
    levels: list[Level] = ["run", "records", "generations", "scores"]
    for level in levels:
        sample_complex_run.show(mode=mode, level=level)
        captured = capsys.readouterr()
        outputs[level] = captured.out
    # Check that each level's output is longer than the previous
    assert len(outputs["run"]) < len(outputs["records"]) < len(outputs["generations"]) < len(outputs["scores"])


@mark.parametrize("level", ["run", "records", "generations", "scores"])
def test_show_json_mode_produces_valid_json(
    sample_complex_run: EvaluationRun, level: Level, capsys: CaptureFixture
) -> None:
    sample_complex_run.show(mode="json", level=level)
    captured = capsys.readouterr()
    parsed = json.loads(captured.out)
    assert isinstance(parsed, dict)
    assert parsed["name"] == "Demo run v1"


def test_show_text_mode_contains_expected_sections(sample_complex_run: EvaluationRun, capsys: CaptureFixture) -> None:
    sample_complex_run.show(mode="text", level="run")
    captured = capsys.readouterr()
    assert "Run" in captured.out
    assert "Demo run v1" in captured.out

    sample_complex_run.show(mode="text", level="records")
    captured = capsys.readouterr()
    assert "Run" in captured.out
    assert "Demo run v1" in captured.out
    assert "Records" in captured.out
    assert "Record 1/" in captured.out

    sample_complex_run.show(mode="text", level="generations")
    captured = capsys.readouterr()
    assert "Run" in captured.out
    assert "Demo run v1" in captured.out
    assert "Records" in captured.out
    assert "Record 1/" in captured.out
    assert "Generations" in captured.out
    assert "Generation 1/" in captured.out

    sample_complex_run.show(mode="text", level="scores")
    captured = capsys.readouterr()
    assert "Run" in captured.out
    assert "Demo run v1" in captured.out
    assert "Records" in captured.out
    assert "Record 1/" in captured.out
    assert "Generations" in captured.out
    assert "Generation 1/" in captured.out
    assert "statistics" in captured.out
    assert "scores" in captured.out


@mark.parametrize("mode", ["text", "json"])
@mark.parametrize("level", ["run", "records", "generations", "scores"])
def test_show_with_empty_run(mode: Mode, level: Level, capsys: CaptureFixture) -> None:
    empty_run = EvaluationRun(
        name="Empty Run",
        task=lambda x: "output",
        evaluators=[],
        dataset=[],
        output_records=[],
    )
    empty_run.show(mode=mode, level=level)
    captured = capsys.readouterr()
    assert "Empty Run" in captured.out
    if mode == "json":  # check if JSON is valid
        json.loads(captured.out)


def _run_with_records(*generations: Generation, num_generations: int = 1) -> EvaluationRun:
    return EvaluationRun(
        dataset=[{"q": i} for i in range(len(generations))],
        task=lambda record: None,
        evaluators=[],
        num_generations=num_generations,
        output_records=[EvaluationRunRecord(input_record={"q": i}, generations=[g]) for i, g in enumerate(generations)],
    )


def test_failed_record_count_counts_failed_tasks_and_scores() -> None:
    ok = Generation(output="ok")
    failed_task = Generation(status="error", error="boom")
    failed_score = Generation(output="ok", scores={"e": [_Score(value=None, status="error", error="judge down")]})

    run = _run_with_records(ok, failed_task, failed_score)

    assert run.failed_record_count == 2
    assert run.model_dump()["failed_record_count"] == 2
    assert _run_with_records(ok, num_generations=2).failed_record_count == 1


def test_failed_record_count_counts_missing_scores() -> None:
    run = _run_with_records(Generation(output="ok", scores={"e": [_Score(value=1.0)]}), Generation(output="ok"))
    run.evaluators = [Evaluator(name="e", scorer=lambda record, output: 1.0)]

    assert run.failed_record_count == 1


def test_show_reports_failed_records_only_when_some_failed(capsys: CaptureFixture) -> None:
    _run_with_records(Generation(output="ok"), Generation(status="error", error="boom")).show()
    assert "1/2 records failed" in capsys.readouterr().out

    _run_with_records(Generation(output="ok")).show()
    assert "records failed" not in capsys.readouterr().out


_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def _show_run_score(goal: GoalSpec | list[GoalSpec], score: _Score, capsys: CaptureFixture) -> tuple[str, str]:
    """What `show()` prints for one run evaluator: its `run_scores` line, and the whole output."""
    run = _run_with_records(Generation(output="ok"))
    run.run_evaluators = [RunEvaluator(name="coverage", scorer=lambda ctx: 0.0, goal=goal)]
    run.run_scores = {"coverage": score}
    run.show()
    out = _ANSI.sub("", capsys.readouterr().out)
    return next(line.strip() for line in out.splitlines() if "coverage:" in line), out


def test_show_fails_a_run_evaluator_whose_metric_goal_fails(capsys: CaptureFixture) -> None:
    line, _ = _show_run_score(
        [Goal.gte(0.5), Goal.gte(0.8, metric="recall")],
        _Score(value=0.9, metrics={"recall": 0.4}),
        capsys,
    )

    # The value goal passes, the metric goal does not: the evaluator fails, as AI Studio decides.
    assert line.endswith("→ FAIL")
    assert "PASS" not in line


def test_show_fails_a_run_evaluator_whose_goal_metric_is_missing(capsys: CaptureFixture) -> None:
    line, out = _show_run_score(
        [Goal.gte(0.5), Goal.gte(0.8, metric="recall")],
        _Score(value=0.9, metrics={"precision": 0.95}),
        capsys,
    )

    assert line.endswith("→ FAIL")
    assert "expect recall >= 0.8 → FAIL (the scorer did not return metric 'recall')" in out


def test_show_passes_a_run_evaluator_when_every_goal_passes(capsys: CaptureFixture) -> None:
    line, out = _show_run_score(
        [Goal.gte(0.5), Goal.gte(0.8, metric="recall")],
        _Score(value=0.9, metrics={"recall": 0.85}),
        capsys,
    )

    assert line.endswith("→ PASS")
    assert "FAIL" not in out
