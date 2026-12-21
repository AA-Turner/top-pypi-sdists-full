import asyncio
import collections
import contextlib
import inspect
from collections.abc import Awaitable, Callable, Collection, Coroutine, Iterable, Mapping, Sequence
from typing import Any

import structlog
from pydantic.types import JsonValue

from mistralai.evaluations import _tool_guard
from mistralai.evaluations._progress import RunProgressTracker
from mistralai.evaluations._score_value import score_value_error
from mistralai.evaluations.models import (
    EvaluationRun,
    EvaluationRunRecord,
    Evaluator,
    EvaluatorGroup,
    Generation,
    InputRecord,
    RecordMetadataContext,
    RecordMetadataFunction,
    RunEvaluatorContext,
    RunEvaluatorRecord,
    RunMetadataContext,
    RunMetadataFunction,
    Score,
    ScorerContext,
    TaskContext,
    _failed_evaluators,
    _generation_failed,
    _Score,
)
from mistralai.evaluations.statistics import EvaluatorStatistics, compute_statistics
from mistralai.evaluations.utils import get_serializable_value_preview, maybe_await


def _uses_context_style(fn: Callable, context_type: type) -> bool:
    try:
        positional_kinds = {inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD}
        positional = [p for p in inspect.signature(fn).parameters.values() if p.kind in positional_kinds]
        if len(positional) != 1:
            return False
        hint = positional[0].annotation
        if hint is context_type:
            return True
        if isinstance(hint, str) and hint == context_type.__name__:
            return True
    except (ValueError, TypeError):
        pass
    return False


def _task_accepts_system(task: Callable) -> bool:
    try:
        positional_kinds = {inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD}
        positional_count = sum(1 for p in inspect.signature(task).parameters.values() if p.kind in positional_kinds)
        return positional_count >= 2
    except (ValueError, TypeError):
        return False


def _check_system(run: EvaluationRun) -> bool:
    if _uses_context_style(run.task, TaskContext):
        return True
    pass_system = _task_accepts_system(run.task)
    if pass_system and run.system is None:
        logger.warning("Task accepts a system argument but no system was provided to the run")
    return pass_system


async def _call_task(run: EvaluationRun, input_record: InputRecord, *, pass_system: bool, generation_index: int) -> Any:
    if _uses_context_style(run.task, TaskContext):
        kwargs: dict[str, Any] = {
            "input_record": dict(input_record),
            "metadata": dict(run.metadata),
            "generation_index": generation_index,
        }
        if run.system is not None:
            kwargs["system"] = run.system
        if run.agent is not None:
            kwargs["agent"] = run.agent
        ctx = TaskContext(**kwargs)
        return await maybe_await(run.task(ctx))
    if pass_system:
        return await maybe_await(run.task(input_record, run.system))
    return await maybe_await(run.task(input_record))


type OnRecordComplete = Callable[[int, EvaluationRunRecord], Awaitable[None]]

logger = structlog.get_logger(__name__)

DEFAULT_MAX_CONCURRENCY = 10
_MAX_ERROR_LENGTH = 1500


def _format_error(e: Exception) -> str:
    msg = f"{type(e).__name__}: {e}"
    if len(msg) > _MAX_ERROR_LENGTH:
        return msg[:_MAX_ERROR_LENGTH]
    return msg


_AUTH_STATUS_CODES = frozenset({401, 403})
# How far down a task's exception chain (``raise ... from``) to look for the HTTP error.
_MAX_CAUSE_DEPTH = 5


def _status_code_of(error: BaseException) -> int | None:
    """The HTTP status of a Mistral SDK error (``status_code``) or an httpx/httpx2 status error (``response``)."""
    status = getattr(error, "status_code", None)
    if isinstance(status, int):
        return status
    status = getattr(getattr(error, "response", None), "status_code", None)
    if isinstance(status, int):
        return status
    return None


def _is_auth_failure(error: BaseException) -> bool:
    """Whether an API refused the request's credentials (HTTP 401 or 403), here or under a wrapping error."""
    current: BaseException | None = error
    for _ in range(_MAX_CAUSE_DEPTH):
        if current is None:
            return False
        if _status_code_of(current) in _AUTH_STATUS_CODES:
            return True
        current = current.__cause__ or current.__context__
    return False


