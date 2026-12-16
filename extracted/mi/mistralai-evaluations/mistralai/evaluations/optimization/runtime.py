"""SDK runtime for :func:`optimize` — the in-process runner.

Builds an :class:`OptimizeContext` whose ``evaluate`` runs a tracked ``evaluation.run``
(each candidate = one AI Studio run) and whose ``mutate`` is the default reflective LLM
mutator, then hands control to the algorithm's ``search``. The objective + gate come from
the evaluators' ``Goal``s via :mod:`objective` (shared with the workflow runtime).
"""

import asyncio
import contextlib
import os
import uuid
from collections.abc import AsyncIterator, Mapping, Sequence
from typing import TYPE_CHECKING, Any, cast

import structlog
from pydantic.types import JsonValue

from mistralai.evaluations import _internal_metadata as keys
from mistralai.evaluations import _tool_guard
from mistralai.evaluations._code_context import GitCapture, capture_code_context
from mistralai.evaluations._datasets import ResolvedDataset, resolve_dataset
from mistralai.evaluations.agents import AgentSystem, require_context_task
from mistralai.evaluations.api_models import (
    CreateOptimizationRequest,
    DatasetQuery,
    PatchOptimizationRequest,
    PatchOptimizationTrialRequest,
    PatchOptimizationTrialRunRequest,
)
from mistralai.evaluations.callbacks import OptimizationStart, Trial, TrialInfo, _Callbacks, _RunCallbacks
from mistralai.evaluations.models import (
    Dataset,
    EvaluationRun,
    EvaluationRunRecord,
    Evaluator,
    EvaluatorGroup,
    RunEvaluator,
    System,
    TaskFunction,
    check_evaluator_scorers,
    expand_evaluator_groups,
)
from mistralai.evaluations.optimization import objective
from mistralai.evaluations.optimization._config import resolve_config
from mistralai.evaluations.optimization._rng import DeterministicRng
from mistralai.evaluations.optimization._trials import Lineage, TrialRecorder
from mistralai.evaluations.optimization.describe import generate_change_descriptor, generate_metadata
from mistralai.evaluations.optimization.reflection import LLMMutator
from mistralai.evaluations.optimization.result import OptimizeResult, build_result, optimization_outcome
from mistralai.evaluations.optimization.search_space import (
    Scalar,
    Tunable,
    TunableSystem,
    extract,
    materialize,
    seed_values,
)
from mistralai.evaluations.optimization.types import (
    Candidate,
    EvaluationRequest,
    Failure,
    Mutator,
    OptimizeContext,
    TrialResolution,
)
from mistralai.evaluations.redaction import Redaction, mask

if TYPE_CHECKING:
    from mistralai.evaluations.models import Evaluation, Project
    from mistralai.evaluations.optimization.types import Optimizer

logger = structlog.get_logger(__name__)

_DEFAULT_REFLECTION_MODEL = "mistral-small-latest"
# Best-effort LLM metadata (name/description + change descriptor); kept separate from the reflection
# model so it stays small/cheap regardless of the mutator's model choice.
_DEFAULT_METADATA_MODEL = "mistral-small-latest"
_FAILURES_PER_CANDIDATE = 5
# Shared cap on the free-text goal prompt, matching the backend/SDK request schema.
# Enforced at optimize() entry so it also holds on local/unpersisted runs (which never POST a
# CreateOptimizationRequest) and fails before any metadata generation or mutator prompt sees it.
_MAX_STEER_LENGTH = 4000

# Liveness heartbeat while a run is in flight: the server-side reaper cancels a run whose
# beats go silent past its threshold (default 5 min), so this must stay comfortably under it. Override
# with MISTRAL_OPTIMIZE_HEARTBEAT_SECONDS (e.g. to align with a custom server threshold).
_DEFAULT_HEARTBEAT_SECONDS = 30.0
# Retries for the terminal finalize PATCH — a lost finalize is exactly what leaves a row stuck
# `running`, so retry it (the PATCH is idempotent) before giving up.
_FINALIZE_MAX_ATTEMPTS = 3
_FINALIZE_RETRY_BACKOFF_SECONDS = 1.0


def _heartbeat_interval_seconds() -> float:
    raw = os.environ.get("MISTRAL_OPTIMIZE_HEARTBEAT_SECONDS")
    if not raw:
        return _DEFAULT_HEARTBEAT_SECONDS
    try:
        value = float(raw)
    except ValueError:
        return _DEFAULT_HEARTBEAT_SECONDS
    return value if value > 0 else _DEFAULT_HEARTBEAT_SECONDS


