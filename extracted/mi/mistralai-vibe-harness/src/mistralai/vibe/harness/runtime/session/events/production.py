"""Project committed Core transitions into the public Session event stream.

`project_transition()` handles one committed transition in two steps. It first
turns Core observations into public events in their recorded order. It then
opens public history entries for external Actions that the transition created.
Each open entry keeps its Action ID, so a later Core observation can complete
the same assistant, compaction, or tool-result entry.

The function appends the resulting retained event batch to the Runtime's
`event_outbox`. The journal saves that outbox with the Core checkpoint before a
publisher can deliver the batch. Streaming model deltas use separate patch
batches: clients can display them immediately, but the Runtime does not retain
them for recovery.
"""

from collections.abc import Mapping, Sequence, Set
from dataclasses import dataclass

from pydantic import JsonValue

from ....agent_messages import AgentResultInput
from ....app_server.session import (
    AgentContextMessageHistoryEntry,
    AgentResultContextMessageHistoryEntry,
    CancelledTermination,
    CapabilityContextMessageHistoryEntry,
    CheckpointHistoryEntry,
    CompletedTermination,
    FailedTermination,
    HistoryEntry,
    HistoryEntryAddedEvent,
    HistoryEntryCompletedEvent,
    HistoryRewoundEvent,
    HookRunDetails,
    InputContextMessageHistoryEntry,
    MessageHistoryEntry,
    NoticeHistoryEntry,
    NoticeLevel,
    ProtocolError,
    Session,
    SessionEvent,
    SessionStatus,
    SessionTokenUsage,
    SessionTurnUsage,
    SessionUpdatedEvent,
    SessionUsageUpdatedEvent,
    ToolCallHistoryEntry,
    ToolKind,
    ToolResultHistoryEntry,
    TurnStartedEvent,
    TurnState,
    TurnTerminatedEvent,
)

# From its defining module: the package re-export is lazy and types as Any, which defeats
# isinstance narrowing.
from ....app_server.session.models import MessageHistoryEntry as SessionMessageHistoryEntry
from ....app_server.session.models import Outcome
from ....app_server.session.models import content as session_content
from ....app_server.session.models.content import TextContentBlock
from ....core import protocol as core_protocol
from ....core._native import HarnessSession, hard_limited_tool_result
from ....core.protocol import (
    AgentCompletionCandidateDiscardedObservation,
    AgentLLMCallAction,
    AssistantMessageCommittedObservation,
    AutomaticCompactionLLMCallAction,
    AutomaticContextCompactedObservation,
    AutomaticContextCompactionFailedObservation,
    InvalidJsonToolArguments,
    JsonObject,
    LLMCallAction,
    LLMCallActionVariant,
    ManualCompactionLLMCallAction,
    ManualContextCompactedObservation,
    ManualContextCompactionFailedObservation,
    ModelToolCallPart,
    NotificationReceivedObservation,
    PostAgentTurnHookAction,
    PostLlmCallHookAction,
    PreAgentTurnHookAction,
    ProvidedToolCallAction,
    RuntimeBuiltinToolCallAction,
    SessionTransition,
    ToolDiscoveryFinishedObservation,
    ToolExecutionFinishedObservation,
    ToolExecutionStartedObservation,
    ToolFailureResult,
    ToolResultCommittedObservation,
    ToolSuccessResult,
    TurnCompletedObservation,
    TurnFailedObservation,
    TurnInputSettledObservation,
    TurnInterruptedObservation,
    TurnStartedObservation,
    TurnSteeringReceivedObservation,
    WarningObservation,
)
from ....session_values import CancelledCause, Termination
from ...capabilities.annotations import (
    complete_tool_result_annotations,
    merge_tool_execution_annotations,
)
from ...capabilities.app_tool_calls import tool_call_response
from ...capabilities.callbacks import tool_kind_from_revisions, tool_kinds_from_revisions
from ...content import is_runtime_meta_key, to_session_content
from ...logging import get_logger
from ..commands import ContextMessage
from ..continuation import SHOWN_NOTICES_ANNOTATION
from ..hook_runs import HookRun, HookRunOutcome
from ..preview import first_prompt_preview
from ..state import (
    CompletedRuntimeTurn,
    FailedRuntimeTurn,
    InterruptedRuntimeTurn,
    PendingAction,
    PendingHostAction,
    PendingLLMAction,
    RuntimeSessionState,
    RuntimeTurnOutcome,
)
from .completion import (
    MAX_COMPLETION_HISTORY_ENTRIES,
    build_abandoned_completion_entries,
    build_authoritative_completion_entries,
    build_discarded_completion_entries,
    build_dropped_tool_call_entries,
)
from .state import (
    BetweenTurnsOpenCompactionEntry,
    CompletionEventState,
    CompletionMessageEntry,
    CompletionToolCallEntry,
    HeldInputEntry,
    InTurnOpenCompactionEntry,
    OpenAssistantEntry,
    OpenToolCallEntry,
    OpenToolResultEntry,
    ProducerTurnState,
    PublicAgentMessage,
    PublicContextInput,
    PublicInputMessage,
    PublicNotificationInput,
    PublicToolName,
    PublicUserMessage,
    SessionEventBatch,
)

# Core no longer filters private wrapper calls from committed completions, so the Runtime
# keeps them out of public history.
_PRIVATE_WRAPPER_TOOL_NAME = "run_typescript"
_HOOK_RUN_VERBS: Mapping[HookRunOutcome, str] = {
    "continue": "continued",
    "skip": "skipped",
    "accept": "accepted",
    "retry": "asked for a retry",
    "reject": "rejected",
    "failed": "failed",
}

logger = get_logger(__name__)


def project_transition(
    state: RuntimeSessionState,
    transition: SessionTransition,
    emitted_at: int,
    *,
    action_annotations: dict[str, JsonValue] | None = None,
    hook_runs: Sequence[HookRun] = (),
    public_user_message: PublicInputMessage | None = None,
    settled_call_revisions: Mapping[str, int],
    live_completions: Mapping[str, CompletionEventState] | None = None,
    previous_actions: Sequence[PendingAction],
    held_notification_ids: Set[str] = frozenset(),
    inspection: core_protocol.SessionInspection,
    core: HarnessSession,
) -> None:
    """Update producer state and append one ordered durable event batch.

    `previous_actions` are the Actions pending before this transition.

    `held_notification_ids` are the notifications the Runtime held for this Turn's start:
    public history showed each one when it arrived (see `project_held_input`), so Core
    receiving it now adds nothing.

    `core` is the Core Session that made the transition: it names the tools of a model
    call that opens and of a call Core refused, from the configuration it holds.

    `inspection` is Core's state after the transition. When its usage or context size differs
    from the values last published, the batch carries a `session_usage_updated` right after
    the entry of the reply or compaction that changed it, or last when no entry did. When a
    reply or automatic compaction of the batch changed the usage of the active Turn, that
    event also carries the Turn's id and new usage. When that Turn ends in the same batch, the
    event still comes first, and its `turn_terminated` carries the same final usage.

    `settled_call_revisions` maps each tool call id that a consumed or cancelled Action held
    to the capability revision that Action was created under, so a call Core settles without
    dispatching keeps the owner it was reviewed with. Calls missing from it use the active
    revision.

    `hook_runs` are the Hooks the consumed Hook Action ran: their entries open the batch, so they
    come before what the Hooks' result led to, and need no post of their own.

    `live_completions` holds the live state of the model calls the Host streams, by Action id,
    so the entries of a call that ends with no result, as an interrupted one does, close as
    shown. A Host that streams in another process passes none.
    """

    for action_id, annotations in (action_annotations or {}).items():
        opened = state.event_producer.open_entries.get(action_id)
        if isinstance(opened, OpenToolResultEntry) and isinstance(annotations, dict):
            opened.annotations = merge_tool_execution_annotations(opened.annotations, annotations)
    events: list[SessionEvent] = _build_unpublished_hook_turn_started_events(
        state, previous_actions, emitted_at
    )
    if public_user_message is not None and public_user_message.turn_id is not None:
        state.event_producer.pending_public_user_messages[public_user_message.turn_id] = (
            public_user_message.model_copy(deep=True)
        )
    # The Hooks' entries follow the start of a Turn an earlier release saved unpublished, whose
    # Hook they ran in.
    events.extend(
        build_hook_run_checkpoint_event(state, run, emitted_at=emitted_at) for run in hook_runs
    )
    model_calls: dict[str, ModelToolCallPart] = {}
    # The model-call Action that produced each call: a provider may reuse a call id
    # in a later model message of the same turn.
    model_call_message_actions: dict[str, str] = {}
    committed_call_ids: set[str] = set()
    # Where a usage change goes: after the last committed reply or compaction of the batch,
    # or later, after an event of the batch that records a tool call entry of that reply.
    usage_position: int | None = None
    usage_reply_entry_ids: set[str] = set()
    usage_reply_call_ids: set[str] = set()
    # The id and usage of a Turn that changed its usage, then ended, in this batch: taken
    # before the termination clears the active Turn.
    ended_turn_usage: tuple[str, SessionTokenUsage] | None = None
    # Calls Core runs itself. Core starts every call of a batch, with this flag,
    # before it finishes any of them.
    core_run_call_ids: set[str] = set()
    for observation in transition.observations:
        if isinstance(observation, TurnStartedObservation):
            events.extend(
                _build_turn_started_events(
                    state,
                    observation,
                    emitted_at,
                    public_user_message=public_user_message,
                    input_held=_input_held(state, observation.turn_id),
                )
            )
        elif isinstance(observation, TurnInputSettledObservation):
            events.extend(_complete_held_input_entries(state, observation, emitted_at))
        elif isinstance(observation, NotificationReceivedObservation):
            if observation.notification.id in held_notification_ids:
                continue
            if _starts_turn_with(state, public_user_message, observation.notification):
                # The Turn this notification starts records it first, when it starts.
                continue
            if isinstance(public_user_message, PublicAgentMessage):
                events.extend(
                    _build_agent_notification_events(state, public_user_message, emitted_at)
                )
            else:
                events.append(_build_notification_event(state, observation, emitted_at))
        elif isinstance(observation, TurnSteeringReceivedObservation):
            events.extend(
                _build_steering_received_events(
                    state,
                    observation,
                    emitted_at,
                    public_user_message=public_user_message,
                )
            )
        elif isinstance(observation, AgentCompletionCandidateDiscardedObservation):
            events.extend(
                _complete_discarded_completion_entries(
                    state, observation, emitted_at, live_completions or {}
                )
            )
        elif isinstance(observation, AssistantMessageCommittedObservation):
            completed, cancelled_results, usage_reply_entry_ids = _complete_assistant_entries(
                state, observation, emitted_at
            )
            events.extend(completed)
            usage_position = len(events)
            usage_reply_call_ids = {
                part.id
                for part in observation.candidate.message.content
                if isinstance(part, ModelToolCallPart)
            }
            events.extend(cancelled_results)
            for part in observation.candidate.message.content:
                if isinstance(part, ModelToolCallPart) and part.name != _PRIVATE_WRAPPER_TOOL_NAME:
                    model_calls[part.id] = part
                    model_call_message_actions[part.id] = observation.action_id
        elif isinstance(
            observation,
            AutomaticContextCompactedObservation | ManualContextCompactedObservation,
        ):
            usage = observation.usage
            event = _close_compaction_entry(
                state,
                observation.compaction_id,
                emitted_at,
                message=observation.summary,
                details={
                    "outcome": "compacted",
                    **(
                        usage.model_dump(mode="json", exclude_none=True)
                        if usage is not None
                        else {}
                    ),
                },
            )
            if event is not None:
                events.append(event)
            usage_position = len(events)
            usage_reply_entry_ids = set()
            usage_reply_call_ids = set()
        elif isinstance(
            observation,
            AutomaticContextCompactionFailedObservation | ManualContextCompactionFailedObservation,
        ):
            public_error = _build_public_error(observation.error)
            event = _close_compaction_entry(
                state,
                observation.compaction_id,
                emitted_at,
                message=public_error.message,
                details={
                    "outcome": "failed",
                    **public_error.model_dump(mode="json", exclude_none=True),
                },
            )
            if event is not None:
                events.append(event)
        elif isinstance(observation, ToolResultCommittedObservation):
            committed_call_ids.add(observation.call_id)
            if observation.call_id in model_calls:
                events.extend(
                    _open_tool_entries_before(state, model_calls, observation.call_id, emitted_at)
                )
            events.extend(
                _project_tool_result_entry(state, observation, emitted_at, settled_call_revisions)
            )
        elif isinstance(observation, ToolExecutionStartedObservation):
            if observation.executed_by_core:
                core_run_call_ids.add(observation.call_id)
        elif isinstance(observation, ToolExecutionFinishedObservation):
            call = model_calls.get(observation.call_id)
            if (
                call is not None
                and observation.call_id not in committed_call_ids
                and observation.call_id not in core_run_call_ids
            ):
                events.extend(
                    _open_tool_entries_before(state, model_calls, observation.call_id, emitted_at)
                )
                events.extend(
                    _project_core_settled_call(
                        state,
                        core,
                        observation,
                        call,
                        message_action_id=model_call_message_actions[observation.call_id],
                        emitted_at=emitted_at,
                    )
                )
        elif isinstance(observation, ToolDiscoveryFinishedObservation):
            events.append(_build_tool_discovery_notice(state, observation, emitted_at))
        elif isinstance(observation, WarningObservation):
            events.append(_build_warning_notice(state, observation, emitted_at))
        elif isinstance(observation, TurnCompletedObservation):
            if usage_position is not None:
                ended_turn_usage = _turn_usage_change(state, inspection) or ended_turn_usage
            events.extend(
                _build_turn_terminated_events(
                    state,
                    observation.turn_id,
                    CompletedTermination(
                        output=_build_public_content_json(observation.output),
                        stop_reason=observation.stop_reason,
                    ),
                    emitted_at,
                    inspection,
                )
            )
        elif isinstance(observation, TurnInterruptedObservation):
            if usage_position is not None:
                ended_turn_usage = _turn_usage_change(state, inspection) or ended_turn_usage
            events.extend(
                _complete_abandoned_tool_result_entries(
                    state,
                    observation.turn_id,
                    core_protocol.ProtocolError(
                        code="interrupted",
                        message=observation.reason or "Tool execution was interrupted",
                        retryable=False,
                        details=None,
                    ),
                    emitted_at,
                )
            )
            events.extend(_cancel_turn_compaction_entries(state, observation.turn_id, emitted_at))
            events.extend(
                _build_turn_terminated_events(
                    state,
                    observation.turn_id,
                    _build_cancelled_termination(
                        observation.reason,
                        observation.output,
                        cause=_interruption_cause(state, observation.turn_id),
                    ),
                    emitted_at,
                    inspection,
                )
            )
        elif isinstance(observation, TurnFailedObservation):
            if usage_position is not None:
                ended_turn_usage = _turn_usage_change(state, inspection) or ended_turn_usage
            events.extend(_complete_failed_turn_tool_result_entries(state, observation, emitted_at))
            events.extend(
                _build_turn_terminated_events(
                    state,
                    observation.turn_id,
                    FailedTermination(error=_build_public_error(observation.error)),
                    emitted_at,
                    inspection,
                )
            )

    _release_consumed_empty_completion_reservations(state)
    for pending in state.pending_actions:
        action = pending.action
        completion_entry_key = (
            action.compaction_id
            if isinstance(action, LLMCallAction) and action.purpose == "compaction"
            else action.action_id
        )
        if (
            isinstance(
                action,
                AgentLLMCallAction
                | AutomaticCompactionLLMCallAction
                | ManualCompactionLLMCallAction,
            )
            and completion_entry_key not in state.event_producer.open_entries
            and action.action_id not in state.event_producer.completion_events
        ):
            event = _open_completion_entry(state, core, pending, action, emitted_at)
            if event is not None:
                events.append(event)
        elif (
            isinstance(action, RuntimeBuiltinToolCallAction | ProvidedToolCallAction)
            and action.action_id not in state.event_producer.open_entries
        ):
            events.extend(_open_tool_entries(state, pending, emitted_at))

    turn_usage = ended_turn_usage
    if usage_position is not None:
        turn_usage = _turn_usage_change(state, inspection) or turn_usage
    if (usage_event := _usage_change(state, inspection, turn_usage)) is not None:
        position = _usage_event_position(
            events, usage_position, usage_reply_entry_ids, usage_reply_call_ids
        )
        events.insert(position, usage_event)

    if not events:
        return
    append_event_batch(state, events, emitted_at=emitted_at)


