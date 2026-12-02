"""SimpleOptimizer — the plain, legible baseline optimizer (greedy hill-climb).

Start from the seed and, each round, reflect on the current best's failing records,
propose a rewrite, and keep it only if it beats the best on the **same, whole** eval set.
One tracked run per round, all scored on the same records, so the trajectory reads as a
straight "best so far" climb — nothing to reconcile across data splits.

Simpler and easier to follow than :class:`GEPA`, but greedier: it validates on the same
set it optimizes (no held-out check), so it can overfit that set or stall in a local
optimum. Reach for GEPA when robustness matters and you have enough data for a real split.

Runtime-agnostic: ``search`` drives everything through :class:`OptimizeContext` (its
``evaluate`` scores on the whole eval set), so it runs unchanged in-process or in a workflow.
"""

from dataclasses import dataclass

from pydantic.types import JsonValue

from mistralai.evaluations.optimization._config import dataclass_config
from mistralai.evaluations.optimization.types import (
    Candidate,
    MutationRequest,
    Mutator,
    OptimizationResult,
    OptimizationStopReason,
    OptimizeContext,
    Optimizer,
    OptimizeVariantRaw,
    TrialResolution,
)

_EPS = 1e-9
_CEILING = 1.0 - _EPS  # aggregate at/above this means every scored objective is maxed


def _beats(candidate: Candidate, best: Candidate) -> bool:
    """Is ``candidate`` a better winner than ``best``? Gate-passers rank first (a rewrite that
    violates a hard ``Goal`` must never win over one that satisfies it, even with a higher
    score); within the same gate status, require a real aggregate improvement."""
    if candidate.passed_goals != best.passed_goals:
        return candidate.passed_goals
    return candidate.aggregate > best.aggregate + _EPS


@dataclass
class SimpleOptimizer(Optimizer):
    """Greedy reflective hill-climb — the simple, easy-to-follow optimizer.

    Each round scores one candidate on the whole eval set and keeps it only if it strictly
    beats the current best, giving a clean, monotone trajectory. See the module docstring
    for the trade-off versus :class:`GEPA`.
    """

    iterations: int = 5  # number of rewrites to try (the search budget)
    patience: int = 3  # stop after this many consecutive non-improvements
    reflection_model: str = "mistral-small-latest"  # diagnosis (cheap is fine)
    mutation_model: str | None = None  # rewrite; defaults to reflection_model. Stronger = bolder edits.
    mutator: Mutator | None = None  # override the default reflective mutator entirely

    def config(self) -> dict[str, JsonValue]:
        """Every field as configured; a ``mutator`` callable as its qualified name."""
        return dataclass_config(self)

    def _planned_task_calls(self, records: int) -> int:
        """The seed and each iteration's candidate, each on every record."""
        return (self.iterations + 1) * records

    async def search(self, ctx: OptimizeContext) -> OptimizationResult:
        from mistralai.evaluations.optimization.search_space import seed_values

        # Seed, scored on the whole eval set, is the first "best".
        seed = await ctx.evaluate(seed_values(ctx.tunables), gen="0", parent_id=None)
        best = seed
        history = [seed]
        trial_resolutions = {seed.gen: TrialResolution.BASELINE}
        stale = 0
        stop_reason = OptimizationStopReason.MAX_ITERATIONS

        for iteration in range(1, self.iterations + 1):
            if stale >= self.patience:
                stop_reason = OptimizationStopReason.PATIENCE_EXHAUSTED
                break
            # Ceiling reached: the best already maxes out every scored objective (aggregate at its
            # normalized max), so no rewrite can beat it — stop instead of burning the remaining
            # budget. Requires the constraints to pass too: a maxed objective with a still-failing
            # pure constraint isn't a real win, so keep trying to satisfy it.
            if best.aggregate >= _CEILING and best.passed_goals:
                stop_reason = OptimizationStopReason.SCORE_CEILING
                break

            request = MutationRequest(
                parent=best,
                tunables=ctx.tunables,
                objectives=ctx.objectives,
                history=[{"overrides": c.overrides, "score": round(c.aggregate, 4)} for c in history],
                steer=ctx.steer,
            )
            proposal = await ctx.mutate(request)
            child = await ctx.evaluate(
                proposal.overrides, gen=str(iteration), parent_id=best.gen, rationale=proposal.hypothesis
            )
            history.append(child)

            # Greedy accept: keep the child only if it beats the current best (gate-passers
            # first, then aggregate) — a gate-violating rewrite can't win on score alone.
            if _beats(child, best):
                trial_resolutions[child.gen] = TrialResolution.ACCEPTED
                best = child
                stale = 0
            else:
                trial_resolutions[child.gen] = TrialResolution.REJECTED
                stale += 1

        # A win requires the best candidate to actually satisfy the declared goals, and to either
        # gain feasibility (the seed failed the goals) or beat the seed's score. If nothing feasible
        # was found there is no winner (`improved=False`) — but the best candidate is still returned
        # as `optimized` (the best attempt), with the trajectory in `candidates`.
        won = best.gen != "0" and best.passed_goals and (not seed.passed_goals or best.aggregate > seed.aggregate)
        # `optimized` is always the best candidate found (the seed when nothing beat it), surfaced
        # even without a win so callers can show the best attempt; `improved` marks a genuine win.
        result = best

        return OptimizationResult(
            baseline=OptimizeVariantRaw(
                params=dict(seed.overrides),
                score=seed.aggregate,
                run_url=seed.run_url,
                run_id=seed.run_id,
                passed_goals=seed.passed_goals,
                statistics=seed.statistics,
            ),
            optimized=OptimizeVariantRaw(
                params=dict(result.overrides),
                score=result.aggregate,
                run_url=result.run_url,
                run_id=result.run_id,
                passed_goals=result.passed_goals,
                statistics=result.statistics,
            ),
            improvement=result.aggregate - seed.aggregate,
            improved=won,
            trial_resolutions=trial_resolutions,
            candidates=history,
            algorithm=type(self).__name__,
            stop_reason=stop_reason,
        )
