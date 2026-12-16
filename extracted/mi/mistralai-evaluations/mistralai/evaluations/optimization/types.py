"""Shared types for the optimizer core.

The core is *runtime-agnostic*: an :class:`Optimizer` (e.g. ``GEPA``) only talks to an
:class:`OptimizeContext`, never to asyncio, Temporal, or the eval backend directly. The
SDK runtime and the workflow runtime both build the context; the algorithm just drives the
search.
"""

import warnings
from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from itertools import accumulate, pairwise
from math import floor, isclose
from typing import Any

from pydantic.types import JsonValue

from mistralai.evaluations.models import InputRecord
from mistralai.evaluations.optimization._rng import DeterministicRng
from mistralai.evaluations.optimization.diff import TrialDiff, prepare_final_diff, prepare_trial_diff
from mistralai.evaluations.optimization.search_space import Scalar, Tunable
from mistralai.evaluations.statistics import EvaluatorStatistics


class TrialResolution(StrEnum):
    BASELINE = "baseline"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class OptimizationStopReason(StrEnum):
    SCORE_CEILING = "score_ceiling"
    PATIENCE_EXHAUSTED = "patience_exhausted"
    MAX_ITERATIONS = "max_iterations"
    BUDGET_EXHAUSTED = "budget_exhausted"
    NO_FEEDBACK_FAILURES = "no_feedback_failures"


class TrajectoryView(StrEnum):
    SEARCH = "search"
    OUTCOME = "outcome"


@dataclass
class Failure:
    """One low-scoring record, with the judge rationales that explain why.

    Optimizers can use this feedback to propose a targeted edit.
    """

    input_record: dict[str, Any]
    output: Any
    score: float
    rationales: dict[str, str]  # evaluator name -> rationale


@dataclass
class Candidate:
    """One evaluated point in the search space."""

    overrides: dict[str, Scalar]  # evolved tunable values only
    gen: str  # generation label, e.g. "0", "3"
    parent_id: str | None
    # Per-record objective (aligned with the evaluated dataset; None when a record failed after retry).
    instance_scores: list[float | None] = field(default_factory=list)
    aggregate: float = 0.0  # run-level objective
    per_evaluator: dict[str, float] = field(default_factory=dict)  # avg per evaluator
    statistics: dict[str, EvaluatorStatistics] = field(default_factory=dict)  # full per-evaluator stats
    passed_goals: bool = True  # satisfies every threshold Goal (gate)
    # Per-evaluator {name, avg, target, actual, passed} — the gate breakdown surfaced to the mutator.
    gate_report: list[dict[str, Any]] = field(default_factory=list)
    failures: list[Failure] = field(default_factory=list)
    # Forward-looking hypothesis the mutator emitted for this candidate ("what this trial tries").
    # None for the seed. Named ``rationale`` in the plumbing, surfaced as the trial's hypothesis.
    rationale: str | None = None
    run_id: str | None = None
    run_url: str | None = None
    # The patch from the parent trial to this one, as passed to ``ctx.evaluate(diff=...)`` after the
    # SDK's cleanup and size cap (see ``MAX_TRIAL_DIFF_BYTES``). None when the optimizer sent none.
    diff: str | None = None


@dataclass
class MutationRequest:
    """Everything the mutator needs to propose a child candidate."""

    parent: Candidate
    tunables: dict[str, Tunable]
    objectives: list[dict[str, Any]] = field(default_factory=list)  # what each metric measures (+ target)
    history: list[dict[str, Any]] = field(default_factory=list)  # prior attempts (overrides + score)
    # Free-text user intent for the whole optimization ("the problem to fix"), steering the default
    # reflective mutator's diagnosis. None when the user didn't state one.
    steer: str | None = None


@dataclass
class MutationResult:
    """A proposed child: the new tunable values plus a forward-looking hypothesis.

    ``hypothesis`` is a prospective, one-line "what this change tries and why" — a bet about the
    child, not a post-mortem of the parent. It is persisted as the child trial's ``hypothesis`` and
    surfaced in AI Studio so the lineage reads as a narrative, not just a diff. The parent diagnosis
    that produced it stays ephemeral (it feeds the mutator, it isn't persisted).
    """

    overrides: dict[str, Scalar]
    hypothesis: str | None = None


