"""The episode reads' shapes (dashboard-redesign D7, D20): a run's episodes per step, one episode whole (rollouts →
branches → turns), and where an old rollout link's episode is. Episode = rows sharing `episode_key`; rollout = rows
sharing `attempt_key` inside it; branch = `segment`."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, Field, SerializerFunctionWrapHandler, model_serializer

from ....compat import StrEnum
from ...field_facts import FieldFacts, Unit, ValueType
from ..evidence import CompactEvidence, EvidenceNode, GradeStatus, SampleEvidence
from ..outcome import SampleOutcome, TolerantSplit
from ..provenance import Scorer
from ..result import BreakCode
from ..samples import BranchCause, EnvironmentLink, FinishReason, Timing, TrialFile
from ..task import BlobRef
from ..turns import ToolDefinition, Turn, TurnsSource
from .status import EpisodeState, EpisodeStatus
from .tasks import EpisodeOutcomeCounts, EpisodeStepCount, MatchedWords

#: Episodes one list page holds at most.
MAX_EPISODE_PAGE = 500


class EpisodeGrouping(StrEnum):
    """How the Episodes tab piles its rows: one row an episode, grouped by environment, or rollouts newest first."""

    EPISODE = "episode"
    ENVIRONMENT = "environment"
    RECENT_ROLLOUTS = "recent_rollouts"


class VerdictSource(StrEnum):
    """Where a rollout's pass/fail came from (`derive_result`): every sample the grader's own check, every sample its
    reward against the pass mark, samples that differ, or none (no check and no pass mark, or nothing graded)."""

    GRADER = "grader"
    SCORE = "score"
    MIXED = "mixed"
    NONE = "none"


class EpisodeFailure(BaseModel):
    """Why an episode or rollout that did not pass broke. Never the checker's own sentence: that is a wrong answer."""

    code: BreakCode
    #: "Ran out of context"; a drop names its reason: "Dropped: <reason>".
    words: str


class EpisodeReward(BaseModel):
    """An episode's reward: its trained rollouts' (an episode with none trained, such as an eval, scores them all);
    several = their mean and the best."""

    mean: float | None = None
    best: float | None = None
    #: Rollouts that hold a reward.
    count: int = 0


class EpisodeRewardPoint(BaseModel):
    step: int
    reward: float | None
    total: int
    reported: int
    graded: int
    ungraded: int
    unknown: int


class EpisodeRewardCurve(BaseModel):
    points: list[EpisodeRewardPoint]
    evidence_snapshot: str


class EpisodeTaskGradePoint(BaseModel):
    step: int
    passed: int
    failed: int


class EpisodeClock(StrEnum):
    """Whose clock a task's rows are timed by, one per run: the server's (each step's seal) or the producer's own
    (`Sample.timestamp`, when the run sent any)."""

    SERVER = "server"
    PRODUCER = "producer"


class EpisodeTaskRow(EpisodeOutcomeCounts):
    """One task at one step and writing (a resumed step's writings apart), one part."""

    step: int
    #: The write epoch the row's episodes came in; `is_before_resume`: not the step's newest.
    writing: int
    is_before_resume: bool = False
    #: The newest data pass among its episodes; None when the trainer did not say.
    data_epoch: int | None = None
    #: When it happened on the history's `time_source`; None when that clock has no time for it.
    at: datetime | None = None
    reward_sum: float = 0.0
    reward_count: int = 0
    #: Its episodes disagreed (some passed and some failed, or rewards differed): something to learn from.
    has_signal: bool = False
    #: Episodes that broke, by `BreakCode`; None: not counted yet.
    breaks: dict[str, int] | None = None


class EpisodeTaskHistory(BaseModel):
    """One point per captured step, including steps with no verdict for this task. With a `part`, also `rows`: one
    per step and writing the task ran at in that part, oldest first."""
    points: list[EpisodeTaskGradePoint]
    evidence_snapshot: str
    rows: list[EpisodeTaskRow] = Field(default_factory=list)
    time_source: EpisodeClock | None = None
    #: Rows with no time on `time_source` (left off a time axis, never filled from the other clock).
    untimed_rows: int = 0
    #: False when some steps are not counted (an archived step cut short or past the archive's bound).
    is_complete: bool = True