def project_held_input(
    state: RuntimeSessionState,
    notification: core_protocol.HarnessNotification,
    emitted_at: int,
    *,
    public_message: PublicAgentMessage | None = None,
) -> None:
    """Show in public history an input the Runtime holds for the next Turn, as it arrives.

    The same entry Core's receipt of the notification gave before the Runtime held it: the
    agent's message or result, or the notice of a background process's end.
    """

    if public_message is not None:
        event = HistoryEntryAddedEvent(
            entry=_build_input_history_entry(
                public_message,
                _allocate_history_index(state),
                emitted_at,
                fallback_id=str(public_message.message.message_id),
            )
        )
    else:
        event = _build_notification_event(
            state, NotificationReceivedObservation(notification=notification), emitted_at
        )
    append_event_batch(state, [event], emitted_at=emitted_at)


def _usage_event_position(
    events: Sequence[SessionEvent],
    reply_position: int | None,
    reply_entry_ids: Set[str],
    reply_call_ids: Set[str],
) -> int:
    """Right after the last event of the batch that records an entry of its last reply.

    The reply's own events come first, but the batch can record its tool call entries
    later: a live card completes when its call is dispatched or settled, and a call
    without a live card gets its entry only then. A live card a call waiting on an
    approval keeps open was added by an earlier batch and completes in a later one, so
    it does not move the event.
    """

    if reply_position is None:
        return len(events)
    position = reply_position
    for index in range(reply_position, len(events)):
        event = events[index]
        if not isinstance(event, HistoryEntryAddedEvent | HistoryEntryCompletedEvent):
            continue
        entry = event.entry
        if entry.id in reply_entry_ids or (
            isinstance(entry, ToolCallHistoryEntry) and entry.tool_call_id in reply_call_ids
        ):
            position = index + 1
    return position


def publish_usage_change(
    state: RuntimeSessionState,
    inspection: core_protocol.SessionInspection,
    emitted_at: int,
) -> None:
    """Publish Core's usage and context size in a batch of its own when either changed
    outside a transition.

    A restore under new model facts, a new compaction model window or new image delivery
    clears Core's context measurement.
    The Turn's usage does not change outside a transition.
    """

    event = _usage_change(state, inspection)
    if event is None:
        return
    append_event_batch(state, [event], emitted_at=emitted_at)


def _usage_change(
    state: RuntimeSessionState,
    inspection: core_protocol.SessionInspection,
    turn_usage: tuple[str, SessionTokenUsage] | None = None,
) -> SessionUsageUpdatedEvent | None:
    """The event for Core's usage and context size, when either, or the Turn's usage
    `turn_usage` names, differs from those last published. All stay unpublished until Core
    reports any usage.
    """

    usage = _token_usage(inspection.token_usage)
    if usage is None:
        return None
    context_tokens = inspection.context_tokens
    producer = state.event_producer
    if usage == producer.usage and context_tokens == producer.context_tokens and turn_usage is None:
        return None
    producer.usage = usage
    producer.context_tokens = context_tokens
    turn = None
    if turn_usage is not None:
        turn_id, new_turn_usage = turn_usage
        turn = SessionTurnUsage(id=turn_id, usage=new_turn_usage)
    return SessionUsageUpdatedEvent(usage=usage, context_tokens=context_tokens, turn=turn)


def _turn_usage_change(
    state: RuntimeSessionState, inspection: core_protocol.SessionInspection
) -> tuple[str, SessionTokenUsage] | None:
    """The active Turn's id and new usage, when the usage differs from that last published
    and Core's count is that Turn's: Core runs it, or it is the last Turn Core ended.
    """

    active_turn = state.event_producer.active_turn
    if active_turn is None or _inspected_turn_id(inspection) != active_turn.turn_id:
        return None
    usage = _token_usage(inspection.turn_token_usage)
    if usage is None or usage == active_turn.usage:
        return None
    active_turn.usage = usage
    return active_turn.turn_id, usage


def _final_turn_usage(
    state: RuntimeSessionState,
    turn_id: str,
    inspection: core_protocol.SessionInspection,
) -> SessionTokenUsage | None:
    """The usage of a Turn that ends: Core's count when its inspection still describes
    that Turn, else the value last published.

    Core keeps the latest Turn's count until the next Turn starts, so the inspection
    describes another Turn only when one starts later in the same transition.
    """

    active_turn = state.event_producer.active_turn
    published = active_turn.usage if active_turn is not None else None
    if _inspected_turn_id(inspection) != turn_id:
        return published
    return _token_usage(inspection.turn_token_usage) or published


def _inspected_turn_id(inspection: core_protocol.SessionInspection) -> str | None:
    """The Turn whose usage `turn_token_usage` counts: the active Turn, else the last."""

    if inspection.active_turn_id is not None:
        return inspection.active_turn_id
    return inspection.last_turn_id


def _token_usage(
    usage: core_protocol.CommittedTokenUsage | None,
) -> SessionTokenUsage | None:
    """Core's committed token counts as the Session API shows them."""

    if usage is None:
        return None
    return SessionTokenUsage(
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        cached_input_tokens=usage.cached_input_tokens,
    )


def committed_token_usage(
    usage: SessionTokenUsage | None,
) -> core_protocol.CommittedTokenUsage | None:
    """Session API token counts as Core's committed token usage: the inverse of `_token_usage`."""

    if usage is None:
        return None
    return core_protocol.CommittedTokenUsage(
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        cached_input_tokens=usage.cached_input_tokens,
    )


def _build_unpublished_hook_turn_started_events(
    state: RuntimeSessionState,
    previous_actions: Sequence[PendingAction],
    emitted_at: int,
) -> list[SessionEvent]:
    """Open a Turn whose pre-agent Hook was pending, unpublished, before this transition.

    Core reports a Turn's start with its Hook's Action, so the Runtime publishes it then.
    A state saved by a Harness release before ADR 0046 holds such a Turn unpublished, with
    its start message, and Core will not report its start again: the Turn opens before
    whatever this transition does to it. Its message is added complete, as that release
    added it: a save from that release does not say the Hook holds it.
    TODO(once sessions saved by Harness releases before ADR 0046 are no longer resumed): remove.
    """

    active_turn = state.event_producer.active_turn
    for pending in previous_actions:
        action = pending.action
        if isinstance(action, PreAgentTurnHookAction) and (
            active_turn is None or active_turn.turn_id != action.turn_id
        ):
            return _build_turn_started_events(
                state,
                TurnStartedObservation(
                    turn_id=action.turn_id,
                    content=action.input.user_content,
                    input_kind=action.input.input_kind,
                ),
                emitted_at,
                public_user_message=None,
                input_held=False,
            )
    return []


