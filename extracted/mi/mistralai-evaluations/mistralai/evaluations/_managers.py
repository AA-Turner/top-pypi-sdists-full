from __future__ import annotations

import asyncio
import builtins
import contextlib
import functools
import json
import os
import time
import urllib.parse
import uuid
import warnings
from collections.abc import AsyncIterator, Awaitable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import structlog
from pydantic import BaseModel
from pydantic.types import JsonValue

from mistralai.evaluations import _agent_snapshot
from mistralai.evaluations import _internal_metadata as keys
from mistralai.evaluations._api import ObservabilityAPIError, _ObservabilityAPI
from mistralai.evaluations._code_context import CodeContext, GitCapture, capture_code_context, resolve_git_capture
from mistralai.evaluations._datasets import ResolvedDataset, add_dataset_records, resolve_dataset
from mistralai.evaluations._endpoints import _ObservabilityEndpoints
from mistralai.evaluations._progress import RunProgressTracker
from mistralai.evaluations._run_info import build_run_info
from mistralai.evaluations._run_url import build_run_url, build_run_url_from_refs
from mistralai.evaluations._upload import (
    _MAX_RATIONALE_LENGTH,
    DEFAULT_UPLOAD_BATCH_SIZE,
    RETRY_CONFLICT_ERROR_CODE,
    _StreamingUploader,
)
from mistralai.evaluations.agents import AgentSystem, ControlPlane, require_context_task
from mistralai.evaluations.api_models import (
    AddEvaluatorsRequest,
    BulkCreateInputRecordsRequest,
    BulkCreateInputRecordsResponse,
    BulkCreateOutputRecordsRequest,
    BulkCreateOutputRecordsResponse,
    BulkCreateRunScoresRequest,
    CreateEvaluationRequest,
    CreateEvaluationRunRequest,
    DatasetQuery,
    EvaluationResponse,
    EvaluationRunCreationResponse,
    EvaluationRunRecordResponse,
    EvaluationRunResponse,
    EvaluationRunWithRefsResponse,
    EvaluatorRequest,
    GenerationScoresPatch,
    GetOrCreateEvaluationRequest,
    GetOrCreateProjectRequest,
    InitialRunStatus,
    InputRecordRequest,
    ListEvaluationRunRecordsResponse,
    ListEvaluationRunsResponse,
    ListRetryableEvaluationRunRecordsRequest,
    MetricDirection,
    OutputRecordRequest,
    PaginatedResult,
    ProjectResponse,
    ReplaceGenerationScoresRequest,
    ReplaceGenerationScoresResponse,
    RetryableEvaluationRunRecordRequest,
    RunEvaluatorRequest,
    RunProgressSnapshot,
    RunScoreRequest,
    RunStatusUpdate,
    ScoreMetric,
    ScoreRequest,
    SystemRequest,
    UpdateEvaluationRequest,
    UpdateEvaluationRunRequest,
    UpdateProjectRequest,
)
from mistralai.evaluations.callbacks import CallbacksInput, _Callbacks, _RunCallbacks
from mistralai.evaluations.comparison import (
    MAX_COMPARISON_CANDIDATES,
    ComparedRecords,
    ComparedRecordsChange,
    ComparisonReport,
    ComparisonWorkLimitExceededError,
    EvaluationRunNotInEvaluationError,
)
from mistralai.evaluations.display_format import Display
from mistralai.evaluations.execution import (
    DEFAULT_MAX_CONCURRENCY,
    OnRecordComplete,
    execute_evaluation_in_place,
    execute_run_evaluators_in_place,
    execute_scoring_in_place,
    raise_if_every_generation_failed_auth,
    refresh_run_statistics,
    resolve_run_metadata,
    retry_records_in_place,
)
from mistralai.evaluations.goal import GoalSpec
from mistralai.evaluations.models import (
    Dataset,
    Evaluation,
    EvaluationRun,
    EvaluationRunRecord,
    Evaluator,
    EvaluatorGroup,
    Generation,
    MetadataInput,
    Project,
    RecordMetadataFunction,
    RescoreResult,
    RetryFailedRecordsResult,
    RunEvaluator,
    RunMetadataFunction,
    Score,
    StaleRunEvaluatorWarning,
    System,
    TaskFunction,
    _EvaluationRunConfig,
    _Score,
    check_evaluator_scorers,
    expand_evaluator_groups,
)
from mistralai.evaluations.optimization import objective
from mistralai.evaluations.redaction import Redaction, mask, mask_json
from mistralai.evaluations.statistic import PassStatisticSpec, resolve_pass_statistic_k
from mistralai.evaluations.utils import DatasetRecordInput, serialize_for_json

if TYPE_CHECKING:
    from mistralai.client import Mistral

    from mistralai.evaluations.optimization.result import OptimizeResult
    from mistralai.evaluations.optimization.search_space import TunableSystem
    from mistralai.evaluations.optimization.types import Optimizer


logger = structlog.get_logger(__name__)

# Liveness heartbeat while a run is in flight: the server-side reaper cancels a run whose beats go
# silent past its threshold (default 5 min), so this must stay comfortably under it. Override with
# MISTRAL_EVAL_RUN_HEARTBEAT_SECONDS. Mirrors the optimization heartbeat.
_DEFAULT_RUN_HEARTBEAT_SECONDS = 30.0
# Minimum gap between progress-driven heartbeats when active_records changes, matching Studio's 5s poll.
_PROGRESS_HEARTBEAT_MIN_INTERVAL_SECONDS = 5.0
# Short debounce after the initial empty beat so the first wave of active records reaches Studio quickly.
_PROGRESS_HEARTBEAT_FIRST_DEBOUNCE_SECONDS = 0.5
# Retries for the terminal status PATCH (idempotent), before the reaper becomes the last resort.
_RUN_FINALIZE_MAX_ATTEMPTS = 3
_RUN_FINALIZE_RETRY_BACKOFF_SECONDS = 1.0


async def _wait_for_heartbeat_trigger(
    stop: asyncio.Event,
    changed: asyncio.Event,
    timeout: float,
) -> bool:
    """Wait until ``stop`` fires, ``changed`` fires, or ``timeout`` elapses; return True when stopped."""
    stop_wait = asyncio.create_task(stop.wait())
    change_wait = asyncio.create_task(changed.wait())
    try:
        _done, pending = await asyncio.wait(
            {stop_wait, change_wait},
            timeout=timeout,
            return_when=asyncio.FIRST_COMPLETED,
        )
        for task in pending:
            task.cancel()
        with contextlib.suppress(BaseException):
            await asyncio.gather(*pending, return_exceptions=True)
    except BaseException:
        stop_wait.cancel()
        change_wait.cancel()
        raise
    return stop.is_set()


async def _wait_until_stopped(stop: asyncio.Event, delay: float) -> bool:
    """Sleep up to ``delay`` seconds unless ``stop`` is set; return True when stopped."""
    if delay <= 0:
        return stop.is_set()
    with contextlib.suppress(asyncio.TimeoutError):
        await asyncio.wait_for(stop.wait(), timeout=delay)
    return stop.is_set()


def _run_heartbeat_interval_seconds() -> float:
    raw = os.environ.get("MISTRAL_EVAL_RUN_HEARTBEAT_SECONDS")
    if not raw:
        return _DEFAULT_RUN_HEARTBEAT_SECONDS
    try:
        value = float(raw)
    except ValueError:
        return _DEFAULT_RUN_HEARTBEAT_SECONDS
    return value if value > 0 else _DEFAULT_RUN_HEARTBEAT_SECONDS


DEFAULT_PROJECT_NAME = "Default project"
RETRYABLE_SELECTION_BATCH_SIZE = 500
RETRY_RECORDS_PAGE_SIZE = 100
# The API's largest page of record pairs.
_RECORD_PAIRS_PAGE_SIZE = 100


@dataclass(frozen=True)
class _RetrySelection:
    global_index: int
    source_input_record_id: str


class _OmittedValue:
    __slots__ = ()


_OMITTED: Final = _OmittedValue()


def _rescore_task_placeholder(*_args: Any, **_kwargs: Any) -> Any:
    # rescore never invokes the task: outputs are hydrated from the persisted run. EvaluationRun still
    # requires a callable task, so this placeholder stands in and fails loudly if ever called.
    msg = "rescore does not execute the task; this placeholder must never be called"
    raise RuntimeError(msg)


def _dump_model(value: BaseModel | Mapping[str, Any], model: type[BaseModel]) -> dict[str, Any]:
    if isinstance(value, model):
        return value.model_dump(mode="json")
    if isinstance(value, BaseModel):
        msg = f"Expected {model.__name__} or a mapping"
        raise TypeError(msg)
    return model.model_validate(dict(value)).model_dump(mode="json")


def _display_list(display: Display | None) -> list[Display] | None:
    # The API takes a list of display formats; a per-record evaluator has one (no per-metric formats).
    return [display] if display is not None else None


def _with_resolved_pass_k(request: EvaluatorRequest, num_generations: int) -> EvaluatorRequest:
    """Resolve pass@k / pass^k ``k=None`` to the run's ``num_generations``: the backend needs an explicit k."""
    request.statistics = resolve_pass_statistic_k(request.statistics, num_generations)
    return request


def _has_unresolved_pass_k(request: EvaluatorRequest) -> bool:
    return any(isinstance(spec, PassStatisticSpec) and spec.k is None for spec in request.statistics or [])


def _to_evaluator_request(evaluator: Evaluator) -> EvaluatorRequest:
    # Metric semantics travel as first-class per-evaluator columns; the goal is sent
    # as-is (no more mirroring direction onto goal.direction — Compare reads Evaluator.direction).
    return EvaluatorRequest(
        name=evaluator.name,
        description=evaluator.description,
        tags=list(evaluator.tags),
        num_scores=evaluator.num_scores,
        goal=evaluator.goal,
        aggregate_goal=evaluator.aggregate_goal,
        statistics=evaluator.statistics,
        weight=evaluator.weight,
        direction=objective.declared_direction(evaluator),
        min_value=evaluator.min_value,
        max_value=evaluator.max_value,
        display=_display_list(evaluator.display),
    )


def _run_goal_wire(evaluator: RunEvaluator) -> GoalSpec | list[GoalSpec] | None:
    # A single goal on the value goes as one object, as before metrics. Anything else goes as a list, which a
    # backend that predates run evaluator metrics rejects (422) instead of dropping a goal or applying a
    # metric goal to the value.
    goals = evaluator.goals
    if not goals:
        return None
    if len(goals) == 1 and goals[0].metric is None:
        return goals[0]
    return goals


def _to_run_evaluator_request(evaluator: RunEvaluator) -> RunEvaluatorRequest:
    metric_directions = [
        MetricDirection(metric=direction.metric, direction=direction.direction)
        for direction in evaluator.metric_directions
        if direction.metric is not None
    ]
    return RunEvaluatorRequest(
        name=evaluator.name,
        description=evaluator.description,
        tags=list(evaluator.tags),
        goal=_run_goal_wire(evaluator),
        direction=objective.run_declared_direction(evaluator),
        metric_directions=metric_directions or None,
        min_value=evaluator.min_value,
        max_value=evaluator.max_value,
        display=evaluator.displays or None,
    )


def _wire_metrics(score: Score) -> list[ScoreMetric] | None:
    if not score.metrics:
        return None
    return [ScoreMetric(name=name, value=value) for name, value in score.metrics.items()]


def _set_redaction(evaluation_run: EvaluationRun, redaction: Redaction | None) -> None:
    """Check ``redaction`` against the records before anything runs, and give it to the run."""
    if redaction is None:
        return
    redaction.check_input_fields(evaluation_run.dataset)
    evaluation_run._redaction = redaction


