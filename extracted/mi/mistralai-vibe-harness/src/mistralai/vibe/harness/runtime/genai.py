"""GenAI agent, model and tool operation events, and their trace identity.

The Runtime emits these events, with the model attempt events, to the Host's
`ObservabilitySink` (see `observability`). It only defines provider-neutral
data; hosts decide what, if anything, to do with it.
"""

import hashlib
import re
from typing import Annotated, Literal, Self

from pydantic import Field, JsonValue, field_validator, model_validator

from ..core import protocol as core_protocol
from .completion.models import (
    CompletionFailure,
    CompletionPurpose,
    CompletionRequestVariant,
    CompletionSamplingParams,
    CompletionUsage,
)
from .model import RuntimeModel

type ToolCategory = Literal["runtime_builtin", "provided"]

type ToolApprovalOutcome = Literal[
    # The permission policy let the call run without asking.
    "not_required",
    # A Session grant from an earlier answer let the call run without asking.
    "auto_approved",
    "allowed_once",
    "allowed_session",
]
"""How the Runtime resolved the permission policy's approval of one tool call that ran.

A denied or timed-out approval has no value here: Core completes it without a tool call
Action, so no `tool.finished` follows it, only a `tool.not_run` when its Turn is traced. A
pre-tool-call hook's own approval, as the
Session Protocol shows a client hook, is not counted: a call only such a hook asked about
reads "not_required".
"""

# "timed_out": nobody answered before the approval request's deadline.
type ToolApprovalResolution = ToolApprovalOutcome | Literal["denied", "timed_out"]
"""How an approval Action was resolved, a refusal included. Runtime-internal: only the
`ToolApprovalOutcome` of a call that ran reaches a sink."""

_TRACEPARENT = re.compile(
    r"00-(?P<trace_id>[0-9a-f]{32})-(?P<span_id>[0-9a-f]{16})-(?P<flags>[0-9a-f]{2})"
)


class TraceContext(RuntimeModel):
    """Serialized W3C trace context of one span, never a live span handle."""

    traceparent: str
    tracestate: Annotated[str, Field(min_length=1, max_length=512)] | None = None

    @field_validator("traceparent")
    @classmethod
    def _validate_traceparent(cls, value: str) -> str:
        match = _TRACEPARENT.fullmatch(value)
        if match is None or match["trace_id"] == "0" * 32 or match["span_id"] == "0" * 16:
            raise ValueError("traceparent must be a valid W3C version 00 value")
        return value

    def _parts(self) -> re.Match[str]:
        match = _TRACEPARENT.fullmatch(self.traceparent)
        assert match is not None  # validated on construction
        return match

    @property
    def trace_id(self) -> str:
        return self._parts()["trace_id"]

    @property
    def span_id(self) -> str:
        return self._parts()["span_id"]

    @property
    def sampled(self) -> bool:
        return bool(int(self._parts()["flags"], 16) & 0x01)

    def child(self, span_id: str) -> "TraceContext":
        """Return the context of a child span that keeps this trace and its flags."""

        return TraceContext(
            traceparent=f"00-{self.trace_id}-{span_id}-{self._parts()['flags']}",
            tracestate=self.tracestate,
        )

    @classmethod
    def sampled_root(cls, trace_id: str, span_id: str) -> "TraceContext":
        """Return a sampled context that carries no flags or state from another trace."""

        return cls(traceparent=f"00-{trace_id}-{span_id}-01")


class GenAIAgentIdentity(RuntimeModel):
    """The agent a Turn runs as, recorded on its `invoke_agent` span."""

    name: Annotated[str, Field(min_length=1)] | None = None
    id: Annotated[str, Field(min_length=1)] | None = None
    description: Annotated[str, Field(min_length=1)] | None = None

    @classmethod
    def of(
        cls, *, name: str | None, id: str | None, description: str | None = None
    ) -> "GenAIAgentIdentity | None":
        """Keep the non-blank parts of an agent identity, or None when none is.

        A description alone does not identify an agent, so it never makes one.
        """
        name = (name or "").strip() or None
        id = (id or "").strip() or None
        if name is None and id is None:
            return None
        return cls(name=name, id=id, description=(description or "").strip() or None)

    def for_child_spans(self) -> "GenAIAgentIdentity":
        """Keep what every span under the agent span records: the description stays on that span."""
        return GenAIAgentIdentity(name=self.name, id=self.id)