def _build_agent_notification_events(
    state: RuntimeSessionState,
    message: PublicAgentMessage,
    emitted_at: int,
) -> list[HistoryEntryAddedEvent]:
    """Record agent input that Core keeps as a notification, under no Turn.

    A steer Core holds while the Turn's pre-agent Hook decides gave Core its capability
    context, which the model reads whatever the Hook decides: history records that context
    under the Turn.
    """

    steered_turn_id = message.turn_id
    if steered_turn_id is not None:
        state.event_producer.pending_public_user_messages.pop(steered_turn_id, None)
    entry = HistoryEntryAddedEvent(
        entry=_build_input_history_entry(
            message.model_copy(update={"turn_id": None}),
            _allocate_history_index(state),
            emitted_at,
            fallback_id=str(message.message.message_id),
        )
    )
    if steered_turn_id is None:
        return [entry]
    return [entry, *_context_entries(state, steered_turn_id, message, emitted_at)]


def _build_notification_event(
    state: RuntimeSessionState,
    observation: NotificationReceivedObservation,
    emitted_at: int,
) -> HistoryEntryAddedEvent:
    index = _allocate_history_index(state)
    entry = _notification_entry(
        state,
        observation.notification,
        index=index,
        turn_id=observation.turn_id,
        emitted_at=emitted_at,
    )
    if observation.turn_id is not None:
        _append_turn_entry(state, observation.turn_id, entry.id)
    return HistoryEntryAddedEvent(entry=entry)


def _notification_entry(
    state: RuntimeSessionState,
    notification: core_protocol.HarnessNotification,
    *,
    index: int,
    turn_id: str | None,
    emitted_at: int,
) -> NoticeHistoryEntry:
    return NoticeHistoryEntry(
        id=f"history:notification:{state.event_producer.counted_id_part(index)}",
        index=index,
        turn_id=turn_id,
        generation_status="complete",
        created_at=emitted_at,
        updated_at=emitted_at,
        level=notification.level,
        message=notification.message,
        details=notification.model_dump(mode="json", by_alias=True, exclude_none=True),
    )


def build_session_notice_event(
    state: RuntimeSessionState,
    *,
    message: str,
    details: JsonValue,
    annotations: dict[str, JsonValue],
    emitted_at: int,
    level: NoticeLevel = "warning",
    turn_id: str | None = None,
) -> HistoryEntryAddedEvent:
    """Record a Session-level warning, such as a guessed context window, in public history.

    The entry is display-only: the model never sees it. It belongs to the running
    Turn, if any, so that every reader gives it the same `turn_id`.
    """

    index = _allocate_history_index(state)
    entry_id = f"history:notice:{state.event_producer.counted_id_part(index)}"
    active_turn = state.event_producer.active_turn
    active_turn_id = active_turn.turn_id if active_turn is not None else None
    resolved_turn_id = turn_id if turn_id is not None else active_turn_id
    _join_turn(state, entry_id, resolved_turn_id)
    return HistoryEntryAddedEvent(
        entry=NoticeHistoryEntry(
            id=entry_id,
            index=index,
            turn_id=resolved_turn_id,
            generation_status="complete",
            created_at=emitted_at,
            updated_at=emitted_at,
            annotations=annotations,
            level=level,
            message=message,
            details=details,
        )
    )


def append_event_batch(
    state: RuntimeSessionState, events: list[SessionEvent], *, emitted_at: int
) -> None:
    """Queue `events` for publication as the Session's next durable batch, in order."""
    producer = state.event_producer
    message_commands: dict[str, str] = {}
    for event in events:
        if not isinstance(event, HistoryEntryAddedEvent | HistoryEntryCompletedEvent):
            continue
        command_id = producer.message_commands.get(event.entry.id)
        if command_id is None:
            continue
        message_commands[event.entry.id] = command_id
        if event.entry.generation_status == "complete":
            del producer.message_commands[event.entry.id]
    state.event_outbox.append(
        SessionEventBatch(
            batch_id=(
                f"{state.session_id}:batch:{producer.counted_id_part(producer.next_batch_sequence)}"
            ),
            emitted_at=emitted_at,
            events=events,
            message_commands=message_commands,
        )
    )
    producer.next_batch_sequence += 1


def build_model_change_checkpoint_event(
    state: RuntimeSessionState, *, model: str, emitted_at: int
) -> HistoryEntryAddedEvent:
    """Record that a configuration write moved the Session to another model.

    The entry is display-only: the model never sees it. It belongs to the running
    Turn, if any, so that every reader gives it the same `turn_id`.
    """

    index = _allocate_history_index(state)
    entry_id = f"history:model_change:{state.event_producer.counted_id_part(index)}"
    active_turn = state.event_producer.active_turn
    if active_turn is not None:
        active_turn.history_entry_ids.append(entry_id)
    return HistoryEntryAddedEvent(
        entry=CheckpointHistoryEntry(
            id=entry_id,
            index=index,
            turn_id=active_turn.turn_id if active_turn is not None else None,
            generation_status="complete",
            created_at=emitted_at,
            updated_at=emitted_at,
            checkpoint_kind="model_change",
            message=f"Model changed to {model}",
            details={"model": model},
        )
    )


def build_plugins_change_checkpoint_event(
    state: RuntimeSessionState,
    *,
    before: Sequence[tuple[str, str]],
    after: Sequence[tuple[str, str]],
    emitted_at: int,
) -> HistoryEntryAddedEvent:
    """Record that a refresh changed the Session's plugins, each a `(name, version)`.

    Display-only, as a model change: the model reads the new plugins from its context.
    """

    index = _allocate_history_index(state)
    entry_id = f"history:plugins_change:{state.event_producer.counted_id_part(index)}"
    active_turn = state.event_producer.active_turn
    if active_turn is not None:
        active_turn.history_entry_ids.append(entry_id)
    return HistoryEntryAddedEvent(
        entry=CheckpointHistoryEntry(
            id=entry_id,
            index=index,
            turn_id=active_turn.turn_id if active_turn is not None else None,
            generation_status="complete",
            created_at=emitted_at,
            updated_at=emitted_at,
            checkpoint_kind="plugins_change",
            message="Plugins changed",
            details={
                "before": [{"name": name, "version": version} for name, version in before],
                "after": [{"name": name, "version": version} for name, version in after],
            },
        )
    )


# What the retry of a result Core cannot read leaves out: its structured content, which Core's
# receipt replaces with null, and its metadata and error details, which the receipt does not keep.
_RETRY_EXCLUDED_FIELDS = {
    "structured_content": True,
    "meta": True,
    "error": {"details"},
    "content": {"__all__": {"annotations": True, "meta": True, "resource": {"meta"}}},
}


def _held_to_the_hard_inline_limit(
    tool: str, result: core_protocol.ToolResult
) -> core_protocol.ToolResult:
    """``result`` held to Core's hard inline limit for a tool result: itself within the limit,
    else Core's receipt for it.

    Core cannot read every result the Runtime takes, such as one whose structured content or
    metadata is nested past Core's JSON depth limit. Such a result is held to the limit with only
    what the entry's limited form keeps, its content blocks and its error's code and message, so
    its text is still bounded, and kept whole when that fits; one Core cannot read even so, such
    as text with a lone surrogate, is kept whole. The durable publisher still leaves out one too
    large for an event.
    """

    try:
        limited = hard_limited_tool_result(
            tool, core_protocol.ToolResultAdapter.dump_json(result).decode()
        )
    except ValueError as unreadable:
        logger.warning(
            "Core cannot read an app tool call's result; holding it to the limit without its"
            " structured content",
            tool=tool,
            error=str(unreadable)[:200],
        )
        try:
            limited = hard_limited_tool_result(
                tool,
                core_protocol.ToolResultAdapter.dump_json(
                    result, exclude=_RETRY_EXCLUDED_FIELDS
                ).decode(),
            )
        except ValueError:
            limited = None
    return result if limited is None else core_protocol.ToolResultAdapter.validate_json(limited)


def build_app_tool_call_checkpoint_event(
    state: RuntimeSessionState,
    *,
    tool: str,
    call_id: str,
    arguments: Mapping[str, JsonValue],
    result: core_protocol.ToolResult,
    emitted_at: int,
) -> HistoryEntryAddedEvent:
    """Record that an app, not the model, called one of the Session's tools, with its result.

    Display-only: the model does not see the call or its result. The result is the call's
    ``tool/call`` answer, so a client that reads the call from the Session's events, such as
    the host of the app that made it, gets it there. It is held to Core's hard inline limit for a
    tool result here, where the entry is built, so the Runtime's history and every host keep the
    same result for the same call: over the limit, Core's receipt replaces it and keeps its
    success or failure. A publisher may still leave out a result its events cannot carry, such
    as large images, which the limit does not count. The app that made the call gets the whole
    result in its answer.
    """

    kept = _held_to_the_hard_inline_limit(tool, result)
    index = _allocate_history_index(state)
    entry_id = f"history:app_tool_call:{state.event_producer.counted_id_part(index)}"
    active_turn = state.event_producer.active_turn
    turn_id = active_turn.turn_id if active_turn is not None else None
    _join_turn(state, entry_id, turn_id)
    return HistoryEntryAddedEvent(
        entry=CheckpointHistoryEntry(
            id=entry_id,
            index=index,
            turn_id=turn_id,
            generation_status="complete",
            created_at=emitted_at,
            updated_at=emitted_at,
            checkpoint_kind="app_tool_call",
            message=f"An app called {tool}",
            details={
                "origin": "app",
                "tool": tool,
                "call_id": call_id,
                "arguments": dict(arguments),
                # The call's `tool/call` answer itself, built once for both, under this entry's
                # snake_case keys rather than the answer model's camelCase ones: `is_error`,
                # `content`, `structured_content` and `error_message`.
                **tool_call_response(kept).model_dump(mode="json", by_alias=False),
                # The failure's code, which the answer leaves out, so a reader of the events tells,
                # without matching the message's text, a call a Hook skipped (`tool_skipped`) from
                # one whose tool failed. `None` for a success. Core's receipt for a result over its
                # limit keeps the failure's code.
                "error_code": kept.error.code
                if isinstance(kept, core_protocol.ToolFailureResult)
                else None,
            },
        )
    )


def _join_turn(state: RuntimeSessionState, entry_id: str, turn_id: str | None) -> None:
    """Add ``entry_id`` to its Turn: the running one, or the one ``turn_id`` opens next."""

    active_turn = state.event_producer.active_turn
    if active_turn is not None and active_turn.turn_id == turn_id:
        active_turn.history_entry_ids.append(entry_id)
    elif turn_id is not None:
        state.event_producer.pending_turn_history_entry_ids.setdefault(turn_id, []).append(entry_id)