class EpisodeTaskCoverage(BaseModel):
    """Captured steps and the scored step numbers for each task, across all parts."""
    steps: list[int]
    scored_steps: dict[str, list[int]]


# BaseModel named too: the naming guard reads a wire class only by a base it can see.
class EpisodeLabels(MatchedWords, BaseModel):
    """What every row of one episode shares (`matched_words`: its task name's, on a search). A share link shows the
    fields that say so, each row keyed by its sample (`shared_episodes.py`)."""

    episode_key: Annotated[str, FieldFacts("Episode", ValueType.LINK, is_public=True)]
    #: The Episode # column: its place in the step by creation order, from 1.
    number: Annotated[int, FieldFacts("Number in the step", ValueType.NUMBER, is_public=True)]
    step: Annotated[int | None, FieldFacts("Step", ValueType.NUMBER, unit=Unit.STEP, is_public=True)] = None
    task_id: Annotated[UUID, FieldFacts("Task", ValueType.LINK, is_public=True)]
    task_key: Annotated[str, FieldFacts("Task name in the trainer", ValueType.TEXT, is_public=True)]
    task_name: Annotated[str | None, FieldFacts("Task name", ValueType.NAME, is_public=True)] = None
    #: The Part column.
    split: Annotated[TolerantSplit, FieldFacts("Used for", ValueType.CHOICE, is_public=True)]
    environment_name: Annotated[str | None, FieldFacts("Environment", ValueType.NAME)] = None
    environment_version: Annotated[str | None, FieldFacts("Environment version", ValueType.TEXT)] = None
    group_key: Annotated[str | None, FieldFacts("Group name in the trainer", ValueType.TEXT)] = None
    #: The Try column, `try_number / try_count`: its place in its group by creation order over the group's size.
    #: None for an episode with no group (every eval).
    try_number: Annotated[int | None, FieldFacts("Try", ValueType.NUMBER, is_public=True)] = None
    try_count: Annotated[int | None, FieldFacts("Tries", ValueType.COUNT, is_public=True)] = None
    #: A branch of the row's writing when its step holds two (a resumed run writes a step again): pass it as
    #: `epoch_of` to open this row's episode. Omitted with one writing, so such a row reads as before.
    epoch_of: Annotated[UUID | None, FieldFacts("Sample of its attempt", ValueType.LINK)] = None
    #: The row's writing is not its step's newest (a resumed run wrote the step again): its "Before resume" mark.
    #: Omitted when false.
    is_before_resume: Annotated[bool, FieldFacts("Before a resume", ValueType.YES_NO)] = False
    #: The trainer's 0-based pass over its data the episode's task was drawn in (its rollouts' earliest). Omitted when
    #: none was sent.
    data_epoch: Annotated[int | None, FieldFacts("Pass over the data", ValueType.NUMBER, is_public=True)] = None
    #: The dataset its task was drawn from; omitted when none was sent.
    dataset_name: Annotated[str | None, FieldFacts("Dataset", ValueType.NAME, is_public=True)] = None

    @model_serializer(mode="wrap")
    def _omit_no_words(self, handler: SerializerFunctionWrapHandler):
        """`MatchedWords`' omission (this replaces its serializer), `epoch_of` with one writing, and
        `is_before_resume` when false, `data_epoch`, `dataset_name`, a row's `timestamp` and its `failure` when None."""
        body = handler(self)
        if not self.matched_words:
            body.pop("matched_words", None)
        if self.epoch_of is None:
            body.pop("epoch_of", None)
        if not self.is_before_resume:
            body.pop("is_before_resume", None)
        if self.data_epoch is None:
            body.pop("data_epoch", None)
        if self.dataset_name is None:
            body.pop("dataset_name", None)
        for name in ("timestamp", "failure"):  # a row's own fields
            if getattr(self, name, None) is None:
                body.pop(name, None)
        return body


