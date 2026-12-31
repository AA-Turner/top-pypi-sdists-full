"""The events the Runtime emits for observability, and the sink a Host gives it.

A Host passes one `ObservabilitySink`. The Runtime calls its `emit` with each
`ObservabilityEvent`, synchronously: a sink never yields, so it cannot change
what the Runtime does or the order it does it in. An error a sink raises is
logged and dropped: as a warning the first time, at debug level when it repeats (see
`guarded_sink`). Delivery is at-least-once: see
`ObservabilitySink`. Every event class and its outcome types import from here;
`runtime.genai` also holds the trace identity.

Two kinds of model events describe one completion:

- `model_attempt.*`: one completion attempt, with safe sizes and usage. Usage
  counts read these. On the Workflow host it runs from before the provider is
  built to the end of the activity attempt; on the local host it is one
  completion call, its retries from the start included, and a stall retry is a
  new attempt. `ModelAttemptProgress` ends it the same way on both.
- `model.*`: one provider call, with the request and the response. A stream
  retried from the start is two calls.

Two content-free events report the Harness's own API calls: `session_command.finished`
for each synchronous call and `turn.finished` for each Turn's outcome, each already
classified into the closed outcome and cause vocabularies defined here.
"""

import asyncio
import time
from collections.abc import Awaitable, Callable, Mapping
from typing import TYPE_CHECKING, Annotated, Literal, Protocol

from pydantic import ConfigDict, Field, JsonValue, ValidationError

from ..app_server.session.models.callbacks import CallbackKind
from ..app_server.session.models.configuration import SkillInlineContentMigrationError
from ..core import protocol as core_protocol
from .completion.extensions import UnsupportedCompletionProviderError
from .completion.models import (
    CompletionAssistantMessagePart,
    CompletionExecutionFailed,
    CompletionExecutionResult,
    CompletionExecutionSucceeded,
    CompletionMessageContent,
    CompletionPurpose,
    CompletionRequestVariant,
    CompletionStreamItem,
    CompletionTextContentPart,
    CompletionUsage,
    ModelCompletionFinished,
    is_model_output,
)
from .completion.profile.types import ProfileError
from .completion.state import CompletionHistoryMode
from .errors import AgentConfigurationError, ToolNameCollisionError
from .genai import (
    AgentOperationCompleted,
    AgentOperationFailed,
    AgentOperationFinished,
    AgentOperationInterrupted,
    AgentOperationOutcome,
    AgentOperationStarted,
    BuiltinFileMetricsObservation,
    HookOperationFinished,
    ModelOperationCancelled,
    ModelOperationCompleted,
    ModelOperationErrored,
    ModelOperationFailed,
    ModelOperationFinished,
    ModelOperationOutcome,
    ModelOperationStarted,
    ToolCategory,
    ToolOperationCancelled,
    ToolOperationCompleted,
    ToolOperationFailed,
    ToolOperationFinished,
    ToolOperationNotRun,
    ToolOperationOutcome,
    ToolOperationStarted,
    ToolRunCancelled,
)
from .logging import get_logger
from .model import RuntimeModel
from .turn_failures import (
    TURN_FAILURE_REASONS,
    TURN_FAILURES,
    HarnessApiCause,
    HarnessApiOutcome,
)

if TYPE_CHECKING:
    from .session.commands import SessionCommandResult

logger = get_logger(__name__)

type CompletionCallType = Literal["main_call", "secondary_call"]


def completion_call_type(purpose: CompletionPurpose, iteration: int) -> CompletionCallType:
    """Classify one completion's turn position for `model_attempt.*` observations.

    Only the call answering the user's prompt is the main one; a tool-driven
    iteration and compaction are both secondary. Completion metadata also uses
    this as the default `call_type` when the host does not supply one.
    """
    return "main_call" if purpose == "agent" and iteration == 0 else "secondary_call"


type CompletionAttemptOutcome = Literal[
    "completed",
    "failed",
    "cancelled",
    "completed_close_failed",
]

type HarnessCommandApi = Literal[
    "session_start",
    "turn_start",
    "message_send",
    "turn_steer",
    "turn_interrupt",
    "cancel",
    "instructions_upsert",
    "instructions_delete",
]
type HarnessApi = HarnessCommandApi | Literal["turn"]
"""A Harness call measured for the API SLA. ``turn`` is the asynchronous outcome of a
Turn; every other value is the synchronous acceptance of one call."""
type HarnessHost = Literal["workflow", "local"]
type HarnessApiClassification = tuple[HarnessApiOutcome, HarnessApiCause]

_SUCCESS: HarnessApiClassification = ("success", "none")
_CANCELLED: HarnessApiClassification = ("cancelled", "none")
_CLIENT_ERROR: HarnessApiClassification = ("client_error", "client")
_UNKNOWN_FAILURE: HarnessApiClassification = ("failure", "other")
_RUNTIME_FAILURE: HarnessApiClassification = ("failure", "runtime_error")

TURN_FAILURE_CLASSIFICATION: Mapping[str, HarnessApiClassification] = {
    code: (failure.outcome, failure.cause) for code, failure in TURN_FAILURES.items()
}
"""How a `TurnFailed` code counts against the Turn SLA, from `turn_failures.TURN_FAILURES`. Any
other code is ``failure/other``."""