class GenAISpanParent(RuntimeModel):
    """A GenAI operation's parent span and conversation.

    A subagent's Turn takes this parent from the tool call that started it, in
    the parent agent's trace. Its spans then record the subagent's own
    conversation and the parent's as `parent_conversation_id`. Every span under
    a Turn's agent span records that agent, so a span carries its agent's
    identity without its trace's agent span.
    """

    type: Literal["child"] = "child"
    conversation_id: Annotated[str, Field(min_length=1)]
    trace_context: TraceContext
    parent_conversation_id: Annotated[str, Field(min_length=1)] | None = Field(
        default=None, exclude_if=lambda conversation_id: conversation_id is None
    )
    agent: GenAIAgentIdentity | None = Field(default=None, exclude_if=lambda agent: agent is None)

    def span_parent(self, span_id: str) -> "GenAISpanParent":
        return GenAISpanParent(
            conversation_id=self.conversation_id,
            trace_context=self.trace_context.child(span_id),
            parent_conversation_id=self.parent_conversation_id,
            agent=None if self.agent is None else self.agent.for_child_spans(),
        )

    def child_agent_parent(
        self,
        span_id: str,
        *,
        conversation_id: str,
        agent: GenAIAgentIdentity | None,
    ) -> "GenAISpanParent":
        """Parent a subagent's Turn on this agent's span `span_id`.

        The subagent records its own conversation, and this one as its parent's.
        """
        return GenAISpanParent(
            conversation_id=conversation_id,
            trace_context=self.trace_context.child(span_id),
            parent_conversation_id=self.conversation_id,
            agent=agent,
        )


class GenAIRootTraceParent(RuntimeModel):
    """A turn whose entry span roots its own GenAI trace.

    The trace is isolated from the host's infrastructure spans. When the host span
    that caused the turn is known, it is `link_context` and the entry span links
    back to it. The GenAI trace never inherits the host's sampling flags or trace
    state: it is always sampled.
    """

    type: Literal["root"] = "root"
    conversation_id: Annotated[str, Field(min_length=1)]
    trace_id: Annotated[str, Field(pattern=r"^[0-9a-f]{32}$")]
    link_context: TraceContext | None = None
    # The Turn's agent, recorded on its agent span and passed on to every span under it.
    agent: GenAIAgentIdentity | None = Field(default=None, exclude_if=lambda agent: agent is None)

    @field_validator("trace_id")
    @classmethod
    def _validate_trace_id(cls, value: str) -> str:
        if value == "0" * 32:
            raise ValueError("trace_id must not be all zeros")
        return value

    def span_parent(self, span_id: str) -> GenAISpanParent:
        return GenAISpanParent(
            conversation_id=self.conversation_id,
            trace_context=TraceContext.sampled_root(self.trace_id, span_id),
            agent=None if self.agent is None else self.agent.for_child_spans(),
        )

    @classmethod
    def for_turn(
        cls,
        *,
        enabled: bool,
        traceparent: str | None,
        tracestate: str | None,
        conversation_id: str | None,
        session_id: str,
        turn_id: str,
        agent: GenAIAgentIdentity | None = None,
    ) -> "GenAIRootTraceParent | None":
        """Build the parent of an eligible turn, or None when it must not be traced.

        The GenAI trace id comes from the turn's durable identity, so a resumed turn
        keeps its trace. The host trace context, when there is one, only supplies
        the link: without it the turn still gets its sampled, unlinked trace.
        """
        if not enabled:
            return None
        return cls(
            conversation_id=conversation_id or session_id,
            trace_id=derive_trace_id("genai", session_id, turn_id),
            link_context=(
                None
                if traceparent is None
                else TraceContext(traceparent=traceparent, tracestate=tracestate)
            ),
            agent=agent,
        )


# Where a turn's agent operation attaches: the root of its own trace, or a
# child of a known span.
type GenAITraceParent = Annotated[
    GenAIRootTraceParent | GenAISpanParent, Field(discriminator="type")
]


