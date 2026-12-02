"""The public, UI-shaped optimization result — shared by the SDK and the workflow plugin.

The optimizer *engine* (``GEPA`` / ``SimpleOptimizer``) returns a raw
:class:`~mistralai.evaluations.optimization.types.OptimizationResult`
(baseline / optimized / improved / candidates). ``build_result`` maps that into this
serializable, human-first shape — ``verdict`` + ``winner``/``best_attempt`` + per-evaluator
``scores`` breakdown + ``trajectory`` — so ``client.evaluation.optimize()`` and the workflow
``evaluation.optimize()`` return the *same* thing.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from mistralai.evaluations.models import Evaluator
from mistralai.evaluations.optimization import objective
from mistralai.evaluations.optimization.search_space import materialize
from mistralai.evaluations.optimization.types import Candidate, OptimizationResult, OptimizationStopReason
from mistralai.evaluations.statistics import CategoricalStatistics, NumericStatistics

__all__ = ["OptimizeCandidate", "OptimizeResult", "OptimizeVariant", "build_result", "optimization_outcome"]


class OptimizeVariant(BaseModel):
    """A scored System configuration (baseline, winner, or best attempt), with a per-evaluator
    breakdown.

    ``scores`` maps each evaluator to a dict of practical fields for a UI: ``value`` + the
    distribution (``min``/``max``/``std``/``count``), an optional ``goal`` block
    (``target``/``direction``/``gate``), and — on the winner/best attempt only — ``gain``/``gain_pct``
    versus the baseline. Empty/irrelevant keys are omitted (see ``OptimizeResult.model_dump``).
    """

    score: float  # aggregate objective (drives winner selection)
    system: dict[str, Any]  # the full System configuration (fixed + tunable slots)
    scores: dict[str, dict[str, Any]] = {}  # per-evaluator breakdown
    gate: str | None = None  # "pass" | "fail" overall; None when no threshold Goal is declared
    run_url: str | None = None
    run_id: str | None = None  # the linked run this variant was scored on, when persisted
    gain: float | None = None  # winner/best attempt: absolute aggregate delta vs baseline
    gain_pct: float | None = None  # winner/best attempt: relative delta vs baseline


class OptimizeCandidate(BaseModel):
    """One point in the search trajectory, in chronological (generation) order."""

    model_config = ConfigDict(populate_by_name=True)

    gen: str
    from_: str | None = Field(default=None, alias="from")  # parent generation ("current" it evolved from)
    score: float
    gate: str | None = None  # "pass" | "fail"; None when no threshold Goal is declared
    scores: dict[str, dict[str, Any]] = {}  # per-evaluator breakdown
    system: dict[str, Any] = {}  # full config for this candidate (comparable to baseline/winner)
    changed: dict[str, Any] = {}  # the tunable slots this candidate changed vs its parent ("tentative")
    reasoning: str | None = None  # why the mutator proposed this candidate
    run_url: str | None = None


class OptimizeResult(BaseModel):
    """Serializable optimization output — baseline vs winner/best attempt + trajectory.

    ``verdict`` is one of:
    - ``success`` — a candidate passed every goal and beat/rescued the baseline (``winner`` set);
    - ``best_attempt`` — no valid winner, but a candidate outscored the baseline while still
      failing a gate; ``best_attempt`` holds it;
    - ``no_change`` — nothing beat the baseline. The summary says whether the baseline itself
      still fails its goals.
    """

    # AI Studio optimization detail-page URL; set only when the optimization is persisted. Declared
    # first so it surfaces at the top of the serialized output.
    optimization_url: str | None = None
    algorithm: str = ""  # the optimizer that produced this (e.g. "GEPA", "SimpleOptimizer")
    summary: str = ""  # one-line human summary, read first in the UI
    verdict: str = ""  # success | best_attempt | no_change
    stop_reason: OptimizationStopReason | None = None
    baseline: OptimizeVariant
    winner: OptimizeVariant | None = None  # set only on `success`
    best_attempt: OptimizeVariant | None = None  # set on `best_attempt` when a candidate beat the baseline
    trajectory: list[OptimizeCandidate] = []

    def model_dump(self, **kwargs: Any) -> dict[str, Any]:
        # Callers serialize this over the wire via model_dump() with no args; force exclude_none +
        # by_alias so the JSON stays clean (no `null`/`None` noise) and ``from`` renders right.
        kwargs.setdefault("exclude_none", True)
        kwargs.setdefault("by_alias", True)
        return super().model_dump(**kwargs)

    def show(self) -> None:
        """Print the winner (or best attempt) + search trajectory to the terminal. This model
        serializes to a dict over the wire, so re-hydrate with ``OptimizeResult.model_validate(...)``."""
        title = f"=== Optimization result ({self.algorithm}) ===" if self.algorithm else "=== Optimization result ==="
        lines = [f"\n{title}", self.summary, f"\nBASELINE  score {self.baseline.score:.3f}"]
        lines.append(f"          {self.baseline.system}")
        highlight = self.winner or self.best_attempt
        if highlight is not None:
            label = "WINNER  " if self.winner is not None else "BEST TRY"
            gain = highlight.gain or 0.0
            lines.append(f"{label}  score {highlight.score:.3f} ({gain:+.3f}, {self.verdict})")
            lines.append(f"          {highlight.system}")
            if highlight.run_url:
                lines.append(f"          {highlight.run_url}")
        else:
            lines.append(f"WINNER    none ({self.verdict})")
        lines.append(f"\nTrajectory ({len(self.trajectory)} candidates)  (✓/✗ = passes goal thresholds)")
        for c in self.trajectory:
            mark = {"pass": "✓", "fail": "✗"}.get(c.gate or "", "·")
            metrics = "  ".join(
                f"{name}={s['value']:.2f}" for name, s in c.scores.items() if isinstance(s.get("value"), int | float)
            )
            parent = f" ←gen{c.from_}" if c.from_ is not None else " (seed)"
            lines.append(f"  {mark} gen{c.gen:<3} score={c.score:.3f}  {metrics}{parent}")
            if c.reasoning:
                lines.append(f"      {c.reasoning}")
        if self.optimization_url:
            lines.append(f"\nView this optimization in AI Studio: {self.optimization_url}")
        print("\n".join(lines))  # noqa: T201  — a user-facing display helper, print is intended


def optimization_outcome(
    result: OptimizeResult,
    trial_id_by_run_id: Mapping[str, str],
    *,
    change_descriptor: dict[str, str] | None = None,
) -> dict[str, Any]:
    """The finalize ``outcome`` payload for a persisted optimization (PATCH /optimizations/{id}).

    A compact summary of the search — verdict, one-line summary, and pointers to the baseline /
    winner (or best-attempt) **trials** (resolved from the run each variant was scored on via
    ``trial_id_by_run_id``). Trial ids are the single source of truth for "who won": the detail
    bento resolves the compared systems by loading those trials and their runs. ``winner`` is set
    only on ``success``; ``best_attempt`` only when a losing candidate still beat the baseline; on
    ``no_change`` neither is present and the baseline stands. Shared by the SDK runtime and the
    workflow plugin so both write the same shape.

    ``change_descriptor`` — a best-effort ``{summary, rationale}`` of the winning change (OBS-2150) —
    is included only when generated (present on ``success``/``best_attempt``, absent otherwise).
    """

    def _trial_id(variant: OptimizeVariant) -> str | None:
        return trial_id_by_run_id.get(variant.run_id) if variant.run_id else None

    outcome: dict[str, Any] = {
        "verdict": result.verdict,
        "summary": result.summary,
        "baseline_trial_id": _trial_id(result.baseline),
    }
    if result.stop_reason is not None:
        outcome["stop_reason"] = result.stop_reason
    if result.winner is not None:
        outcome["winner_trial_id"] = _trial_id(result.winner)
    elif result.best_attempt is not None:
        outcome["best_attempt_trial_id"] = _trial_id(result.best_attempt)
    if change_descriptor is not None:
        outcome["change_descriptor"] = change_descriptor
    return outcome


def _gate_str(passed: bool, has_gates: bool) -> str | None:
    """Overall gate as an enum, or None when no threshold Goal exists (nothing to gate on)."""
    return ("pass" if passed else "fail") if has_gates else None


def _goal_block(evaluator: Evaluator, statistics: dict[str, Any]) -> dict[str, Any] | None:
    """The evaluator's goal as a UI block, or None when it declares no goal."""
    if objective.effective_goal(evaluator) is None:
        return None
    spec = objective.objective_spec(evaluator, 1.0)
    block: dict[str, Any] = {"direction": spec["direction"]}
    if spec["target"]:
        block["target"] = spec["target"]
    gate = objective.gate(evaluator, statistics)
    if gate is not None:
        block["gate"] = "pass" if gate else "fail"
    return block