CALL_REFUSAL_CODES: frozenset[str] = frozenset(
    {
        # The error codes of Core `invalid_command` rejections, which count as that rejection.
        "output_type_mismatch",
        "session_stopping",
        "turn_not_active",
        # The Session API refuses a message's upload links before the Runtime receives it, so
        # no call is recorded.
        "upload_link_invalid",
        "upload_metadata_mismatch",
        "upload_not_found",
        # The Session API refuses a configuration write or a fork before it reaches a Turn.
        "context_does_not_fit",
        "immutable_field",
        "invalid_config",
        "invalid_workdir",
        # The Session API refuses a part in the wrong encryption form for its Session.
        "encryption_mismatch",
        # The Session API refuses a plain Session that the operator or its agent requires encrypted.
        "encryption_required",
        # The Session refuses an app's tool call, which runs in no Turn. The call's history entry
        # carries this code when its `pre_tool_call` Hooks left arguments the policy denies, and
        # the next one when the policy would ask before them.
        "app_tool_call_refused",
        "app_tool_call_needs_approval",
    }
)
"""Codes that refuse a call before it reaches a Turn. Only the literal codes that the
classification test's source scan finds are listed, not every refusal. They never end a Turn,
so a Turn that does fail with one is ``failure/other``, like an unknown code."""

TOOL_CALL_ONLY_CODES: frozenset[str] = frozenset(
    {
        "approval_failed",
        "callback_abandoned",
        "callback_timed_out",
        "client_tool_failed",
        "command_failed",
        "connector_authentication_failed",
        "connector_authentication_timeout",
        "connector_denied",
        "connector_unavailable",
        "deprecated_tool",
        "filesystem_write_failed",
        "interrupted",
        "invalid_arguments",
        "invalid_image_data",
        "invalid_skill_content",
        "invalid_tool_call",
        "mcp_credential_rejected",
        "mcp_credential_unavailable",
        "not_direct_child",
        "permission_denied",
        "policy_rejected",
        "pre_tool_call_arguments_invalid",
        "process_not_running",
        "program_results_too_large",
        "program_round_deadline_exceeded",
        "program_round_no_time_left",
        "runtime_builtin_output_schema_mismatch",
        "tool_arguments_contract_mismatch",
        "tool_call_cancelled",
        "tool_failed",
        "tool_result_too_large",
        "tool_result_too_large_for_history",
        "tool_returned_error",
        "tool_skipped",
        "tool_timeout",
        "unknown_process",
        "unknown_skill",
        "unsupported_callback",
        "unsupported_runtime_builtin",
        "unsupported_tool",
    }
)
"""Codes of tool errors the model receives. They never end a Turn on their own, so a Turn
that does fail with one, because a client Hook's error names it, is ``failure/other``, like
an unknown code."""

AGENT_TOOL_ERROR_CODES: frozenset[str] = frozenset(
    {
        "encrypted_session",
        "encryption_mismatch",
        "encryption_required",
        "execution_token_invalid",
        "execution_token_required",
        "identity_conflict",
        "input_conflict",
        "invalid_arguments",
        "invalid_child_id",
        "invalid_command",
        "invalid_correlation",
        "invalid_definition",
        "invalid_path",
        "invalid_root",
        "invalid_state",
        "invalid_tool_call",
        "message_too_large",
        "not_child",
        "not_deployment_worker",
        "not_direct_child",
        "out_of_order_input",
        "output_type_mismatch",
        "parent_closed",
        "policy_rejected",
        "recipient_workflow_failed",
        "sandbox_provisioning_failed",
        "session_closed",
        "session_not_found",
        "session_procedure_rejected",
        "stale_input",
        "subagent_concurrency_limit",
        "subagent_config_name_missing",
        "subagent_delivery_failed",
        "subagent_depth_limit",
        "subagent_interrupt_timed_out",
        "subagent_name_conflict",
        "subagent_not_found",
        "subagent_not_running",
        "subagent_queue_full",
        "subagent_turn_ended",
        "subagent_type_not_found",
        "subagent_unavailable",
        "unsupported_command",
        "worker_credential_invalid",
        "worker_credential_missing",
        "workflow_command_rejected",
        "workflow_unavailable",
    }
)
"""Bounded failure codes of the built-in ``agents.*`` and ``self.*`` tools, covering the
Runtime's own refusals, Core command rejections forwarded on child admission, worker
control-plane errors, and 4xx Session procedure refusals forwarded to a tool failure (5xx
procedure errors are retried and reach a tool as ``subagent_delivery_failed``). Any other
code is recorded as ``other``."""

COMMAND_REJECTION_CLASSIFICATION: Mapping[str, HarnessApiClassification] = {
    "stale_input": _CLIENT_ERROR,
    "out_of_order_input": _CLIENT_ERROR,
    "input_conflict": _CLIENT_ERROR,
    "invalid_state": _CLIENT_ERROR,
    "invalid_correlation": _CLIENT_ERROR,
    "invalid_command": _CLIENT_ERROR,
    # Core's pending intake is full: our capacity, not the caller's mistake.
    "queue_full": ("failure", "overload"),
}
"""How each Core `CommandRejection` code counts against the command-acceptance SLA."""