class GenAIAgentOperation(RuntimeModel):
    """Durable identity and timing of one turn's agent operation.

    The span id is derived from the turn identity, so every process that sees
    this value agrees on the agent span without sharing live state.
    """

    parent: GenAITraceParent
    span_id: str
    # Iteration of the Turn's latest agent model call. Tool calls take the
    # iteration that produced them, because Core lets a later iteration reuse
    # a call id.
    iteration: Annotated[int, Field(ge=0)] = 0
    started_at_unix_ms: int | None = None
    finished_at_unix_ms: int | None = None

    def span_parent(self) -> GenAISpanParent:
        return self.parent.span_parent(self.span_id)


class GenAIToolOperation(RuntimeModel):
    """Durable identity, input, and start time of one tool call operation."""

    parent: GenAISpanParent
    span_id: str
    arguments: core_protocol.JsonObject = Field(default_factory=dict)
    started_at_unix_ms: int
    connector_id: str | None = Field(
        default=None, exclude_if=lambda connector_id: connector_id is None
    )


class GenAICoreToolOperation(RuntimeModel):
    """A model tool call that Core executes itself, such as `run_typescript`.

    No host Action carries these calls, so their operation is recorded from
    Core's tool execution observations and kept in Session state until the
    call finishes.
    """

    turn_id: str
    call_id: str
    tool_name: str
    operation: GenAIToolOperation
    # Set when Core finishes the call, or when its Turn ends first.
    finished_at_unix_ms: int | None = None


def derive_trace_id(*parts: str) -> str:
    """Derive a stable non-zero 128-bit trace id from durable identifiers."""

    digest = hashlib.blake2b("\x1f".join(parts).encode(), digest_size=16).digest()
    return f"{int.from_bytes(digest, 'big') or 1:032x}"


def derive_span_id(*parts: str) -> str:
    """Derive a stable non-zero 64-bit span id from durable identifiers."""

    digest = hashlib.blake2b("\x1f".join(parts).encode(), digest_size=8).digest()
    return f"{int.from_bytes(digest, 'big') or 1:016x}"


def tool_call_identity(
    call: core_protocol.RuntimeBuiltinToolCall | core_protocol.ProvidedToolCall,
) -> tuple[str, ToolCategory]:
    """The name and category a tool call's operation reports."""
    if isinstance(call, core_protocol.RuntimeBuiltinToolCall):
        return call.name, "runtime_builtin"
    return f"{call.group_name}.{call.tool_name}", "provided"


class AgentOperationStarted(RuntimeModel):
    type: Literal["agent.started"] = "agent.started"
    session_id: str
    turn_id: str
    # Empty for a Turn whose only input is notifications, such as one a background process's
    # end starts.
    input: list[core_protocol.ContentBlock]
    message_entry_id: str | None = None
    """The history entry of the Turn's input, when this commit recorded it."""


class AgentOperationCompleted(RuntimeModel):
    type: Literal["completed"] = "completed"
    output: list[core_protocol.ContentBlock]
    stop_reason: core_protocol.TurnStopReason | None = None


class AgentOperationFailed(RuntimeModel):
    type: Literal["failed"] = "failed"
    error: core_protocol.ProtocolError


class AgentOperationInterrupted(RuntimeModel):
    type: Literal["interrupted"] = "interrupted"
    reason: str | None = None


type AgentOperationOutcome = Annotated[
    AgentOperationCompleted | AgentOperationFailed | AgentOperationInterrupted,
    Field(discriminator="type"),
]


class AgentOperationFinished(RuntimeModel):
    type: Literal["agent.finished"] = "agent.finished"
    session_id: str
    turn_id: str
    outcome: AgentOperationOutcome
    operation: GenAIAgentOperation | None = None
    session_inputs: dict[str, JsonValue] = Field(default_factory=dict)
    # Whether the model's tool list offered `search_tool_functions` when the Turn ended.
    tool_discovery_offered: bool = False


class ModelOperationStarted(RuntimeModel):
    type: Literal["model.started"] = "model.started"
    action_id: str
    turn_id: str | None = None
    provider: str
    model: str
    purpose: CompletionPurpose
    attempt: int = Field(ge=1)
    request: CompletionRequestVariant
    parent: GenAISpanParent | None = None
    sampling: CompletionSamplingParams = CompletionSamplingParams()
    output_type: str | None = None
    request_stream: bool | None = None