def build_hook_run_checkpoint_event(
    state: RuntimeSessionState, run: HookRun, *, emitted_at: int
) -> HistoryEntryAddedEvent:
    """Record one Hook that ran, or a Hook Action that failed before any did.

    Display-only: the model does not see it. A pre-Turn Hook runs before its Turn opens, so its
    entry joins the Turn when it does.
    """

    index = _allocate_history_index(state)
    entry_id = f"history:hook_run:{state.event_producer.counted_id_part(index)}"
    active_turn = state.event_producer.active_turn
    turn_id = run.turn_id or (active_turn.turn_id if active_turn is not None else None)
    _join_turn(state, entry_id, turn_id)
    return HistoryEntryAddedEvent(
        entry=CheckpointHistoryEntry(
            id=entry_id,
            index=index,
            turn_id=turn_id,
            generation_status="complete",
            created_at=emitted_at,
            updated_at=emitted_at,
            checkpoint_kind="hook_run",
            message=(
                f"Hook {run.hook_id} {_HOOK_RUN_VERBS[run.outcome]}"
                if run.hook_id is not None
                else f"The {run.point} Hooks failed before running"
            ),
            details=HookRunDetails(
                hook=run.hook_id,
                point=run.point,
                outcome=run.outcome,
                reason=run.reason,
                error=ProtocolError.model_validate(run.error.model_dump(mode="json"))
                if run.error is not None
                else None,
                tool_call_id=run.tool_call_id,
                duration_ms=run.duration_ms,
            ).model_dump(mode="json", by_alias=True),
        )
    )


def build_rewind_events(
    state: RuntimeSessionState,
    *,
    from_entry_id: str,
    from_index: int,
    removed_turn_ids: Sequence[str],
    preview: str,
    inspection: core_protocol.SessionInspection,
    emitted_at: int,
) -> list[SessionEvent]:
    """Record an in-place rewind: the removal of every entry from `from_index` on, a
    `rollback` checkpoint, then the Session with `preview`, the first prompt the rewind keeps,
    so no reader keeps a preview from a removed prompt. Last, Core's usage from
    `inspection` of the rewound Core, when it changed: Core drops the context size it measured
    on the conversation the rewind removed. One batch, so no reader sees one without the other.

    The checkpoint takes a new index, after every index already given, so no entry ID or index
    of a removed entry is given again.
    """

    index = _allocate_history_index(state)
    state.event_producer.session_preview = preview
    return [
        HistoryRewoundEvent(
            from_entry_id=from_entry_id,
            from_index=from_index,
            removed_turn_ids=list(removed_turn_ids),
        ),
        HistoryEntryAddedEvent(
            entry=CheckpointHistoryEntry(
                id=f"history:rewind:{state.event_producer.counted_id_part(index)}",
                index=index,
                generation_status="complete",
                created_at=emitted_at,
                updated_at=emitted_at,
                checkpoint_kind="rollback",
                message="Conversation rewound",
                details={"entryId": from_entry_id},
            )
        ),
        # A rewind runs only on an idle Session, which waits for its next message.
        _build_session_updated_event(state, "waiting", emitted_at),
        *([usage] if (usage := _usage_change(state, inspection)) is not None else []),
    ]


@dataclass(frozen=True, slots=True)
class SessionRelocation:
    """A move of the Session to `workdir` from `previous_workdir`, None when it had none."""

    workdir: str
    previous_workdir: str | None


def build_relocation_checkpoint_event(
    state: RuntimeSessionState, *, relocation: SessionRelocation, emitted_at: int
) -> HistoryEntryAddedEvent:
    """Record that the Session moved to another working folder.

    The entry is display-only: the model never sees it. It belongs to the running Turn, if
    any, as a move can land between two of its steps.
    """

    index = _allocate_history_index(state)
    entry_id = f"history:relocation:{state.event_producer.counted_id_part(index)}"
    active_turn = state.event_producer.active_turn
    if active_turn is not None:
        active_turn.history_entry_ids.append(entry_id)
    return HistoryEntryAddedEvent(
        entry=CheckpointHistoryEntry(
            id=entry_id,
            index=index,
            turn_id=active_turn.turn_id if active_turn is not None else None,
            generation_status="complete",
            created_at=emitted_at,
            updated_at=emitted_at,
            checkpoint_kind="relocation",
            message=f"Moved to {relocation.workdir}",
            details={
                "workdir": relocation.workdir,
                "previousWorkdir": relocation.previous_workdir,
            },
        )
    )


RESUMED_TURN_CHECKPOINT_MESSAGE = "Resumed after a restart"


def build_resume_checkpoint_event(
    state: RuntimeSessionState, *, turn_id: str, emitted_at: int
) -> HistoryEntryAddedEvent:
    p = state.event_producer
    if p.active_turn is None or p.active_turn.turn_id != turn_id:
        raise ValueError(f"active turn {turn_id!r} is not projected yet")
    staged_id = state.pending_command.action_id if state.pending_command else None
    comps = p.completion_events
    # Place the checkpoint before an unstaged pre-crash completion that will be resent.
    resumable = [
        c for aid, c in comps.items() if aid != staged_id and not (c.entries or c.abandoned_entries)
    ]
    if resumable and len(resumable) == len(comps):
        index = p.next_history_index
        p.next_history_index = index + 1
        for c in resumable:
            c.base_index = p.next_history_index
    else:
        index = _allocate_history_index(state)
    entry_id = f"history:resume:{p.counted_id_part(index)}"
    p.active_turn.history_entry_ids.append(entry_id)
    return HistoryEntryAddedEvent(
        entry=CheckpointHistoryEntry(
            id=entry_id,
            index=index,
            turn_id=turn_id,
            generation_status="complete",
            created_at=emitted_at,
            updated_at=emitted_at,
            checkpoint_kind="resume",
            message=RESUMED_TURN_CHECKPOINT_MESSAGE,
        )
    )


def _build_turn_started_events(
    state: RuntimeSessionState,
    observation: TurnStartedObservation,
    emitted_at: int,
    *,
    public_user_message: PublicInputMessage | None,
    input_held: bool,
) -> list[SessionEvent]:
    """Record the active Turn and its user history entry: open while `input_held`, as the
    Turn's pre_agent_turn Hook holds the message, else complete.

    A Turn whose input is context has no user message: see `_build_context_turn_started_events`.
    """

    if observation.input_kind == "context":
        return _build_context_turn_started_events(state, observation, emitted_at)
    producer = state.event_producer
    user_message = _matching_public_user_message(
        state,
        observation.turn_id,
        observation.content,
        public_user_message,
    )
    entry = _build_input_history_entry(
        user_message,
        _allocate_history_index(state),
        emitted_at,
        fallback_id=f"history:{observation.turn_id}:user",
    )
    _note_message_command(state, user_message, entry)
    pending_ids = producer.pending_turn_history_entry_ids.pop(observation.turn_id, [])
    _record_first_prompt(state, entry)
    held = _held(entry) if input_held else None
    producer.active_turn = ProducerTurnState(
        turn_id=observation.turn_id,
        started_at=emitted_at,
        history_entry_ids=[entry.id, *pending_ids],
        held_input_entries=[
            _held_record(held, user_message, turn_id=observation.turn_id, steer=False)
        ]
        if held is not None
        else [],
    )
    if held is not None:
        entry = held
    events: list[SessionEvent] = [
        HistoryEntryAddedEvent(entry=entry),
        TurnStartedEvent(turn=_build_running_turn(state)),
        _build_session_updated_event(state, "running", emitted_at),
    ]
    # After the Turn's start, so that a reader that follows this Turn sees them.
    events.extend(_context_entries(state, observation.turn_id, user_message, emitted_at))
    return events


def _build_context_turn_started_events(
    state: RuntimeSessionState,
    observation: TurnStartedObservation,
    emitted_at: int,
) -> list[SessionEvent]:
    """Record a Turn that context starts, after the entries of what started it.

    Its first entries say why it runs, before its start, so a reader that sees the Turn start
    already finds them: the child's message or result, the notice of a process's end, or the
    context sent alone. Each was kept until this start, which comes before any pre-agent Hook.
    A Turn that held input alone starts has none.
    """

    producer = state.event_producer
    cause = producer.pending_public_user_messages.pop(observation.turn_id, None)
    pending_ids = producer.pending_turn_history_entry_ids.pop(observation.turn_id, [])
    producer.active_turn = ProducerTurnState(
        turn_id=observation.turn_id, started_at=emitted_at, history_entry_ids=[]
    )
    events: list[SessionEvent] = [
        HistoryEntryAddedEvent(entry=entry)
        for entry in _cause_entries(state, observation.turn_id, cause, emitted_at)
    ]
    producer.active_turn.history_entry_ids.extend(pending_ids)
    events.extend(
        [
            TurnStartedEvent(turn=_build_running_turn(state)),
            _build_session_updated_event(state, "running", emitted_at),
        ]
    )
    if isinstance(cause, PublicAgentMessage | PublicContextInput):
        # After the Turn's start, so that a reader that follows this Turn sees them.
        events.extend(_context_entries(state, observation.turn_id, cause, emitted_at))
    return events


def _cause_entries(
    state: RuntimeSessionState,
    turn_id: str,
    cause: PublicInputMessage | None,
    emitted_at: int,
) -> list[HistoryEntry]:
    """The entries of what started a context Turn, each tied to the Turn."""

    entries: list[HistoryEntry] = []
    if isinstance(cause, PublicAgentMessage):
        entries.append(
            _build_input_history_entry(
                cause,
                _allocate_history_index(state),
                emitted_at,
                fallback_id=str(cause.message.message_id),
            )
        )
    elif isinstance(cause, PublicNotificationInput):
        index = _allocate_history_index(state)
        entries.append(
            _notification_entry(
                state, cause.notification, index=index, turn_id=turn_id, emitted_at=emitted_at
            )
        )
    elif isinstance(cause, PublicContextInput):
        entries.extend(
            _input_context_entry(state, turn_id, context, emitted_at) for context in cause.context
        )
    for entry in entries:
        _append_turn_entry(state, turn_id, entry.id)
    return entries


def _starts_turn_with(
    state: RuntimeSessionState,
    public_message: PublicInputMessage | None,
    notification: core_protocol.HarnessNotification,
) -> bool:
    """Whether `notification` is the input that starts the Turn `public_message` names.

    An agent's steer that Core holds as a notification while the Turn's pre-agent Hook decides
    names a Turn already started: it starts none.
    """

    if isinstance(public_message, PublicNotificationInput):
        return public_message.notification.id == notification.id
    active_turn = state.event_producer.active_turn
    return (
        isinstance(public_message, PublicAgentMessage)
        and public_message.turn_id is not None
        and str(public_message.message.message_id) == notification.id
        and (active_turn is None or active_turn.turn_id != public_message.turn_id)
    )


def _build_steering_received_events(
    state: RuntimeSessionState,
    observation: TurnSteeringReceivedObservation,
    emitted_at: int,
    *,
    public_user_message: PublicInputMessage | None,
) -> list[SessionEvent]:
    """Record steering when Core commits it to the active Turn."""

    user_message = _matching_public_user_message(
        state,
        observation.turn_id,
        observation.content,
        public_user_message,
    )
    index = _allocate_history_index(state)
    entry = _build_input_history_entry(
        user_message,
        index,
        emitted_at,
        fallback_id=f"history:{observation.turn_id}:steer:{index}",
    )
    _note_message_command(state, user_message, entry)
    _record_first_prompt(state, entry)
    _append_turn_entry(state, observation.turn_id, entry.id)
    active_turn = state.event_producer.active_turn
    if (
        active_turn is not None
        and active_turn.turn_id == observation.turn_id
        and _input_held(state, observation.turn_id)
    ):
        # Steering taken while the Hook holds the Turn's message shares its fate.
        held = _held(entry)
        if held is not None:
            active_turn.held_input_entries.append(
                _held_record(held, user_message, turn_id=observation.turn_id, steer=True)
            )
            entry = held
    events: list[SessionEvent] = [
        HistoryEntryAddedEvent(entry=entry),
        *_context_entries(state, observation.turn_id, user_message, emitted_at),
    ]
    return events


