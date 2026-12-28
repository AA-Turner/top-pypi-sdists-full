"""Serializable recovery state for one Harness Session Runtime.

`RuntimeSessionState` contains values needed to resume Core and pending work.
It never stores provider clients, sandboxes, Workflow handles, callables, public
Session projections, or public event cursors.
"""

import copy
from typing import Annotated, Literal, Self, assert_never
from uuid import UUID

from pydantic import (
    ConfigDict,
    Field,
    JsonValue,
    model_validator,
)

from ...core import protocol as core_protocol
from ...session_values import CancelledCause
from ..agents.models import (
    AgentMutationPhase,
    AgentResultDeliveryOutcome,
    ChildRecord,
    ChildTerminalFact,
    PendingChildInterrupt,
    PendingChildMessage,
    ProvisioningChild,
)
from ..capabilities.models import SessionMaterialization
from ..completion.models import CompletionFailure, CompletionRequestVariant
from ..completion.profile import (
    DEFAULT_CONTEXT_WINDOW,
    DEFAULT_IMAGE_TOKENS,
    SUMMARY_HEADROOM_CAP,
    threshold_bounds,
)
from ..completion.state import (
    CompletionCatalogueSnapshot,
    CompletionHistoryHead,
    CompletionHistoryRequest,
    ModelInputCache,
)
from ..genai import (
    GenAIAgentOperation,
    GenAICoreToolOperation,
    GenAISpanParent,
    ToolApprovalOutcome,
    ToolApprovalResolution,
)
from ..model import RuntimeModel
from ..processes import (
    DEFAULT_BACKGROUND_PROCESS_LIMIT,
    AbandonedProcessStart,
    ProcessRecord,
)
from .commands import ContextMessage, SessionCommandResult, TurnLineage
from .definition import SessionDefinition
from .events.state import CompletionEventState, EventProducerState, SessionEventBatch
from .hook_runs import HookRun
from .intake import PendingSessionCommand
from .programs import DEFAULT_PROGRAM_EXECUTION_POLICY


class PendingLLMAction(RuntimeModel):
    action: core_protocol.LLMCallActionVariant
    # None only where a saved state leaves the request out (the follow-up that drops the
    # conversation copies); the restore asks Core for it again before anything reads it (`request`).
    # Required, so a saved null tells this member apart from `PendingFailedLLMAction`.
    completion_request: CompletionRequestVariant | None
    # Omitted when unset so untraced state stays readable by workers that predate
    # GenAI tracing; a populated value is not (see ARCHITECTURE.md).
    genai_parent: GenAISpanParent | None = Field(
        default=None, exclude_if=lambda parent: parent is None
    )
    completion_history: CompletionHistoryRequest | None = Field(
        default=None, exclude_if=lambda plan: plan is None
    )

    @property
    def request(self) -> CompletionRequestVariant:
        """The provider request of this model call.

        Raises when the state was read from the continue-as-new payload and the restore did not
        rebuild it: a Runtime opened on that state always has.
        """

        if self.completion_request is None:
            raise RuntimeError(
                f"model call {self.action.action_id!r} has no completion request: the "
                "restored Session did not rebuild it from Core"
            )
        return self.completion_request


class PendingFailedLLMAction(RuntimeModel):
    """An expected request failure committed for ordinary completion settlement."""

    action: core_protocol.LLMCallActionVariant
    failure: CompletionFailure


class PendingHostAction(RuntimeModel):
    action: (
        core_protocol.ApprovalAction
        | core_protocol.RuntimeBuiltinToolCallAction
        | core_protocol.ProvidedToolCallAction
        | core_protocol.HookCallAction
        | core_protocol.FilesystemAction
    )
    capability_revision: Annotated[int, Field(ge=0)] = 0
    # Omitted when unset, as on PendingLLMAction.
    genai_parent: GenAISpanParent | None = Field(
        default=None, exclude_if=lambda parent: parent is None
    )
    genai_tool_span_id: str | None = Field(default=None, exclude_if=lambda span_id: span_id is None)
    # When the tool call was dispatched, so any process can time its cancelled run.
    # Set on every tool call Action, traced or not. The name is kept: it is saved state.
    genai_tool_started_at_unix_ms: int | None = Field(
        default=None, exclude_if=lambda started_at: started_at is None
    )
    # On a task or message to a child, the lineage of the child Turn it starts, so a retried
    # delivery sends the same value. Unset when the calling Turn's lineage is unknown.
    child_turn_lineage: TurnLineage | None = Field(
        default=None, exclude_if=lambda lineage: lineage is None
    )
    # How the approval Core asked before this tool call was resolved. Unset when the
    # call needed none, and omitted then so an older Harness can restore the state.
    tool_approval: ToolApprovalOutcome | None = Field(
        default=None, exclude_if=lambda approval: approval is None
    )
    # On a post-tool-call Hook, the revision its provided tool call ran under, so the Hook
    # reads the tool's hints as the call ran. Kept in memory only, so the saved state is
    # unchanged: a Hook restored from saved state, or carried by a continue-as-new, reads its
    # own revision's hints, as before this field.
    tool_call_revision: Annotated[int, Field(ge=0)] | None = Field(default=None, exclude=True)