class EpisodeRow(EpisodeLabels):
    """One row of the Episodes tab: the drawn columns, then the Display popover's extras."""

    rollouts: Annotated[int, FieldFacts("Rollouts", ValueType.COUNT, is_public=True)]
    grade_status: Annotated[GradeStatus, FieldFacts("Grading", ValueType.STATUS, is_public=True)] = GradeStatus.UNKNOWN
    #: The explicit grader verdict when every included sample agrees. Mixed or absent evidence has no verdict.
    grade_passed: Annotated[bool | None, FieldFacts("Passed its check", ValueType.YES_NO, is_public=True)] = None
    recorded_reward: Annotated[EpisodeReward | None, FieldFacts("Reward of every rollout", ValueType.NUMBER, is_public=True)] = None
    state: Annotated[EpisodeState, FieldFacts("State", ValueType.STATUS, is_public=True)]
    status: Annotated[EpisodeStatus, FieldFacts("Status", ValueType.STATUS, is_public=True)]
    #: The exact reason behind the state (an error reason, finish reason, drop or live phase).
    reason: Annotated[str | None, FieldFacts("Stopped because", ValueType.TEXT)] = None
    #: Why it broke, in words: its earliest broken rollout's; omitted when it passed or nothing broke.
    failure: Annotated[EpisodeFailure | None, FieldFacts("Failed because", ValueType.BLOCK, is_public=True)] = None
    reward: Annotated[EpisodeReward, FieldFacts("Reward", ValueType.NUMBER, is_public=True)]
    created_at: Annotated[datetime | None, FieldFacts("Created", ValueType.TIME, is_public=True)] = None
    #: The producer's own time of its newest rollout (`Sample.timestamp`); omitted when none was sent.
    timestamp: Annotated[datetime | None, FieldFacts("Time at the trainer", ValueType.TIME, is_public=True)] = None
    duration_s: Annotated[float | None, FieldFacts("Duration", ValueType.NUMBER, unit=Unit.SECOND, is_public=True)] = None
    tokens: Annotated[int | None, FieldFacts("Tokens", ValueType.NUMBER, unit=Unit.TOKEN, is_public=True)] = None
    turns: Annotated[int | None, FieldFacts("Turns", ValueType.COUNT, is_public=True)] = None
    branches: Annotated[int, FieldFacts("Branches", ValueType.COUNT, is_public=True)] = 1


class RolloutRow(EpisodeLabels):
    """One rollout, for the `recent_rollouts` grouping (newest first, not piled into episodes)."""

    attempt_key: Annotated[str, FieldFacts("Rollout", ValueType.LINK, is_public=True)]
    grade_status: Annotated[GradeStatus, FieldFacts("Grading", ValueType.STATUS, is_public=True)] = GradeStatus.UNKNOWN
    #: The explicit grader verdict when every included sample agrees. Mixed or absent evidence has no verdict.
    grade_passed: Annotated[bool | None, FieldFacts("Passed its check", ValueType.YES_NO, is_public=True)] = None
    #: '' or None reads "Agent".
    agent: Annotated[str | None, FieldFacts("Agent", ValueType.NAME)] = None
    is_trained: Annotated[bool | None, FieldFacts("Trained", ValueType.YES_NO)] = None
    state: Annotated[EpisodeState, FieldFacts("State", ValueType.STATUS, is_public=True)]
    status: Annotated[EpisodeStatus, FieldFacts("Status", ValueType.STATUS, is_public=True)]
    reason: Annotated[str | None, FieldFacts("Stopped because", ValueType.TEXT)] = None
    #: Why it broke, in words; omitted when it passed or nothing broke.
    failure: Annotated[EpisodeFailure | None, FieldFacts("Failed because", ValueType.BLOCK, is_public=True)] = None
    reward: Annotated[float | None, FieldFacts("Reward", ValueType.NUMBER, is_public=True)] = None
    created_at: Annotated[datetime | None, FieldFacts("Created", ValueType.TIME, is_public=True)] = None
    #: The producer's own time for it (`Sample.timestamp`); omitted when none was sent.
    timestamp: Annotated[datetime | None, FieldFacts("Time at the trainer", ValueType.TIME, is_public=True)] = None
    duration_s: Annotated[float | None, FieldFacts("Duration", ValueType.NUMBER, unit=Unit.SECOND, is_public=True)] = None
    tokens: Annotated[int | None, FieldFacts("Tokens", ValueType.NUMBER, unit=Unit.TOKEN, is_public=True)] = None
    turns: Annotated[int | None, FieldFacts("Turns", ValueType.COUNT, is_public=True)] = None
    branches: Annotated[int, FieldFacts("Branches", ValueType.COUNT, is_public=True)] = 1