# A mutator reads a parent (its failures + rationales) and proposes a child candidate.
type Mutator = Callable[[MutationRequest], Awaitable[MutationResult]]


@dataclass
class OptimizeVariantRaw:
    """A scored System configuration (the engine's baseline / best-candidate holder).

    This is the *engine-internal* result piece. The public, UI-shaped variant is
    :class:`mistralai.evaluations.optimization.result.OptimizeVariant`, built by ``build_result``.
    """

    params: dict[str, Scalar]
    score: float
    run_url: str | None = None
    run_id: str | None = None  # the linked run this variant was scored on (baseline/best), when persisted
    passed_goals: bool = True  # satisfies every threshold Goal on the records it was scored on
    statistics: dict[str, EvaluatorStatistics] = field(default_factory=dict)  # full per-evaluator stats


@dataclass
class OptimizationResult:
    """The engine's raw outcome (what ``Optimizer.search`` returns).

    ``baseline`` and ``optimized`` are scored on the same records chosen by the optimizer.
    ``optimized`` is a genuine winner only when ``improved`` is True; otherwise it is the best
    attempt, returned so callers can still surface it.

    The runtime maps this into the public :class:`~mistralai.evaluations.optimization.result.OptimizeResult`
    (verdict / winner / best_attempt / trajectory) via ``build_result``.
    """

    baseline: OptimizeVariantRaw
    optimized: OptimizeVariantRaw  # the best candidate found (the winner iff `improved`)
    improvement: float  # optimized.score - baseline.score
    improved: bool  # the best candidate is a real, goal-passing improvement over the baseline
    trial_resolutions: dict[str, TrialResolution]  # final resolution of every recorded trial, keyed by generation
    candidates: list[Candidate] = field(default_factory=list)  # search trajectory
    algorithm: str = ""  # the optimizer that produced this (e.g. "GEPA", "SimpleOptimizer")
    stop_reason: OptimizationStopReason | None = None

    def show(self) -> None:
        """Print the winner + the search trajectory to the terminal."""
        from mistralai.evaluations.display import show_optimization_result

        show_optimization_result(self)


@dataclass(frozen=True)
class TrajectoryDisplay:
    """How an observation appears in the optimization trajectory."""

    views: tuple[TrajectoryView, ...] = (TrajectoryView.SEARCH,)  # Trajectory views that show this observation.
    order: int | None = None  # Lower values render first; the highest-ordered outcome supplies the headline score.
    gate_after: bool = False  # Show whether the trial passed this checkpoint and advanced to the next observation.


@dataclass(frozen=True)
class EvaluationRequest:
    """One optimizer-requested evaluation."""

    dataset: Sequence[InputRecord]
    observation_type: str
    include_details: bool
    record_trial: bool
    gen: str
    parent_id: str | None
    rationale: str | None
    trajectory: TrajectoryDisplay = field(default_factory=TrajectoryDisplay)
    diff: TrialDiff | None = None  # the trial's patch from its parent, already checked and capped
    num_generations: int | None = None  # generations per record for this run; None keeps optimize()'s value


_MAX_NUM_GENERATIONS = 100  # same bound as EvaluationRun.num_generations


def _check_num_generations(num_generations: int | None) -> None:
    """Refuse a ``ctx.evaluate(num_generations=...)`` the run would reject, before its trial is created."""
    if num_generations is None:
        return
    if isinstance(num_generations, bool) or not isinstance(num_generations, int):
        msg = f"num_generations must be an int, got {type(num_generations).__name__}"
        raise TypeError(msg)
    if not 1 <= num_generations <= _MAX_NUM_GENERATIONS:
        msg = f"num_generations must be between 1 and {_MAX_NUM_GENERATIONS}, got {num_generations}"
        raise ValueError(msg)


type EvaluateFn = Callable[[Mapping[str, Scalar], EvaluationRequest], Awaitable[Candidate]]
type DatasetSplit = Mapping[str, Sequence[InputRecord]]
type SplitFunction = Callable[[Sequence[InputRecord]], DatasetSplit]