type PendingAction = PendingLLMAction | PendingFailedLLMAction | PendingHostAction


class PendingActionAbandonment(RuntimeModel):
    """Durable cleanup request for an Action removed from committed Core state."""

    pending: PendingAction

    @property
    def action_id(self) -> str:
        return self.pending.action.action_id


class PendingCoreCommand(RuntimeModel):
    """Durable Runtime record for an Action result awaiting Core acceptance.

    Holds the Core command and the Runtime effects to commit with it.
    """

    action_id: str
    command: core_protocol.Event
    determinism: core_protocol.DeterminismContext
    completion_events: CompletionEventState | None = None
    annotations: dict[str, JsonValue] = Field(default_factory=dict)
    session_grant_key: str | None = Field(
        default=None,
        exclude_if=lambda grant_key: grant_key is None,
    )
    approval: ToolApprovalResolution | None = Field(
        default=None,
        exclude_if=lambda approval: approval is None,
    )
    refresh_capabilities_requested: bool = False
    hook_runs: list[HookRun] = Field(default_factory=list, exclude_if=lambda runs: not runs)
    # Why the command interrupts its Turn, when the Host names it: a spent completion budget.
    interruption_cause: CancelledCause | None = Field(
        default=None, exclude_if=lambda cause: cause is None
    )
    # The head the model call left; None keeps the Session's head.
    completion_history: CompletionHistoryHead | None = Field(
        default=None, exclude_if=lambda head: head is None
    )


class CompletedRuntimeTurn(RuntimeModel):
    type: Literal["completed"] = "completed"
    output: list[JsonValue] = Field(default_factory=list)
    stop_reason: core_protocol.TurnStopReason | None = Field(
        default=None,
        exclude_if=lambda stop_reason: stop_reason is None,
    )


class FailedRuntimeTurn(RuntimeModel):
    type: Literal["failed"] = "failed"
    error: core_protocol.ProtocolError


class InterruptedRuntimeTurn(RuntimeModel):
    type: Literal["interrupted"] = "interrupted"
    reason: str | None = None
    output: list[JsonValue] = Field(default_factory=list, exclude_if=lambda output: not output)
    parent_interruption_id: UUID | None = None
    # Why the Turn was interrupted, when not by a client: the Session's end (a cancel or a Session
    # limit) or a spent completion budget.
    cause: CancelledCause | None = Field(default=None, exclude_if=lambda cause: cause is None)


class PendingNotificationInput(RuntimeModel):
    """Input that waits for the Session's next Turn and reaches its model as a notification.

    A direct child's message or result, or another agent's message, that the admission
    answered `pending`, or the end of a background process while the Session is idle.
    """

    type: Literal["notification"] = "notification"
    notification: core_protocol.HarnessNotification


class PendingContextInput(RuntimeModel):
    """Context that waits for the Session's next Turn: a context-only steer of no running Turn."""

    type: Literal["context"] = "context"
    content: Annotated[list[core_protocol.ContentBlock], Field(min_length=1)]


type PendingInput = Annotated[
    PendingNotificationInput | PendingContextInput, Field(discriminator="type")
]


def pending_input_events(inputs: list[PendingInput]) -> list[core_protocol.Event]:
    """The Core commands that hand `inputs` to the Turn that starts in the same batch, in order."""

    events: list[core_protocol.Event] = []
    for pending in inputs:
        match pending:
            case PendingNotificationInput():
                events.append(core_protocol.NotificationEvent(notification=pending.notification))
            case PendingContextInput():
                events.append(core_protocol.ContextMessageEvent(content=pending.content))
            case _:
                assert_never(pending)
    return events