def _distribution(stat: Any) -> dict[str, Any]:
    """The distribution fields for one evaluator's statistics (value + spread + count)."""
    if isinstance(stat, NumericStatistics):
        return {
            "type": "numeric",
            "value": round(stat.avg, 4) if stat.avg is not None else None,
            "min": stat.min,
            "max": stat.max,
            "std": round(stat.std, 4) if stat.std is not None else None,
            "count": stat.count,
        }
    if isinstance(stat, CategoricalStatistics):
        return {"type": "categorical", "frequencies": stat.frequencies, "mode": stat.mode, "count": stat.count}
    return {"type": "unsupported", "count": getattr(stat, "count", 0)}


def _gain(stat: Any, baseline_stats: dict[str, Any] | None, name: str) -> dict[str, Any]:
    """Absolute/relative gain of ``stat`` vs the baseline's stat for ``name`` (empty if N/A)."""
    if baseline_stats is None or not isinstance(stat, NumericStatistics):
        return {}
    base = baseline_stats.get(name)
    if not isinstance(base, NumericStatistics):
        return {}
    if stat.avg is None or base.avg is None:
        return {}
    out: dict[str, Any] = {"gain": round(stat.avg - base.avg, 4)}
    if base.avg:
        out["gain_pct"] = round((stat.avg - base.avg) / abs(base.avg), 4)
    return out