class EvaluationRunAuthError(Exception):
    """A local run where every generation failed because an API refused its credentials (HTTP 401 or
    403): the run measured nothing, so it raises instead of returning a run of failed records.

    ``run`` is the completed run, to read each record's error.
    """

    def __init__(self, run: EvaluationRun, error: str) -> None:
        self.run = run
        generations = sum(len(record.generations) for record in run.output_records)
        super().__init__(
            f"All {generations} generations failed because an API refused the credentials: {error}. "
            f"Check the API key the task uses. In a sandbox whose MISTRAL_API_KEY only works through a proxy, "
            f"send the task's Mistral API requests through MISTRAL_API_HTTP_PROXY: "
            f"mistralai.evaluations.Mistral() does when the variable is set."
        )


def raise_if_every_generation_failed_auth(run: EvaluationRun) -> None:
    """Raise ``EvaluationRunAuthError`` when every generation of ``run`` failed on refused credentials."""
    generations = sum(len(record.generations) for record in run.output_records)
    if generations == 0 or run._auth_failed_generations < generations or run._auth_failure is None:
        return
    raise EvaluationRunAuthError(run, run._auth_failure)


def _to_internal_score(result: JsonValue | Score) -> _Score:
    if isinstance(result, Score):
        return _Score.model_validate(result, from_attributes=True)
    return _Score(value=result)


def _value_error(result: Any) -> str | None:
    """The error of a scorer result whose top-level numeric value is out of bounds (see ``score_value_error``)."""
    value = result.value if isinstance(result, Score) else result
    return score_value_error(value)


def _record_metrics_error(evaluator_name: str, result: Any) -> str | None:
    """The error of a per-record score that carries metrics, which only run evaluator scores support."""
    if not isinstance(result, Score) or not result.metrics:
        return None
    return (
        f"evaluator '{evaluator_name}' returned metrics: metrics are only supported on RunEvaluator "
        "scores (return them from a run evaluator, or put them in metadata)"
    )


def _successful_scores(scores: list[_Score]) -> list[_Score]:
    return [s for s in scores if s.status == "success" and s.value is not None]


def _compute_from_scores(
    scores: list[_Score],
    evaluator: Evaluator,
    generations: Sequence[Generation],
    expected_generations: int,
    record_keys: list[str] | None = None,
    generation_keys: list[str] | None = None,
) -> EvaluatorStatistics:
    """The evaluator's statistics over its successful ``scores``, with the coverage counters of
    ``generations`` out of ``expected_generations``."""
    # Pass the per-score metadata alongside the values so classification statistics can read their
    # expected labels; numeric statistics ignore it. record_keys carries each score's record id,
    # which the pass statistics (pass@k / pass^k) group by, and generation_keys the generation each
    # score belongs to (a pass statistic counts generations, not scores).
    values = [s.value for s in scores]
    metadata = [s.metadata for s in scores]
    stats = compute_statistics(
        values,
        evaluator.statistics,
        metadata_values=metadata,
        record_keys=record_keys,
        generation_keys=generation_keys,
    )
    return stats.model_copy(update=_coverage_counters(evaluator, generations, expected_generations))


def _coverage_counters(
    evaluator: Evaluator, generations: Sequence[Generation], expected_generations: int
) -> dict[str, int]:
    """Coverage counters, in scores: a failed generation loses its ``num_scores`` scores, a failed
    scorer one score. A generation that was never produced counts as expected only."""
    failed_generations = sum(1 for generation in generations if generation.status == "error")
    scorer_errors = sum(
        1
        for generation in generations
        if generation.status != "error"  # a failed generation's scores are counted as task errors
        for score in generation.scores.get(evaluator.name, [])
        if score.status == "error"
    )
    return {
        "expected_count": expected_generations * evaluator.num_scores,
        "task_error_count": failed_generations * evaluator.num_scores,
        "scorer_error_count": scorer_errors,
    }


def _update_generation_statistics(generation: Generation, evaluator: Evaluator) -> None:
    generation_scores = _successful_scores(generation.scores.get(evaluator.name, []))
    # Every score of a generation belongs to the same record: one group for the pass statistics.
    record_keys = ["generation"] * len(generation_scores)
    generation_keys = ["generation"] * len(generation_scores)
    generation.statistics[evaluator.name] = _compute_from_scores(
        generation_scores, evaluator, [generation], 1, record_keys, generation_keys
    )


def _update_record_statistics(
    run_record: EvaluationRunRecord, evaluator: Evaluator, *, num_generations: int | None = None
) -> None:
    record_scores: list[_Score] = []
    generation_keys: list[str] = []
    for generation_index, g in enumerate(run_record.generations):
        for s in g.scores.get(evaluator.name, []):
            if s.status == "success" and s.value is not None:
                record_scores.append(s)
                generation_keys.append(str(generation_index))
    expected_generations = num_generations if num_generations is not None else len(run_record.generations)
    # All generations of a record share one record key: one group for the pass statistics.
    record_keys = ["record"] * len(record_scores)
    run_record.statistics[evaluator.name] = _compute_from_scores(
        record_scores, evaluator, run_record.generations, expected_generations, record_keys, generation_keys
    )


