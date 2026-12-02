from typing import Any

import pytest

from mistralai.evaluations.display import _evaluate_goal, _statistic_value
from mistralai.evaluations.goal import Goal, GoalSpec
from mistralai.evaluations.models import (
    EvaluationRun,
    EvaluationRunRecord,
    Evaluator,
    Generation,
    _Score,
)
from mistralai.evaluations.statistics import NumericStatistics


class TestGoalFactories:
    def test_gte(self) -> None:
        spec = Goal.gte(0.8)
        assert spec.operator == "gte"
        assert spec.value == 0.8
        assert spec.metric is None

    def test_gte_with_metric(self) -> None:
        spec = Goal.gte(0.8, metric="avg")
        assert spec.operator == "gte"
        assert spec.value == 0.8
        assert spec.metric == "avg"

    def test_lte(self) -> None:
        spec = Goal.lte(0.1)
        assert spec.operator == "lte"
        assert spec.value == 0.1
        assert spec.metric is None

    def test_lte_with_metric(self) -> None:
        spec = Goal.lte(0.1, metric="std")
        assert spec.metric == "std"

    def test_between(self) -> None:
        spec = Goal.between(0.1, 2.0)
        assert spec.operator == "between"
        assert spec.min == 0.1
        assert spec.max == 2.0

    def test_between_with_metric(self) -> None:
        spec = Goal.between(0.1, 2.0, metric="avg")
        assert spec.metric == "avg"


class TestGoalSpecEvaluate:
    def test_gte_pass(self) -> None:
        assert Goal.gte(0.8).evaluate(0.9) is True

    def test_gte_fail(self) -> None:
        assert Goal.gte(0.8).evaluate(0.7) is False

    def test_gte_exact(self) -> None:
        assert Goal.gte(0.8).evaluate(0.8) is True

    def test_gte_non_numeric(self) -> None:
        assert Goal.gte(0.8).evaluate("hello") is False  # type: ignore[arg-type]

    def test_lte_pass(self) -> None:
        assert Goal.lte(0.1).evaluate(0.05) is True

    def test_lte_fail(self) -> None:
        assert Goal.lte(0.1).evaluate(0.5) is False

    def test_between_pass(self) -> None:
        assert Goal.between(0.1, 2.0).evaluate(1.0) is True

    def test_between_fail(self) -> None:
        assert Goal.between(0.1, 2.0).evaluate(3.0) is False

    def test_between_boundaries(self) -> None:
        assert Goal.between(0.1, 2.0).evaluate(0.1) is True
        assert Goal.between(0.1, 2.0).evaluate(2.0) is True

    def test_gte_rejects_bool(self) -> None:
        assert Goal.gte(0.8).evaluate(True) is False

    def test_lte_rejects_bool(self) -> None:
        assert Goal.lte(0.5).evaluate(False) is False

    def test_between_rejects_bool(self) -> None:
        assert Goal.between(0.0, 1.0).evaluate(True) is False

    def test_operatorless_goal_not_evaluable(self) -> None:
        assert GoalSpec().evaluate(0.5) is None


class TestGoalSpecValidation:
    def test_gte_rejects_string_value(self) -> None:
        with pytest.raises(ValueError):
            Goal.gte("oops")  # type: ignore[arg-type]

    def test_lte_rejects_string_value(self) -> None:
        with pytest.raises(ValueError):
            Goal.lte("bad")  # type: ignore[arg-type]

    def test_gte_rejects_bool_value(self) -> None:
        with pytest.raises(ValueError):
            Goal.gte(True)  # noqa: FBT003

    def test_lte_rejects_bool_value(self) -> None:
        with pytest.raises(ValueError):
            Goal.lte(False)  # noqa: FBT003

    def test_between_rejects_bool_min(self) -> None:
        with pytest.raises(ValueError):
            Goal.between(True, 1.0)  # noqa: FBT003

    def test_between_rejects_string_max(self) -> None:
        with pytest.raises(ValueError):
            Goal.between(0.0, "1.0")  # type: ignore[arg-type]

    def test_gte_rejects_numeric_string(self) -> None:
        """Even '0.8' (a string that looks numeric) must be rejected."""
        with pytest.raises(ValueError):
            Goal.gte("0.8")  # type: ignore[arg-type]

    def test_invalid_operator_rejected(self) -> None:
        with pytest.raises(ValueError):
            GoalSpec(operator="bogus")

    def test_between_min_gt_max_rejected(self) -> None:
        with pytest.raises(ValueError, match="min.*must be <= max"):
            Goal.between(2.0, 0.1)


class TestGoalSpecSerialization:
    def test_roundtrip(self) -> None:
        spec = Goal.gte(0.8)
        data = spec.model_dump(mode="json", exclude_none=True)
        assert data == {"operator": "gte", "value": 0.8}
        restored = GoalSpec.model_validate(data)
        assert restored == spec

    def test_roundtrip_with_metric(self) -> None:
        spec = Goal.gte(0.8, metric="avg")
        data = spec.model_dump(mode="json", exclude_none=True)
        assert data == {"operator": "gte", "value": 0.8, "metric": "avg"}
        restored = GoalSpec.model_validate(data)
        assert restored == spec

    def test_between_serialization(self) -> None:
        spec = Goal.between(0.1, 2.0)
        data = spec.model_dump(mode="json", exclude_none=True)
        assert data == {"operator": "between", "min": 0.1, "max": 2.0}


