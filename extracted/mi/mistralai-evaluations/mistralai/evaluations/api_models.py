from typing import Annotated, Any, Literal, get_args

from pydantic import BaseModel, Field, StringConstraints, field_validator, model_validator
from pydantic.types import JsonValue

from mistralai.evaluations.display_format import Display, DisplayFormat, EvaluatorFormatting
from mistralai.evaluations.goal import GoalSpec
from mistralai.evaluations.run_metrics import DirectionName
from mistralai.evaluations.statistic import StatisticSpec
from mistralai.evaluations.statistics import EvaluatorStatistics

# Longest project and run name the API accepts. Evaluations and evaluators stay at 100 characters.
MAX_LONG_NAME_LENGTH = 256

# Run lifecycle status, mirroring the backend `RunStatus`. Optional on responses so a newer SDK stays
# compatible with a backend that predates the field (it simply reads as None). `cancelled` is stamped
# by the server-side reaper (or an interrupted client) when a run stopped without finalizing.
RunStatus = Literal["pending", "running", "completed", "failed", "cancelled"]
# What a client may create a run with / PATCH it to (mirrors the backend). A run only leaves
# pending/running; once terminal, re-sending its status is an idempotent no-op and anything else is a 409.
InitialRunStatus = Literal["pending", "running"]
RunStatusUpdate = Literal["running", "completed", "failed", "cancelled"]


class GoalResultItem(BaseModel):
    # The statistic id (per-record evaluators), or "value" / the metric name (run evaluators).
    metric: str
    operator: str
    target: float | None = None
    target_min: float | None = None
    target_max: float | None = None
    actual: float
    passed: bool
    # Set when the goal has a ``min_coverage``: the share of expected scores that succeeded (``None`` when
    # the statistic carries no coverage counters). ``passed`` also requires ``coverage >= min_coverage``.
    coverage: float | None = None
    min_coverage: float | None = None


class MissingGoalItem(BaseModel):
    """A goal with no value to check, failed with no number to show: a run evaluator goal on a metric the scorer
    did not return, or a goal on a statistic with no successful score because tasks or scorers failed."""

    metric: str
    operator: str
    target: float | None = None
    target_min: float | None = None
    target_max: float | None = None
    message: str


class ScoreMetric(BaseModel):
    """One run evaluator score metric on the wire: an ordered list, since JSON objects may lose key order."""

    name: str
    value: float


class MetricDirection(BaseModel):
    """The direction of one run evaluator metric on the wire (the main value's stays in ``direction``)."""

    metric: str
    direction: DirectionName


class GoalResult(BaseModel):
    passed: bool | None
    results: list[GoalResultItem]
    missing: list[MissingGoalItem] = Field(default_factory=list)


class GetOrCreateProjectRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=1, max_length=MAX_LONG_NAME_LENGTH)]


class ProjectEvaluationSummary(BaseModel):
    """An evaluation of a project, as embedded in the project: its id, name and slug."""

    id: str
    name: str
    slug: str


class ProjectResponse(BaseModel):
    id: str
    created_at: str | None = None
    updated_at: str | None = None
    deleted_at: str | None = None
    workspace_id: str | None = None
    creator_id: str | None = None
    # "user" or "service_account". A plain string: a newer backend may add a kind this SDK does not know.
    creator_type: str | None = None
    name: str
    slug: str
    description: str | None = None
    # Whether the API key's user starred the project in AI Studio.
    is_favorite: bool | None = None
    # A bounded, newest-first preview of the project's evaluations, filled by the listing only:
    # not necessarily all of them. Use ``evaluation.beta.list(project_slug)`` for the full set.
    evaluations: list[ProjectEvaluationSummary] = Field(default_factory=list)


class GetOrCreateEvaluationRequest(BaseModel):
    project_slug: str
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)]


class CreateEvaluationRequest(BaseModel):
    project_slug: str
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, JsonValue] = Field(default_factory=dict)


class UpdateProjectRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=1, max_length=MAX_LONG_NAME_LENGTH)] | None = None
    description: str | None = None


class UpdateEvaluationRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)] | None = None
    description: str | None = None
    tags: list[str] | None = None
    metadata: dict[str, JsonValue] | None = None