def classify_turn_failure(code: str, details: JsonValue = None) -> HarnessApiClassification:
    """Classify the `ProtocolError` a Turn failed with, by its code and `details.reason` when
    `turn_failures.TURN_FAILURE_REASONS` lists them, else by its code."""
    reason = details.get("reason") if isinstance(details, dict) else None
    if isinstance(reason, str) and (classification := TURN_FAILURE_REASONS.get((code, reason))):
        return classification
    return TURN_FAILURE_CLASSIFICATION.get(code, _UNKNOWN_FAILURE)


def classify_turn_result(
    observation: (
        core_protocol.TurnCompletedObservation
        | core_protocol.TurnFailedObservation
        | core_protocol.TurnInterruptedObservation
    ),
) -> HarnessApiClassification:
    """Classify how a Turn ended. Every completion succeeds, whatever its stop reason,
    and every interruption (interrupt, cancel, or Session limit) is cancelled."""
    match observation:
        case core_protocol.TurnCompletedObservation():
            return _SUCCESS
        case core_protocol.TurnInterruptedObservation():
            return _CANCELLED
        case core_protocol.TurnFailedObservation():
            return classify_turn_failure(observation.error.code, observation.error.details)


def is_refused(classification: HarnessApiClassification) -> bool:
    """Whether a call so classified was refused or failed, rather than accepted or cancelled."""
    outcome, _cause = classification
    return outcome in ("client_error", "failure")


def classify_command_result(result: "SessionCommandResult") -> HarnessApiClassification:
    """Classify a synchronous command's answer."""
    match result.type:
        case "accepted" | "agent_message_accepted":
            return _SUCCESS
        case "rejected":
            return COMMAND_REJECTION_CLASSIFICATION.get(result.rejection.code, _UNKNOWN_FAILURE)


class ObservationContext(RuntimeModel):
    """Host-supplied safe attributes carried to the model attempt events."""

    attributes: dict[str, str] = Field(default_factory=dict)


ObservationContextFactory = Callable[[str | None], ObservationContext | None]
"""Build the context of a Turn's model attempts from its Turn id, or None for no context."""
CompletionObservationContext = ObservationContext | ObservationContextFactory
"""The context a Host gives every model attempt: one for all Turns, or a factory per Turn."""


# The (factory, error type) pairs already logged as a warning, for the whole process, as for
# sinks: a Workflow worker builds a Host, and so its factory guard, for each Turn.
_warned_context_failures: set[tuple[str, str]] = set()


def observation_context_factory(
    context: CompletionObservationContext | None,
) -> ObservationContextFactory:
    """Resolve a completion observation context to a factory keyed by Turn id.

    A factory is guarded on every Host, as a sink is: observability never changes Runtime
    work. One that raises, or that returns something other than an
    `ObservationContext` or None, leaves the attempt without context. Each factory and error
    type is logged as a warning once per process, then at debug level.
    """
    if context is None or isinstance(context, ObservationContext):
        return lambda _turn_id: context
    factory = context

    def guarded(turn_id: str | None) -> ObservationContext | None:
        return _guarded_host_call(
            factory,
            lambda: factory(turn_id),
            expected=(ObservationContext, type(None)),
            event="Completion observation context failed",
            warned=_warned_context_failures,
            turn_id=turn_id,
        )

    return guarded


def _guarded_host_call[T](
    source: Callable[..., object],
    call: Callable[[], object],
    *,
    expected: tuple[type[T], ...],
    event: str,
    warned: set[tuple[str, str]],
    **fields: str | None,
) -> T | None:
    """Run `call`, which calls the Host's `source`, and return its result, or None on failure.

    The one guard for the Host callables of the Runtime (observation context factories,
    completion metadata sources). A Host callable only describes Runtime work, so its failure
    never changes that work: one that raises, or that returns something that is not an
    instance of `expected`, gives None.
    Each source and error type in `warned` is logged as `event` at warning level once, then at
    debug level; the caller picks how long `warned` lives. `fields` go on the log as they are.
    """
    try:
        result = call()
    # The source is synchronous, so a CancelledError here is its own, never a cancellation of
    # the caller's task.
    except (Exception, asyncio.CancelledError) as error:
        _log_host_call_failure(source, type(error).__name__, None, event, warned, fields)
        return None
    if not isinstance(result, expected):
        _log_host_call_failure(
            source, TypeError.__name__, type(result).__name__, event, warned, fields
        )
        return None
    return result


def _log_host_call_failure(
    source: Callable[..., object],
    error_type: str,
    returned_type: str | None,
    event: str,
    warned: set[tuple[str, str]],
    fields: Mapping[str, str | None],
) -> None:
    source_name = (
        f"{getattr(source, '__module__', type(source).__module__)}."
        f"{getattr(source, '__qualname__', type(source).__qualname__)}"
    )
    failure = (source_name, error_type)
    log = logger.debug if failure in warned else logger.warning
    warned.add(failure)
    # The error's message is left out on purpose, as for sinks: it can quote content.
    log(
        event,
        source=source_name,
        error_type=error_type,
        returned_type=returned_type,
        **fields,
    )


