import warnings
from collections.abc import Callable, Mapping, Sequence
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PrivateAttr,
    StringConstraints,
    computed_field,
    field_validator,
    model_validator,
)
from pydantic.types import JsonValue

from mistralai.evaluations.api_models import MAX_LONG_NAME_LENGTH, GoalResult, RunStatus
from mistralai.evaluations.display import Level, Mode, show_run
from mistralai.evaluations.display_format import Display, EvaluatorFormatting
from mistralai.evaluations.goal import STATISTIC_GOAL_METRICS, GoalSpec, check_statistic_goal_metric
from mistralai.evaluations.redaction import Redaction
from mistralai.evaluations.run_metrics import (
    Direction,
    DirectionName,
    check_metric_name,
    check_unique_targets,
    validate_metrics,
)
from mistralai.evaluations.statistic import StatisticSpec, resolve_pass_statistic_k
from mistralai.evaluations.statistics import EvaluatorStatistics
from mistralai.evaluations.utils import MaybeAwaitable

type InputRecord = Mapping[str, Any]
# Function params: (input_record) or (input_record, system) -> output (sync or async)
type TaskFunction = Callable[..., MaybeAwaitable[Any]]
# Function params: (input_record, output) -> score (sync or async)
type ScoreFunction = Callable[..., MaybeAwaitable["JsonValue | Score"]]
# Function params: (context) -> {evaluator name: score} (sync or async). Used by an ``EvaluatorGroup``:
# one call scores every evaluator of the group.
type GroupScoreFunction = Callable[..., MaybeAwaitable[Mapping[str, "JsonValue | Score"]]]
# Function params: (context) -> metric (sync or async). Used for run-level evaluators.
type RunEvaluatorFunction = Callable[["RunEvaluatorContext"], MaybeAwaitable["JsonValue | Score"]]
# Function params: (context) -> metadata dict (sync or async). Called after a record's
# task + scorers complete, to derive per-record metadata from their results.
type RecordMetadataFunction = Callable[["RecordMetadataContext"], MaybeAwaitable[dict[str, JsonValue]]]
# Function params: (context) -> metadata dict (sync or async). Called after the whole run
# completes, to derive run-level metadata from the aggregated results.
type RunMetadataFunction = Callable[["RunMetadataContext"], MaybeAwaitable[dict[str, JsonValue]]]
# Run metadata accepts either a static dict or a callback resolved at end of run.
type MetadataInput = dict[str, JsonValue] | RunMetadataFunction


class System(BaseModel):
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    params: dict[str, str | int | float | bool]
    # What the system is: "custom" for a hand-built ``System``, "agent" for one built from an
    # ``AgentSystem``. AI Studio reads it to know the system derives from an agent. A ``str``, not a
    # closed set: a run recorded by a newer SDK may have a kind this one does not know (rescore).
    kind: str = "custom"
    # The definition of the system for its ``kind``, built by the SDK. For an agent: its config as the
    # Agents SDK serializes it (as evaluated, for an agent from code), the values the overrides replaced
    # (``base``) and the managed agent it refers to. None for a custom system. ``params`` stays what
    # varies and is compared, filtered and optimized.
    spec: dict[str, JsonValue] | None = None


class Project(BaseModel):
    name: Annotated[str, StringConstraints(min_length=1, max_length=MAX_LONG_NAME_LENGTH)] | None = None
    slug: str | None = None

    @model_validator(mode="after")
    def check_at_least_one_identifier(self) -> "Project":
        if self.name is None and self.slug is None:
            msg = "At least one of 'name' or 'slug' must be provided"
            raise ValueError(msg)
        return self


# Most records a run evaluates, so most records a dataset selection can pick.
MAX_EVALUATION_INPUT_RECORDS = 10_000

DEFAULT_SPLIT_PATH = "properties.split"
# Most nested keys a split path reads after its column (``payload`` or ``properties``).
MAX_SPLIT_PATH_KEYS = 5


class DatasetSplit(BaseModel):
    """A split of an AI Studio dataset: the records whose label at ``path`` equals ``key``.

    ``Dataset(slug=..., split="test")`` is short for ``DatasetSplit(key="test", path="properties.split")``:
    the label is read in the record's ``split`` property, the recommended place (the ``payload`` is sent to
    the task). When the label is elsewhere, say where: ``DatasetSplit(key="test", path="payload.split")``.
    The path starts with ``payload`` or ``properties``, then the nested keys, separated by dots. Labels are
    compared as text, so ``"1"`` matches a numeric ``1``.
    """

    model_config = ConfigDict(frozen=True)

    key: Annotated[str, StringConstraints(min_length=1, max_length=256)]
    path: Annotated[str, StringConstraints(max_length=512)] = DEFAULT_SPLIT_PATH

    @field_validator("path")
    @classmethod
    def check_path(cls, path: str) -> str:
        column, *keys = path.split(".")
        if column not in ("payload", "properties") or not keys or any(not key for key in keys):
            msg = f"path must start with 'properties.' or 'payload.', then the nested keys; got {path!r}"
            raise ValueError(msg)
        if len(keys) > MAX_SPLIT_PATH_KEYS:
            msg = f"A split path reads at most {MAX_SPLIT_PATH_KEYS} nested keys, got {path!r}"
            raise ValueError(msg)
        return path