MAX_ACTIVE_RECORD_PROGRESS = 50


class ActiveRecordProgress(BaseModel):
    """Per-record live generation counters carried inside a heartbeat snapshot."""

    input_record_id: str
    completed_generations: Annotated[int, Field(ge=0)] = 0
    failed_generations: Annotated[int, Field(ge=0)] = 0
    running_generations: Annotated[int, Field(ge=0)] = 0
    total_generations: Annotated[int, Field(ge=1)] = 1


class RunProgressSnapshot(BaseModel):
    """Ephemeral live progress snapshot reported by a running client on heartbeats."""

    completed_generations: Annotated[int, Field(ge=0)] = 0
    failed_generations: Annotated[int, Field(ge=0)] = 0
    running_generations: Annotated[int, Field(ge=0)] = 0
    total_generations: Annotated[int, Field(ge=0)] | None = None
    active_records: Annotated[list[ActiveRecordProgress], Field(max_length=MAX_ACTIVE_RECORD_PROGRESS)] = Field(
        default_factory=list
    )
    active_records_total: Annotated[int, Field(ge=0)] | None = None


class UpdateEvaluationRunRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=1, max_length=MAX_LONG_NAME_LENGTH)] | None = None
    description: str | None = None
    tags: list[str] | None = None
    metadata: dict[str, JsonValue] | None = None
    # Lifecycle transition (e.g. running -> completed / failed). Only sent when set (exclude_unset).
    status: RunStatusUpdate | None = None
    status_reason: str | None = None
    progress: RunProgressSnapshot | None = None


class EvaluationResponse(BaseModel):
    id: str
    created_at: str | None = None
    updated_at: str | None = None
    deleted_at: str | None = None
    workspace_id: str | None = None
    creator_id: str | None = None
    creator_type: str | None = None
    project_id: str | None = None
    name: str
    slug: str
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    is_favorite: bool | None = None


class EvaluatorResponse(BaseModel, EvaluatorFormatting):
    id: str
    created_at: str | None = None
    updated_at: str | None = None
    deleted_at: str | None = None
    name: str
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    num_scores: int
    goal: GoalSpec | None = None
    aggregate_goal: GoalSpec | None = None
    # The persisted declarative statistics. ``None`` = omitted (historical defaults);
    # a list (possibly empty) is authoritative. Declaration order is preserved.
    statistics: list[StatisticSpec] | None = None
    # Run evaluators only: every goal (``goal`` is only the one on the main value) and each metric's
    # direction. None on per-record evaluators, and from a backend that predates run evaluator metrics.
    goals: list[GoalSpec] | None = None
    metric_directions: list[MetricDirection] | None = None
    # Metric semantics, as declared at write time: ``direction`` is the main value's (resolved), ``weight``
    # its optimization weight, ``min_value``/``max_value`` its normalization window. None from a backend
    # that predates them.
    weight: float | None = None
    direction: DirectionName | None = None
    min_value: float | None = None
    max_value: float | None = None
    # How AI Studio renders the values: the entry without ``metric`` formats the main value and is the
    # default of every metric. Read it through ``format_score``, ``format_statistic`` and ``format_metric``.
    display: list[Display] | None = None

    @field_validator("display", mode="before")
    @classmethod
    def _neutralize_unknown_formats(cls, display: Any) -> Any:
        # As AI Studio: a format this SDK does not know (sent by a newer backend) leaves that entry's format
        # and unit aside, so its value keeps the default rendering instead of failing the whole response.
        if not isinstance(display, list):
            return display
        return [
            {"metric": entry.get("metric")}
            if isinstance(entry, dict) and entry.get("format") not in (None, *get_args(DisplayFormat))
            else entry
            for entry in display
        ]

    def _display_list(self) -> list[Display]:
        return self.display or []

    def _value_direction(self) -> DirectionName | None:
        return self.direction

    def _metric_direction(self, metric: str) -> DirectionName | None:
        return next((entry.direction for entry in self.metric_directions or [] if entry.metric == metric), None)


class SystemRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    params: dict[str, str | int | float | bool] = Field(default_factory=dict)
    kind: Literal["custom", "agent"] = "custom"
    spec: dict[str, JsonValue] | None = None


class SystemResponse(BaseModel):
    id: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    deleted_at: str | None = None
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    params: dict[str, str | int | float | bool] = Field(default_factory=dict)
    # A plain string: a run recorded by a newer SDK may have a kind this one does not know.
    kind: str = "custom"
    spec: dict[str, JsonValue] | None = None


class EvaluationRunScoreResponse(BaseModel):
    id: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    deleted_at: str | None = None
    value: JsonValue | None = None
    rationale: str | None = None
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    status: str
    error: str | None = None
    # Run evaluator scores only. None when the backend predates run evaluator metrics (it drops them).
    metrics: list[ScoreMetric] | None = None


class EvaluationRunGenerationResponse(BaseModel):
    id: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    deleted_at: str | None = None
    output: JsonValue | None = None
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    status: str
    error: str | None = None
    scores: dict[str, list[EvaluationRunScoreResponse]] = Field(default_factory=dict)
    statistics: dict[str, EvaluatorStatistics] = Field(default_factory=dict)
    goal_results: dict[str, GoalResult] = Field(default_factory=dict)


class EvaluationRunOutputRecordResponse(BaseModel):
    id: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    deleted_at: str | None = None
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    record_info: dict[str, JsonValue] | None = None
    generations: list[EvaluationRunGenerationResponse] = Field(default_factory=list)
    statistics: dict[str, EvaluatorStatistics] = Field(default_factory=dict)
    goal_results: dict[str, GoalResult] = Field(default_factory=dict)


class EvaluationRunRecordResponse(BaseModel):
    id: str
    created_at: str | None = None
    updated_at: str | None = None
    deleted_at: str | None = None
    input: JsonValue
    dataset_record_id: str | None = None
    output_record: EvaluationRunOutputRecordResponse | None = None


class DatasetQuerySplit(BaseModel):
    """The split a run evaluated: the records whose label at ``path`` equals ``key``.

    ``record_count`` is the size of the split when the run started (set by the server).
    """

    key: str
    path: str
    record_count: int | None = None


class DatasetQuery(BaseModel):
    """The part of its dataset a run evaluated: a ``split``, a range (``offset``, ``limit``), both
    (a range within the split), or ``record_ids``.

    ``dataset_record_count`` is the size of the dataset when a range or split run started. ``None``
    on a run that covers its whole dataset.
    """

    offset: int | None = None
    limit: int | None = None
    record_ids: list[str] | None = None
    split: DatasetQuerySplit | None = None
    dataset_record_count: int | None = None


class RunOptimizationRef(BaseModel):
    """The optimization a run belongs to (the run measured one of its trials)."""

    optimization_id: str
    name: str


class EvaluationRunResponse(BaseModel):
    id: str
    created_at: str | None = None
    updated_at: str | None = None
    deleted_at: str | None = None
    creator_id: str | None = None
    creator_type: str | None = None
    evaluation_id: str | None = None
    name: str
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    num_generations: int | None = None
    run_info: dict[str, JsonValue] | None = None
    dataset_id: str | None = None
    # The part of the dataset the run evaluated. None: the whole dataset (or no dataset).
    dataset_query: DatasetQuery | None = None
    # None when the backend predates the run lifecycle status.
    status: RunStatus | None = None
    last_heartbeat_at: str | None = None
    input_record_count: int | None = None
    status_reason: str | None = None
    progress_snapshot: RunProgressSnapshot | None = None
    evaluators: list[EvaluatorResponse]
    run_evaluators: list[EvaluatorResponse] = Field(default_factory=list)
    system: SystemResponse | None = None
    statistics: dict[str, EvaluatorStatistics] = Field(default_factory=dict)
    goal_results: dict[str, GoalResult] = Field(default_factory=dict)
    passed: bool | None = None
    run_scores: dict[str, EvaluationRunScoreResponse] = Field(default_factory=dict)
    # Records whose results were uploaded so far, failed or not, and those whose task or at least one
    # score failed. Failed tasks and scores are left out of ``statistics``, ``goal_results`` and
    # ``passed``. None on runs created before the counters existed, or from a backend that predates them.
    record_count: int | None = None
    failed_record_count: int | None = None
    # Set when the run measured a trial of an optimization.
    optimization: RunOptimizationRef | None = None

    def evaluator(self, name: str) -> EvaluatorResponse:
        """The evaluator or run evaluator named ``name``, to read its values as AI Studio shows them."""
        for evaluator in (*self.evaluators, *self.run_evaluators):
            if evaluator.name == name:
                return evaluator
        msg = f"run '{self.name}' has no evaluator named '{name}'"
        raise KeyError(msg)

    def show(self) -> None:
        """Print the run's statistics, goals and run scores, formatted as AI Studio shows them."""
        from mistralai.evaluations.display import show_run_response

        show_run_response(self)


