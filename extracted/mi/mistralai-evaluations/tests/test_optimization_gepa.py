"""GEPA search loop, driven by a fake in-memory context (no network, deterministic).

Models a monotone objective in one numeric tunable ``x`` (score = x/10, optimum at 10)
and a mutator that nudges ``x`` upward, so we can assert the loop climbs, respects the
iteration count, and stops on patience.
"""

from collections.abc import Mapping, Sequence

import pytest

from mistralai.evaluations.models import InputRecord
from mistralai.evaluations.optimization._rng import DeterministicRng
from mistralai.evaluations.optimization.gepa import GEPA
from mistralai.evaluations.optimization.search_space import Scalar, Tunable
from mistralai.evaluations.optimization.simple import SimpleOptimizer
from mistralai.evaluations.optimization.types import (
    Candidate,
    DatasetSplit,
    EvaluationRequest,
    MutationRequest,
    MutationResult,
    OptimizeContext,
)


def test_split_dataset() -> None:
    with pytest.warns(UserWarning, match="skipped 2 record"):
        groups = SimpleOptimizer().split_dataset(
            [
                {"split": "first", "id": 1},
                {"split": "second", "id": 2},
                {"split": "unknown", "id": 3},
                {"id": 4},
            ],
            ("first", "second"),
            split="split",
        )

    assert groups == {
        "first": [{"id": 1}],
        "second": [{"id": 2}],
    }

    random_groups = SimpleOptimizer().split_dataset([{"id": i} for i in range(5)], ("first", "second"))
    assert {name: len(records) for name, records in random_groups.items()} == {"first": 3, "second": 2}


async def test_gepa_owns_evaluation_policy() -> None:
    requests: list[EvaluationRequest] = []
    split_calls = 0

    async def evaluate(overrides: Mapping[str, Scalar], request: EvaluationRequest) -> Candidate:
        requests.append(request)
        score = float(overrides.get("x", 0)) / 2
        return Candidate(
            overrides=dict(overrides),
            gen=request.gen,
            parent_id=request.parent_id,
            instance_scores=[score] * len(request.dataset),
            aggregate=score,
            rationale=request.rationale,
        )

    async def mutate(_: MutationRequest) -> MutationResult:
        return MutationResult(overrides={"x": 1})

    dataset = [{"id": id_} for id_ in ("feedback-1", "feedback-2", "pareto", "holdout")]

    def split(records: Sequence[InputRecord]) -> DatasetSplit:
        nonlocal split_calls
        split_calls += 1
        return {name: [record for record in records if str(record["id"]).startswith(name)] for name in groups}

    groups = ("feedback", "pareto", "holdout")
    ctx = OptimizeContext(
        tunables={"x": Tunable(seed=0, bounds=(0, 2))},
        dataset=dataset,
        rng=DeterministicRng(0),
        _evaluate=evaluate,
        _mutate=mutate,
    )

    algo = GEPA(
        iterations=1,
        pareto_size=10,  # ignored because the callback defines the splits
        minibatch_size=1,
        split=split,
    )
    algo.validate(dataset)
    await algo.search(ctx)

    assert [request.observation_type for request in requests] == [
        "pareto",
        "feedback",
        "feedback",
        "pareto",
        "holdout",
        "holdout",
    ]
    assert requests[0].dataset == [{"id": "pareto"}]
    assert requests[1].dataset == requests[2].dataset
    assert requests[1].dataset[0]["id"] in {"feedback-1", "feedback-2"}
    assert requests[3].dataset == [{"id": "pareto"}]
    assert requests[4].dataset == requests[5].dataset == [{"id": "holdout"}]
    assert [request.include_details for request in requests] == [True, True, True, True, False, False]
    assert [request.record_trial for request in requests] == [True, False, True, True, True, True]
    assert [request.trajectory.views for request in requests] == [
        ("search", "outcome"),
        ("search",),
        ("search",),
        ("search", "outcome"),
        ("outcome",),
        ("outcome",),
    ]
    assert [request.trajectory.gate_after for request in requests] == [False, False, True, False, False, False]
    assert [request.trajectory.order for request in requests] == [1, None, 0, 1, 2, 2]
    assert split_calls == 1