class CompletionUsageObservation(RuntimeModel):
    input_tokens: int = Field(ge=0, default=0)
    output_tokens: int = Field(ge=0, default=0)
    cache_read_tokens: int = Field(ge=0, default=0)
    cache_write_tokens: int = Field(ge=0, default=0)
    reasoning_tokens: int = Field(ge=0, default=0)
    total_tokens: int | None = Field(ge=0, default=None)


class ModelAttemptStarted(RuntimeModel):
    type: Literal["model_attempt.started"] = "model_attempt.started"
    action_id: str
    turn_id: str | None = None
    context: ObservationContext = Field(default_factory=ObservationContext)
    model: str
    provider: str
    purpose: CompletionPurpose = "agent"
    call_type: CompletionCallType
    context_characters: int = Field(ge=0)
    context_messages: int = Field(ge=0)
    prompt_characters: int = Field(ge=0)


class ModelAttemptFinished(RuntimeModel):
    type: Literal["model_attempt.finished"] = "model_attempt.finished"
    action_id: str
    turn_id: str | None = None
    context: ObservationContext = Field(default_factory=ObservationContext)
    model: str
    provider: str
    purpose: CompletionPurpose = "agent"
    call_type: CompletionCallType
    outcome: CompletionAttemptOutcome
    duration_seconds: float = Field(ge=0)
    # None when the attempt ended before the provider streamed anything.
    time_to_first_token_seconds: float | None = Field(ge=0, default=None)
    stop_reason: str
    # Every provider call of the attempt, a call retried inside it included.
    usage: CompletionUsageObservation = Field(default_factory=CompletionUsageObservation)
    error_type: str | None = None
    completion_history_mode: CompletionHistoryMode = CompletionHistoryMode.OFF
    # The HTTP status the provider answered a failed attempt with, when it answered one.
    status_code: int | None = None


class SessionCommandFinished(RuntimeModel):
    """One synchronous Harness call answered: accepted, refused, or raised."""

    type: Literal["session_command.finished"] = "session_command.finished"
    api: HarnessCommandApi
    outcome: HarnessApiOutcome
    cause: HarnessApiCause
    duration_seconds: float = Field(ge=0)
    turn_id: str | None = None
    # The refusal or failure code; the metric labels only the codes the Harness lists.
    code: str | None = None


class TurnTimeSplit(RuntimeModel):
    """A Turn's duration split by who spent it.

    Each part is the union of its intervals, so parallel calls count once. Parts can
    overlap. The overhead is the time no part covers, so it is never negative.
    """

    model_seconds: float = Field(ge=0)
    tool_seconds: float = Field(ge=0)
    callback_wait_seconds: float = Field(ge=0)
    self_wait_seconds: float = Field(ge=0)
    platform_overhead_seconds: float = Field(ge=0)


class TurnFinished(RuntimeModel):
    """One Turn ended, timed from its durable admission to its committed end.

    `time_split` splits `duration_seconds` for a Turn that succeeded in this Host's run.
    A Turn that failed or was cancelled has none: it ends before its tool calls and
    callback waits settle, so their time would show as overhead. Nor has a Turn admitted
    before the run started, such as one a Workflow carried over Continue-As-New.

    `state_bytes` is the size of the Session state the Runtime holds when the Turn ends: the
    length of its committed Core checkpoint, which Core serializes at every commit, in
    characters of that JSON (the UTF-8 size for ASCII text, up to 3 times less for CJK).

    `root_turn_id` and `parent_turn_id` place the Turn among its Session Tree's Turns, as
    `TurnLineage` does: both None when its lineage is unknown, and `parent_turn_id` None for a
    Turn at the top.
    """

    type: Literal["turn.finished"] = "turn.finished"
    turn_id: str
    outcome: HarnessApiOutcome
    cause: HarnessApiCause
    started_at_unix_ms: int = Field(ge=0)
    duration_seconds: float = Field(ge=0)
    # The failure code; the metric labels only the codes the Harness lists.
    code: str | None = None
    time_split: TurnTimeSplit | None = Field(default=None, exclude_if=lambda value: value is None)
    state_bytes: int | None = Field(default=None, ge=0, exclude_if=lambda value: value is None)
    root_turn_id: str | None = Field(default=None, exclude_if=lambda value: value is None)
    parent_turn_id: str | None = Field(default=None, exclude_if=lambda value: value is None)


class CallbackWaitFinished(RuntimeModel):
    """One wait of a Turn on a callback ended: answered, timed out or closed.

    `kind` is the kind of the public callback. `call_id` is the tool call the callback is
    about, None for a Hook that is not about one.
    """

    type: Literal["callback_wait.finished"] = "callback_wait.finished"
    turn_id: str
    callback_id: str
    kind: CallbackKind
    call_id: str | None = None
    duration_seconds: float = Field(ge=0)