class ChildHold(RuntimeModel):
    """A child that this Session's hold has still to reach, and the stop that tells it."""

    session_id: UUID
    command_id: UUID


class IdleStartsState(RuntimeModel):
    """Whether a stop holds the Turns this Session would start on its own, and how many it
    started since its controller's last input.

    The Runtime starts a Turn on its own for a child's message or result, or a background
    process's end. Under the experimental `SubagentPolicy.hold_after_stop`, a stop by a
    controller (the client, or the parent agent) holds those starts until that controller's
    next input, and holds every child, which holds its own children in turn. Past the
    operator's `max_automatic_turns`, they wait until that input too.
    """

    # Whether the Runtime started the latest Turn on its own: a stop that names the Turn
    # before it raced that start, and holds the Turns after it.
    last_turn_automatic: bool = False
    held_by_interrupt: bool = False
    automatic_turns: Annotated[int, Field(ge=0, exclude_if=lambda count: not count)] = 0
    # Oldest first: the children this Session's hold has still to reach.
    children_to_hold: list[ChildHold] = Field(
        default_factory=list, exclude_if=lambda children: not children
    )


type RuntimeTurnOutcome = Annotated[
    CompletedRuntimeTurn | FailedRuntimeTurn | InterruptedRuntimeTurn,
    Field(discriminator="type"),
]


class FailedSourceProbeBackoff(RuntimeModel):
    """When a Turn start next lists the failed sources of one catalog revision again.

    Saved, so a reopened Session, such as the next run of a Workflow after a continue-as-new,
    skips the probes its earlier Runtime would have skipped. Another revision probes at once.
    """

    revision: Annotated[int, Field(ge=0)]
    # Probes in a row that found the sources still failed for the same reasons.
    failed_probes: Annotated[int, Field(ge=0)] = 0
    # Turn starts that skip their probe before one probes again.
    turn_starts_to_skip: Annotated[int, Field(ge=0)] = 0


def _fill_program_time_limits(config: object) -> object:
    """Give a configuration saved before program time limits existed the default limits."""

    if not isinstance(config, dict):
        return config
    settings = config.get("settings")
    if not isinstance(settings, dict):
        return config
    tools = settings.get("tools")
    if not isinstance(tools, dict):
        return config
    programmatic = tools.get("programmatic")
    if not isinstance(programmatic, dict) or "max_elapsed_ms" in programmatic:
        return config
    policy = DEFAULT_PROGRAM_EXECUTION_POLICY
    limits = {"max_elapsed_ms": policy.elapsed_budget_ms, "max_sleep_ms": policy.max_sleep_ms}
    return {
        **config,
        "settings": {**settings, "tools": {**tools, "programmatic": {**limits, **programmatic}}},
    }


def _fill_conversation_forking(config: object) -> object:
    """Turn on conversation forking for agent tools saved before it was a setting.

    The Runtime always enables forking with agent tools, so a restored configuration
    must say so to match. A spawn without ``context`` still starts a fresh child.
    """

    if not isinstance(config, dict):
        return config
    settings = config.get("settings")
    if not isinstance(settings, dict):
        return config
    tools = settings.get("tools")
    if not isinstance(tools, dict):
        return config
    subagents = tools.get("subagents")
    if (
        not isinstance(subagents, dict)
        or subagents.get("mode") != "enabled"
        or "conversation_forking" in subagents
    ):
        return config
    subagents = {**subagents, "conversation_forking": True}
    return {**config, "settings": {**settings, "tools": {**tools, "subagents": subagents}}}


# Settings saved before model facts existed held the threshold in the compaction
# policy and the image cost in a context field. They read back with stand-in
# facts that keep the old threshold; opening the Session replaces them, and the
# compaction policy, with what the requested completion config compiles to.
_CONTEXT_FIELDS_BEFORE_MODEL_FACTS = ("image_token_cost",)