class RecordRange(BaseModel):
    """A range of a dataset's records, in the order AI Studio lists them (newest first).

    Skip ``offset`` records, then take at most ``limit`` (None: up to the end).
    """

    offset: Annotated[int, Field(strict=True, ge=0)] = 0
    limit: Annotated[int, Field(strict=True, ge=1)] | None = None


DatasetRecords = int | RecordRange | list[str]


class Dataset(BaseModel):
    """An AI Studio dataset, ``Dataset(id=...)`` or ``Dataset(slug=...)``, whole or in part.

    ``records`` picks the part: a count (the first N records, in the order AI Studio lists them,
    newest first), a ``RecordRange(offset=, limit=)``, or a list of record IDs (evaluated in this
    order). None: the whole dataset. ``split`` keeps the records of a split (``"test"``, or a
    ``DatasetSplit`` for a label stored elsewhere than ``properties.split``); a count or a range then
    counts within the split. The run stays linked to the dataset and records the selection.
    """

    id: Annotated[str, StringConstraints(min_length=1)] | None = None
    slug: Annotated[str, StringConstraints(min_length=1)] | None = None
    # The records of a split: a key read in ``properties.split``, or a ``DatasetSplit``.
    split: Annotated[str, StringConstraints(min_length=1, max_length=256)] | DatasetSplit | None = None
    records: DatasetRecords | None = None

    @property
    def split_selection(self) -> DatasetSplit | None:
        """The split as a ``DatasetSplit``: a plain string is the split key, read in ``properties.split``."""
        if isinstance(self.split, str):
            return DatasetSplit(key=self.split)
        return self.split

    @field_validator("id")
    @classmethod
    def check_id_is_uuid(cls, value: str | None) -> str | None:
        if value is None:
            return None
        try:
            UUID(value)
        except ValueError as exc:
            msg = "'id' must be a valid UUID; use 'slug' for dataset slugs"
            raise ValueError(msg) from exc
        return value

    @field_validator("records", mode="before")
    @classmethod
    def check_records_kind(cls, value: object) -> object:
        # Checked before type coercion, which would read True as 1 and a string as a list of characters.
        if isinstance(value, bool):
            msg = "'records' must be a record count, a RecordRange or a list of record IDs, got a bool"
            raise ValueError(msg)
        if isinstance(value, str):
            msg = "'records' must be a list of record IDs; wrap a single ID in a list"
            raise ValueError(msg)
        if isinstance(value, int) and value < 1:
            msg = (
                f"'records' must be at least 1 record, got {value}; use RecordRange(offset=..., limit=...) for a range"
            )
            raise ValueError(msg)
        return value

    @field_validator("records")
    @classmethod
    def check_record_ids(cls, value: DatasetRecords | None) -> DatasetRecords | None:
        if not isinstance(value, list):
            return value
        if not value:
            msg = "'records' must not be an empty list; pass None for the whole dataset"
            raise ValueError(msg)
        if len(value) > MAX_EVALUATION_INPUT_RECORDS:
            msg = (
                f"'records' lists {len(value)} record IDs, exceeding the "
                f"{MAX_EVALUATION_INPUT_RECORDS}-record evaluation limit"
            )
            raise ValueError(msg)
        for record_id in value:
            try:
                UUID(record_id)
            except ValueError as exc:
                msg = f"'records' must be record UUIDs, got {record_id!r}"
                raise ValueError(msg) from exc
        if len({UUID(record_id) for record_id in value}) != len(value):
            msg = "'records' must not contain duplicate record IDs"
            raise ValueError(msg)
        return value

    @model_validator(mode="after")
    def check_exactly_one_identifier(self) -> "Dataset":
        if (self.id is None) == (self.slug is None):
            msg = "Exactly one of 'id' or 'slug' must be provided"
            raise ValueError(msg)
        if isinstance(self.records, list) and self.split is not None:
            msg = "Pick records by IDs or by split, not both: drop the record IDs or 'split'"
            raise ValueError(msg)
        return self