class ContextCompactionFinished(RuntimeModel):
    """One automatic compaction ended inside a Turn: compacted, or failed with the Turn.

    Emitted once, when the Runtime commits Core's compaction observation. It carries no
    summary and no error message: only ids, the outcome and the failure code.
    """

    type: Literal["context_compaction.finished"] = "context_compaction.finished"
    turn_id: str
    compaction_id: str
    attempt: int = Field(gt=0)
    outcome: Literal["compacted", "failed"]
    # The Session's automatic compaction threshold, in tokens, when the compaction ended.
    compaction_threshold: int = Field(gt=0)
    # Core's failure code (`invalid_compaction_summary`, `compaction_request_too_large`,
    # `compaction_replacement_too_large` or a provider code); None when compacted.
    code: str | None = None
    # The Vibe CLI's `compaction_failed` reason for a rejected summary, read from Core's
    # fixed message (never exported); None when compacted or for any other code.
    reason: Literal["tool_call", "empty_summary"] | None = None
    # The model and provider type of the route that compaction calls take: the separate
    # compaction model, or else the agent's. None when the Runtime holds no route.
    model: str | None = None
    provider: str | None = None


type _CompletionOutcome = Literal["succeeded", "failed", "cancelled"]
type _OutputTokenCoverage = Literal["complete", "partial", "missing"]


