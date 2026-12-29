"""Sample: one attempt at a task (rollout = trajectory = sample) as every surface reads it, and its group."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    Field,
    FiniteFloat,
    JsonValue,
    model_validator,
)

from ...compat import StrEnum
from ...text import keep_text_end, measure_text_bytes, to_valid_text
from ..records import Record
from .evidence import CompactEvidence, GradeStatus
from .outcome import SampleOutcome, SampleSplit, ShownSplit, TolerantSplit, validate_drop_reason
from .provenance import Generation, Scorer, Sha256
from .result import (
    MAX_FAILURE_REASON_CHARS,
    SampleErrorReason,
    SampleResult,
    cut_failure_reason,
    to_verdict,
)
from .task import MAX_INLINE_TEXT_BYTES, MAX_TASK_KEY_CHARS, BlobRef, InlineText, Scenario
from .turns import SampleEvent, ToolDefinition, Turn, TurnsSource, check_tools

#: A producer key is unique per attempt within a write epoch (DESIGN.md "Identity").
MAX_KEY_CHARS = 512
MAX_ERROR_MESSAGE_CHARS = 1024
MAX_LOG_TAIL_BYTES = 4 * 1024
#: Short machine names: host, worker, engine, sandbox id, environment type.
MAX_NAME_CHARS = 256
#: The dataset or eval set a rollout's task came from (`dataset_name`).
MAX_DATASET_NAME_CHARS = 256
#: Past any real context limit: a tokenizer with none reports 1e30, which no store's integer holds.
MAX_CONTEXT_TOKENS = 2**31 - 1
#: Turn text a row holds inline; past it the producer sends `turns_blob`.
MAX_TURN_TEXT_BYTES = 64 * 1024
#: Lifecycle events on the row; past it they go in the log bundle.
MAX_EVENTS = 256
MAX_EXTRAS_BYTES = 16 * 1024
#: What extras over `MAX_EXTRAS_BYTES` are stored as: `{key: {bytes, sha256}}` of what was sent.
EXTRAS_CUT_KEY = "probe_cut"
#: Log files, and output files, one sample names (the trial's manifest lists every file).
MAX_TRIAL_FILES = 256
MAX_TRIAL_PATH_CHARS = 1024

DropReasonText = Annotated[str, AfterValidator(validate_drop_reason)]
#: Cut, never refused: a 422 would dead-letter the batch.
FailureReasonText = Annotated[str, BeforeValidator(cut_failure_reason), Field(max_length=MAX_FAILURE_REASON_CHARS)]
#: Only a real bool is a check: anything else is dropped, never coerced (`1.0` is a score), never refused (a 422).
Verdict = Annotated[bool | None, BeforeValidator(to_verdict)]


def drop_naive_time(value: datetime | None) -> datetime | None:
    """Dropped, never refused (D20): a time with no zone names no instant."""
    return None if value is None or value.tzinfo is None or value.utcoffset() is None else value


#: A producer's own clock reading, zoned.
ZonedTime = Annotated[datetime | None, AfterValidator(drop_naive_time)]


def cut_dataset_name(value: object) -> str | None:
    """Cut, never refused (a 422 would dead-letter the batch): the first line with text, its control characters as
    spaces and half an emoji as U+FFFD, at most `MAX_DATASET_NAME_CHARS`; blank or not text is no name."""
    if not isinstance(value, str):
        return None
    lines = (_CONTROL_CHARS.sub(" ", line).strip() for line in to_valid_text(value).splitlines())
    return next(filter(None, lines), "")[:MAX_DATASET_NAME_CHARS].strip() or None


def to_context_limit(value: object) -> int | None:
    """Dropped, never refused (a 422 would dead-letter the batch): anything but a whole number from 1 to
    `MAX_CONTEXT_TOKENS`."""
    is_number = isinstance(value, int | float) and not isinstance(value, bool)
    return int(value) if is_number and 1 <= value <= MAX_CONTEXT_TOKENS and value == int(value) else None


_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f-\x9f]")
DatasetName = Annotated[
    Annotated[str, Field(min_length=1, max_length=MAX_DATASET_NAME_CHARS)] | None, BeforeValidator(cut_dataset_name)
]
ContextLimit = Annotated[
    Annotated[int, Field(ge=1, le=MAX_CONTEXT_TOKENS)] | None, BeforeValidator(to_context_limit)
]


def check_log_tail(value: str) -> str:
    """Cut, never refused (D20): the last 4 KiB (the full log goes in the bundle)."""
    return keep_text_end(value, MAX_LOG_TAIL_BYTES)


LogTail = Annotated[str, AfterValidator(check_log_tail)]


def measure_turn_text(turns: list[Turn]) -> int:
    """The bytes of text the turns hold inline: each message's content, reasoning and tool-call arguments."""
    size = 0
    for turn in turns:
        for message in turn.messages:
            texts = [message.content, message.reasoning or "", *(call.arguments for call in message.tool_calls)]
            size += sum(measure_text_bytes(text) for text in texts)
    return size