@contextlib.asynccontextmanager
async def _heartbeat_pulse(manager: Any, optimization_id: str | None) -> AsyncIterator[None]:
    """Beat the optimization's liveness while the wrapped search runs.

    Implemented as an asyncio task (not an OS thread) on purpose: the SDK's HTTP client is async and
    loop-bound, and the search is I/O-bound (awaited eval/LLM calls), so the loop yields often enough
    for beats to land well within the server's staleness window. Best-effort throughout — a failed
    beat is ignored, and the pulse stops itself if the run is already terminal (e.g. reaped).

    The first beat fires immediately (before the first interval wait): it stamps ``last_heartbeat_at``
    right away, so even a run that dies seconds in is reaped on the short heartbeat window rather than
    mistaken for a client that never beats (which the reaper only reaps after a long grace).
    """
    if optimization_id is None:
        yield
        return

    stop = asyncio.Event()
    interval = _heartbeat_interval_seconds()

    async def _beat() -> None:
        while True:
            try:
                # Re-sending "running" is the heartbeat: the PATCH endpoint refreshes last_heartbeat_at
                # (no dedicated endpoint). The response echoes the current status, so stop beating if
                # the run went terminal server-side (e.g. reaped).
                ack = await manager._endpoints.patch_optimization(
                    optimization_id, PatchOptimizationRequest(status="running")
                )
                if ack.status != "running":
                    return  # already terminal server-side — nothing left to keep alive
            except Exception as e:  # noqa: BLE001 - best-effort liveness, never fail the search
                logger.debug("Heartbeat failed", optimization_id=optimization_id, error=str(e))
            with contextlib.suppress(asyncio.TimeoutError):
                await asyncio.wait_for(stop.wait(), timeout=interval)
            if stop.is_set():
                return

    task = asyncio.create_task(_beat())
    try:
        yield
    finally:
        stop.set()
        task.cancel()
        with contextlib.suppress(BaseException):
            await task


def _record_objective(
    record: EvaluationRunRecord,
    directions: Mapping[str, float],
    weights: Mapping[str, float],
    windows: Mapping[str, tuple[float, float]],
) -> float:
    return objective.combine(objective.averages(record.statistics), directions, weights, windows)


def _instance_scores(
    run: EvaluationRun,
    directions: Mapping[str, float],
    weights: Mapping[str, float],
    windows: Mapping[str, tuple[float, float]],
) -> list[float | None]:
    """Per-record objective aligned with ``run.output_records``. A record that still failed after the
    retry (its task, or any of its scorers) is ``None``: missing data, as ``compare()`` treats errors,
    though ``compare()`` leaves out only the failed scores rather than the whole record."""
    failed = set(run._failed_record_indices())
    return [
        None if index in failed else _record_objective(record, directions, weights, windows)
        for index, record in enumerate(run.output_records)
    ]


def _extract_failures(
    run: EvaluationRun,
    instance_scores: Sequence[float | None],
    limit: int,
) -> list[Failure]:
    """The lowest-scoring non-failed records, with one rationale per evaluator."""
    scored = sorted(
        (
            (score, record)
            for score, record in zip(instance_scores, run.output_records, strict=True)
            if score is not None
        ),
        key=lambda pair: pair[0],
    )
    failures: list[Failure] = []
    for score, record in scored[:limit]:
        generation = record.generations[0] if record.generations else None
        rationales: dict[str, str] = {}
        output: Any = None
        if generation is not None:
            output = generation.output
            for name, scores in generation.scores.items():
                rationale = next((s.rationale for s in scores if s.rationale), None)
                if rationale:
                    rationales[name] = rationale
        failures.append(
            Failure(input_record=dict(record.input_record), output=output, score=score, rationales=rationales)
        )
    return failures


def _validate_dataset_type(dataset: object) -> None:
    """Reject anything that isn't a Studio ``Dataset`` or a sequence of records before iterating it: a
    pydantic model (or a string) is iterable too, and would silently turn into a bogus record list."""
    if isinstance(dataset, Dataset):
        return
    if (
        isinstance(dataset, Sequence)
        and not isinstance(dataset, str | bytes)
        and all(isinstance(record, Mapping) for record in dataset)
    ):
        return
    msg = (
        "optimize(): dataset must be a Dataset(id=...) / Dataset(slug=...) or a sequence of "
        f"record mappings, got {type(dataset).__name__}"
    )
    raise TypeError(msg)