def _update_run_statistics(run: EvaluationRun, evaluator: Evaluator) -> None:
    if not run.output_records:
        return  # no record, nothing expected: no statistics
    run_scores: list[_Score] = []
    record_keys: list[str] = []
    generation_keys: list[str] = []
    for record_index, record in enumerate(run.output_records):
        for generation_index, g in enumerate(record.generations):
            for s in g.scores.get(evaluator.name, []):
                if s.status == "success" and s.value is not None:
                    run_scores.append(s)
                    record_keys.append(str(record_index))
                    generation_keys.append(str(generation_index))
    generations = [g for record in run.output_records for g in record.generations]
    run.statistics[evaluator.name] = _compute_from_scores(
        run_scores,
        evaluator,
        generations,
        len(run.output_records) * run.num_generations,
        record_keys,
        generation_keys,
    )


def refresh_run_statistics(run: EvaluationRun) -> None:
    """Recompute ``run.statistics`` from its records, after some of them were replaced."""
    for evaluator in run.evaluators:
        _update_run_statistics(run, evaluator)


def _get_progress(run: EvaluationRun) -> str:  # returns % of work completed
    total_generations = len(run.dataset) * run.num_generations
    scores_per_generation = sum(evaluator.num_scores for evaluator in run.evaluators)
    total_work = total_generations + total_generations * scores_per_generation
    if total_work == 0:
        return "0%"

    nb_generations_done = sum(len(record.generations) for record in run.output_records)
    nb_failed_generations = sum(
        1 for record in run.output_records for generation in record.generations if generation.status == "error"
    )
    nb_scores_done = sum(
        len(scores)
        for record in run.output_records
        for generation in record.generations
        for scores in generation.scores.values()
    )
    # Failed generations skip scoring, so count their phantom scores as done
    work_done = nb_generations_done + nb_scores_done + nb_failed_generations * scores_per_generation
    return str(int((work_done / total_work) * 100)) + "%"


async def _execute_run_evaluators(run: EvaluationRun) -> None:
    if not run.run_evaluators:
        return

    context = RunEvaluatorContext(
        records=[
            RunEvaluatorRecord(input=inp, output=out) for inp, out in zip(run.dataset, run.output_records, strict=True)
        ],
        statistics=run.statistics,
        metadata=run.metadata,
        system=run.system,
    )
    for run_evaluator in run.run_evaluators:
        try:
            result = await maybe_await(run_evaluator.scorer(context))
            value_error = _value_error(result)
            if value_error is not None:
                raise ValueError(value_error)
            run.run_scores[run_evaluator.name] = _to_internal_score(result)
        except Exception as e:
            error_msg = _format_error(e)
            run.run_scores[run_evaluator.name] = _Score(value=None, status="error", error=error_msg)
            logger.warning(
                "Run evaluator failed",
                evaluator=run_evaluator.name,
                error=error_msg,
            )


async def execute_run_evaluators_in_place(run: EvaluationRun) -> None:
    await _execute_run_evaluators(run)


def build_run_metadata_context(run: EvaluationRun) -> RunMetadataContext:
    return RunMetadataContext(
        records=[
            RunEvaluatorRecord(input=inp, output=out) for inp, out in zip(run.dataset, run.output_records, strict=True)
        ],
        statistics=run.statistics,
        run_scores=run.run_scores,
        metadata=run.metadata,
        system=run.system,
    )


async def resolve_run_metadata(run: EvaluationRun, metadata_fn: RunMetadataFunction) -> dict[str, JsonValue]:
    """Run a run-level metadata callback and merge its result into ``run.metadata``.

    Returns the (possibly updated) run metadata. Failures are swallowed with a warning so
    a broken callback never fails an otherwise-successful run.
    """
    try:
        result = await maybe_await(metadata_fn(build_run_metadata_context(run)))
    except Exception as e:
        logger.warning("Run metadata callback failed", error=_format_error(e))
        return run.metadata
    if result:
        run.metadata = {**run.metadata, **result}
    return run.metadata