class ModelOperationCompleted(RuntimeModel):
    type: Literal["completed"] = "completed"
    response: core_protocol.CompletionResult
    usage: CompletionUsage | None = None


class ModelOperationFailed(RuntimeModel):
    type: Literal["failed"] = "failed"
    failure: CompletionFailure
    # Set when the provider reported usage before the failure: a finished item's, as for an
    # empty reply, or an early report of a call cut off before its finished item.
    usage: CompletionUsage | None = None


class ModelOperationCancelled(RuntimeModel):
    type: Literal["cancelled"] = "cancelled"


class ModelOperationErrored(RuntimeModel):
    type: Literal["errored"] = "errored"
    error_type: str


type ModelOperationOutcome = Annotated[
    ModelOperationCompleted
    | ModelOperationFailed
    | ModelOperationCancelled
    | ModelOperationErrored,
    Field(discriminator="type"),
]


class ModelOperationFinished(RuntimeModel):
    type: Literal["model.finished"] = "model.finished"
    action_id: str
    turn_id: str | None = None
    provider: str
    model: str
    purpose: CompletionPurpose
    attempt: int = Field(ge=1)
    outcome: ModelOperationOutcome
    # Whatever the provider named before the attempt ended, including a failed one.
    response_id: str | None = None
    response_model: str | None = None
    # From the start of the try that opened the stream (the provider's own retries to open it
    # are not counted) to its first output: text, reasoning, a tool call, held output, or the
    # finished item of an empty reply; naming the response is not output. None when the
    # operation ended before any output.
    time_to_first_token_seconds: float | None = Field(ge=0, default=None)


class ToolOperationStarted(RuntimeModel):
    type: Literal["tool.started"] = "tool.started"
    action_id: str
    turn_id: str
    call_id: str
    tool_name: str
    category: ToolCategory
    arguments: core_protocol.JsonObject = Field(default_factory=dict)


class ToolOperationCompleted(RuntimeModel):
    type: Literal["completed"] = "completed"
    result: core_protocol.ToolSuccessResult


class ToolOperationFailed(RuntimeModel):
    type: Literal["failed"] = "failed"
    result: core_protocol.ToolFailureResult


class ToolOperationCancelled(RuntimeModel):
    type: Literal["cancelled"] = "cancelled"


type ToolOperationOutcome = Annotated[
    ToolOperationCompleted | ToolOperationFailed | ToolOperationCancelled,
    Field(discriminator="type"),
]


class BuiltinFileMetricsObservation(RuntimeModel):
    file_extension: str | None = None
    nb_files_created: int = Field(ge=0, default=0)
    nb_files_modified: int = Field(ge=0, default=0)


class ToolOperationFinished(RuntimeModel):
    """The final outcome of one tool call, emitted once.

    A Host-run call finishes when its result is committed, or is cancelled when
    Core abandons its Action. A call Core runs itself (`executed_by_core`, such as
    `run_typescript`) is reported only when its Turn is traced; no Action carries
    it, so its call id stands in for the Action id. A call Core settles without
    running it is a `ToolOperationNotRun` instead.
    """

    type: Literal["tool.finished"] = "tool.finished"
    action_id: str
    turn_id: str
    call_id: str
    tool_name: str
    category: ToolCategory
    # From dispatch for an abandoned call, which may never have run. None only for a
    # cancelled call whose saved Action has no dispatch time (see the abandoned builder).
    duration_seconds: float | None = Field(ge=0)
    # The tool's run time as its host measured it, without the Temporal round trip. None when
    # the host did not measure it.
    run_duration_seconds: float | None = Field(
        ge=0, default=None, exclude_if=lambda value: value is None
    )
    outcome: ToolOperationOutcome
    operation: GenAIToolOperation | None = None
    builtin_file_metrics: BuiltinFileMetricsObservation | None = None
    # The catalog path of the skill a `skill.read` call named, from the catalog of the call's
    # capability revision; it tells apart two skills of the same name across catalogs. None for
    # any other tool and for a name that catalog lacks. It can hold a user-written skill name, as
    # a Registry skill's path does, so a sink that must not export content leaves it out.
    skill_path: str | None = None
    executed_by_core: bool = False
    # How the call's approval was resolved. A call runs only once approved, so the type
    # has no denied or timed-out value. None when unknown: a call Core runs
    # itself. A call restored from a state saved before this field reads "not_required".
    approval: ToolApprovalOutcome | None = None
    # True when a replacement implementation, such as a test double, produced the
    # result instead of the tool itself.
    mocked: bool = Field(default=False, exclude_if=lambda mocked: not mocked)

    @model_validator(mode="after")
    def _validate_missing_duration(self) -> Self:
        if self.duration_seconds is None and not isinstance(self.outcome, ToolOperationCancelled):
            raise ValueError("only a cancelled tool call may have no duration")
        return self