def _validate_normalization_window(min_value: float | None, max_value: float | None) -> None:
    if (min_value is None) != (max_value is None):
        msg = "set both min_value and max_value to declare a normalization window, or neither"
        raise ValueError(msg)
    if min_value is not None and max_value is not None and min_value >= max_value:
        msg = f"min_value ({min_value}) must be < max_value ({max_value})"
        raise ValueError(msg)


def _warn_goals_outside_window(
    name: str, goals: Sequence["GoalSpec | None"], min_value: float | None, max_value: float | None
) -> None:
    # A gate threshold outside the normalization window means the window doesn't match the metric's
    # scale (e.g. Goal.gte(3) with the default [0,1]) — its scores would saturate in the objective.
    # Only score-scale stats (avg/min/max) are comparable to the window; a `std` goal is a spread,
    # so skip it. The gate itself still works (it checks the raw statistic).
    lo = 0.0 if min_value is None else min_value
    hi = 1.0 if max_value is None else max_value
    for goal in goals:
        if goal is None or goal.operator is None or (goal.metric or "avg") == "std":
            continue
        thresholds = [goal.min, goal.max] if goal.operator == "between" else [goal.value]
        outside = [t for t in thresholds if t is not None and not (lo <= t <= hi)]
        if outside:
            warnings.warn(
                f"evaluator '{name}': goal threshold {outside[0]} is outside the normalization "
                f"window [{lo}, {hi}] — set min_value/max_value to match the metric's scale, or its "
                "scores will saturate in the objective.",
                stacklevel=2,
            )


def _validate_statistics_declaration(
    name: str,
    statistics: "list[StatisticSpec] | None",
    aggregate_goal: "GoalSpec | None",
) -> None:
    """Validate an explicit ``statistics`` declaration and its interaction with ``aggregate_goal``.

    No-op when ``statistics`` is omitted (historical defaults apply, and ``aggregate_goal`` is
    normalized onto the default average at compute time).
    """
    if statistics is None:
        return
    ids = [spec.id for spec in statistics]
    duplicates = {stat_id for stat_id in ids if ids.count(stat_id) > 1}
    if duplicates:
        msg = f"evaluator '{name}': duplicate statistic(s) {sorted(duplicates)} in the declaration"
        raise ValueError(msg)
    if aggregate_goal is None:
        return
    # Deprecation path: a legacy ``aggregate_goal`` is only accepted when it targets an explicitly
    # declared statistic that does not already carry its own goal (``metric=None`` targets ``avg``).
    target = aggregate_goal.metric or "avg"
    by_id = {spec.id: spec for spec in statistics}
    if target not in by_id:
        msg = (
            f"evaluator '{name}': aggregate_goal targets '{target}', which is not a declared "
            f"statistic. Attach the goal to a declared Statistic instead (Statistic.{target}(goal=...))."
        )
        raise ValueError(msg)
    if by_id[target].goal is not None:
        msg = (
            f"evaluator '{name}': conflicting goals on statistic '{target}' — it carries a "
            "statistic-level goal and is also targeted by the legacy aggregate_goal."
        )
        raise ValueError(msg)


def _warn_direction_gate_mismatch(name: str, direction: "str | None", goals: Sequence["GoalSpec | None"]) -> None:
    # An *explicit* direction that contradicts the gate is almost always a mistake (e.g. a ceiling on
    # a metric we're maximizing). Warn rather than fail — the two are orthogonal by design. Only the
    # central tendency (avg) is checked: a gate on min/max/std is a distributional constraint that
    # coexists with either direction. When direction is None it's inferred, so no contradiction.
    if direction is None:
        return
    for goal in goals:
        if goal is None or (goal.metric or "avg") != "avg":
            continue
        if direction == "maximize" and goal.operator == "lte":
            warnings.warn(
                f"evaluator '{name}' maximizes but its goal is a ceiling (lte); did you mean direction='minimize'?",
                stacklevel=2,
            )
        elif direction == "minimize" and goal.operator == "gte":
            warnings.warn(
                f"evaluator '{name}' minimizes but its goal is a floor (gte); did you mean direction='maximize'?",
                stacklevel=2,
            )