# Shared stat fixture: avg=0.87, std=0.04, min=0.8, max=0.95
_STAT = NumericStatistics(avg=0.87, std=0.04, min=0.8, max=0.95, count=5)


class TestStatisticValue:
    def test_avg(self) -> None:
        assert _statistic_value(_STAT, "avg") == _STAT.avg

    def test_std(self) -> None:
        assert _statistic_value(_STAT, "std") == _STAT.std

    def test_min(self) -> None:
        assert _statistic_value(_STAT, "min") == _STAT.min

    def test_max(self) -> None:
        assert _statistic_value(_STAT, "max") == _STAT.max


class TestEvaluateGoalWithMetric:
    def test_lte_std_pass(self) -> None:
        """A std goal should pass when std=0.04 <= 0.1."""
        result, actual = _evaluate_goal(Goal.lte(0.1), _STAT, "std")
        assert result is True
        assert actual == _STAT.std

    def test_lte_std_fail(self) -> None:
        """A std goal should fail when std=0.04 > 0.01."""
        result, actual = _evaluate_goal(Goal.lte(0.01), _STAT, "std")
        assert result is False
        assert actual == _STAT.std

    def test_gte_avg(self) -> None:
        result, actual = _evaluate_goal(Goal.gte(0.8), _STAT, "avg")
        assert result is True
        assert actual == _STAT.avg

    def test_gte_min_pass(self) -> None:
        result, actual = _evaluate_goal(Goal.gte(0.5), _STAT, "min")
        assert result is True
        assert actual == _STAT.min

    def test_between_max(self) -> None:
        result, actual = _evaluate_goal(Goal.between(0.0, 1.0), _STAT, "max")
        assert result is True
        assert actual == _STAT.max

    def test_operatorless_goal_not_evaluable(self) -> None:
        result, actual = _evaluate_goal(GoalSpec(), _STAT, "avg")
        assert result is None
        assert actual == _STAT.avg


def _noop_task(_input: Any) -> str:
    return ""


def _noop_scorer(_input: Any, _output: Any) -> int:
    return 1


def _make_run(
    goal: GoalSpec,
    gen_stats: NumericStatistics,
    run_stats: NumericStatistics | None = None,
) -> EvaluationRun:
    """Build a minimal EvaluationRun with one record, one generation, and pre-set statistics."""
    return EvaluationRun(
        name="test",
        task=_noop_task,
        evaluators=[Evaluator(name="acc", scorer=_noop_scorer, goal=goal)],
        dataset=[{"x": 1}],
        output_records=[
            EvaluationRunRecord(
                input_record={"x": 1},
                generations=[
                    Generation(
                        output="ok",
                        scores={"acc": [_Score(value=0.9)]},
                        statistics={"acc": gen_stats},
                    )
                ],
                statistics={"acc": gen_stats},
            )
        ],
        statistics={"acc": run_stats or gen_stats},
    )


class TestShowRunMetricDisplay:
    """End-to-end: run.show() must display the correct metric, not always avg."""

    def test_show_generations_uses_std_metric(self, capsys: pytest.CaptureFixture[str]) -> None:
        """Goal.lte(0.1, metric='std') should display 'std=0.04 → PASS', not 'avg=...'."""
        stat = NumericStatistics(avg=0.87, std=0.04, min=0.8, max=0.95, count=5)
        run = _make_run(goal=Goal.lte(0.1, metric="std"), gen_stats=stat)

        run.show(level="generations")
        output = capsys.readouterr().out

        # Find goal verdict lines (contain "expect" and "→")
        goal_lines = [line for line in output.splitlines() if "expect" in line and "→" in line]
        assert len(goal_lines) > 0
        for line in goal_lines:
            assert "std=0.04" in line
            assert "PASS" in line
            # Goal line must NOT show avg
            assert "avg=" not in line

    def test_show_generations_default_metric_is_avg(self, capsys: pytest.CaptureFixture[str]) -> None:
        """Goal.gte(0.8) with no metric should display 'avg=0.87 → PASS'."""
        stat = NumericStatistics(avg=0.87, std=0.04, min=0.8, max=0.95, count=5)
        run = _make_run(goal=Goal.gte(0.8), gen_stats=stat)

        run.show(level="generations")
        output = capsys.readouterr().out

        assert "avg=0.87" in output
        assert "PASS" in output

    def test_show_run_level_uses_metric(self, capsys: pytest.CaptureFixture[str]) -> None:
        """Run-level display should also respect metric on aggregate goals."""
        stat = NumericStatistics(avg=0.87, std=0.04, min=0.8, max=0.95, count=5)
        run = EvaluationRun(
            name="test",
            task=_noop_task,
            evaluators=[
                Evaluator(
                    name="acc",
                    scorer=_noop_scorer,
                    goal=Goal.gte(0.8),
                    aggregate_goal=Goal.lte(0.1, metric="std"),
                )
            ],
            dataset=[{"x": 1}],
            output_records=[
                EvaluationRunRecord(
                    input_record={"x": 1},
                    generations=[Generation(output="ok", statistics={"acc": stat})],
                    statistics={"acc": stat},
                )
            ],
            statistics={"acc": stat},
        )

        run.show(level="run")
        output = capsys.readouterr().out

        assert "std=0.04" in output
        assert "PASS" in output