def _candidate_dataset(resolved: ResolvedDataset, records: Sequence[Mapping[str, Any]]) -> ResolvedDataset:
    """The subset of ``resolved`` the algorithm asked to score, kept linked to its Studio dataset.

    Algorithms pass back the payload objects they were given (shuffled or sampled), so each one maps
    to its originating dataset record by identity. A record the algorithm rebuilt (e.g. a key split
    that strips the label) has no identity match and is uploaded without a ``dataset_record_id``.
    """
    record_ids = {id(record.input_record): record.dataset_record_id for record in resolved.records}
    # Fresh records per candidate: run() appends generations to them in place.
    candidate_records = tuple(
        EvaluationRunRecord(input_record=dict(payload), dataset_record_id=record_ids.get(id(payload)))
        for payload in records
    )
    return ResolvedDataset(
        records=candidate_records,
        dataset_id=resolved.dataset_id,
        query=_candidate_query(resolved, candidate_records),
    )


def _candidate_query(resolved: ResolvedDataset, records: Sequence[EvaluationRunRecord]) -> DatasetQuery | None:
    """What part of the dataset a candidate run evaluates, when the search runs on part of it.

    A search on the whole dataset records nothing, as before. On part of it, a candidate over the same
    records keeps the search's query, and a sample of them is recorded by record ID. None when a record
    lost its link to the dataset, since the IDs would then not say what the run evaluated.
    """
    if resolved.query is None:
        return None
    ids = [record.dataset_record_id for record in records]
    if ids == [record.dataset_record_id for record in resolved.records]:
        return resolved.query
    if any(record_id is None for record_id in ids) or len(set(ids)) != len(ids):
        return None
    return DatasetQuery(record_ids=cast(list[str], ids))


def _validate_steer(steer: str | None) -> None:
    """Enforce the shared steer cap at entry — before metadata generation, the search, or (on local
    runs) anything that would feed the oversized text into a mutator prompt."""
    if steer is not None and len(steer) > _MAX_STEER_LENGTH:
        msg = f"optimize(): steer is {len(steer)} characters; the maximum is {_MAX_STEER_LENGTH}."
        raise ValueError(msg)


def _search_space(
    system: TunableSystem | AgentSystem, task: TaskFunction
) -> tuple[TunableSystem | AgentSystem, dict[str, Scalar], dict[str, Tunable]]:
    """The system to search, its fixed values and the ``Tunable`` slots to search over. An agent's search
    space is its ``overrides``: each candidate is the agent with other values, reached by the task as
    ``ctx.agent``. An agent built by a function is built from the seed once, before the search."""
    if not isinstance(system, AgentSystem):
        return system, *_require_tunables(*extract(system.params), where="system.params")
    require_context_task(task)
    fixed, tunables = _require_tunables(*extract(system.overrides), where="system.overrides")
    return system._checked_for_search(materialize(fixed, seed_values(tunables))), fixed, tunables


def _check_side_effects(
    system: TunableSystem | AgentSystem, algo: "Optimizer", records: int, num_generations: int
) -> None:
    """Refuse, before anything is created, to optimize an agent whose tools can't be kept from changing data."""
    if isinstance(system, AgentSystem):
        system._check_side_effects_for_search(_planned_agent_turns(algo, records, num_generations))


def _planned_agent_turns(algo: "Optimizer", records: int, num_generations: int) -> int | None:
    """About how many times ``optimize()`` runs the agent (one turn per candidate, record and generation),
    to tell before it starts; None for an algorithm whose budget this can't read. The built-in algorithms
    never pass ``num_generations`` to ``ctx.evaluate``, so ``optimize()``'s value is theirs on every run."""
    calls = algo._planned_task_calls(records)
    return None if calls is None else calls * num_generations


def _redacted_values(redaction: Redaction | None, records: Sequence[Mapping[str, Any]]) -> set[str]:
    """The redacted values of the dataset, after checking that its records have the redacted fields."""
    if redaction is None:
        return set()
    redaction.check_input_fields(records)
    return {value for record in records for value in redaction.secrets(record)}


def _redacted_output_values(redaction: Redaction | None, run: EvaluationRun) -> set[str]:
    """The redacted values of a candidate's outputs: a later hypothesis may quote what it read in them."""
    if redaction is None:
        return set()
    return {
        value
        for record in run.output_records
        for value in redaction.secrets({}, [generation.output for generation in record.generations])
    }