class Evaluator(BaseModel, EvaluatorFormatting):
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    description: str | None = None
    tags: list[str] = []
    # Required, except for the evaluators of an ``EvaluatorGroup``: the group's scorer scores them.
    scorer: ScoreFunction | None = None
    num_scores: Annotated[int, Field(ge=1, le=100)] = 1
    goal: GoalSpec | None = None
    aggregate_goal: GoalSpec | None = None
    # The complete, ordered list of user-facing run-level statistics. Two modes:
    #   * omitted (``None``): preserve historical behavior — Studio computes the default statistics
    #     for the detected score type (numeric: avg, min, max, std, count).
    #   * explicit (a list, possibly empty): authoritative. Compute and expose exactly these, with no
    #     implicit defaults added; ``[]`` means the evaluator has no user-facing run-level statistics.
    # The first effective statistic is the headline value for compact display.
    statistics: list[StatisticSpec] | None = None
    # Metric semantics used by the optimizer objective (and by display/reporting in ``run``).
    # ``weight`` is optimization pressure — 0 makes this a pure constraint (excluded from the
    # objective, its ``goal`` still gates). ``direction`` says which way is better; left ``None``
    # it's inferred from the goal (gte → maximize, lte → minimize). With neither, AI Studio shows no
    # direction, and the optimizer still maximizes it. ``min_value``/``max_value`` are
    # the normalization window: left unset (``None``) they stay *unspecified* — the objective
    # falls back to [0,1] for scoring, but nothing fabricates a bound for a metric the user never
    # scoped (so the UI can auto-scale instead of pretending max=1). Set both to declare a scale.
    weight: float = 1.0
    direction: Literal["maximize", "minimize"] | None = None
    min_value: float | None = None
    max_value: float | None = None
    # How AI Studio renders this evaluator's values (percent, integer, unit, decimals). Display only.
    display: Display | None = None

    @model_validator(mode="after")
    def _check_metric_semantics(self) -> "Evaluator":
        _validate_normalization_window(self.min_value, self.max_value)
        check_statistic_goal_metric(self.name, self.goal)
        check_statistic_goal_metric(self.name, self.aggregate_goal)
        if self.display is not None and self.display.metric is not None:
            msg = f"evaluator '{self.name}': Display(metric=...) is only allowed on a RunEvaluator"
            raise ValueError(msg)
        _validate_statistics_declaration(self.name, self.statistics, self.aggregate_goal)
        _warn_goals_outside_window(self.name, (self.goal, self.aggregate_goal), self.min_value, self.max_value)
        _warn_direction_gate_mismatch(self.name, self.direction, (self.goal, self.aggregate_goal))
        return self

    def _display_list(self) -> list[Display]:
        return [self.display] if self.display is not None else []

    def _value_direction(self) -> DirectionName | None:
        # Declared, or inferred from the goals; None when neither says which way is better.
        from mistralai.evaluations.optimization.objective import declared_direction

        return declared_direction(self)


class EvaluatorGroup(BaseModel):
    """Several evaluators scored by one scorer call, e.g. an LLM judge grading several criteria at once.

    The scorer returns ``{evaluator name: score}``. Each evaluator of the group is a regular evaluator in
    AI Studio (its own column, statistics and goal); only the scoring call is shared. ``num_scores`` is set
    on the group: each of its calls scores every evaluator of the group.
    """

    name: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    description: str | None = None
    scorer: GroupScoreFunction
    evaluators: Annotated[list[Evaluator], Field(min_length=1)]
    num_scores: Annotated[int, Field(ge=1, le=100)] = 1

    @model_validator(mode="after")
    def _check_members(self) -> "EvaluatorGroup":
        names = [evaluator.name for evaluator in self.evaluators]
        duplicates = sorted({name for name in names if names.count(name) > 1})
        if duplicates:
            msg = f"evaluator group '{self.name}': duplicate evaluator name(s) {duplicates}"
            raise ValueError(msg)
        for evaluator in self.evaluators:
            if evaluator.scorer is not None:
                msg = (
                    f"evaluator group '{self.name}': evaluator '{evaluator.name}' must not have a scorer, "
                    "the group's scorer scores it"
                )
                raise ValueError(msg)
            if evaluator.num_scores != 1:
                msg = f"evaluator group '{self.name}': set num_scores on the group, not on evaluator '{evaluator.name}'"
                raise ValueError(msg)
        return self


def expand_evaluator_groups(
    evaluators: "Sequence[Evaluator | EvaluatorGroup | Mapping[str, Any]]",
) -> "tuple[list[Any], list[EvaluatorGroup]]":
    """Expand groups into their evaluators, in declaration order, and return them with the groups.

    An expanded group evaluator takes the group's ``num_scores``. Other entries are kept as they are.
    """
    flat: list[Any] = []
    groups: list[EvaluatorGroup] = []
    for item in evaluators:
        if not isinstance(item, EvaluatorGroup):
            flat.append(item)
            continue
        groups.append(item)
        flat.extend(member.model_copy(update={"num_scores": item.num_scores}) for member in item.evaluators)
    return flat, groups