def _retry_redaction(recorded: JsonValue | None, given: Redaction | None) -> Redaction | None:
    """The redaction a retry applies: the one the run recorded, or ``given`` when it is the same."""
    run_redaction = Redaction.from_run_info(recorded)
    custom = Redaction.custom_name(recorded)
    if given is None:
        if custom is not None:
            msg = (
                f"This run cleaned its text with {custom}.redact_text(): pass the same "
                f"`redaction={custom}(...)` to retry it, so that nothing is sent without it."
            )
            raise ValueError(msg)
        return run_redaction
    if run_redaction is None:
        msg = "`redaction` does not apply: this run kept no field local."
        raise ValueError(msg)
    if custom is not None and type(given).__qualname__ != custom:
        msg = f"This run cleaned its text with {custom}.redact_text(): pass `redaction={custom}(...)`."
        raise ValueError(msg)
    recorded_fields = _comparable_fields(run_redaction.run_info())
    given_fields = _comparable_fields(given.run_info())
    if given_fields != recorded_fields:
        msg = f"`redaction` does not match the fields this run kept local: {recorded_fields}."
        raise ValueError(msg)
    return given


def _comparable_fields(info: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """A redaction's recorded fields, without its custom class and with names in a fixed order."""
    return {
        key: list[JsonValue](sorted(map(str, value))) if isinstance(value, list) else value
        for key, value in info.items()
        if key != "custom"
    }


def _run_secrets(redaction: Redaction, records: Sequence[EvaluationRunRecord]) -> list[str]:
    """The redacted values of every record of a run, longest first."""
    return sorted(
        {
            secret
            for record in records
            for secret in redaction.secrets(record.input_record, [gen.output for gen in record.generations])
        },
        key=len,
        reverse=True,
    )


async def _redacted_run_metadata(
    metadata: dict[str, JsonValue], redaction: Redaction | None, records: Sequence[EvaluationRunRecord]
) -> dict[str, JsonValue]:
    """The run metadata a ``metadata`` callback derived from the records, as sent to AI Studio."""
    if redaction is None:
        return metadata
    (cleaned,) = await redaction.clean([mask_json(metadata, _run_secrets(redaction, records))])
    return cleaned if isinstance(cleaned, dict) else {}


async def _run_score_request(
    evaluator_id: str,
    score: _Score,
    redaction: Redaction | None,
    records: Sequence[EvaluationRunRecord],
) -> RunScoreRequest:
    """A run evaluator's score as sent to AI Studio. Run evaluators read every record, so when the run
    keeps fields local, the values of every record are masked in what is still sent."""
    rationale, metadata, error = score.rationale, score.metadata, score.error
    if redaction is not None:
        secrets = _run_secrets(redaction, records)
        rationale, metadata = redaction.score_payload(rationale, metadata, secrets)
        cleaned = await redaction.clean([rationale, metadata, mask(error, secrets)])
        rationale = cleaned[0] if isinstance(cleaned[0], str) else None
        metadata = cleaned[1] if isinstance(cleaned[1], dict) else {}
        error = cleaned[2] if isinstance(cleaned[2], str) else None
    return RunScoreRequest(
        evaluator_id=evaluator_id,
        value=score.value,
        rationale=rationale[:_MAX_RATIONALE_LENGTH] if rationale else rationale,
        metadata=metadata,
        metrics=_wire_metrics(score),
        status=score.status,
        error=error,
    )


def _check_metrics_persisted(request: BulkCreateRunScoresRequest, response: EvaluationRunResponse) -> None:
    """Fail when the backend dropped the metrics of an uploaded score (it predates run evaluator metrics)."""
    names = {evaluator.id: evaluator.name for evaluator in response.run_evaluators}
    for score in request.scores:
        if not score.metrics:
            continue
        persisted = response.run_scores.get(names.get(score.evaluator_id, ""))
        if persisted is not None and persisted.metrics is None:
            msg = (
                f"the backend does not support run evaluator metrics: run evaluator "
                f"'{names[score.evaluator_id]}' was saved without its metrics. Upgrade the backend, or "
                "use an SDK version that predates metrics."
            )
            raise RuntimeError(msg)


def _min_coverage_goals(goal: GoalSpec | None, aggregate_goal: GoalSpec | None, statistics: Any) -> int:
    goals = [goal, aggregate_goal, *(getattr(spec, "goal", None) for spec in statistics or [])]
    return sum(1 for item in goals if item is not None and item.min_coverage is not None)


def _check_min_coverage_persisted(request: CreateEvaluationRunRequest, response: EvaluationRunResponse) -> None:
    """Fail when the backend dropped a goal's ``min_coverage`` (it predates coverage): the run would
    pass on a partial dataset, the very case ``min_coverage`` guards against."""
    persisted = {evaluator.name: evaluator for evaluator in response.evaluators}
    for evaluator in request.evaluators:
        sent = _min_coverage_goals(evaluator.goal, evaluator.aggregate_goal, evaluator.statistics)
        echoed = persisted.get(evaluator.name)
        if not sent or echoed is None:
            continue
        if _min_coverage_goals(echoed.goal, echoed.aggregate_goal, echoed.statistics) < sent:
            msg = (
                f"the backend does not support min_coverage: evaluator '{evaluator.name}' was saved without "
                "it, so its goal would pass on a partial dataset. Upgrade the backend, or drop min_coverage."
            )
            raise RuntimeError(msg)


class _ProjectBeta:
    """Granular, endpoint-shaped project methods for advanced workflow integrations."""

    def __init__(self, endpoints: _ObservabilityEndpoints) -> None:
        self._endpoints = endpoints

    async def create(self, name: str, description: str | None = None) -> ProjectResponse:
        response = await self._endpoints.create_project(name=name, description=description)
        logger.debug("Project saved in AI Studio", name=name, slug=response.slug)
        return response

    async def get_or_create(self, name: str) -> ProjectResponse:
        request = GetOrCreateProjectRequest(name=name)
        status, response = await self._endpoints.get_or_create_project(request)
        if status == 201:
            logger.info("Created project", name=name, slug=response.slug)
        else:
            logger.info("Project already exists", name=name, slug=response.slug)
        return response

    async def list(
        self,
        *,
        q: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> PaginatedResult[ProjectResponse]:
        """One page of the workspace's projects: those you starred first, then those you created, then
        the newest. ``q`` keeps the projects whose name or slug contains it (case-insensitive).
        ``page_size`` is at most 100; ``next`` is None on the last page."""
        response = await self._endpoints.list_projects(q=q, page=page, page_size=page_size)
        return response.projects

    async def get(self, project_slug: str) -> ProjectResponse:
        return await self._endpoints.get_project(project_slug)

    async def update(
        self,
        project_slug: str,
        *,
        name: str | _OmittedValue = _OMITTED,
        description: str | None | _OmittedValue = _OMITTED,
    ) -> ProjectResponse:
        """Rename a project or change its description. Only the provided fields are sent:
        ``description=None`` clears the description."""
        payload: dict[str, Any] = {}
        if name is not _OMITTED:
            if name is None:
                msg = "name cannot be None"
                raise ValueError(msg)
            payload["name"] = name
        if description is not _OMITTED:
            payload["description"] = description

        request = UpdateProjectRequest.model_validate(payload)
        return await self._endpoints.update_project(project_slug, request)

    async def delete(self, project_slug: str) -> None:
        """Permanently delete a project, with all its evaluations, their runs and the runs' records,
        scores and statistics. This cannot be undone. Managed datasets are not deleted."""
        await self._endpoints.delete_project(project_slug)
        logger.info("Deleted project", slug=project_slug)


class _ProjectManager:
    def __init__(self, client: Mistral) -> None:
        self.client = client
        self._api = _ObservabilityAPI.from_client(client)
        self._endpoints = _ObservabilityEndpoints(self._api)
        self._beta = _ProjectBeta(self._endpoints)

    @property
    def beta(self) -> _ProjectBeta:
        """project.beta exposes granular, endpoint-shaped project methods for advanced workflow integrations."""
        return self._beta


class _EvaluationBeta:
    """Granular, endpoint-shaped methods for advanced workflow integrations.

    The nominal path remains evaluation.run().
    """

    def __init__(self, endpoints: _ObservabilityEndpoints) -> None:
        self._endpoints = endpoints

    async def create(
        self,
        project_slug: str,
        name: str,
        tags: list[str] | None = None,
        description: str | None = None,
        metadata: dict[str, JsonValue] | None = None,
    ) -> EvaluationResponse:
        request = CreateEvaluationRequest(
            project_slug=project_slug,
            name=name,
            description=description,
            tags=tags or [],
            metadata=metadata or {},
        )
        response = await self._endpoints.create_evaluation(request)
        logger.debug("Evaluation saved in AI Studio", name=name, slug=response.slug, project_slug=project_slug)
        return response

    async def get_or_create(self, name: str, project_slug: str) -> EvaluationResponse:
        request = GetOrCreateEvaluationRequest(project_slug=project_slug, name=name)
        status, response = await self._endpoints.get_or_create_evaluation(request)
        if status == 201:
            logger.info("Created evaluation", name=name, slug=response.slug)
        else:
            logger.info("Evaluation already exists", name=name, slug=response.slug)
        return response

    # Defining ``list`` hides the builtin in this class's annotations: they spell it ``builtins.list``.
    async def list(
        self,
        project_slug: str,
        *,
        page: int = 1,
        page_size: int = 50,
    ) -> PaginatedResult[EvaluationResponse]:
        """One page of the project's evaluations: those you starred first, then the newest.
        ``page_size`` is at most 100; ``next`` is None on the last page."""
        response = await self._endpoints.list_evaluations(project_slug, page=page, page_size=page_size)
        return response.evaluations

    async def get(self, evaluation_slug: str) -> EvaluationResponse:
        return await self._endpoints.get_evaluation(evaluation_slug)

    async def update(
        self,
        evaluation_slug: str,
        *,
        name: str | _OmittedValue = _OMITTED,
        description: str | None | _OmittedValue = _OMITTED,
        tags: builtins.list[str] | _OmittedValue = _OMITTED,
        metadata: dict[str, JsonValue] | _OmittedValue = _OMITTED,
    ) -> EvaluationResponse:
        payload: dict[str, Any] = {}
        if name is not _OMITTED:
            if name is None:
                msg = "name cannot be None"
                raise ValueError(msg)
            payload["name"] = name
        if description is not _OMITTED:
            payload["description"] = description
        if tags is not _OMITTED:
            if tags is None:
                msg = "tags cannot be None"
                raise ValueError(msg)
            payload["tags"] = tags
        if metadata is not _OMITTED:
            if metadata is None:
                msg = "metadata cannot be None; pass metadata={} to clear metadata"
                raise ValueError(msg)
            payload["metadata"] = metadata

        request = UpdateEvaluationRequest.model_validate(payload)
        return await self._endpoints.update_evaluation(evaluation_slug, request)

    async def delete(self, evaluation_slug: str) -> None:
        """Permanently delete an evaluation, with all its runs and the runs' records, scores and
        statistics. This cannot be undone. Managed datasets are not deleted."""
        await self._endpoints.delete_evaluation(evaluation_slug)
        logger.info("Deleted evaluation", slug=evaluation_slug)

    async def create_run(
        self,
        evaluation_slug: str,
        *,
        num_generations: int,
        evaluators: Sequence[EvaluatorRequest | Mapping[str, Any]],
        name: str | None = None,
        description: str | None = None,
        tags: builtins.list[str] | None = None,
        metadata: dict[str, JsonValue] | None = None,
        run_evaluators: Sequence[RunEvaluatorRequest | Mapping[str, Any]] | None = None,
        system: SystemRequest | Mapping[str, Any] | None = None,
        optimization: dict[str, JsonValue] | None = None,
        workflow: dict[str, JsonValue] | None = None,
        optimization_trial_id: str | None = None,
        optimization_observation_type: str | None = None,
        optimization_metadata: dict[str, JsonValue] | None = None,
        status: InitialRunStatus | None = None,
        input_record_count: int | None = None,
        dataset_id: str | None = None,
    ) -> EvaluationRunCreationResponse:
        return await self._create_run_with_info(
            evaluation_slug,
            name=name,
            description=description,
            tags=tags or [],
            num_generations=num_generations,
            metadata=metadata or {},
            run_info=build_run_info(
                sdk_entrypoint="create_run",
                optimization=optimization,
                workflow=workflow,
            ),
            evaluators=evaluators,
            run_evaluators=run_evaluators,
            system=system,
            status=status,
            input_record_count=input_record_count,
            optimization_trial_id=optimization_trial_id,
            optimization_observation_type=optimization_observation_type,
            optimization_metadata=optimization_metadata,
            dataset_id=dataset_id,
        )

    async def _create_run_with_info(
        self,
        evaluation_slug: str,
        *,
        num_generations: int,
        evaluators: Sequence[EvaluatorRequest | Mapping[str, Any]],
        name: str | None = None,
        description: str | None = None,
        tags: builtins.list[str] | None = None,
        metadata: dict[str, JsonValue] | None = None,
        run_info: dict[str, JsonValue] | None = None,
        run_evaluators: Sequence[RunEvaluatorRequest | Mapping[str, Any]] | None = None,
        system: SystemRequest | Mapping[str, Any] | None = None,
        optimization_trial_id: str | None = None,
        optimization_observation_type: str | None = None,
        optimization_metadata: dict[str, JsonValue] | None = None,
        status: InitialRunStatus | None = None,
        input_record_count: int | None = None,
        dataset_id: str | None = None,
        dataset_query: DatasetQuery | None = None,
    ) -> EvaluationRunCreationResponse:
        request_evaluators = [
            EvaluatorRequest.model_validate(_dump_model(evaluator, EvaluatorRequest)) for evaluator in evaluators
        ]
        # pass@k / pass^k with k=None default to the run's num_generations: resolve them before the
        # declaration is persisted, so the backend always receives an explicit k.
        for request_evaluator in request_evaluators:
            request_evaluator.statistics = resolve_pass_statistic_k(request_evaluator.statistics, num_generations)
        request = CreateEvaluationRunRequest(
            name=name,
            description=description,
            tags=tags or [],
            metadata=metadata or {},
            run_info=run_info,
            dataset_id=dataset_id,
            dataset_query=dataset_query,
            num_generations=num_generations,
            status=status,
            input_record_count=input_record_count,
            evaluators=request_evaluators,
            run_evaluators=[
                RunEvaluatorRequest.model_validate(_dump_model(evaluator, RunEvaluatorRequest))
                for evaluator in run_evaluators or []
            ],
            system=SystemRequest.model_validate(_dump_model(system, SystemRequest)) if system is not None else None,
            optimization_trial_id=optimization_trial_id,
            optimization_observation_type=optimization_observation_type,
            optimization_metadata=optimization_metadata or {},
        )
        response = await self._endpoints.create_run(evaluation_slug, request)
        _check_min_coverage_persisted(request, response)
        return response

    async def get_run(self, run_id: str) -> EvaluationRunWithRefsResponse:
        """Read a run, with its evaluation, project and ``run_url`` (its AI Studio page)."""
        return await self._endpoints.get_run(run_id)

    async def recompute_run_statistics(self, run_id: str) -> None:
        await self._endpoints.recompute_run_statistics(run_id)

    async def delete_run(self, run_id: str) -> None:
        """Permanently delete a run, with its records, scores and statistics. This cannot be undone.
        Managed datasets are not deleted."""
        await self._endpoints.delete_run(run_id)
        logger.info("Deleted run", run_id=run_id)

    async def update_run(
        self,
        run_id: str,
        *,
        name: str | _OmittedValue = _OMITTED,
        description: str | None | _OmittedValue = _OMITTED,
        tags: builtins.list[str] | _OmittedValue = _OMITTED,
        metadata: dict[str, JsonValue] | None = None,
        status: RunStatusUpdate | None = None,
        status_reason: str | None = None,
        progress: RunProgressSnapshot | None = None,
    ) -> EvaluationRunResponse:
        """Patch a run after creation: its name, description or tags (e.g. put the verdict in the name),
        its metadata (e.g. results computed at end of run) and/or its lifecycle status (e.g. running ->
        completed / failed). Only the provided fields are sent: ``description=None`` clears the
        description, ``tags`` replaces the whole list."""
        fields: dict[str, Any] = {}
        if name is not _OMITTED:
            if name is None:
                msg = "name cannot be None"
                raise ValueError(msg)
            fields["name"] = name
        if description is not _OMITTED:
            fields["description"] = description
        if tags is not _OMITTED:
            if tags is None:
                msg = "tags cannot be None; pass tags=[] to clear tags"
                raise ValueError(msg)
            fields["tags"] = tags
        if metadata is not None:
            fields["metadata"] = metadata
        if status is not None:
            fields["status"] = status
        if status_reason is not None:
            fields["status_reason"] = status_reason
        if progress is not None:
            fields["progress"] = progress
        request = UpdateEvaluationRunRequest(**fields)
        return await self._endpoints.update_run(run_id, request)

    async def list_runs(
        self,
        evaluation_slug: str,
        *,
        page: int = 1,
        page_size: int = 50,
    ) -> ListEvaluationRunsResponse:
        return await self._endpoints.list_runs(
            evaluation_slug,
            page=page,
            page_size=page_size,
        )

    async def list_records(
        self,
        run_id: str,
        *,
        page: int = 1,
        page_size: int = 50,
    ) -> ListEvaluationRunRecordsResponse:
        return await self._endpoints.list_records(
            run_id,
            page=page,
            page_size=page_size,
        )

    async def upload_input_records(
        self,
        run_id: str,
        *,
        records: Sequence[InputRecordRequest | Mapping[str, Any]],
    ) -> BulkCreateInputRecordsResponse:
        """Upload caller-owned input record IDs.

        This endpoint is not an upsert; uploading duplicate input record IDs fails server-side.
        """
        payload = BulkCreateInputRecordsRequest(
            records=[InputRecordRequest.model_validate(_dump_model(record, InputRecordRequest)) for record in records]
        )
        return await self._endpoints.upload_input_records(run_id, payload)

    async def upload_output_records(
        self,
        run_id: str,
        *,
        records: Sequence[OutputRecordRequest | Mapping[str, Any]],
    ) -> BulkCreateOutputRecordsResponse:
        """Upload output records for existing input record IDs.

        This endpoint is not an upsert; uploading duplicate output records fails server-side.
        """
        payload = BulkCreateOutputRecordsRequest(
            records=[OutputRecordRequest.model_validate(_dump_model(record, OutputRecordRequest)) for record in records]
        )
        return await self._endpoints.upload_output_records(run_id, payload)

    async def upload_run_scores(
        self,
        run_id: str,
        *,
        scores: Sequence[RunScoreRequest | Mapping[str, Any]],
    ) -> EvaluationRunResponse:
        """Upload or replace run-level scores for an evaluation run."""
        payload = BulkCreateRunScoresRequest(
            scores=[RunScoreRequest.model_validate(_dump_model(score, RunScoreRequest)) for score in scores]
        )
        response = await self._endpoints.upload_run_scores(run_id, payload)
        _check_metrics_persisted(payload, response)
        return response

    async def add_evaluators(
        self,
        run_id: str,
        *,
        evaluators: Sequence[EvaluatorRequest | Mapping[str, Any]] | None = None,
        run_evaluators: Sequence[RunEvaluatorRequest | Mapping[str, Any]] | None = None,
    ) -> EvaluationRunResponse:
        """Add previously unknown evaluators to a run, or replace an existing one's definition by name."""
        payload = AddEvaluatorsRequest(
            evaluators=[
                EvaluatorRequest.model_validate(_dump_model(evaluator, EvaluatorRequest))
                for evaluator in evaluators or []
            ],
            run_evaluators=[
                RunEvaluatorRequest.model_validate(_dump_model(evaluator, RunEvaluatorRequest))
                for evaluator in run_evaluators or []
            ],
        )
        # pass@k / pass^k with k=None default to the run's num_generations, as in create_run: read it
        # from the run (only when needed) so the backend gets an explicit k.
        if any(_has_unresolved_pass_k(evaluator) for evaluator in payload.evaluators):
            run = await self._endpoints.get_run(run_id)
            payload.evaluators = [
                _with_resolved_pass_k(evaluator, run.num_generations or 1) for evaluator in payload.evaluators
            ]
        return await self._endpoints.add_evaluators(run_id, payload)

    async def replace_generation_scores(
        self,
        run_id: str,
        *,
        generations: Sequence[GenerationScoresPatch | Mapping[str, Any]],
    ) -> ReplaceGenerationScoresResponse:
        """Replace the complete score set for each (generation, evaluator) pair, without re-running the task."""
        payload = ReplaceGenerationScoresRequest(
            generations=[
                GenerationScoresPatch.model_validate(_dump_model(patch, GenerationScoresPatch)) for patch in generations
            ]
        )
        return await self._endpoints.replace_generation_scores(run_id, payload)


class _EvaluationManager:
    def __init__(self, client: Mistral) -> None:
        self.client = client
        self._api = _ObservabilityAPI.from_client(client)
        self._endpoints = _ObservabilityEndpoints(self._api)
        self._beta = _EvaluationBeta(self._endpoints)

    @property
    def beta(self) -> _EvaluationBeta:
        """evaluation.beta exposes granular, endpoint-shaped methods for advanced workflow integrations.

        The nominal path remains evaluation.run().
        """
        return self._beta

    def _control_plane(self) -> ControlPlane:
        """The Agents API of the server this client evaluates on, with the same credentials."""
        return ControlPlane(url=self._api.agents_api_url, http_client=self._api.http_client, api_key=self._api.api_key)

    async def _create_run(
        self,
        evaluation_slug: str,
        name: str | None,
        description: str | None,
        tags: list[str],
        num_generations: int,
        metadata: dict[str, JsonValue],
        evaluators: list[Evaluator],
        run_info: dict[str, JsonValue],
        run_evaluators: list[RunEvaluator] | None = None,
        system: System | None = None,
        optimization_trial_id: str | None = None,
        optimization_observation_type: str | None = None,
        optimization_metadata: dict[str, JsonValue] | None = None,
        status: InitialRunStatus | None = None,
        input_record_count: int | None = None,
        dataset_id: str | None = None,
        dataset_query: DatasetQuery | None = None,
    ) -> EvaluationRunCreationResponse:
        return await self.beta._create_run_with_info(
            evaluation_slug,
            name=name,
            description=description,
            tags=tags,
            num_generations=num_generations,
            metadata=metadata,
            run_info=run_info,
            status=status,
            input_record_count=input_record_count,
            optimization_trial_id=optimization_trial_id,
            optimization_observation_type=optimization_observation_type,
            optimization_metadata=optimization_metadata,
            evaluators=[_to_evaluator_request(evaluator) for evaluator in evaluators],
            run_evaluators=[_to_run_evaluator_request(evaluator) for evaluator in run_evaluators or []],
            system=SystemRequest(name=system.name, params=system.params, kind=system.kind, spec=system.spec)
            if system is not None
            else None,
            dataset_id=dataset_id,
            dataset_query=dataset_query,
        )

    async def _upload_input_records(
        self,
        run_id: str,
        input_records: Sequence[EvaluationRunRecord],
        record_ids: Sequence[str],
        batch_size: int = 100,
        redaction: Redaction | None = None,
    ) -> None:
        for i in range(0, len(input_records), batch_size):
            batch_records = input_records[i : i + batch_size]
            batch_ids = record_ids[i : i + batch_size]
            await self.beta.upload_input_records(
                run_id,
                records=[
                    InputRecordRequest(
                        id=record_id,
                        input=(
                            await redaction.input_payload(record.input_record)
                            if redaction is not None
                            else serialize_for_json(dict(record.input_record))
                        ),
                        dataset_record_id=record.dataset_record_id,
                    )
                    for record_id, record in zip(batch_ids, batch_records, strict=True)
                ],
            )
            logger.debug(
                "Uploaded input records batch",
                run_id=run_id,
                batch_start=i,
                batch_size=len(batch_records),
                total=len(input_records),
            )

    @staticmethod
    def _validate_retry_config(
        run_response: EvaluationRunResponse,
        *,
        num_generations: int,
        evaluators: Sequence[Evaluator],
        run_evaluators: Sequence[RunEvaluator],
        system: System | None,
    ) -> None:
        if run_response.num_generations != num_generations:
            msg = (
                "Retry config mismatch: num_generations does not match the original run "
                f"(expected {run_response.num_generations}, received {num_generations})"
            )
            raise ValueError(msg)

        persisted_evaluators = {evaluator.name: evaluator.num_scores for evaluator in run_response.evaluators}
        retry_evaluators = {evaluator.name: evaluator.num_scores for evaluator in evaluators}
        if persisted_evaluators != retry_evaluators:
            msg = "Retry config mismatch: generation evaluators or num_scores do not match the original run"
            raise ValueError(msg)

        if run_evaluators:
            persisted_run_evaluator_names = {evaluator.name for evaluator in run_response.run_evaluators}
            retry_run_evaluator_names = {evaluator.name for evaluator in run_evaluators}
            if persisted_run_evaluator_names != retry_run_evaluator_names:
                msg = "Retry config mismatch: run evaluator names do not match the original run"
                raise ValueError(msg)

        if system is None and run_response.system is None:
            return
        if system is None or run_response.system is None:
            msg = "Retry config mismatch: system config does not match the original run"
            raise ValueError(msg)
        if run_response.system.name != system.name or run_response.system.params != system.params:
            msg = "Retry config mismatch: system config does not match the original run"
            raise ValueError(msg)
        if run_response.system.kind != system.kind:
            msg = "Retry config mismatch: the original run's system is not of this kind (custom system vs agent)"
            raise ValueError(msg)
        _validate_retry_agent(run_response.system.spec, system.spec)

    async def _select_retryable_records(
        self,
        run_id: str,
        dataset: Sequence[Mapping[str, Any]],
        redaction: Redaction | None = None,
    ) -> list[_RetrySelection]:
        selected_by_source_id: dict[str, _RetrySelection] = {}
        # The backend matches records by their input as the run stored it, so without the kept fields.
        inputs: list[JsonValue]
        if redaction is not None:
            inputs = list[JsonValue](await redaction.matching_inputs(dataset))
        else:
            inputs = [serialize_for_json(dict(input_record)) for input_record in dataset]

        for offset in range(0, len(inputs), RETRYABLE_SELECTION_BATCH_SIZE):
            batch = inputs[offset : offset + RETRYABLE_SELECTION_BATCH_SIZE]
            request = ListRetryableEvaluationRunRecordsRequest(
                records=[RetryableEvaluationRunRecordRequest(input=input_payload) for input_payload in batch]
            )
            response = await self._endpoints.list_retryable_records(run_id, request)

            for retryable_record in response.records:
                if retryable_record.index < 0 or retryable_record.index >= len(batch):
                    msg = "Retryable records response contained an out-of-range index"
                    raise ValueError(msg)

                global_index = offset + retryable_record.index
                existing = selected_by_source_id.get(retryable_record.source_input_record_id)
                if existing is not None and existing.global_index <= global_index:
                    continue
                selected_by_source_id[retryable_record.source_input_record_id] = _RetrySelection(
                    global_index=global_index,
                    source_input_record_id=retryable_record.source_input_record_id,
                )

        return sorted(selected_by_source_id.values(), key=lambda selection: selection.global_index)

    @staticmethod
    def _to_input_mapping(record: EvaluationRunRecordResponse) -> dict[str, Any]:
        if isinstance(record.input, Mapping):
            return dict(record.input)
        msg = "Hydrated evaluation run input records must be JSON objects"
        raise ValueError(msg)

    @classmethod
    def _to_local_run_record(cls, record: EvaluationRunRecordResponse) -> EvaluationRunRecord:
        input_record = cls._to_input_mapping(record)
        if record.output_record is None:
            return EvaluationRunRecord(input_record=input_record, dataset_record_id=record.dataset_record_id)

        return EvaluationRunRecord(
            input_record=input_record,
            dataset_record_id=record.dataset_record_id,
            metadata=record.output_record.metadata,
            statistics=record.output_record.statistics,
            generations=[
                Generation.model_validate(
                    {
                        "output": generation.output,
                        "scores": {
                            evaluator_name: [_Score.model_validate(score.model_dump()) for score in evaluator_scores]
                            for evaluator_name, evaluator_scores in generation.scores.items()
                        },
                        "statistics": generation.statistics,
                        "metadata": generation.metadata,
                        "status": generation.status,
                        "error": generation.error,
                    }
                )
                for generation in record.output_record.generations
            ],
        )

    async def _hydrate_repaired_run_records(self, run_id: str) -> list[EvaluationRunRecord]:
        records: list[EvaluationRunRecord] = []
        page = 1

        while True:
            response = await self.beta.list_records(run_id, page=page, page_size=RETRY_RECORDS_PAGE_SIZE)
            records.extend(self._to_local_run_record(record) for record in response.records.results)
            if len(records) >= response.records.count or response.records.next is None:
                return records
            page += 1

    async def _upload_redacted_run_scores(self, run_id: str, run: EvaluationRun, redaction: Redaction) -> None:
        if not run.run_scores:
            return
        run_response = await self.beta.get_run(run_id)
        run_evaluator_name_to_id = {evaluator.name: evaluator.id for evaluator in run_response.run_evaluators}
        await self.beta.upload_run_scores(
            run_id,
            scores=[
                await _run_score_request(run_evaluator_name_to_id[name], score, redaction, run.output_records)
                for name, score in run.run_scores.items()
                if name in run_evaluator_name_to_id
            ],
        )

    async def _recompute_run_scores(
        self,
        run_id: str,
        *,
        task: TaskFunction,
        evaluators: list[Evaluator],
        run_evaluators: list[RunEvaluator],
        num_generations: int,
        system: System | None,
    ) -> bool:
        refreshed_run = await self.beta.get_run(run_id)
        repaired_records = await self._hydrate_repaired_run_records(run_id)
        run_evaluator_name_to_id = {evaluator.name: evaluator.id for evaluator in refreshed_run.run_evaluators}

        hydrated_run = EvaluationRun(
            name=refreshed_run.name,
            description=refreshed_run.description,
            metadata=refreshed_run.metadata,
            tags=refreshed_run.tags,
            task=task,
            evaluators=evaluators,
            run_evaluators=run_evaluators,
            dataset=[record.input_record for record in repaired_records],
            num_generations=num_generations,
            system=system,
        )
        hydrated_run.output_records = repaired_records
        hydrated_run.statistics = refreshed_run.statistics

        await execute_run_evaluators_in_place(hydrated_run)
        if not hydrated_run.run_scores:
            return False

        await self.beta.upload_run_scores(
            run_id,
            scores=[
                RunScoreRequest(
                    evaluator_id=run_evaluator_name_to_id[name],
                    value=score.value,
                    rationale=score.rationale[:_MAX_RATIONALE_LENGTH] if score.rationale else score.rationale,
                    metadata=score.metadata,
                    metrics=_wire_metrics(score),
                    status=score.status,
                    error=score.error,
                )
                for name, score in hydrated_run.run_scores.items()
            ],
        )
        logger.debug("Recomputed run scores after retry", run_id=run_id, evaluators=list(hydrated_run.run_scores))
        return True

    def _build_run_url(
        self,
        project_slug: str | None,
        evaluation_slug: str,
        run_id: str,
        organization_id: str | None = None,
        workspace_id: str | None = None,
    ) -> str | None:
        # Released Harbor and Workflows plugins call this private builder: keep its signature until they read
        # ``run_url`` off the run responses instead.
        return build_run_url(
            self._api.console_base_url,
            project_slug,
            evaluation_slug,
            run_id,
            organization_id=organization_id,
            workspace_id=workspace_id,
        )

    def _build_run_url_from_refs(self, run: EvaluationRunWithRefsResponse) -> str | None:
        """The console URL of a run found by its ID alone (``rescore()``): the search gives its slugs."""
        return build_run_url_from_refs(self._api.console_base_url, run)

    def _build_optimization_url(
        self,
        project_slug: str | None,
        optimization_id: str,
        organization_id: str | None = None,
        workspace_id: str | None = None,
    ) -> str | None:
        console_base = self._api.console_base_url
        if console_base is None or project_slug is None:
            return None
        # Optimizations live at a top-level console route (not nested under the project).
        url = f"{console_base}/observability/optimizations/{optimization_id}"
        # Same shareContext gate as _build_run_url: the console redirects home unless BOTH ids
        # are present, so only append it when both are known.
        if organization_id and workspace_id:
            share_context = json.dumps(
                {"organizationId": organization_id, "workspaceId": workspace_id},
                separators=(",", ":"),
            )
            url += "?shareContext=" + urllib.parse.quote(share_context, safe="")
        return url

    async def _resolve_project_slug(self, project: Project | None) -> str:
        if project is None:
            project = Project(name=DEFAULT_PROJECT_NAME)
            logger.info("No project specified, using default project", name=DEFAULT_PROJECT_NAME)

        if project.slug is not None:
            if project.name is not None:
                logger.warning("Both 'name' and 'slug' provided for project, using 'slug'")
            return (await self._endpoints.get_project(project.slug)).slug

        assert project.name is not None
        request = GetOrCreateProjectRequest(name=project.name)
        status, response = await self._endpoints.get_or_create_project(request)
        if status == 201:
            logger.info("Created project", name=project.name, slug=response.slug)
        else:
            logger.info("Project already exists", name=project.name, slug=response.slug)
        return response.slug

    async def _resolve_evaluation_slug(
        self,
        project: Project | None,
        evaluation: Evaluation,
    ) -> tuple[str, str | None]:
        """Resolve the evaluation slug and project slug.

        Returns a tuple of (evaluation_slug, project_slug). The project_slug
        may be ``None`` when the evaluation is identified directly by slug.
        """
        if evaluation.slug is not None:
            if evaluation.name is not None:
                logger.warning("Both 'name' and 'slug' provided for evaluation, using 'slug'")
            if project is not None:
                logger.warning("project parameter is ignored when evaluation is identified by slug")
            return (await self.beta.get(evaluation.slug)).slug, None

        if evaluation.name is None:
            msg = "Evaluation must have either a 'name' or a 'slug'"
            raise ValueError(msg)
        project_slug = await self._resolve_project_slug(project)
        evaluation_response = await self.beta.get_or_create(evaluation.name, project_slug=project_slug)
        return evaluation_response.slug, project_slug

    async def add_dataset_records(
        self,
        dataset: Dataset,
        records: Sequence[DatasetRecordInput],
    ) -> list[str]:
        """Add records to an AI Studio dataset, ``Dataset(id=...)`` or ``Dataset(slug=...)``.

        Each record is the record's payload, the JSON object a run reads as its input record, or a
        ``CreateDatasetRecordRequest`` / ``DatasetRecord`` from ``mistralai.client.models`` to set its
        properties too. A ``DatasetRecord`` is copied: its payload and properties, under a new ID, as a
        direct input. A mapping is always the payload, even with ``payload`` and ``properties`` keys.
        Records are sent in batches of up to 100 records and 9 MB; each batch is added whole or
        not at all, and a batch retried after a lost response is not added twice. Returns the
        IDs of the new records, in order.
        """
        return await add_dataset_records(self._endpoints, dataset, records)

    async def retry_failed_records(
        self,
        *,
        run_id: str,
        dataset: Dataset | Sequence[Mapping[str, Any]],
        task: TaskFunction,
        evaluators: Sequence[Evaluator | EvaluatorGroup],
        run_evaluators: list[RunEvaluator] | None = None,
        num_generations: int = 1,
        record_metadata: RecordMetadataFunction | None = None,
        upload_batch_size: int = DEFAULT_UPLOAD_BATCH_SIZE,
        max_concurrency: int = DEFAULT_MAX_CONCURRENCY,
        system: System | AgentSystem | None = None,
        redaction: Redaction | None = None,
    ) -> RetryFailedRecordsResult:
        """Run the failed records of ``run_id`` again and patch them into that run.

        ``dataset`` takes the same values as ``run()``: the inline records, or the Studio
        ``Dataset(id=...)`` / ``Dataset(slug=...)`` the run used, loaded the way ``run()`` loads it.

        A run that kept fields local keeps them local on retry: the fields it recorded are left out
        again. A run made with a ``Redaction`` subclass needs that subclass back in ``redaction``, since
        AI Studio does not store its ``redact_text``. Run scores are not recomputed for such a run:
        AI Studio does not hold the fields its run evaluators read.
        """
        retry_run_evaluators = run_evaluators or []
        check_evaluator_scorers(evaluators)
        flat_evaluators, _ = expand_evaluator_groups(evaluators)
        evaluators = list(evaluators)
        # A Studio dataset is loaded once the run and the retry config are checked, as run() does.
        inline_records = None if isinstance(dataset, Dataset) else list(dataset)
        # Retrying an agent run re-runs the agent: pass the same AgentSystem as the original run.
        agent: Any = None
        if isinstance(system, AgentSystem):
            require_context_task(task)
            resolved_agent = await system.resolve(control_plane=self._control_plane())
            system, agent = resolved_agent.system, resolved_agent.agent
        EvaluationRun(
            task=task,
            evaluators=evaluators,
            run_evaluators=retry_run_evaluators,
            dataset=inline_records or [],
            num_generations=num_generations,
            system=system,
        )

        run_response = await self.beta.get_run(run_id)
        self._validate_retry_config(
            run_response,
            num_generations=num_generations,
            evaluators=flat_evaluators,
            run_evaluators=retry_run_evaluators,
            system=system,
        )
        # Same loading and order as run(): the backend matches the failed records by their input.
        if inline_records is not None:
            source_records = [EvaluationRunRecord(input_record=record) for record in inline_records]
        else:
            source_records = list((await resolve_dataset(self.client, dataset)).records)
        dataset_records = [record.input_record for record in source_records]
        redaction = _retry_redaction((run_response.run_info or {}).get(keys.REDACTION), redaction)

        selections = await self._select_retryable_records(run_id, dataset_records, redaction)
        if not selections:
            logger.info("No retryable records found", run_id=run_id)
            return RetryFailedRecordsResult(
                run_id=run_id,
                retried_count=0,
                patched_count=0,
                run_scores_recomputed=False,
            )

        selected_dataset = [dataset_records[selection.global_index] for selection in selections]
        # Keeps each record's link to its dataset record, when the dataset is an AI Studio one.
        selected_records = [
            EvaluationRunRecord(
                input_record=selected_dataset[position],
                dataset_record_id=source_records[selection.global_index].dataset_record_id,
            )
            for position, selection in enumerate(selections)
        ]
        selected_source_input_record_ids = [selection.source_input_record_id for selection in selections]

        retry_run = EvaluationRun(
            name=run_response.name,
            description=run_response.description,
            metadata=run_response.metadata,
            tags=run_response.tags,
            task=task,
            evaluators=evaluators,
            run_evaluators=[],
            dataset=selected_dataset,
            output_records=selected_records,
            num_generations=num_generations,
            system=system,
            agent=agent,
        )
        evaluator_name_to_id = {evaluator.name: evaluator.id for evaluator in run_response.evaluators}

        if upload_batch_size < 1:
            msg = "upload_batch_size must be at least 1"
            raise ValueError(msg)

        uploader = _StreamingUploader(
            endpoints=self._endpoints,
            run_id=run_id,
            record_ids=selected_source_input_record_ids,
            evaluator_name_to_id=evaluator_name_to_id,
            batch_size=upload_batch_size,
            upload_records=self._endpoints.patch_failed_output_records,
            # This conflict means some records in the batch are no longer failed: our own lost
            # write, or a concurrent retry from another client. It is only accepted after an
            # unknown outcome, which keeps the second case to a narrow window.
            conflict_error_code=RETRY_CONFLICT_ERROR_CODE,
            log_event="Patched failed output records batch",
            redaction=redaction,
        )
        await _execute_then_flush(
            execute_evaluation_in_place(
                retry_run,
                on_record_complete=uploader.callback(),
                max_concurrency=max_concurrency,
                # A patched record replaces the failed one whole, its metadata included.
                record_metadata=record_metadata,
            ),
            uploader,
        )

        run_scores_recomputed = False
        if retry_run_evaluators and redaction is not None:
            logger.warning(
                "Run scores not recomputed: AI Studio does not hold the fields this run kept local",
                run_id=run_id,
            )
        elif retry_run_evaluators:
            run_scores_recomputed = await self._recompute_run_scores(
                run_id,
                task=task,
                evaluators=flat_evaluators,
                run_evaluators=retry_run_evaluators,
                num_generations=num_generations,
                system=system,
            )

        return RetryFailedRecordsResult(
            run_id=run_id,
            retried_count=len(selections),
            patched_count=uploader.uploaded_record_count,
            run_scores_recomputed=run_scores_recomputed,
            records=dict(zip(selected_source_input_record_ids, retry_run.output_records, strict=True)),
        )

    async def _records_to_retry_in_place(self, run: EvaluationRun) -> tuple[list[int], list[str]]:
        """The indices in ``run`` of the records to retry, and the backend ID of each (none for a local run)."""
        if run.run_id is None:
            return run._failed_record_indices(), []
        if run._redaction is not None or len(run._record_ids) == len(run.output_records):
            # The backend matches records by input, so it cannot tell apart records with the same input
            # (or differing only by fields kept local) and could pair a failed one with a healthy twin,
            # whose generations the retry would keep. This run knows the ID it gave each record.
            indices = run._failed_record_indices()
            return indices, [run._record_ids[index] for index in indices]
        selections = await self._select_retryable_records(run.run_id, run.dataset)
        return (
            [selection.global_index for selection in selections],
            [selection.source_input_record_id for selection in selections],
        )

    async def _retry_failed_records_in_place(
        self,
        run: EvaluationRun,
        *,
        max_concurrency: int = DEFAULT_MAX_CONCURRENCY,
        upload_batch_size: int = DEFAULT_UPLOAD_BATCH_SIZE,
        on_record: OnRecordComplete | None = None,
    ) -> int:
        """Run the failed records of a just-finished ``run`` once more, and put their results in ``run``.

        A record keeps its successful generations: a generation whose task failed runs again, and one where
        only a score failed is scored again. A record missing generations runs again whole.

        A saved run is patched like ``retry_failed_records()`` does, with the records the backend selects;
        a local run retries the records ``run.failed_record_count`` counts. Returns how many were retried.
        ``on_record`` is called with each retried record and its index in ``run``.
        """
        indices, source_input_record_ids = await self._records_to_retry_in_place(run)
        if not indices:
            return 0

        retry_run = EvaluationRun(
            name=run.name,
            metadata=run.metadata,
            tags=run.tags,
            task=run.task,
            evaluators=run.evaluators,
            evaluator_groups=run.evaluator_groups,
            run_evaluators=[],
            dataset=[run.dataset[index] for index in indices],
            output_records=[
                EvaluationRunRecord(
                    input_record=run.dataset[index],
                    dataset_record_id=run.output_records[index].dataset_record_id,
                    # Copies: a rescore leaves the generations of ``run`` as they were until the retry is done.
                    generations=[
                        generation.model_copy(
                            update={"scores": dict(generation.scores), "statistics": dict(generation.statistics)}
                        )
                        for generation in run.output_records[index].generations
                    ],
                )
                for index in indices
            ],
            num_generations=run.num_generations,
            system=run.system,
            agent=run.agent,
        )
        uploader = None
        if run.run_id is not None:
            run_response = await self.beta.get_run(run.run_id)
            uploader = _StreamingUploader(
                endpoints=self._endpoints,
                run_id=run.run_id,
                record_ids=source_input_record_ids,
                evaluator_name_to_id={evaluator.name: evaluator.id for evaluator in run_response.evaluators},
                batch_size=upload_batch_size,
                upload_records=self._endpoints.patch_failed_output_records,
                conflict_error_code=RETRY_CONFLICT_ERROR_CODE,
                log_event="Patched failed output records batch",
                redaction=run._redaction,
            )
        on_retried_record: OnRecordComplete | None = None
        if on_record is not None:
            report_record = on_record

            async def on_retried_record(retry_index: int, record: EvaluationRunRecord) -> None:
                await report_record(indices[retry_index], record)

        await _execute_then_flush(
            retry_records_in_place(
                retry_run,
                on_record_complete=_then(uploader.callback() if uploader is not None else None, on_retried_record),
                max_concurrency=max_concurrency,
            ),
            uploader,
        )

        for retried, index in zip(retry_run.output_records, indices, strict=True):
            run.output_records[index] = retried
        refresh_run_statistics(run)
        if run.run_evaluators:
            if run.run_id is not None and run._redaction is not None:
                # AI Studio holds the records without the fields kept local: score the run's own records.
                await execute_run_evaluators_in_place(run)
                await self._upload_redacted_run_scores(run.run_id, run, run._redaction)
            elif run.run_id is not None:
                await self._recompute_run_scores(
                    run.run_id,
                    task=run.task,
                    evaluators=run.evaluators,
                    run_evaluators=run.run_evaluators,
                    num_generations=run.num_generations,
                    system=run.system,
                )
            else:
                await execute_run_evaluators_in_place(run)
        return len(indices)

    async def _hydrate_run_records_for_scoring(
        self, run_id: str
    ) -> tuple[list[EvaluationRunRecord], list[list[str | None]]]:
        """Hydrate persisted records with their generation outputs (no scores) plus the aligned
        generation ids, so rescore can score outputs and target the resulting scores by generation.
        """
        records: list[EvaluationRunRecord] = []
        generation_ids: list[list[str | None]] = []
        page = 1

        while True:
            response = await self.beta.list_records(run_id, page=page, page_size=RETRY_RECORDS_PAGE_SIZE)
            for record in response.records.results:
                input_record = self._to_input_mapping(record)
                local_generations: list[Generation] = []
                record_generation_ids: list[str | None] = []
                metadata: dict[str, JsonValue] = {}
                if record.output_record is not None:
                    metadata = record.output_record.metadata
                    for generation in record.output_record.generations:
                        local_generations.append(
                            Generation.model_validate(
                                {
                                    "output": generation.output,
                                    "status": generation.status,
                                    "error": generation.error,
                                    "metadata": generation.metadata,
                                }
                            )
                        )
                        record_generation_ids.append(generation.id)
                records.append(
                    EvaluationRunRecord(input_record=input_record, metadata=metadata, generations=local_generations)
                )
                generation_ids.append(record_generation_ids)
            if len(records) >= response.records.count or response.records.next is None:
                return records, generation_ids
            page += 1

    async def _upload_generation_scores(
        self,
        run_id: str,
        scoring_run: EvaluationRun,
        generation_ids: list[list[str | None]],
        evaluator_name_to_id: dict[str, str],
        batch_size: int,
    ) -> int:
        if batch_size < 1:
            msg = "upload_batch_size must be at least 1"
            raise ValueError(msg)

        patches: list[GenerationScoresPatch] = []
        for record, record_generation_ids in zip(scoring_run.output_records, generation_ids, strict=True):
            for generation, generation_id in zip(record.generations, record_generation_ids, strict=True):
                if generation_id is None:
                    continue
                scores = [
                    ScoreRequest(
                        evaluator_id=evaluator_name_to_id[evaluator_name],
                        value=score.value,
                        rationale=score.rationale[:_MAX_RATIONALE_LENGTH] if score.rationale else score.rationale,
                        metadata=score.metadata,
                        status=score.status,
                        error=score.error,
                    )
                    for evaluator_name, evaluator_scores in generation.scores.items()
                    if evaluator_name in evaluator_name_to_id
                    for score in evaluator_scores
                ]
                if scores:
                    patches.append(GenerationScoresPatch(generation_id=generation_id, scores=scores))

        scored_generation_count = 0
        for i in range(0, len(patches), batch_size):
            chunk = patches[i : i + batch_size]
            await self.beta.replace_generation_scores(run_id, generations=chunk)
            scored_generation_count += len(chunk)
            logger.debug("Uploaded generation scores batch", run_id=run_id, batch_size=len(chunk))
        return scored_generation_count

    async def _rescore_generations(
        self,
        run_id: str,
        evaluators: Sequence[Evaluator | EvaluatorGroup],
        evaluator_name_to_id: dict[str, str],
        *,
        metadata: dict[str, JsonValue],
        system: System | None,
        num_generations: int,
        upload_batch_size: int,
        max_concurrency: int,
    ) -> int:
        records, generation_ids = await self._hydrate_run_records_for_scoring(run_id)
        scoring_run = EvaluationRun(
            task=_rescore_task_placeholder,
            metadata=metadata,
            evaluators=list(evaluators),
            run_evaluators=[],
            dataset=[record.input_record for record in records],
            num_generations=num_generations,
            system=system,
        )
        scoring_run.output_records = records
        await execute_scoring_in_place(scoring_run, max_concurrency=max_concurrency)
        return await self._upload_generation_scores(
            run_id, scoring_run, generation_ids, evaluator_name_to_id, upload_batch_size
        )

    async def _rescore_run_evaluators(
        self,
        run_id: str,
        run_evaluators: list[RunEvaluator],
        run_evaluator_name_to_id: dict[str, str],
        *,
        system: System | None,
        num_generations: int,
    ) -> list[str]:
        # Re-hydrate after the generation scores were persisted so run evaluators aggregate the
        # authoritative scores (the persisted run is the source of truth).
        refreshed_run = await self.beta.get_run(run_id)
        repaired_records = await self._hydrate_repaired_run_records(run_id)
        hydrated_run = EvaluationRun(
            name=refreshed_run.name,
            description=refreshed_run.description,
            metadata=refreshed_run.metadata,
            tags=refreshed_run.tags,
            task=_rescore_task_placeholder,
            evaluators=[],
            run_evaluators=run_evaluators,
            dataset=[record.input_record for record in repaired_records],
            num_generations=num_generations,
            system=system,
        )
        hydrated_run.output_records = repaired_records
        hydrated_run.statistics = refreshed_run.statistics

        await execute_run_evaluators_in_place(hydrated_run)
        if not hydrated_run.run_scores:
            return []

        await self.beta.upload_run_scores(
            run_id,
            scores=[
                RunScoreRequest(
                    evaluator_id=run_evaluator_name_to_id[name],
                    value=score.value,
                    rationale=score.rationale[:_MAX_RATIONALE_LENGTH] if score.rationale else score.rationale,
                    metadata=score.metadata,
                    metrics=_wire_metrics(score),
                    status=score.status,
                    error=score.error,
                )
                for name, score in hydrated_run.run_scores.items()
                if name in run_evaluator_name_to_id
            ],
        )
        return list(hydrated_run.run_scores.keys())

    @staticmethod
    def _validate_rescore_evaluators(evaluators: list[Evaluator], run_evaluators: list[RunEvaluator]) -> None:
        names = [evaluator.name for evaluator in evaluators] + [evaluator.name for evaluator in run_evaluators]
        if len(names) != len(set(names)):
            msg = "Evaluator names must be unique across evaluators and run_evaluators"
            raise ValueError(msg)

    async def rescore(
        self,
        *,
        run_id: str,
        evaluators: Sequence[Evaluator | EvaluatorGroup] | None = None,
        run_evaluators: list[RunEvaluator] | None = None,
        upload_batch_size: int = DEFAULT_UPLOAD_BATCH_SIZE,
        max_concurrency: int = DEFAULT_MAX_CONCURRENCY,
    ) -> RescoreResult:
        """Score a persisted run's outputs without re-running the task.

        The persisted run is the source of truth: ``rescore`` fetches the run and its records, runs the
        supplied generation ``evaluators`` against the persisted generations, persists the resulting
        scores, then runs the supplied ``run_evaluators`` over the re-hydrated (now updated) records.

        Patch semantics: only the supplied evaluators change. An unknown evaluator name is added; a known
        one is replaced (definition + complete score set). If generation scores change while one or more
        persisted run-evaluator scores are not recomputed in the same call, a ``StaleRunEvaluatorWarning``
        is emitted and those names are returned in ``potentially_stale_run_evaluators``.
        """
        if not run_id:
            msg = "rescore requires a non-empty run_id"
            raise ValueError(msg)

        # A group is rescored as a whole: its evaluators have no scorer of their own, so passing one
        # alone is rejected by ``check_evaluator_scorers``.
        scoring_evaluators = list(evaluators or [])
        check_evaluator_scorers(scoring_evaluators)
        generation_evaluators, _ = expand_evaluator_groups(scoring_evaluators)
        supplied_run_evaluators = list(run_evaluators or [])
        if not generation_evaluators and not supplied_run_evaluators:
            msg = "rescore requires at least one of 'evaluators' or 'run_evaluators'"
            raise ValueError(msg)
        self._validate_rescore_evaluators(generation_evaluators, supplied_run_evaluators)

        persisted_run = await self.beta.get_run(run_id)
        num_generations = persisted_run.num_generations or 1
        system = (
            System(
                name=persisted_run.system.name,
                params=persisted_run.system.params,
                kind=persisted_run.system.kind,
                spec=persisted_run.system.spec,
            )
            if persisted_run.system is not None
            else None
        )

        # Register the add/replace evaluator definitions first, then read back the authoritative ids.
        updated_run = await self.beta.add_evaluators(
            run_id,
            evaluators=[
                _with_resolved_pass_k(_to_evaluator_request(evaluator), num_generations)
                for evaluator in generation_evaluators
            ],
            run_evaluators=[_to_run_evaluator_request(evaluator) for evaluator in supplied_run_evaluators],
        )
        evaluator_name_to_id = {evaluator.name: evaluator.id for evaluator in updated_run.evaluators}
        run_evaluator_name_to_id = {evaluator.name: evaluator.id for evaluator in updated_run.run_evaluators}

        scored_generation_count = 0
        if generation_evaluators:
            scored_generation_count = await self._rescore_generations(
                run_id,
                scoring_evaluators,
                evaluator_name_to_id,
                metadata=persisted_run.metadata,
                system=system,
                num_generations=num_generations,
                upload_batch_size=upload_batch_size,
                max_concurrency=max_concurrency,
            )

        # Warn about persisted run-evaluator scores that may be stale because generation scores changed
        # but the caller did not recompute them. The dependency of a run evaluator on generation scores
        # is opaque, so this is surfaced rather than resolved automatically.
        supplied_run_evaluator_names = {evaluator.name for evaluator in supplied_run_evaluators}
        potentially_stale_run_evaluators = (
            [name for name in persisted_run.run_scores if name not in supplied_run_evaluator_names]
            if generation_evaluators
            else []
        )
        if potentially_stale_run_evaluators:
            changed = ", ".join(f"`{evaluator.name}`" for evaluator in generation_evaluators)
            stale = ", ".join(f"`{name}`" for name in potentially_stale_run_evaluators)
            warnings.warn(
                StaleRunEvaluatorWarning(
                    f"Rescoring generation evaluators ({changed}) may make persisted run-evaluator scores "
                    f"stale. The following run evaluators were not recomputed: {stale}. Pass them through "
                    "run_evaluators= to recompute them."
                ),
                stacklevel=2,
            )

        run_scores_recomputed: list[str] = []
        if supplied_run_evaluators:
            run_scores_recomputed = await self._rescore_run_evaluators(
                run_id,
                supplied_run_evaluators,
                run_evaluator_name_to_id,
                system=system,
                num_generations=num_generations,
            )

        # Every score is persisted, so AI Studio's verdict now covers the new scores. Best-effort: a failed
        # read only leaves the verdict and the link out.
        rescored_run: EvaluationRunWithRefsResponse | None = None
        try:
            rescored_run = await self._endpoints.get_run_with_refs(run_id)
        except Exception as e:
            logger.warning("Failed to read the rescored run", run_id=run_id, error=str(e))
        if rescored_run is None:
            return RescoreResult(
                run_id=run_id,
                scored_generation_count=scored_generation_count,
                run_scores_recomputed=run_scores_recomputed,
                potentially_stale_run_evaluators=potentially_stale_run_evaluators,
            )

        return RescoreResult(
            run_id=run_id,
            run_url=self._build_run_url_from_refs(rescored_run),
            passed=rescored_run.passed,
            goal_results=rescored_run.goal_results,
            scored_generation_count=scored_generation_count,
            run_scores_recomputed=run_scores_recomputed,
            potentially_stale_run_evaluators=potentially_stale_run_evaluators,
        )

    async def _send_run_heartbeat(
        self,
        run_id: str,
        progress: RunProgressSnapshot | None,
    ) -> bool:
        """Send one best-effort running heartbeat; return True if the run went terminal server-side."""
        try:
            ack = await self.beta.update_run(run_id, status="running", progress=progress)
            return ack.status is not None and ack.status != "running"
        except Exception as e:  # noqa: BLE001 - best-effort liveness, never fail the run
            logger.debug("Run heartbeat failed", run_id=run_id, error=str(e))
            return False

    @contextlib.asynccontextmanager
    async def _heartbeat_pulse(
        self,
        run_id: str,
        *,
        progress_tracker: RunProgressTracker | None = None,
    ) -> AsyncIterator[None]:
        """Beat the run's liveness while the wrapped execution runs.

        Re-sends status="running" every interval (the PATCH refreshes last_heartbeat_at server-side, no
        dedicated endpoint) and coalesces extra progress snapshots when active_records changes (at most
        every 5s, with a short initial debounce so the first in-flight wave shows up promptly in Studio).
        Best-effort throughout, and stops itself if the run went terminal server-side (e.g. reaped).
        """
        stop = asyncio.Event()
        changed = asyncio.Event()
        interval = _run_heartbeat_interval_seconds()
        min_progress_gap = min(_PROGRESS_HEARTBEAT_MIN_INTERVAL_SECONDS, interval)
        first_debounce = min(_PROGRESS_HEARTBEAT_FIRST_DEBOUNCE_SECONDS, interval)

        if progress_tracker is not None:
            progress_tracker.set_on_active_change(changed.set)

        async def _beat() -> None:
            sent_active = False
            while True:
                changed.clear()
                progress = progress_tracker.snapshot() if progress_tracker is not None else None
                if progress is not None and progress.active_records:
                    sent_active = True
                if await self._send_run_heartbeat(run_id, progress):
                    return
                last_beat_at = time.monotonic()

                if await _wait_for_heartbeat_trigger(stop, changed, interval):
                    return
                if not changed.is_set():
                    continue
                gap = first_debounce if not sent_active else min_progress_gap
                if await _wait_until_stopped(stop, gap - (time.monotonic() - last_beat_at)):
                    return

        task = asyncio.create_task(_beat())
        try:
            yield
        finally:
            if progress_tracker is not None:
                progress_tracker.set_on_active_change(None)
            stop.set()
            task.cancel()
            with contextlib.suppress(BaseException):
                await task

    async def _mark_run_status(
        self,
        run_id: str,
        status: RunStatusUpdate,
        evaluation_run: EvaluationRun,
        *,
        status_reason: str | None = None,
    ) -> None:
        """Best-effort terminal run transition, with retries (mirrors the optimization finalize).

        A lost finalize is what strands a run as `running` until the reaper cancels it, so the idempotent
        PATCH is retried a few times; callers keep the heartbeat alive until this returns. A final failure
        (e.g. an older backend that ignores run status) is logged, never raised, so it can't mask a real
        error or fail a successful run.
        """
        for attempt in range(1, _RUN_FINALIZE_MAX_ATTEMPTS + 1):
            try:
                response = await self.beta.update_run(run_id, status=status, status_reason=status_reason)
                evaluation_run.status = status
                # The PATCH returns the finalized run: keep its verdict so callers need no get_run().
                evaluation_run.passed = response.passed
                evaluation_run.goal_results = response.goal_results
                return
            except Exception as e:
                if attempt >= _RUN_FINALIZE_MAX_ATTEMPTS:
                    logger.warning(
                        "Failed to update run status", run_id=run_id, status=status, error=str(e), attempts=attempt
                    )
                    return
                await asyncio.sleep(_RUN_FINALIZE_RETRY_BACKOFF_SECONDS * attempt)

    async def _execute_and_upload(
        self,
        evaluation_run: EvaluationRun,
        *,
        run_id: str,
        record_ids: list[str],
        evaluator_name_to_id: dict[str, str],
        run_evaluator_name_to_id: dict[str, str],
        upload_batch_size: int,
        max_concurrency: int,
        record_metadata: RecordMetadataFunction | None,
        metadata_callback: RunMetadataFunction | None,
        on_record: OnRecordComplete | None = None,
        progress_tracker: RunProgressTracker | None = None,
    ) -> None:
        """Upload the dataset, execute the task + scorers (streaming results), finalize backend
        statistics, and upload run-level scores. Raises on any fatal failure so the caller can mark
        the run failed. ``on_record`` is called with each case once it is queued for upload."""
        redaction = evaluation_run._redaction
        await self._upload_input_records(run_id, evaluation_run.output_records, record_ids, redaction=redaction)

        uploader = _StreamingUploader(
            endpoints=self._endpoints,
            run_id=run_id,
            record_ids=record_ids,
            evaluator_name_to_id=evaluator_name_to_id,
            batch_size=upload_batch_size,
            redaction=redaction,
        )
        await _execute_then_flush(
            execute_evaluation_in_place(
                evaluation_run,
                on_record_complete=_then(uploader.callback(), on_record),
                max_concurrency=max_concurrency,
                record_metadata=record_metadata,
                progress_tracker=progress_tracker,
            ),
            uploader,
        )

        # Finalize backend statistics from the persisted raw scores: exact percentiles, and rows for
        # explicitly-declared evaluators even when every score was null/failed (so e.g. a declared
        # `count` goal is still evaluated). Idempotent; the streaming path kept mergeable stats live.
        await self.beta.recompute_run_statistics(run_id)

        if evaluation_run.run_scores:
            await self.beta.upload_run_scores(
                run_id,
                scores=[
                    await _run_score_request(
                        run_evaluator_name_to_id[name], score, redaction, evaluation_run.output_records
                    )
                    for name, score in evaluation_run.run_scores.items()
                    if name in run_evaluator_name_to_id
                ],
            )
            logger.debug("Uploaded run scores", run_id=run_id, evaluators=list(evaluation_run.run_scores.keys()))

        if metadata_callback is not None:
            resolved = await resolve_run_metadata(evaluation_run, metadata_callback)
            # The callback reads every record: what it derives is masked like a run score's metadata.
            resolved = await _redacted_run_metadata(resolved, redaction, evaluation_run.output_records)
            # Best-effort: the run already completed and uploaded successfully, so a failure to
            # patch opt-in derived metadata should warn, not fail the whole run.
            try:
                await self.beta.update_run(run_id, metadata=resolved)
                logger.debug("Patched run metadata", run_id=run_id, keys=list(resolved.keys()))
            except Exception as e:
                logger.warning("Failed to patch run metadata", run_id=run_id, error=str(e))

    async def compare(
        self,
        *,
        baseline: str | EvaluationRun | EvaluationRunResponse,
        candidates: Sequence[str | EvaluationRun | EvaluationRunResponse],
    ) -> ComparisonReport:
        """Compare candidate runs to a baseline run of the same evaluation. Reads only: no run is launched.

        Each run is given as its id, the ``EvaluationRun`` returned by ``run()``, or an ``EvaluationRunResponse``.
        The evaluation is the baseline's. Per candidate, the report gives a verdict per metric on the records both
        runs share (``better`` or ``worse`` only when a paired test supports it) and the CI gate
        (``pass``, ``fail``, ``inconclusive``): read it with ``to_markdown()``, check it with ``raise_for_gate()``, or
        read the record pairs behind a candidate with ``await report.records(candidate)``.

        Raises ``EvaluationRunNotInEvaluationError`` when a candidate is in another evaluation (or not visible).
        """
        if isinstance(candidates, str):
            msg = "compare() candidates must be a list of runs, not a single run id: use candidates=[...]"
            raise TypeError(msg)
        baseline_id = _compared_run_id(baseline)
        candidate_ids = [_compared_run_id(candidate) for candidate in candidates]
        _validate_compared_runs(baseline_id, candidate_ids)

        location = await self._endpoints.find_run_location(baseline_id)
        if location is None:
            msg = f"Baseline run '{baseline_id}' was not found"
            raise ObservabilityAPIError(msg, status_code=404, error_code="EVALUATION_RUN_NOT_FOUND")
        evaluation_slug, project_slug = location

        try:
            response = await self._endpoints.compare_runs(evaluation_slug, baseline_id, candidate_ids)
        except ObservabilityAPIError as error:
            typed_error = _typed_comparison_error(error, evaluation_slug)
            if typed_error is None:
                raise
            raise typed_error from error

        url = self._build_comparison_url(
            project_slug,
            evaluation_slug,
            [baseline_id, *candidate_ids],
            organization_id=_optional_str(response.get("organization_id")),
            workspace_id=_optional_str(response.get("workspace_id")),
        )
        report = ComparisonReport.model_validate({**response, "url": url})
        report._records_reader = functools.partial(self._compared_records, evaluation_slug, baseline_id)
        return report

    async def _compared_records(
        self,
        evaluation_slug: str,
        baseline_id: str,
        candidate_id: str,
        change: ComparedRecordsChange | None,
        evaluator: str | None,
        order_by: str | None,
        limit: int | None,
    ) -> ComparedRecords:
        request: dict[str, Any] = {"baseline_run_id": baseline_id, "candidate_run_id": candidate_id}
        if change is not None:
            request["change"] = change
        if evaluator is not None:
            request["evaluator"] = evaluator
        if order_by is not None:
            # Biggest drop first: the per-record avg delta (candidate minus baseline), ascending.
            request["sort"] = {"evaluator": order_by, "statistic": "avg", "by": "delta", "order": "asc"}
        pairs: list[Any] = []
        page = 1
        version: str | None = None
        while True:
            page_request = request if version is None else {**request, "version": version}
            try:
                response = await self._endpoints.compare_records(
                    evaluation_slug, page_request, page=page, page_size=_RECORD_PAIRS_PAGE_SIZE
                )
            except ObservabilityAPIError as error:
                typed_error = _typed_comparison_error(error, evaluation_slug)
                if typed_error is None:
                    raise
                raise typed_error from error
            # Every next page reads the same state of both runs: the API refuses it if a run changed meanwhile.
            version = response["version"]
            page_pairs = response["pairs"]
            pairs.extend(page_pairs["results"])
            if (limit is not None and len(pairs) >= limit) or not page_pairs.get("next"):
                break
            page += 1
        return ComparedRecords.model_validate({**response, "pairs": pairs[:limit]})

    def _build_comparison_url(
        self,
        project_slug: str,
        evaluation_slug: str,
        run_ids: list[str],
        organization_id: str | None = None,
        workspace_id: str | None = None,
    ) -> str | None:
        console_base = self._api.console_base_url
        if console_base is None:
            return None
        # Run ids are UUIDs: the comma-separated list needs no escaping, and stays readable.
        url = (
            f"{console_base}/observability/projects/{project_slug}/evaluations/{evaluation_slug}"
            f"?compare={','.join(urllib.parse.quote(run_id, safe='') for run_id in run_ids)}"
        )
        # Same shareContext gate as _build_run_url: the console needs both ids.
        if organization_id and workspace_id:
            share_context = json.dumps(
                {"organizationId": organization_id, "workspaceId": workspace_id},
                separators=(",", ":"),
            )
            url += "&shareContext=" + urllib.parse.quote(share_context, safe="")
        return url

    async def run(
        self,
        *,
        # ``ResolvedDataset`` is internal: optimize() resolves a Studio dataset once and hands each
        # candidate its already-resolved subset.
        dataset: Dataset | ResolvedDataset | Sequence[Mapping[str, Any]],
        task: TaskFunction,
        evaluators: Sequence[Evaluator | EvaluatorGroup],
        run_evaluators: list[RunEvaluator] | None = None,
        name: str | None = None,
        project: Project | None = None,
        evaluation: Evaluation | None = None,
        local: bool = False,
        redaction: Redaction | None = None,
        tags: list[str] | None = None,
        num_generations: int = 1,
        description: str | None = None,
        metadata: MetadataInput | None = None,
        record_metadata: RecordMetadataFunction | None = None,
        upload_batch_size: int = DEFAULT_UPLOAD_BATCH_SIZE,
        max_concurrency: int = DEFAULT_MAX_CONCURRENCY,
        system: System | AgentSystem | None = None,
        optimization: dict[str, JsonValue] | None = None,
        optimization_trial_id: str | None = None,
        optimization_observation_type: str | None = None,
        optimization_metadata: dict[str, JsonValue] | None = None,
        git: GitCapture | None = None,
        host_info: bool | None = None,
        callbacks: CallbacksInput = None,
        _code_context: CodeContext | None = None,
        # optimize() hands each candidate run its callbacks, with the trial filled in.
        _run_callbacks: _RunCallbacks | None = None,
    ) -> EvaluationRun:
        """Run ``task`` over ``dataset``, score it with ``evaluators`` and record the run in AI Studio.

        ``callbacks`` takes an :class:`~mistralai.evaluations.callbacks.EvaluationCallback` or a list of
        them, called when the run starts (``on_run_start``), as each case is scored (``on_record``),
        when it ends (``on_run_end``) and when it fails (``on_error``). A callback that raises logs a
        warning and the run goes on.

        ``git`` sets what the run records about the code it ran, in ``run_info["git"]``: ``"commit"``
        (the default) the commit, branch, tag, dirty flag, number of changed files, remote URL
        (without credentials), commit message's first line, commit time and author; ``"diff"`` the
        same plus the uncommitted changes of tracked files (``git diff HEAD``, files named like
        secrets left out, capped like a trial diff); ``"off"`` nothing. ``host_info`` records the
        hostname, OS user and command line (secret-looking option values masked) in
        ``run_info["host_info"]``; on by default. ``MISTRAL_EVALUATIONS_CAPTURE=off`` turns both off
        when the arguments are not given. Capture is local (``git`` subprocesses, no network) and
        never fails a run.

        ``redaction`` keeps fields on this machine: ``Redaction(input=["email"])`` records the run
        without the ``email`` of any record, while the task and the scorers still read it. Score
        rationales then stay local too, unless ``rationales=True``. See ``Redaction``.
        """
        check_evaluator_scorers(evaluators)
        run_callbacks = _run_callbacks or _RunCallbacks(_Callbacks.of(callbacks))
        git_mode = resolve_git_capture(git)
        is_local = _resolve_local_mode(local=local, evaluation=evaluation, project=project)
        # An agent becomes the system the run records + the agent the task runs (``ctx.agent``).
        agent: Any = None
        if isinstance(system, AgentSystem):
            require_context_task(task)
            resolved_agent = await system.resolve(control_plane=None if is_local else self._control_plane())
            system, agent = resolved_agent.system, resolved_agent.agent

        # ``metadata`` may be a static dict (finalized at run creation) or a callback
        # resolved at end of run from the aggregated results (see ``resolve_run_metadata``).
        if callable(metadata):
            metadata_callback: RunMetadataFunction | None = metadata
            run_metadata: dict[str, JsonValue] = {}
        else:
            metadata_callback = None
            run_metadata = dict(metadata) if metadata else {}

        # Validate the run configuration before a managed dataset can trigger remote pagination.
        run_config = _EvaluationRunConfig(
            name=name,
            description=description,
            metadata=run_metadata,
            dataset_id=dataset.id if isinstance(dataset, Dataset) else None,
            task=task,
            tags=tags or [],
            evaluators=list(evaluators),
            run_evaluators=run_evaluators or [],
            num_generations=num_generations,
            system=system,
        )
        resolved_dataset = await resolve_dataset(self.client, dataset)
        run_config.dataset_id = resolved_dataset.dataset_id

        evaluation_run = EvaluationRun(
            **run_config.model_dump(),
            dataset=resolved_dataset.payloads,
            output_records=list(resolved_dataset.records),
            agent=agent,
        )
        _set_redaction(evaluation_run, redaction)

        if is_local:
            await _run_locally(
                evaluation_run,
                run_callbacks,
                max_concurrency=max_concurrency,
                record_metadata=record_metadata,
                metadata_callback=metadata_callback,
            )
            return evaluation_run

        assert evaluation is not None
        resolved_slug, project_slug = await self._resolve_evaluation_slug(project, evaluation)
        evaluation_run.evaluation_slug = resolved_slug

        # optimize() captures once and hands each candidate run the same context.
        code_context = _code_context or capture_code_context(git=git_mode, host_info=host_info, stacklevel=2)
        run_info = build_run_info(
            sdk_entrypoint="run",
            upload_batch_size=upload_batch_size,
            max_concurrency=max_concurrency,
            optimization=optimization,
            code_context=code_context,
            redaction=redaction,
        )

        run_response = await self._create_run(
            evaluation_slug=resolved_slug,
            name=name,
            description=description,
            tags=tags or [],
            num_generations=num_generations,
            metadata=run_metadata,
            evaluators=evaluation_run.evaluators,
            run_evaluators=run_evaluators,
            run_info=run_info,
            system=system,
            # Create-first `running` shell, finalized to completed/failed once the task settles below
            # (mirrors the optimization lifecycle).
            status="running",
            input_record_count=len(resolved_dataset.records),
            optimization_trial_id=optimization_trial_id,
            optimization_observation_type=optimization_observation_type,
            optimization_metadata=optimization_metadata,
            dataset_id=resolved_dataset.dataset_id,
            dataset_query=resolved_dataset.query,
        )
        run_id = run_response.id
        evaluation_run.run_id = run_id
        evaluation_run.status = run_response.status
        evaluation_run.name = run_response.name
        evaluator_name_to_id = {evaluator.name: evaluator.id for evaluator in run_response.evaluators}
        run_evaluator_name_to_id = {evaluator.name: evaluator.id for evaluator in run_response.run_evaluators}
        record_ids = [str(uuid.uuid4()) for _ in resolved_dataset.records]
        evaluation_run._record_ids = record_ids
        progress_tracker = RunProgressTracker(record_ids=record_ids, num_generations=num_generations)

        run_url = self._build_run_url(
            project_slug,
            resolved_slug,
            run_id,
            organization_id=run_response.organization_id,
            workspace_id=run_response.workspace_id,
        )
        evaluation_run.run_url = run_url
        if run_url:
            logger.info("View this run in AI Studio", url=run_url)
        await run_callbacks.start(evaluation_run)

        # Beat the run's liveness while it executes so the server-side reaper can tell a live run from
        # one whose process died (beats stop → reaped after the stale window).
        async with self._heartbeat_pulse(run_id, progress_tracker=progress_tracker):
            try:
                await self._execute_and_upload(
                    evaluation_run,
                    run_id=run_id,
                    record_ids=record_ids,
                    evaluator_name_to_id=evaluator_name_to_id,
                    run_evaluator_name_to_id=run_evaluator_name_to_id,
                    upload_batch_size=upload_batch_size,
                    max_concurrency=max_concurrency,
                    record_metadata=record_metadata,
                    metadata_callback=metadata_callback,
                    on_record=run_callbacks.on_record(evaluation_run),
                    progress_tracker=progress_tracker,
                )
            except Exception as error:
                # Fatal orchestration failure: persist `failed` so consumers don't see a run stuck
                # `running`, then propagate (best-effort patch, see _mark_run_status).
                await self._mark_run_status(run_id, "failed", evaluation_run)
                await run_callbacks.run_failed(error)
                raise
            except BaseException as error:
                # Interrupted (Ctrl-C / kill / cancellation): mark `cancelled`, then propagate. The
                # reaper is the backstop when the process dies before this best-effort patch lands.
                await self._mark_run_status(run_id, "cancelled", evaluation_run, status_reason="user_cancelled")
                await run_callbacks.run_failed(error)
                raise
            else:
                # Settle the run once its results are persisted (best-effort patch).
                await self._mark_run_status(run_id, "completed", evaluation_run)

        if run_url:
            logger.info("Run completed — view results in AI Studio", url=run_url)
        await run_callbacks.run_ended(evaluation_run)

        return evaluation_run

    async def optimize(
        self,
        *,
        task: TaskFunction,
        evaluators: Sequence[Evaluator | EvaluatorGroup],
        system: TunableSystem | AgentSystem,
        dataset: Dataset | Sequence[Mapping[str, Any]],
        algo: Optimizer,
        project: Project | None = None,
        evaluation: Evaluation | None = None,
        steer: str | None = None,
        name: str | None = None,
        description: str | None = None,
        run_evaluators: list[RunEvaluator] | None = None,
        num_generations: int = 1,
        tags: list[str] | None = None,
        metadata: Mapping[str, JsonValue] | None = None,
        local: bool = False,
        redaction: Redaction | None = None,
        max_concurrency: int = DEFAULT_MAX_CONCURRENCY,
        seed: int = 0,
        git: GitCapture | None = None,
        host_info: bool | None = None,
        callbacks: CallbacksInput = None,
    ) -> OptimizeResult:
        """Hill-climb the ``Tunable`` slots in ``system.params`` to maximize the objective.

        With an ``AgentSystem``, the ``Tunable`` slots are in ``system.overrides``: each candidate is
        the agent with other values for them (e.g. its instructions or temperature).

        Mirrors ``evaluation.run``: you pass a ``System`` whose ``params`` may hold ``Tunable``
        slots, and each candidate is a tracked ``evaluation.run``. ``algo`` (e.g.
        ``SimpleOptimizer(...)`` or ``GEPA(...)``) drives the search and owns its extent
        (iterations, holdout, ...). See ``optimization/runtime.py`` and the design doc.

        ``steer`` is a free-text description of the problem to fix (e.g. "reduce hallucinations when
        the context lacks the answer"); it steers the default reflective mutator's diagnosis and is
        recorded on the optimization. A custom ``mutator`` receives it on the request but may ignore it.

        ``name``/``description`` give the optimization human-friendly metadata (shown in AI Studio).
        When omitted, they're best-effort LLM-generated from ``steer`` + the system + objectives
        before the optimization is recorded, falling back cleanly if generation fails.

        ``dataset`` takes the same values as ``evaluation.run``: inline records, or a Studio
        ``Dataset(id=...)`` / ``Dataset(slug=...)`` resolved once before the search starts. Candidate
        runs stay linked to the Studio dataset.

        ``run_evaluators`` are computed and recorded on every candidate's run (visible in AI
        Studio), but do not yet influence which candidate wins — only the per-record
        ``evaluators`` drive the objective and gates.

        Unless the run is ``local`` (or no ``evaluation`` is given), the optimization is recorded in
        AI Studio — a create-first ``running`` row, each candidate linked to it, then finalized — and
        its detail-page URL is printed and set on the result.

        ``git`` and ``host_info`` work as in ``evaluation.run``, captured once when the optimization
        starts: every candidate run records the same commit and host info, and the uncommitted diff
        (``git="diff"``) goes on the baseline's runs only. A candidate's own code change is the trial
        diff its optimizer sends (``ctx.evaluate(..., diff=...)``).

        ``callbacks`` takes the same :class:`~mistralai.evaluations.callbacks.EvaluationCallback` as
        ``evaluation.run``. Each run of each candidate fires the run moments, with ``trial`` saying which
        candidate it scores (every evaluation the optimizer makes, local or saved, recorded or not), and
        the search fires ``on_optimization_start``, ``on_trial`` for each new candidate,
        ``on_optimization_end`` and ``on_error``.
        """
        from mistralai.evaluations.optimization.runtime import optimize as _optimize

        return await _optimize(
            self,
            task=task,
            evaluators=evaluators,
            system=system,
            dataset=dataset,
            algo=algo,
            project=project,
            evaluation=evaluation,
            steer=steer,
            name=name,
            description=description,
            run_evaluators=run_evaluators,
            num_generations=num_generations,
            tags=tags,
            metadata=metadata,
            local=local,
            redaction=redaction,
            max_concurrency=max_concurrency,
            seed=seed,
            git=git,
            host_info=host_info,
            callbacks=_Callbacks.of(callbacks),
        )


async def _run_locally(
    evaluation_run: EvaluationRun,
    run_callbacks: _RunCallbacks,
    *,
    max_concurrency: int,
    record_metadata: RecordMetadataFunction | None,
    metadata_callback: RunMetadataFunction | None,
) -> None:
    """Execute and score a run that is not saved in AI Studio, telling its callbacks as it goes."""
    await run_callbacks.start(evaluation_run)
    try:
        await execute_evaluation_in_place(
            evaluation_run,
            on_record_complete=run_callbacks.on_record(evaluation_run),
            max_concurrency=max_concurrency,
            record_metadata=record_metadata,
        )
        if metadata_callback is not None:
            await resolve_run_metadata(evaluation_run, metadata_callback)
        evaluation_run.status = "completed"
        raise_if_every_generation_failed_auth(evaluation_run)
    except BaseException as error:
        await run_callbacks.run_failed(error)
        raise
    await run_callbacks.run_ended(evaluation_run)


async def _execute_then_flush(execute: Awaitable[None], uploader: _StreamingUploader | None) -> None:
    """Run ``execute``, then upload the records still pending. The uploader's timer stops on every exit."""
    try:
        await execute
        if uploader is not None:
            await uploader.flush_remaining()
    finally:
        if uploader is not None:
            await uploader.aclose()


def _then(first: OnRecordComplete | None, second: OnRecordComplete | None) -> OnRecordComplete | None:
    """Call ``first`` then ``second`` with each completed record; ``None`` when both are."""
    if first is None or second is None:
        return first or second
    first_call, second_call = first, second

    async def _both(index: int, record: EvaluationRunRecord) -> None:
        await first_call(index, record)
        await second_call(index, record)

    return _both


def _resolve_local_mode(
    *,
    local: bool,
    evaluation: Evaluation | None,
    project: Project | None,
) -> bool:
    is_local = local or evaluation is None

    if is_local:
        reasons = []
        if local:
            reasons.append("local=True")
        if evaluation is None:
            reasons.append("no evaluation provided")
        logger.info("Run will not be saved in AI Studio", reason=", ".join(reasons))

    if evaluation is None and project is not None:
        logger.warning("project parameter is ignored when evaluation is not provided")

    return is_local


def _validate_retry_agent(recorded_spec: Mapping[str, JsonValue] | None, spec: Mapping[str, JsonValue] | None) -> None:
    """Refuse a retry on another agent than the one the run recorded; its managed agent link may vary."""
    recorded_source = (recorded_spec or {}).get("source")
    source = (spec or {}).get("source")
    if recorded_source != source:
        msg = f"Retry config mismatch: the original run evaluated a {recorded_source} agent, not a {source} one"
        raise ValueError(msg)
    # A run recorded without the agent's config (an Agents SDK it couldn't serialize) can't tell more.
    recorded = _agent_snapshot.comparable(recorded_spec)
    if recorded is not None and recorded != _agent_snapshot.comparable(spec):
        msg = (
            "Retry config mismatch: the agent differs from the original run's (its config, subagents "
            "included, or the Agents SDK version that serializes it)"
        )
        raise ValueError(msg)


def _compared_run_id(run: str | EvaluationRun | EvaluationRunResponse) -> str:
    if isinstance(run, str):
        return run
    if isinstance(run, EvaluationRunResponse):
        return run.id
    if run.run_id is None:
        msg = "This EvaluationRun was not uploaded (no run_id): only uploaded runs can be compared"
        raise ValueError(msg)
    return run.run_id


def _validate_compared_runs(baseline_id: str, candidate_ids: list[str]) -> None:
    if not candidate_ids:
        msg = "compare() needs at least one candidate run"
        raise ValueError(msg)
    if len(candidate_ids) > MAX_COMPARISON_CANDIDATES:
        msg = f"compare() takes at most {MAX_COMPARISON_CANDIDATES} candidates, got {len(candidate_ids)}"
        raise ValueError(msg)
    if len(set(candidate_ids)) != len(candidate_ids):
        msg = "compare() candidates must not contain the same run twice"
        raise ValueError(msg)
    if baseline_id in candidate_ids:
        msg = f"Run '{baseline_id}' cannot be both the baseline and a candidate"
        raise ValueError(msg)


def _typed_comparison_error(error: ObservabilityAPIError, evaluation_slug: str) -> ObservabilityAPIError | None:
    if error.error_code == "EVALUATION_RUN_NOT_IN_EVALUATION":
        # Keep the API message: it names the runs that are not in the evaluation.
        message = f"{error} Compare runs of the baseline's evaluation '{evaluation_slug}'."
        return EvaluationRunNotInEvaluationError(
            message, status_code=error.status_code, error_code=error.error_code, details=error.details
        )
    if error.error_code == "COMPARISON_WORK_LIMIT_EXCEEDED":
        message = f"{error} Run the evaluation again to compare these runs in full."
        return ComparisonWorkLimitExceededError(
            message, status_code=error.status_code, error_code=error.error_code, details=error.details
        )
    return None


def _optional_str(value: object) -> str | None:
    return value if isinstance(value, str) and value else None