async def _recorded_hypothesis(
    redaction: Redaction | None, hypothesis: str | None, redacted_values: set[str]
) -> str | None:
    if redaction is None or hypothesis is None:
        return hypothesis
    # Longest first, so a value is masked whole before a shorter one inside it.
    secrets = sorted(redacted_values, key=len, reverse=True)
    (cleaned,) = await redaction.clean([mask(hypothesis, secrets)])
    return cleaned if isinstance(cleaned, str) else None


def _require_tunables(
    fixed: dict[str, Scalar], tunables: dict[str, Tunable], *, where: str
) -> tuple[dict[str, Scalar], dict[str, Tunable]]:
    if not tunables:
        msg = f"optimize() needs at least one Tunable() slot in {where} to search over"
        raise ValueError(msg)
    return fixed, tunables


async def optimize(
    manager: Any,  # _EvaluationManager — Any to avoid an import cycle
    *,
    task: TaskFunction,
    evaluators: Sequence[Evaluator | EvaluatorGroup],
    system: "TunableSystem | AgentSystem",
    dataset: Dataset | Sequence[Mapping[str, Any]],
    algo: "Optimizer",
    project: "Project | None" = None,
    evaluation: "Evaluation | None" = None,
    # Free-text description of the problem to fix ("reduce hallucinations when the context lacks the
    # answer"). Steers the default reflective mutator and is persisted on the optimization; a custom
    # ``mutator`` is free to ignore it.
    steer: str | None = None,
    # Human-friendly metadata. When omitted, best-effort LLM-generated from ``steer`` + the system +
    # objectives before the create-first POST, with a clean fallback.
    name: str | None = None,
    description: str | None = None,
    # Recorded on every candidate's run (visible in AI Studio) but not part of the objective
    # yet — only the per-record ``evaluators`` drive selection/gates.
    run_evaluators: list[RunEvaluator] | None = None,
    num_generations: int = 1,
    tags: list[str] | None = None,
    metadata: Mapping[str, Any] | None = None,
    local: bool = False,
    redaction: Redaction | None = None,
    max_concurrency: int = 10,
    seed: int = 0,
    git: GitCapture | None = None,
    host_info: bool | None = None,
    callbacks: _Callbacks | None = None,
) -> OptimizeResult:
    callbacks = callbacks or _Callbacks(())
    _validate_steer(steer)
    # The code version and machine, captured once for every candidate run (stacklevel 3: the user's
    # client.evaluation.optimize(...) line, for the diff truncation warning). Skipped when nothing is
    # persisted (``local`` or no ``evaluation``): no run would store it.
    code_context = (
        None if local or evaluation is None else capture_code_context(git=git, host_info=host_info, stacklevel=3)
    )
    _validate_dataset_type(dataset)
    # Checked up front, like steer: a config that can't be stored fails before anything is spent.
    config = resolve_config(algo)
    system, fixed, tunables = _search_space(system, task)

    # Each candidate run gets the evaluators as declared (groups included); the objective and gates
    # read one entry per evaluator, with groups expanded.
    scoring_evaluators = list(evaluators)
    check_evaluator_scorers(scoring_evaluators)
    evaluators, _ = expand_evaluator_groups(scoring_evaluators)
    directions = objective.directions(evaluators)
    weight_map = {e.name: e.weight for e in evaluators}
    window_map = objective.windows(evaluators)
    objective_specs = [objective.objective_spec(e, e.weight) for e in evaluators]
    # The objective definition, persisted on the optimization and frozen for its lifetime: the
    # per-metric directions, weights and normalization windows the search runs under.
    objective_spec = {
        "directions": dict(directions),
        "weights": dict(weight_map),
        # Only metrics the user actually scoped — an unspecified window isn't a declared [0,1].
        "windows": {e.name: [e.min_value, e.max_value] for e in evaluators if e.min_value is not None},
    }
    algo_tag = type(algo).__name__.lower()
    # A unique id per optimize() call, tagged on every candidate run so the whole loop can be
    # filtered/linked together in AI Studio.
    group_tag = f"optimization:{uuid.uuid4().hex[:12]}"

    random_seed = getattr(algo, "random_seed", seed)

    # Resolve a Studio dataset once, up front: the algorithm validates, splits and samples the real
    # records, and every candidate run stays linked to the managed dataset like a plain run() does.
    resolved_dataset = await resolve_dataset(manager.client, dataset)
    data = resolved_dataset.payloads
    algo.validate(data)
    # A hypothesis is written from the records the optimizer read: every exact copy of a value kept
    # local is masked in it before it is recorded (the trial, the change descriptor).
    redacted_values = _redacted_values(redaction, data)
    _check_side_effects(system, algo, len(data), num_generations)
    rng = DeterministicRng(random_seed)

    reflection_model = getattr(algo, "reflection_model", _DEFAULT_REFLECTION_MODEL)
    mutation_model = getattr(algo, "mutation_model", None) or reflection_model
    mutate: Mutator = getattr(algo, "mutator", None) or LLMMutator(manager.client, reflection_model, mutation_model)

    # The seed configuration (fixed params + each tunable's seed value) — the "before" the optimizer
    # starts from, used as context for the best-effort name/description generation.
    seed_params = {**fixed, **{name_: slot.seed for name_, slot in tunables.items()}}

    # Create-first persistence: record a `running` optimization up front (unless local / no eval),
    # create a trial per candidate and attach its runs as observations, then finalize below.
    optimization_id, optimization_url = await _create_optimization(
        manager,
        algo=algo,
        system=system,
        project=project,
        evaluation=evaluation,
        tags=tags,
        local=local,
        objective_spec=objective_spec,
        config=config,
        steer=steer,
        name=name,
        description=description,
        seed_params=seed_params,
        objectives=objective_specs,
    )
    # Trial bookkeeping: one trial per generation (created lazily on its first observation), and a
    # run→trial map so the finalized outcome can point at trials rather than raw runs.
    trials_by_key: dict[str, str] = {}
    trial_id_by_run_id: dict[str, str] = {}
    # The winner's lineage, for the change descriptor: each generation's parent, hypothesis and
    # stored diff (first one wins), and the generation each run scored.
    lineage = Lineage()

    trials = TrialRecorder(manager, optimization_id, trials_by_key)
    # Generations already announced to ``on_trial``: a candidate is announced before its first run.
    announced_gens: set[str] = set()
    await callbacks.emit(
        "on_optimization_start",
        OptimizationStart(
            algorithm=type(algo).__name__,
            tunables=tuple(tunables),
            record_count=len(data),
            steer=steer,
            optimization_id=optimization_id,
            optimization_url=optimization_url,
        ),
    )

    async def _evaluate(
        overrides: Mapping[str, Scalar],
        request: EvaluationRequest,
    ) -> Candidate:
        records = request.dataset
        observation_type = request.observation_type
        gen = request.gen
        parent_id = request.parent_id
        rationale = request.rationale
        recorded_rationale = await _recorded_hypothesis(redaction, rationale, redacted_values)
        # The default observation type keeps the candidate name and tags concise.
        if observation_type == "all":
            name = f"{system.name}-gen{gen}"[:100]
            run_tags = [*(tags or []), algo_tag, group_tag, f"gen:{gen}"]
        else:
            name = f"{system.name}-gen{gen}-{observation_type}"[:100]
            run_tags = [*(tags or []), algo_tag, group_tag, f"gen:{gen}", observation_type]
        if parent_id is not None:
            run_tags.append(f"parent:{parent_id}")
        candidate_system: System | AgentSystem
        if isinstance(system, AgentSystem):
            candidate_system = system.with_overrides(materialize(fixed, overrides), name=name)
        else:
            candidate_system = System(name=name, params=materialize(fixed, overrides))
        # An unrecorded diff stays on Candidate.diff: it never reaches the trial nor the descriptor.
        lineage.observe(gen, parent_id, recorded_rationale, request.diff if request.record_trial else None)
        trial_id = (
            await trials.get_or_create(gen, parent_id, recorded_rationale, request.diff)
            if request.record_trial
            else None
        )
        optimization_info: dict[str, Any] = {keys.OPTIMIZATION_ALGORITHM: type(algo).__name__}
        # A GEPA parent minibatch (record_trial=False) re-scores an existing candidate: not a new trial.
        if request.record_trial and gen not in announced_gens:
            announced_gens.add(gen)
            await callbacks.emit("on_trial", _trial_event(request, overrides))
        run_callbacks = _RunCallbacks(
            callbacks,
            trial=TrialInfo(gen=gen, parent_id=parent_id, observation_type=observation_type),
            owns_end=False,
        )
        run: EvaluationRun = await manager.run(
            dataset=_candidate_dataset(resolved_dataset, records),
            task=task,
            evaluators=scoring_evaluators,
            run_evaluators=run_evaluators,
            project=project,
            evaluation=evaluation,
            system=candidate_system,
            # A custom optimizer may ask more generations for one evaluation (e.g. its final test split).
            num_generations=num_generations if request.num_generations is None else request.num_generations,
            local=local,
            redaction=redaction,
            max_concurrency=max_concurrency,
            tags=run_tags,
            metadata=dict(metadata or {}),
            optimization=optimization_info,
            _code_context=code_context.for_candidate(baseline=parent_id is None) if code_context else None,
            optimization_trial_id=trial_id,
            optimization_observation_type=observation_type,
            optimization_metadata={
                "display_views": [str(view) for view in request.trajectory.views],
                "display_gate_after": request.trajectory.gate_after,
                **({"display_order": request.trajectory.order} if request.trajectory.order is not None else {}),
            },
            _run_callbacks=run_callbacks,
        )
        # A candidate is scored on what it can do: its failed records (a transient error, a timed-out
        # turn) run once more before the scores are read. What still fails is shown in its report.
        if run.failed_record_count:
            await manager._retry_failed_records_in_place(
                run,
                max_concurrency=max_concurrency,
                on_record=run_callbacks.on_record(run),
            )
        await run_callbacks.end(run)
        redacted_values.update(_redacted_output_values(redaction, run))
        per_evaluator = objective.averages(run.statistics)
        aggregate = objective.combine(per_evaluator, directions, weight_map, window_map)
        # Record the observation's score on its trial_run link (best-effort): the link is created at
        # run creation, before scoring, so the number is written now that it exists.
        if run.run_id is not None:
            lineage.gen_by_run_id[run.run_id] = gen
        if trial_id is not None and run.run_id is not None:
            trial_id_by_run_id[run.run_id] = trial_id
            await _record_trial_run_score(manager, optimization_id, run.run_id, aggregate)
        scores = _instance_scores(run, directions, weight_map, window_map) if request.include_details else []
        return Candidate(
            overrides=dict(overrides),
            gen=gen,
            parent_id=parent_id,
            instance_scores=scores,
            aggregate=aggregate,
            per_evaluator=per_evaluator,
            statistics=run.statistics,
            passed_goals=objective.passes_gates(evaluators, run.statistics),
            gate_report=objective.gate_report(
                evaluators,
                run.statistics,
                record_count=len(run.output_records),
                failed_record_count=run.failed_record_count,
            ),
            failures=_extract_failures(run, scores, _FAILURES_PER_CANDIDATE) if request.include_details else [],
            rationale=rationale,
            run_id=run.run_id,
            run_url=run.run_url,
        )

    ctx = OptimizeContext(
        tunables=tunables,
        dataset=data,
        rng=rng,
        _evaluate=_evaluate,
        _mutate=mutate,
        objectives=objective_specs,
        steer=steer,
    )
    try:
        result = await _search_and_finalize(
            manager,
            algo,
            ctx,
            evaluators=evaluators,
            fixed=fixed,
            optimization_id=optimization_id,
            optimization_url=optimization_url,
            trials_by_key=trials_by_key,
            trial_id_by_run_id=trial_id_by_run_id,
            steer=steer,
            lineage=lineage,
            trials=trials,
        )
    except BaseException as error:
        await callbacks.emit("on_error", error)
        raise
    await callbacks.emit("on_optimization_end", result)
    return result