async def _apply_record_metadata(
    run: EvaluationRun,
    run_record: EvaluationRunRecord,
    input_record: InputRecord,
    record_metadata: RecordMetadataFunction,
) -> None:
    try:
        kwargs: dict[str, Any] = {
            "input_record": dict(input_record),
            "record": run_record,
            "metadata": dict(run.metadata),
        }
        if run.system is not None:
            kwargs["system"] = run.system
        result = await maybe_await(record_metadata(RecordMetadataContext(**kwargs)))
    except Exception as e:
        logger.warning("Record metadata callback failed", error=_format_error(e))
        return
    if result:
        run_record.metadata = {**run_record.metadata, **result}


async def _generate(run: EvaluationRun, input_record: InputRecord, index: int, *, pass_system: bool) -> Generation:
    """Produce one generation (task output) of a record, without scoring it."""
    # What the agent's mocked tools read, and the tool calls the guard counted (``_tool_guard``).
    output: Any = None
    error: Exception | None = None
    with _tool_guard.task_call(input_record) as call:
        try:
            output = await _call_task(run, input_record, pass_system=pass_system, generation_index=index)
        except Exception as e:
            error = e
    metadata = call.metadata()
    if error is not None:
        error_msg = _format_error(error)
        if _is_auth_failure(error):
            run._auth_failed_generations += 1
            run._auth_failure = error_msg
        logger.warning(
            f"Generation failed ({index + 1}/{run.num_generations})",
            run_progress=_get_progress(run),
            error=error_msg,
        )
        return Generation(output=None, status="error", error=error_msg, metadata=metadata)

    logger.debug(
        f"Generated output ({index + 1}/{run.num_generations})",
        run_progress=_get_progress(run),
        output=get_serializable_value_preview(output),
    )
    return Generation(output=output, metadata=metadata)


def _generation_index(run_record: EvaluationRunRecord, generation: Generation) -> int:
    # By identity: two generations with the same output compare equal.
    return next(i for i, candidate in enumerate(run_record.generations) if candidate is generation)


def _scorer_context(
    run: EvaluationRun, run_record: EvaluationRunRecord, generation: Generation, generation_index: int | None
) -> ScorerContext:
    if generation_index is None:
        generation_index = _generation_index(run_record, generation)
    scorer_kwargs: dict[str, Any] = {
        "input_record": dict(run_record.input_record),
        "output": generation.output,
        "metadata": dict(run.metadata),
        "record_metadata": dict(run_record.metadata),
        "generation_metadata": dict(generation.metadata),
        "generation_index": generation_index,
    }
    if run.system is not None:
        scorer_kwargs["system"] = run.system
    return ScorerContext(**scorer_kwargs)


async def _call_scorer(
    scorer: Callable[..., Any],
    run: EvaluationRun,
    run_record: EvaluationRunRecord,
    generation: Generation,
    generation_index: int | None,
) -> Any:
    if _uses_context_style(scorer, ScorerContext):
        return await maybe_await(scorer(_scorer_context(run, run_record, generation, generation_index)))
    return await maybe_await(scorer(run_record.input_record, generation.output))


async def _score_evaluator(
    run: EvaluationRun,
    run_record: EvaluationRunRecord,
    generation: Generation,
    evaluator: Evaluator,
    generation_index: int | None,
) -> None:
    generation.scores[evaluator.name] = []
    if evaluator.scorer is None:
        # Only reachable for a group evaluator whose group is missing from ``run.evaluator_groups``.
        msg = f"evaluator '{evaluator.name}' has no scorer"
        generation.scores[evaluator.name].append(_Score(value=None, status="error", error=msg))
        return
    for k in range(evaluator.num_scores):
        try:
            result = await _call_scorer(evaluator.scorer, run, run_record, generation, generation_index)
            score_error = _record_metrics_error(evaluator.name, result) or _value_error(result)
            if score_error is not None:
                raise ValueError(score_error)
        except Exception as e:
            error_msg = _format_error(e)
            generation.scores[evaluator.name].append(_Score(value=None, status="error", error=error_msg))
            logger.warning(
                f"Scoring failed ({k + 1}/{evaluator.num_scores})",
                run_progress=_get_progress(run),
                evaluator=evaluator.name,
                error=error_msg,
            )
            continue

        score = _to_internal_score(result)
        generation.scores[evaluator.name].append(score)
        logger.debug(
            f"Scored output ({k + 1}/{evaluator.num_scores})",
            run_progress=_get_progress(run),
            evaluator=evaluator.name,
            value=get_serializable_value_preview(score.value),
        )