def _build_scores(
    statistics: dict[str, Any],
    evaluators: list[Evaluator],
    *,
    baseline_stats: dict[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    """Per-evaluator breakdown: distribution + goal (+ gain vs baseline when given)."""
    ev_by_name = {e.name: e for e in evaluators}
    out: dict[str, dict[str, Any]] = {}
    for name, stat in statistics.items():
        entry = _distribution(stat)
        evaluator = ev_by_name.get(name)
        if evaluator is not None and (goal := _goal_block(evaluator, statistics)) is not None:
            entry["goal"] = goal
        entry.update(_gain(stat, baseline_stats, name))
        out[name] = entry

    # A gated evaluator with no statistics (e.g. every score errored) fails its gate closed in
    # passes_gates but has no entry above — surface it so the blocking metric still shows in the
    # UI and in the best_attempt summary, rather than silently vanishing.
    for evaluator in evaluators:
        if evaluator.name in out:
            continue
        goal = _goal_block(evaluator, statistics)
        if goal is not None and "gate" in goal:
            out[evaluator.name] = {"type": "missing", "goal": goal}

    return out


def build_result(result: OptimizationResult, evaluators: list[Evaluator], fixed: dict[str, Any]) -> OptimizeResult:
    """Map the engine's raw ``OptimizationResult`` into the public, UI-shaped ``OptimizeResult``.

    ``fixed`` are the non-tunable System params, merged back into every candidate's ``system``.
    """
    has_gates = any((g := objective.effective_goal(e)) is not None and g.operator is not None for e in evaluators)

    baseline = OptimizeVariant(
        score=round(result.baseline.score, 4),
        system=result.baseline.params,
        scores=_build_scores(result.baseline.statistics, evaluators),
        gate=_gate_str(result.baseline.passed_goals, has_gates),
        run_url=result.baseline.run_url,
        run_id=result.baseline.run_id,
    )

    # The best candidate found, with its per-evaluator gain vs baseline. It is the winner on a
    # `success`, or the best attempt on a `best_attempt` — the same variant, surfaced differently.
    best = OptimizeVariant(
        score=round(result.optimized.score, 4),
        system=result.optimized.params,
        scores=_build_scores(result.optimized.statistics, evaluators, baseline_stats=result.baseline.statistics),
        gate=_gate_str(result.optimized.passed_goals, has_gates),
        run_url=result.optimized.run_url,
        run_id=result.optimized.run_id,
        gain=round(result.improvement, 4),
        gain_pct=round(result.improvement / abs(result.baseline.score), 4) if result.baseline.score else None,
    )

    beat_baseline = result.optimized.score > result.baseline.score
    if result.improved:
        verdict = "success"
    elif has_gates and beat_baseline:
        # No valid winner, but a candidate outscored the baseline while still failing a gate (even
        # when the baseline itself passes, e.g. a holdout regression): worth surfacing.
        verdict = "best_attempt"
    else:
        # Nothing beat the baseline, whether or not it satisfies its own goals: the baseline stands.
        verdict = "no_change"

    winner = best if verdict == "success" else None
    best_attempt = best if verdict == "best_attempt" else None

    summary = _summary(verdict, baseline, winner, best_attempt)
    if result.stop_reason == OptimizationStopReason.NO_FEEDBACK_FAILURES and verdict != "success":
        summary += (
            " Stopped early: the best candidate failed no record in the reflection minibatches "
            "anymore, though its full validation run still fails, so the remaining failures look "
            "like task or judge noise. Add harder cases to learn from."
        )

    by_gen = {c.gen: c for c in result.candidates}
    trajectory = [
        OptimizeCandidate(
            gen=c.gen,
            from_=c.parent_id,
            score=round(c.aggregate, 4),
            gate=_gate_str(c.passed_goals, has_gates),
            scores=_build_scores(c.statistics, evaluators),
            system=materialize(fixed, c.overrides),
            changed=_changed(c, by_gen),
            reasoning=c.rationale,
            run_url=c.run_url,
        )
        for c in result.candidates
    ]

    return OptimizeResult(
        algorithm=result.algorithm,
        summary=summary,
        verdict=verdict,
        stop_reason=result.stop_reason,
        baseline=baseline,
        winner=winner,
        best_attempt=best_attempt,
        trajectory=trajectory,
    )


def _changed(candidate: Candidate, by_gen: dict[str, Candidate]) -> dict[str, Any]:
    """The tunable slots this candidate changed vs its parent — the 'tentative' edit."""
    parent = by_gen.get(candidate.parent_id) if candidate.parent_id is not None else None
    if parent is None:
        return {}
    return {k: v for k, v in candidate.overrides.items() if parent.overrides.get(k) != v}


def _summary(
    verdict: str, baseline: OptimizeVariant, winner: OptimizeVariant | None, best_attempt: OptimizeVariant | None
) -> str:
    if verdict == "success" and winner is not None:
        pct = f", {winner.gain_pct:+.0%}" if winner.gain_pct is not None else ""
        return f"{baseline.score:.2f} → {winner.score:.2f}  ({winner.gain:+.2f}{pct}, success)"
    if verdict == "best_attempt" and best_attempt is not None:
        # Name the gates still blocking the best attempt (what's left to unblock), not the
        # baseline's — the best candidate may clear a gate the baseline failed, or trip a new one.
        pct = f", {best_attempt.gain_pct:+.0%}" if best_attempt.gain_pct is not None else ""
        return (
            f"No winner — best attempt {baseline.score:.2f} → {best_attempt.score:.2f} "
            f"({best_attempt.gain:+.2f}{pct}) beat the baseline but still fails its goals"
            f"{_blocked_by(best_attempt)}."
        )
    if baseline.gate == "fail":
        return (
            f"No change: the baseline still fails its goals{_blocked_by(baseline)} "
            f"(score {baseline.score:.2f}); no candidate beat it."
        )
    return f"No change — baseline already best (score {baseline.score:.2f}); no candidate beat it."


def _blocked_by(variant: OptimizeVariant) -> str:
    failing = [n for n, s in variant.scores.items() if s.get("goal", {}).get("gate") == "fail"]
    return f" (blocked by: {', '.join(failing)})" if failing else ""