class EpisodeGroup(BaseModel):
    """One pile of the chosen grouping: its key (`minibugs@0.1.0`, '' for none) and how many rows it holds."""

    key: str
    count: int


class EpisodeList(BaseModel):
    """`GET /v1/runs/{id}/episodes`: one step's episodes and the step bar's facts."""

    step: int | None = None
    #: Every step that has episodes, ascending, and the newest of them (the bar's "Latest").
    steps: list[int] = Field(default_factory=list)
    latest_step: int | None = None
    evidence_snapshot: str | None = None
    group_by: EpisodeGrouping = EpisodeGrouping.EPISODE
    episodes: list[EpisodeRow] = Field(default_factory=list)
    #: The `recent_rollouts` grouping's rows (empty otherwise).
    rollouts: list[RolloutRow] = Field(default_factory=list)
    groups: list[EpisodeGroup] = Field(default_factory=list)
    next_cursor: str | None = None
    #: Exact row counts before and after search, on the indexed dashboard read.
    total_count: int | None = None
    matched_count: int | None = None
    #: The step held more samples than one read takes: later episodes are left out.
    is_truncated: bool = False
    #: Set only when a search matches nothing at this step: the other steps where it matches a task name or key.
    other_steps: list[EpisodeStepCount] | None = None


class TurnState(StrEnum):
    """A turn's colour on the timeline: proven fine (green), not recorded (grey), failed but the rollout went on
    (yellow), or the rollout ended badly here (red). One rule decides it: `turn_state.get_turn_state`."""

    OK = "ok"
    UNKNOWN = "unknown"
    TOOL_FAILED = "tool_failed"
    #: The turn itself failed (a rejected reply, a producer-flagged error); the rollout went on.
    TURN_FAILED = "turn_failed"
    #: The branch's last reply was cut at the length limit.
    CUT_OFF = "cut_off"
    ENDED_WITH_ERROR = "ended_with_error"


def _remove_unset(model: BaseModel, body: dict[str, Any], *names: str) -> dict[str, Any]:
    """`body` without the fields nothing set, so a read of an older sample keeps its bytes."""
    for name in names:
        if getattr(model, name) is None:
            body.pop(name, None)
    return body


class EpisodeTurn(BaseModel):
    """One turn as the transcript and timeline read it. Times come from the rollout's events naming the turn; tokens
    from its own model call (`Turn.usage`), else the branch's counts when this turn was its only model call, else
    None (never a guess)."""

    index: int
    state: TurnState
    turn: Turn
    started_at: datetime | None = None
    ended_at: datetime | None = None
    duration_s: float | None = None
    tool_calls: int = 0
    tool_errors: int = 0
    prompt_tokens: int | None = None
    response_tokens: int | None = None
    #: Some message text in it was cut (`?text=N`; read it whole with `GET /v1/samples/{id}/turns`). Omitted when
    #: false, so an uncut read keeps its bytes.
    is_cut: bool = False
    #: Why the turn is not green ("Reply rejected: FormatError", "No result recorded"); omitted when None.
    state_reason: str | None = None
    #: Tokens in the context once the turn was over, and those its commands printed. Omitted when unknown, or when the
    #: branch's context limit is.
    context_used: int | None = None
    printed_tokens: int | None = None
    #: What the agent told the model about this refused reply, one sentence. Omitted when None.
    reply_error: str | None = None

    @model_serializer(mode="wrap")
    def _omit_uncut(self, handler: SerializerFunctionWrapHandler):
        body = handler(self)
        if not self.is_cut:
            body.pop("is_cut", None)
        return _remove_unset(self, body, "state_reason", "context_used", "printed_tokens", "reply_error")


