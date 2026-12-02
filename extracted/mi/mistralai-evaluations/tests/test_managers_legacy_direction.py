"""The SDK sends the metric's direction as a first-class ``direction`` field on the evaluator
request (OBS-2059), resolved from the explicit ``Evaluator.direction`` or inferred from a gte/lte goal,
else None (no direction).
Direction is metric semantics on the evaluator, not on the goal — a ``GoalSpec`` no longer even
has a direction.
"""

from typing import Any

from mistralai.evaluations import Evaluator, Goal, RunEvaluator
from mistralai.evaluations._managers import _to_evaluator_request, _to_run_evaluator_request


def _scorer(*_: Any) -> float:
    return 0.0


def test_gte_resolves_maximize() -> None:
    req = _to_evaluator_request(Evaluator(name="acc", scorer=_scorer, goal=Goal.gte(0.4)))
    assert req.direction == "maximize"


def test_lte_resolves_minimize() -> None:
    # A latency-scale metric: declare the window so it doesn't warn (lte(200) is outside [0,1]).
    ev = Evaluator(name="lat", scorer=_scorer, goal=Goal.lte(200), min_value=0, max_value=2000)
    req = _to_evaluator_request(ev)
    assert req.direction == "minimize"


def test_explicit_direction_wins() -> None:
    # An explicit minimize overrides inference (between carries no directional signal on its own).
    req = _to_evaluator_request(Evaluator(name="x", scorer=_scorer, direction="minimize", goal=Goal.between(0.0, 1.0)))
    assert req.direction == "minimize"


def test_between_without_explicit_direction_sends_none() -> None:
    req = _to_evaluator_request(Evaluator(name="a", scorer=_scorer, goal=Goal.between(0.2, 0.8)))
    assert req.direction is None


def test_no_goal_uses_explicit_direction() -> None:
    req = _to_evaluator_request(Evaluator(name="a", scorer=_scorer, direction="minimize"))
    assert req.direction == "minimize"
    assert req.goal is None and req.aggregate_goal is None


def test_run_evaluator_infers_direction_from_operator() -> None:
    req = _to_run_evaluator_request(RunEvaluator(name="f1", scorer=lambda _ctx: 0.0, goal=Goal.lte(0.1)))
    assert req.direction == "minimize"


def test_run_evaluator_explicit_direction_and_window() -> None:
    req = _to_run_evaluator_request(
        RunEvaluator(name="lat", scorer=lambda _ctx: 0.0, direction="minimize", min_value=0, max_value=2000)
    )
    assert req.direction == "minimize"
    assert req.min_value == 0 and req.max_value == 2000