def _make_context() -> tuple[OptimizeContext, dict[str, int]]:
    tunables = {"x": Tunable(seed=0, bounds=(0, 10))}
    calls = {"evaluate": 0, "mutate": 0}

    async def fake_evaluate(
        overrides: Mapping[str, Scalar],
        request: EvaluationRequest,
    ) -> Candidate:
        calls["evaluate"] += 1
        x = float(overrides.get("x", 0))
        score = x / 10.0
        n = len(request.dataset)
        return Candidate(
            overrides=dict(overrides),
            gen=request.gen,
            parent_id=request.parent_id,
            instance_scores=[score] * n,
            aggregate=score,
            rationale=request.rationale,
            run_id=f"run-{request.gen}-{request.observation_type}",
        )

    async def fake_mutate(request: MutationRequest) -> MutationResult:
        calls["mutate"] += 1
        current = float(request.parent.overrides.get("x", 0))
        return MutationResult(overrides={"x": min(10, int(current) + 1)}, hypothesis="nudge x up")

    ctx = OptimizeContext(
        tunables=tunables,
        dataset=[{}] * 10,
        rng=DeterministicRng(0),
        _evaluate=fake_evaluate,
        _mutate=fake_mutate,
    )
    return ctx, calls


async def test_gepa_climbs_to_optimum() -> None:
    ctx, calls = _make_context()
    result = await GEPA(iterations=20, patience=99).search(ctx)

    assert result.optimized.params["x"] == 10
    assert result.optimized.score == 1.0
    assert result.baseline.params["x"] == 0  # the seed
    assert result.improved is True
    assert result.candidates[0].overrides == {"x": 0}  # seed first
    assert calls["mutate"] >= 1


async def test_gepa_respects_iterations() -> None:
    ctx, calls = _make_context()
    result = await GEPA(iterations=3, patience=99).search(ctx)

    assert calls["mutate"] == 3  # exactly `iterations` mutation attempts
    # Each attempt climbs and is accepted → seed + 3 children in the trajectory.
    assert len(result.candidates) == 4
    assert result.stop_reason == "max_iterations"


async def test_gepa_stops_on_patience_at_plateau() -> None:
    result = await GEPA(iterations=10_000, patience=2, max_metric_calls=10_000).search(_no_feasible_context())

    # Climbs 0..10 then plateaus; patience halts it well short of 10_000 iterations.
    assert result.optimized.score == 1.0
    assert len(result.candidates) < 30
    assert result.stop_reason == "patience_exhausted"


def _no_feasible_context() -> OptimizeContext:
    # Every candidate climbs in score (x/10) but NONE satisfies the goals. Mirrors the real
    # summarization run: the winner beats the baseline on aggregate yet fails a hard Goal.
    tunables = {"x": Tunable(seed=0, bounds=(0, 10))}

    async def fake_evaluate(
        overrides: Mapping[str, Scalar],
        request: EvaluationRequest,
    ) -> Candidate:
        score = float(overrides.get("x", 0)) / 10.0
        n = len(request.dataset)
        return Candidate(
            overrides=dict(overrides),
            gen=request.gen,
            parent_id=request.parent_id,
            instance_scores=[score] * n,
            aggregate=score,
            passed_goals=False,
            rationale=request.rationale,
        )

    async def fake_mutate(request: MutationRequest) -> MutationResult:
        return MutationResult(overrides={"x": min(10, int(request.parent.overrides.get("x", 0)) + 1)})

    return OptimizeContext(
        tunables=tunables,
        dataset=[{}] * 10,
        rng=DeterministicRng(0),
        _evaluate=fake_evaluate,
        _mutate=fake_mutate,
    )


async def test_gepa_no_win_when_no_candidate_passes_goals() -> None:
    result = await GEPA(iterations=20, patience=99).search(_no_feasible_context())

    # No candidate satisfies the goals, so there is no winner (improved is False). But the crowned
    # candidate — a higher-scoring, still-goal-failing attempt — is surfaced as `optimized` (the
    # best attempt) rather than the baseline fallback, so callers can show the closest try.
    assert result.improved is False
    assert result.optimized.passed_goals is False
    assert result.optimized.params != result.baseline.params
    assert result.optimized.score > result.baseline.score
    assert result.improvement > 0.0
    # The rejected attempts are still visible in the trajectory.
    assert any(c.overrides.get("x") not in (0, None) for c in result.candidates)