def _group_scores(group: EvaluatorGroup, result: Any, warned_keys: set[tuple[str, str]]) -> dict[str, _Score]:
    """Split one group scorer result into a score per evaluator of the group."""
    names = [evaluator.name for evaluator in group.evaluators]
    if not isinstance(result, Mapping):
        msg = (
            f"scorer of evaluator group '{group.name}' must return a dict of scores keyed by evaluator name, "
            f"got {type(result).__name__}"
        )
        return {name: _Score(value=None, status="error", error=msg) for name in names}
    for key in result:
        if key in names or (group.name, key) in warned_keys:
            continue
        warned_keys.add((group.name, key))
        logger.warning(
            "Evaluator group scorer returned a score for an unknown evaluator; it is ignored",
            evaluator_group=group.name,
            key=key,
            expected=names,
        )
    scores: dict[str, _Score] = {}
    for name in names:
        if name not in result:
            msg = f"scorer of evaluator group '{group.name}' did not return a score for '{name}'"
            scores[name] = _Score(value=None, status="error", error=msg)
            continue
        score_error = _record_metrics_error(name, result[name]) or _value_error(result[name])
        if score_error is not None:
            scores[name] = _Score(value=None, status="error", error=score_error)
            continue
        scores[name] = _to_internal_score(result[name])
    return scores


async def _score_group(
    run: EvaluationRun,
    run_record: EvaluationRunRecord,
    generation: Generation,
    group: EvaluatorGroup,
    warned_keys: set[tuple[str, str]],
    generation_index: int | None,
) -> None:
    for evaluator in group.evaluators:
        generation.scores[evaluator.name] = []
    for k in range(group.num_scores):
        try:
            result = await _call_scorer(group.scorer, run, run_record, generation, generation_index)
        except Exception as e:
            error_msg = _format_error(e)
            for evaluator in group.evaluators:
                generation.scores[evaluator.name].append(_Score(value=None, status="error", error=error_msg))
            logger.warning(
                f"Scoring failed ({k + 1}/{group.num_scores})",
                run_progress=_get_progress(run),
                evaluator_group=group.name,
                error=error_msg,
            )
            continue
        for name, score in _group_scores(group, result, warned_keys).items():
            generation.scores[name].append(score)
        logger.debug(
            f"Scored output ({k + 1}/{group.num_scores})",
            run_progress=_get_progress(run),
            evaluator_group=group.name,
        )


async def _score_generation(
    run: EvaluationRun,
    run_record: EvaluationRunRecord,
    generation: Generation,
    generation_index: int | None = None,
    evaluator_names: Collection[str] | None = None,
) -> None:
    """Score a single existing generation with the run's generation evaluators, in place.

    Replaces the score list of every scored evaluator on the generation so re-scoring a hydrated
    generation produces a clean set (used by both ``run`` and ``rescore``). An ``EvaluatorGroup``'s
    scorer runs once per score for all of its evaluators, when the first of them comes up.
    ``generation_index`` is the generation's index in its record; by default, its position in
    ``run_record.generations`` (only complete once every generation of the record is produced).
    ``evaluator_names`` limits the scoring to those evaluators; a group is scored whole when one of its
    evaluators is named, since its scorer returns the scores of all of them.
    """
    group_by_evaluator = {member.name: group for group in run.evaluator_groups for member in group.evaluators}
    scored_groups: set[str] = set()
    for evaluator in run.evaluators:
        group = group_by_evaluator.get(evaluator.name)
        members = [evaluator.name] if group is None else [member.name for member in group.evaluators]
        if evaluator_names is not None and not any(name in evaluator_names for name in members):
            continue
        if group is None:
            await _score_evaluator(run, run_record, generation, evaluator, generation_index)
        elif group.name not in scored_groups:
            scored_groups.add(group.name)
            await _score_group(run, run_record, generation, group, run._warned_group_keys, generation_index)

        # Statistics are recomputed after each generation rather than once per record and once per
        # run. This enables real-time observation of partial results. Overhead is acceptable as
        # classify_and_compute operates on small datasets.
        _update_generation_statistics(generation, evaluator)
        _update_record_statistics(run_record, evaluator, num_generations=run.num_generations)
        _update_run_statistics(run, evaluator)


def _finalize_record_statistics(run: EvaluationRun, run_record: EvaluationRunRecord) -> None:
    """Recompute a record's statistics once all its generations are produced and scored.

    Failed generations are not scored, but their lost scores still count against coverage. The
    intermediate updates of concurrent generations may have seen only part of the record.
    """
    for evaluator in run.evaluators:
        for generation in run_record.generations:
            if generation.status == "error":
                _update_generation_statistics(generation, evaluator)
        _update_record_statistics(run_record, evaluator, num_generations=run.num_generations)
        _update_run_statistics(run, evaluator)