def check_evaluator_scorers(evaluators: "Sequence[Evaluator | EvaluatorGroup]") -> None:
    """Reject an evaluator declared outside a group without a scorer (only a group may score it)."""
    for evaluator in evaluators:
        if isinstance(evaluator, Evaluator) and evaluator.scorer is None:
            msg = (
                f"evaluator '{evaluator.name}' has no scorer: give it one, or declare it in the "
                "evaluators of an EvaluatorGroup"
            )
            raise ValueError(msg)


class _StripNoneSystemMixin(BaseModel):
    """Strip ``system: None`` before Pydantic validation.

    ``system`` is deliberately typed as non-optional for callback ergonomics:
    accessing ``ctx.system.params`` when ``evaluation.run(system=...)`` was omitted
    fails fast at runtime with an ``AttributeError``.

    Pydantic v2 strict validation rejects ``None`` for a non-Optional field, so we
    strip the key before validation and let the default (``None``) kick in.  This is
    required for round-trip serialisation through Temporal.
    """

    @model_validator(mode="before")
    @classmethod
    def _strip_none_system(cls, data: Any) -> Any:
        if isinstance(data, dict) and data.get("system") is None:
            data.pop("system", None)
        return data


class TaskContext(_StripNoneSystemMixin):
    input_record: dict[str, Any]
    system: "System" = None  # type: ignore[assignment]
    metadata: dict[str, Any] = Field(default_factory=dict)
    # Which of the record's ``num_generations`` attempts this call produces, from 0.
    generation_index: int = 0
    # The agent to run when the system is an ``AgentSystem``, with its overrides applied:
    # ``await ctx.agent.run(...)``. None otherwise. Never serialized.
    agent: Any = Field(default=None, exclude=True)


class ScorerContext(_StripNoneSystemMixin):
    input_record: dict[str, Any]
    output: Any = None
    system: "System" = None  # type: ignore[assignment]
    metadata: dict[str, Any] = Field(default_factory=dict)
    # Which of the record's generations ``output`` comes from, from 0 (its position in ``record.generations``).
    generation_index: int = 0
    # Persisted record- and generation-level metadata. Empty during the initial ``run`` (record
    # metadata is derived after scoring), but populated when ``rescore`` hydrates a persisted run —
    # so a scorer can read durable grading artifacts captured at execution time (e.g. via a
    # ``record_metadata`` callback) even after the original environment is gone.
    record_metadata: dict[str, JsonValue] = Field(default_factory=dict)
    generation_metadata: dict[str, JsonValue] = Field(default_factory=dict)


class RecordMetadataContext(_StripNoneSystemMixin):
    """Context passed to a ``record_metadata`` callback.

    Handed to the callback once a record's task and scorers have finished, so it can
    derive per-record metadata (stored on ``EvaluationRunRecord.metadata``) from the
    task outputs and scores. ``metadata`` carries the run-level metadata for reference.
    """

    input_record: dict[str, Any]
    record: "EvaluationRunRecord"
    system: "System" = None  # type: ignore[assignment]
    metadata: dict[str, JsonValue] = Field(default_factory=dict)


class RunEvaluatorRecord(BaseModel):
    input: InputRecord
    output: "EvaluationRunRecord"


class RunEvaluatorContext(BaseModel):
    records: list[RunEvaluatorRecord]
    statistics: dict[str, EvaluatorStatistics]
    metadata: dict[str, JsonValue]
    system: "System | None" = None


class RunMetadataContext(BaseModel):
    """Context passed to a run-level ``metadata`` callback.

    Handed to the callback after the whole run (tasks, scorers and run evaluators) has
    finished, so it can derive run-level metadata from the aggregated results.
    """

    records: list[RunEvaluatorRecord]
    statistics: dict[str, EvaluatorStatistics]
    run_scores: dict[str, "_Score"]
    metadata: dict[str, JsonValue]
    system: "System | None" = None