def _input_held(state: RuntimeSessionState, turn_id: str) -> bool:
    """Whether the Turn's pre_agent_turn Hook holds its input: Core requested the Hook, in the
    transition that started the Turn, and keeps its Action until the Hook decides.

    Core then says how the hold ends, once, with `turn_input_settled`: kept when the Hook passes
    the input on, or discarded, with its cause, right before the Turn's end.
    """

    return any(
        isinstance(pending.action, PreAgentTurnHookAction) and pending.action.turn_id == turn_id
        for pending in state.pending_actions
    )


def _held(entry: HistoryEntry) -> SessionMessageHistoryEntry | None:
    """`entry` open, as one the Hook holds, when it is a user's message.

    An agent's message entry has no outcome to say it was discarded, so it stays complete.
    """

    if not isinstance(entry, SessionMessageHistoryEntry):
        return None
    return entry.model_copy(update={"generation_status": "generating"})


def _held_record(
    entry: SessionMessageHistoryEntry,
    message: PublicUserMessage | PublicAgentMessage,
    *,
    turn_id: str,
    steer: bool,
) -> HeldInputEntry:
    """What the held `entry` needs to complete beyond its text, which Core settles."""

    return HeldInputEntry(
        id=entry.id,
        index=entry.index,
        turn_id=turn_id,
        created_at=entry.created_at,
        steer=steer,
        content=message.entry_content if isinstance(message, PublicUserMessage) else None,
        annotations=entry.annotations,
    )


def _complete_held_input_entries(
    state: RuntimeSessionState,
    settled: TurnInputSettledObservation,
    emitted_at: int,
) -> list[HistoryEntryCompletedEvent]:
    """Complete the user messages the Turn's Hook held, kept, or discarded with Core's cause.

    Each completes with the content Core settles for it, unless its entry showed other
    content: the Turn's message with the settle's `content`, and the held steers, in the order
    Core took them, with its `steering`.
    """

    active_turn = state.event_producer.active_turn
    if active_turn is None or active_turn.turn_id != settled.turn_id:
        return []
    held, active_turn.held_input_entries = active_turn.held_input_entries, []
    outcome = (
        None
        if settled.outcome.type == "committed"
        else Outcome(type="discarded", cause=settled.outcome.cause)
    )
    steer_content = dict(
        zip((record.id for record in held if record.steer), settled.steering, strict=True)
    )
    completed: list[HistoryEntryCompletedEvent] = []
    for record in held:
        text = steer_content[record.id] if record.steer else settled.content
        completed.append(
            HistoryEntryCompletedEvent(
                entry=SessionMessageHistoryEntry(
                    id=record.id,
                    index=record.index,
                    turn_id=record.turn_id,
                    generation_status="complete",
                    created_at=record.created_at,
                    updated_at=emitted_at,
                    annotations=record.annotations,
                    role="user",
                    content=record.content
                    if record.content is not None
                    else to_session_content(text),
                    outcome=outcome,
                )
            )
        )
    return completed


def _context_entries(
    state: RuntimeSessionState,
    turn_id: str,
    message: PublicUserMessage | PublicAgentMessage | PublicContextInput,
    emitted_at: int,
) -> list[HistoryEntryAddedEvent]:
    """Record the context messages the model got with this input, in the model's order.

    A capability context entry also records the Session's `shown_notices` as the model got them.
    The context sent alone that starts a Turn is the Turn's cause, which records it before; the
    context the host added to it comes here, as with a user message.
    """

    entries: list[CapabilityContextMessageHistoryEntry | InputContextMessageHistoryEntry] = []
    input_context: list[ContextMessage] = []
    if isinstance(message, PublicUserMessage):
        input_context = message.context_messages
    elif isinstance(message, PublicContextInput):
        input_context = message.host_context_messages
    for source_id, context in message.capability_context.items():
        index = _allocate_history_index(state)
        entries.append(
            CapabilityContextMessageHistoryEntry(
                id=f"history:{turn_id}:context:{index}",
                index=index,
                turn_id=turn_id,
                generation_status="complete",
                created_at=emitted_at,
                updated_at=emitted_at,
                annotations={SHOWN_NOTICES_ANNOTATION: list(state.shown_notices)},
                source_id=source_id,
                content=to_session_content(context.content),
            )
        )
    entries.extend(
        _input_context_entry(state, turn_id, context, emitted_at) for context in input_context
    )
    for entry in entries:
        _append_turn_entry(state, turn_id, entry.id)
    return [HistoryEntryAddedEvent(entry=entry) for entry in entries]


def _input_context_entry(
    state: RuntimeSessionState, turn_id: str, context: ContextMessage, emitted_at: int
) -> InputContextMessageHistoryEntry:
    index = _allocate_history_index(state)
    return InputContextMessageHistoryEntry(
        id=f"history:{turn_id}:context:{index}",
        index=index,
        turn_id=turn_id,
        generation_status="complete",
        created_at=emitted_at,
        updated_at=emitted_at,
        content=to_session_content(context.content),
    )


def _matching_public_user_message(
    state: RuntimeSessionState,
    turn_id: str,
    fallback_content: list[core_protocol.ContentBlock],
    public_user_message: PublicInputMessage | None,
) -> PublicUserMessage | PublicAgentMessage:
    if public_user_message is None:
        public_user_message = state.event_producer.pending_public_user_messages.get(turn_id)
    if not isinstance(public_user_message, PublicUserMessage | PublicAgentMessage):
        # Context and notifications start only context Turns, which record them themselves.
        return PublicUserMessage(turn_id=turn_id, content=fallback_content)
    if public_user_message.turn_id != turn_id:
        raise ValueError("public user message does not match the observed Turn")
    state.event_producer.pending_public_user_messages.pop(turn_id, None)
    return public_user_message


def _build_input_history_entry(
    message: PublicUserMessage | PublicAgentMessage,
    index: int,
    emitted_at: int,
    *,
    fallback_id: str,
) -> MessageHistoryEntry | AgentContextMessageHistoryEntry | AgentResultContextMessageHistoryEntry:
    if isinstance(message, PublicAgentMessage):
        value = message.message
        if isinstance(value, AgentResultInput):
            return AgentResultContextMessageHistoryEntry(
                id=str(value.message_id),
                index=index,
                turn_id=message.turn_id,
                generation_status="complete",
                created_at=emitted_at,
                updated_at=emitted_at,
                **value.model_dump(),
            )
        return AgentContextMessageHistoryEntry(
            id=str(value.message_id),
            index=index,
            turn_id=message.turn_id,
            generation_status="complete",
            created_at=emitted_at,
            updated_at=emitted_at,
            message_id=value.message_id,
            kind=value.kind,
            source=value.source,
            recipient=value.recipient,
            content=[TextContentBlock(text=value.text)],
        )
    return MessageHistoryEntry(
        id=message.entry_id or fallback_id,
        index=index,
        turn_id=message.turn_id,
        generation_status="complete",
        created_at=emitted_at,
        updated_at=emitted_at,
        annotations=message.entry_annotations,
        role="user",
        content=(
            message.entry_content
            if message.entry_content is not None
            else to_session_content(message.content)
        ),
    )


def _note_message_command(
    state: RuntimeSessionState,
    message: PublicUserMessage | PublicAgentMessage,
    entry: HistoryEntry,
) -> None:
    """Keep the id of the command a user message came with, for each batch of its entry."""

    if isinstance(message, PublicUserMessage) and message.command_id is not None:
        state.event_producer.message_commands[entry.id] = message.command_id


def _open_completion_entry(
    state: RuntimeSessionState,
    core: HarnessSession,
    pending: PendingAction,
    action: LLMCallActionVariant,
    emitted_at: int,
) -> HistoryEntryAddedEvent | None:
    if action.purpose == "compaction":
        if action.compaction_id is None:
            return None
        entry_id = f"history:{action.compaction_id}"
        index = _allocate_history_index(state)
        if action.turn_id is None:
            opened = BetweenTurnsOpenCompactionEntry(
                entry_id=entry_id,
                entry_index=index,
                turn_id=None,
                created_at=emitted_at,
            )
        else:
            opened = InTurnOpenCompactionEntry(
                entry_id=entry_id,
                entry_index=index,
                turn_id=action.turn_id,
                created_at=emitted_at,
            )
        state.event_producer.open_entries[action.compaction_id] = opened
        if action.turn_id is not None:
            _append_turn_entry(state, action.turn_id, entry_id)
        return HistoryEntryAddedEvent(
            entry=CheckpointHistoryEntry(
                id=entry_id,
                index=index,
                turn_id=action.turn_id,
                generation_status="generating",
                created_at=emitted_at,
                updated_at=emitted_at,
                checkpoint_kind="compaction",
            )
        )
    if action.turn_id is None:
        raise RuntimeError("Harness agent completion is missing its Turn ID")
    if state.event_producer.completion_events:
        raise RuntimeError("Harness cannot allocate concurrent agent completion history")
    state.event_producer.completion_events[action.action_id] = CompletionEventState(
        action_id=action.action_id,
        turn_id=action.turn_id,
        base_index=state.event_producer.next_history_index,
        created_at=emitted_at,
        core_tool_names=core.core_tool_names(),
        public_tool_names=_public_tool_names(state, core, pending),
    )
    return None


def _public_tool_names(
    state: RuntimeSessionState, core: HarnessSession, pending: PendingAction
) -> dict[str, PublicToolName]:
    """By model-facing name, the history name and kind of each tool the model call offers.

    Names history keeps as the model sends them, as a `builtin`, are left out. Core names
    every offered tool in one call.
    """

    if not isinstance(pending, PendingLLMAction):
        return {}
    model_names = [tool.function.name for tool in pending.request.tools]
    routed: list[tuple[str, core_protocol.HarnessHookToolKey]] = []
    provided_ids: list[str] = []
    for model_name, key_json in zip(model_names, core.direct_tool_keys(model_names), strict=True):
        if key_json is None:
            continue
        key = core_protocol.HarnessHookToolKey.model_validate_json(key_json)
        routed.append((model_name, key))
        if key.target == "provided":
            provided_ids.append(key.qualified_name)
    provided_kinds = (
        tool_kinds_from_revisions(
            state.capability_materializations,
            active_revision=state.active_capability_revision,
            call_revision=state.active_capability_revision,
            tool_ids=provided_ids,
        )
        if provided_ids
        else {}
    )
    named: dict[str, PublicToolName] = {}
    for model_name, key in routed:
        name, kind = _name_routed_key(state, key, provided_kinds=provided_kinds)
        if (name, kind) != (model_name, "builtin"):
            named[model_name] = PublicToolName(name=name, kind=kind)
    return named