class EpisodeBranch(BaseModel):
    """One branch: a sample row of the rollout (`segment` i of n), what started it and its turns. A conversation
    stored as a blob has no turns here: `turns_blob` names it (`GET /v1/samples/{sample_id}` reads it)."""

    index: int
    sample_id: UUID
    #: One graph per original sample. Shared prefixes are transmitted once.
    evidence: SampleEvidence | None = None
    key: str
    started_by: BranchCause | None = None
    parent_branch: int | None = None
    parent_turn: int | None = None
    turns: list[EpisodeTurn] = Field(default_factory=list)
    turns_blob: BlobRef | None = None
    turns_source: TurnsSource | None = None
    turn_count: int | None = None
    finish_reason: FinishReason | None = None
    prompt_tokens: int | None = None
    response_tokens: int | None = None
    #: The tools the model was offered in this branch (the transcript's "Tool definitions" row).
    tools: list[ToolDefinition] = Field(default_factory=list)
    started_at: datetime | None = None
    ended_at: datetime | None = None
    #: Its turns that went wrong; None while its conversation is a blob (`/turns?only_failed=true` counts it).
    failed_count: int | None = None
    #: The turn where the context ran out (`ended_with_error`, in place of its last), only when the branch ended on it:
    #: the last when no token count says which. Omitted otherwise.
    crossed_at: int | None = None

    @model_serializer(mode="wrap")
    def _omit_no_crossing(self, handler: SerializerFunctionWrapHandler):
        return _remove_unset(self, handler(self), "crossed_at")


class RolloutActivity(BaseModel):
    """The Details pane's activity counts."""

    turns: int = 0
    tool_calls: int = 0
    tool_errors: int | None = None
    branches: int = 1


class RolloutUsage(BaseModel):
    """Tokens over every branch."""

    prompt_tokens: int | None = None
    response_tokens: int | None = None
    total_tokens: int | None = None


class RolloutResult(BaseModel):
    """Why it ended as it did: the failure reason, the error, the Harbor trial's files (its outputs: the files after;
    the task's own files, before, are in `GET /v1/runs/{id}/tasks/{task_id}`) and its test output (verifier logs)."""

    failure_reason: str | None = None
    error_reason: str | None = None
    error_message: str | None = None
    log_tail: str | None = None
    files: EnvironmentLink | None = None
    test_output: list[TrialFile] = Field(default_factory=list)