@dataclass
class OptimizeContext:
    """The algorithm's runtime-agnostic window onto evaluation and mutation."""

    tunables: dict[str, Tunable]
    dataset: Sequence[InputRecord]
    rng: DeterministicRng
    _evaluate: EvaluateFn
    _mutate: Mutator
    objectives: list[dict[str, Any]] = field(default_factory=list)
    rollouts: int = 0  # records scored so far (for logging/cost visibility)
    _recorded_observations: set[tuple[str, str]] = field(default_factory=set, init=False, repr=False)
    _observation_displays: dict[str, TrajectoryDisplay] = field(default_factory=dict, init=False, repr=False)
    # The last patch prepared per generation, so the same diff passed again (val, test) warns once.
    _prepared_diffs: dict[str, TrialDiff] = field(default_factory=dict, init=False, repr=False)
    # The baseline-to-result patch from ``set_final_diff``; stored on the result's trial at the end.
    final_diff: TrialDiff | None = field(default=None, init=False, repr=False)
    # Free-text user intent steering the default reflective mutator. The algorithm
    # forwards it onto each MutationRequest; a custom mutator may read or ignore it.
    steer: str | None = None

    async def evaluate(
        self,
        overrides: Mapping[str, Scalar],
        *,
        dataset: Sequence[InputRecord] | None = None,
        observation_type: str = "all",
        include_details: bool = True,
        record_trial: bool = True,
        trajectory: TrajectoryDisplay | None = None,
        gen: str,
        parent_id: str | None,
        rationale: str | None = None,
        diff: str | None = None,
        num_generations: int | None = None,
    ) -> Candidate:
        """Score overrides on an explicit record set, or the full dataset by default.

        ``diff`` is the candidate's code change from its parent (``parent_id``): one unified patch,
        as ``git diff <parent> <candidate>`` prints it. It is stored on the trial when the trial is
        created (its first recorded observation); a later observation of the same ``gen`` does not
        replace it. Over ``MAX_TRIAL_DIFF_BYTES`` the SDK keeps whole files in patch order until the
        cap and warns. A blank patch counts as no diff. ``TypeError`` when it is not a ``str``,
        ``ValueError`` on a NUL byte.

        ``num_generations`` runs the task that many times per record for this evaluation only (e.g. 3
        on the final test split, while the search runs once), from 1 to 100; ``None`` keeps the
        ``num_generations`` given to ``optimize()``. ``TypeError`` when it is not an ``int``,
        ``ValueError`` out of range, both before anything runs.
        """
        _check_num_generations(num_generations)
        prepared = self._prepare_diff(diff, gen, record=record_trial)
        records = self.dataset if dataset is None else dataset
        display = trajectory or TrajectoryDisplay()
        observation = (gen, observation_type)
        if record_trial:
            if observation in self._recorded_observations:
                msg = f"observation_type '{observation_type}' already used for trial '{gen}'"
                raise ValueError(msg)
            existing_display = self._observation_displays.setdefault(observation_type, display)
            if existing_display != display:
                msg = f"trajectory display for observation_type '{observation_type}' must be consistent"
                raise ValueError(msg)
            self._recorded_observations.add(observation)
        candidate = await self._evaluate(
            overrides,
            EvaluationRequest(
                dataset=records,
                observation_type=observation_type,
                include_details=include_details,
                record_trial=record_trial,
                gen=gen,
                parent_id=parent_id,
                rationale=rationale,
                trajectory=display,
                diff=prepared,
                num_generations=num_generations,
            ),
        )
        candidate.diff = prepared.patch if prepared is not None else None
        self.rollouts += len(records)
        return candidate

    def set_final_diff(self, diff: str) -> None:
        """Record the code change from the baseline to the search's result: one unified patch, as
        ``git diff <baseline> <winner>`` prints it.

        Call it once the search knows its winner (or best attempt). The last call wins; nothing is
        sent until the search returns, then the patch is stored on the result's trial and shown as
        the optimized system's code change. Ignored when there is no winner nor best attempt. Same
        checks and size cap as ``evaluate(diff=...)``: ``TypeError`` when it is not a ``str``,
        ``ValueError`` on a NUL byte, whole files dropped over ``MAX_TRIAL_DIFF_BYTES`` with a
        warning. A blank patch means no code change: it clears a previous final diff.
        """
        self.final_diff = prepare_final_diff(diff)

    def _prepare_diff(self, diff: str | None, gen: str, *, record: bool) -> TrialDiff | None:
        # First write wins, as on the trial: a later patch for the same gen is not re-checked nor
        # returned, so ``Candidate.diff`` always matches what was stored. Only a recorded
        # observation stores one: an unrecorded diff is returned on ``Candidate.diff`` and nothing else.
        cached = self._prepared_diffs.get(gen)
        if cached is not None:
            return cached
        prepared = prepare_trial_diff(diff, gen=gen)
        if prepared is not None and record:
            self._prepared_diffs[gen] = prepared
        return prepared

    async def mutate(self, request: MutationRequest) -> MutationResult:
        return await self._mutate(request)