type Slot = Callable[[], contextlib.AbstractAsyncContextManager[Any]]


def _no_slot() -> contextlib.AbstractAsyncContextManager[Any]:
    return contextlib.nullcontext()


async def _for_each_index(count: int, step: Callable[[int], Coroutine[Any, Any, None]], *, concurrent: bool) -> None:
    """Run ``step`` on every index below ``count``: one after the other, or all at once when ``concurrent``."""
    if not concurrent:
        for index in range(count):
            await step(index)
        return
    await _run_concurrently(step(index) for index in range(count))


async def _score_record(
    run: EvaluationRun, run_record: EvaluationRunRecord, *, slot: Slot = _no_slot, concurrent: bool = False
) -> None:
    """Score every successful generation of an existing record with the run's generation evaluators.

    Each generation is scored inside its own ``slot``, concurrently when ``concurrent``.
    """
    generations = list(run_record.generations)

    async def score(index: int) -> None:
        generation = generations[index]
        if generation.status == "error":
            return
        async with slot():
            await _score_generation(run, run_record, generation, index)

    await _for_each_index(len(generations), score, concurrent=concurrent)
    _finalize_record_statistics(run, run_record)


async def _generate_and_score_record(
    run: EvaluationRun,
    run_record: EvaluationRunRecord,
    *,
    record_index: int,
    pass_system: bool,
    slot: Slot,
    concurrent: bool,
    progress_tracker: RunProgressTracker | None = None,
) -> None:
    """Produce and score the generations of a record, each inside its own ``slot``.

    A record that already holds all its generations, as a retried one does, keeps the successful ones
    (see ``_redo_failed_generations``). Any other record is produced whole.
    """
    if run_record.generations and len(run_record.generations) == run.num_generations:
        await _redo_failed_generations(
            run,
            run_record,
            record_index=record_index,
            pass_system=pass_system,
            slot=slot,
            concurrent=concurrent,
            progress_tracker=progress_tracker,
        )
    else:
        # Missing generations leave no trace of their index: the record runs again whole.
        run_record.generations = []
        await _produce_generations(
            run,
            run_record,
            record_index=record_index,
            pass_system=pass_system,
            slot=slot,
            concurrent=concurrent,
            progress_tracker=progress_tracker,
        )
    _finalize_record_statistics(run, run_record)


async def _redo_failed_generations(
    run: EvaluationRun,
    run_record: EvaluationRunRecord,
    *,
    record_index: int,
    pass_system: bool,
    slot: Slot,
    concurrent: bool,
    progress_tracker: RunProgressTracker | None = None,
) -> None:
    """Produce again, at its own index, a generation whose task failed, and score again one where only a
    score failed; keep the others. An expensive task call is not repeated for a flaky scorer."""
    num_scores = {evaluator.name: evaluator.num_scores for evaluator in run.evaluators}

    async def redo(index: int) -> None:
        generation = run_record.generations[index]
        if not _generation_failed(generation, num_scores):
            return
        async with slot():
            if progress_tracker is not None:
                progress_tracker.generation_started(record_index)
            failed = True
            try:
                if generation.status != "error":
                    # Only the failed evaluators: a good score is not drawn again from a non-deterministic judge.
                    failed_evals = _failed_evaluators(generation, num_scores)
                    await _score_generation(run, run_record, generation, index, evaluator_names=failed_evals)
                    failed = _generation_failed(generation, num_scores)
                    return
                generation = await _generate(run, run_record.input_record, index, pass_system=pass_system)
                run_record.generations[index] = generation
                if generation.status != "error":
                    await _score_generation(run, run_record, generation, index)
                failed = _generation_failed(generation, num_scores)
            finally:
                if progress_tracker is not None:
                    progress_tracker.generation_finished(record_index, failed=failed)

    await _for_each_index(run.num_generations, redo, concurrent=concurrent)


async def _produce_generations(
    run: EvaluationRun,
    run_record: EvaluationRunRecord,
    *,
    record_index: int,
    pass_system: bool,
    slot: Slot,
    concurrent: bool,
    progress_tracker: RunProgressTracker | None = None,
) -> None:
    """Produce and score every generation of a record that has none.

    A generation is scored as soon as it is produced. Generations finish in any order when
    ``concurrent``, but ``run_record.generations`` keeps them in index order.
    """
    produced: list[Generation | None] = [None] * run.num_generations
    num_scores = {evaluator.name: evaluator.num_scores for evaluator in run.evaluators}

    async def generate_and_score(index: int) -> None:
        async with slot():
            if progress_tracker is not None:
                progress_tracker.generation_started(record_index)
            failed = True
            try:
                generation = await _generate(run, run_record.input_record, index, pass_system=pass_system)
                produced[index] = generation
                position = sum(1 for earlier in produced[:index] if earlier is not None)
                run_record.generations.insert(position, generation)
                if generation.status != "error":
                    await _score_generation(run, run_record, generation, index)
                failed = _generation_failed(generation, num_scores)
            finally:
                if progress_tracker is not None:
                    progress_tracker.generation_finished(record_index, failed=failed)

    await _for_each_index(run.num_generations, generate_and_score, concurrent=concurrent)


