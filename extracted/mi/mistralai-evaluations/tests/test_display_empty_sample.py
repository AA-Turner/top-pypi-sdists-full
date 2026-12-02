"""``run.show()`` fails the record and generation goals of an evaluator with no successful score because
tasks or scorers failed, with the reason."""

import re

from pytest import CaptureFixture

from mistralai.evaluations.goal import Goal
from mistralai.evaluations.models import EvaluationRun, EvaluationRunRecord, Evaluator, Generation, _Score
from mistralai.evaluations.statistic import Statistic
from mistralai.evaluations.statistics import NumericStatistics, ScalarStatisticValue

ANSI = re.compile(r"\x1b\[[0-9;]*m")
SCORER_ERROR = _Score(value=None, status="error", error="key expired")


def _shown(run: EvaluationRun, capsys: CaptureFixture, level: str) -> str:
    run.show(level=level)  # type: ignore[arg-type]
    return ANSI.sub("", capsys.readouterr().out)


def test_record_and_generation_goals_show_the_reason(capsys: CaptureFixture) -> None:
    judge = Evaluator(name="judge", scorer=lambda r, o: 1.0, num_scores=3, goal=Goal.gte(0.7))
    scored = Generation(output="ok", scores={"judge": [_Score(value=0.9)] * 3})
    judge_failed = Generation(output="ok", scores={"judge": [SCORER_ERROR] * 3})
    task_failed = Generation(status="error", error="boom")
    run = EvaluationRun(
        dataset=[{"q": 0}],
        task=lambda record: None,
        evaluators=[judge],
        num_generations=3,
        output_records=[EvaluationRunRecord(input_record={"q": 0}, generations=[scored, judge_failed, task_failed])],
    )

    out = _shown(run, capsys, "generations")

    assert "0/2 generations passed" in out  # `scored` has no statistics here (built by hand)
    assert "FAIL (0/3 scores, 3 scorer errors)" in out
    assert "FAIL (0/3 scores, 3 task errors)" in out  # a failed task loses its 3 scores


def test_count_goal_fails_with_the_reason(capsys: CaptureFixture) -> None:
    judge = Evaluator(
        name="judge", scorer=lambda r, o: 1.0, num_scores=3, statistics=[Statistic.count(goal=Goal.lte(0))]
    )
    count_zero = NumericStatistics(values=[ScalarStatisticValue(id="count", value=0)], sample_count=0)
    generations = [Generation(output="x", scores={"judge": [SCORER_ERROR] * 3}) for _ in range(2)]
    record = EvaluationRunRecord(input_record={"q": 0}, generations=generations)
    record.statistics = {"judge": count_zero}
    run = EvaluationRun(
        dataset=[{"q": 0}], task=lambda record: None, evaluators=[judge], num_generations=2, output_records=[record]
    )
    run.statistics = {"judge": count_zero}

    out = _shown(run, capsys, "records")

    assert "PASS" not in out
    assert out.count("FAIL (0/6 scores, 6 scorer errors)") == 2  # run and record level