# Its Details: D20.
class EpisodeRollout(BaseModel):
    """One agent's attempt in the play, with its Details: reward and its parts, activity, usage, state, and the
    JSON the script and environment wrote (`timing`, `metrics`, `extras`)."""

    attempt_key: str
    evidence_summary: CompactEvidence | None = None
    #: Its pass/fail, as a rollout row's: the grader's verdict, else its score against the pass mark.
    grade_passed: bool | None = None
    #: Which of the two decided it (`none`: no check and no pass mark, so no pass/fail).
    verdict_source: VerdictSource = VerdictSource.NONE
    #: The pass mark its score is judged against (the edited mark, else the task's, else the run's); None: none stated.
    pass_mark: float | None = None
    agent: str | None = None
    is_trained: bool | None = None
    state: EpisodeState
    status: EpisodeStatus
    reason: str | None = None
    #: Why it broke, in words; omitted when it passed or nothing broke.
    failure: EpisodeFailure | None = None
    outcome: SampleOutcome
    reward: float | None = None
    normalized_reward: float | None = None
    reward_parts: dict[str, float] = Field(default_factory=dict)
    scored_by: list[Scorer] = Field(default_factory=list)
    activity: RolloutActivity
    usage: RolloutUsage
    duration_s: float | None = None
    #: The most tokens its context could hold: what the trainer sent, else what its own error says. Omitted when
    #: neither does, or when a turn that went fine used more.
    context_limit: int | None = None
    #: The trainer's data pass its task was drawn in, and the producer's own time for it (`Sample.timestamp`).
    data_epoch: int | None = None
    timestamp: datetime | None = None
    timing: Timing | None = None
    metrics: dict[str, float] = Field(default_factory=dict)
    extras: dict[str, Any] = Field(default_factory=dict)
    #: The span holding its trajectory (the Timeline's spans: `GET /v1/runs/{id}/timeline/events`).
    timeline_event_id: UUID | None = None
    result: RolloutResult
    branches: list[EpisodeBranch] = Field(default_factory=list)

    @model_serializer(mode="wrap")
    def _omit_unset(self, handler: SerializerFunctionWrapHandler):
        return _remove_unset(self, handler(self), "failure", "context_limit")


class EpisodeDetail(EpisodeLabels):
    """`GET /v1/runs/{id}/episodes/{key}`: one episode whole, its rollouts in creation order."""

    run_id: UUID
    state: EpisodeState
    status: EpisodeStatus
    reason: str | None = None
    #: As its list row has it; omitted when it passed or nothing broke.
    failure: EpisodeFailure | None = None
    reward: EpisodeReward
    created_at: datetime | None = None
    #: The producer's own time of its newest rollout (`Sample.timestamp`), as its list row has it; omitted when none
    #: was sent.
    timestamp: datetime | None = None
    rollouts: list[EpisodeRollout] = Field(default_factory=list)
    #: Each rollout's agent, in rollout order, a windowed read's too: its `agent` label, else the agent its payload
    #: names (a Harbor trial's `extras.harbor.agent.name`); None when neither names one.
    agents: list[str | None] = Field(default_factory=list)
    #: One selected rollout, in creation order. Older callers receive the entire episode.
    rollout_offset: int | None = None
    rollout_total: int | None = None
    #: The episode's label names more samples than one read takes (`MAX_EPISODE_SAMPLES`): later ones are left out.
    is_truncated: bool = False


# R5: old rollout, trial and sample links.
class EpisodeLink(BaseModel):
    """`GET /v1/runs/{id}/episodes/find`: the episode an old rollout, trial or sample link opens."""

    episode_key: str
    step: int | None = None
    sample_id: UUID


class BranchTurns(BaseModel):
    """`GET /v1/samples/{id}/turns`: a window of one branch's turns, whole (inline or from its blob), `start` to `end`
    (exclusive) of `total`; `next_start` opens the next window (None: the last). A branch recorded as an evidence graph
    answers its graph's nodes, parents first, in `nodes` instead (the window counts nodes). `only_failed=true`: only the
    turns that went wrong, under their own `index`; `next_start` is the next one's."""

    sample_id: UUID
    start: int
    end: int
    total: int
    turns: list[EpisodeTurn] = Field(default_factory=list)
    nodes: list[EvidenceNode] = Field(default_factory=list)
    next_start: int | None = None
    #: With `only_failed=true` alone, over the whole branch: `EpisodeBranch`'s two and `EpisodeRollout`'s limit.
    failed_count: int | None = None
    crossed_at: int | None = None
    context_limit: int | None = None

    @model_serializer(mode="wrap")
    def _omit_uncounted(self, handler: SerializerFunctionWrapHandler):
        return _remove_unset(self, handler(self), "failed_count", "crossed_at", "context_limit")