def _trial_event(request: EvaluationRequest, overrides: Mapping[str, Scalar]) -> Trial:
    """What ``on_trial`` receives for the candidate ``request`` evaluates first."""
    return Trial(
        gen=request.gen,
        parent_id=request.parent_id,
        hypothesis=request.rationale,
        overrides=dict(overrides),
        diff=request.diff.patch if request.diff is not None else None,
    )


async def _search_and_finalize(
    manager: Any,
    algo: "Optimizer",
    ctx: OptimizeContext,
    *,
    evaluators: list[Evaluator],
    fixed: dict[str, Any],
    optimization_id: str | None,
    optimization_url: str | None,
    trials_by_key: dict[str, str],
    trial_id_by_run_id: dict[str, str],
    steer: str | None,
    lineage: Lineage | None = None,
    trials: TrialRecorder | None = None,
) -> OptimizeResult:
    """Run the algorithm's search, then finalize trials + the optimization (best-effort) and print
    its URL.

    A liveness heartbeat runs for the whole finalize flow (search AND the change-descriptor + terminal
    PATCHes), so the server-side reaper can tell this run apart from an abandoned one and never flips a
    still-finalizing run to ``cancelled`` mid-write. Terminal states are stamped explicitly:
    a genuine error → ``failed``; an interruption (Ctrl-C / kill / cancellation, i.e. ``BaseException``)
    → ``cancelled`` with a reason, so an interrupted run doesn't masquerade as an algorithmic failure
    and doesn't hang in ``running``.
    """
    async with _heartbeat_pulse(manager, optimization_id):
        try:
            with _tool_guard.optimization_tally():
                result = await algo.search(ctx)
            result.algorithm = result.algorithm or type(algo).__name__
            result.baseline.params = materialize(fixed, result.baseline.params)
            result.optimized.params = materialize(fixed, result.optimized.params)
            optimize_result = build_result(result, evaluators, fixed)
            optimize_result.optimization_url = optimization_url
        except Exception:
            # Finalize the optimization failed; the backend fails any still-running trials in the same
            # transaction, so the client never has to (and can't half-fail and orphan a trial).
            if optimization_id is not None:
                await _finalize_optimization(manager, optimization_id, PatchOptimizationRequest(status="failed"))
            if optimization_url:
                logger.info("Optimization failed — view in AI Studio", url=optimization_url)
            raise
        except BaseException:
            # KeyboardInterrupt / SystemExit / CancelledError: the user tore the run down. Finalize as
            # cancelled (best-effort) so it lands in a terminal state, then re-raise. The backend cancels
            # its running trials in the same transaction. Guarded so a secondary error during teardown
            # never masks the original interruption.
            if optimization_id is not None:
                with contextlib.suppress(BaseException):
                    await _finalize_optimization(
                        manager,
                        optimization_id,
                        PatchOptimizationRequest(status="cancelled", outcome={"reason": "client_interrupted"}),
                    )
            raise

        if optimization_id is not None:
            # A short, best-effort descriptor of what changed and why the winner is better — only when
            # there's a winner/best attempt to describe (never on a no_change dead end). Runs inside the
            # heartbeat pulse: this LLM call can be slow, and the run must keep beating until the
            # terminal PATCH lands or the reaper could cancel a successful run mid-finalize.
            change_descriptor = await _build_change_descriptor(manager, optimize_result, steer, lineage)
            if trials is not None and lineage is not None and ctx.final_diff is not None:
                await trials.store_final_diff(_result_gen(optimize_result, lineage), ctx.final_diff)
            # Finalize each trial's lifecycle + accept decision from the trajectory, then the optimization
            # with the trial-referencing outcome.
            await _finalize_trials(
                manager,
                optimization_id,
                trials_by_key,
                result.trial_resolutions,
            )
            await _finalize_optimization(
                manager,
                optimization_id,
                PatchOptimizationRequest(
                    status="completed",
                    outcome=optimization_outcome(
                        optimize_result, trial_id_by_run_id, change_descriptor=change_descriptor
                    ),
                ),
            )
        if optimization_url:
            logger.info("Optimization completed — view results in AI Studio", url=optimization_url)
        return optimize_result