def _fill_model_facts(config: object) -> object:
    """Give a configuration saved before model facts existed stand-in facts."""

    if not isinstance(config, dict):
        return config
    settings = config.get("settings")
    if not isinstance(settings, dict):
        return config
    context = settings.get("context")
    if not isinstance(context, dict) or "model_facts" in context:
        return config
    compaction = context.get("compaction")
    old_threshold = compaction.get("token_threshold") if isinstance(compaction, dict) else None
    default_bounds = threshold_bounds(DEFAULT_CONTEXT_WINDOW)
    threshold = (
        old_threshold
        if isinstance(old_threshold, int) and old_threshold > 0
        else default_bounds.default
    )
    window = (
        DEFAULT_CONTEXT_WINDOW
        if threshold <= default_bounds.maximum
        else threshold + SUMMARY_HEADROOM_CAP
    )
    filled = {
        name: value
        for name, value in context.items()
        if name not in _CONTEXT_FIELDS_BEFORE_MODEL_FACTS
    }
    if isinstance(compaction, dict):
        filled["compaction"] = {
            name: value for name, value in compaction.items() if name != "token_threshold"
        }
    filled["model_facts"] = {
        "context_window": window,
        "compaction_threshold": threshold,
        "compaction_threshold_max": threshold_bounds(window).maximum,
        "input_modalities": ["text", "image"],
        "image_cost": {"kind": "fixed", "tokens": DEFAULT_IMAGE_TOKENS},
    }
    return {**config, "settings": {**settings, "context": filled}}


_THRESHOLD_KEYS = ("autoCompactThreshold", "auto_compact_threshold")


def _drop_unset_threshold(config: object) -> object:
    """Drop the threshold 0 that meant "unset" before a threshold had to be positive."""

    if not isinstance(config, dict):
        return config
    filled = {
        name: value
        for name, value in config.items()
        if not (name in _THRESHOLD_KEYS and isinstance(value, int) and value <= 0)
    }
    subagents = filled.get("subagents")
    if isinstance(subagents, dict):
        filled["subagents"] = {
            name: _drop_unset_threshold(subagent) for name, subagent in subagents.items()
        }
    return filled


def _fill_agent_definition(definition: object) -> object:
    if not isinstance(definition, dict) or "agent_config" not in definition:
        return definition
    return {**definition, "agent_config": _drop_unset_threshold(definition["agent_config"])}


def _drop_unattributed_task_prompt(config: object) -> object:
    """Remove the saved wording for tasks that name no agent; Core no longer accepts such tasks."""

    if not isinstance(config, dict):
        return config
    settings = config.get("settings")
    if not isinstance(settings, dict):
        return config
    prompts = settings.get("prompts")
    if not isinstance(prompts, dict):
        return config
    agent_messages = prompts.get("agent_messages")
    if not isinstance(agent_messages, dict) or "task" not in agent_messages:
        return config
    agent_messages = {key: value for key, value in agent_messages.items() if key != "task"}
    prompts = {**prompts, "agent_messages": agent_messages}
    return {**config, "settings": {**settings, "prompts": prompts}}


def _name_retained_message_commands(outbox: object, receipts: object) -> object:
    """Name the command of each user message in a batch an earlier release retained.

    Earlier releases kept no command for a message's entry: their host published the message's
    own row under the command's id, so a retained batch that a later release publishes must use
    that id too, or the message shows twice. The accepted command's receipt names the entry.
    """

    if not isinstance(outbox, list) or not isinstance(receipts, dict):
        return outbox
    # The host's command answers are kept under `buffered:` and the id the host gave the command.
    commands = {
        result["message_entry_id"]: key.removeprefix("buffered:")
        for key, result in receipts.items()
        if key.startswith("buffered:")
        and isinstance(result, dict)
        and result.get("type") == "accepted"
        and isinstance(result.get("message_entry_id"), str)
    }
    named: list[object] = []
    for batch in outbox:
        events = batch.get("events") if isinstance(batch, dict) else None
        if (
            not isinstance(batch, dict)
            or "message_commands" in batch
            or not isinstance(events, list)
        ):
            named.append(batch)
            continue
        found = {
            entry["id"]: commands[entry["id"]]
            for event in events
            if isinstance(event, dict)
            and event.get("type") in {"history_entry_added", "history_entry_completed"}
            and isinstance(entry := event.get("entry"), dict)
            and entry.get("role") == "user"
            and entry.get("id") in commands
        }
        named.append({**batch, "message_commands": found} if found else batch)
    return named


def _name_saved_task_recipients(pending: object) -> object:
    """Give buffered agent input saved by earlier releases the task context it now requires.

    Earlier releases saved an ``unattributed`` task context on every agent input, or none at
    all, and admitted such a task as a task to its recipient's current path. Other input now
    carries no task context.
    """

    if not isinstance(pending, list):
        return pending
    return [_name_saved_task_recipient(entry) for entry in pending]