def _complete_assistant_entries(
    state: RuntimeSessionState,
    observation: AssistantMessageCommittedObservation,
    emitted_at: int,
) -> tuple[list[SessionEvent], list[SessionEvent], set[str]]:
    """Complete a committed reply's entries.

    Returns the completed events, the cancelled results of tool calls that never ran, and
    the ids of the reply's tool call entries left open until their call is dispatched.
    """

    completion = state.event_producer.completion_events.pop(observation.action_id, None)
    legacy_opened = state.event_producer.open_entries.pop(observation.action_id, None)
    if completion is None and isinstance(legacy_opened, OpenAssistantEntry):
        completion = CompletionEventState(
            action_id=observation.action_id,
            turn_id=legacy_opened.turn_id,
            base_index=legacy_opened.entry_index,
            created_at=legacy_opened.created_at,
            entries=[
                CompletionMessageEntry(
                    entry_id=legacy_opened.entry_id,
                    entry_index=legacy_opened.entry_index,
                    created_at=legacy_opened.created_at,
                )
            ],
        )
    if completion is None:
        return [], [], set()
    authoritative_entries = build_authoritative_completion_entries(
        completion,
        observation,
        emitted_at,
    )
    live_tool_calls = _keep_live_tool_call_entries(state, completion, observation)
    # A retry that makes a call a failed attempt showed reuses its card: dispatch completes it.
    kept_entry_ids = {opened.entry_id for opened in live_tool_calls}
    entries = [
        *authoritative_entries,
        *(
            entry
            for entry in build_abandoned_completion_entries(
                completion, authoritative_entries, emitted_at
            )
            if entry.id not in kept_entry_ids
        ),
        *build_dropped_tool_call_entries(completion, kept_entry_ids, emitted_at),
    ]
    # Authoritative entries skip the indexes of shown tool cards, so the count alone can
    # fall below an index this completion used.
    state.event_producer.next_history_index = max(
        state.event_producer.next_history_index,
        completion.base_index + len(entries),
        *(entry.index + 1 for entry in entries),
        *(opened.entry_index + 1 for opened in completion.abandoned_entries or completion.entries),
    )
    for entry in entries:
        _append_turn_entry(state, completion.turn_id, entry.id)
    cancelled_results = _cancelled_tool_call_results(state, completion.turn_id, entries, emitted_at)
    return (
        [HistoryEntryCompletedEvent(entry=entry) for entry in entries],
        list(cancelled_results),
        kept_entry_ids,
    )


def _record_first_prompt(state: RuntimeSessionState, entry: HistoryEntry) -> None:
    """Make the user message in `entry` the Session's preview when it holds text and none is set."""
    producer = state.event_producer
    if not producer.session_preview:
        producer.session_preview = first_prompt_preview([entry])


def _keep_live_tool_call_entries(
    state: RuntimeSessionState,
    completion: CompletionEventState,
    observation: AssistantMessageCommittedObservation,
) -> list[OpenToolCallEntry]:
    """Keep open the shown tool call entries of committed calls until each call is recorded.

    A retry after shown entries is not shown live, so the failed attempt's entries are the
    ones clients have.
    """

    committed_calls: dict[str, tuple[str, ToolKind]] = {}
    for part in observation.candidate.message.content:
        if not isinstance(part, ModelToolCallPart):
            continue
        public = completion.public_tool_names.get(part.name)
        committed_calls[part.id] = (
            (part.name, "builtin") if public is None else (public.name, public.kind)
        )
    kept: list[OpenToolCallEntry] = []
    for shown in completion.abandoned_entries or completion.entries:
        # A retry can call another tool under the same call ID: its card then closes empty.
        if not isinstance(shown, CompletionToolCallEntry) or committed_calls.get(shown.call_id) != (
            shown.name,
            shown.tool_kind,
        ):
            continue
        opened = OpenToolCallEntry(
            entry_id=shown.entry_id,
            entry_index=shown.entry_index,
            turn_id=completion.turn_id,
            created_at=shown.created_at,
            call_id=shown.call_id,
            name=shown.name,
            tool_kind=shown.tool_kind,
        )
        state.event_producer.open_entries[opened.entry_id] = opened
        _append_turn_entry(state, completion.turn_id, opened.entry_id)
        kept.append(opened)
    return kept


def _pop_live_tool_call_entry(state: RuntimeSessionState, call_id: str) -> OpenToolCallEntry | None:
    for key, opened in state.event_producer.open_entries.items():
        if isinstance(opened, OpenToolCallEntry) and opened.call_id == call_id:
            del state.event_producer.open_entries[key]
            return opened
    return None


def _close_live_tool_call_entry(
    state: RuntimeSessionState, call_id: str, emitted_at: int
) -> list[SessionEvent]:
    """Close, without arguments, a live entry of a call its Turn ended before dispatching."""

    opened = _pop_live_tool_call_entry(state, call_id)
    if opened is None:
        return []
    closed = ToolCallHistoryEntry(
        id=opened.entry_id,
        index=opened.entry_index,
        turn_id=opened.turn_id,
        generation_status="complete",
        created_at=opened.created_at,
        updated_at=emitted_at,
        tool_call_id=opened.call_id,
        tool_kind=opened.tool_kind,
        name=opened.name,
    )
    return [
        HistoryEntryCompletedEvent(entry=closed),
        *_cancelled_tool_call_results(
            state,
            opened.turn_id,
            [closed],
            emitted_at,
            message="The turn ended before this tool call ran.",
        ),
    ]


TOOL_CALL_CANCELLED_CODE = "tool_call_cancelled"


def _cancelled_tool_call_results(
    state: RuntimeSessionState,
    turn_id: str,
    closed: Sequence[HistoryEntry],
    emitted_at: int,
    *,
    message: str = "The model did not finish this tool call, so it did not run.",
) -> list[HistoryEntryAddedEvent]:
    """Add a cancelled result after each tool call entry `closed` holds that never ran.

    A tool call entry shown while the model wrote it, whose call never reached a tool (its
    completion was discarded or retried away, the reply did not keep it, or its Turn ended
    first), closes without arguments. Its result says so explicitly: a reader does not have
    to infer it, and the call has the result every other call has.
    """

    results: list[HistoryEntryAddedEvent] = []
    for entry in closed:
        if not isinstance(entry, ToolCallHistoryEntry) or entry.arguments is not None:
            continue
        result_entry_id = f"{entry.id}:cancelled"
        _append_turn_entry(state, turn_id, result_entry_id)
        results.append(
            HistoryEntryAddedEvent(
                entry=ToolResultHistoryEntry(
                    id=result_entry_id,
                    index=_allocate_history_index(state),
                    turn_id=turn_id,
                    generation_status="complete",
                    created_at=emitted_at,
                    updated_at=emitted_at,
                    tool_call_id=entry.tool_call_id,
                    name=entry.name,
                    error=ProtocolError(
                        code=TOOL_CALL_CANCELLED_CODE,
                        message=message,
                        retryable=False,
                        # The call entry it closes: a provider may reuse the call ID.
                        details={"call_entry_id": entry.id},
                    ),
                )
            )
        )
    return results


def _complete_discarded_completion_entries(
    state: RuntimeSessionState,
    observation: AgentCompletionCandidateDiscardedObservation,
    emitted_at: int,
    live_completions: Mapping[str, CompletionEventState],
) -> list[HistoryEntryCompletedEvent]:
    completion = state.event_producer.completion_events.pop(observation.action_id, None)
    if completion is None:
        return []
    live = live_completions.get(observation.action_id)
    if not completion.entries and not completion.abandoned_entries and live is not None:
        # A call discarded before its result, as an interrupt does, holds only its reservation:
        # the Host that streams it still has the entries it showed.
        completion = live.model_copy(deep=True)
    entries = build_discarded_completion_entries(completion, emitted_at, observation.cause)
    state.event_producer.next_history_index = max(
        state.event_producer.next_history_index,
        completion.base_index + len(entries),
        *(entry.index + 1 for entry in entries),
    )
    for entry in entries:
        _append_turn_entry(state, completion.turn_id, entry.id)
    return [
        *(HistoryEntryCompletedEvent(entry=entry) for entry in entries),
        *_cancelled_tool_call_results(state, completion.turn_id, entries, emitted_at),
    ]


def _release_consumed_empty_completion_reservations(state: RuntimeSessionState) -> None:
    completion_hook_pending = any(
        isinstance(pending.action, PostLlmCallHookAction | PostAgentTurnHookAction)
        for pending in state.pending_actions
    )
    if completion_hook_pending:
        return
    pending_completion_ids = {
        pending.action.action_id
        for pending in state.pending_actions
        if isinstance(
            pending.action,
            AgentLLMCallAction | AutomaticCompactionLLMCallAction | ManualCompactionLLMCallAction,
        )
    }
    for action_id, completion in list(state.event_producer.completion_events.items()):
        if action_id in pending_completion_ids:
            continue
        if completion.entries or completion.abandoned_entries:
            raise RuntimeError(
                f"Harness completion {action_id!r} has live history without a terminal observation"
            )
        state.event_producer.completion_events.pop(action_id)


def _close_compaction_entry(
    state: RuntimeSessionState,
    compaction_id: str,
    emitted_at: int,
    *,
    message: str | None = None,
    details: JsonValue = None,
) -> HistoryEntryCompletedEvent | None:
    """Close the compaction entry opened for the observed Action.

    Every outcome closes as ``generation_status="complete"``, so ``details["outcome"]`` is
    the only thing that tells them apart: "compacted" (the summary on ``message``),
    "failed" (the error on ``message``) or "cancelled" (an interrupt, no ``message``). A
    reader that collapses a replayed transcript to the compaction summary has to check
    it: on a failure ``message`` carries the error, and collapsing to that would throw
    the conversation away.
    """

    opened = state.event_producer.open_entries.pop(compaction_id, None)
    if not isinstance(opened, InTurnOpenCompactionEntry | BetweenTurnsOpenCompactionEntry):
        return None
    return HistoryEntryCompletedEvent(
        entry=CheckpointHistoryEntry(
            id=opened.entry_id,
            index=opened.entry_index,
            turn_id=opened.turn_id,
            generation_status="complete",
            created_at=opened.created_at,
            updated_at=emitted_at,
            checkpoint_kind="compaction",
            message=message,
            details=details,
        )
    )


def _cancel_turn_compaction_entries(
    state: RuntimeSessionState,
    turn_id: str,
    emitted_at: int,
) -> list[HistoryEntryCompletedEvent]:
    """Close, as cancelled, the compaction entries the interrupted Turn leaves open.

    Core reports the abandoned compaction call only after the Turn's interruption and never
    reports a compaction result, so the entries close here, before the Turn's termination. They
    carry no cause: the termination says why the Turn stopped, as for every other entry the
    interrupt closes.
    """

    events: list[HistoryEntryCompletedEvent] = []
    for compaction_id, opened in list(state.event_producer.open_entries.items()):
        if isinstance(opened, InTurnOpenCompactionEntry) and opened.turn_id == turn_id:
            event = _close_compaction_entry(
                state, compaction_id, emitted_at, details={"outcome": "cancelled"}
            )
            if event is not None:
                events.append(event)
    return events


_WAIT_TOOL_ID = core_protocol.SELF_WAIT_TOOL_NAME


def _build_public_tool_call(
    state: RuntimeSessionState,
    call: core_protocol.ExternalToolCall,
    *,
    call_revision: int,
) -> tuple[str, JsonObject, ToolKind]:
    if isinstance(call, core_protocol.RuntimeBuiltinToolCall):
        arguments = call.arguments
        if call.name == _WAIT_TOOL_ID:
            # Its scheduling deadline is not a model argument.
            if not isinstance(arguments, dict):
                raise TypeError("wait Action arguments must be an object")
            arguments = {"timeout_ms": arguments["timeout_ms"]}
        return _public_builtin_tool_name(call.name), arguments, "builtin"

    tool_id = f"{call.group_name}.{call.tool_name}"
    return tool_id, call.arguments, _provided_tool_kind(state, tool_id, call_revision=call_revision)


def _public_builtin_tool_name(tool_id: str) -> str:
    # Wait is direct-only, so history names it as the model does.
    return "wait" if tool_id == _WAIT_TOOL_ID else tool_id