class _CompletionElapsed(RuntimeModel):
    """One admitted local completion's elapsed time and observed output tokens.

    Emitted once per admitted completion (including provider, stream, and stall retries)
    only to opt-in observers bound via `_with_completion_elapsed`. Carries no prompt,
    reply, tool, or error content.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    type: Literal["completion.elapsed"] = "completion.elapsed"
    admission_id: str
    started_at_unix_ns: int
    ended_at_unix_ns: int
    session_id: str | None
    action_id: str
    turn_id: str | None
    outcome: _CompletionOutcome
    elapsed_ns: int = Field(ge=0)
    observed_output_tokens: int | None = Field(ge=0)
    output_token_coverage: _OutputTokenCoverage


type ObservabilityEvent = Annotated[
    AgentOperationStarted
    | AgentOperationFinished
    | ModelAttemptStarted
    | ModelAttemptFinished
    | ModelOperationStarted
    | ModelOperationFinished
    | ToolOperationStarted
    | ToolRunCancelled
    | ToolOperationFinished
    | ToolOperationNotRun
    | HookOperationFinished
    | SessionCommandFinished
    | TurnFinished
    | CallbackWaitFinished
    | ContextCompactionFinished,
    Field(discriminator="type"),
]


class ObservabilitySink(Protocol):
    """Receive the Runtime's observability events without affecting its work.

    `emit` is synchronous and must not block: queue the event for a background
    exporter, or record it in memory. The Runtime does not copy the event, so a
    sink must not change it.

    Delivery is at-least-once. One run emits each event once, and the Workflows
    host drops every event while Workflow code replays its history. A
    Workflow-task retry or an activity retry runs the same work again and emits
    its events again, so a sink that counts or exports must deduplicate by the
    event's ids: `session_id`, `turn_id`, `action_id`, `call_id` and `attempt`.

    A sink can receive events that carry content: the
    model request and response (`model.started`, `model.finished`), the Turn's
    input and output and the Session inputs (`agent.started`, `agent.finished`),
    tool arguments and results (`tool.started`, `tool.finished`, `tool.not_run`), and error
    messages, which can quote any of these. Nothing in the types keeps content
    away from a sink, so a sink that must not export content (metrics, logs,
    usage records) must match only the events it needs and read only their
    content-free fields: never export a whole event (`event.model_dump()`).
    """

    def emit(self, event: ObservabilityEvent) -> None: ...


# The (sink class, event type, error type) triples already logged as a warning, for the whole
# process: a Workflow worker builds a Host, and so its guards, for each Turn. The sink class is
# named with its module, so two sink classes of the same name each warn, and the log tells them
# apart.
_warned_sink_failures: set[tuple[str, str, str]] = set()


class _Receiver[T](Protocol):
    def emit(self, event: T) -> None: ...


class _GuardedSink[T: ObservabilityEvent | _CompletionElapsed]:
    def __init__(self, sink: _Receiver[T]) -> None:
        self.sink = sink

    def emit(self, event: T) -> None:
        try:
            self.sink.emit(event)
        # `emit` is synchronous, so a CancelledError here is the sink's own, never a cancellation
        # of the caller's task.
        except (Exception, asyncio.CancelledError) as error:  # noqa: BLE001 - observability never changes Runtime work.
            sink_type = type(self.sink)
            sink_name = f"{sink_type.__module__}.{sink_type.__qualname__}"
            failure = (sink_name, event.type, type(error).__name__)
            log = logger.debug if failure in _warned_sink_failures else logger.warning
            _warned_sink_failures.add(failure)
            # The error's message is left out on purpose: it can quote the event's content
            # (prompt, tool arguments or results).
            log(
                "Observability sink failed",
                sink=sink_name,
                event_type=event.type,
                error_type=type(error).__name__,
            )


def guarded_sink(sink: ObservabilitySink | None) -> ObservabilitySink | None:
    """Return `sink` with its errors logged and dropped, or None when there is no sink.

    A sink already guarded is returned as it is, so each event passes one guard.

    A broken sink fails on every event, so the guard logs each sink class, event type and
    error type as a warning once per process, naming the sink's class with its module, then at
    debug level. It never warns for them again, not even after the sink recovers: a sink that
    fails on only some events of one type would otherwise warn on each of them. The record is
    process-wide because a Workflow worker builds a Host, and so its guards, for each Turn,
    and its completion activity guards its sinks for each attempt.
    """

    if sink is None or isinstance(sink, _GuardedSink | _FanOut):
        return sink
    return _GuardedSink(sink)


class _FanOut:
    def __init__(self, sinks: tuple[ObservabilitySink, ...]) -> None:
        self.sinks = sinks

    def emit(self, event: ObservabilityEvent) -> None:
        for sink in self.sinks:
            sink.emit(event)


def fan_out(*sinks: ObservabilitySink | None) -> ObservabilitySink | None:
    """Return one sink that passes each event to every given sink, in order.

    Each sink is guarded: one that raises is logged and dropped, and the next one still
    gets the event. None entries are skipped; with no sink left, the result is None.
    """

    guarded = tuple(sink for sink in map(guarded_sink, sinks) if sink is not None)
    if not guarded:
        return None
    if len(guarded) == 1:
        return guarded[0]
    return _FanOut(guarded)


class _TimingOnly:
    def __init__(self, observer: _Receiver[_CompletionElapsed]) -> None:
        self.target = _GuardedSink[_CompletionElapsed](observer)

    def emit(self, event: ObservabilityEvent) -> None:
        # The host may also use this sink outside completion execution. Never forward content.
        pass


def _with_completion_elapsed(observer: _Receiver[_CompletionElapsed]) -> ObservabilitySink:
    """Return a sink that opts into local `_CompletionElapsed` observations only."""
    return _TimingOnly(observer)


def _local_sinks(
    sink: ObservabilitySink | None,
) -> tuple[ObservabilitySink | None, tuple[_Receiver[_CompletionElapsed], ...]]:
    """Separate opt-ins once at binding, leaving existing observers on the original path."""
    if isinstance(sink, _FanOut):
        parts = [_local_sinks(child) for child in sink.sinks]
        targets = tuple(target for _, group in parts for target in group)
        if targets:
            return fan_out(*(legacy for legacy, _ in parts)), targets
    leaf = sink.sink if isinstance(sink, _GuardedSink) else sink
    if isinstance(leaf, _TimingOnly):
        return None, (leaf.target,)
    return guarded_sink(sink), ()


def model_attempt_started(
    request: CompletionRequestVariant,
    *,
    model: str,
    provider: str,
    context: ObservationContext | None,
) -> ModelAttemptStarted:
    """Describe one model attempt of `request` with safe sizes only, never its content."""
    return ModelAttemptStarted(
        action_id=request.action_id,
        turn_id=request.turn_id,
        context=context or ObservationContext(),
        model=model,
        provider=provider,
        purpose=request.purpose,
        call_type=completion_call_type(request.purpose, request.iteration),
        context_characters=sum(
            _message_characters(message.content) for message in request.messages
        ),
        context_messages=len(request.messages),
        prompt_characters=_latest_user_prompt_characters(request),
    )


def model_attempt_finished(
    started: ModelAttemptStarted,
    outcome: CompletionExecutionResult,
    *,
    duration_seconds: float,
    time_to_first_token_seconds: float | None,
    usage: CompletionUsage | None,
    completion_history_mode: CompletionHistoryMode = CompletionHistoryMode.OFF,
) -> ModelAttemptFinished:
    """End an attempt with the outcome its completion returned: completed or failed."""
    if isinstance(outcome, CompletionExecutionSucceeded):
        return terminal_model_attempt(
            started,
            outcome="completed",
            duration_seconds=max(0.0, duration_seconds),
            time_to_first_token_seconds=time_to_first_token_seconds,
            stop_reason=outcome.result.finish_reason,
            usage=completion_usage_observation(usage),
            completion_history_mode=completion_history_mode,
        )
    assert isinstance(outcome, CompletionExecutionFailed)
    return terminal_model_attempt(
        started,
        outcome="failed",
        duration_seconds=max(0.0, duration_seconds),
        time_to_first_token_seconds=time_to_first_token_seconds,
        stop_reason="error",
        usage=completion_usage_observation(usage),
        error_type=f"completion_{outcome.failure.kind}",
        completion_history_mode=completion_history_mode,
        status_code=outcome.failure.status_code,
    )


def terminal_model_attempt(
    started: ModelAttemptStarted,
    *,
    outcome: CompletionAttemptOutcome,
    duration_seconds: float,
    time_to_first_token_seconds: float | None,
    stop_reason: str,
    usage: CompletionUsageObservation | None = None,
    error_type: str | None = None,
    completion_history_mode: CompletionHistoryMode = CompletionHistoryMode.OFF,
    status_code: int | None = None,
) -> ModelAttemptFinished:
    """End an attempt with `outcome`, repeating the identity `started` reported."""
    return ModelAttemptFinished(
        action_id=started.action_id,
        turn_id=started.turn_id,
        context=started.context,
        model=started.model,
        provider=started.provider,
        purpose=started.purpose,
        call_type=started.call_type,
        outcome=outcome,
        duration_seconds=duration_seconds,
        time_to_first_token_seconds=time_to_first_token_seconds,
        stop_reason=stop_reason,
        usage=usage or CompletionUsageObservation(),
        error_type=error_type,
        completion_history_mode=completion_history_mode,
        status_code=status_code,
    )


def completion_usage_observation(
    usage: CompletionUsage | None,
) -> CompletionUsageObservation:
    if usage is None:
        return CompletionUsageObservation()
    return CompletionUsageObservation(
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        cache_read_tokens=usage.cache_read_tokens,
        cache_write_tokens=usage.cache_write_tokens,
        reasoning_tokens=usage.reasoning_tokens,
        total_tokens=usage.total_tokens,
    )


class ModelAttemptProgress:
    """What the provider calls of one model attempt produced, and how the attempt ends.

    Every Host records the same facts here and ends the attempt with one of `finished`,
    `cancelled` or `raised`, so one attempt reports the same `model_attempt.finished` on
    every Host. Time runs from when the attempt started.
    """

    def __init__(
        self,
        started: ModelAttemptStarted,
        *,
        completion_history_mode: CompletionHistoryMode = CompletionHistoryMode.OFF,
    ) -> None:
        self.started = started
        self.completion_history_mode = completion_history_mode
        self.started_at = time.monotonic()
        self.time_to_first_token_seconds: float | None = None
        # Provider calls this attempt made: more than one means it retried inside the call.
        self.calls = 0
        # Whether the latest provider call reached its finished item.
        self.call_finished = False
        # The usage every provider call consumed, summed: a finished call's, an empty reply's
        # included, and what a call cut off before its finished item had reported.
        self.usage: CompletionUsage | None = None

    def record_call(self) -> None:
        """A provider call starts: its finished item is not known yet."""
        self.calls += 1
        self.call_finished = False

    def record_item(self, item: CompletionStreamItem) -> None:
        """Record one item a provider call streamed, as it arrives from the provider.

        Every Host calls this for each item, so they all agree on what output is: the rule of
        `is_model_output`, which the stream guard also follows.
        """
        if isinstance(item, ModelCompletionFinished):
            self.call_finished = True
        if is_model_output(item):
            self.record_output()

    def record_output(self) -> None:
        if self.time_to_first_token_seconds is None:
            self.time_to_first_token_seconds = time.monotonic() - self.started_at

    def record_finished(self, usage: CompletionUsage | None) -> None:
        """Add the usage a provider call consumed, once it ended (`on_finished`).

        None comes only from a call that ended with its reply: a finished item without usage,
        or a compaction stopped at its reasoning limit, which yields no finished item. A call
        cut off before its reply reports the usage it streamed, never None.
        """
        if usage is None:
            self.call_finished = True
            return
        total = self.usage
        self.usage = (
            usage
            if total is None
            else CompletionUsage(
                input_tokens=total.input_tokens + usage.input_tokens,
                output_tokens=total.output_tokens + usage.output_tokens,
                cache_read_tokens=total.cache_read_tokens + usage.cache_read_tokens,
                cache_write_tokens=total.cache_write_tokens + usage.cache_write_tokens,
                reasoning_tokens=total.reasoning_tokens + usage.reasoning_tokens,
                total_tokens=(
                    None
                    if total.total_tokens is None or usage.total_tokens is None
                    else total.total_tokens + usage.total_tokens
                ),
            )
        )

    def finished(self, outcome: CompletionExecutionResult) -> ModelAttemptFinished:
        """End the attempt with the outcome its completion returned."""
        return model_attempt_finished(
            self.started,
            outcome,
            duration_seconds=self._duration_seconds(),
            time_to_first_token_seconds=self.time_to_first_token_seconds,
            usage=self.usage,
            completion_history_mode=self.completion_history_mode,
        )

    def cancelled(self) -> ModelAttemptFinished:
        return terminal_model_attempt(
            self.started,
            outcome="cancelled",
            duration_seconds=self._duration_seconds(),
            time_to_first_token_seconds=self.time_to_first_token_seconds,
            stop_reason="cancelled",
            # Every call that finished consumed its tokens, and the cancelled one what it reported.
            usage=completion_usage_observation(self.usage),
            completion_history_mode=self.completion_history_mode,
        )

    def raised(self) -> ModelAttemptFinished:
        """End an attempt whose completion raised, a stall included.

        An error after the latest call's finished item failed only to close its stream.
        """
        return terminal_model_attempt(
            self.started,
            outcome="completed_close_failed" if self.call_finished else "failed",
            duration_seconds=self._duration_seconds(),
            time_to_first_token_seconds=self.time_to_first_token_seconds,
            stop_reason="error",
            # The tokens were consumed even though the stream did not close cleanly.
            usage=completion_usage_observation(self.usage),
            error_type=(
                "completion_close_failed" if self.call_finished else "completion_execution_failed"
            ),
            completion_history_mode=self.completion_history_mode,
        )

    def _duration_seconds(self) -> float:
        return max(0.0, time.monotonic() - self.started_at)


def _message_characters(
    content: CompletionMessageContent | list[CompletionAssistantMessagePart],
) -> int:
    if isinstance(content, str):
        return len(content)
    return sum(
        len(part.text) if isinstance(part, CompletionTextContentPart) else 0 for part in content
    )


def _latest_user_prompt_characters(request: CompletionRequestVariant) -> int:
    for message in reversed(request.messages):
        if message.role == "user":
            return _message_characters(message.content)
    return 0


_SESSION_CONFIGURATION_ERRORS: tuple[type[Exception], ...] = (
    ValidationError,
    AgentConfigurationError,
    UnsupportedCompletionProviderError,
    ProfileError,
    ToolNameCollisionError,
    SkillInlineContentMigrationError,
)
"""The Harness's own refusals of a Session configuration its caller sent."""