class RunEvaluator(BaseModel, EvaluatorFormatting):
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    description: str | None = None
    tags: list[str] = []
    scorer: RunEvaluatorFunction
    # One goal or a list, all of which must pass. ``metric=None`` checks the score's ``value``; otherwise
    # ``metric`` names one of the score's ``metrics``. A goal on a metric the scorer does not return fails.
    goal: GoalSpec | list[GoalSpec] | None = None
    # Metric semantics for the run-level metric — which way is better (``direction``; inferred from
    # the goal when unset) and the display/normalization window (``min_value``/``max_value``). No
    # ``weight``: run evaluators aren't part of the optimizer objective. ``direction`` takes the main
    # value's direction, a ``Direction`` (``Direction.minimize(metric="missing")``), or a list of both. A
    # metric's direction is never inferred.
    direction: DirectionName | Direction | list[DirectionName | Direction] | None = None
    min_value: float | None = None
    max_value: float | None = None
    # How AI Studio renders this evaluator's values (percent, integer, unit, decimals). Display only. A
    # ``Display`` without ``metric`` formats the value and is the default of every metric; a
    # ``Display(metric=...)`` overrides it for one metric.
    display: Display | list[Display] | None = None

    @model_validator(mode="after")
    def _check_metric_semantics(self) -> "RunEvaluator":
        _validate_normalization_window(self.min_value, self.max_value)
        for goal in self.goals:
            if goal.metric is not None:
                check_metric_name(goal.metric)
            if goal.min_coverage is not None:
                msg = f"run evaluator '{self.name}': min_coverage is only supported on Evaluator goals"
                raise ValueError(msg)
        check_unique_targets(self.name, [goal.metric for goal in self.goals], "goals")
        check_unique_targets(self.name, [spec.metric for spec in self.displays], "displays")
        check_unique_targets(self.name, [direction.metric for direction in self.directions], "directions")
        _warn_statistic_goal_metrics(self.name, self.goals)
        value_goals = [goal for goal in self.goals if goal.metric is None]
        _warn_goals_outside_window(self.name, value_goals, self.min_value, self.max_value)
        _warn_direction_gate_mismatch(self.name, self.value_direction, value_goals)
        return self

    @property
    def goals(self) -> list[GoalSpec]:
        """Every goal, whether declared as one goal or a list."""
        if self.goal is None:
            return []
        if isinstance(self.goal, GoalSpec):
            return [self.goal]
        return list(self.goal)

    @property
    def displays(self) -> list[Display]:
        """Every display format, whether declared as one ``Display`` or a list."""
        if self.display is None:
            return []
        if isinstance(self.display, Display):
            return [self.display]
        return list(self.display)

    @property
    def directions(self) -> list[Direction]:
        """Every declared direction, the main value's included (``metric=None``)."""
        if self.direction is None:
            return []
        entries = self.direction if isinstance(self.direction, list) else [self.direction]
        return [Direction(direction=entry) if isinstance(entry, str) else entry for entry in entries]

    @property
    def value_direction(self) -> DirectionName | None:
        """The main value's explicit direction (None = inferred from a gte/lte goal on the value, else none)."""
        return next((d.direction for d in self.directions if d.metric is None), None)

    @property
    def metric_directions(self) -> list[Direction]:
        """The declared direction of each metric."""
        return [d for d in self.directions if d.metric is not None]

    def _display_list(self) -> list[Display]:
        return self.displays

    def _value_direction(self) -> DirectionName | None:
        # Declared, or inferred from the goal on the value; None when neither says which way is better.
        from mistralai.evaluations.optimization.objective import run_declared_direction

        return run_declared_direction(self)

    def _metric_direction(self, metric: str) -> DirectionName | None:
        return next((d.direction for d in self.metric_directions if d.metric == metric), None)


def _warn_statistic_goal_metrics(name: str, goals: Sequence[GoalSpec]) -> None:
    # Before metrics existed, `metric="avg"` on a run evaluator goal was ignored (the goal checked the value).
    # It now checks a metric named "avg", which fails when the scorer does not return one.
    for goal in goals:
        if goal.metric in STATISTIC_GOAL_METRICS:
            warnings.warn(
                f"run evaluator '{name}': goal metric '{goal.metric}' now targets a score metric named "
                f"'{goal.metric}' (a run evaluator has no statistics). Drop metric= to check the score's value.",
                stacklevel=3,
            )


class Evaluation(BaseModel):
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)] | None = None
    slug: str | None = None

    @model_validator(mode="after")
    def check_at_least_one_identifier(self) -> "Evaluation":
        if self.name is None and self.slug is None:
            msg = "At least one of 'name' or 'slug' must be provided"
            raise ValueError(msg)
        return self


class Score(BaseModel):
    """Public return type for scorer functions. Users can return this to attach rationale and metadata to a score."""

    value: JsonValue | None = None
    rationale: str | None = None
    metadata: dict[str, JsonValue] = {}
    # ``RunEvaluator`` scores only: other numbers from the same computation (bounds, percentiles, counts),
    # shown next to ``value`` in the order returned and targetable by a goal, a display and a direction.
    # Finite numbers, at most 100, names of 1 to 100 characters other than "value".
    metrics: dict[str, float] = {}

    @field_validator("metrics", mode="before")
    @classmethod
    def _check_metrics(cls, metrics: Any) -> Any:
        return validate_metrics(metrics)


class _Score(Score):
    """Internal score record. Extends Score with status/error tracking for the execution pipeline."""

    status: Literal["success", "error"] = "success"
    error: str | None = None


