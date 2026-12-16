"""GEPA — reflective, Pareto-based prompt/harness optimizer.

The algorithm (canonical GEPA; see ``design/prompt-optimization-gepa.md``):

1. Split the data: a fixed **D_pareto** validation set + a **D_feedback** pool (+ an
   optional holdout for the final number). Evaluate the seed on D_pareto → the archive.
2. Until the metric-call budget runs out (or the optional ``iterations`` / ``patience`` stops):
   a. select a parent from the archive by frequency-weighted Pareto sampling,
   b. draw the next epoch-shuffled minibatch from D_feedback and score the parent on it (from
      D_pareto once D_feedback shows no failure left, see ``_ReflectionPool``),
   c. reflect on the parent's failing examples + judge rationales to propose a child,
   d. score the child on the **same** minibatch — reject unless it strictly beats the parent,
   e. score the child on D_pareto — accept into the archive only if non-dominated.
3. Winner = best mean on D_pareto (gate-passers first, PREFER_CHILD tie-break), then score
   the baseline and the winner on the same holdout for an honest, selection-bias-free delta.
   If no candidate satisfies the goals, there is no winner — the baseline is returned unchanged.

Runtime-agnostic: ``search`` drives everything through :class:`OptimizeContext`, and all
randomness flows through ``ctx.rng`` so a run is reproducible in either runtime. Params in
the returned variants are the *evolved overrides*; the runtime merges in the fixed slots.
"""

import warnings
from collections.abc import Sequence
from dataclasses import dataclass, replace

from pydantic.types import JsonValue

from mistralai.evaluations.models import InputRecord
from mistralai.evaluations.optimization import pareto
from mistralai.evaluations.optimization._config import dataclass_config
from mistralai.evaluations.optimization._rng import DeterministicRng
from mistralai.evaluations.optimization.types import (
    Candidate,
    MutationRequest,
    Mutator,
    OptimizationResult,
    OptimizationStopReason,
    OptimizeContext,
    Optimizer,
    OptimizeVariantRaw,
    SplitFunction,
    TrajectoryDisplay,
    TrajectoryView,
    TrialResolution,
)

_EPS = 1e-9
_PARETO_CAP = 50  # auto D_pareto upper bound: each accepted child is scored on all of it
_MIN_AUTO_DATASET = 4  # with a derived pareto_size, enough records for pareto, feedback and holdout
_BUDGET_PER_PARETO_RECORD = 15  # auto budget: the low end of the reference "15-30x len(valset)"
_MIN_BUDGET = 100  # auto budget floor, so a tiny dataset still gets a handful of proposals
_CEILING = 1.0 - _EPS  # aggregate at/above this means every scored objective is maxed
_FEEDBACK_DISPLAY = TrajectoryDisplay(order=0, gate_after=True)
_PARETO_DISPLAY = TrajectoryDisplay(views=(TrajectoryView.SEARCH, TrajectoryView.OUTCOME), order=1)
_HOLDOUT_DISPLAY = TrajectoryDisplay(views=(TrajectoryView.OUTCOME,), order=2)


def _is_perfect(candidate: Candidate, size: int) -> bool:
    """Every one of the ``size`` records maxed every objective, with the goals met. Checks the
    per-record scores too: the aggregate skips errored records, so a failed task call would
    otherwise look perfect."""
    scores = candidate.instance_scores
    return (
        candidate.passed_goals
        and candidate.aggregate >= _CEILING
        and len(scores) == size
        and all(score is not None and score >= _CEILING for score in scores)
    )


def _beats(candidate: Candidate, other: Candidate) -> bool:
    """Gate-aware comparison (mirrors ``SimpleOptimizer``): a gate-passer beats a gate-violator;
    within the same gate status, require a real aggregate improvement. Used for the minibatch
    gate so a child that only wins on score — while failing a hard ``Goal`` — can't get promoted."""
    if candidate.passed_goals != other.passed_goals:
        return candidate.passed_goals
    return candidate.aggregate > other.aggregate + _EPS