def _result_gen(result: OptimizeResult, lineage: Lineage) -> str | None:
    """The generation of the winner (or best attempt); None on a no_change verdict."""
    best = result.winner or result.best_attempt
    if best is None or best.run_id is None:
        return None
    return lineage.gen_by_run_id.get(best.run_id)


async def _record_trial_run_score(manager: Any, optimization_id: str | None, run_id: str, score: float) -> None:
    """Best-effort PATCH of an observation's aggregate score onto its trial_run link. A failure here
    must not fail the search — the number is a nice-to-have for the breakdown, not part of selection."""
    if optimization_id is None:
        return
    try:
        await manager._endpoints.patch_optimization_trial_run(run_id, PatchOptimizationTrialRunRequest(score=score))
    except Exception as e:
        logger.warning("Failed to record trial run score", run_id=run_id, error=str(e))


async def _finalize_trials(
    manager: Any,
    optimization_id: str,
    trials_by_key: dict[str, str],
    trial_resolutions: dict[str, TrialResolution],
) -> None:
    """Mark each trial completed with the optimizer-provided resolution (best-effort)."""
    for trial_key, trial_id in trials_by_key.items():
        resolution = trial_resolutions.get(trial_key)
        if resolution is None:
            logger.warning("Optimizer did not resolve trial; treating as rejected", trial_key=trial_key)
            resolution = TrialResolution.REJECTED
        try:
            await manager._endpoints.patch_optimization_trial(
                trial_id,
                PatchOptimizationTrialRequest(status="completed", resolution=resolution),
            )
        except Exception as e:
            logger.warning("Failed to finalize trial", trial_id=trial_id, error=str(e))


