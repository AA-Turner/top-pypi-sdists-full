"""Objective/gate derivation — optimization scores run-level averages, so gates and mutator
targets must use each evaluator's ``aggregate_goal`` (falling back to ``goal``), not the
stricter per-generation ``goal`` alone. Direction is metric semantics read off the evaluator.
"""

import warnings
from typing import Any

import pytest

from mistralai.evaluations import Evaluator, Goal
from mistralai.evaluations.goal import GoalSpec
from mistralai.evaluations.optimization import objective
from mistralai.evaluations.statistics import NumericStatistics


def _scorer(ctx: Any) -> float:  # never called — objective only reads the evaluators' goals
    return 0.0


def _stat(avg: float, *, lo: float | None = None, hi: float | None = None) -> NumericStatistics:
    return NumericStatistics(avg=avg, min=avg if lo is None else lo, max=avg if hi is None else hi, std=0.0, count=1)


def test_effective_goal_prefers_aggregate_then_falls_back() -> None:
    e_agg = Evaluator(name="a", scorer=_scorer, goal=Goal.gte(0.9), aggregate_goal=Goal.gte(0.6))
    e_goal_only = Evaluator(name="b", scorer=_scorer, goal=Goal.gte(0.5))
    e_none = Evaluator(name="c", scorer=_scorer)

    assert objective.effective_goal(e_agg) is e_agg.aggregate_goal
    assert objective.effective_goal(e_goal_only) is e_goal_only.goal
    assert objective.effective_goal(e_none) is None


def test_passes_gates_uses_aggregate_goal() -> None:
    # Strict per-generation goal (>= 0.9) but a laxer run-level aggregate goal (>= 0.6):
    # a run-level mean of 0.7 must pass, since gating scores run-level means.
    evaluators = [Evaluator(name="a", scorer=_scorer, goal=Goal.gte(0.9), aggregate_goal=Goal.gte(0.6))]
    assert objective.passes_gates(evaluators, {"a": _stat(0.7)}) is True
    assert objective.passes_gates(evaluators, {"a": _stat(0.5)}) is False


def test_passes_gates_falls_back_to_goal_when_no_aggregate() -> None:
    evaluators = [Evaluator(name="a", scorer=_scorer, goal=Goal.gte(0.6))]
    assert objective.passes_gates(evaluators, {"a": _stat(0.7)}) is True
    assert objective.passes_gates(evaluators, {"a": _stat(0.5)}) is False


def test_passes_gates_honors_goal_metric() -> None:
    # Goal targets the per-record min, not the average. A run whose avg is high (0.9) but whose
    # worst record is 0.5 must FAIL a `min >= 0.8` gate — evaluating against avg would wrongly pass.
    evaluators = [Evaluator(name="cov", scorer=_scorer, aggregate_goal=Goal.gte(0.8, metric="min"))]
    assert objective.passes_gates(evaluators, {"cov": _stat(0.9, lo=0.5)}) is False
    assert objective.passes_gates(evaluators, {"cov": _stat(0.9, lo=0.85)}) is True


def test_gate_per_evaluator() -> None:
    # A threshold goal gates on its targeted statistic; the same shape passes_gates ANDs over.
    e_threshold = Evaluator(name="a", scorer=_scorer, aggregate_goal=Goal.gte(0.6))
    assert objective.gate(e_threshold, {"a": _stat(0.7)}) is True
    assert objective.gate(e_threshold, {"a": _stat(0.5)}) is False
    # Missing/non-numeric stat fails closed, matching passes_gates.
    assert objective.gate(e_threshold, {}) is False
    # A goal on the per-record min, not the average.
    e_min = Evaluator(name="cov", scorer=_scorer, aggregate_goal=Goal.gte(0.8, metric="min"))
    assert objective.gate(e_min, {"cov": _stat(0.9, lo=0.5)}) is False


def test_gate_is_none_without_threshold() -> None:
    # No goal, or an operator-less goal, has nothing to gate on → None (not True/False).
    assert objective.gate(Evaluator(name="a", scorer=_scorer), {"a": _stat(0.7)}) is None
    e_empty = Evaluator(name="a", scorer=_scorer, aggregate_goal=GoalSpec())
    assert objective.gate(e_empty, {"a": _stat(0.7)}) is None


def test_directions_from_evaluator() -> None:
    # Explicit direction on the evaluator wins.
    assert objective.directions([Evaluator(name="cost", scorer=_scorer, direction="minimize")]) == {"cost": -1.0}
    # No direction, no goal → defaults to maximize.
    assert objective.directions([Evaluator(name="acc", scorer=_scorer)]) == {"acc": 1.0}


def test_direction_inferred_from_goal() -> None:
    # Direction is inferred from the (effective) goal's operator when not set explicitly.
    assert objective.directions([Evaluator(name="lat", scorer=_scorer, goal=Goal.lte(0.6))]) == {"lat": -1.0}
    assert objective.directions([Evaluator(name="acc", scorer=_scorer, goal=Goal.gte(0.8))]) == {"acc": 1.0}
    # aggregate_goal drives inference (it's the effective goal), and explicit wins over inference.
    e_agg = Evaluator(name="cost", scorer=_scorer, aggregate_goal=Goal.lte(1.0))
    assert objective.directions([e_agg]) == {"cost": -1.0}
    # Explicit direction overrides inference (between implies no direction, so no gate conflict).
    e_override = Evaluator(name="x", scorer=_scorer, goal=Goal.between(0.0, 1.0), direction="minimize")
    assert objective.directions([e_override]) == {"x": -1.0}