class RunEvaluationSummary(BaseModel):
    id: str
    name: str
    slug: str


class RunProjectSummary(BaseModel):
    id: str
    name: str
    slug: str


class EvaluationRunWithRefsResponse(EvaluationRunResponse):
    """A run with the evaluation and project it belongs to, and its AI Studio link.

    Returned by ``evaluation.beta.get_run()``, ``evaluation.beta.create_run()`` and the cross-evaluation search.
    """

    evaluation: RunEvaluationSummary | None = None
    project: RunProjectSummary | None = None
    # The caller's org/workspace: the run URL's shareContext needs both to open the right console context.
    organization_id: str | None = None
    workspace_id: str | None = None
    # The run's page in AI Studio, built by the SDK (not sent by the API). None without a known console
    # host (local stacks), or when the backend predates the evaluation and project on this response.
    run_url: str | None = None


class EvaluationRunCreationResponse(EvaluationRunWithRefsResponse):
    """The run ``evaluation.beta.create_run()`` created."""


class PaginatedResult[T](BaseModel):
    results: list[T] = Field(default_factory=list)
    count: int
    next: str | None = None
    previous: str | None = None


class ListProjectsResponse(BaseModel):
    projects: PaginatedResult[ProjectResponse]


class ListEvaluationsResponse(BaseModel):
    evaluations: PaginatedResult[EvaluationResponse]


class ListEvaluationRunsResponse(BaseModel):
    runs: PaginatedResult[EvaluationRunResponse]


class SearchAllEvaluationRunsResponse(BaseModel):
    runs: PaginatedResult[EvaluationRunWithRefsResponse]


class ListEvaluationRunRecordsResponse(BaseModel):
    records: PaginatedResult[EvaluationRunRecordResponse]


class RetryableEvaluationRunRecordRequest(BaseModel):
    input: JsonValue


class ListRetryableEvaluationRunRecordsRequest(BaseModel):
    records: list[RetryableEvaluationRunRecordRequest]


class RetryableEvaluationRunRecordResponse(BaseModel):
    index: int
    source_input_record_id: str


class ListRetryableEvaluationRunRecordsResponse(BaseModel):
    records: list[RetryableEvaluationRunRecordResponse] = Field(default_factory=list)


class EvaluatorRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    num_scores: Annotated[int, Field(ge=1, le=100)]
    goal: GoalSpec | None = None
    aggregate_goal: GoalSpec | None = None
    # Declarative run-level statistics: None = omitted (historical defaults), list = exact.
    statistics: list[StatisticSpec] | None = None
    # Metric semantics persisted per-evaluator: weight, resolved direction, and the
    # score's normalization window (min/max None = unspecified).
    weight: float = 1.0
    direction: Literal["maximize", "minimize"] | None = None
    min_value: float | None = None
    max_value: float | None = None
    # Wire format is a list (like `goal`); the SDK sends the evaluator's single `display` as one entry.
    display: list[Display] | None = None


class RunEvaluatorRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    # One goal, or a list when there are several or one targets a metric: a backend that predates metrics
    # rejects the list instead of dropping a goal.
    goal: GoalSpec | list[GoalSpec] | None = None
    # Metric semantics for the run-level metric; no weight (not an objective).
    # ``direction`` is the main value's; ``metric_directions`` one per metric.
    direction: Literal["maximize", "minimize"] | None = None
    metric_directions: list[MetricDirection] | None = None
    min_value: float | None = None
    max_value: float | None = None
    # A list (like `goal`): at most one entry without `metric`, and one per metric.
    display: list[Display] | None = None


class CreateEvaluationRunRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=1, max_length=MAX_LONG_NAME_LENGTH)] | None = None
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    run_info: dict[str, JsonValue] | None = None
    dataset_id: str | None = None
    dataset_query: DatasetQuery | None = None
    num_generations: Annotated[int, Field(ge=1, le=100)]
    evaluators: list[EvaluatorRequest]
    run_evaluators: list[RunEvaluatorRequest] = Field(default_factory=list)
    system: SystemRequest | None = None
    # Optimizer v0: when set, the backend atomically links this run as one observation of the trial
    # (the ``optimization_trial_run`` table) and derives the run's typed ``optimization`` back-ref.
    # ``optimization_observation_type`` records what the run measured (e.g. "feedback"/"pareto").
    optimization_trial_id: str | None = None
    optimization_observation_type: str | None = None
    optimization_metadata: dict[str, JsonValue] = Field(default_factory=dict)
    # Initial lifecycle status. None lets the backend default apply (`completed`); a lifecycle-aware
    # caller sends `running` (executed synchronously) or `pending` (a shell executed later).
    status: InitialRunStatus | None = None
    # Expected total number of input records in this run. Optional for backward compatibility.
    input_record_count: Annotated[int, Field(ge=0)] | None = None

    @model_validator(mode="after")
    def check_unique_evaluator_names(self) -> "CreateEvaluationRunRequest":
        generation_names = [evaluator.name for evaluator in self.evaluators]
        run_names = [evaluator.name for evaluator in self.run_evaluators]
        names = generation_names + run_names
        if len(names) != len(set(names)):
            msg = "Evaluator names must be unique across evaluators and run_evaluators"
            raise ValueError(msg)
        return self


class InputRecordRequest(BaseModel):
    id: str
    input: JsonValue
    dataset_record_id: str | None = None


class BulkCreateInputRecordsRequest(BaseModel):
    records: list[InputRecordRequest]


class BulkCreateInputRecordsResponse(BaseModel):
    created_count: int


class ScoreRequest(BaseModel):
    evaluator_id: str
    value: JsonValue | None = None
    rationale: str | None = None
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    status: Literal["success", "error"] = "success"
    error: str | None = None


class GenerationRequest(BaseModel):
    output: JsonValue | None = None
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    scores: list[ScoreRequest] = Field(default_factory=list)
    status: Literal["success", "error"] = "success"
    error: str | None = None


class OutputRecordRequest(BaseModel):
    input_record_id: str
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    generations: list[GenerationRequest] = Field(default_factory=list)


class BulkCreateOutputRecordsRequest(BaseModel):
    records: list[OutputRecordRequest]


class BulkCreateOutputRecordsResponse(BaseModel):
    created_count: int


class PatchFailedOutputRecordsResponse(BaseModel):
    patched_count: int


class RunScoreRequest(BaseModel):
    evaluator_id: str
    value: JsonValue | None = None
    rationale: str | None = None
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    # Run evaluator score metrics, in the order the scorer returned them.
    metrics: list[ScoreMetric] | None = None
    status: Literal["success", "error"] = "success"
    error: str | None = None


class BulkCreateRunScoresRequest(BaseModel):
    scores: list[RunScoreRequest]


class AddEvaluatorsRequest(BaseModel):
    evaluators: list[EvaluatorRequest] = Field(default_factory=list)
    run_evaluators: list[RunEvaluatorRequest] = Field(default_factory=list)


class GenerationScoresPatch(BaseModel):
    generation_id: str
    scores: list[ScoreRequest] = Field(default_factory=list)


class ReplaceGenerationScoresRequest(BaseModel):
    generations: list[GenerationScoresPatch]


class ReplaceGenerationScoresResponse(BaseModel):
    replaced_count: int


OptimizationStatus = Literal["running", "completed", "failed", "cancelled"]