class Optimizer(ABC):
    """A search strategy. ``SimpleOptimizer`` (greedy hill-climb) and ``GEPA`` implement this."""

    def split_dataset(
        self,
        dataset: Sequence[InputRecord],  # records to partition
        groups: Sequence[str] = ("train", "val", "test"),  # output partition names
        *,
        split: str | SplitFunction | None = None,  # record key, custom splitter, or automatic
        proportions: Sequence[float] | None = None,  # random-partition proportions; equal by default
        rng: DeterministicRng | None = None,  # controls deterministic shuffling
    ) -> DatasetSplit:
        """Partition records by key, callback, or proportional deterministic shuffling."""
        names = tuple(groups)
        if not names or len(names) != len(set(names)):
            msg = "groups must contain unique names"
            raise ValueError(msg)

        if callable(split):
            return split(dataset)
        if isinstance(split, str):
            partitions: dict[str, list[InputRecord]] = {name: [] for name in names}
            skipped = 0
            for item in dataset:
                record = dict(item)
                label = record.pop(split, None)
                if not isinstance(label, str) or label not in partitions:
                    skipped += 1
                    continue
                partitions[label].append(record)
            if skipped:
                warnings.warn(
                    f"{type(self).__name__}.split_dataset(key={split!r}) skipped {skipped} record(s) "
                    "with a missing or unrecognized label",
                    stacklevel=2,
                )
        else:
            records = list(dataset)
            (rng or DeterministicRng(0)).shuffle(records)
            split_proportions = tuple(proportions) if proportions is not None else (1 / len(names),) * len(names)
            if (
                len(split_proportions) != len(names)
                or any(proportion < 0 for proportion in split_proportions)
                or not isclose(sum(split_proportions), 1.0)
            ):
                msg = "proportions must be non-negative, match groups, and sum to 1"
                raise ValueError(msg)
            cuts = [floor(len(records) * total + 0.5) for total in accumulate((0.0, *split_proportions))]
            partitions = {name: records[start:end] for name, (start, end) in zip(names, pairwise(cuts), strict=True)}

        return partitions

    def _planned_task_calls(self, records: int) -> int | None:
        """About how many times the search calls the task per generation on ``records`` records (one per
        candidate and record), told before an agent with side effects is optimized; None when unknown."""
        return None

    def config(self) -> dict[str, JsonValue] | None:
        """The settings this optimizer runs with, recorded on the optimization and shown in AI Studio.

        Return JSON values only (a ``dict`` of strings, numbers, booleans, ``None``, lists and dicts),
        at most 1 MB as JSON. A non-dict raises ``TypeError``, other values or a larger one ``ValueError``,
        before the optimization is created.
        The values are stored and displayed as returned: never include credentials (API keys, tokens,
        passwords, secret URLs). ``None`` (the default) records no settings.
        """
        return None

    def validate(self, dataset: Sequence[InputRecord]) -> None:
        if not dataset:
            msg = "optimize() needs a non-empty dataset"
            raise ValueError(msg)

    @abstractmethod
    async def search(self, ctx: OptimizeContext) -> OptimizationResult: ...
