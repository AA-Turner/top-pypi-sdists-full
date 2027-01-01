"""What a thread can link to: one typed reference per kind. A kind's text form, address and reference side by side:
`link_examples.json`."""

from __future__ import annotations

import json
from typing import Annotated, Any, ClassVar, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from ..compat import StrEnum
from ..records.cluster.vocabulary import SchedulerKind

#: What `metricComparison`'s page takes.
MAX_COMPARED_RUNS = 50
#: As the samples' `MAX_KEY_CHARS` and `MAX_TASK_KEY_CHARS`.
MAX_RECORD_KEY_CHARS = 512
#: As a sample point's `MAX_POINT_KEY_BYTES`.
MAX_METRIC_KEY_CHARS = 2_048
MAX_METRIC_KIND_CHARS = 256
MAX_DIMENSIONS_CHARS = 1_000


class ThreadLinkKind(StrEnum):
    PROJECT = "project"
    EXPERIMENT = "experiment"
    RUN = "run"
    SESSION = "session"
    THREAD = "thread"
    JOB = "job"
    EPISODE = "episode"
    TASK = "task"
    SAMPLE = "sample"
    TIMELINE_EVENT = "timeline_event"
    METRIC = "metric"
    VIEW = "view"
    COMPARISON = "comparison"
    DATASET = "dataset"
    SOURCE = "source"
    CHECKPOINT = "checkpoint"
    ARTIFACT = "artifact"
    EVAL = "eval"
    ENVIRONMENT = "environment"
    NOTE = "note"
    DECISION = "decision"
    PAPER = "paper"


class NoteCarrier(StrEnum):
    """What a note is written on."""

    PROJECT = "project"
    EXPERIMENT = "experiment"
    RUN = "run"


class ComparisonChart(StrEnum):
    LINE = "line"
    BAR = "bar"
    STACKED_BAR = "stacked_bar"


class ComparisonAxis(StrEnum):
    STEP = "step"
    WALL_CLOCK = "wall_clock"
    RELATIVE = "relative"


def _refuse_nul(value: str) -> str:
    if "\x00" in value:  # no Postgres text
        raise ValueError("must not contain NUL")
    return value


def _check_dimensions(value: dict[str, Any]) -> dict[str, Any]:
    """Only what a stored series can hold: no NaN, half a character, NUL or whole number past 64 bits."""
    text = json.dumps(value, ensure_ascii=False, allow_nan=False)
    text.encode()
    if len(text) > MAX_DIMENSIONS_CHARS or "\\u0000" in text:
        raise ValueError(f"at most {MAX_DIMENSIONS_CHARS} characters of JSON, without NUL")
    json.loads(text, parse_int=_check_int)
    return value


def _check_int(digits: str) -> None:
    if not -(2**63) <= int(digits) < 2**64:
        raise ValueError("a whole number must fit in 64 bits")


def _drop_repeats(run_ids: tuple[UUID, ...]) -> tuple[UUID, ...]:
    return tuple(dict.fromkeys(run_ids))


_Text = Annotated[str, AfterValidator(_refuse_nul)]