async def _create_optimization(
    manager: Any,
    *,
    algo: "Optimizer",
    system: "TunableSystem | AgentSystem",
    project: "Project | None",
    evaluation: "Evaluation | None",
    tags: list[str] | None,
    local: bool,
    objective_spec: dict[str, Any],
    config: dict[str, JsonValue] | None,
    steer: str | None,
    name: str | None,
    description: str | None,
    seed_params: dict[str, Any],
    objectives: list[dict[str, Any]],
) -> tuple[str | None, str | None]:
    """Create the create-first ``running`` optimization row; return ``(id, url)``.

    Returns ``(None, None)`` when the run is not persisted (``local`` or no ``evaluation``) or when
    the project slug can't be resolved (evaluation given by slug): the optimization row requires a
    ``project_slug`` and its URL is project-scoped, so we degrade like ``run()``'s ``run_url`` does
    rather than fail the search.

    When ``name``/``description`` aren't supplied, they're best-effort LLM-generated here — after the
    project is resolved (so we only spend the call when the row will actually persist) and before the
    POST. A ``None`` name falls through to the backend's ``Optimization #N`` default.
    """
    if local or evaluation is None:
        return None, None
    resolved_eval_slug, project_slug = await manager._resolve_evaluation_slug(project, evaluation)
    if project_slug is None:
        logger.warning(
            "optimize(): optimization not persisted — identify the evaluation by name (with a "
            "project) to record the optimization in AI Studio"
        )
        return None, None
    if name is None or description is None:
        gen_name, gen_description = await generate_metadata(
            manager.client,
            _DEFAULT_METADATA_MODEL,
            steer=steer,
            system_name=system.name,
            system_params=seed_params,
            objectives=objectives,
        )
        name = name or gen_name
        description = description or gen_description
    opt = await manager._endpoints.create_optimization(
        CreateOptimizationRequest(
            project_slug=project_slug,
            evaluation_slug=resolved_eval_slug,
            name=name,
            description=description,
            algorithm=type(algo).__name__,
            source="sdk",
            tags=list(tags or []),
            objective_spec=objective_spec,
            config=config,
            steer=steer,
        )
    )
    optimization_url = manager._build_optimization_url(
        project_slug,
        opt.id,
        organization_id=opt.organization_id,
        workspace_id=opt.workspace_id,
    )
    if optimization_url:
        logger.info("View this optimization in AI Studio", url=optimization_url)
    return opt.id, optimization_url