def check_turn_text(turns: list[Turn]) -> list[Turn]:
    """Cut, never refused (D20): past 64 KiB of inline text (a producer sends longer as `turns_blob`), the last turns
    that fit, as the SDK keeps them when it cannot spill a blob; `turn_count` still says how many there were."""
    size, first = 0, len(turns)
    while first > 0 and size + measure_turn_text(turns[first - 1:first]) <= MAX_TURN_TEXT_BYTES:
        first -= 1
        size += measure_turn_text(turns[first:first + 1])
    return turns[first:]


def check_extras(value: dict) -> dict:
    """Cut, never refused (D20): extras over 16 KiB become a note of their size and digest (large arrays belong in
    the token bundle)."""
    text = json.dumps(value, default=str, sort_keys=True)
    if len(text) <= MAX_EXTRAS_BYTES:  # ASCII (`ensure_ascii`): a character is a byte
        return value
    return {EXTRAS_CUT_KEY: {"bytes": len(text), "sha256": hashlib.sha256(text.encode("ascii")).hexdigest()}}


Turns = Annotated[list[Turn], AfterValidator(check_turn_text)]
Tools = Annotated[list[ToolDefinition], AfterValidator(check_tools)]
Extras = Annotated[dict, AfterValidator(check_extras)]


class FinishReason(StrEnum):
    """Why generation stopped. `length` feeds a group's truncated fraction."""

    STOP = "stop"
    LENGTH = "length"
    ABORT = "abort"
    ERROR = "error"
    OTHER = "other"


class BranchCause(StrEnum):
    """What started a branch (one unbroken stretch of a rollout the model read; `segment` i of n)."""

    FIRST = "first"
    COMPACTION = "compaction"  # the chat got too long: old turns were replaced with a summary
    SUB_AGENT = "sub_agent"  # a helper's conversation, started fresh
    HISTORY_MISMATCH = "history_mismatch"  # an earlier message came back with different tokens


#: The episode labels (dashboard-redesign D7), stored as typed part columns; reads take them as stored.
EPISODE_FIELDS = ("episode_key", "agent", "is_trained", "environment_name", "environment_version",
                  "branch_started_by", "parent_branch", "parent_turn")  # fmt: skip


def derive_episode_key(episode_key: str | None, attempt_key: str | None, key: str) -> str:
    """The episode a part belongs to as stored: as sent, else its attempt (one episode, one rollout), else its key.
    The `sample_parts.episode_key` DEFAULT is its SQL twin."""
    return episode_key or attempt_key or key


def derive_is_trained(is_trained: bool | None, split: SampleSplit | None) -> bool:
    """Whether the rollout's agent is trained, as stored: as sent, else a train rollout (no split reads train)."""
    return is_trained if is_trained is not None else split in (None, SampleSplit.TRAIN)