def _refuses_configuration(error: BaseException) -> bool:
    """Whether the error, or one it was raised from, refuses the caller's configuration."""
    seen: set[int] = set()
    current: BaseException | None = error
    while current is not None and id(current) not in seen:
        if isinstance(current, _SESSION_CONFIGURATION_ERRORS):
            return True
        seen.add(id(current))
        current = current.__cause__
    return False


async def observe_session_start[SessionT](
    sink: ObservabilitySink | None,
    open_session: Callable[[], Awaitable[SessionT]],
    *,
    time_unix_ms: Callable[[], int],
    started_at_unix_ms: int | None = None,
) -> SessionT:
    """Open a new Session and report the `session_start` call's outcome.

    A Host calls this only for a Session it creates, never for one it restores.
    The Harness's refusal of the configuration the caller sent, raised directly or as
    the cause of another error, is a client error; any other exception, including any
    other `ValueError`, is a Runtime failure. A Host that did work for the call before
    it knew the Session is new passes when the call started.
    """
    if started_at_unix_ms is None:
        started_at_unix_ms = time_unix_ms()
    try:
        session = await open_session()
    except asyncio.CancelledError:
        emit_session_start(sink, _CANCELLED, started_at_unix_ms, time_unix_ms=time_unix_ms)
        raise
    except Exception as error:
        classification = _CLIENT_ERROR if _refuses_configuration(error) else _RUNTIME_FAILURE
        emit_session_start(sink, classification, started_at_unix_ms, time_unix_ms=time_unix_ms)
        raise
    emit_session_start(sink, _SUCCESS, started_at_unix_ms, time_unix_ms=time_unix_ms)
    return session