def _provided_tool_kind(
    state: RuntimeSessionState, tool_id: str, *, call_revision: int
) -> ToolKind:
    # The same rule and revision order as the tool's approval, so both name one kind.
    return tool_kind_from_revisions(
        state.capability_materializations,
        active_revision=state.active_capability_revision,
        call_revision=call_revision,
        tool_id=tool_id,
    )


def tool_result_entry_id(action_id: str) -> str:
    """The ID of the result entry of the tool call that `action_id` runs."""

    return f"history:{action_id}:result"


def _open_tool_entries(
    state: RuntimeSessionState,
    pending: PendingAction,
    emitted_at: int,
) -> list[SessionEvent]:
    """Record a complete tool call and its Action-keyed generating result."""

    if not isinstance(pending, PendingHostAction):
        raise TypeError(f"unsupported open tool entry pending action: {pending!r}")
    action = pending.action
    if not isinstance(action, RuntimeBuiltinToolCallAction | ProvidedToolCallAction):
        raise TypeError(f"unsupported open tool entry action: {action!r}")
    live_call = _pop_live_tool_call_entry(state, action.call_id)
    call_index = _allocate_history_index(state) if live_call is None else live_call.entry_index
    result_index = _allocate_history_index(state)
    annotations = _running_tool_annotations(state, pending)
    name, arguments, tool_kind = _build_public_tool_call(
        state, action.call, call_revision=pending.capability_revision
    )
    call_entry_id = f"history:{action.action_id}:call" if live_call is None else live_call.entry_id
    result_entry_id = tool_result_entry_id(action.action_id)
    state.event_producer.open_entries[action.action_id] = OpenToolResultEntry(
        entry_id=result_entry_id,
        entry_index=result_index,
        turn_id=action.turn_id,
        created_at=emitted_at,
        tool_name=name,
        annotations=annotations,
        call_id=action.call_id,
    )
    if live_call is None:
        _append_turn_entry(state, action.turn_id, call_entry_id)
    _append_turn_entry(state, action.turn_id, result_entry_id)
    call_event = HistoryEntryAddedEvent if live_call is None else HistoryEntryCompletedEvent
    return [
        call_event(
            entry=ToolCallHistoryEntry(
                id=call_entry_id,
                index=call_index,
                turn_id=action.turn_id,
                generation_status="complete",
                created_at=emitted_at if live_call is None else live_call.created_at,
                updated_at=emitted_at,
                tool_call_id=action.call_id,
                tool_kind=tool_kind,
                name=name,
                arguments=arguments,
                annotations=annotations,
            )
        ),
        HistoryEntryAddedEvent(
            entry=ToolResultHistoryEntry(
                id=result_entry_id,
                index=result_index,
                turn_id=action.turn_id,
                generation_status="generating",
                created_at=emitted_at,
                updated_at=emitted_at,
                tool_call_id=action.call_id,
                name=name,
                annotations=annotations,
            )
        ),
    ]


def _project_tool_result_entry(
    state: RuntimeSessionState,
    observation: ToolResultCommittedObservation,
    emitted_at: int,
    settled_call_revisions: Mapping[str, int],
) -> list[SessionEvent]:
    """Record the committed external call and its terminal result once."""

    opened = state.event_producer.open_entries.pop(observation.action_id, None)
    if isinstance(opened, OpenToolResultEntry):
        public_result, error = build_public_tool_result(observation.result)
        content, meta = _build_public_tool_result_extras(observation.result)
        return [
            HistoryEntryCompletedEvent(
                entry=ToolResultHistoryEntry(
                    id=opened.entry_id,
                    index=opened.entry_index,
                    turn_id=opened.turn_id,
                    generation_status="complete",
                    created_at=opened.created_at,
                    updated_at=emitted_at,
                    tool_call_id=observation.call_id,
                    name=opened.tool_name,
                    result=public_result,
                    error=error,
                    duration_ms=observation.duration_ms,
                    content=content,
                    meta=meta,
                    annotations=complete_tool_result_annotations(
                        opened.annotations,
                        observation.result,
                    ),
                )
            )
        ]

    # No open entry means no tool Action was sent: Core settled the call itself (a policy or
    # approval refused it, a pre-tool Hook skipped it or failed, or a program call never
    # started). Each such call still gets its history entries.
    name, arguments, tool_kind = _build_public_tool_call(
        state,
        observation.call,
        call_revision=settled_call_revisions.get(
            observation.call_id, state.active_capability_revision
        ),
    )
    return _add_finished_tool_entries(
        state,
        entry_id_prefix=f"history:{observation.action_id}",
        turn_id=observation.turn_id,
        call_id=observation.call_id,
        name=name,
        arguments=arguments,
        tool_kind=tool_kind,
        result=observation.result,
        emitted_at=emitted_at,
    )


def _open_tool_entries_before(
    state: RuntimeSessionState,
    model_calls: dict[str, ModelToolCallPart],
    call_id: str,
    emitted_at: int,
) -> list[SessionEvent]:
    """Open the entries of tool Actions for the calls the model made before `call_id`.

    Core settles some calls in the transition that dispatches the others. Opening
    the earlier Actions first keeps history in the order the model made the calls.
    A call waiting for an approval or a pre-tool Hook has no tool Action yet, so
    its entries come later.
    """

    ordered_call_ids = list(model_calls)
    earlier_call_ids = ordered_call_ids[: ordered_call_ids.index(call_id)]
    tool_actions = {
        pending.action.call_id: pending
        for pending in state.pending_actions
        if isinstance(pending.action, RuntimeBuiltinToolCallAction | ProvidedToolCallAction)
        and pending.action.action_id not in state.event_producer.open_entries
    }
    events: list[SessionEvent] = []
    for earlier_call_id in earlier_call_ids:
        pending = tool_actions.get(earlier_call_id)
        if pending is not None:
            events.extend(_open_tool_entries(state, pending, emitted_at))
    return events


def _project_core_settled_call(
    state: RuntimeSessionState,
    core: HarnessSession,
    observation: ToolExecutionFinishedObservation,
    call: ModelToolCallPart,
    *,
    message_action_id: str,
    emitted_at: int,
) -> list[SessionEvent]:
    """Record a model tool call that Core failed itself, without dispatching it.

    Core answers invalid JSON arguments, unknown tools, arguments its schema
    rejects and a `wait` mixed with other calls directly to the model. No Action
    and no `ToolResultCommitted` exist for them, so the call and its failure are
    recorded here, with the arguments the model sent. The caller skips calls Core
    runs itself (`executed_by_core`): they are private Core work.
    """

    if not isinstance(observation.result, ToolFailureResult):
        return []
    arguments = call.arguments
    name, tool_kind = _name_refused_call(state, core, call.name)
    return _add_finished_tool_entries(
        state,
        # Keyed by the model message, not the turn: a provider may reuse a call id
        # in a later model message of the same turn.
        entry_id_prefix=f"history:{message_action_id}:tool:{observation.call_id}",
        turn_id=observation.turn_id,
        call_id=observation.call_id,
        name=name,
        arguments=arguments.raw
        if isinstance(arguments, InvalidJsonToolArguments)
        else arguments.value,
        tool_kind=tool_kind,
        result=observation.result,
        emitted_at=emitted_at,
    )


def _name_refused_call(
    state: RuntimeSessionState, core: HarnessSession, model_name: str
) -> tuple[str, ToolKind]:
    """Name a call Core refused, or one not routed yet, the way history names it when it runs.

    Core routes the model's name to a tool; the call takes that tool's full ID and
    kind. A name no top-level tool has stays as the model sent it; `tool_kind` is
    required and has no value for "unknown", so it is labelled `builtin`.
    """

    (key_json,) = core.direct_tool_keys([model_name])
    return _name_routed_call(state, model_name, key_json)


def _name_routed_call(
    state: RuntimeSessionState, model_name: str, key_json: str | None
) -> tuple[str, ToolKind]:
    """Name a call by `key_json`, the key Core gives its model-facing name."""

    if key_json is None:
        return model_name, "builtin"
    return _name_routed_key(state, core_protocol.HarnessHookToolKey.model_validate_json(key_json))


def _name_routed_key(
    state: RuntimeSessionState,
    key: core_protocol.HarnessHookToolKey,
    *,
    provided_kinds: Mapping[str, ToolKind] | None = None,
) -> tuple[str, ToolKind]:
    if key.target != "provided":
        return _public_builtin_tool_name(key.qualified_name), "builtin"
    if provided_kinds is not None:
        kind = provided_kinds[key.qualified_name]
    else:
        # Core refused it before any Action, so the active revision is the call's.
        kind = _provided_tool_kind(
            state, key.qualified_name, call_revision=state.active_capability_revision
        )
    return key.qualified_name, kind


def _add_finished_tool_entries(
    state: RuntimeSessionState,
    *,
    entry_id_prefix: str,
    turn_id: str,
    call_id: str,
    name: str,
    arguments: JsonValue,
    tool_kind: ToolKind,
    result: ToolSuccessResult | ToolFailureResult,
    emitted_at: int,
) -> list[SessionEvent]:
    """Add a complete tool call and its complete result, once per call."""

    call_entry_id = f"{entry_id_prefix}:call"
    result_entry_id = f"{entry_id_prefix}:result"
    active_turn = state.event_producer.active_turn
    if active_turn is None or active_turn.turn_id != turn_id:
        raise RuntimeError(f"cannot attach history to inactive turn {turn_id!r}")
    live_call = _pop_live_tool_call_entry(state, call_id)
    if live_call is None and f"{call_entry_id}:cancelled" in active_turn.history_entry_ids:
        # A live card of a failed attempt took this ID and closed as cancelled when a retry
        # called another tool under the same call ID: this call gets IDs of its own.
        call_entry_id = f"{entry_id_prefix}:settled:call"
        result_entry_id = f"{entry_id_prefix}:settled:result"
    if live_call is None and call_entry_id in active_turn.history_entry_ids:
        return []

    if live_call is None:
        call_index = _allocate_history_index(state)
        _append_turn_entry(state, turn_id, call_entry_id)
    else:
        call_entry_id, call_index = live_call.entry_id, live_call.entry_index
    result_index = _allocate_history_index(state)
    _append_turn_entry(state, turn_id, result_entry_id)
    public_result, error = build_public_tool_result(result)
    content, meta = _build_public_tool_result_extras(result)
    call_event = HistoryEntryAddedEvent if live_call is None else HistoryEntryCompletedEvent
    return [
        call_event(
            entry=ToolCallHistoryEntry(
                id=call_entry_id,
                index=call_index,
                turn_id=turn_id,
                generation_status="complete",
                created_at=emitted_at if live_call is None else live_call.created_at,
                updated_at=emitted_at,
                tool_call_id=call_id,
                tool_kind=tool_kind,
                name=name,
                arguments=arguments,
            )
        ),
        HistoryEntryAddedEvent(
            entry=ToolResultHistoryEntry(
                id=result_entry_id,
                index=result_index,
                turn_id=turn_id,
                generation_status="complete",
                created_at=emitted_at,
                updated_at=emitted_at,
                tool_call_id=call_id,
                name=name,
                result=public_result,
                error=error,
                content=content,
                meta=meta,
            )
        ),
    ]


def build_public_tool_result(
    result: ToolSuccessResult | ToolFailureResult,
) -> tuple[JsonValue, ProtocolError | None]:
    """The public `result` and `error` of a tool result entry, for a final or a partial result."""

    if isinstance(result, ToolSuccessResult):
        public_result: JsonValue = (
            result.structured_content
            if "structured_content" in result.model_fields_set
            else _build_public_content_json(result.content)
        )
        error = None
    elif isinstance(result, ToolFailureResult):
        # Keep a failure's output: it shows why the tool failed.
        public_result = result.structured_content
        error = _build_public_error(result.error)
    else:
        raise TypeError(f"unsupported Harness tool result: {result!r}")
    return public_result, error