def derive_branch_started_by(started_by: BranchCause | None, segment: int | None) -> str:
    """What started the branch, as stored: as sent, else `first` for an unsplit attempt or its first segment, else
    unknown (`''`)."""
    if started_by is not None:
        return started_by.value
    return BranchCause.FIRST.value if not segment else ""


class BundleRef(BaseModel):
    """One sample's gzip member inside a per-(step, producer) bundle file: a read fetches one byte range."""

    # The bundle lives in R2.

    #: The bundle file's digest; the server finds its artifact by it.
    sha256: Sha256
    offset: int = Field(ge=0)
    length: int = Field(ge=0)
    #: Cut to the 1 MiB cap, keeping the tail.
    is_cut: bool = False


class SampleText(BaseModel, extra="forbid"):
    """Literal text, including text which happens to look like JSON."""

    kind: Literal["text"]
    text: str


class SampleJson(BaseModel, extra="forbid"):
    """A structured value, including scalars and null."""

    kind: Literal["json"]
    value: JsonValue


class SampleFile(BaseModel, extra="forbid"):
    """A named file already attached to this sample. Its content type determines the viewer."""

    kind: Literal["file"]
    role: str = Field(min_length=1, max_length=64)


SampleContentPart = Annotated[SampleText | SampleJson | SampleFile, Field(discriminator="kind")]