class ToolOperationNotRun(RuntimeModel):
    """A traced Turn's tool call that Core settled without running it, emitted once.

    Core commits such a call's result itself: a pre-tool Hook skipped it or failed, an
    approval refused it, or a program's call never started. Or the Turn stops while the
    call's pre-tool Hook or approval is pending, and the call is cancelled. No host ran it, so
    it is no `tool.finished`, which counts the calls that ran: it is reported only for its
    span, when its Turn is traced. `duration_seconds` runs from the start of the call's
    pre-tool Hook, when that Hook settled it or was pending when the Turn stopped, so the
    Hook's span sits inside the call's; otherwise the call takes no time.

    `action_id` is the Action id Core gave the call's committed result or pre-tool Hook: the
    id its tool call Action would have had, though no Action ran it. An approval names no
    such id, so a call stopped at its approval has its call id there instead.
    """

    type: Literal["tool.not_run"] = "tool.not_run"
    action_id: str
    turn_id: str
    call_id: str
    tool_name: str
    category: ToolCategory
    outcome: ToolOperationOutcome
    operation: GenAIToolOperation
    duration_seconds: float = Field(ge=0, default=0)


class ToolRunCancelled(RuntimeModel):
    """One run of a tool call stopped by cancellation; not the call's final outcome.

    The Action stays pending: it runs again, or Core abandons it and its
    `ToolOperationFinished` reports the cancellation.
    """

    type: Literal["tool.run_cancelled"] = "tool.run_cancelled"
    action_id: str
    turn_id: str
    call_id: str
    tool_name: str
    category: ToolCategory
    duration_seconds: float = Field(ge=0)


type HookOutcome = Literal["continue", "skip", "accept", "retry", "reject", "failed", "cancelled"]


class HookOperationFinished(RuntimeModel):
    """The final outcome of one Hook Action, which runs every Hook Core selected for one hook point.

    It finishes when its result is committed, or is cancelled when Core abandons its Action.
    """

    type: Literal["hook.finished"] = "hook.finished"
    action_id: str
    turn_id: str
    hook: core_protocol.HookPoint
    hook_ids: list[str]
    tool_call_id: str | None = None
    outcome: HookOutcome
    error: core_protocol.ProtocolError | None = None
    # The skip or reject reason, or the retry feedback; attached only when the span is emitted.
    reason: list[core_protocol.ContentBlock] = Field(default_factory=list)
    duration_seconds: float = Field(ge=0)
    operation: GenAIToolOperation


__all__ = [
    "AgentOperationCompleted",
    "AgentOperationFailed",
    "AgentOperationFinished",
    "AgentOperationInterrupted",
    "AgentOperationOutcome",
    "AgentOperationStarted",
    "BuiltinFileMetricsObservation",
    "GenAIAgentIdentity",
    "GenAIAgentOperation",
    "GenAICoreToolOperation",
    "GenAIToolOperation",
    "GenAISpanParent",
    "GenAIRootTraceParent",
    "GenAITraceParent",
    "ModelOperationCancelled",
    "ModelOperationCompleted",
    "ModelOperationErrored",
    "ModelOperationFailed",
    "ModelOperationFinished",
    "ModelOperationOutcome",
    "ModelOperationStarted",
    "ToolOperationCancelled",
    "ToolOperationCompleted",
    "ToolOperationFailed",
    "ToolOperationFinished",
    "ToolOperationOutcome",
    "ToolOperationNotRun",
    "ToolOperationStarted",
    "ToolApprovalOutcome",
    "ToolCategory",
    "ToolRunCancelled",
    "HookOperationFinished",
    "HookOutcome",
    "TraceContext",
    "derive_span_id",
]
