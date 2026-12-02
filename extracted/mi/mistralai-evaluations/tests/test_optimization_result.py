"""``build_result``: mapping the engine's ``OptimizationResult`` -> the public ``OptimizeResult``.

Covers the three verdicts (success / best_attempt / no_change), the per-evaluator ``scores``
breakdown, the ``changed`` diff, and the clean (exclude_none) serialization the UI relies on.
Shared by the SDK ``client.evaluation.optimize()`` and the workflow ``evaluation.optimize()``.
"""

from typing import Any

from mistralai.evaluations import Evaluator, Goal
from mistralai.evaluations.optimization.result import build_result, optimization_outcome
from mistralai.evaluations.optimization.types import (
    Candidate,
    OptimizationResult,
    OptimizationStopReason,
    OptimizeVariantRaw,
)
from mistralai.evaluations.statistics import NumericStatistics


def _scorer(ctx: Any) -> float:  # never called — only the evaluators' goals are read
    return 0.0


def _stat(avg: float) -> NumericStatistics:
    return NumericStatistics(avg=avg, min=0.0, max=1.0, std=0.2, count=20)


# correctness has a >= 0.8 gate; relevance is goal-less.
EVALUATORS = [
    Evaluator(name="correctness", scorer=_scorer, aggregate_goal=Goal.gte(0.8)),
    Evaluator(name="relevance", scorer=_scorer),
]
FIXED = {"prompt": "base"}


def _candidate(
    gen: str, parent: str | None, temp: float, corr: float, rel: float, passed: bool, reason: str | None = None
) -> Candidate:
    return Candidate(
        overrides={"temperature": temp},
        gen=gen,
        parent_id=parent,
        aggregate=(corr + rel) / 2,
        per_evaluator={"correctness": corr, "relevance": rel},
        statistics={"correctness": _stat(corr), "relevance": _stat(rel)},
        passed_goals=passed,
        rationale=reason,
        run_url=f"http://run/{gen}",
    )


def _variant(
    score: float,
    temp: float,
    corr: float,
    rel: float,
    passed: bool,
    run_url: str | None = None,
    run_id: str | None = None,
) -> OptimizeVariantRaw:
    return OptimizeVariantRaw(
        params={"prompt": "base", "temperature": temp},
        score=score,
        run_url=run_url,
        run_id=run_id,
        passed_goals=passed,
        statistics={"correctness": _stat(corr), "relevance": _stat(rel)},
    )


