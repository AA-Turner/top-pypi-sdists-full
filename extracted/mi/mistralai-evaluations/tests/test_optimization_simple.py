"""SimpleOptimizer (greedy hill-climb), driven by a fake in-memory context.

Same monotone toy objective as the GEPA test (score = x/10, optimum at 10) with a mutator
that nudges ``x`` upward, so we can assert the climb, the iteration budget, and patience.
Everything is scored on the single "all" subset — one comparable run per candidate.
"""

from collections.abc import Mapping

import pytest

from mistralai.evaluations.optimization._rng import DeterministicRng
from mistralai.evaluations.optimization.search_space import Scalar, Tunable
from mistralai.evaluations.optimization.simple import SimpleOptimizer
from mistralai.evaluations.optimization.types import (
    Candidate,
    EvaluationRequest,
    MutationRequest,
    MutationResult,
    OptimizeContext,
    TrajectoryDisplay,
)

_EVAL_RECORDS = 4


def _make_context(step: int = 1) -> tuple[OptimizeContext, dict[str, int]]:
    tunables = {"x": Tunable(seed=0, bounds=(0, 10))}
    calls = {"evaluate": 0, "mutate": 0, "all": 0}

    async def fake_evaluate(
        overrides: Mapping[str, Scalar],
        request: EvaluationRequest,
    ) -> Candidate:
        calls["evaluate"] += 1
        calls[request.observation_type] = calls.get(request.observation_type, 0) + 1
        x = float(overrides.get("x", 0))
        score = x / 10.0
        return Candidate(
            overrides=dict(overrides),
            gen=request.gen,
            parent_id=request.parent_id,
            instance_scores=[score] * _EVAL_RECORDS,
            aggregate=score,
            rationale=request.rationale,
            run_id=f"run-{request.gen}-{request.observation_type}",
        )

    async def fake_mutate(request: MutationRequest) -> MutationResult:
        calls["mutate"] += 1
        current = float(request.parent.overrides.get("x", 0))
        return MutationResult(overrides={"x": min(10, int(current) + step)}, hypothesis="nudge x up")

    ctx = OptimizeContext(
        tunables=tunables,
        dataset=[{}] * _EVAL_RECORDS,
        rng=DeterministicRng(0),
        _evaluate=fake_evaluate,
        _mutate=fake_mutate,
    )
    return ctx, calls


async def test_simple_climbs_to_optimum() -> None:
    ctx, calls = _make_context()
    result = await SimpleOptimizer(iterations=20, patience=99).search(ctx)

    assert result.optimized.params["x"] == 10
    assert result.optimized.score == 1.0
    assert result.baseline.params["x"] == 0  # the seed
    assert result.improved is True
    assert result.algorithm == "SimpleOptimizer"  # the algo names itself in the result
    assert result.stop_reason == "score_ceiling"
    assert result.candidates[0].overrides == {"x": 0}  # seed first
    # Every evaluation goes through the single-set "all" path (no GEPA subsets).
    assert calls["all"] == calls["evaluate"]


async def test_simple_scores_every_candidate_once() -> None:
    ctx, calls = _make_context()
    result = await SimpleOptimizer(iterations=3, patience=99).search(ctx)

    assert calls["mutate"] == 3  # exactly `iterations` rewrites
    # Seed + one run per rewrite (no separate pareto/holdout runs).
    assert calls["evaluate"] == 4
    assert len(result.candidates) == 4
    assert result.stop_reason == "max_iterations"

    with pytest.raises(ValueError, match="observation_type 'all' already used for trial '0'"):
        await ctx.evaluate({}, observation_type="all", gen="0", parent_id=None)
    with pytest.raises(ValueError, match="trajectory display for observation_type 'all' must be consistent"):
        await ctx.evaluate(
            {}, observation_type="all", trajectory=TrajectoryDisplay(order=1), gen="other", parent_id=None
        )
    assert calls["evaluate"] == 4