async def _run_concurrently(coroutines: Iterable[Coroutine[Any, Any, None]]) -> None:
    """Run all coroutines in a task group, cancelling the rest when one fails.

    A single failure is raised as itself rather than wrapped in an ExceptionGroup, so
    callers see the same error whatever the concurrency. Several failures stay grouped.
    """
    failure: Exception | None = None
    try:
        async with asyncio.TaskGroup() as tg:
            for coroutine in coroutines:
                tg.create_task(coroutine)
    except ExceptionGroup as group:
        if len(group.exceptions) != 1 or not isinstance(group.exceptions[0], Exception):
            raise
        failure = group.exceptions[0]
    # Raised outside the except block so the error keeps its own cause and context.
    if failure is not None:
        raise failure


async def _process_record(
    run: EvaluationRun,
    run_record: EvaluationRunRecord,
    record_index: int,
    *,
    pass_system: bool,
    on_record_complete: OnRecordComplete | None,
    record_metadata: RecordMetadataFunction | None = None,
    generation_slot: Slot = _no_slot,
    record_slot: Slot = _no_slot,
    concurrent: bool = False,
    progress_tracker: RunProgressTracker | None = None,
) -> None:
    input_record = run_record.input_record
    logger.debug(
        f"Processing record ({record_index + 1}/{len(run.dataset)})",
        run_progress=_get_progress(run),
        record=get_serializable_value_preview(dict(input_record)),
    )

    await _generate_and_score_record(
        run,
        run_record,
        record_index=record_index,
        pass_system=pass_system,
        slot=generation_slot,
        concurrent=concurrent,
        progress_tracker=progress_tracker,
    )

    async with record_slot():
        # Derive per-record metadata from task outputs + scores before the record is uploaded.
        if record_metadata is not None:
            await _apply_record_metadata(run, run_record, input_record, record_metadata)

        if on_record_complete is not None:
            await on_record_complete(record_index, run_record)
        if progress_tracker is not None:
            progress_tracker.record_finished(record_index)


def _semaphore_slot(max_concurrency: int) -> Slot:
    semaphore = asyncio.Semaphore(max_concurrency)
    return lambda: semaphore


async def execute_evaluation_in_place(
    run: EvaluationRun,
    on_record_complete: OnRecordComplete | None = None,
    max_concurrency: int = DEFAULT_MAX_CONCURRENCY,
    record_metadata: RecordMetadataFunction | None = None,
    progress_tracker: RunProgressTracker | None = None,
) -> None:
    """Produce, score and complete every record of ``run`` in place.

    ``max_concurrency`` bounds the generations in progress across the whole run, each one a task
    call and its scoring: the generations of one record run in parallel, and with
    ``num_generations=3`` and ``max_concurrency=10`` at most 10 task calls run at once, not 30.
    Completing a record (``record_metadata``, then ``on_record_complete``) has its own bound of
    ``max_concurrency``, so a record never waits behind the queued generations of later records.
    """
    if any(record.generations for record in run.output_records):
        logger.warning("Evaluation run already contains results; skipping re-execution")
        return
    await _execute_records(run, on_record_complete, max_concurrency, record_metadata, progress_tracker=progress_tracker)


async def retry_records_in_place(
    run: EvaluationRun,
    on_record_complete: OnRecordComplete | None = None,
    max_concurrency: int = DEFAULT_MAX_CONCURRENCY,
) -> None:
    """Complete every record of ``run`` again, in place, as ``execute_evaluation_in_place`` does, keeping
    the successful generations of a record that has all of them: only what failed runs again."""
    await _execute_records(run, on_record_complete, max_concurrency, None)


