"""Python models for the shared Raindrop eval wire contract."""

from __future__ import annotations

from typing import Annotated, Any, Callable, Literal, Union
from uuid import UUID

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    StrictBool,
    StrictInt,
    StrictFloat,
    StrictStr,
    field_validator,
    model_validator,
)
from pydantic.alias_generators import to_camel

Output = Literal["boolean", "score", "number", "preference"]


class Model(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
        arbitrary_types_allowed=True,
        allow_inf_nan=False,
    )

    def wire(self) -> dict[str, Any]:
        data = self.model_dump(mode="json", by_alias=True)
        for name, field in type(self).model_fields.items():
            if field.exclude:
                continue
            key = field.serialization_alias or field.alias or name
            value = getattr(self, name)
            if value is None and not field.is_required():
                data.pop(key, None)
            elif isinstance(value, Model):
                data[key] = value.wire()
            elif isinstance(value, list):
                data[key] = [
                    entry.wire() if isinstance(entry, Model) else encoded
                    for entry, encoded in zip(value, data[key])
                ]
        return data


class BooleanThreshold(Model):
    equals: StrictBool


class NumericThreshold(Model):
    gte: StrictFloat | None = None
    lte: StrictFloat | None = None

    @model_validator(mode="after")
    def check_bounds(self) -> NumericThreshold:
        if self.gte is None and self.lte is None:
            raise ValueError("A numeric threshold needs gte or lte")
        if self.gte is not None and self.lte is not None and self.gte > self.lte:
            raise ValueError("Lower threshold cannot exceed upper threshold")
        return self


Threshold = BooleanThreshold | NumericThreshold