async def _build_change_descriptor(
    manager: Any, result: OptimizeResult, steer: str | None, lineage: Lineage | None = None
) -> dict[str, str] | None:
    """Best-effort ``{summary, rationale}`` for the winning change, or ``None``.

    Only when there's a winner (``success``) or a best attempt (``best_attempt``) to describe —
    a ``no_change`` verdict has no change to summarize. Never raises: a failure just drops the
    descriptor from the outcome (see ``generate_change_descriptor``)."""
    best = result.winner or result.best_attempt
    if best is None or result.verdict not in ("success", "best_attempt"):
        return None
    return await generate_change_descriptor(
        manager.client,
        _DEFAULT_METADATA_MODEL,
        steer=steer,
        verdict=result.verdict,
        summary=result.summary,
        baseline_params=result.baseline.system,
        winner_params=best.system,
        code_changes=lineage.code_changes(best.run_id) if lineage is not None else None,
    )


async def _finalize_optimization(manager: Any, optimization_id: str, request: PatchOptimizationRequest) -> None:
    """Best-effort PATCH of the optimization's terminal status/outcome, with retries.

    The search already ran (or failed), so a finalize error should warn, not mask the result or the
    original exception. A lost finalize is the very thing that strands a row in ``running``,
    so the idempotent PATCH is retried a few times before giving up (the reaper is the last resort).
    """
    for attempt in range(1, _FINALIZE_MAX_ATTEMPTS + 1):
        try:
            await manager._endpoints.patch_optimization(optimization_id, request)
            return
        except Exception as e:
            if attempt >= _FINALIZE_MAX_ATTEMPTS:
                logger.warning(
                    "Failed to finalize optimization", optimization_id=optimization_id, error=str(e), attempts=attempt
                )
                return
            await asyncio.sleep(_FINALIZE_RETRY_BACKOFF_SECONDS * attempt)