async def _execute_records(
    run: EvaluationRun,
    on_record_complete: OnRecordComplete | None,
    max_concurrency: int,
    record_metadata: RecordMetadataFunction | None,
    progress_tracker: RunProgressTracker | None = None,
) -> None:
    logger.debug(
        "Starting evaluation run",
        run_name=run.name,
        num_records=len(run.dataset),
        num_evaluators=len(run.evaluators),
        num_generations=run.num_generations,
        max_concurrency=max_concurrency,
    )
    if run.system is not None:
        logger.debug(
            "Using system",
            system_name=run.system.name,
            system_params=run.system.params,
        )

    pass_system = _check_system(run)

    if not run.output_records:
        # Pre-allocate output records to maintain ordering (index i matches dataset[i]).
        run.output_records = [EvaluationRunRecord(input_record=record) for record in run.dataset]
    elif len(run.output_records) != len(run.dataset) or any(
        record.input_record != input_record
        for record, input_record in zip(run.output_records, run.dataset, strict=True)
    ):
        msg = "Evaluation run records must match its dataset"
        raise ValueError(msg)

    if max_concurrency <= 1:
        for i, run_record in enumerate(run.output_records):
            await _process_record(
                run,
                run_record,
                i,
                pass_system=pass_system,
                on_record_complete=on_record_complete,
                record_metadata=record_metadata,
                progress_tracker=progress_tracker,
            )
    else:
        generation_slot = _semaphore_slot(max_concurrency)
        record_slot = _semaphore_slot(max_concurrency)
        # Records start in dataset order and queue their generations on one semaphore, so
        # the first records finish first and the slots go to generations of any record.
        await _run_concurrently(
            _process_record(
                run,
                run_record,
                i,
                pass_system=pass_system,
                on_record_complete=on_record_complete,
                record_metadata=record_metadata,
                generation_slot=generation_slot,
                record_slot=record_slot,
                concurrent=True,
                progress_tracker=progress_tracker,
            )
            for i, run_record in enumerate(run.output_records)
        )

        # Recompute final run-level statistics to ensure correctness after
        # concurrent execution (intermediate updates may have seen partial data)
        for evaluator in run.evaluators:
            _update_run_statistics(run, evaluator)

    await _execute_run_evaluators(run)

    _tool_guard.log_counted(
        run.name,
        _counted_tool_calls(run, _tool_guard.BLOCKED_TOOL_CALLS),
        _counted_tool_calls(run, _tool_guard.MAY_WRITE_TOOL_CALLS),
    )
    logger.debug("Evaluation run completed", statistics=str(run.statistics))


def _counted_tool_calls(run: EvaluationRun, key: str) -> collections.Counter[str]:
    """The agent's tool calls the guard counted under the metadata ``key``, per tool, over all generations."""
    totals: collections.Counter[str] = collections.Counter()
    for record in run.output_records:
        for generation in record.generations:
            counted = generation.metadata.get(key)
            if isinstance(counted, dict):
                totals.update({str(tool): int(count) for tool, count in counted.items() if isinstance(count, int)})
    return totals


async def execute_scoring_in_place(
    run: EvaluationRun,
    on_record_complete: OnRecordComplete | None = None,
    max_concurrency: int = DEFAULT_MAX_CONCURRENCY,
) -> None:
    """Score the already-hydrated generations of ``run.output_records`` in place.

    The task is never invoked: this scores persisted outputs with ``run.evaluators`` (used by
    ``rescore``). Run evaluators are intentionally not executed here; the caller runs them after the
    generation scores have been persisted, so they see the authoritative scores.
    """
    if not run.output_records:
        logger.warning("No persisted records to score; skipping scoring")
        return

    logger.debug(
        "Starting rescoring",
        run_name=run.name,
        num_records=len(run.output_records),
        num_evaluators=len(run.evaluators),
        max_concurrency=max_concurrency,
    )

    if max_concurrency <= 1:
        for i, run_record in enumerate(run.output_records):
            await _score_record(run, run_record)
            if on_record_complete is not None:
                await on_record_complete(i, run_record)
    else:
        # As in ``execute_evaluation_in_place``: ``max_concurrency`` bounds the generations being
        # scored across the run, and completing a record has its own bound.
        generation_slot = _semaphore_slot(max_concurrency)
        record_slot = _semaphore_slot(max_concurrency)

        async def _score_one(index: int, record: EvaluationRunRecord) -> None:
            await _score_record(run, record, slot=generation_slot, concurrent=True)
            if on_record_complete is None:
                return
            async with record_slot():
                await on_record_complete(index, record)

        await _run_concurrently(_score_one(i, run_record) for i, run_record in enumerate(run.output_records))

        # Recompute final run-level statistics after concurrent scoring (intermediate updates
        # may have seen partial data).
        for evaluator in run.evaluators:
            _update_run_statistics(run, evaluator)

    logger.debug("Rescoring completed", statistics=str(run.statistics))