class _Link(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    #: Fields that say more about the record without naming another one: two links that differ only here are one.
    details: ClassVar[frozenset[str]] = frozenset()


class ProjectLink(_Link):
    kind: Literal[ThreadLinkKind.PROJECT] = ThreadLinkKind.PROJECT
    project_id: UUID


class ExperimentLink(_Link):
    kind: Literal[ThreadLinkKind.EXPERIMENT] = ThreadLinkKind.EXPERIMENT
    experiment_id: UUID


class RunLink(_Link):
    kind: Literal[ThreadLinkKind.RUN] = ThreadLinkKind.RUN
    run_id: UUID


class SessionLink(_Link):
    kind: Literal[ThreadLinkKind.SESSION] = ThreadLinkKind.SESSION
    #: The coding agent's id (`claude_code`). A request may leave it out.
    agent: str | None = Field(default=None, min_length=1, max_length=64)
    session_id: str = Field(min_length=8, max_length=200, pattern=r"^[A-Za-z0-9._:-]+$")


class ThreadLink(_Link):
    kind: Literal[ThreadLinkKind.THREAD] = ThreadLinkKind.THREAD
    thread_id: UUID


class JobLink(_Link):
    """A scheduler's job. Always with its run: a scheduler reuses its numbers."""

    details: ClassVar[frozenset[str]] = frozenset({"task_id"})

    kind: Literal[ThreadLinkKind.JOB] = ThreadLinkKind.JOB
    run_id: UUID
    scheduler: SchedulerKind
    job_id: _Text = Field(min_length=1, max_length=128)
    #: The job's task that is this run, for a job of several.
    task_id: int | None = Field(default=None, ge=0, le=2**31 - 1)


class ThreadEpisodeLink(_Link):
    """Named apart from the sample records' `EpisodeLink`: the API has one schema per name."""

    details: ClassVar[frozenset[str]] = frozenset({"sample_id"})

    kind: Literal[ThreadLinkKind.EPISODE] = ThreadLinkKind.EPISODE
    run_id: UUID
    key: _Text = Field(min_length=1, max_length=MAX_RECORD_KEY_CHARS)
    step: int = Field(ge=0, le=2**63 - 1)
    #: One of its samples. A request may leave it out.
    sample_id: UUID | None = None


class TaskLink(_Link):
    kind: Literal[ThreadLinkKind.TASK] = ThreadLinkKind.TASK
    run_id: UUID
    key: _Text = Field(min_length=1, max_length=MAX_RECORD_KEY_CHARS)


class SampleLink(_Link):
    kind: Literal[ThreadLinkKind.SAMPLE] = ThreadLinkKind.SAMPLE
    run_id: UUID
    sample_id: UUID


class TimelineEventLink(_Link):
    kind: Literal[ThreadLinkKind.TIMELINE_EVENT] = ThreadLinkKind.TIMELINE_EVENT
    run_id: UUID
    timeline_event_id: UUID


class MetricLink(_Link):
    kind: Literal[ThreadLinkKind.METRIC] = ThreadLinkKind.METRIC
    run_id: UUID
    metric_kind: _Text = Field(min_length=1, max_length=MAX_METRIC_KIND_CHARS)
    key: _Text = Field(min_length=1, max_length=MAX_METRIC_KEY_CHARS)
    dimensions: Annotated[dict[str, Any], AfterValidator(_check_dimensions)] = Field(
        default_factory=dict
    )


class ViewLink(_Link):
    """A saved chart."""

    details: ClassVar[frozenset[str]] = frozenset({"run_id"})

    kind: Literal[ThreadLinkKind.VIEW] = ThreadLinkKind.VIEW
    view_id: UUID
    #: A request may leave it out.
    run_id: UUID | None = None


class ComparisonLink(_Link):
    """One metric over several runs. It has no text form: paste its address."""

    kind: Literal[ThreadLinkKind.COMPARISON] = ThreadLinkKind.COMPARISON
    key: _Text = Field(min_length=1, max_length=MAX_METRIC_KEY_CHARS)
    run_ids: Annotated[tuple[UUID, ...], AfterValidator(_drop_repeats)] = Field(
        min_length=1, max_length=MAX_COMPARED_RUNS
    )
    chart_type: ComparisonChart = ComparisonChart.LINE
    x_axis: ComparisonAxis = ComparisonAxis.STEP


class DatasetLink(_Link):
    """A team dataset. Without a version it follows the newest."""

    kind: Literal[ThreadLinkKind.DATASET] = ThreadLinkKind.DATASET
    artifact_id: UUID
    version_id: UUID | None = None


class SourceLink(_Link):
    """A dataset or base model from outside Probe."""

    kind: Literal[ThreadLinkKind.SOURCE] = ThreadLinkKind.SOURCE
    source_id: UUID


class CheckpointLink(_Link):
    kind: Literal[ThreadLinkKind.CHECKPOINT] = ThreadLinkKind.CHECKPOINT
    artifact_id: UUID


class ArtifactLink(_Link):
    """Any file: a config, a diff, a report. Without a version it follows the newest."""

    kind: Literal[ThreadLinkKind.ARTIFACT] = ThreadLinkKind.ARTIFACT
    artifact_id: UUID
    version_id: UUID | None = None


class EvalLink(_Link):
    """One version of an eval."""

    kind: Literal[ThreadLinkKind.EVAL] = ThreadLinkKind.EVAL
    source_id: UUID


class ThreadEnvironmentLink(_Link):
    """One version of an environment. Named apart from the sample records' `EnvironmentLink`."""

    kind: Literal[ThreadLinkKind.ENVIRONMENT] = ThreadLinkKind.ENVIRONMENT
    source_id: UUID


class NoteLink(_Link):
    kind: Literal[ThreadLinkKind.NOTE] = ThreadLinkKind.NOTE
    carrier: NoteCarrier
    carrier_id: UUID
    #: One titled note beside the main one.
    sub_note_id: UUID | None = None


class DecisionLink(_Link):
    kind: Literal[ThreadLinkKind.DECISION] = ThreadLinkKind.DECISION
    decision_id: UUID


class PaperLink(_Link):
    kind: Literal[ThreadLinkKind.PAPER] = ThreadLinkKind.PAPER
    paper_id: UUID


ThreadLinkRef = Annotated[
    ProjectLink
    | ExperimentLink
    | RunLink
    | SessionLink
    | ThreadLink
    | JobLink
    | ThreadEpisodeLink
    | TaskLink
    | SampleLink
    | TimelineEventLink
    | MetricLink
    | ViewLink
    | ComparisonLink
    | DatasetLink
    | SourceLink
    | CheckpointLink
    | ArtifactLink
    | EvalLink
    | ThreadEnvironmentLink
    | NoteLink
    | DecisionLink
    | PaperLink,
    Field(discriminator="kind"),
]