class CreateOptimizationRequest(BaseModel):
    """Create-first optimization row (POST /optimizations).

    ``algorithm``/``status``/``source`` and the optional workflow refs are first-class columns on
    the optimization (not a ``metadata`` blob). The backend stamps ``status="running"``.
    """

    project_slug: str
    evaluation_slug: str | None = None
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)] | None = None
    description: str | None = None
    # Free-text problem the user wants the optimizer to fix ("reduce hallucinations when the context
    # lacks the answer"). Steers the reflective mutator and is surfaced in AI Studio.
    # Capped at the shared 4000-char limit (matches the backend) so it fails fast client-side.
    steer: Annotated[str, StringConstraints(max_length=4000)] | None = None
    algorithm: str
    source: Literal["sdk", "workflow"]
    tags: list[str] = Field(default_factory=list)
    workflow_execution_id: str | None = None
    workflow_run_id: str | None = None
    # The objective definition the search runs under (per-evaluator directions + weights). Stored on
    # the optimization and frozen for its lifetime; the per-run objectives are scored under it.
    objective_spec: dict[str, JsonValue] | None = None
    # How the optimizer was configured (``Optimizer.config()``), shown in AI Studio.
    config: dict[str, JsonValue] | None = None


class PatchOptimizationRequest(BaseModel):
    """Finalize an optimization (PATCH /optimizations/{id}) — status + outcome only.

    ``outcome`` references trials by id: {verdict, summary, baseline_trial_id,
    winner_trial_id?|best_attempt_trial_id?, change_descriptor?: {summary, rationale}}.
    """

    status: OptimizationStatus
    outcome: dict[str, JsonValue] | None = None


class CreateOptimizationTrialRequest(BaseModel):
    """Create a trial (a logical optimizer attempt) — POST /optimizations/{id}/trials."""

    algorithm_trial_key: str
    status: OptimizationStatus = "running"
    parent_trial_id: str | None = None
    hypothesis: str | None = None
    resolution: str | None = None
    metadata: dict[str, JsonValue] = Field(default_factory=dict)


class PatchOptimizationTrialRequest(BaseModel):
    """Update a trial (PATCH /optimizations/{id}/trials/{trial_id}) — only set fields are applied."""

    status: OptimizationStatus | None = None
    resolution: str | None = None
    hypothesis: str | None = None
    metadata: dict[str, JsonValue] | None = None


class PatchOptimizationTrialRunRequest(BaseModel):
    """Record an observation's aggregate score on its trial_run link, after the run is scored
    (PATCH /optimizations/{id}/trials/{trial_id}/runs/{run_id})."""

    score: float


class OptimizationTrialResponse(BaseModel):
    id: str
    optimization_id: str
    algorithm_trial_key: str
    status: str
    parent_trial_id: str | None = None
    hypothesis: str | None = None
    resolution: str | None = None
    metadata: dict[str, JsonValue] = Field(default_factory=dict)


class OptimizationRef(BaseModel):
    """The project or evaluation of an optimization: its id, slug and name."""

    id: str
    slug: str
    name: str


class OptimizationResponse(BaseModel):
    id: str
    created_at: str | None = None
    updated_at: str | None = None
    deleted_at: str | None = None
    creator_id: str | None = None
    creator_type: str | None = None
    project_id: str | None = None
    evaluation_id: str | None = None
    project: OptimizationRef | None = None
    evaluation: OptimizationRef | None = None
    name: str
    description: str | None = None
    steer: str | None = None
    tags: list[str] = Field(default_factory=list)
    # Promoted columns (mirror the backend row); no longer a generic ``metadata`` blob.
    algorithm: str | None = None
    status: str | None = None
    source: str | None = None
    workflow_execution_id: str | None = None
    workflow_run_id: str | None = None
    objective_spec: dict[str, JsonValue] | None = None
    config: dict[str, JsonValue] | None = None
    outcome: dict[str, JsonValue] | None = None


class OptimizationCreationResponse(OptimizationResponse):
    # Only present on the creation response: used to build a console optimization URL that
    # auto-redirects to the right org/workspace (see _EvaluationManager._build_optimization_url).
    organization_id: str | None = None
    workspace_id: str | None = None