def _build_public_tool_result_extras(
    result: ToolSuccessResult | ToolFailureResult,
) -> tuple[list[session_content.ContentBlock] | None, dict[str, JsonValue] | None]:
    """Content blocks that ``result`` does not already show, and public result ``_meta``."""

    # A string result is read as its one text block, so that block would only repeat it.
    holds_content = isinstance(result, ToolSuccessResult) and (
        "structured_content" not in result.model_fields_set
        or (
            isinstance(result.structured_content, str)
            and result.content == [core_protocol.TextContentBlock(text=result.structured_content)]
        )
    )
    content = to_session_content(result.content) if result.content and not holds_content else None
    meta = {
        key: value for key, value in (result.meta or {}).items() if not is_runtime_meta_key(key)
    }
    return content, meta or None


def _build_tool_discovery_notice(
    state: RuntimeSessionState,
    observation: ToolDiscoveryFinishedObservation,
    emitted_at: int,
) -> HistoryEntryAddedEvent:
    """Record safe discovery summary data without exposing model-private inputs."""

    entry_id = f"history:{observation.turn_id}:tool-discovery:{observation.call_id}"
    _append_turn_entry(state, observation.turn_id, entry_id)
    return HistoryEntryAddedEvent(
        entry=NoticeHistoryEntry(
            id=entry_id,
            index=_allocate_history_index(state),
            turn_id=observation.turn_id,
            generation_status="complete",
            created_at=emitted_at,
            updated_at=emitted_at,
            level="info",
            notice_kind="tool_discovery",
            message="Searched for relevant tools",
            details={
                "mode": observation.summary.kind,
                "tool_count": observation.summary.tool_count,
                "connector_notice_count": observation.summary.connector_notice_count,
            },
        )
    )


def _build_warning_notice(
    state: RuntimeSessionState,
    observation: WarningObservation,
    emitted_at: int,
) -> HistoryEntryAddedEvent:
    """Show a Core warning as a warning notice, whatever its code.

    The code and Core's structured facts ride in `details`, so a client can tell
    the warnings apart without the Runtime knowing each one.
    """

    index = _allocate_history_index(state)
    turn_id = observation.turn_id
    entry_id = (
        f"history:{turn_id or state.session_id}:warning:"
        f"{state.event_producer.counted_id_part(index)}"
    )
    active_turn = state.event_producer.active_turn
    if turn_id is not None and active_turn is not None and active_turn.turn_id == turn_id:
        active_turn.history_entry_ids.append(entry_id)
    return HistoryEntryAddedEvent(
        entry=NoticeHistoryEntry(
            id=entry_id,
            index=index,
            turn_id=turn_id,
            generation_status="complete",
            created_at=emitted_at,
            updated_at=emitted_at,
            level="warning",
            message=observation.message,
            details={"code": observation.code, "details": observation.details},
        )
    )


def _complete_abandoned_tool_result_entries(
    state: RuntimeSessionState,
    turn_id: str,
    error: core_protocol.ProtocolError,
    emitted_at: int,
) -> list[HistoryEntryCompletedEvent]:
    """Complete, with ``error``, the result entries of the turn's tools that Core abandoned."""

    events: list[HistoryEntryCompletedEvent] = []
    for abandonment in state.abandonment_outbox:
        action = abandonment.pending.action
        if (
            isinstance(action, RuntimeBuiltinToolCallAction | ProvidedToolCallAction)
            and action.turn_id == turn_id
        ):
            event = _complete_abandoned_tool_result_entry(state, action, emitted_at, error)
            if event is not None:
                events.append(event)
    return events


def _complete_failed_turn_tool_result_entries(
    state: RuntimeSessionState,
    observation: TurnFailedObservation,
    emitted_at: int,
) -> list[HistoryEntryCompletedEvent]:
    """Complete, with the turn's error, the result entries of its tools still open.

    One is the tool that failed the turn with `fail_turn`: its result is the turn's error.
    """

    events: list[HistoryEntryCompletedEvent] = []
    for action_id, opened in list(state.event_producer.open_entries.items()):
        if (
            not isinstance(opened, OpenToolResultEntry)
            or opened.turn_id != observation.turn_id
            or opened.call_id is None
        ):
            continue
        del state.event_producer.open_entries[action_id]
        events.append(
            _completed_tool_result_entry(opened, opened.call_id, emitted_at, observation.error)
        )
    return events


def _complete_abandoned_tool_result_entry(
    state: RuntimeSessionState,
    action: RuntimeBuiltinToolCallAction | ProvidedToolCallAction,
    emitted_at: int,
    error: core_protocol.ProtocolError,
) -> HistoryEntryCompletedEvent | None:
    opened = state.event_producer.open_entries.pop(action.action_id, None)
    if not isinstance(opened, OpenToolResultEntry):
        return None
    return _completed_tool_result_entry(opened, action.call_id, emitted_at, error)


def _completed_tool_result_entry(
    opened: OpenToolResultEntry,
    call_id: str,
    emitted_at: int,
    error: core_protocol.ProtocolError,
) -> HistoryEntryCompletedEvent:
    return HistoryEntryCompletedEvent(
        entry=ToolResultHistoryEntry(
            id=opened.entry_id,
            index=opened.entry_index,
            turn_id=opened.turn_id,
            generation_status="complete",
            created_at=opened.created_at,
            updated_at=emitted_at,
            tool_call_id=call_id,
            name=opened.tool_name,
            error=_build_public_error(error),
            annotations=opened.annotations,
        )
    )


def _running_tool_annotations(
    state: RuntimeSessionState,
    pending: PendingHostAction,
) -> dict[str, JsonValue]:
    action = pending.action
    if not isinstance(action, ProvidedToolCallAction):
        return {}
    materialization = state.capability_materializations.get(pending.capability_revision)
    if materialization is None:
        return {}
    route = materialization.provided_tool_route(action.call.group_name, action.call.tool_name)
    if route is None:
        return {}
    return dict(route.running_annotations)


def _build_turn_terminated_events(
    state: RuntimeSessionState,
    turn_id: str,
    termination: CompletedTermination | CancelledTermination | FailedTermination,
    emitted_at: int,
    inspection: core_protocol.SessionInspection,
) -> list[SessionEvent]:
    """Validate and close the active Turn, with its final usage, then return the Session to
    waiting.
    """

    active_turn = state.event_producer.active_turn
    if active_turn is None or active_turn.turn_id != turn_id:
        raise RuntimeError(f"Core terminated unknown active turn {turn_id!r}")
    # While the Turn is still active: a call it never dispatched gets its cancelled result.
    closed_calls = [
        _close_live_tool_call_entry(state, opened.call_id, emitted_at)
        for opened in list(state.event_producer.open_entries.values())
        if isinstance(opened, OpenToolCallEntry) and opened.turn_id == turn_id
    ]
    turn = TurnState(
        id=turn_id,
        status="terminated",
        started_at=active_turn.started_at,
        completed_at=emitted_at,
        history_entry_ids=list(active_turn.history_entry_ids),
        termination=termination,
        usage=_final_turn_usage(state, turn_id, inspection),
    )
    state.event_producer.active_turn = None
    return [
        *(event for events in closed_calls for event in events),
        TurnTerminatedEvent(turn=turn),
        _build_session_updated_event(state, "waiting", emitted_at),
    ]


def _build_running_turn(state: RuntimeSessionState) -> TurnState:
    active_turn = state.event_producer.active_turn
    if active_turn is None:
        raise RuntimeError("Session event producer has no active turn")
    return TurnState(
        id=active_turn.turn_id,
        status="running",
        started_at=active_turn.started_at,
        history_entry_ids=list(active_turn.history_entry_ids),
        usage=active_turn.usage,
    )


def _build_session_updated_event(
    state: RuntimeSessionState,
    status: SessionStatus,
    emitted_at: int,
) -> SessionUpdatedEvent:
    return SessionUpdatedEvent(
        session=Session(
            id=state.session_id,
            root_session_id=state.root_session_id,
            parent_session_id=state.parent_session_id,
            preview=state.event_producer.session_preview,
            status=status,
            created_at=state.event_producer.session_created_at,
            updated_at=emitted_at,
        )
    )


def _append_turn_entry(state: RuntimeSessionState, turn_id: str, entry_id: str) -> None:
    """Attach a new history entry to the matching active Turn."""

    active_turn = state.event_producer.active_turn
    if active_turn is None or active_turn.turn_id != turn_id:
        raise RuntimeError(f"cannot attach history to inactive turn {turn_id!r}")
    active_turn.history_entry_ids.append(entry_id)


def _allocate_history_index(state: RuntimeSessionState) -> int:
    """Reserve the next index without overlapping an in-flight completion."""

    producer = state.event_producer

    # Skip every index an in-flight completion may still claim.
    reserved_completion_end = max(
        (
            completion.base_index + MAX_COMPLETION_HISTORY_ENTRIES
            for completion in producer.completion_events.values()
        ),
        default=producer.next_history_index,
    )
    index = max(producer.next_history_index, reserved_completion_end)
    producer.next_history_index = index + 1
    return index


def _build_public_content_json(content: Sequence[core_protocol.ContentBlock]) -> list[JsonValue]:
    return [block.model_dump(mode="json") for block in to_session_content(content)]


def _build_public_error(error: core_protocol.ProtocolError) -> ProtocolError:
    return ProtocolError(
        message=error.message,
        code=error.code,
        retryable=error.retryable,
        details=error.details,
    )


def _interruption_cause(state: RuntimeSessionState, turn_id: str) -> CancelledCause | None:
    """Why the Session's end interrupted `turn_id`, recorded before its public end."""
    outcome = state.terminal_turns.get(turn_id)
    return outcome.cause if isinstance(outcome, InterruptedRuntimeTurn) else None


def build_turn_termination(outcome: RuntimeTurnOutcome) -> Termination:
    """Use the same public outcome representation for history and agent input."""
    if isinstance(outcome, CompletedRuntimeTurn):
        return CompletedTermination(
            output=_build_public_content_json(
                core_protocol.ContentBlocksAdapter.validate_python(outcome.output)
            ),
            stop_reason=outcome.stop_reason,
        )
    if isinstance(outcome, FailedRuntimeTurn):
        return FailedTermination(error=_build_public_error(outcome.error))
    return _build_cancelled_termination(
        outcome.reason,
        core_protocol.ContentBlocksAdapter.validate_python(outcome.output),
        cause=outcome.cause,
    )


def _build_cancelled_termination(
    reason: str | None,
    output: Sequence[core_protocol.ContentBlock],
    *,
    cause: CancelledCause | None,
) -> CancelledTermination:
    """A cancelled Turn's output is its latest assistant message; none leaves it unset."""
    if not output:
        return CancelledTermination(reason=reason, cause=cause)
    return CancelledTermination(
        reason=reason, cause=cause, output=_build_public_content_json(output)
    )


__all__ = [
    "SessionRelocation",
    "append_event_batch",
    "build_model_change_checkpoint_event",
    "build_relocation_checkpoint_event",
    "RESUMED_TURN_CHECKPOINT_MESSAGE",
    "build_resume_checkpoint_event",
    "build_rewind_events",
    "build_public_tool_result",
    "build_session_notice_event",
    "build_turn_termination",
    "committed_token_usage",
    "project_held_input",
    "project_transition",
    "publish_usage_change",
]