def _early_stop_context() -> OptimizeContext:
    # A monotone climb (score = x/10) with a declared goal at x>=5 (score 0.5). The goal is a
    # constraint, not a finish line: the search keeps climbing past it, up to the ceiling (1.0).
    tunables = {"x": Tunable(seed=0, bounds=(0, 10))}

    async def fake_evaluate(
        overrides: Mapping[str, Scalar],
        request: EvaluationRequest,
    ) -> Candidate:
        score = float(overrides.get("x", 0)) / 10.0
        n = len(request.dataset)
        return Candidate(
            overrides=dict(overrides),
            gen=request.gen,
            parent_id=request.parent_id,
            instance_scores=[score] * n,
            aggregate=score,
            passed_goals=score >= 0.5,
            rationale=request.rationale,
        )

    async def fake_mutate(request: MutationRequest) -> MutationResult:
        return MutationResult(overrides={"x": min(10, int(request.parent.overrides.get("x", 0)) + 1)})

    return OptimizeContext(
        tunables=tunables,
        dataset=[{}] * 10,
        rng=DeterministicRng(0),
        _evaluate=fake_evaluate,
        _mutate=fake_mutate,
        objectives=[{"name": "m", "direction": "higher is better", "target": ">= 0.5", "weight": 1}],
    )


async def test_gepa_climbs_past_goal_to_ceiling() -> None:
    result = await GEPA(iterations=20, patience=99).search(_early_stop_context())

    # The goal (>= 0.5) is a constraint, not a finish line: the search climbs past it all the way
    # to the optimum (score 1.0) instead of stopping the moment the goal is cleared.
    assert result.improved is True
    assert result.optimized.score == 1.0
    assert result.optimized.params["x"] == 10


def _gate_context() -> OptimizeContext:
    # The seed x=0 passes the gate (agg 0.5); the mutated x=1 scores higher on the minibatch
    # (0.9) but violates the gate. A score-only minibatch gate would promote it.
    tunables = {"x": Tunable(seed=0, bounds=(0, 10))}
    scores = {0: (0.5, True), 1: (0.9, False)}

    async def fake_evaluate(
        overrides: Mapping[str, Scalar],
        request: EvaluationRequest,
    ) -> Candidate:
        x = int(overrides.get("x", 0))
        aggregate, passed = scores.get(x, (0.9, False))
        n = len(request.dataset)
        return Candidate(
            overrides=dict(overrides),
            gen=request.gen,
            parent_id=request.parent_id,
            instance_scores=[aggregate] * n,
            aggregate=aggregate,
            passed_goals=passed,
            rationale=request.rationale,
        )

    async def fake_mutate(request: MutationRequest) -> MutationResult:
        return MutationResult(overrides={"x": min(10, int(request.parent.overrides.get("x", 0)) + 1)})

    return OptimizeContext(
        tunables=tunables,
        dataset=[{}] * 10,
        rng=DeterministicRng(0),
        _evaluate=fake_evaluate,
        _mutate=fake_mutate,
    )


async def test_gepa_minibatch_gate_rejects_gate_violator() -> None:
    result = await GEPA(iterations=6, patience=2).search(_gate_context())

    # The higher-scoring but gate-violating child never passes the minibatch gate, so it's
    # never Pareto-evaluated nor added to the archive; the seed stays the winner.
    assert result.optimized.params["x"] == 0
    assert result.improved is False
    # Rejected children carry only a minibatch score, so they're not in history (candidates)
    # either — history stays on the D_pareto scale.
    assert len(result.candidates) == 1
    assert result.candidates[0].overrides == {"x": 0}
    assert "rejected" in result.trial_resolutions.values()


def _overfit_context() -> OptimizeContext:
    """A candidate that clears the gate on D_pareto (x>=8) but only *generalizes* to the holdout at
    x=10 — models overfitting the selection set. Stopping on the pareto gate would crown a candidate
    that then fails the final holdout check."""
    tunables = {"x": Tunable(seed=0, bounds=(0, 10))}

    async def fake_evaluate(
        overrides: Mapping[str, Scalar],
        request: EvaluationRequest,
    ) -> Candidate:
        x = int(overrides.get("x", 0))
        score = x / 10.0
        passed = x >= 10 if request.observation_type == "holdout" else score >= 0.8
        n = len(request.dataset)
        return Candidate(
            overrides=dict(overrides),
            gen=request.gen,
            parent_id=request.parent_id,
            instance_scores=[score] * n,
            aggregate=score,
            passed_goals=passed,
            rationale=request.rationale,
        )

    async def fake_mutate(request: MutationRequest) -> MutationResult:
        return MutationResult(overrides={"x": min(10, int(request.parent.overrides.get("x", 0)) + 1)})

    return OptimizeContext(
        tunables=tunables,
        dataset=[{}] * 10,
        rng=DeterministicRng(0),
        _evaluate=fake_evaluate,
        _mutate=fake_mutate,
        objectives=[{"name": "m", "target": ">= 0.8"}],
    )