def emit_session_start(
    sink: ObservabilitySink | None,
    classification: HarnessApiClassification,
    started_at_unix_ms: int,
    *,
    time_unix_ms: Callable[[], int],
) -> None:
    """Report one `session_start` call that ended now."""
    if sink is None:
        return
    outcome, cause = classification
    sink.emit(
        SessionCommandFinished(
            api="session_start",
            outcome=outcome,
            cause=cause,
            duration_seconds=_elapsed_seconds(started_at_unix_ms, time_unix_ms()),
        )
    )


def _elapsed_seconds(started_at_unix_ms: int, finished_at_unix_ms: int) -> float:
    return max(0, finished_at_unix_ms - started_at_unix_ms) / 1000


__all__ = [
    "AGENT_TOOL_ERROR_CODES",
    "CALL_REFUSAL_CODES",
    "COMMAND_REJECTION_CLASSIFICATION",
    "TOOL_CALL_ONLY_CODES",
    "TURN_FAILURE_CLASSIFICATION",
    "AgentOperationCompleted",
    "CallbackWaitFinished",
    "AgentOperationFailed",
    "AgentOperationFinished",
    "AgentOperationInterrupted",
    "AgentOperationOutcome",
    "AgentOperationStarted",
    "BuiltinFileMetricsObservation",
    "CompletionAttemptOutcome",
    "CompletionCallType",
    "CompletionObservationContext",
    "CompletionUsageObservation",
    "ContextCompactionFinished",
    "HarnessApi",
    "HarnessApiCause",
    "HarnessApiClassification",
    "HarnessApiOutcome",
    "HarnessCommandApi",
    "HarnessHost",
    "ModelAttemptFinished",
    "ModelAttemptStarted",
    "ModelOperationCancelled",
    "ModelOperationCompleted",
    "ModelOperationErrored",
    "ModelOperationFailed",
    "ModelOperationFinished",
    "ModelOperationOutcome",
    "ModelOperationStarted",
    "ObservabilityEvent",
    "ObservabilitySink",
    "ObservationContext",
    "ObservationContextFactory",
    "SessionCommandFinished",
    "ToolCategory",
    "ToolOperationCancelled",
    "ToolOperationCompleted",
    "ToolOperationFailed",
    "ToolOperationFinished",
    "ToolOperationNotRun",
    "HookOperationFinished",
    "ToolOperationOutcome",
    "ToolOperationStarted",
    "ToolRunCancelled",
    "TurnFinished",
    "TurnTimeSplit",
    "classify_command_result",
    "classify_turn_failure",
    "classify_turn_result",
    "completion_call_type",
    "emit_session_start",
    "fan_out",
    "is_refused",
    "observation_context_factory",
    "observe_session_start",
]