class Generation(BaseModel):  # Single output variant. Can have multiple scores for each evaluator.
    output: Any = None
    scores: dict[str, list[_Score]] = {}  # Multiple scores per evaluator
    statistics: dict[str, EvaluatorStatistics] = {}  # Aggregated statistics for each evaluator
    metadata: dict[str, JsonValue] = {}
    status: Literal["success", "error"] = "success"
    error: str | None = None


class EvaluationRunRecord(BaseModel):  # Single input. Can have multiple output variants (generations).
    input_record: InputRecord
    dataset_record_id: str | None = None
    generations: list[Generation] = []
    statistics: dict[str, EvaluatorStatistics] = {}  # Aggregated statistics across all generations for this record
    metadata: dict[str, JsonValue] = {}


def _count_failed_records(
    records: Sequence[EvaluationRunRecord],
    num_generations: int | None = None,
    num_scores: Mapping[str, int] | None = None,
) -> int:
    """Records ``retry_failed_records()`` would run again, as the backend selects them: a generation or a
    score in error, another number of generations than ``num_generations``, or another number of scores
    than an evaluator's ``num_scores`` (when given)."""
    return sum(1 for record in records if _record_failed(record, num_generations, num_scores or {}))


def _record_failed(record: EvaluationRunRecord, num_generations: int | None, num_scores: Mapping[str, int]) -> bool:
    if num_generations is not None and len(record.generations) != num_generations:
        return True
    return any(_generation_failed(generation, num_scores) for generation in record.generations)


def _generation_failed(generation: Generation, num_scores: Mapping[str, int]) -> bool:
    """The task failed, a score is in error, or an evaluator has another number of scores than ``num_scores``."""
    return generation.status == "error" or bool(_failed_evaluators(generation, num_scores))


def _failed_evaluators(generation: Generation, num_scores: Mapping[str, int]) -> set[str]:
    """The evaluators of ``generation`` with a score in error or another number of scores than ``num_scores``."""
    in_error = {name for name, scores in generation.scores.items() if any(score.status == "error" for score in scores)}
    miscounted = {name for name, count in num_scores.items() if len(generation.scores.get(name, [])) != count}
    return in_error | miscounted


class _EvaluationRunConfig(BaseModel):
    evaluation_slug: str | None = None
    name: Annotated[str, StringConstraints(min_length=1, max_length=MAX_LONG_NAME_LENGTH)] | None = None
    description: str | None = None
    metadata: dict[str, JsonValue] = {}
    dataset_id: str | None = None
    task: TaskFunction
    tags: list[str] = []
    # Groups are expanded into ``evaluators`` (one entry per evaluator of the group) and kept in
    # ``evaluator_groups``, which execution uses to call each group's scorer once per scoring.
    evaluators: list[Evaluator]
    evaluator_groups: list[EvaluatorGroup] = []
    run_evaluators: list[RunEvaluator] = []
    system: System | None = None

    @model_validator(mode="before")
    @classmethod
    def _expand_evaluator_groups(cls, data: Any) -> Any:
        if not isinstance(data, dict) or "evaluators" not in data:
            return data
        flat, groups = expand_evaluator_groups(data["evaluators"])
        if not groups:
            return data
        return {**data, "evaluators": flat, "evaluator_groups": [*data.get("evaluator_groups", []), *groups]}

    @model_validator(mode="after")
    def check_unique_evaluator_names(self) -> "_EvaluationRunConfig":
        gen_names = [e.name for e in self.evaluators]
        run_names = [e.name for e in self.run_evaluators]
        all_names = gen_names + run_names
        if len(all_names) != len(set(all_names)):
            msg = "Evaluator names must be unique across evaluators and run_evaluators"
            raise ValueError(msg)
        group_names = [group.name for group in self.evaluator_groups]
        if len(group_names) != len(set(group_names)):
            msg = "Evaluator group names must be unique"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def _resolve_pass_statistic_k(self) -> "_EvaluationRunConfig":
        # pass@k / pass^k with k=None default to the run's num_generations: resolve them here so the
        # declaration sent to the backend (and used for local statistics) always carries an explicit k.
        self.evaluators = [
            evaluator.model_copy(
                update={"statistics": resolve_pass_statistic_k(evaluator.statistics, self.num_generations)}
            )
            for evaluator in self.evaluators
        ]
        return self

    num_generations: Annotated[int, Field(ge=1, le=100)] = 1