class SampleContent(BaseModel, extra="forbid"):
    """Ordered content by purpose. Omitted lists allow older fields to supply that purpose. [] means empty."""

    inputs: list[SampleContentPart] | None = Field(default=None, max_length=MAX_TRIAL_FILES)
    references: list[SampleContentPart] | None = Field(default=None, max_length=MAX_TRIAL_FILES)
    outputs: list[SampleContentPart] | None = Field(default=None, max_length=MAX_TRIAL_FILES)

    @model_validator(mode="after")
    def check_size(self) -> SampleContent:
        """Keep inline content bounded like a response. Large values belong in attached files."""
        # Projections fill omitted lists with None. Only drop those top-level nulls, never a JSON part's value.
        fields = {name: items for name, items in self.model_dump().items() if items is not None}
        encoded = json.dumps(fields, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        if measure_text_bytes(encoded) > MAX_INLINE_TEXT_BYTES:
            raise ValueError("sample content exceeds 64 KiB, attach large values as files")
        return self


class TrialFile(BaseModel):
    """One captured file of a Harbor trial that a sample links as a log or an output (its bytes are the artifact)."""

    artifact_id: UUID
    #: Where it sits in the trial folder (`agent/oracle.txt`, `artifacts/app/answer.txt`).
    path: str = Field(max_length=MAX_TRIAL_PATH_CHARS)
    #: The capture's role for it (`trial_log`, `agent_log`, `verifier`, `artifact`, `output`, ...).
    role: str = Field(max_length=64)
    size_bytes: int | None = Field(default=None, ge=0)
    sha256: str | None = Field(default=None, max_length=128)
    #: What the bytes are, from the file name: text, json, image, audio, video, html, archive or other.
    kind: str | None = Field(default=None, max_length=32)


class EnvironmentLink(BaseModel):
    """The attempt's captured environment: the Harbor trial span and its files (sandbox, verifier, logs), with the
    log files and the outputs named apart."""

    span_id: UUID | None = None
    artifact_ids: list[UUID] = Field(default_factory=list)
    #: The trial's log files (trial log, exception, agent, verifier, simulated user), in reading order.
    logs: list[TrialFile] = Field(default_factory=list, max_length=MAX_TRIAL_FILES)
    #: What the trial produced (Harbor's collected `artifacts/`, a fork's `output/`).
    outputs: list[TrialFile] = Field(default_factory=list, max_length=MAX_TRIAL_FILES)


class Timing(BaseModel):
    """Where one attempt's time went, in seconds."""

    started_at: datetime | None = None
    ended_at: datetime | None = None
    queued_s: float | None = Field(default=None, ge=0)
    generation_s: float | None = Field(default=None, ge=0)
    environment_s: float | None = Field(default=None, ge=0)
    verifier_s: float | None = Field(default=None, ge=0)
    scored_at: datetime | None = None


class EngineStats(BaseModel):
    """The inference engine's view of one attempt."""

    spec_accept_rate: float | None = Field(default=None, ge=0, le=1)
    prefix_cache_hit_rate: float | None = Field(default=None, ge=0, le=1)
    non_generation_s: float | None = Field(default=None, ge=0)


class SamplingSettings(BaseModel):
    """How the policy sampled this attempt (shown in a rollout compare, never grouped)."""

    temperature: FiniteFloat | None = None
    top_p: FiniteFloat | None = None
    top_k: int | None = None
    #: The cap on new tokens (Miles/sglang `max_new_tokens`).
    max_response_tokens: int | None = None
    #: The most tokens one call may hold, prompt and reply together (the trainer's own setting).
    max_context_tokens: ContextLimit = None


class TokenStats(BaseModel):
    """Per-sample summaries of the per-token arrays, computed by the SDK when it writes them: sortable columns."""

    entropy_mean: float | None = None
    entropy_max: float | None = None
    ref_entropy_mean: float | None = None
    logprob_diff_abs_mean: float | None = None
    logprob_diff_abs_max: float | None = None
    importance_ratio_mean: float | None = None
    advantage_mean: float | None = None
    advantage_std: float | None = None
    return_mean: float | None = None
    #: The tokens the means above were taken over (the loss mask's ones), so they combine token-weighted
    #: (`wmean:token_stats.<name>`); None on samples written before it, which a weighted mean leaves out.
    masked_tokens: int | None = Field(default=None, ge=0)


def derive_duration_s(duration_s: float | None, timing: Timing | dict | None) -> float | None:
    """The sample's duration: as sent, else its timing's end minus start (None when either is missing or the
    clock ran backwards)."""
    if duration_s is not None:
        return duration_s
    if isinstance(timing, dict):
        timing = Timing.model_validate(timing)
    if timing is None or timing.started_at is None or timing.ended_at is None:
        return None
    seconds = (timing.ended_at - timing.started_at).total_seconds()
    return seconds if seconds >= 0 else None


class Sample(Record):
    """One attempt, merged from its producers' parts by field ownership (`part.FIELD_OWNERS`).

    Fields marked "read" are derived by the server; a producer never writes them.
    """

    # Identity. `id` = uuid5(run_id, f"{write_epoch}:{key}"); every id is the server's (identity.py).
    id: UUID
    run_id: UUID
    write_epoch: int = Field(ge=1)
    key: str = Field(min_length=1, max_length=MAX_KEY_CHARS)
    #: The live attempt it came from, named when the rollout started (DESIGN.md "Live"): one attempt can end as
    #: several samples (Miles leaves), and a retry keeps its link. An attempt part's own key is its attempt key.
    attempt_key: str | None = Field(default=None, min_length=1, max_length=MAX_KEY_CHARS)
    task_id: UUID
    task_key: str = Field(min_length=1, max_length=MAX_TASK_KEY_CHARS)
    #: Resolved on read from the run's task registry.
    task_name: str | None = None
    evidence_summary: CompactEvidence | None = None
    grade_status: GradeStatus = GradeStatus.UNKNOWN
    scenario: Scenario = Field(default_factory=dict)
    group_key: str | None = Field(default=None, max_length=MAX_KEY_CHARS)
    group_id: UUID | None = None
    #: A framework that splits one attempt into training rows (Miles compaction, SkyRL step-wise): row i of n.
    segment: int | None = Field(default=None, ge=0)
    segment_count: int | None = Field(default=None, ge=1)
    split: TolerantSplit = ShownSplit.TRAIN

    # The episode (one play of an environment on one task) and the branch (dashboard-redesign D7). A producer sends
    # what it knows; the server stores the rest by their old meaning (`derive_episode_key` and its twins).
    #: Rollouts sharing it are one episode (several agents in one play); default: the attempt key, else the key.
    episode_key: str | None = Field(default=None, min_length=1, max_length=MAX_KEY_CHARS)
    #: The agent this rollout belongs to in a multi-agent play (`solver`, `judge`); none reads "Agent".
    agent: str | None = Field(default=None, max_length=MAX_NAME_CHARS)
    #: Whether this agent is trained (a solver, not a fixed judge or simulated user); default: a train rollout.
    is_trained: bool | None = None
    #: The environment and its version (`minibugs`, `0.1.0`); not `environment`, the Harbor trial link below.
    environment_name: str | None = Field(default=None, max_length=MAX_NAME_CHARS)
    environment_version: str | None = Field(default=None, max_length=MAX_NAME_CHARS)
    #: What started this branch, and the branch and turn it split from (none for the first).
    branch_started_by: BranchCause | None = None
    parent_branch: int | None = Field(default=None, ge=0)
    parent_turn: int | None = Field(default=None, ge=0)
    #: The 0-based pass over the training data this rollout's task was drawn in; none when the trainer did not say.
    data_epoch: int | None = Field(default=None, ge=0)
    #: The dataset or eval set the task came from, one line; not `environment_name` (what the agent runs in), not a
    #: task's `family`. One task may sit in two sets.
    dataset_name: DatasetName = None
    #: The producer's own time for this rollout (e.g. the GPU host's clock), for a run that plots by its own clock.
    timestamp: ZonedTime = None

    # Steps: three coordinates, never merged (DESIGN.md "Provenance").
    #: read: the lineage step, `consumed_step` when a trainer consumed it, else `scheduled_step`.
    step: int | None = None
    scheduled_step: int | None = Field(default=None, ge=0)
    consumed_step: int | None = Field(default=None, ge=0)
    #: One sample trained over several optimizer steps (TRL's steps_per_generation x num_iterations).
    consumed_until_step: int | None = Field(default=None, ge=0)
    #: The trainer's weight version when it drained the sample.
    consumed_version: int | None = Field(default=None, ge=0)

    # Who made it and who graded it.
    generated_by: list[Generation] = Field(default_factory=list)
    scored_by: list[Scorer] = Field(default_factory=list)
    #: read: consumed_version - max / min policy version. Stored exactly, never clamped.
    staleness_min: int | None = None
    staleness_max: int | None = None
    #: read: staleness past the plan's `max_staleness`.
    is_over_limit: bool = False
    #: read: more than one decode version made the response.
    is_mixed_version: bool = False

    #: What the model received, what to compare against and what it generated.
    content: SampleContent | None = None

    # What it said.
    response: InlineText | None = None
    response_blob: BlobRef | None = None
    turns: Turns = Field(default_factory=list)
    turns_blob: BlobRef | None = None
    #: The messages as the framework built them, or text Probe decoded from tokens; None from an older producer.
    turns_source: TurnsSource | None = None
    turn_count: int | None = Field(default=None, ge=0)
    tool_call_count: int | None = Field(default=None, ge=0)
    #: The tools the model was offered (ATIF `agent.tool_definitions`, a chat template's `tools`), in their order.
    tools: Tools = Field(default_factory=list)
    finish_reason: FinishReason | None = None
    #: Content digest of the separately staged, immutable observation graph.
    evidence_ref: Sha256 | None = None
    prompt_tokens: int | None = Field(default=None, ge=0)
    response_tokens: int | None = Field(default=None, ge=0)

    # Numbers. `reward` is the grade (Miles `raw_reward`); `normalized_reward` is after group normalization.
    #: Finite only: JSON cannot carry NaN, and a NaN grade is an error (`error_reason`), not a number.
    reward: FiniteFloat | None = None
    normalized_reward: FiniteFloat | None = None
    reward_parts: dict[str, FiniteFloat] = Field(default_factory=dict)
    #: Per-sample numbers that do not define the task: correct, format_ok, tokens_in, cost_usd.
    metrics: dict[str, FiniteFloat] = Field(default_factory=dict)

    # Result (§3.3b): read `result`; producers send the error facts.
    #: The task's own check, owned like `reward`: did the rollout solve it? It wins over the reward (`derive_result`);
    #: read from the part holding the grade, so a regrade with a reward only clears it.
    passed: Verdict = None
    result: SampleResult | None = None
    error_reason: SampleErrorReason | None = None
    #: The run's own one-line reason it failed, owned like `reward`: a regrade carries its own, or clears it.
    failure_reason: FailureReasonText | None = None
    #: One line: type + message.
    error_message: str | None = Field(default=None, max_length=MAX_ERROR_MESSAGE_CHARS)
    log_tail: LogTail | None = None
    log: BundleRef | None = None

    # Outcome: read, from the parts present plus commits, rewinds and supersedes.
    outcome: SampleOutcome = SampleOutcome.GENERATED
    drop_reason: DropReasonText | None = None
    #: read: an older epoch rewound past this sample's lineage step (DESIGN.md "Rewind").
    is_rewound: bool = False

    # Where it ran.
    host: str | None = Field(default=None, max_length=MAX_NAME_CHARS)
    worker: str | None = Field(default=None, max_length=MAX_NAME_CHARS)
    engine: str | None = Field(default=None, max_length=MAX_NAME_CHARS)
    sandbox_id: str | None = Field(default=None, max_length=MAX_NAME_CHARS)
    environment_type: str | None = Field(default=None, max_length=MAX_NAME_CHARS)
    timing: Timing | None = None
    #: Seconds the attempt took, one value per sample (its first generator delivery, like every generator field);
    #: when not sent, a read takes `timing` (`derive_duration_s`). Quantiles are read over the merged samples.
    duration_s: FiniteFloat | None = Field(default=None, ge=0)
    engine_stats: EngineStats | None = None
    sampling: SamplingSettings | None = None
    #: read: the newest attempt heartbeat and command time (the in-flight sandboxes view).
    last_heartbeat_at: datetime | None = None
    last_command_at: datetime | None = None

    # The trainer's side.
    trainer_rank: int | None = Field(default=None, ge=0)
    #: Rollout tokens did not line up with trainer tokens (Miles `alignment_failed`).
    is_misaligned: bool | None = None
    #: The same sample index met this many times in one step.
    occurrence: int | None = Field(default=None, ge=1)

    # Per-token data: inference arrays from the generator, trainer arrays from the trainer (one bundle each).
    tokens: BundleRef | None = None
    trainer_tokens: BundleRef | None = None
    token_stats: TokenStats | None = None
    events: list[SampleEvent] = Field(default_factory=list, max_length=MAX_EVENTS)

    # Links.
    environment: EnvironmentLink | None = None
    #: The span holding the trajectory (a Harbor trial's ATIF).
    trace_span_id: UUID | None = None
    extras: Extras = Field(default_factory=dict)

    # Evidence (read).
    #: The producers whose parts merged into this sample.
    producers: list[str] = Field(default_factory=list)
    #: More than one distinct content hash for one role: the first delivery is shown, the rest kept.
    has_conflict: bool = False
    received_at: datetime | None = None


class SampleGroup(Record):
    """One task's attempts at one step: group facts only. Reward mean, std and variance are read from members."""

    group_id: UUID
    run_id: UUID
    write_epoch: int = Field(ge=1)
    group_key: str = Field(min_length=1, max_length=MAX_KEY_CHARS)
    task_id: UUID | None = None
    #: Members the producer expected (n_samples_per_prompt); a group short of it is "variance unknown".
    size: int | None = Field(default=None, ge=1)
    scheduled_step: int | None = Field(default=None, ge=0)
    consumed_step: int | None = Field(default=None, ge=0)
    #: A whole group dropped (DAPO): its members read as dropped with this reason.
    drop_reason: DropReasonText | None = None
    #: read, from the members.
    reward_mean: float | None = None
    reward_std: float | None = None
    is_zero_variance: bool | None = None