@dataclass
class GEPA(Optimizer):
    """Genetic-Pareto reflective optimizer.

    The runtime reads the model and mutator config; GEPA owns its search, splitting, and sampling.
    """

    iterations: int | None = None  # cap on mutation attempts; when set alone, it replaces the auto budget
    pareto_size: int | None = None  # fixed D_pareto validation set; None derives it from the dataset
    minibatch_size: int = 3  # examples drawn from D_feedback each iteration, epoch by epoch
    patience: int | None = None  # stop after this many attempts without a new best on D_pareto
    holdout: float = 0.2  # fraction reserved for the final, unbiased comparison (0 to disable)
    split: str | SplitFunction | None = None  # record key or custom feedback/pareto/holdout splitter
    random_seed: int = 0  # controls split, sampling, parent selection — set for reproducibility
    reflection_model: str = "mistral-small-latest"  # diagnosis (cheap is fine)
    mutation_model: str | None = None  # rewrite; defaults to reflection_model. Stronger = bolder edits.
    mutator: Mutator | None = None  # override the default reflective mutator entirely
    # Search budget in metric calls (one record scored once), holdout excluded. None derives
    # max(15 x |D_pareto|, 100), unless `iterations` is set, which then bounds the search alone.
    max_metric_calls: int | None = None

    def config(self) -> dict[str, JsonValue]:
        """Every field as configured (``None`` for derived ones, e.g. the auto budget); ``split`` and
        ``mutator`` callables as their qualified name."""
        return dataclass_config(self)

    def _planned_task_calls(self, records: int) -> int | None:
        """The seed on D_pareto, the search's budget, then the seed and the winner on the holdout; None with
        a custom ``split``, whose sizes are only known from the records."""
        if self.split is not None:
            return None
        pareto, holdout, _ = self._partition_sizes(records)
        budget = self._budget(pareto)
        if budget is None:
            # Bounded by ``iterations`` alone: a minibatch twice (parent, child), and D_pareto for a better one.
            budget = (self.iterations or 0) * (2 * self.minibatch_size + pareto)
        # Without holdout records, the final comparison scores the seed and the winner on D_pareto.
        return pareto + budget + 2 * (holdout or pareto)

    def validate(self, dataset: Sequence[InputRecord]) -> None:
        """Validate dataset partitions before the runtime creates persistent state."""
        super().validate(dataset)
        # An empty minibatch would never consume the budget, so the search would never stop; the
        # other limits at 0 would end the search before any attempt and report a misleading result.
        limits = {
            "minibatch_size": self.minibatch_size,
            "pareto_size": self.pareto_size,
            "iterations": self.iterations,
            "patience": self.patience,
            "max_metric_calls": self.max_metric_calls,
        }
        for name, value in limits.items():
            if value is not None and value < 1:
                msg = f"{name} must be at least 1, got {value}"
                raise ValueError(msg)
        if self.split is not None:
            return
        if self.pareto_size is None and len(dataset) < _MIN_AUTO_DATASET:
            msg = f"Dataset needs at least {_MIN_AUTO_DATASET} records, got {len(dataset)}"
            raise ValueError(msg)
        pareto_size = 1 if self.pareto_size is None else self.pareto_size
        if len(dataset) < pareto_size + 1:
            msg = (
                f"Dataset needs at least {pareto_size + 1} records "
                f"({pareto_size} Pareto + feedback), got {len(dataset)}"
            )
            raise ValueError(msg)

    def _partition_sizes(self, n: int) -> tuple[int, int, int]:
        """(pareto, holdout, feedback) sizes for ``n`` records.

        An explicit ``pareto_size`` is taken first and the holdout carved from the rest. Otherwise the
        holdout is carved first and D_pareto takes half of the remaining pool (the GEPA guidance for
        small datasets), capped at 50. D_feedback always keeps at least one record.
        """
        if self.pareto_size is not None:
            rest = n - self.pareto_size
            holdout = min(round(rest * self.holdout), rest - 1) if self.holdout > 0 else 0
            return self.pareto_size, holdout, rest - holdout
        holdout = min(round(n * self.holdout), n - 2) if self.holdout > 0 else 0
        pool = n - holdout
        pareto_size = max(1, min(pool // 2, _PARETO_CAP, pool - 1))
        return pareto_size, holdout, pool - pareto_size

    def _budget(self, pareto_size: int) -> int | None:
        """The metric-call budget, or None when an explicit ``iterations`` alone bounds the search."""
        if self.max_metric_calls is not None:
            return self.max_metric_calls
        if self.iterations is not None:
            return None
        return max(_BUDGET_PER_PARETO_RECORD * pareto_size, _MIN_BUDGET)

    def _stop_reason(
        self, *, metric_calls: int, budget: int | None, attempts: int, stale: int
    ) -> OptimizationStopReason | None:
        if budget is not None and metric_calls >= budget:
            return OptimizationStopReason.BUDGET_EXHAUSTED
        if self.iterations is not None and attempts >= self.iterations:
            return OptimizationStopReason.MAX_ITERATIONS
        if self.patience is not None and stale >= self.patience:
            return OptimizationStopReason.PATIENCE_EXHAUSTED
        return None

    def _partitions(self, ctx: OptimizeContext) -> tuple[list[InputRecord], list[InputRecord], list[InputRecord]]:
        """(feedback, pareto, holdout) records; the holdout falls back to D_pareto when empty."""
        sizes = self._partition_sizes(len(ctx.dataset))
        groups = self.split_dataset(
            ctx.dataset,
            ("pareto", "holdout", "feedback"),
            split=self.split,
            proportions=tuple(size / len(ctx.dataset) for size in sizes),
            rng=ctx.rng,
        )
        feedback = list(groups.get("feedback", ()))
        pareto_set = list(groups.get("pareto", ()))
        holdout_set = list(groups.get("holdout", ()))
        if not feedback or not pareto_set:
            msg = "split must return non-empty feedback and pareto partitions"
            raise ValueError(msg)
        if not holdout_set:
            warnings.warn(
                "GEPA has no holdout records: the final baseline-vs-winner comparison reuses D_pareto, "
                "the set the winner was selected on, so the improvement is optimistic",
                stacklevel=2,
            )
            holdout_set = pareto_set
        return feedback, pareto_set, holdout_set

    async def search(self, ctx: OptimizeContext) -> OptimizationResult:
        from mistralai.evaluations.optimization.search_space import seed_values

        feedback, pareto_set, holdout_set = self._partitions(ctx)
        reflection = _ReflectionPool(feedback, pareto_set, self.minibatch_size, ctx.rng)

        # 1. Seed → scored on D_pareto → the initial archive.
        seed_overrides = seed_values(ctx.tunables)
        seed = await ctx.evaluate(
            seed_overrides,
            dataset=pareto_set,
            observation_type="pareto",
            trajectory=_PARETO_DISPLAY,
            gen="0",
            parent_id=None,
        )
        archive = [seed]
        history = [seed]
        trial_resolutions = {seed.gen: TrialResolution.BASELINE}
        budget = self._budget(len(pareto_set))
        metric_calls = len(pareto_set)
        stop_reason: OptimizationStopReason
        attempts = 0
        stale = 0  # attempts since the crowned candidate last improved

        # The baseline and the winner are each scored on the holdout once, for the final,
        # selection-bias-free delta. Outside the search budget: it is the measurement, not the search.
        async def holdout_of(candidate: Candidate) -> Candidate:
            is_seed = candidate.gen == "0"
            return await ctx.evaluate(
                seed.overrides if is_seed else candidate.overrides,
                dataset=holdout_set,
                observation_type="holdout",
                include_details=False,
                trajectory=_HOLDOUT_DISPLAY,
                gen=candidate.gen,
                parent_id=None if is_seed else candidate.parent_id,
                rationale=None if is_seed else candidate.rationale,
            )

        # 2. Search loop. The budget is checked between iterations, so the last one can overshoot it.
        iteration = 0
        while True:
            stop = self._stop_reason(metric_calls=metric_calls, budget=budget, attempts=attempts, stale=stale)
            if stop is not None:
                stop_reason = stop
                break
            iteration += 1

            parent = pareto.select_parent(archive, ctx.rng)
            indices, minibatch = reflection.next()

            # Score the parent on THIS minibatch to get comparable feedback (failures/rationales).
            parent_fb = await ctx.evaluate(
                parent.overrides,
                dataset=minibatch,
                observation_type="feedback",
                record_trial=False,
                gen=f"{parent.gen}@{iteration}",
                parent_id=parent.parent_id,
            )
            metric_calls += len(minibatch)
            # All-perfect minibatch: no failure to reflect on, and no child could strictly beat the
            # parent. Skip to the next minibatch without counting a rejection, as the reference
            # implementation does (`skip_perfect_score`). See `_ReflectionPool` for when the search
            # stops or moves its reflection onto D_pareto.
            if _is_perfect(parent_fb, len(minibatch)):
                stop = reflection.record_perfect(parent.gen, indices, pareto.select_winner(archive))
                if stop is not None:
                    stop_reason = stop
                    break
                continue
            reflection.record_failure(parent.gen)
            attempts += 1
            stale += 1

            # The mutator's gate breakdown/verdict must reflect the parent's *stable* status on
            # D_pareto, not this noisy minibatch — else an accepted parent can be shown as gate-
            # failing (or the reverse), steering the rewrite with the wrong constraint. Swap the
            # verdict only on a copy for the request; ``parent_fb`` itself keeps its minibatch verdict
            # for the minibatch gate below (``_beats``), which must compare child vs parent on the
            # *same* examples. The minibatch's failing examples are kept (that's what reflection is for).
            request_parent = replace(parent_fb, gate_report=parent.gate_report, passed_goals=parent.passed_goals)
            request = MutationRequest(
                parent=request_parent,
                tunables=ctx.tunables,
                objectives=ctx.objectives,
                history=[{"overrides": c.overrides, "score": round(c.aggregate, 4)} for c in history],
                steer=ctx.steer,
            )
            proposal = await ctx.mutate(request)

            # Minibatch gate: the child must beat the parent on the same examples — gate-passers
            # first, then aggregate (a child that only wins on score while violating a hard Goal
            # is rejected). Rejected children aren't added to `history`: they only carry a
            # D_feedback minibatch score, and history must stay on the D_pareto scale so the
            # mutator's "already tried" scores are comparable.
            child_fb = await ctx.evaluate(
                proposal.overrides,
                dataset=minibatch,
                observation_type="feedback",
                trajectory=_FEEDBACK_DISPLAY,
                gen=str(attempts),
                parent_id=parent.gen,
                rationale=proposal.hypothesis,
            )
            metric_calls += len(minibatch)
            if not _beats(child_fb, parent_fb):
                # Rejected at the minibatch gate — never reaches the full-evaluation trajectory.
                trial_resolutions[child_fb.gen] = TrialResolution.REJECTED
                continue

            # Pareto gate: score on the fixed D_pareto set, accept only if non-dominated.
            child = await ctx.evaluate(
                proposal.overrides,
                dataset=pareto_set,
                observation_type="pareto",
                trajectory=_PARETO_DISPLAY,
                gen=str(attempts),
                parent_id=parent.gen,
                rationale=proposal.hypothesis,
            )
            metric_calls += len(pareto_set)
            child.failures = child_fb.failures  # keep the minibatch failures for the narrative
            history.append(child)
            if pareto.dominated_by_any(child, archive):
                trial_resolutions[child.gen] = TrialResolution.REJECTED
                continue
            trial_resolutions[child.gen] = TrialResolution.ACCEPTED
            previous_top = pareto.select_winner(archive)
            archive = pareto.update_frontier(archive, child)
            # Only a strict gain counts as progress: a tied child is crowned by the PREFER_CHILD
            # tie-break but must not reset patience.
            if pareto.select_winner(archive) is child and _beats(child, previous_top):
                stale = 0

        # 3. Winner from the archive, then baseline vs winner on the same holdout.
        winner = pareto.select_winner(archive)
        baseline = await holdout_of(seed)
        optimized = baseline if winner.gen == "0" else await holdout_of(winner)

        # A win requires the crowned candidate to actually satisfy the declared goals, and to
        # either gain feasibility (baseline failed the goals) or beat the baseline's score. If no
        # candidate is feasible there is no winner (`improved=False`) — but the crowned candidate
        # is still returned as `optimized` (the best attempt), with the trajectory in `candidates`.
        won = (
            winner.gen != "0"
            and optimized.passed_goals
            and (not baseline.passed_goals or optimized.aggregate > baseline.aggregate)
        )
        # `optimized` is always the crowned candidate's holdout eval (the baseline when the seed
        # stays crowned), surfaced even when it didn't win so callers can show the best attempt.
        # `improved` alone marks a genuine win.
        result = optimized
        result_params = winner.overrides

        return OptimizationResult(
            baseline=OptimizeVariantRaw(
                params=dict(seed.overrides),
                score=baseline.aggregate,
                run_url=baseline.run_url,
                run_id=baseline.run_id,
                passed_goals=baseline.passed_goals,
                statistics=baseline.statistics,
            ),
            optimized=OptimizeVariantRaw(
                params=dict(result_params),
                score=result.aggregate,
                run_url=result.run_url,
                run_id=result.run_id,
                passed_goals=result.passed_goals,
                statistics=result.statistics,
            ),
            improvement=result.aggregate - baseline.aggregate,
            improved=won,
            candidates=history,
            algorithm=type(self).__name__,
            trial_resolutions=trial_resolutions,
            stop_reason=stop_reason,
        )


class _ReflectionPool:
    """Where the reflection minibatches come from, and when there is nothing left to reflect on.

    Minibatches are drawn from D_feedback. Per parent gen, it tracks the records covered by the
    parent's current run of all-perfect minibatches. Once the crowned candidate's run covers the
    whole pool:
    - if that candidate also maxes D_pareto, there is nothing left to gain: ``SCORE_CEILING``;
    - if D_pareto still shows failures while D_feedback shows none (rare hard cases all drawn into
      D_pareto), reflection moves onto D_pareto, so the search keeps learning from the failures it
      can see. This departs from the GEPA paper and can overfit D_pareto; the holdout comparison
      still decides the final verdict;
    - if D_pareto minibatches show no failure either: ``NO_FEEDBACK_FAILURES``.

    As a safety net, three full epochs of all-perfect minibatches in a row (whatever the parents)
    count as covered too: the crowned candidate may never be drawn as a parent, and skipped
    minibatches consume no attempt, so without a budget the loop could otherwise never end.
    """

    _SAFETY_EPOCHS = 3

    def __init__(
        self, feedback: list[InputRecord], pareto_set: list[InputRecord], size: int, rng: DeterministicRng
    ) -> None:
        self._pareto_set = pareto_set
        self._size = size
        self._rng = rng
        self._records = feedback
        self._sampler = _EpochSampler(len(feedback), size, rng)
        self._on_pareto = False
        self._perfect_covered: dict[str, set[int]] = {}
        self._perfect_in_a_row = 0  # records drawn by consecutive all-perfect minibatches

    def next(self) -> tuple[list[int], list[InputRecord]]:
        indices = self._sampler.next()
        return indices, [self._records[index] for index in indices]

    def record_failure(self, parent_gen: str) -> None:
        self._perfect_covered.pop(parent_gen, None)
        self._perfect_in_a_row = 0

    def record_perfect(self, parent_gen: str, indices: list[int], top: Candidate) -> OptimizationStopReason | None:
        self._perfect_covered.setdefault(parent_gen, set()).update(indices)
        self._perfect_in_a_row += len(indices)
        top_covered = len(self._perfect_covered.get(top.gen, ())) >= len(self._records)
        if not top_covered and self._perfect_in_a_row < self._SAFETY_EPOCHS * len(self._records):
            return None
        if _is_perfect(top, len(self._pareto_set)):
            return OptimizationStopReason.SCORE_CEILING
        if self._on_pareto:
            return OptimizationStopReason.NO_FEEDBACK_FAILURES
        self._on_pareto = True
        self._records = self._pareto_set
        self._sampler = _EpochSampler(len(self._pareto_set), self._size, self._rng)
        self._perfect_covered.clear()
        self._perfect_in_a_row = 0
        return None


class _EpochSampler:
    """Epoch-shuffled minibatch indices, as in the reference GEPA implementation.

    Each epoch shuffles every index once and hands them out in slices, so every record is drawn
    before any repeats. A slice that straddles two epochs is completed from the next shuffle without
    repeating an index it already holds.
    """

    def __init__(self, n: int, size: int, rng: DeterministicRng) -> None:
        self._n = n
        self._size = min(size, n)
        self._rng = rng
        self._queue: list[int] = []

    def next(self) -> list[int]:
        batch: list[int] = []
        while len(batch) < self._size:
            if not self._queue:
                self._queue = self._shuffled(exclude=batch)
            batch.append(self._queue.pop(0))
        return batch

    def _shuffled(self, exclude: list[int]) -> list[int]:
        order = list(range(self._n))
        self._rng.shuffle(order)
        # Indices already in the current slice go last, so the slice never repeats one.
        return [i for i in order if i not in exclude] + [i for i in order if i in exclude]