async def test_simple_stops_on_patience_when_stuck() -> None:
    # A mutator that never improves (step=0): the child ties the parent, so it's rejected
    # every round and patience halts the search after `patience` attempts.
    ctx, calls = _make_context(step=0)
    result = await SimpleOptimizer(iterations=10_000, patience=2).search(ctx)

    assert result.improved is False
    assert result.optimized.params["x"] == 0  # never moved off the seed
    assert result.stop_reason == "patience_exhausted"
    assert calls["mutate"] == 2  # stopped at patience, not 10_000


def _gate_context() -> OptimizeContext:
    # x=0 seed fails the gate (agg 0.5); x=1 passes the gate but scores lower (0.4); x>=2 has
    # the highest score (0.9) yet violates the gate. A score-only optimizer would pick x>=2.
    tunables = {"x": Tunable(seed=0, bounds=(0, 10))}
    scores = {0: (0.5, False), 1: (0.4, True)}

    async def fake_evaluate(
        overrides: Mapping[str, Scalar],
        request: EvaluationRequest,
    ) -> Candidate:
        x = int(overrides.get("x", 0))
        aggregate, passed = scores.get(x, (0.9, False))
        return Candidate(
            overrides=dict(overrides),
            gen=request.gen,
            parent_id=request.parent_id,
            instance_scores=[aggregate],
            aggregate=aggregate,
            passed_goals=passed,
            rationale=request.rationale,
        )

    async def fake_mutate(request: MutationRequest) -> MutationResult:
        return MutationResult(overrides={"x": min(10, int(request.parent.overrides.get("x", 0)) + 1)})

    return OptimizeContext(
        tunables=tunables,
        dataset=[{}],
        rng=DeterministicRng(0),
        _evaluate=fake_evaluate,
        _mutate=fake_mutate,
    )


async def test_simple_prefers_gate_passer_over_higher_score() -> None:
    result = await SimpleOptimizer(iterations=6, patience=6).search(_gate_context())

    # The winner is the gate-passing x=1 (score 0.4), NOT the higher-scoring x>=2 (0.9) that
    # violates the goal, nor the gate-failing seed x=0 (0.5).
    assert result.optimized.params["x"] == 1
    assert result.optimized.score == 0.4


def _early_stop_context() -> tuple[OptimizeContext, dict[str, int]]:
    # Monotone climb (score = x/10) with a declared goal at x>=5 (score 0.5). The goal is a
    # constraint, not a finish line: the search keeps climbing past it and stops early only when the
    # objective hits its ceiling (score 1.0 at x=10) — no rewrite can beat a maxed objective.
    tunables = {"x": Tunable(seed=0, bounds=(0, 10))}
    calls = {"mutate": 0}

    async def fake_evaluate(
        overrides: Mapping[str, Scalar],
        request: EvaluationRequest,
    ) -> Candidate:
        score = float(overrides.get("x", 0)) / 10.0
        return Candidate(
            overrides=dict(overrides),
            gen=request.gen,
            parent_id=request.parent_id,
            instance_scores=[score] * _EVAL_RECORDS,
            aggregate=score,
            passed_goals=score >= 0.5,
            rationale=request.rationale,
        )

    async def fake_mutate(request: MutationRequest) -> MutationResult:
        calls["mutate"] += 1
        return MutationResult(overrides={"x": min(10, int(request.parent.overrides.get("x", 0)) + 1)})

    return (
        OptimizeContext(
            tunables=tunables,
            dataset=[{}] * _EVAL_RECORDS,
            rng=DeterministicRng(0),
            _evaluate=fake_evaluate,
            _mutate=fake_mutate,
            objectives=[{"name": "m", "direction": "higher is better", "target": ">= 0.5", "weight": 1}],
        ),
        calls,
    )


async def test_simple_climbs_past_goal_and_stops_at_ceiling() -> None:
    ctx, calls = _early_stop_context()
    result = await SimpleOptimizer(iterations=20, patience=99).search(ctx)

    # The goal (>= 0.5) is a constraint, not a finish line: the search climbs past it all the way
    # to the optimum instead of stopping the moment the goal is cleared.
    assert result.improved is True
    assert result.optimized.params["x"] == 10
    assert result.optimized.score == 1.0
    # ...and it stops at the ceiling (reached after 10 rewrites) instead of running all 20 iterations.
    assert calls["mutate"] == 10