def _assert_no_none(obj: Any) -> None:
    """No None survives serialization anywhere in the emitted tree (UI cleanliness)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            assert v is not None, f"null value at key {k!r}"
            _assert_no_none(v)
    elif isinstance(obj, list):
        for v in obj:
            _assert_no_none(v)


def test_success() -> None:
    result = OptimizationResult(
        baseline=_variant(0.50, 0.7, 0.40, 0.60, passed=False, run_url="http://b"),
        optimized=_variant(0.72, 0.3, 0.85, 0.74, passed=True, run_url="http://w"),
        improvement=0.22,
        improved=True,
        trial_resolutions={},
        algorithm="GEPA",
        candidates=[
            _candidate("0", None, 0.7, 0.40, 0.60, passed=False),
            _candidate("1", "0", 0.3, 0.85, 0.74, passed=True, reason="Lowered temperature"),
        ],
    )
    out = build_result(result, EVALUATORS, FIXED)

    assert out.verdict == "success"
    assert out.winner is not None
    assert out.best_attempt is None  # winner and best_attempt are mutually exclusive
    assert out.winner.gain == 0.22
    assert out.winner.gain_pct == 0.44
    # Per-evaluator gain vs baseline surfaces on the winner.
    assert out.winner.scores["correctness"]["gain"] == round(0.85 - 0.40, 4)
    # The gated evaluator now passes; the goal-less one has no goal block.
    assert out.winner.scores["correctness"]["goal"]["gate"] == "pass"
    assert "goal" not in out.winner.scores["relevance"]

    dumped = out.model_dump()
    _assert_no_none(dumped)
    assert dumped["summary"].endswith("success)")
    assert "best_attempt" not in dumped  # no null-best_attempt noise
    # "from" alias renders; baseline (seed) has no parent, so it is dropped by exclude_none.
    assert "from" not in dumped["trajectory"][0]
    assert dumped["trajectory"][1]["from"] == "0"
    assert dumped["trajectory"][1]["changed"] == {"temperature": 0.3}
    assert dumped["trajectory"][0]["changed"] == {}


def test_best_attempt_surfaces_when_a_candidate_beat_the_baseline() -> None:
    # No candidate passes the gates, but the crowned candidate (surfaced by the SDK as `optimized`)
    # beat the baseline — so it shows up as `best_attempt`, with its gain and remaining blocked gate.
    result = OptimizationResult(
        baseline=_variant(0.50, 0.7, 0.40, 0.60, passed=False, run_url="http://b"),
        optimized=_variant(0.68, 0.3, 0.70, 0.55, passed=False, run_url="http://a"),
        improvement=0.18,
        improved=False,
        trial_resolutions={},
        algorithm="GEPA",
        candidates=[
            _candidate("0", None, 0.7, 0.40, 0.60, passed=False),
            _candidate("1", "0", 0.3, 0.70, 0.55, passed=False, reason="Tightened instructions"),
        ],
    )
    out = build_result(result, EVALUATORS, FIXED)

    assert out.verdict == "best_attempt"
    assert out.winner is None
    assert out.best_attempt is not None
    assert out.best_attempt.gain == 0.18
    assert out.best_attempt.gain_pct == 0.36
    # The remaining blocking gate is visible on the attempt.
    assert out.best_attempt.scores["correctness"]["goal"]["gate"] == "fail"
    assert out.best_attempt.scores["correctness"]["gain"] == round(0.70 - 0.40, 4)
    assert "correctness" in out.summary  # names the blocking evaluator
    assert "best attempt" in out.summary

    dumped = out.model_dump()
    _assert_no_none(dumped)
    assert "winner" not in dumped  # no null-winner noise


def test_best_attempt_when_baseline_passes_but_candidate_regresses_on_holdout() -> None:
    # GEPA can crown a candidate that outscores the baseline on D_pareto but fails its gates on the
    # holdout, while the baseline passes the holdout with a lower score. That is not `no_change`
    # ("nothing beat it" would be false): the higher-scoring, still-infeasible attempt is surfaced.
    baseline = _variant(0.50, 0.7, 0.85, 0.90, passed=True, run_url="http://b")  # passes its gate
    result = OptimizationResult(
        baseline=baseline,
        optimized=_variant(0.72, 0.3, 0.70, 0.98, passed=False, run_url="http://a"),  # higher score, gate fails
        improvement=0.22,
        improved=False,
        trial_resolutions={},
        algorithm="GEPA",
        candidates=[
            _candidate("0", None, 0.7, 0.85, 0.90, passed=True),
            _candidate("1", "0", 0.3, 0.70, 0.98, passed=False, reason="Overfit the pareto set"),
        ],
    )
    out = build_result(result, EVALUATORS, FIXED)

    assert out.verdict == "best_attempt"  # not no_change — a candidate did beat the baseline
    assert out.winner is None
    assert out.best_attempt is not None
    assert out.best_attempt.gain == 0.22
    assert out.best_attempt.scores["correctness"]["goal"]["gate"] == "fail"
    assert "beat the baseline" in out.summary
    _assert_no_none(out.model_dump())


def test_best_attempt_blocked_by_reflects_the_attempt_not_the_baseline() -> None:
    # The summary's "blocked by" must name the gates still failing on the *best attempt*, not the
    # baseline: the attempt can clear a gate the baseline failed. Here it clears `speed` but still
    # fails `accuracy`, so only `accuracy` should be named.
    evaluators = [
        Evaluator(name="accuracy", scorer=_scorer, aggregate_goal=Goal.gte(0.8)),
        Evaluator(name="speed", scorer=_scorer, aggregate_goal=Goal.gte(0.8)),
    ]
    baseline = OptimizeVariantRaw(
        params={"prompt": "base"},
        score=0.40,
        passed_goals=False,
        statistics={"accuracy": _stat(0.40), "speed": _stat(0.40)},  # both gates fail
    )
    optimized = OptimizeVariantRaw(
        params={"prompt": "base", "tuned": 1},
        score=0.70,
        passed_goals=False,
        statistics={"accuracy": _stat(0.55), "speed": _stat(0.90)},  # speed now passes, accuracy still fails
    )
    result = OptimizationResult(
        baseline=baseline,
        optimized=optimized,
        improvement=0.30,
        improved=False,
        trial_resolutions={},
        algorithm="GEPA",
        candidates=[
            Candidate(
                overrides={},
                gen="0",
                parent_id=None,
                aggregate=0.40,
                per_evaluator={"accuracy": 0.40, "speed": 0.40},
                statistics={"accuracy": _stat(0.40), "speed": _stat(0.40)},
                passed_goals=False,
            )
        ],
    )
    out = build_result(result, evaluators, {"prompt": "base"})

    assert out.verdict == "best_attempt"
    assert out.best_attempt is not None
    assert "accuracy" in out.summary  # still blocking the best attempt
    assert "speed" not in out.summary  # the best attempt cleared it — don't misreport it as blocking
    assert out.best_attempt.scores["speed"]["goal"]["gate"] == "pass"
    assert out.best_attempt.scores["accuracy"]["goal"]["gate"] == "fail"
    _assert_no_none(out.model_dump())


def test_no_change_when_failing_baseline_was_not_beaten() -> None:
    # No candidate passes the gates AND none beat the baseline (SDK returns the baseline as
    # `optimized`): the baseline stands, and the summary says it still fails its goals.
    baseline = _variant(0.50, 0.7, 0.40, 0.60, passed=False, run_url="http://b")
    result = OptimizationResult(
        baseline=baseline,
        optimized=baseline,  # seed stayed crowned → SDK returns the baseline unchanged
        improvement=0.0,
        improved=False,
        trial_resolutions={},
        algorithm="GEPA",
        candidates=[
            _candidate("0", None, 0.7, 0.40, 0.60, passed=False),
            _candidate("1", "0", 0.3, 0.55, 0.70, passed=False, reason="Tightened instructions"),
        ],
    )
    out = build_result(result, EVALUATORS, FIXED)

    assert out.verdict == "no_change"
    assert out.winner is None
    assert out.best_attempt is None
    assert "correctness" in out.summary  # names the blocking evaluator
    assert "still fails its goals" in out.summary
    # Every attempt fails the gate, visible per-evaluator in the trajectory.
    assert all(c.scores["correctness"]["goal"]["gate"] == "fail" for c in out.trajectory)

    dumped = out.model_dump()
    _assert_no_none(dumped)
    assert "winner" not in dumped
    assert "best_attempt" not in dumped


def test_no_change_when_baseline_already_best() -> None:
    baseline = _variant(0.90, 0.7, 0.90, 0.90, passed=True)
    result = OptimizationResult(
        baseline=baseline,
        optimized=baseline,
        improvement=0.0,
        improved=False,
        trial_resolutions={},
        algorithm="SimpleOptimizer",
        candidates=[_candidate("0", None, 0.7, 0.90, 0.90, passed=True)],
    )
    out = build_result(result, EVALUATORS, FIXED)

    assert out.verdict == "no_change"
    assert out.winner is None
    assert out.baseline.gate == "pass"


def test_gated_evaluator_missing_from_statistics_still_surfaces() -> None:
    # correctness has a >= 0.8 gate but no statistics entry (e.g. every score errored). It fails
    # its gate closed, so it must still appear in scores (gate=fail) and be named in the summary.
    baseline = OptimizeVariantRaw(
        params={"prompt": "base"}, score=0.60, passed_goals=False, statistics={"relevance": _stat(0.60)}
    )
    result = OptimizationResult(
        baseline=baseline,
        optimized=baseline,
        improvement=0.0,
        improved=False,
        trial_resolutions={},
        algorithm="GEPA",
        candidates=[
            Candidate(
                overrides={},
                gen="0",
                parent_id=None,
                aggregate=0.60,
                per_evaluator={"relevance": 0.60},
                statistics={"relevance": _stat(0.60)},
                passed_goals=False,
            )
        ],
    )
    out = build_result(result, EVALUATORS, {"prompt": "base"})

    assert out.verdict == "no_change"
    assert out.baseline.scores["correctness"]["goal"]["gate"] == "fail"
    assert "correctness" in out.summary
    _assert_no_none(out.model_dump())


def test_gate_absent_without_declared_goals() -> None:
    # With no threshold Goal anywhere, there is nothing to gate on — gate stays None (dropped).
    evaluators = [Evaluator(name="relevance", scorer=_scorer)]
    baseline = OptimizeVariantRaw(
        params={"prompt": "base"}, score=0.6, passed_goals=True, statistics={"relevance": _stat(0.6)}
    )
    result = OptimizationResult(
        baseline=baseline,
        optimized=baseline,
        improvement=0.0,
        improved=False,
        trial_resolutions={},
        candidates=[
            Candidate(
                overrides={},
                gen="0",
                parent_id=None,
                aggregate=0.6,
                per_evaluator={"relevance": 0.6},
                statistics={"relevance": _stat(0.6)},
                passed_goals=True,
            )
        ],
    )
    out = build_result(result, evaluators, {"prompt": "base"})

    assert out.verdict == "no_change"
    assert out.baseline.gate is None
    assert "gate" not in out.model_dump()["baseline"]


def test_optimization_outcome_points_at_trials_on_success() -> None:
    # The persisted outcome must reference the baseline and winner *trials* by id (resolved from the
    # run each variant was scored on), the single source of truth for "who won".
    result = OptimizationResult(
        baseline=_variant(0.50, 0.7, 0.40, 0.60, passed=False, run_url="http://b", run_id="run-baseline"),
        optimized=_variant(0.72, 0.3, 0.85, 0.74, passed=True, run_url="http://w", run_id="run-winner"),
        improvement=0.22,
        improved=True,
        trial_resolutions={},
        algorithm="GEPA",
        candidates=[
            _candidate("0", None, 0.7, 0.40, 0.60, passed=False),
            _candidate("1", "0", 0.3, 0.85, 0.74, passed=True),
        ],
    )
    trial_id_by_run_id = {"run-baseline": "trial-0", "run-winner": "trial-1"}
    outcome = optimization_outcome(build_result(result, EVALUATORS, FIXED), trial_id_by_run_id)

    assert outcome["verdict"] == "success"
    assert outcome["summary"]
    assert outcome["baseline_trial_id"] == "trial-0"
    assert outcome["winner_trial_id"] == "trial-1"
    assert "best_attempt_trial_id" not in outcome


def test_optimization_outcome_baseline_only_on_no_change() -> None:
    baseline = _variant(0.90, 0.7, 0.90, 0.90, passed=True, run_id="run-seed")
    result = OptimizationResult(
        baseline=baseline,
        optimized=baseline,
        improvement=0.0,
        improved=False,
        trial_resolutions={},
        algorithm="SimpleOptimizer",
        candidates=[_candidate("0", None, 0.7, 0.90, 0.90, passed=True)],
    )
    outcome = optimization_outcome(build_result(result, EVALUATORS, FIXED), {"run-seed": "trial-0"})

    assert outcome["verdict"] == "no_change"
    assert outcome["baseline_trial_id"] == "trial-0"
    assert "winner_trial_id" not in outcome
    assert "best_attempt_trial_id" not in outcome


def test_optimization_outcome_includes_explicit_stop_reason() -> None:
    baseline = _variant(1.0, 0.7, 1.0, 1.0, passed=True, run_id="run-seed")
    result = OptimizationResult(
        baseline=baseline,
        optimized=baseline,
        improvement=0.0,
        improved=False,
        trial_resolutions={},
        algorithm="SimpleOptimizer",
        candidates=[_candidate("0", None, 0.7, 1.0, 1.0, passed=True)],
        stop_reason=OptimizationStopReason.SCORE_CEILING,
    )

    outcome = optimization_outcome(build_result(result, EVALUATORS, FIXED), {"run-seed": "trial-0"})

    assert outcome["stop_reason"] == "score_ceiling"


def test_show_prints_optimization_url(capsys: Any) -> None:
    from mistralai.evaluations.optimization.result import OptimizeResult, OptimizeVariant

    result = OptimizeResult(
        optimization_url="https://console.test/observability/optimizations/opt-1",
        algorithm="SimpleOptimizer",
        summary="0.00 -> 1.00",
        verdict="success",
        baseline=OptimizeVariant(score=0.0, system={}),
    )
    result.show()
    out = capsys.readouterr().out
    assert "View this optimization in AI Studio" in out
    assert "optimizations/opt-1" in out