def test_passes_gates_fails_closed_on_missing_stats() -> None:
    # A threshold goal whose stat is missing (all scores errored, etc.) must NOT count as
    # satisfied — otherwise a candidate shows ✓ without the metric ever being validated.
    threshold = [Evaluator(name="a", scorer=_scorer, goal=Goal.gte(0.6))]
    assert objective.passes_gates(threshold, {}) is False

    # An operator-less goal has nothing to verify, so a missing stat is fine.
    no_operator = [Evaluator(name="a", scorer=_scorer, goal=GoalSpec())]
    assert objective.passes_gates(no_operator, {}) is True


def test_objective_spec_target_includes_non_avg_metric() -> None:
    e_avg = Evaluator(name="a", scorer=_scorer, goal=Goal.gte(0.8))
    e_min = Evaluator(name="b", scorer=_scorer, goal=Goal.gte(0.8, metric="min"))
    assert objective.objective_spec(e_avg, 1.0)["target"] == ">= 0.8"
    assert objective.objective_spec(e_min, 1.0)["target"] == "min >= 0.8"


def test_gate_report_breakdown() -> None:
    evaluators = [
        Evaluator(name="acc", scorer=_scorer, goal=Goal.gte(0.4)),
        Evaluator(name="cov", scorer=_scorer, aggregate_goal=Goal.gte(0.8, metric="min")),
        Evaluator(name="obs", scorer=_scorer),  # no goal — measure-only
    ]
    stats = {"acc": _stat(0.0), "cov": _stat(0.72, lo=0.30), "obs": _stat(0.5)}
    report = {e["name"]: e for e in objective.gate_report(evaluators, stats)}
    assert report["acc"] == {"name": "acc", "avg": 0.0, "target": ">= 0.4", "actual": 0.0, "passed": False}
    # A goal on min is reported against the min stat (0.30), not the passing-looking avg (0.72).
    assert report["cov"]["target"] == "min >= 0.8"
    assert report["cov"]["actual"] == 0.30
    assert report["cov"]["passed"] is False
    # No goal → avg reported, no target/verdict.
    assert report["obs"] == {"name": "obs", "avg": 0.5, "target": None, "actual": None, "passed": None}


class TestEvaluatorMetricSemantics:
    """The Evaluator metric-semantics validator: window pairing/ordering + the
    explicit-direction-contradicts-gate warning."""

    def test_half_set_window_raises(self) -> None:
        with pytest.raises(ValueError, match="both min_value and max_value"):
            Evaluator(name="a", scorer=_scorer, min_value=0.0)
        with pytest.raises(ValueError, match="both min_value and max_value"):
            Evaluator(name="a", scorer=_scorer, max_value=1.0)

    def test_min_ge_max_raises(self) -> None:
        with pytest.raises(ValueError, match="min_value .* must be < max_value"):
            Evaluator(name="a", scorer=_scorer, min_value=1.0, max_value=1.0)
        with pytest.raises(ValueError, match="min_value .* must be < max_value"):
            Evaluator(name="a", scorer=_scorer, min_value=2.0, max_value=1.0)

    def test_maximize_with_ceiling_goal_warns(self) -> None:
        with pytest.warns(UserWarning, match="maximizes but its goal is a ceiling"):
            Evaluator(name="a", scorer=_scorer, direction="maximize", goal=Goal.lte(0.5))

    def test_minimize_with_floor_goal_warns(self) -> None:
        with pytest.warns(UserWarning, match="minimizes but its goal is a floor"):
            Evaluator(name="a", scorer=_scorer, direction="minimize", goal=Goal.gte(0.5))

    def test_no_warning_when_direction_inferred(self) -> None:
        # direction=None means it's inferred from the gate, so no contradiction is possible.
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            Evaluator(name="a", scorer=_scorer, goal=Goal.lte(0.5))
            Evaluator(name="a", scorer=_scorer, goal=Goal.gte(0.5))

    def test_no_warning_when_gate_targets_non_avg_metric(self) -> None:
        # A gate on std/min/max is a distributional constraint, orthogonal to direction.
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            Evaluator(name="a", scorer=_scorer, direction="maximize", aggregate_goal=Goal.lte(0.1, metric="std"))

    def test_goal_threshold_outside_default_window_warns(self) -> None:
        # gte(3) with the default [0,1] window: the metric's scale clearly isn't [0,1], so its
        # scores would saturate in the objective. Warn.
        with pytest.warns(UserWarning, match="outside the normalization window"):
            Evaluator(name="a", scorer=_scorer, goal=Goal.gte(3))
        with pytest.warns(UserWarning, match="outside the normalization window"):
            Evaluator(name="a", scorer=_scorer, goal=Goal.lte(200))
        with pytest.warns(UserWarning, match="outside the normalization window"):
            Evaluator(name="a", scorer=_scorer, goal=Goal.between(2, 5))

    def test_goal_threshold_inside_window_does_not_warn(self) -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            Evaluator(name="a", scorer=_scorer, goal=Goal.gte(0.8))  # within default [0,1]
            Evaluator(name="a", scorer=_scorer, goal=Goal.gte(3), min_value=0, max_value=5)  # declared scale

    def test_std_goal_threshold_not_checked_against_window(self) -> None:
        # A std goal is a spread, not a score on the window's scale — never flag it.
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            Evaluator(name="a", scorer=_scorer, aggregate_goal=Goal.lte(2, metric="std"))