class EvaluationRun(_EvaluationRunConfig):
    dataset: Sequence[InputRecord]
    # The agent handed to the task as ``ctx.agent`` when the system is an ``AgentSystem``.
    agent: Any = Field(default=None, exclude=True)
    output_records: list[EvaluationRunRecord] = []
    statistics: dict[str, EvaluatorStatistics] = {}  # Aggregated statistics across all records
    run_scores: dict[str, _Score] = {}  # Results from run-level evaluators

    run_id: str | None = None
    run_url: str | None = None
    # Lifecycle status of the backend run. None on the local path (no backend run); set to `completed`
    # once the remote run settles (or `failed` is persisted server-side on a fatal error).
    status: RunStatus | None = None
    # AI Studio's verdict once the run completes: True when every goal passes, False when one fails,
    # None without goals, on the local path, or when the run could not be finalized.
    passed: bool | None = None
    # Per evaluator goal results behind ``passed``, as ``get_run()`` returns them. Empty on the local path.
    goal_results: dict[str, GoalResult] = {}
    # (group name, key) pairs already warned about: an unknown key returned by a group scorer is
    # reported once per run, not once per generation.
    _warned_group_keys: set[tuple[str, str]] = PrivateAttr(default_factory=set)
    # Generations whose task failed because an API refused its credentials (HTTP 401 or 403), and the
    # last such error: a local run where every generation failed this way measured nothing.
    _auth_failed_generations: int = PrivateAttr(default=0)
    _auth_failure: str | None = PrivateAttr(default=None)
    # What the run keeps local, and the ID it gave each record in AI Studio (in ``output_records``
    # order): a retry of a run that kept fields local selects its failed records by these IDs.
    _redaction: Redaction | None = PrivateAttr(default=None)
    _record_ids: list[str] = PrivateAttr(default_factory=list)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def failed_record_count(self) -> int:
        """Records whose task or a score failed, out of ``len(output_records)``: what failed is not in the
        statistics, and ``retry_failed_records()`` runs these records again."""
        return len(self._failed_record_indices())

    def _failed_record_indices(self) -> list[int]:
        num_scores = {evaluator.name: evaluator.num_scores for evaluator in self.evaluators}
        return [
            index
            for index, record in enumerate(self.output_records)
            if _record_failed(record, self.num_generations, num_scores)
        ]

    def show(self, mode: Mode = "text", level: Level = "run") -> None:
        show_run(self, mode=mode, level=level)


class RetryFailedRecordsResult(BaseModel):
    run_id: str
    retried_count: int
    patched_count: int
    run_scores_recomputed: bool
    # The retried records, by their ID in the run (as listed by the run's records), in dataset order.
    records: dict[str, EvaluationRunRecord] = Field(default_factory=dict)


class StaleRunEvaluatorWarning(UserWarning):
    """Warns that rescoring generation evaluators may have left persisted run-evaluator scores stale.

    Run-evaluator functions are not persisted and their dependency on generation scores is opaque, so
    ``rescore`` cannot know whether a run evaluator it was not asked to recompute is now stale. It
    surfaces the risk through this warning rather than silently deleting or recomputing those scores.
    """


class RescoreResult(BaseModel):
    run_id: str
    # The rescored run's page in AI Studio. None without a console URL, or when the run could not be read.
    run_url: str | None = None
    # AI Studio's verdict after the rescore, as ``EvaluationRun.passed``: True when every goal passes, False
    # when one fails, None without goals or when the run could not be read.
    passed: bool | None = None
    # Per evaluator goal results behind ``passed``, as ``EvaluationRun.goal_results``.
    goal_results: dict[str, GoalResult] = {}
    scored_generation_count: int = 0
    run_scores_recomputed: list[str] = []
    # Persisted run evaluators that may now be stale because generation scores changed but the caller
    # did not pass them through ``run_evaluators=`` to be recomputed (see StaleRunEvaluatorWarning).
    potentially_stale_run_evaluators: list[str] = []


# Models whose annotations forward-reference a class defined further down this file (or a
# PEP 695 alias that does) are left incomplete by Pydantic: their ``__pydantic_serializer__``
# stays a ``MockValSer`` placeholder. Validating them is enough to trigger the lazy rebuild,
# but validating *through* another model or a ``TypeAdapter`` is not — the nested schema is
# inlined and the class keeps its placeholder. Any code that then serialises an instance by
# type inference (``pydantic_core.to_json``, or dumping a model with a loosely-typed field)
# reads that placeholder and raises ``TypeError: 'MockValSer' object is not an instance of
# 'SchemaSerializer'``. Rebuilding here makes every model fully defined at import time.
# ``tests/test_models_fully_defined.py`` guards against new ones appearing.
for _model in (
    Evaluator,
    EvaluatorGroup,
    RecordMetadataContext,
    RunEvaluatorRecord,
    RunEvaluatorContext,
    RunMetadataContext,
    RunEvaluator,
):
    _model.model_rebuild()
del _model