def _name_saved_task_recipient(entry: object) -> object:
    if not isinstance(entry, dict) or not isinstance(command := entry.get("command"), dict):
        return entry
    if command.get("type") != "agent_message" or not isinstance(
        message := command.get("message"), dict
    ):
        return entry
    unattributed = {"type": "unattributed"}
    if command.get("task_context", unattributed) != unattributed:
        return entry
    command = {key: value for key, value in command.items() if key != "task_context"}
    recipient = message.get("recipient")
    if message.get("kind") == "task" and isinstance(recipient, dict):
        command["task_context"] = {
            "type": "current",
            "recipient_agent_path": recipient.get("agent_path"),
        }
    return {**entry, "command": command}


class RuntimeSessionState(RuntimeModel):
    """Complete serializable aggregate promoted only after a successful commit."""

    model_config = ConfigDict(extra="allow")

    state_version: Literal[12] = 12
    session_id: str
    root_session_id: str
    parent_session_id: str | None = None
    # Commit copies share the capability catalogue (see `copy_for_commit`): replace
    # it, never change it in place.
    base_config: core_protocol.HarnessConfig
    config: core_protocol.HarnessConfig
    core_checkpoint: str
    # Immutable for the life of a Session; a new Session may carry new inputs,
    # but a Session's inputs are never rewritten after open.
    session_inputs: dict[str, JsonValue] = Field(default_factory=dict)
    session_grants: list[str] = Field(default_factory=list, exclude_if=lambda grants: not grants)
    # SessionTransaction saves effective refusals by Turn ID with the staged sign-in result.
    # On restore it keeps only the active Turn's entries. The Turn-end commit removes them.
    sign_in_refusals: dict[str, list[str]] = Field(
        default_factory=dict, exclude_if=lambda refusals: not refusals
    )
    pending_actions: list[PendingAction] = Field(default_factory=list)
    pending_command: PendingCoreCommand | None = None
    command_receipts: dict[str, SessionCommandResult] = Field(default_factory=dict)
    command_receipt_order: list[str] = Field(default_factory=list)
    pending_source_receipt_keys: list[str] = Field(default_factory=list)
    model_input_cache: ModelInputCache = Field(default_factory=ModelInputCache)
    completion_history: CompletionHistoryHead | None = Field(
        default=None, exclude_if=lambda head: head is None
    )
    event_producer: EventProducerState
    event_outbox: list[SessionEventBatch] = Field(default_factory=list)
    terminal_turns: dict[str, RuntimeTurnOutcome] = Field(default_factory=dict)
    genai_agent_operations: dict[str, GenAIAgentOperation] = Field(
        default_factory=dict, exclude_if=lambda operations: not operations
    )
    # When each admitted, unended Turn was admitted, by its commit's determinism clock.
    turn_started_at_unix_ms: dict[str, int] = Field(
        default_factory=dict, exclude_if=lambda started: not started
    )
    # Each admitted, unended Turn's lineage among the Session Tree's Turns, for telemetry. None
    # when a parent's task or message started it without one: a hop predates it.
    turn_lineages: dict[str, TurnLineage | None] = Field(
        default_factory=dict, exclude_if=lambda lineages: not lineages
    )
    # Keyed by `{turn_id}:{call_id}`; holds Core-executed tool calls until they end.
    genai_core_tool_operations: dict[str, GenAICoreToolOperation] = Field(
        default_factory=dict, exclude_if=lambda operations: not operations
    )
    # When the executor started a traced pre-tool Hook, keyed by its Action id while
    # `pending_command` holds its result, or by `{turn_id}:{call_id}` while Core writes a
    # large skipped or failed result to a file before committing it: a call the Hook settles
    # without running starts its span there. At the top level, so a Runtime that predates it
    # still restores the state.
    genai_staged_hook_starts: dict[str, int] = Field(
        default_factory=dict, exclude_if=lambda starts: not starts
    )
    latest_terminal_turn_id: str | None = None
    pending_result_turns: list[str] = Field(default_factory=list)
    result_delivery_outcomes: dict[str, AgentResultDeliveryOutcome] = Field(default_factory=dict)
    result_delivery_order: list[str] = Field(default_factory=list)
    turns_to_drive: list[str] = Field(default_factory=list)
    pending_session_commands: list[PendingSessionCommand] = Field(default_factory=list)
    active_capability_revision: Annotated[int, Field(ge=0)] = 0
    next_capability_revision: Annotated[int, Field(ge=1)] = 1
    capability_materializations: dict[int, SessionMaterialization] = Field(default_factory=dict)
    # Set once a revision had a stdio MCP source, and never unset: its servers may still run
    # after a refresh removed it, so the Session's end disposes of them.
    had_stdio_mcp_source: bool = Field(default=False, exclude_if=lambda had: not had)
    abandonment_outbox: list[PendingActionAbandonment] = Field(default_factory=list)
    pending_capability_context_messages: dict[str, ContextMessage] = Field(default_factory=dict)
    # Oldest first: input that waits for the next Turn, which takes all of it in the batch that
    # starts it. Core gets none of it before. Omitted when empty, so a Session without such
    # input keeps the shape earlier releases read.
    pending_inputs: list[PendingInput] = Field(
        default_factory=list, exclude_if=lambda inputs: not inputs
    )
    # Committed with the Turn start or the stop that changes it. Omitted while it holds nothing
    # and the Runtime started no Turn on its own, so a Session without such Turns keeps the
    # shape earlier releases read.
    idle_starts: IdleStartsState = Field(
        default_factory=IdleStartsState, exclude_if=lambda starts: starts == IdleStartsState()
    )
    process_limit: Annotated[int, Field(ge=1)] = DEFAULT_BACKGROUND_PROCESS_LIMIT
    process_records: dict[str, ProcessRecord] = Field(default_factory=dict)
    # Oldest first: finished processes whose terminal notification Core delivered.
    # Holds at most DELIVERED_PROCESS_RECORD_LIMIT IDs; the transaction removes
    # the oldest ID and its process record beyond that.
    delivered_process_ids: list[str] = Field(default_factory=list)
    abandoned_process_starts: dict[str, AbandonedProcessStart] = Field(default_factory=dict)
    process_change_cursor: Annotated[int, Field(ge=0)] = 0
    children: dict[str, ChildRecord] = Field(default_factory=dict)
    pending_child_messages: dict[str, PendingChildMessage] = Field(default_factory=dict)
    pending_child_interrupts: dict[str, PendingChildInterrupt] = Field(default_factory=dict)
    pending_agent_mutations: dict[str, AgentMutationPhase] = Field(default_factory=dict)
    received_child_results: dict[str, ChildTerminalFact] = Field(default_factory=dict)
    received_child_result_order: list[str] = Field(default_factory=list)
    agent_definitions: dict[int, SessionDefinition] = Field(default_factory=dict)
    # What the provider's catalogue said about the model; a restore reuses it, except
    # the image limit, which it asks the catalogue for again.
    completion_catalogue: CompletionCatalogueSnapshot | None = Field(
        default=None, exclude_if=lambda snapshot: snapshot is None
    )
    # The stream idle limit resolved when the Session started; a restore keeps it. None
    # in a state saved before it was recorded.
    stream_idle_timeout_seconds: float | None = Field(
        default=None, exclude_if=lambda seconds: seconds is None
    )
    # Keys of the Session warnings already added to public history, so a refresh
    # does not add the same warning again.
    shown_notices: list[str] = Field(default_factory=list, exclude_if=lambda keys: not keys)
    # Set once a Turn start found a failed source; None in a state saved before it was kept.
    failed_source_probe_backoff: FailedSourceProbeBackoff | None = Field(
        default=None, exclude_if=lambda backoff: backoff is None
    )

    @model_validator(mode="before")
    @classmethod
    def fill_fields_missing_from_earlier_states(cls, data: object) -> object:
        """Derive fields that states saved by earlier releases do not carry."""

        if not isinstance(data, dict):
            return data
        filled = dict(data)
        for name in ("base_config", "config"):
            if name in filled:
                filled[name] = _drop_unattributed_task_prompt(
                    _fill_model_facts(
                        _fill_conversation_forking(_fill_program_time_limits(filled[name]))
                    )
                )
        if "pending_session_commands" in filled:
            filled["pending_session_commands"] = _name_saved_task_recipients(
                filled["pending_session_commands"]
            )
        definitions = filled.get("agent_definitions")
        if isinstance(definitions, dict):
            filled["agent_definitions"] = {
                revision: _fill_agent_definition(definition)
                for revision, definition in definitions.items()
            }
        receipts = filled.get("command_receipts")
        if "event_outbox" in filled:
            filled["event_outbox"] = _name_retained_message_commands(
                filled["event_outbox"], receipts
            )
        if "command_receipt_order" not in filled and isinstance(receipts, dict):
            # Receipts were kept in insertion order before the order was stored.
            filled["command_receipt_order"] = list(receipts)
        if "root_session_id" not in filled and "session_id" in filled:
            # Every Session saved before child Sessions existed is its own root.
            filled["root_session_id"] = filled["session_id"]
        terminal_turns = filled.get("terminal_turns")
        if "latest_terminal_turn_id" not in filled and isinstance(terminal_turns, dict):
            # Earlier releases retained only the latest terminal Turn.
            filled["latest_terminal_turn_id"] = next(reversed(terminal_turns), None)
        return filled

    @model_validator(mode="after")
    def validate_command_receipts(self) -> Self:
        if (
            len(self.command_receipt_order) != len(self.command_receipts)
            or set(self.command_receipt_order) != self.command_receipts.keys()
        ):
            raise ValueError("command receipt order must contain every retained identity once")
        pending = self.pending_source_receipt_keys
        if len(set(pending)) != len(pending):
            raise ValueError("pending source receipt identities must be unique")
        if any(key not in self.command_receipts for key in pending):
            raise ValueError("pending source acknowledgement has no command receipt")
        return self

    def has_work_to_resume(self) -> bool:
        """Whether a restore would carry work on: a pending Action, command, input, delivery,
        outbox, child, child operation or process."""
        from ..agents.child_operations.state import has_pending_child_operations

        return bool(
            self.pending_actions
            or self.pending_command is not None
            or self.pending_source_receipt_keys
            or self.event_outbox
            or self.pending_result_turns
            or self.turns_to_drive
            or self.pending_session_commands
            or self.abandonment_outbox
            or self.pending_capability_context_messages
            or self.pending_inputs
            or self.children
            or self.process_records
            or self.abandoned_process_starts
            or has_pending_child_operations(self)
        )

    def without_model_input(self) -> Self:
        """This state for a checkpoint that another process or Workflow run restores.

        A restored Core opens with a full model-input replacement, so the last model input is
        never read back, and carrying it would repeat the whole transcript.
        """
        return self.model_copy(update={"model_input_cache": ModelInputCache()})

    def copy_for_commit(self) -> Self:
        """Deep-copy the state, sharing the capability catalogue and transcript it holds.

        A commit replaces the configurations, materializations, Agent definitions,
        completion catalogue, model input messages, model tool definitions, pending
        Actions, pending Session commands, command receipts, event outbox batches,
        abandoned Actions and spawn requests of provisioning children whole and never
        changes them in place, so the copy shares them. Its maps and lists are new, so a
        commit may add or remove an entry. A deep copy of a large catalogue takes tens of
        milliseconds, and a Session commits several times per tool result: a deep copy of
        the model input messages would grow with every step, one of a full command intake
        would make answering it quadratic, and one of a forked child's conversation would
        repeat for every commit until the child starts.
        """

        shared = [
            *self._shared_with_snapshots(),
            *(
                child.request
                for child in self.children.values()
                if isinstance(child, ProvisioningChild)
            ),
        ]
        memo: dict[int, object] = {id(value): value for value in shared}
        # Every entry of these is shared or immutable: a shallow copy is their deep copy, without
        # visiting each entry.
        for entries in (
            self.pending_session_commands,
            self.event_outbox,
            self.abandonment_outbox,
            self.command_receipt_order,
        ):
            memo[id(entries)] = list(entries)
        memo[id(self.command_receipts)] = dict(self.command_receipts)
        return copy.deepcopy(self, memo)

    def copy_for_snapshot(self) -> Self:
        """Copy the state for a reader outside the transaction, in one pass.

        As `copy_for_commit`, but the pending Session commands, command receipts, outbox
        batches, abandoned Actions and provisioning children are its own: a reader may
        change them, and they would otherwise change committed state.
        """

        return copy.deepcopy(self, {id(value): value for value in self._shared_with_snapshots()})

    def _shared_with_snapshots(self) -> list[object]:
        return [
            self.base_config,
            self.config,
            self.completion_catalogue,
            *self.capability_materializations.values(),
            *self.agent_definitions.values(),
            *self.model_input_cache.messages,
            *self.model_input_cache.tools,
            *self.pending_actions,
        ]

    @model_validator(mode="after")
    def validate_agent_results(self) -> Self:
        pending = self.pending_result_turns
        if len(pending) != len(set(pending)):
            raise ValueError("pending result Turn identities must be unique")
        if any(identity not in self.terminal_turns for identity in pending):
            raise ValueError("pending result has no canonical Turn outcome")
        if any(identity in self.result_delivery_outcomes for identity in pending):
            raise ValueError("result cannot be both pending and settled")
        if self.terminal_turns and self.latest_terminal_turn_id not in self.terminal_turns:
            raise ValueError("latest terminal Turn has no canonical outcome")
        if not self.terminal_turns and self.latest_terminal_turn_id is not None:
            raise ValueError("latest terminal Turn requires an outcome")
        if (
            len(self.result_delivery_order) != len(self.result_delivery_outcomes)
            or set(self.result_delivery_order) != self.result_delivery_outcomes.keys()
        ):
            raise ValueError("result delivery order must contain every settled identity once")
        if (
            len(self.received_child_result_order) != len(self.received_child_results)
            or set(self.received_child_result_order) != self.received_child_results.keys()
        ):
            raise ValueError("child result order must contain every retained identity once")
        for action_id, message in self.pending_child_messages.items():
            if action_id != message.action_id:
                raise ValueError("pending child message key does not match its Action ID")
        for action_id, interruption in self.pending_child_interrupts.items():
            if action_id != interruption.action_id:
                raise ValueError("pending child interruption key does not match its Action ID")
        owned_actions = {
            pending.action.action_id
            for pending in [
                *self.pending_actions,
                *(entry.pending for entry in self.abandonment_outbox),
            ]
        }
        if self.pending_agent_mutations.keys() - owned_actions:
            raise ValueError("pending agent mutation has no Action or abandonment owner")
        for identity, fact in self.received_child_results.items():
            if identity != f"{fact.session_id}:{fact.turn_id}":
                raise ValueError("child result key does not match its exact Session and Turn")
        return self

    @model_validator(mode="after")
    def validate_capability_revisions(self) -> Self:
        for revision, materialization in self.capability_materializations.items():
            if materialization.revision != revision:
                raise ValueError("capability materialization key does not match its revision")
        if self.capability_materializations and (
            self.active_capability_revision not in self.capability_materializations
        ):
            raise ValueError("active capability revision has no retained materialization")
        for pending in [
            *self.pending_actions,
            *(entry.pending for entry in self.abandonment_outbox),
        ]:
            revision = _referenced_capability_revision(pending)
            if revision is None:
                continue
            if revision not in self.capability_materializations:
                raise ValueError(
                    "pending capability Action references an unretained materialization"
                )
        return self

    @model_validator(mode="after")
    def validate_process_state(self) -> Self:
        for process_id, record in self.process_records.items():
            if record.process_id != process_id:
                raise ValueError("process record key does not match its process ID")
        if len(set(self.delivered_process_ids)) != len(self.delivered_process_ids):
            raise ValueError("delivered process IDs must be unique")
        for process_id in self.delivered_process_ids:
            record = self.process_records.get(process_id)
            if record is None or not record.notification_submitted:
                raise ValueError("delivered process ID has no submitted process record")
        for action_id, marker in self.abandoned_process_starts.items():
            if marker.action_id != action_id:
                raise ValueError("abandoned process start key does not match its Action ID")
        return self


# Built-ins run by a handler of the capability revision the call was made at.
_CAPABILITY_BOUND_BUILTINS = frozenset(
    {
        core_protocol.SKILL_READ_TOOL_NAME,
        "builtin.auth.request_sign_in",
        "builtin.auth.list_unauthenticated_sources",
    }
)


def _referenced_capability_revision(pending: PendingAction) -> int | None:
    if not isinstance(pending, PendingHostAction):
        return None
    if (
        pending.action.type == "runtime_builtin_tool_call"
        and pending.action.call.name not in _CAPABILITY_BOUND_BUILTINS
    ):
        return None
    return pending.capability_revision


__all__ = [
    "ChildHold",
    "CompletedRuntimeTurn",
    "FailedRuntimeTurn",
    "FailedSourceProbeBackoff",
    "IdleStartsState",
    "InterruptedRuntimeTurn",
    "PendingAction",
    "PendingActionAbandonment",
    "PendingCoreCommand",
    "PendingContextInput",
    "PendingHostAction",
    "PendingFailedLLMAction",
    "PendingInput",
    "PendingNotificationInput",
    "PendingLLMAction",
    "RuntimeSessionState",
    "RuntimeTurnOutcome",
    "pending_input_events",
]