class VerdictModel(Model):
    @field_validator("note", mode="before", check_fields=False)
    @classmethod
    def trim_note(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value


class BooleanVerdict(VerdictModel):
    passed: StrictBool = Field(alias="pass")
    note: str | None = Field(default=None, min_length=1, max_length=600)


class ScoreVerdict(VerdictModel):
    score: StrictInt = Field(ge=1, le=5)

    @field_validator("score", mode="before")
    @classmethod
    def integral_number(cls, value: Any) -> Any:
        return int(value) if isinstance(value, float) and value.is_integer() else value

    note: str | None = Field(default=None, min_length=1, max_length=600)


class NumberVerdict(VerdictModel):
    value: StrictFloat
    note: str | None = Field(default=None, min_length=1, max_length=600)


class PreferenceVerdict(VerdictModel):
    preference: Literal["A", "B", "tie"]
    note: str | None = Field(default=None, min_length=1, max_length=600)


Verdict = BooleanVerdict | ScoreVerdict | NumberVerdict | PreferenceVerdict


def parse_verdict(output: Output, value: Any) -> dict[str, Any]:
    cls = {
        "boolean": BooleanVerdict,
        "score": ScoreVerdict,
        "number": NumberVerdict,
        "preference": PreferenceVerdict,
    }[output]
    if isinstance(value, cls):
        return value.wire()
    return cls.model_validate(value).wire()


class MessageModel(Model):
    # OpenAI's chat message keys (tool_calls, tool_call_id, image_url) stay snake_case on the wire.
    model_config = ConfigDict(alias_generator=None, extra="ignore")


class TextPart(MessageModel):
    type: Literal["text"]
    text: StrictStr


class ImageUrl(MessageModel):
    url: StrictStr = Field(min_length=1)
    detail: StrictStr | None = None


class ImagePart(MessageModel):
    type: Literal["image_url"]
    image_url: ImageUrl


MessageContent = Union[
    StrictStr,
    Annotated[
        list[Annotated[Union[TextPart, ImagePart], Field(discriminator="type")]],
        Field(min_length=1),
    ],
]


class ToolCallFunction(MessageModel):
    name: StrictStr = Field(min_length=1, max_length=200)
    arguments: StrictStr


class ToolCall(MessageModel):
    id: StrictStr = Field(min_length=1, max_length=200)
    type: Literal["function"]
    function: ToolCallFunction


class SystemMessage(MessageModel):
    role: Literal["system", "developer"]
    content: MessageContent
    name: StrictStr | None = None


class UserMessage(MessageModel):
    role: Literal["user"]
    content: MessageContent
    name: StrictStr | None = None


class AssistantMessage(MessageModel):
    role: Literal["assistant"]
    content: MessageContent | None
    tool_calls: list[ToolCall] | None = Field(default=None, min_length=1)
    name: StrictStr | None = None


class ToolMessage(MessageModel):
    role: Literal["tool"]
    tool_call_id: StrictStr = Field(min_length=1)
    content: MessageContent


ReplayMessage = Annotated[
    Union[SystemMessage, UserMessage, AssistantMessage, ToolMessage],
    Field(discriminator="role"),
]


class ReplayRow(Model):
    id: StrictStr = Field(min_length=1, max_length=512)
    input: JsonValue
    history: list[ReplayMessage] = Field(default_factory=list)
    """OpenAI-style messages the agent saw before `input`, oldest first."""
    outputs: dict[str, JsonValue] = Field(default_factory=dict)
    reference_output: ReferenceOutput | None = None
    labels: dict[str, JsonValue] = Field(default_factory=dict)
    metadata: dict[str, StrictStr] = Field(default_factory=dict)

    @field_validator("id")
    @classmethod
    def clean_id(cls, value: str) -> str:
        if value != value.strip():
            raise ValueError("Row id cannot have surrounding whitespace")
        return value


def dataset_uuid(value: str | UUID) -> UUID:
    try:
        return UUID(str(value).strip())
    except ValueError:
        raise ValueError("Use the dataset id (UUID) from Raindrop, not the dataset slug") from None


class DatasetColumn(Model):
    model_config = ConfigDict(extra="ignore")

    name: str
    role: Literal["input", "history", "output", "label", "metadata"]
    type: str | None = None
    is_reference: bool = Field(default=False, serialization_alias="is_reference")
    of: list[str] = Field(default_factory=list)


class DatasetIdentity(Model):
    model_config = ConfigDict(extra="ignore")

    id: UUID
    slug: str
    name: str
    columns: list[DatasetColumn]
    version_id: UUID | None = Field(serialization_alias="version_id")
    version_number: StrictInt | None = Field(serialization_alias="version_number")

    @field_validator("columns", mode="before")
    @classmethod
    def ignore_unknown_columns(cls, value: Any) -> Any:
        if not isinstance(value, list):
            return value
        return [
            column for column in value
            if not isinstance(column, dict)
            or column.get("role") in ("input", "history", "output", "label", "metadata")
        ]


class DatasetRow(Model):
    model_config = ConfigDict(extra="ignore")

    id: str
    values: dict[str, JsonValue]
    tags: list[str]


class Dataset(Model):
    model_config = ConfigDict(extra="ignore")

    dataset: DatasetIdentity
    rows: list[DatasetRow]

    @property
    def scenarios(self) -> list[ReplayRow]:
        """Project raw rows into the scenarios passed to the agent's input mapper."""
        from .datasets import replay_row

        return [replay_row(self.dataset.columns, row) for row in self.rows]

    @model_validator(mode="after")
    def unique_rows(self) -> Dataset:
        if len({row.id for row in self.rows}) != len(self.rows):
            raise ValueError("Duplicate dataset row ids")
        return self


class ReferenceColumnSource(Model):
    column: str


class BaselineRunSource(Model):
    baseline_run_id: UUID


class ReferenceOutput(Model):
    source: ReferenceColumnSource | BaselineRunSource
    kind: Literal["json", "trace"]
    value: JsonValue
    trace: dict[str, Any] | None = None


class ProgramIdentity(Model):
    eval_id: UUID = Field(validation_alias=AliasChoices("evalId", "graderId", "grader_id"))
    program_version: StrictInt = Field(gt=0)

    @property
    def grader_id(self) -> UUID:
        return self.eval_id


class EvalProgram(Model):
    kind: Literal["program"] = "program"
    slug: str = Field(max_length=64, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    name: str = Field(min_length=1, max_length=120)
    output: Output
    scope: Literal["trace"] = "trace"
    execution_mode: Literal["deterministic", "judge"]
    source: str = Field(min_length=1)
    description: str | None = Field(default=None, max_length=2000)
    intent: str = Field(min_length=1, max_length=10000)
    rules: list[str] = Field(default_factory=list, max_length=12)
    expected: ProgramIdentity | None = None


class LocalEvaluatorContext(Model):
    trace: dict[str, Any]
    reference_output: ReferenceOutput | None = None
    row_metadata: dict[str, str]


class LocalEvaluator(Model):
    slug: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    name: str = Field(min_length=1, max_length=120)
    output: Output
    scope: Literal["row"] = "row"
    requires_reference: bool = False
    judge: Callable[[LocalEvaluatorContext], Any] = Field(exclude=True)


class SuiteVerdictCriteria(Model):
    """Pass/fail limits on a grader's figure for the whole run.

    `min` and `max` bound the figure (pass rate, mean score, mean, or win rate);
    `max_drop` and `max_rise` bound its change from the baseline run.
    """

    min: StrictFloat | None = None
    max: StrictFloat | None = None
    max_drop: StrictFloat | None = Field(default=None, ge=0)
    max_rise: StrictFloat | None = Field(default=None, ge=0)


class Evaluator(Model):
    evaluator: Any = Field(validation_alias=AliasChoices("evaluator", "grader"))
    threshold: Threshold | None = None
    criteria: SuiteVerdictCriteria | None = None

    @property
    def grader(self) -> Any:
        return self.evaluator

    @model_validator(mode="after")
    def check(self) -> Evaluator:
        value = self.evaluator
        if isinstance(value, str):
            self.evaluator = value.strip()
            if not self.evaluator:
                raise ValueError("Grader reference cannot be empty")
        elif (
            not isinstance(value, (LocalEvaluator, EvalProgram))
            and getattr(value, "kind", None) != "portable"
        ):
            raise ValueError("Expected a saved grader slug or defined grader")
        else:
            validate_threshold(value.output, self.threshold)
        return self


class Eval(Model):
    """One scenario paired with the graders that assess it."""

    scenario: ReplayRow
    graders: list[Evaluator] = Field(min_length=1)


MAX_REPETITIONS = 20
RepetitionCount = Annotated[StrictInt, Field(ge=1, le=MAX_REPETITIONS)]


class RepetitionSettings(Model):
    """A count for every row, with per-row overrides keyed by dataset row id."""

    default: RepetitionCount | None = None
    rows: dict[str, RepetitionCount] = Field(default_factory=dict)


Repetitions = Union[RepetitionCount, RepetitionSettings]
"""How often each row runs: one count for every row, or a default with per-row overrides."""


class EvalSuite(Model):
    @field_validator("concurrency", mode="before")
    @classmethod
    def integral_concurrency(cls, value: Any) -> Any:
        return int(value) if isinstance(value, float) and value.is_integer() else value

    name: str = Field(min_length=1)
    dataset: UUID
    dataset_version_id: UUID | None = None
    evaluators: list[Evaluator] = Field(
        min_length=1, validation_alias=AliasChoices("evaluators", "graders")
    )
    concurrency: StrictInt = Field(default=4, gt=0)
    trace_wait_ms: StrictFloat = Field(default=60000, ge=0)
    eval_wait_ms: StrictFloat = Field(
        default=600000,
        ge=0,
        validation_alias=AliasChoices("evalWaitMs", "graderWaitMs", "grader_wait_ms"),
    )
    eval_poll_interval_ms: StrictFloat = Field(
        default=2000,
        gt=0,
        validation_alias=AliasChoices(
            "evalPollIntervalMs", "graderPollIntervalMs", "grader_poll_interval_ms"
        ),
    )
    repetitions: Repetitions | None = None
    """Run rows more than once (1 to 20). Retries (`attempt`) stay inside one repetition."""
    baseline: str | None = Field(default=None, min_length=1, max_length=400)
    """Branch name or commit SHA whose newest completed run `max_drop`/`max_rise` compare to."""
    run: Callable[[JsonValue], Any] | None = Field(default=None, exclude=True)
    agent: Any = Field(default=None, exclude=True)

    @property
    def graders(self) -> list[Evaluator]:
        return self.evaluators

    @property
    def grader_wait_ms(self) -> float:
        return self.eval_wait_ms

    @property
    def grader_poll_interval_ms(self) -> float:
        return self.eval_poll_interval_ms

    @field_validator("dataset", mode="before")
    @classmethod
    def check_dataset(cls, value: str | UUID) -> UUID:
        return dataset_uuid(value)

    @model_validator(mode="after")
    def valid(self) -> EvalSuite:
        if (self.run is None) == (self.agent is None):
            raise ValueError("Bind exactly one local run callback or agent")
        names = [evaluator_name(entry) for entry in self.evaluators]
        if len(set(names)) != len(names):
            raise ValueError("Graders in an eval set must be unique")
        self.name = self.name.strip()
        if not self.name:
            raise ValueError("Eval set name cannot be empty")
        return self


def suite_verdict_config(
    suite: EvalSuite, baseline: str | None
) -> dict[str, Any] | None:
    """The run's stored pass/fail criteria, or None if no grader sets any."""
    if all(entry.criteria is None for entry in suite.evaluators):
        return None
    return {
        "baseline": baseline,
        "evaluators": [
            {
                "evaluator": evaluator_name(entry),
                **({"criteria": entry.criteria.wire()} if entry.criteria else {}),
            }
            for entry in suite.evaluators
        ],
    }


class AgentEndpoint(Model):
    """A saved agent endpoint that Raindrop calls for every row."""

    endpoint_id: UUID
    agent: str = Field(min_length=1)


class Destination(Model):
    kind: Literal["raindrop"] = "raindrop"
    query_url: str | None = None
    replay_ingest_url: str | None = None


class Selection(Model):
    dataset: Dataset
    row_ids: list[str] = Field(
        min_length=1, validation_alias=AliasChoices("rowIds", "scenarioIds", "scenario_ids")
    )

    @property
    def scenario_ids(self) -> list[str]:
        return self.row_ids


class Counts(Model):
    total: StrictInt = Field(ge=0)
    pending: StrictInt = Field(ge=0)
    done: StrictInt = Field(ge=0)
    missing: StrictInt = Field(ge=0)


class VerdictAssessment(Model):
    state: Literal["passed", "failed", "measurement", "errored", "ungraded"]
    evaluator: str = Field(validation_alias=AliasChoices("evaluator", "grader"))
    verdict: dict[str, Any]

    @property
    def grader(self) -> str:
        return self.evaluator


class RowResult(ReplayRow):
    """One run of a dataset row. `id` is the run's own key, unique in the eval set run."""

    dataset_row_id: str | None = None
    """The dataset row this run belongs to; equals `id` for a row's first run."""
    repetition: StrictInt = Field(default=0, ge=0)
    """Zero-based index among the row's planned runs."""
    attempt: StrictInt = Field(default=0, ge=0)
    status: Literal["pending", "done", "missing"]
    trace_id: str | None = None
    error: str | None = None
    verdicts: list[VerdictAssessment] = Field(default_factory=list)


class RepetitionSummary(Model):
    """How one grader did across the repetitions of each row.

    Only a verdict of fail is a fail. A run the grader errored on is counted in
    `grader_errors`; it, an ungraded run and a run with no trace to grade are left
    out of the three shares.
    """

    evaluator: str = Field(validation_alias=AliasChoices("evaluator", "grader"))
    rows: StrictInt = Field(ge=0)
    """Rows with at least one passed or failed run."""
    runs: StrictInt = Field(ge=0)
    average: float | None = Field(...)
    """Share of runs that passed."""
    pass_at_k: float | None = Field(...)
    """Share of rows where at least one run passed."""
    pass_pow_k: float | None = Field(...)
    """Share of rows where every run passed."""
    grader_errors: StrictInt = Field(ge=0)

    @property
    def grader(self) -> str:
        return self.evaluator


def summarize_repetitions(rows: list[RowResult]) -> list[RepetitionSummary]:
    by_evaluator: dict[str, dict[str, list[bool]]] = {}
    grader_errors: dict[str, int] = {}
    for row in rows:
        for verdict in row.verdicts:
            if verdict.state in ("measurement", "ungraded"):
                continue
            by_row = by_evaluator.setdefault(verdict.evaluator, {})
            if verdict.state == "errored":
                grader_errors[verdict.evaluator] = grader_errors.get(verdict.evaluator, 0) + 1
                continue
            by_row.setdefault(row.dataset_row_id or row.id, []).append(
                verdict.state == "passed"
            )

    def share(count: int, total: int) -> float | None:
        return None if total == 0 else count / total

    summaries = []
    for evaluator, by_row in by_evaluator.items():
        grouped = list(by_row.values())
        runs = [passed for row in grouped for passed in row]
        summaries.append(
            RepetitionSummary(
                evaluator=evaluator,
                rows=len(grouped),
                runs=len(runs),
                average=share(sum(runs), len(runs)),
                pass_at_k=share(sum(any(row) for row in grouped), len(grouped)),
                pass_pow_k=share(sum(all(row) for row in grouped), len(grouped)),
                grader_errors=grader_errors.get(evaluator, 0),
            )
        )
    return summaries


def count_agent_errors(rows: list[RowResult]) -> int:
    """Runs that ended with an error and no trace to grade."""
    return sum(row.status == "missing" and row.error is not None for row in rows)


class SuiteRunVerdictComparison(Model):
    model_config = ConfigDict(extra="ignore")

    run_id: str
    branch: str | None
    commit_sha: str | None


class SuiteRunVerdictCheck(Model):
    model_config = ConfigDict(extra="ignore")

    evaluator: str | None = Field(validation_alias=AliasChoices("evaluator", "grader"))
    """The grader the check is on; None for the run's agent."""
    check: str
    result: Literal["passed", "failed", "skipped"]
    value: float | None
    limit: float | None
    note: str | None

    @property
    def grader(self) -> str | None:
        return self.evaluator


class SuiteRunVerdict(Model):
    """Raindrop's pass/fail decision for a run, against its criteria and any baseline."""

    model_config = ConfigDict(extra="ignore")

    status: Literal["pending", "passed", "failed"]
    compared_to: SuiteRunVerdictComparison | None
    checks: list[SuiteRunVerdictCheck]


class SuiteResult(Model):
    run_id: str
    name: str
    status: Literal["queued", "running", "complete", "failed"]
    counts: Counts
    traces_expire_at: str | None = None
    traces_expired: bool
    evaluators: list[dict[str, Any]] = Field(
        validation_alias=AliasChoices("evaluators", "graders")
    )
    rows: list[RowResult]
    repetitions: list[RepetitionSummary] | None = None
    """Present when a row ran more than once: average, pass@k and pass^k per grader."""
    agent_errors: StrictInt | None = None
    """Present with `repetitions`: runs that ended with an error and no trace to grade."""
    verdict: SuiteRunVerdict | None = None
    """Present when a grader set `criteria`: Raindrop's pass/fail decision for the run."""

    @field_validator("evaluators")
    @classmethod
    def wire_summaries(cls, entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
        for entry in entries:
            if "grader" in entry and "evaluator" not in entry:
                entry["evaluator"] = entry.pop("grader")
        return entries

    @property
    def graders(self) -> list[dict[str, Any]]:
        return [grader_summary(entry) for entry in self.evaluators]

    @property
    def passed(self) -> bool:
        latest = {row.id: row for row in sorted(self.rows, key=lambda row: row.attempt)}
        return (
            self.status == "complete"
            and self.counts.pending == 0
            and self.counts.missing == 0
            and self.counts.done == self.counts.total
            and len(latest) == self.counts.total
            and all(e.get("status") == "completed" for e in self.evaluators)
            and all(
                r.status == "done"
                and len(r.verdicts) == len(self.evaluators)
                and all(v.state in ("passed", "measurement") for v in r.verdicts)
                for r in latest.values()
            )
        )


def grader_summary(summary: dict[str, Any]) -> dict[str, Any]:
    """Translate only SDK-owned metadata. Preserve each grader's output verbatim."""
    names = {
        "evaluator": "grader",
        "evaluatorId": "graderId",
        "evalId": "graderId",
        "evalSlug": "graderSlug",
    }
    return {names.get(key, key): value for key, value in summary.items()}


def evaluator_name(entry: Evaluator) -> str:
    return entry.evaluator if isinstance(entry.evaluator, str) else entry.evaluator.slug


def validate_threshold(output: Output, threshold: Threshold | None) -> None:
    if threshold is None:
        return
    if output == "preference":
        raise ValueError("Preference graders do not accept thresholds")
    if output == "boolean":
        if not isinstance(threshold, BooleanThreshold):
            raise ValueError("Boolean graders require a boolean threshold")
    else:
        if not isinstance(threshold, NumericThreshold):
            raise ValueError("Numeric graders require a numeric threshold")
        if output == "score" and any(
            v is not None and not 1 <= v <= 5 for v in (threshold.gte, threshold.lte)
        ):
            raise ValueError("Score thresholds must be from 1 to 5")


def assess_verdict(
    entry: Evaluator, verdict: dict[str, Any], output: Output
) -> VerdictAssessment:
    name = evaluator_name(entry)
    if verdict["evaluator"] != name:
        raise ValueError("Verdict evaluator does not match")
    state = verdict["state"]
    if state in ("errored", "ungraded"):
        return VerdictAssessment(state=state, evaluator=name, verdict=verdict)
    payload = {
        k: verdict[k]
        for k in ("pass", "score", "value", "preference", "note")
        if k in verdict
    }
    parse_verdict(output, payload)
    validate_threshold(output, entry.threshold)
    if output == "boolean":
        expected = (
            entry.threshold.equals
            if isinstance(entry.threshold, BooleanThreshold)
            else True
        )
        state = "passed" if payload["pass"] == expected else "failed"
    elif entry.threshold is None:
        state = "measurement"
    else:
        value = payload["score" if output == "score" else "value"]
        threshold = entry.threshold
        state = (
            "passed"
            if (threshold.gte is None or value >= threshold.gte)
            and (threshold.lte is None or value <= threshold.lte)
            else "failed"
        )
    return VerdictAssessment(state=state, evaluator=name, verdict=verdict)