async def test_gepa_stops_on_ceiling_only_once_feedback_is_maxed() -> None:
    # x=8 clears the pareto gate but overfits (fails holdout); GEPA must not stop there. It keeps
    # searching until x=10 maxes every feedback record, which also generalizes to the holdout.
    result = await GEPA(max_metric_calls=10_000).search(_overfit_context())
    assert result.optimized.params["x"] == 10
    assert result.improved is True
    assert result.stop_reason == "score_ceiling"


def _split_verdict_context() -> tuple[OptimizeContext, dict[str, object]]:
    """Pareto (stable) says the parent FAILS its gate; the noisy feedback minibatch says it PASSES.
    The mutation request must carry the *pareto* verdict — the minibatch only supplies failures."""
    tunables = {"x": Tunable(seed=0, bounds=(0, 10))}
    captured: dict[str, object] = {}

    async def fake_evaluate(
        overrides: Mapping[str, Scalar],
        request: EvaluationRequest,
    ) -> Candidate:
        on_feedback = request.observation_type == "feedback"
        passed = on_feedback  # feedback: passes (noisy) ; pareto/holdout: fails (stable)
        report = [{"name": "m", "avg": 0.9 if on_feedback else 0.2, "target": ">= 0.5", "passed": passed}]
        n = len(request.dataset)
        return Candidate(
            overrides=dict(overrides),
            gen=request.gen,
            parent_id=request.parent_id,
            instance_scores=[0.2] * n,
            aggregate=0.2,
            passed_goals=passed,
            gate_report=report,
            rationale=request.rationale,
        )

    async def fake_mutate(request: MutationRequest) -> MutationResult:
        captured["request"] = request
        return MutationResult(overrides={"x": 1}, hypothesis="up")

    ctx = OptimizeContext(
        tunables=tunables,
        dataset=[{}] * 10,
        rng=DeterministicRng(0),
        _evaluate=fake_evaluate,
        _mutate=fake_mutate,
        objectives=[{"name": "m", "target": ">= 0.5"}],
    )
    return ctx, captured


async def test_mutation_request_uses_pareto_verdict_not_minibatch() -> None:
    ctx, captured = _split_verdict_context()
    await GEPA(iterations=1, patience=99).search(ctx)
    parent = captured["request"].parent  # type: ignore[attr-defined]
    # Stable pareto verdict, not the noisy minibatch's — else the mutator gets the wrong signal.
    assert parent.passed_goals is False
    assert parent.gate_report[0]["passed"] is False
    assert parent.gate_report[0]["avg"] == 0.2


def _minibatch_gate_context() -> OptimizeContext:
    """Parent passes on D_pareto but *fails* on the fresh minibatch; the child *passes* the minibatch
    at a lower aggregate. The minibatch gate must promote the child (it beat the parent on those
    examples) — swapping in the parent's pareto verdict for the request must not corrupt that gate."""
    tunables = {"x": Tunable(seed=0, bounds=(0, 10))}

    async def fake_evaluate(
        overrides: Mapping[str, Scalar],
        request: EvaluationRequest,
    ) -> Candidate:
        x = int(overrides.get("x", 0))
        if request.observation_type == "holdout":
            passed, agg = False, x / 10.0  # holdout fails → never confirms an early stop
        elif request.observation_type == "feedback":
            passed, agg = x >= 1, (0.5 if x == 0 else 0.4)  # parent fails minibatch, child passes (lower agg)
        else:  # pareto
            passed, agg = True, x / 10.0  # parent passes on the stable set
        n = len(request.dataset)
        return Candidate(
            overrides=dict(overrides),
            gen=request.gen,
            parent_id=request.parent_id,
            instance_scores=[agg] * n,
            aggregate=agg,
            passed_goals=passed,
            gate_report=[{"name": "m", "passed": passed, "target": ">= 0.5", "avg": agg}],
            rationale=request.rationale,
        )

    async def fake_mutate(request: MutationRequest) -> MutationResult:
        return MutationResult(overrides={"x": int(request.parent.overrides.get("x", 0)) + 1}, hypothesis="up")

    return OptimizeContext(
        tunables=tunables,
        dataset=[{}] * 10,
        rng=DeterministicRng(0),
        _evaluate=fake_evaluate,
        _mutate=fake_mutate,
        objectives=[{"name": "m", "target": ">= 0.5"}],
    )


async def test_minibatch_gate_uses_minibatch_verdict_not_pareto() -> None:
    # The child beats the parent on the minibatch (passes the gate the parent fails), so it must be
    # promoted — even though the parent's *pareto* verdict (used only for the mutator breakdown) says
    # the parent passes. A corrupted gate would reject the child, leaving only the seed.
    result = await GEPA(iterations=1, patience=99).search(_minibatch_gate_context())
    assert len(result.candidates) == 2  # seed + the promoted child
