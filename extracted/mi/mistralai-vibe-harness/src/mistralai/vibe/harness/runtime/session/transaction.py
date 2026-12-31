"""Atomic Core transition and Runtime-state commit boundary.

`SessionTransaction` owns the mutable native Core handle and the last committed
`RuntimeSessionState`. It promotes a candidate only after `SessionJournal.save()`
succeeds; otherwise it reconstructs Core from the previous checkpoint.
"""

import asyncio
import hashlib
import json
from collections import Counter, deque
from collections.abc import Callable, Coroutine, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from enum import StrEnum
from itertools import chain
from typing import Literal, Self, assert_never
from uuid import NAMESPACE_OID, UUID, uuid5

from pydantic import JsonValue, TypeAdapter

from ...agent_messages import AgentResultInput, AgentSessionEndedInput
from ...app_server.session import SessionTokenUsage
from ...app_server.session.models.events import HistoryEntryAddedEvent
from ...app_server.session.models.history import HistoryEntry
from ...core import protocol as core_protocol
from ...core._native import HarnessSession
from ...session_values import CancelledCause, ForkedContext, SubagentContext
from ..agents.child_operations.state import (
    ChildOperationPreparation,
    record_agent_mutation,
    record_child_result,
    record_child_session_end,
    retain_child_preparation,
    settle_child_operation_abandonment,
    stage_child_operation_result,
)
from ..agents.models import (
    AgentMutationPhase,
    AgentResultDeliveryOutcome,
    FailedChild,
    IdleChild,
    ProvisioningChild,
    RunningChild,
)
from ..capabilities.callbacks import tool_kind_from_revisions
from ..capabilities.mcp_annotations import provided_tool_connector_id
from ..capabilities.models import HookNotice, SessionMaterialization
from ..capabilities.plugins.mistral_connectors import REQUEST_SIGN_IN_TOOL
from ..completion.history_metrics import ReconcileOutcome, record_reconcile
from ..completion.profile import CompletionWarning
from ..completion.state import CompletionCatalogueSnapshot, CompletionHistoryMode
from ..configuration import held_to_image_limit
from ..errors import HarnessCommandRejectedError, RuntimeCommitError
from ..genai import (
    GenAIAgentOperation,
    GenAICoreToolOperation,
    GenAIToolOperation,
    GenAITraceParent,
    ToolApprovalResolution,
    ToolCategory,
    ToolOperationCancelled,
    ToolOperationCompleted,
    ToolOperationFailed,
    ToolOperationNotRun,
    ToolOperationOutcome,
    derive_span_id,
    tool_call_identity,
)
from ..logging import get_logger
from ..model import keep_unknown_fields, without_unknown_fields
from ..processes import (
    DELIVERED_PROCESS_RECORD_LIMIT,
    ProcessStateUpdate,
    apply_process_state_update,
    build_abandoned_process_start,
)
from ..turn_failures import UNUSABLE_REPLY_REASON
from .actions.materialization import (
    HistoryPlanningMode,
    build_pending_action,
    build_pending_actions,
    genai_not_run_tool_operation,
    publish_completion_failure,
    tool_call_revisions,
)
from .actions.models import ActionAbandonmentResult, ActionExecutionResult
from .agent_results import enqueue_terminal_result, prune_terminal_outcomes, settle_terminal_result
from .background_processes import (
    append_background_processes_update,
    public_background_processes,
)
from .commands import SessionCommandRejected, SessionCommandResult, TurnLineage
from .continuation import SessionContinuation
from .definition import SessionDefinition
from .events.production import (
    SessionRelocation,
    append_event_batch,
    build_app_tool_call_checkpoint_event,
    build_hook_run_checkpoint_event,
    build_model_change_checkpoint_event,
    build_plugins_change_checkpoint_event,
    build_relocation_checkpoint_event,
    build_resume_checkpoint_event,
    build_rewind_events,
    build_session_notice_event,
    committed_token_usage,
    project_held_input,
    project_transition,
    publish_usage_change,
)
from .events.state import CompletionEventState, PublicAgentMessage, PublicInputMessage
from .hook_runs import HookRun
from .intake import PendingSessionCommand, SessionCommandQueueFullError, SessionIntakeLimits
from .journal import SessionJournal
from .model_wait import is_model_wait
from .notices import (
    IDLE_START_BUDGET_NOTICE,
    IDLE_START_HELD_NOTICE,
    append_completion_warning_notices,
    append_error_notices_once,
    append_warning_notices_once,
    capability_context_to_deliver,
    holds_images,
    notice_held_idle_start,
    notice_idle_start_budget,
    record_capability_context_delivered,
    replace_capability_notices,
    requeue_capability_notices,
    warn_when_history_images_are_replaced,
    warn_when_images_are_replaced,
)
from .processes import (
    build_rewind_background_process_notification,
    build_stopped_background_process_notification,
    build_terminal_notification,
)
from .program_round_metrics import program_rounds_cut, record_program_rounds_cut
from .rewind import ConversationCut, RewindPlan, locate_cut, not_in_model_context
from .state import (
    ChildHold,
    CompletedRuntimeTurn,
    EventProducerState,
    FailedRuntimeTurn,
    FailedSourceProbeBackoff,
    InterruptedRuntimeTurn,
    PendingAction,
    PendingActionAbandonment,
    PendingCoreCommand,
    PendingHostAction,
    PendingInput,
    PendingLLMAction,
    PendingNotificationInput,
    RuntimeSessionState,
    pending_input_events,
)
from .warning_log import log_core_warnings

_SUBAGENT_CONTEXT: TypeAdapter[SubagentContext] = TypeAdapter(SubagentContext)

logger = get_logger(__name__)

type IdleStartKind = Literal["automatic", "controller"]
"""Who starts a Turn: the Runtime on its own, or a controller (the client, or the parent)."""

type IdleStartHold = Literal["stop", "budget"]
"""Why a Turn the Runtime would start on its own waits: a controller's stop holds it, or the
agent has started as many Turns on its own as the operator allows since its controller's last
input."""

RESUMED_TURN_NOTE = (
    "The process restarted while this Turn was running, and the Turn was resumed: "
    "a request or tool call cut off by the restart may have been sent or run again, "
    "or left incomplete. Inspect the current state before repeating actions."
)


def _waiting_for_running_child(state: RuntimeSessionState) -> bool:
    return (
        bool(state.pending_actions)
        and state.pending_command is None
        and all(is_model_wait(p) for p in state.pending_actions)
        and any(isinstance(c, ProvisioningChild | RunningChild) for c in state.children.values())
    )


class CommandReceiptRetention(StrEnum):
    """Define when a committed command receipt can be removed."""

    RECENT = "recent"
    SOURCE_ACKNOWLEDGED = "source_acknowledged"
    INTAKE_ACKNOWLEDGED = "intake_acknowledged"


@dataclass(frozen=True, slots=True)
class CommandReceiptCommit:
    key: str
    result: SessionCommandResult
    retention: CommandReceiptRetention = CommandReceiptRetention.RECENT


class SessionTransaction:
    """Apply Core commands and atomically promote their recoverable state."""

    def __init__(
        self,
        *,
        state: RuntimeSessionState,
        core: HarnessSession,
        journal: SessionJournal,
        intake_limits: SessionIntakeLimits,
        deliver_agent_results: bool = False,
        report_processes: bool = False,
    ) -> None:
        self._state = state
        self._core = core
        self._has_pending_model_input = core_protocol.SessionInspection.model_validate_json(
            core.inspect()
        ).has_pending_model_input
        self._journal = journal
        self._intake_limits = intake_limits
        self._deliver_agent_results = deliver_agent_results
        # Whether process records get a start time and changes queue the public list event.
        self._report_processes = report_processes
        self._completion_history_mode = CompletionHistoryMode.OFF
        # True while the kept head's revision belongs to the pre-restore Core and must be
        # reconciled by prefix digest on the first post-restore ModelMessageReplace.
        self._completion_history_needs_reconcile = False
        # Carried pre-restore LLM actions cannot promote a completion history head after restore.
        self._pre_restore_llm_action_ids: set[str] = set()
        self._next_core_input_id = 1
        self._ended_turn_times: dict[str, tuple[int, int]] = {}
        self._ended_turn_lineages: dict[str, TurnLineage | None] = {}
        self._unrun_tool_calls: dict[str, ToolOperationNotRun] = {}
        self._pending_commands_revision = 0
        # The commands each recent revision added and removed, oldest first.
        self._pending_command_changes: deque[
            tuple[int, tuple[PendingSessionCommand, ...], tuple[PendingSessionCommand, ...]]
        ] = deque(maxlen=_PENDING_COMMAND_CHANGES_KEPT)
        self._closed = False
        # Whether the saved state still holds a batch published since: dropping one is not saved.
        self._published_unsaved = False

    @classmethod
    async def open(
        cls,
        *,
        base_config: core_protocol.HarnessConfig,
        effective_config: core_protocol.HarnessConfig,
        initial_history: list[core_protocol.Message],
        initial_history_entry_count: int,
        initial_history_entries: Sequence[HistoryEntry] = (),
        initial_preview: str = "",
        conversation: core_protocol.ConversationSeed | None = None,
        journal: SessionJournal,
        created_at_unix_ms: int,
        restored_state: RuntimeSessionState | None,
        capability_materializations: dict[int, SessionMaterialization],
        process_limit: int,
        report_processes: bool = False,
        session_inputs: dict[str, JsonValue] | None = None,
        intake_limits: SessionIntakeLimits,
        root_session_id: str,
        parent_session_id: str | None = None,
        agent_definition: SessionDefinition | None = None,
        deliver_agent_results: bool = False,
        completion_catalogue: CompletionCatalogueSnapshot | None = None,
        completion_warnings: tuple[CompletionWarning, ...] = (),
        checkpoint_config: core_protocol.HarnessConfig | None = None,
        stream_idle_timeout_seconds: float | None = None,
        continuation: SessionContinuation | None = None,
        start_instructions: Sequence[
            tuple[core_protocol.InstructionsUpsertEvent, core_protocol.DeterminismContext]
        ] = (),
    ) -> "SessionTransaction":
        """Create or restore one complete Session aggregate.

        A new Session applies `start_instructions` before its first save, in one commit, so
        a refused one leaves no Session in the journal. A restore ignores them: Core's
        checkpoint holds the live instructions.

        A restore keeps the saved catalogue snapshot unless a new one is given, and
        shows no completion warnings: the created Session already showed them. It
        does warn again when a model without image input meets images in the
        context. Core moves a restored Session from `checkpoint_config`, the
        configuration its checkpoint was taken under, by the rule a reconfiguration
        applies: new model facts reset the estimate correction, and are refused when
        the saved context cannot continue under them; a move that clears Core's context
        measurement publishes the changed usage. A new Session records
        `stream_idle_timeout_seconds`, the limit its Host resolved; a restore keeps the
        saved one.

        A new Session starts with `initial_preview`, the preview of the history it starts with.
        A restore keeps its own.

        A new Session publishes `initial_history_entries`, the public entries of the history
        it starts with, as its first event batch, in the commit that first saves it, so a
        restore never publishes them again. Their indexes are below
        `initial_history_entry_count`. A Host that shows that history itself passes none.

        A new Session that continues one an earlier Runtime already published events
        for takes a `continuation`. Its id epoch sets the batch and history ids it counts
        from zero apart from the earlier ones; `effective_config` carries the same value as
        its `action_id_namespace`. Its shown notices are not added to history again. Its
        usage is the usage Core counts on from, and counts as published, so the new
        Session publishes usage once Core's differs from it. A restore ignores it.
        """

        state = restored_state
        if state is None:
            starting_usage = continuation.usage if continuation is not None else None
            core = HarnessSession.create(
                effective_config.core_json(),
                json.dumps(
                    [
                        message.model_dump(by_alias=True, exclude_none=True)
                        for message in initial_history
                    ]
                ),
                conversation.model_dump_json(by_alias=True) if conversation is not None else None,
                _core_token_usage_json(starting_usage),
            )
            state = RuntimeSessionState(
                session_id=effective_config.task_id,
                root_session_id=root_session_id,
                parent_session_id=parent_session_id,
                base_config=base_config,
                config=effective_config,
                core_checkpoint=core.checkpoint(),
                session_inputs=dict(session_inputs) if session_inputs is not None else {},
                event_producer=EventProducerState(
                    session_created_at=created_at_unix_ms,
                    id_epoch=continuation.id_epoch if continuation is not None else None,
                    next_history_index=initial_history_entry_count,
                    usage=starting_usage,
                    session_preview=initial_preview,
                ),
                capability_materializations=capability_materializations,
                had_stdio_mcp_source=any(
                    materialization.stdio_sources()
                    for materialization in capability_materializations.values()
                ),
                process_limit=process_limit,
                agent_definitions={0: agent_definition} if agent_definition is not None else {},
                completion_catalogue=completion_catalogue,
                stream_idle_timeout_seconds=stream_idle_timeout_seconds,
                # A continuation starts with no hold and no automatic Turns, with new
                # `idle_starts`, so it shows its own notices for them.
                shown_notices=[
                    key
                    for key in (continuation.shown_notices if continuation is not None else ())
                    if key not in (IDLE_START_HELD_NOTICE, IDLE_START_BUDGET_NOTICE)
                ],
            )
            if initial_history_entries:
                append_event_batch(
                    state,
                    [HistoryEntryAddedEvent(entry=entry) for entry in initial_history_entries],
                    emitted_at=created_at_unix_ms,
                )
            replace_capability_notices(
                state,
                capability_materializations.get(state.active_capability_revision),
                emitted_at=created_at_unix_ms,
            )
            append_completion_warning_notices(
                state, completion_warnings, emitted_at=created_at_unix_ms
            )
            warn_when_history_images_are_replaced(state, core, emitted_at=created_at_unix_ms)
            if start_instructions:
                transaction = cls(
                    state=state,
                    core=core,
                    journal=journal,
                    intake_limits=intake_limits,
                    deliver_agent_results=deliver_agent_results,
                    report_processes=report_processes,
                )
                try:
                    await transaction.apply_many(list(start_instructions))
                except BaseException:
                    transaction.close()
                    raise
                return transaction
            try:
                await journal.save(state)
            except Exception as error:
                core.close()
                raise RuntimeCommitError(str(error)) from error
        else:
            if state.session_id != effective_config.task_id:
                raise ValueError("journal Session identity does not match requested Harness config")
            if (
                state.root_session_id != root_session_id
                or state.parent_session_id != parent_session_id
            ):
                raise ValueError("journal Session lineage does not match requested Host topology")
            core = HarnessSession.restore(
                effective_config.core_json(),
                state.core_checkpoint,
                moved_from_json=_moved_from_context_json(checkpoint_config),
            )
        transaction = cls(
            state=state,
            core=core,
            journal=journal,
            intake_limits=intake_limits,
            deliver_agent_results=deliver_agent_results,
            report_processes=report_processes,
        )
        restored = state.copy_for_commit()
        restored.base_config = base_config
        restored.config = effective_config
        if restored_state is not None:
            restored_inspection = transaction.inspection
            saved_config = (
                checkpoint_config if checkpoint_config is not None else restored_state.config
            )
            # The summarizer instruction is recompiled, not journaled. It never
            # changes the agent message prefix retained by completion history.
            saved_settings = saved_config.settings.model_copy(
                update={"route_instruction": effective_config.settings.route_instruction}
            )
            can_keep_history = effective_config == saved_config.model_copy(
                update={"settings": saved_settings}
            )
            head = restored.completion_history
            if head is not None:
                drop_outcome: ReconcileOutcome | None = None
                if not can_keep_history:
                    drop_outcome = "config_changed"
                elif head.prefix is None:
                    drop_outcome = "missing_metadata"
                if drop_outcome is None:
                    # Only CompletionHistoryMode.ON persists a head; stage_action_result clears it
                    # for any other mode.
                    transaction._completion_history_mode = CompletionHistoryMode.ON
                    transaction._completion_history_needs_reconcile = True
                else:
                    restored.completion_history = None
                    record_reconcile(drop_outcome)
                    logger.info(
                        "Completion history head cleared on restore",
                        outcome=drop_outcome,
                        head_message_count=(
                            head.prefix.message_count if head.prefix is not None else None
                        ),
                        restored_message_count=restored_inspection.message_count,
                    )
            if (
                restored.pending_command is not None
                and restored.pending_command.completion_history is not None
            ):
                restored.pending_command = restored.pending_command.model_copy(
                    update={"completion_history": None}
                )
            if not can_keep_history:
                _clear_pending_history_plans(restored, restored_inspection)
            transaction._pre_restore_llm_action_ids = {
                pending.action.action_id
                for pending in restored.pending_actions
                if isinstance(pending, PendingLLMAction) and pending.completion_history is not None
            }
            transaction._next_core_input_id = _rebuild_model_call_requests(
                restored, core, time_unix_ms=created_at_unix_ms
            )
        restored.core_checkpoint = core.checkpoint()
        if completion_catalogue is not None:
            restored.completion_catalogue = completion_catalogue
        if restored_state is not None:
            # A new Session already warned above.
            warn_when_history_images_are_replaced(restored, core, emitted_at=created_at_unix_ms)
            publish_usage_change(
                restored,
                core_protocol.SessionInspection.model_validate_json(core.inspect()),
                created_at_unix_ms,
            )
        _prune_command_receipts(restored, recent_limit=intake_limits.recent_results)

        if restored.sign_in_refusals:
            active_turn_id = transaction.inspection.active_turn_id
            restored.sign_in_refusals = {
                turn_id: sources
                for turn_id, sources in restored.sign_in_refusals.items()
                if turn_id == active_turn_id
            }

        if restored != state:
            try:
                await transaction._save(restored)
            except BaseException:
                transaction.close()
                raise
        return transaction

    @property
    def committed_state(self) -> RuntimeSessionState:
        """Return transaction-owned state for trusted read-only orchestration."""

        return self._state

    @property
    def pending_commands_revision(self) -> int:
        """Changes with each commit that adds or removes a pending command, and only then."""

        return self._pending_commands_revision

    def pending_command_changes_since(
        self, revision: int
    ) -> list[tuple[tuple[PendingSessionCommand, ...], tuple[PendingSessionCommand, ...]]] | None:
        """The commands added and removed since `revision`, in order; None once forgotten."""
        if revision == self._pending_commands_revision:
            return []
        changes = [
            (added, removed)
            for changed, added, removed in self._pending_command_changes
            if changed > revision
        ]
        if len(changes) != self._pending_commands_revision - revision:
            return None
        return changes

    def _record_pending_command_change(
        self,
        added: tuple[PendingSessionCommand, ...],
        removed: tuple[PendingSessionCommand, ...],
    ) -> None:
        self._pending_commands_revision += 1
        self._pending_command_changes.append((self._pending_commands_revision, added, removed))

    def build_state_snapshot(self) -> RuntimeSessionState:
        """Copy committed state with `copy_for_snapshot`, within one Workflow task's time budget."""

        return self._state.copy_for_snapshot()

    def export_conversation(self, context: SubagentContext) -> core_protocol.ConversationSeed:
        return core_protocol.ConversationSeed.model_validate_json(
            self.export_conversation_json(context)
        )

    def export_conversation_json(self, context: SubagentContext) -> str:
        """The conversation ``export_conversation`` reads, as the JSON Core exports it."""
        return self._core.export_conversation(_SUBAGENT_CONTEXT.dump_json(context).decode())

    @property
    def inspection(self) -> core_protocol.SessionInspection:
        self._ensure_open()
        # Automatic model-context compaction remains part of an active Turn, so Core reports
        # it as running. A manual compaction runs between Turns and reports `compacting`.
        return core_protocol.SessionInspection.model_validate_json(self._core.inspect())

    def offers_tool_discovery(self) -> bool:
        """Whether the model's tool list offers `search_tool_functions` under the current tools."""
        self._ensure_open()
        return self._core.offers_tool_discovery()

    def _apply_to_core(
        self, payload: core_protocol.HarnessInput, rounds_cut: Counter[str]
    ) -> core_protocol.ApplyResult:
        """Apply one input to Core, adding the program rounds it cut to ``rounds_cut``.

        ``rounds_cut`` is the commit's tally, which the caller records once the commit saves
        (``record_program_rounds_cut``), so a rolled-back commit does not count its rounds.

        Under a round limit (``settings.tools.programmatic.max_round_ms``, which the Workflows
        host sets), Core keys the Host step on the input's determinism time: inputs with the time
        of the input before them share one round deadline.
        """
        raw = payload.model_dump_json(exclude_none=False, by_alias=True)
        result = core_protocol.parse_apply_result(self._core.apply(raw))
        rounds_cut.update(program_rounds_cut(result))
        return result

    @property
    def ended_turn_times(self) -> Mapping[str, tuple[int, int]]:
        """Each Turn the latest commit ended, with its start and end Unix milliseconds."""
        return self._ended_turn_times

    @property
    def ended_turn_lineages(self) -> Mapping[str, TurnLineage | None]:
        """Each Turn the latest commit ended, with its lineage: None when unknown."""
        return self._ended_turn_lineages

    @property
    def unrun_tool_calls(self) -> Mapping[str, ToolOperationNotRun]:
        """Each traced tool call the latest commit settled without running it, by the Action
        id of the observation that settled it: its committed result, or its abandoned
        pre-tool Hook or approval."""
        return self._unrun_tool_calls

    @property
    def has_pending_model_input(self) -> bool:
        """Read committed input only; Core may be ahead while journal.save awaits.

        Input the Runtime holds for the next Turn is not here: no running Turn reads it.
        """
        return self._has_pending_model_input

    async def apply(
        self,
        command: core_protocol.Event,
        determinism: core_protocol.DeterminismContext,
        *,
        consumed_action_id: str | None = None,
        command_receipt: CommandReceiptCommit | None = None,
        consume_capability_context_messages: bool = False,
        public_user_message: PublicInputMessage | None = None,
    ) -> core_protocol.SessionTransition:
        """Apply one command and commit its checkpoint, Actions, and events together."""

        transitions = await self.apply_many(
            [(command, determinism)],
            consumed_action_id=consumed_action_id,
            command_receipt=command_receipt,
            consume_capability_context_messages=consume_capability_context_messages,
            public_user_message=public_user_message,
        )
        return transitions[-1]

    async def apply_many(
        self,
        inputs: list[tuple[core_protocol.Event, core_protocol.DeterminismContext]],
        *,
        consumed_action_id: str | None = None,
        command_receipt: CommandReceiptCommit | None = None,
        consume_capability_context_messages: bool = False,
        public_user_message: PublicInputMessage | None = None,
        admitted_turn_id: str | None = None,
        admitted_turn_genai_parent: GenAITraceParent | None = None,
        admitted_turn_lineage: TurnLineage | Literal["own_root", "unknown"] = "own_root",
        parent_interruption_id: UUID | None = None,
        interruption_cause: CancelledCause | None = None,
        received_child_result: AgentResultInput | None = None,
        received_parent_interruption_id: UUID | None = None,
        ended_child_session: AgentSessionEndedInput | None = None,
        live_completions: Mapping[str, CompletionEventState] | None = None,
        consume_pending_inputs: bool = False,
        idle_start: IdleStartKind | None = None,
        hold_after_stop: str | None = None,
    ) -> list[core_protocol.SessionTransition]:
        """Apply related Core commands and commit their aggregate state once.

        With `consume_pending_inputs`, `inputs` start a Turn and begin with
        `pending_input_events` of the committed pending inputs, which this commit removes.
        A held input Core refuses now,
        such as a notification over limits lowered since it was held, is dropped with a log,
        and the Turn starts without it: kept, it would fail every Turn start.

        `idle_start` names who starts or steers a Turn in this commit: the Runtime on its own,
        or a controller, whose Turn or steer lifts a stop's hold. `hold_after_stop` names a
        controller's stop under `SubagentPolicy.hold_after_stop`: the Runtime starts no Turn
        on its own until a controller's next one, and tells each child to hold too.

        `admitted_turn_genai_parent` binds the admitted Turn to its GenAI trace. The Turn's
        agent operation identity is derived from durable ids, so it survives retries,
        restore, and Continue-As-New with the rest of state.

        `admitted_turn_lineage` is the admitted Turn's lineage among the Session Tree's Turns: the
        one its parent's task or message sent, ``"unknown"`` when that sent none. Any other
        admission, and a Turn that starts without one, is its own root: ``"own_root"``, the default.

        `parent_interruption_id` marks this Session's own interrupted Turn as caused by its
        parent. `received_parent_interruption_id` marks a received child result as caused by
        this Session's interruption of that child. `interruption_cause` names why the Session's
        end interrupted this Session's own Turn: a cancel or a Session limit.
        `ended_child_session` marks that child unavailable. `live_completions` is the live state
        of the model calls the Host streams, for an interrupt to close their entries as shown.
        """

        self._ensure_open()
        if not inputs:
            raise ValueError("at least one Core command is required")
        previous_state = self._state
        draft = previous_state.copy_for_commit()
        held_inputs = previous_state.pending_inputs if consume_pending_inputs else []
        if [command for command, _ in inputs[: len(held_inputs)]] != pending_input_events(
            held_inputs
        ):
            raise ValueError("a Turn start must begin with the held inputs it consumes")
        dropped_inputs: list[tuple[PendingInput, core_protocol.CommandRejection]] = []
        applied = 0
        # Counted once the commit saves: a rolled-back commit replays its rounds.
        rounds_cut: Counter[str] = Counter()
        held_notification_ids: frozenset[str] = frozenset()
        if consume_pending_inputs:
            held_notification_ids = frozenset(
                pending.notification.id
                for pending in draft.pending_inputs
                if isinstance(pending, PendingNotificationInput)
            )
            draft.pending_inputs = []
        if consume_capability_context_messages and public_user_message is None:
            raise ValueError("consuming capability context requires a public input message")
        if consume_capability_context_messages and public_user_message is not None:
            # Public history shows what the model was told, after the input it came with.
            public_user_message = public_user_message.model_copy(
                update={
                    "capability_context": capability_context_to_deliver(draft),
                }
            )
        transitions: list[core_protocol.SessionTransition] = []
        settled_core_tools: set[str] = set()
        unrun_tool_calls: dict[str, ToolOperationNotRun] = {}
        ended_turn_times: dict[str, tuple[int, int]] = {}
        ended_turn_lineages: dict[str, TurnLineage | None] = {}
        # Only applies while a restored head is still set (cleared when a new head promotes).
        reconcile_history = self._completion_history_needs_reconcile
        try:
            if admitted_turn_id is not None:
                # The Turn's latency and agent span count from this commit, before any context
                # sent first, so a `pre_agent_turn` Hook's wait counts too.
                draft.turn_started_at_unix_ms.setdefault(
                    admitted_turn_id, inputs[0][1].time_unix_ms
                )
                draft.turn_lineages.setdefault(
                    admitted_turn_id,
                    _admitted_lineage(admitted_turn_id, admitted_turn_lineage),
                )
            if admitted_turn_id is not None and admitted_turn_genai_parent is not None:
                draft.genai_agent_operations[admitted_turn_id] = GenAIAgentOperation(
                    parent=admitted_turn_genai_parent,
                    span_id=derive_span_id("agent", draft.session_id, admitted_turn_id),
                    started_at_unix_ms=inputs[0][1].time_unix_ms,
                )
            for index, (command, determinism) in enumerate(inputs):
                payload = core_protocol.HarnessInput(
                    input_id=self._next_core_input_id + applied,
                    determinism=determinism,
                    command=command,
                )
                result = self._apply_to_core(payload, rounds_cut)
                if isinstance(result, core_protocol.RejectedApplyResult):
                    if index >= len(held_inputs):
                        raise HarnessCommandRejectedError(result)
                    # Core left its state as it was; the Turn starts without this input.
                    dropped_inputs.append((held_inputs[index], result.rejection))
                    continue
                applied += 1
                if not isinstance(result, core_protocol.AcceptedApplyResult):
                    raise TypeError(f"unsupported apply result: {result!r}")
                _publish_completion_failures(result.transition)

                previous_actions = draft.pending_actions
                action_annotations: dict[str, JsonValue] = {}
                consumed_approval: ToolApprovalResolution | None = None
                hook_runs: list[HookRun] = []
                consumed_hook_start: tuple[str, int] | None = None
                command_cause = interruption_cause
                if consumed_action_id is not None and index == len(inputs) - 1:
                    pending_command = draft.pending_command
                    if pending_command is None or pending_command.action_id != consumed_action_id:
                        raise RuntimeError(
                            "consumed action does not match the pending Core command"
                        )
                    if pending_command.completion_events is not None:
                        draft.event_producer.completion_events[consumed_action_id] = (
                            pending_command.completion_events.model_copy(deep=True)
                        )
                    action_annotations[consumed_action_id] = pending_command.annotations
                    consumed_approval = pending_command.approval
                    hook_runs = pending_command.hook_runs
                    hook_started_at = draft.genai_staged_hook_starts.pop(consumed_action_id, None)
                    if hook_started_at is not None:
                        consumed_hook_start = (consumed_action_id, hook_started_at)
                    command_cause = command_cause or pending_command.interruption_cause
                    if (
                        pending_command.completion_history is not None
                        and consumed_action_id not in self._pre_restore_llm_action_ids
                    ):
                        draft.completion_history = pending_command.completion_history
                        reconcile_history = False
                    draft.pending_command = None
                    session_grant_key = pending_command.session_grant_key
                    if (
                        isinstance(command, core_protocol.ApprovalCompletedEvent)
                        and command.outcome == "approve"
                        and session_grant_key is not None
                        and session_grant_key not in draft.session_grants
                    ):
                        draft.session_grants.append(session_grant_key)
                _record_genai_agent_timing(
                    draft,
                    result.transition,
                    time_unix_ms=determinism.time_unix_ms,
                )
                _record_turn_timing(
                    draft,
                    result.transition,
                    time_unix_ms=determinism.time_unix_ms,
                    ended_turn_times=ended_turn_times,
                    ended_turn_lineages=ended_turn_lineages,
                )
                _record_genai_core_tool_starts(
                    draft,
                    command,
                    result.transition,
                    pending_actions=previous_actions,
                    time_unix_ms=determinism.time_unix_ms,
                )
                unrun_tool_calls.update(
                    _not_run_tool_calls(
                        draft,
                        result.transition,
                        previous_actions=previous_actions,
                        time_unix_ms=determinism.time_unix_ms,
                        consumed_hook_start=consumed_hook_start,
                    )
                )
                _update_genai_deferred_hook_starts(
                    draft,
                    result.transition,
                    previous_actions=previous_actions,
                    consumed_hook_start=consumed_hook_start,
                )
                _record_genai_agent_iteration(draft, result.transition)
                # After starts: Core can start and finish a call in one transition.
                settled_core_tools |= _record_genai_core_tool_ends(
                    draft,
                    result.transition,
                    time_unix_ms=determinism.time_unix_ms,
                )
                if self._completion_history_mode is not CompletionHistoryMode.ON:
                    history_planning: HistoryPlanningMode = "off"
                elif reconcile_history and draft.completion_history is not None:
                    history_planning = "reconcile"
                else:
                    history_planning = "active"
                draft.pending_actions = build_pending_actions(
                    draft,
                    result.transition,
                    time_unix_ms=determinism.time_unix_ms,
                    history_planning=history_planning,
                )
                if consumed_approval is not None and consumed_action_id is not None:
                    draft.pending_actions = _record_tool_approval(
                        draft.pending_actions,
                        previous_actions=previous_actions,
                        approval_action_id=consumed_action_id,
                        approval=consumed_approval,
                    )
                _record_action_abandonments(
                    draft,
                    previous_actions=previous_actions,
                    consumed_action_id=(consumed_action_id if index == len(inputs) - 1 else None),
                    report_processes=self._report_processes,
                )
                _record_background_process_notification(draft, command)
                _record_delivered_background_processes(
                    draft,
                    result.transition,
                    emitted_at=determinism.time_unix_ms,
                    report=self._report_processes,
                )
                _record_terminal_outcomes(
                    draft,
                    result.transition,
                    result_delivery_limits=self._intake_limits
                    if self._deliver_agent_results
                    else None,
                    parent_interruption_id=parent_interruption_id,
                    interruption_cause=command_cause,
                )
                project_transition(
                    draft,
                    result.transition,
                    determinism.time_unix_ms,
                    action_annotations=action_annotations,
                    hook_runs=hook_runs,
                    public_user_message=public_user_message,
                    settled_call_revisions=tool_call_revisions(previous_actions),
                    live_completions=live_completions,
                    previous_actions=previous_actions,
                    held_notification_ids=held_notification_ids,
                    inspection=self.inspection,
                    core=self._core,
                )
                draft.core_checkpoint = self._core.checkpoint()
                transitions.append(result.transition)
                if isinstance(command, core_protocol.UserMessageEvent) and holds_images(
                    command.content
                ):
                    warn_when_images_are_replaced(draft, emitted_at=determinism.time_unix_ms)
            _prune_genai_agent_operations(
                draft,
                _ended_turn_ids(transitions),
                active_turn_id=self.inspection.active_turn_id,
            )
            _prune_genai_core_tool_operations(draft, settled_core_tools)
            if command_receipt is not None:
                self._commit_command_receipt(draft, command_receipt)
            if consume_capability_context_messages:
                record_capability_context_delivered(draft)
            if admitted_turn_id is not None and admitted_turn_id not in draft.turns_to_drive:
                draft.turns_to_drive.append(admitted_turn_id)
            _record_idle_start(draft, idle_start, hold_after_stop=hold_after_stop)
            if received_child_result is not None:
                record_child_result(
                    draft,
                    received_child_result,
                    parent_interruption_id=received_parent_interruption_id,
                )
            if ended_child_session is not None:
                record_child_session_end(draft, ended_child_session)
            has_pending_model_input = self.inspection.has_pending_model_input
            await self._save(draft)
        except BaseException:
            self._restore_core(previous_state)
            raise
        self._has_pending_model_input = has_pending_model_input
        self._ended_turn_times = ended_turn_times
        self._ended_turn_lineages = ended_turn_lineages
        self._unrun_tool_calls = unrun_tool_calls
        self._next_core_input_id += applied
        record_program_rounds_cut(rounds_cut)
        self._completion_history_needs_reconcile = reconcile_history
        if self._pre_restore_llm_action_ids:
            self._pre_restore_llm_action_ids &= {
                pending.action.action_id for pending in self._state.pending_actions
            }
        log_core_warnings(transitions, session_id=self._state.session_id)
        for dropped, rejection in dropped_inputs:
            _log_dropped_held_input(self._state, dropped, rejection)
        return transitions

    async def hold_pending_inputs(
        self,
        inputs: list[PendingInput],
        *,
        emitted_at: int,
        command_receipt: CommandReceiptCommit | None = None,
        public_message: PublicAgentMessage | None = None,
        received_child_result: AgentResultInput | None = None,
        received_parent_interruption_id: UUID | None = None,
        ended_child_session: AgentSessionEndedInput | None = None,
        idle_start_hold: IdleStartHold | None = None,
        idle_start: IdleStartKind | None = None,
    ) -> None:
        """Keep input for the next Turn, which takes it when it starts; nothing enters Core.

        Public history shows a notification now, as when Core received it, and `public_message`
        names the agent input it carries; context stays private. A background process's end is
        marked submitted, so it is held once. Raises `SessionCommandQueueFullError` when the
        held input would exceed the Session's pending command limits, and
        `HarnessCommandRejectedError` when Core would refuse the held notifications, so the
        next Turn's start never fails on them.

        `idle_start_hold` says why the Turn this input would start on its own waits: public
        history tells the user, once per hold or spent budget. `idle_start` "controller" says
        the input is the controller's, which lifts this agent's hold and renews its budget even
        though it starts no Turn.
        """

        self._ensure_open()
        draft = self._state.copy_for_commit()
        _check_pending_input_capacity(draft.pending_inputs, inputs, self._intake_limits)
        if any(isinstance(item, PendingNotificationInput) for item in inputs):
            self._check_core_takes_notifications([*draft.pending_inputs, *inputs], emitted_at)
        draft.pending_inputs.extend(inputs)
        for pending in inputs:
            if not isinstance(pending, PendingNotificationInput):
                continue
            project_held_input(
                draft, pending.notification, emitted_at, public_message=public_message
            )
            _record_background_process_notification(
                draft, core_protocol.NotificationEvent(notification=pending.notification)
            )
        if command_receipt is not None:
            self._commit_command_receipt(draft, command_receipt)
        if received_child_result is not None:
            record_child_result(
                draft,
                received_child_result,
                parent_interruption_id=received_parent_interruption_id,
            )
        if ended_child_session is not None:
            record_child_session_end(draft, ended_child_session)
        _record_idle_start(draft, idle_start, hold_after_stop=None)
        if idle_start_hold == "stop":
            notice_held_idle_start(draft, emitted_at=emitted_at)
        elif idle_start_hold == "budget":
            notice_idle_start_budget(draft, emitted_at=emitted_at)
        await self._save(draft)
        if idle_start_hold == "stop":
            _log_held_idle_start(draft)
        elif idle_start_hold == "budget":
            logger.warning(
                "Idle start held at the automatic Turn budget",
                session_id=draft.session_id,
                automatic_turns=draft.idle_starts.automatic_turns,
            )

    def _check_core_takes_notifications(self, inputs: list[PendingInput], emitted_at: int) -> None:
        """Apply the held notifications to a scratch copy of Core; raise if it refuses one.

        Core checks each notification and its own notification limits; the live Core and
        the committed state are left as they are.

        Each hold costs one restore of the checkpoint and one apply per held notification, so
        holding n notifications one by one costs n restores and about n²/2 applies. The intake
        bounds n by `SessionIntakeLimits.pending_commands` (1000 by default) and
        `pending_bytes`, and a Turn start drains the held list. Keeping the scratch Core
        between holds would make it linear, but every commit that changes the checkpoint or
        the held list would then have to drop it.
        """

        notifications = pending_input_events(
            [pending for pending in inputs if isinstance(pending, PendingNotificationInput)]
        )
        if not notifications:
            return
        scratch = HarnessSession.restore(
            self._state.config.core_json(), self._state.core_checkpoint
        )
        try:
            for index, command in enumerate(notifications):
                payload = core_protocol.HarnessInput(
                    input_id=index + 1,
                    determinism=core_protocol.DeterminismContext(
                        time_unix_ms=emitted_at, random_seed=0
                    ),
                    command=command,
                )
                result = core_protocol.parse_apply_result(
                    scratch.apply(payload.model_dump_json(exclude_none=False, by_alias=True))
                )
                if isinstance(result, core_protocol.RejectedApplyResult):
                    raise HarnessCommandRejectedError(result)
        finally:
            scratch.close()

    async def record_child_session_end(
        self, ended: AgentSessionEndedInput, *, command_receipt: CommandReceiptCommit
    ) -> None:
        """Commit the end of a child Session that fails no Turn; nothing enters Core."""

        self._ensure_open()
        draft = self._state.copy_for_commit()
        record_child_session_end(draft, ended)
        _record_command_receipt(
            draft, command_receipt.key, command_receipt.result.model_copy(deep=True)
        )
        if command_receipt.retention == CommandReceiptRetention.SOURCE_ACKNOWLEDGED:
            _protect_source_receipt(draft, command_receipt.key, self._intake_limits)
        await self._save(draft)

    async def append_notices_once(
        self,
        *,
        errors: Sequence[tuple[str, str, JsonValue]] = (),
        warnings: Sequence[tuple[str, str, JsonValue]] = (),
        emitted_at: int,
    ) -> None:
        """Commit each error and warning notice, by key, the first time only, in one commit
        (`append_error_notices_once`, `append_warning_notices_once`)."""

        self._ensure_open()
        draft = self._state.copy_for_commit()
        append_error_notices_once(draft, errors, emitted_at=emitted_at)
        append_warning_notices_once(draft, warnings, emitted_at=emitted_at)
        if draft != self._state:
            await self._save(draft)

    async def append_hook_notice(
        self,
        notice: HookNotice,
        *,
        emitted_at: int,
        turn_id: str | None = None,
    ) -> bool:
        """Commit one hook notice as a durable NoticeHistoryEntry.

        Returns True when cancelled during the shielded save so the caller can
        publish the committed outbox batch before propagating cancellation.
        """

        self._ensure_open()
        draft = self._state.copy_for_commit()
        event = build_session_notice_event(
            draft,
            message=notice.message,
            details=notice.details,
            annotations=notice.annotations,
            emitted_at=emitted_at,
            level=notice.level,
            turn_id=turn_id,
        )
        append_event_batch(draft, [event], emitted_at=emitted_at)
        return await _save_through_cancellation(self._save(draft))

    async def install_capability_materialization(
        self,
        materialization: SessionMaterialization,
        *,
        base_config: core_protocol.HarnessConfig,
        emitted_at: int,
        agent_definition: SessionDefinition | None = None,
        completion_catalogue: CompletionCatalogueSnapshot | None = None,
        completion_warnings: tuple[CompletionWarning, ...] = (),
        replaces_completion_catalogue: bool = False,
        model_change: str | None = None,
        relocation: SessionRelocation | None = None,
        non_quiescent_action_ids: frozenset[str] = frozenset(),
        keeps_failed_source_probe_backoff: bool = False,
        compaction_shares_image_route: bool = False,
        image_limit_route: tuple[str, str] | None = None,
    ) -> None:
        """Restore the same Core checkpoint under a newly prepared capability catalog.

        A limit a refusal for too many images named holds here, at the commit, whatever the
        refresh prepared: a refusal can commit while the refresh awaits its preparation. The
        snapshot keeps the lower of its refused limit and the saved one for the same route,
        and the configuration is held to it, with the compaction model when
        `compaction_shares_image_route`.

        With `keeps_failed_source_probe_backoff`, the active revision's failed-source probe
        backoff moves to the new one, which would otherwise probe at its next Turn start.

        The saved catalogue snapshot is kept unless a new one is given. A refresh
        that looked up its completion route replaces it, with `None` when the
        route's provider has no catalogue. A `relocation` checkpoint, when given, is
        saved with the new catalog.
        """

        self._ensure_open()
        if materialization.revision != self._state.next_capability_revision:
            raise ValueError("capability materialization revision is not the next revision")
        if base_config.task_id != self._state.base_config.task_id:
            raise ValueError("capability refresh cannot change the session id")
        if (
            base_config.settings.tools.permissions
            != self._state.base_config.settings.tools.permissions
        ):
            raise ValueError("refresh cannot change permission policy")
        # The Host builds the configuration without the fields a newer build saved: keep them
        # (ADR 0050), each from its own saved configuration, on copies, as the Host may share
        # parts of it with its other Sessions. The Runtime's own refreshes pass a copy of the
        # saved `base_config`, which carries its fields, so `config` and the capability set the
        # refresh prepared, which is new, start from none.
        next_base_config = keep_unknown_fields(
            base_config.model_copy(deep=True), self._state.base_config, nested=True
        )
        written = without_unknown_fields(base_config.model_copy(deep=True))
        # As the open's: the refreshed plugins reach Core with the refreshed capabilities.
        effective_config = keep_unknown_fields(written, self._state.config, nested=True).model_copy(
            update={
                "capabilities": materialization.core_capabilities,
                "plugins": materialization.core_plugins,
                "skill_catalog_fingerprint": materialization.skill_catalog_fingerprint,
            }
        )
        catalogue, refused = _with_saved_refusal(
            completion_catalogue
            if completion_catalogue is not None or replaces_completion_catalogue
            else self._state.completion_catalogue,
            self._state.completion_catalogue,
            route=image_limit_route,
        )
        if refused is not None:
            next_base_config = held_to_image_limit(
                next_base_config, refused, compaction=compaction_shares_image_route
            )
            effective_config = held_to_image_limit(
                effective_config, refused, compaction=compaction_shares_image_route
            )

        def edit(draft: RuntimeSessionState, candidate_core: HarnessSession) -> None:
            draft.base_config = next_base_config
            draft.config = effective_config
            backoff = draft.failed_source_probe_backoff
            if (
                keeps_failed_source_probe_backoff
                and backoff is not None
                and backoff.revision == self._state.active_capability_revision
            ):
                draft.failed_source_probe_backoff = backoff.model_copy(
                    update={"revision": materialization.revision}
                )
            draft.active_capability_revision = materialization.revision
            draft.next_capability_revision = materialization.revision + 1
            draft.capability_materializations[materialization.revision] = materialization
            if materialization.stdio_sources():
                draft.had_stdio_mcp_source = True
            if agent_definition is not None:
                draft.agent_definitions[materialization.revision] = agent_definition
            draft.completion_catalogue = catalogue
            # Before the refresh's notices: a warning about the new model follows the change.
            if relocation is not None:
                append_event_batch(
                    draft,
                    [
                        build_relocation_checkpoint_event(
                            draft, relocation=relocation, emitted_at=emitted_at
                        )
                    ],
                    emitted_at=emitted_at,
                )
            if model_change is not None:
                append_event_batch(
                    draft,
                    [
                        build_model_change_checkpoint_event(
                            draft, model=model_change, emitted_at=emitted_at
                        )
                    ],
                    emitted_at=emitted_at,
                )
            previous = self._state.capability_materializations.get(
                self._state.active_capability_revision
            )
            plugins_before = _plugin_versions(previous) if previous is not None else []
            plugins_after = _plugin_versions(materialization)
            if previous is not None and plugins_before != plugins_after:
                append_event_batch(
                    draft,
                    [
                        build_plugins_change_checkpoint_event(
                            draft, before=plugins_before, after=plugins_after, emitted_at=emitted_at
                        )
                    ],
                    emitted_at=emitted_at,
                )
            replace_capability_notices(draft, materialization, emitted_at=emitted_at)
            append_completion_warning_notices(draft, completion_warnings, emitted_at=emitted_at)
            warn_when_history_images_are_replaced(draft, candidate_core, emitted_at=emitted_at)

        await self._restore_and_commit(
            effective_config,
            emitted_at=emitted_at,
            non_quiescent_action_ids=non_quiescent_action_ids,
            edit=edit,
        )

    async def _restore_and_commit(
        self,
        config: core_protocol.HarnessConfig,
        *,
        emitted_at: int,
        non_quiescent_action_ids: frozenset[str],
        edit: Callable[[RuntimeSessionState, HarnessSession], None],
    ) -> None:
        """Restore Core's checkpoint under `config`, commit it with `edit`'s changes, then
        swap Core.

        A restore rather than a reconfigure, so Core applies the reconfiguration's rule
        here: new model facts reset the estimate correction and are refused when the
        carried context cannot continue. The model input can change, so the stored history
        heads are cleared and the carried requests are rebuilt against the restored Core.
        """
        candidate_core = HarnessSession.restore(
            config.core_json(),
            self._state.core_checkpoint,
            moved_from_json=_moved_from_context_json(self._state.config),
        )
        try:
            draft = self._state.copy_for_commit()
            edit(draft, candidate_core)
            candidate_inspection = core_protocol.SessionInspection.model_validate_json(
                candidate_core.inspect()
            )
            publish_usage_change(draft, candidate_inspection, emitted_at)
            draft.completion_history = None
            if (
                draft.pending_command is not None
                and draft.pending_command.completion_history is not None
            ):
                draft.pending_command = draft.pending_command.model_copy(
                    update={"completion_history": None}
                )
            pre_restore_llm_action_ids = {
                pending.action.action_id
                for pending in self._state.pending_actions
                if isinstance(pending, PendingLLMAction) and pending.completion_history is not None
            }
            _clear_pending_history_plans(
                draft, candidate_inspection, keep_ids=non_quiescent_action_ids
            )
            next_input_id = _rebuild_model_call_requests(
                draft, candidate_core, time_unix_ms=emitted_at
            )
            draft.core_checkpoint = candidate_core.checkpoint()
            await self._save(draft)
        except BaseException:
            candidate_core.close()
            raise
        previous_core = self._core
        self._core = candidate_core
        self._next_core_input_id = next_input_id
        self._pre_restore_llm_action_ids.update(pre_restore_llm_action_ids)
        previous_core.close()

    async def lower_image_limit(
        self,
        limit: int,
        *,
        emitted_at: int,
        non_quiescent_action_ids: frozenset[str] = frozenset(),
        compaction: bool = False,
        route: tuple[str, str] | None = None,
    ) -> bool:
        """Lower the agent model's image limit to `limit`, which the provider's refusal named.

        With `compaction`, the compaction model is on the agent's route
        (`compaction_shares_image_route`), and its limit is held to `limit` too.

        The route's limit dropped after the Session took it, from its saved catalogue
        snapshot or a worker's cached one: every request with more images fails until the
        limit is lowered. Core runs again under the lower limit, as a refresh restores it,
        so the next requests send only the newest `limit` images. The saved catalogue
        snapshot keeps the limit (or is created with `route` for providers without a
        catalogue), so a reopened Session, such as a Workflow's next run, compiles the
        same one. Returns False, and changes nothing, when the limit is not lower than
        the one the Session has.
        """

        self._ensure_open()
        current = self._state.config.settings.context.model_facts.max_images
        if current is not None and current <= limit:
            return False
        base_config = held_to_image_limit(self._state.base_config, limit, compaction=compaction)
        config = held_to_image_limit(self._state.config, limit, compaction=compaction)

        def edit(draft: RuntimeSessionState, _candidate_core: HarnessSession) -> None:
            draft.base_config = base_config
            draft.config = config
            if draft.completion_catalogue is not None:
                draft.completion_catalogue = draft.completion_catalogue.model_copy(
                    update={"refused_max_images": limit}
                )
            elif route is not None:
                endpoint, model = route
                draft.completion_catalogue = CompletionCatalogueSnapshot.refusal(
                    endpoint, model, limit
                )

        await self._restore_and_commit(
            config,
            emitted_at=emitted_at,
            non_quiescent_action_ids=non_quiescent_action_ids,
            edit=edit,
        )
        logger.info(
            "session_image_limit_lowered",
            session_id=self._state.session_id,
            image_limit=limit,
            previous_image_limit=current,
        )
        return True

    async def apply_idle_host_settings(
        self,
        *,
        catalogs: core_protocol.CatalogPlacement | None,
        bash: core_protocol.BashSettings,
        emitted_at: int,
        non_quiescent_action_ids: frozenset[str] = frozenset(),
    ) -> None:
        self._ensure_open()
        normalized_catalogs = (
            None if catalogs is None or catalogs.mode == "system_prompt" else catalogs
        )
        if (
            self._state.base_config.settings.context.catalogs == normalized_catalogs
            and self._state.config.settings.context.catalogs == normalized_catalogs
            and self._state.base_config.settings.tools.bash == bash
            and self._state.config.settings.tools.bash == bash
        ):
            return
        base_config = with_bash(with_catalogs(self._state.base_config, normalized_catalogs), bash)
        config = with_bash(with_catalogs(self._state.config, normalized_catalogs), bash)

        def edit(draft: RuntimeSessionState, _candidate_core: HarnessSession) -> None:
            draft.base_config = base_config
            draft.config = config

        await self._restore_and_commit(
            config,
            emitted_at=emitted_at,
            non_quiescent_action_ids=non_quiescent_action_ids,
            edit=edit,
        )

    async def rewind_context(
        self,
        plan: RewindPlan,
        *,
        emitted_at: int,
        stopped_process_ids: frozenset[str] = frozenset(),
        cut: ConversationCut | None = None,
    ) -> bool:
        """Cut Core's conversation in place to just before the plan's anchor, and record it.

        Core cuts a restored copy of itself, which keeps everything else it holds: imported
        system messages, instructions notes and their keys, and its counters. The copy runs
        under a new id epoch, so its completion and compaction Action IDs, and the batch and
        history IDs counted after it, are never those of the removed part. The swap, the epoch
        and the public events are saved together: a refused or failed rewind leaves the Session
        as it was.

        Raises `RewindRefusedError` when the conversation does not hold the anchor where the
        plan says.

        Returns whether the caller was cancelled while the journal saved the rewind: the save
        still ends and the rewind still commits, so the caller publishes it before passing the
        cancellation on.
        """

        self._ensure_open()
        if cut is None:
            seed = self.export_conversation(ForkedContext(mode="forked", turns="all"))
            # Pure, and long for a long conversation: off the event loop, which other Sessions
            # share.
            cut = await asyncio.to_thread(locate_cut, seed, plan)
        draft = self._state.copy_for_commit()
        producer = draft.event_producer
        # The batch count only grows within an epoch, so the pair names each rewind once. Hashed
        # to a fixed size, as a continuation's epoch is, so repeated rewinds do not lengthen ids.
        epoch = hashlib.sha256(
            f"{producer.id_epoch or ''}:rewind:{producer.next_batch_sequence}".encode()
        ).hexdigest()[:12]
        draft.base_config = draft.base_config.model_copy(update={"action_id_namespace": epoch})
        draft.config = draft.config.model_copy(update={"action_id_namespace": epoch})
        candidate_core = HarnessSession.restore(
            draft.config.core_json(), self._state.core_checkpoint
        )
        try:
            candidate_core.rewind_conversation(
                json.dumps(
                    {"user_messages": cut.user_messages, "context_messages": cut.context_messages}
                )
            )
        except ValueError as error:
            candidate_core.close()
            raise not_in_model_context(plan, reason=str(error)) from error
        try:
            draft.core_checkpoint = candidate_core.checkpoint()
            # The rewind's own batch and checkpoint entry already count under the new epoch.
            producer.id_epoch = epoch
            # The model no longer holds a source notice the rewind removes: the next Turn gives
            # the source's current notice again.
            requeue_capability_notices(draft, plan.removed_capability_sources)
            append_event_batch(
                draft,
                build_rewind_events(
                    draft,
                    from_entry_id=plan.anchor.id,
                    from_index=plan.from_index,
                    removed_turn_ids=plan.removed_turn_ids,
                    preview=plan.kept_preview,
                    inspection=core_protocol.SessionInspection.model_validate_json(
                        candidate_core.inspect()
                    ),
                    emitted_at=emitted_at,
                ),
                emitted_at=emitted_at,
            )
            _reconcile_background_processes_on_rewind(
                draft,
                removed_process_ids=plan.removed_process_ids_for(draft.session_id),
                stopped_process_ids=stopped_process_ids,
                emitted_at=emitted_at,
                report=self._report_processes,
            )
            # Rewinding rewrote history, so any pre-rewind completion history head must be cleared.
            draft.completion_history = None
            if (
                draft.pending_command is not None
                and draft.pending_command.completion_history is not None
            ):
                draft.pending_command = draft.pending_command.model_copy(
                    update={"completion_history": None}
                )
            cancelled = await _save_through_cancellation(self._save(draft))
        except BaseException:
            candidate_core.close()
            raise
        previous_core = self._core
        self._core = candidate_core
        self._next_core_input_id = 1
        self._pre_restore_llm_action_ids.update(
            pending.action.action_id
            for pending in draft.pending_actions
            if isinstance(pending, PendingLLMAction) and pending.completion_history is not None
        )
        previous_core.close()
        return cancelled

    async def reconcile_background_processes(
        self,
        *,
        stopped_process_ids: frozenset[str] = frozenset(),
    ) -> None:
        """Hold finished background-process notices for the next Turn without waking one.

        Processes in ``stopped_process_ids`` receive a typed ``:stopped`` notification explaining
        why they were stopped; other newly finished processes receive their ``:terminal``
        notification, and existing pending notices stay as they are. No-op when nothing needs
        reconciliation.
        """

        self._ensure_open()
        draft = self._state.copy_for_commit()
        changed = _reconcile_stopped_background_processes(
            draft,
            stopped_process_ids=stopped_process_ids,
        )
        if not changed:
            return
        await self._save(draft)

    async def record_app_tool_call(
        self,
        *,
        tool: str,
        call_id: str,
        arguments: Mapping[str, JsonValue],
        result: core_protocol.ToolResult,
        hook_runs: Sequence[HookRun] = (),
        emitted_at: int,
    ) -> None:
        """Record in the history that an app called one of the Session's tools, with its result."""
        # Display-only, as a model change: the model never sees an app's call.

        self._ensure_open()
        draft = self._state.copy_for_commit()
        append_event_batch(
            draft,
            [
                *(
                    build_hook_run_checkpoint_event(draft, run, emitted_at=emitted_at)
                    for run in hook_runs
                ),
                build_app_tool_call_checkpoint_event(
                    draft,
                    tool=tool,
                    call_id=call_id,
                    arguments=arguments,
                    result=result,
                    emitted_at=emitted_at,
                ),
            ],
            emitted_at=emitted_at,
        )
        await self._save(draft)

    async def record_resumed_turn(
        self, *, turn_id: str, determinism: core_protocol.DeterminismContext
    ) -> None:
        self._ensure_open()
        active = self._state.event_producer.active_turn
        if active is None or active.turn_id != turn_id:
            return
        deliver_note = not _waiting_for_running_child(self._state)
        prev, draft, applied = self._state, self._state.copy_for_commit(), 0
        rounds_cut: Counter[str] = Counter()
        try:
            if deliver_note:
                note = core_protocol.HarnessInput(
                    input_id=self._next_core_input_id,
                    determinism=determinism,
                    command=core_protocol.ContextMessageEvent(
                        content=[core_protocol.TextContentBlock(text=RESUMED_TURN_NOTE)]
                    ),
                )
                res = self._apply_to_core(note, rounds_cut)
                if isinstance(res, core_protocol.RejectedApplyResult):
                    raise HarnessCommandRejectedError(res)
                applied = 1
                draft.core_checkpoint = self._core.checkpoint()
            ts = determinism.time_unix_ms
            ev = build_resume_checkpoint_event(draft, turn_id=turn_id, emitted_at=ts)
            append_event_batch(draft, [ev], emitted_at=ts)
            has_pending = self.inspection.has_pending_model_input
            await self._save(draft)
        except BaseException:
            if applied:
                self._restore_core(prev)
            raise
        self._has_pending_model_input = has_pending
        self._next_core_input_id += applied
        record_program_rounds_cut(rounds_cut)

    async def prune_capability_materializations(self, pinned: frozenset[int]) -> list[int]:
        """Forget inactive revisions after no pending work can refer to them.

        ``pinned`` holds the revisions that work outside the pending Actions still reads: an app's
        tool call pins one for as long as it runs, and resolves its post-tool-call Hooks against it
        once the tool has returned. It has no default, because a caller that leaves it out says
        that no such work is running, and a caller that forgot it says the same thing wrongly.
        """

        referenced = {self._state.active_capability_revision, *pinned}
        referenced.update(
            pending.capability_revision
            for pending in self._state.pending_actions
            if isinstance(pending, PendingHostAction)
        )
        referenced.update(
            pending.tool_call_revision
            for pending in self._state.pending_actions
            if isinstance(pending, PendingHostAction) and pending.tool_call_revision is not None
        )
        referenced.update(
            entry.pending.capability_revision
            for entry in self._state.abandonment_outbox
            if isinstance(entry.pending, PendingHostAction)
        )
        retired = sorted(set(self._state.capability_materializations) - referenced)
        if not retired:
            return []
        draft = self._state.copy_for_commit()
        for revision in retired:
            del draft.capability_materializations[revision]
            draft.agent_definitions.pop(revision, None)
        await self._save(draft)
        return retired

    def sign_in_refusals(self, turn_id: str) -> frozenset[str]:
        return frozenset(self._state.sign_in_refusals.get(turn_id, ()))

    async def stage_action_result(
        self,
        result: ActionExecutionResult,
        determinism: core_protocol.DeterminismContext,
    ) -> None:
        """Commit completed external work before Core is allowed to consume it."""

        draft = self._state.copy_for_commit()
        mode_left_on = (
            result.completion_history_mode is not None
            and result.completion_history_mode is not CompletionHistoryMode.ON
        )
        if draft.pending_command is not None:
            draft.genai_staged_hook_starts.pop(draft.pending_command.action_id, None)
        draft.pending_command = PendingCoreCommand(
            action_id=result.action_id,
            command=result.command,
            determinism=determinism,
            completion_events=result.completion_events,
            annotations=result.annotations,
            session_grant_key=result.session_grant_key,
            approval=result.approval,
            refresh_capabilities_requested=result.refresh_capabilities_requested,
            hook_runs=result.hook_runs,
            interruption_cause=result.interruption_cause,
            completion_history=(
                None
                if mode_left_on or result.action_id in self._pre_restore_llm_action_ids
                else result.completion_history
            ),
        )
        hook_finished = result.hook_finished
        if hook_finished is not None and hook_finished.hook == "pre_tool_call":
            draft.genai_staged_hook_starts[result.action_id] = (
                hook_finished.operation.started_at_unix_ms
            )
        if (refusals := result.sign_in_refusals) is not None:
            draft.sign_in_refusals[refusals.turn_id] = sorted(
                set(draft.sign_in_refusals.get(refusals.turn_id, ())) | refusals.source_ids
            )
        if result.process_state_update is not None:
            _apply_process_state_update(
                draft,
                result.process_state_update,
                recorded_at_unix_ms=determinism.time_unix_ms,
                report=self._report_processes,
            )
        stage_child_operation_result(draft, result)
        if mode_left_on:
            draft.completion_history = None
        await self._save(draft)
        if result.completion_history_mode is not None:
            self._completion_history_mode = result.completion_history_mode

    async def settle_agent_result(self, turn_id: str, outcome: AgentResultDeliveryOutcome) -> None:
        draft = self._state.copy_for_commit()
        settle_terminal_result(draft, turn_id, outcome, self._intake_limits)
        await self._save(draft)

    async def prepare_child_operation(self, preparation: ChildOperationPreparation) -> None:
        """Save exact child-operation inputs before the controller dispatches effects."""
        draft = self._state.copy_for_commit()
        retain_child_preparation(draft, preparation)
        await self._save(draft)

    async def mark_agent_mutation(self, action_id: str, phase: AgentMutationPhase | None) -> None:
        draft = self._state.copy_for_commit()
        record_agent_mutation(draft, action_id, phase)
        await self._save(draft)

    async def update_process_state(
        self,
        update: ProcessStateUpdate,
        *,
        emitted_at: int,
    ) -> None:
        """Commit supervisor or lifecycle process facts without advancing Core."""

        draft = self._state.copy_for_commit()
        _apply_process_state_update(
            draft, update, recorded_at_unix_ms=emitted_at, report=self._report_processes
        )
        await self._save(draft)

    async def fail_rejected_staged_result(self, rejection: HarnessCommandRejectedError) -> None:
        """Replace a staged result that Core refused with the failure of its Turn.

        The result stays staged, so it could never commit: failing its Turn lets the Session go
        on. A result outside any Turn, as a manual compaction's, has no Turn to fail.
        """

        pending_command = self._state.pending_command
        if pending_command is None:
            raise RuntimeError("no staged result is pending")
        action = self._staged_action(pending_command).action
        # Only an invalid result fails its Turn: any other rejection means this Runtime and Core
        # disagree on the Session's state, which failing a Turn would not settle.
        invalid = rejection.rejection
        if not isinstance(invalid, core_protocol.InvalidCommandRejection) or action.turn_id is None:
            raise rejection
        if isinstance(action, core_protocol.LLMCallAction):
            # Retrying the same model call gets the same refusal. The model answered: its
            # refused reply is the Harness's failure, not the model's.
            code = "completion_failed_permanently"
            rejected = "The model's reply could not be used"
            details: JsonValue = {"reason": UNUSABLE_REPLY_REASON}
        else:
            code = "capability_contract_error"
            rejected = "The capability's result could not be used"
            details = None
        await self.fail_staged_result_turn(
            action.turn_id,
            core_protocol.ProtocolError(
                code=code,
                message=f"{rejected}: {invalid.error.message}",
                retryable=False,
                details=details,
            ),
        )

    async def fail_staged_result_turn(
        self, turn_id: str, error: core_protocol.ProtocolError
    ) -> bool:
        """Replace the staged result of an Action of `turn_id` with that Turn's failure.

        Returns False, and changes nothing, when no result of an Action of `turn_id` is staged.
        """

        pending_command = self._state.pending_command
        if (
            pending_command is None
            or self._staged_action(pending_command).action.turn_id != turn_id
        ):
            return False
        draft = self._state.copy_for_commit()
        assert draft.pending_command is not None
        draft.pending_command.command = core_protocol.FailTurnEvent(
            expected_turn_id=turn_id, action_id=pending_command.action_id, error=error
        )
        draft.pending_command.refresh_capabilities_requested = False
        await self._save(draft)
        return True

    def _staged_action(self, pending_command: PendingCoreCommand) -> PendingAction:
        pending_action = next(
            (
                pending
                for pending in self._state.pending_actions
                if pending.action.action_id == pending_command.action_id
            ),
            None,
        )
        if pending_action is None:
            raise RuntimeError("the staged result has no pending Action")
        return pending_action

    async def fail_pending_capability_refresh(
        self, message: str
    ) -> core_protocol.ToolFailedEvent | core_protocol.HookFailedEvent:
        """Replace a staged success when its required catalog refresh cannot commit, and
        return the failure staged instead."""

        pending_command = self._state.pending_command
        if pending_command is None or not pending_command.refresh_capabilities_requested:
            raise RuntimeError("no staged capability refresh is pending")
        pending_action = self._staged_action(pending_command)
        error = core_protocol.ProtocolError(
            code="capability_refresh_failed",
            message=message,
            retryable=False,
            details=None,
        )
        action = pending_action.action
        if isinstance(action, core_protocol.ProvidedToolCallAction):
            command: core_protocol.ToolFailedEvent | core_protocol.HookFailedEvent = (
                core_protocol.ToolFailedEvent(
                    action_id=action.action_id,
                    call_id=action.call_id,
                    result=core_protocol.ToolFailureResult(error=error),
                )
            )
        elif isinstance(
            action,
            core_protocol.PreAgentTurnHookAction
            | core_protocol.PreLlmCallHookAction
            | core_protocol.PostCompactionHookAction
            | core_protocol.PostLlmCallHookAction
            | core_protocol.PostAgentTurnHookAction
            | core_protocol.PreToolCallHookAction
            | core_protocol.PostToolCallHookAction,
        ):
            command = core_protocol.HookFailedEvent(
                action_id=action.action_id,
                error=error,
            )
        elif (
            isinstance(action, core_protocol.RuntimeBuiltinToolCallAction)
            and action.call.name == REQUEST_SIGN_IN_TOOL
        ):
            # The user signed in; only what it connected could not load.
            command = core_protocol.ToolFailedEvent(
                action_id=action.action_id,
                call_id=action.call_id,
                result=core_protocol.ToolFailureResult(
                    error=error.model_copy(
                        update={
                            "message": (
                                "The sign-in completed, but the tools it gives could not be "
                                f"loaded ({message}). Signing in again will not help."
                            )
                        }
                    )
                ),
            )
        else:
            raise RuntimeError("only capability Actions can request a refresh")
        draft = self._state.copy_for_commit()
        assert draft.pending_command is not None
        draft.pending_command.command = command
        draft.pending_command.refresh_capabilities_requested = False
        await self._save(draft)
        return command

    def discard_published_batch(self) -> None:
        """Forget the first outbox batch after its best-effort publication succeeds."""

        if self._state.event_outbox:
            self._state.event_outbox.pop(0)
            self._published_unsaved = True

    async def save_published_outbox(self) -> None:
        """Save the state once every outbox batch is published, so the saved outbox is empty
        too. Batches still waiting, or a saved outbox already empty, keep the saved state as it
        is."""

        if self._state.event_outbox or not self._published_unsaved:
            return
        await self._save(self._state.copy_for_commit())

    async def acknowledge_source_command(self, receipt_key: str) -> None:
        """Release pending delivery protection into the bounded replay window."""

        if receipt_key not in self._state.pending_source_receipt_keys:
            return
        draft = self._state.copy_for_commit()
        draft.pending_source_receipt_keys.remove(receipt_key)
        draft.command_receipt_order.remove(receipt_key)
        draft.command_receipt_order.append(receipt_key)
        await self._save(draft)

    async def hold_idle_starts(
        self, stop_id: str | None, *, command_receipt: CommandReceiptCommit | None = None
    ) -> None:
        """Start no Turn on the Session's own until a controller's next Turn or steer.

        For a controller's stop that commits nothing in Core, under
        `SubagentPolicy.hold_after_stop`: the agent is idle, or the stop names a Turn that
        does not run. `stop_id` names the stop, from which the stops its children get derive;
        None holds nothing and only records `command_receipt`. A stop of an agent already held
        holds its children again, since their own controller, this agent, may have lifted
        their holds since.
        """

        draft = self._state.copy_for_commit()
        _record_idle_start(draft, None, hold_after_stop=stop_id)
        if command_receipt is not None:
            self._commit_command_receipt(draft, command_receipt)
        elif draft.idle_starts == self._state.idle_starts:
            return
        await self._save(draft)

    def _commit_command_receipt(
        self, draft: RuntimeSessionState, command_receipt: CommandReceiptCommit
    ) -> None:
        _record_command_receipt(
            draft, command_receipt.key, command_receipt.result.model_copy(deep=True)
        )
        if command_receipt.retention == CommandReceiptRetention.SOURCE_ACKNOWLEDGED:
            _protect_source_receipt(draft, command_receipt.key, self._intake_limits)

    async def settle_child_hold(self, command_id: UUID) -> None:
        """Forget a child that this Session's hold reached, or could not reach."""

        holds = self._state.idle_starts.children_to_hold
        if all(hold.command_id != command_id for hold in holds):
            return
        draft = self._state.copy_for_commit()
        draft.idle_starts = draft.idle_starts.model_copy(
            update={"children_to_hold": [hold for hold in holds if hold.command_id != command_id]}
        )
        await self._save(draft)

    async def finish_driving_turn(self, turn_id: str) -> None:
        if turn_id not in self._state.turns_to_drive:
            return
        draft = self._state.copy_for_commit()
        draft.turns_to_drive.remove(turn_id)
        await self._save(draft)

    async def record_failed_source_probe_backoff(self, backoff: FailedSourceProbeBackoff) -> None:
        """Commit the failed-source probe backoff alone, when it changed; nothing enters Core."""
        if backoff == self._state.failed_source_probe_backoff:
            return
        draft = self._state.copy_for_commit()
        draft.failed_source_probe_backoff = backoff
        await self._save(draft)

    async def buffer_session_command(self, entry: PendingSessionCommand) -> None:
        draft = self._state.copy_for_commit()
        draft.pending_session_commands.append(entry)
        await self._save(draft)
        self._record_pending_command_change((entry,), ())

    async def record_command_results(
        self, results: Sequence[tuple[str, SessionCommandResult]]
    ) -> None:
        """Record each result under its receipt key, in order, with one commit."""
        draft = self._state.copy_for_commit()
        for key, result in results:
            _record_command_receipt(draft, key, result)
        await self._save(draft)

    async def acknowledge_buffered_commands(self, command_ids: Iterable[str]) -> None:
        """Remove each buffered command from the intake with one commit.

        A queue-full refusal is not kept, so the same id can be sent again.
        """
        acknowledged = set(command_ids)
        draft = self._state.copy_for_commit()
        removed: list[PendingSessionCommand] = []
        kept: list[PendingSessionCommand] = []
        for entry in draft.pending_session_commands:
            (removed if entry.command_id in acknowledged else kept).append(entry)
        draft.pending_session_commands = kept
        for command_id in acknowledged:
            key = f"buffered:{command_id}"
            result = draft.command_receipts.get(key)
            if isinstance(result, SessionCommandRejected) and isinstance(
                result.rejection, core_protocol.QueueFullRejection
            ):
                del draft.command_receipts[key]
                draft.command_receipt_order.remove(key)
        await self._save(draft)
        if removed:
            self._record_pending_command_change((), tuple(removed))

    async def forget_command_result(self, key: str) -> None:
        """Drop one retained command result, so its id is new to the Session again."""
        if key not in self._state.command_receipts:
            return
        draft = self._state.copy_for_commit()
        del draft.command_receipts[key]
        draft.command_receipt_order.remove(key)
        await self._save(draft)

    async def acknowledge_action_abandonment(
        self, action_id: str, result: ActionAbandonmentResult | None = None
    ) -> None:
        """Persist removal of one successfully delivered cleanup entry."""

        if not self._state.abandonment_outbox:
            raise RuntimeError("no pending Action abandonment to acknowledge")
        if self._state.abandonment_outbox[0].action_id != action_id:
            raise RuntimeError("Action abandonments must be acknowledged in order")
        draft = self._state.copy_for_commit()
        draft.abandonment_outbox.pop(0)
        settle_child_operation_abandonment(draft, action_id, result)
        await self._save(draft)

    def close(self) -> None:
        if self._closed:
            return
        self._core.close()
        self._closed = True

    async def _save(self, draft: RuntimeSessionState) -> None:
        _prune_command_receipts(draft, recent_limit=self._intake_limits.recent_results)
        try:
            await self._journal.save(draft)
        except Exception as error:
            raise RuntimeCommitError(str(error)) from error
        self._state = draft
        self._published_unsaved = False

    def _restore_core(self, state: RuntimeSessionState) -> None:
        self._core.close()
        self._core = HarnessSession.restore(
            state.config.core_json(),
            state.core_checkpoint,
        )
        self._next_core_input_id = 1
        # Rolling back a failed save restores Core from the checkpoint, which restarts Core's
        # message revisions; clear any completion history head so the next model call starts from a
        # clean full-list replacement.
        pending_command = (
            state.pending_command.model_copy(update={"completion_history": None})
            if state.pending_command is not None
            and state.pending_command.completion_history is not None
            else state.pending_command
        )
        self._state = state.model_copy(
            update={"completion_history": None, "pending_command": pending_command}
        )
        self._pre_restore_llm_action_ids.update(
            pending.action.action_id
            for pending in state.pending_actions
            if isinstance(pending, PendingLLMAction) and pending.completion_history is not None
        )

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError("Session transaction is closed")


async def _save_through_cancellation(save: Coroutine[object, object, None]) -> bool:
    """Run `save` to its end even when the caller is cancelled; whether it was.

    The journal writes in a thread that a cancellation does not stop: once it lands, the live
    state must take the saved one too, or the Session shows a rewind it lost on reopen.
    """
    task = asyncio.ensure_future(save)
    cancelled = False
    while True:
        try:
            await asyncio.shield(task)
            return cancelled
        except asyncio.CancelledError:
            if task.cancelled():
                raise
            if task.done():
                task.result()
            cancelled = True


def _protect_source_receipt(
    state: RuntimeSessionState, key: str, limits: SessionIntakeLimits
) -> None:
    if key in state.pending_source_receipt_keys:
        return
    pending_keys = [*state.pending_source_receipt_keys, key]
    pending_bytes = sum(
        len(receipt_key.encode())
        + len(state.command_receipts[receipt_key].model_dump_json().encode())
        for receipt_key in pending_keys
    )
    if len(pending_keys) > limits.pending_commands or pending_bytes > limits.pending_bytes:
        raise SessionCommandQueueFullError("Session source acknowledgement capacity is full")
    state.pending_source_receipt_keys.append(key)


def _check_pending_input_capacity(
    held: list[PendingInput], inputs: list[PendingInput], limits: SessionIntakeLimits
) -> None:
    """Refuse input to hold beyond the Session's pending command limits."""

    if len(held) + len(inputs) > limits.pending_commands:
        raise SessionCommandQueueFullError("Session pending input capacity is full")
    held_bytes = sum(len(entry.model_dump_json().encode()) for entry in chain(held, inputs))
    if held_bytes > limits.pending_bytes:
        raise SessionCommandQueueFullError("Session pending input capacity is full")


def _record_command_receipt(
    state: RuntimeSessionState, key: str, result: SessionCommandResult
) -> None:
    if key not in state.command_receipts:
        state.command_receipt_order.append(key)
    if isinstance(result, SessionCommandRejected) and result.active_turn_id is not None:
        # A kept refusal is answered again later, when the Turn it named may have ended.
        result = result.model_copy(update={"active_turn_id": None})
    state.command_receipts[key] = result


def _prune_command_receipts(state: RuntimeSessionState, *, recent_limit: int) -> None:
    if len(state.command_receipt_order) <= recent_limit:
        return
    pending_keys = set(state.pending_source_receipt_keys) | {
        f"buffered:{entry.command_id}" for entry in state.pending_session_commands
    }
    recent_keys = [key for key in state.command_receipt_order if key not in pending_keys]
    evicted = set(recent_keys[:-recent_limit])
    for key in evicted:
        del state.command_receipts[key]
    state.command_receipt_order = [key for key in state.command_receipt_order if key not in evicted]


# Enough for the commits of one Workflow task between two intake reads; older ones rebuild.
_PENDING_COMMAND_CHANGES_KEPT = 64

_TURN_ENDED_OBSERVATIONS = (
    core_protocol.TurnCompletedObservation,
    core_protocol.TurnFailedObservation,
    core_protocol.TurnInterruptedObservation,
)


def _ended_turn_ids(transitions: list[core_protocol.SessionTransition]) -> set[str]:
    return {
        observation.turn_id
        for transition in transitions
        for observation in transition.observations
        if isinstance(observation, _TURN_ENDED_OBSERVATIONS)
    }


def _record_genai_agent_timing(
    state: RuntimeSessionState,
    transition: core_protocol.SessionTransition,
    *,
    time_unix_ms: int,
) -> None:
    if not state.genai_agent_operations:
        return
    for observation in transition.observations:
        if not isinstance(
            observation, (core_protocol.TurnStartedObservation, *_TURN_ENDED_OBSERVATIONS)
        ):
            continue
        operation = state.genai_agent_operations.get(observation.turn_id)
        if operation is None:
            continue
        if isinstance(observation, core_protocol.TurnStartedObservation):
            if operation.started_at_unix_ms is None:
                operation.started_at_unix_ms = time_unix_ms
        else:
            operation.finished_at_unix_ms = time_unix_ms


def _record_turn_timing(
    state: RuntimeSessionState,
    transition: core_protocol.SessionTransition,
    *,
    time_unix_ms: int,
    ended_turn_times: dict[str, tuple[int, int]],
    ended_turn_lineages: dict[str, TurnLineage | None],
) -> None:
    """Start a Turn's clock when it starts, unless its admission did; at its end, move it to
    `ended_turn_times`. Likewise a Turn's lineage, its own root unless it was admitted, moves to
    `ended_turn_lineages`: None when unknown, as for a Turn an older build started or admitted."""
    for observation in transition.observations:
        if isinstance(observation, core_protocol.TurnStartedObservation):
            if observation.turn_id not in state.turn_started_at_unix_ms:
                # An admitted Turn holds its lineage already, or none if an older build admitted it.
                state.turn_lineages.setdefault(
                    observation.turn_id, TurnLineage(root_turn_id=observation.turn_id)
                )
            state.turn_started_at_unix_ms.setdefault(observation.turn_id, time_unix_ms)
        elif isinstance(observation, _TURN_ENDED_OBSERVATIONS):
            ended_turn_lineages[observation.turn_id] = state.turn_lineages.pop(
                observation.turn_id, None
            )
            started_at_unix_ms = state.turn_started_at_unix_ms.pop(observation.turn_id, None)
            state.sign_in_refusals.pop(observation.turn_id, None)
            if started_at_unix_ms is not None:
                ended_turn_times[observation.turn_id] = (started_at_unix_ms, time_unix_ms)


def _admitted_lineage(
    turn_id: str, lineage: TurnLineage | Literal["own_root", "unknown"]
) -> TurnLineage | None:
    match lineage:
        case "own_root":
            return TurnLineage(root_turn_id=turn_id)
        case "unknown":
            return None
        case TurnLineage():
            return lineage
        case _:
            assert_never(lineage)


def _record_genai_agent_iteration(
    state: RuntimeSessionState,
    transition: core_protocol.SessionTransition,
) -> None:
    """Record the iteration of each Turn's latest dispatched agent model call.

    Core tool Actions carry no iteration, and Core derives their action id from
    the call id, which a later iteration of the Turn may reuse. A tool Action
    takes the iteration recorded here, which assumes Core dispatches a Turn's
    tool calls only after the model call that produced them and before the
    Turn's next one. Core-executed tools break that: Core can finish one and
    dispatch the next model call in the same transition, so
    `_record_genai_core_tool_starts` must run before this. Run this before the
    transition's Actions are materialized.
    """
    if not state.genai_agent_operations or not isinstance(
        transition.next, core_protocol.ActionsNextAction
    ):
        return
    for directive in transition.next.directives:
        if not isinstance(
            directive,
            core_protocol.DispatchActionDirective | core_protocol.RefreshActionDirective,
        ) or not isinstance(directive.action, core_protocol.AgentLLMCallAction):
            continue
        operation = state.genai_agent_operations.get(directive.action.turn_id)
        if operation is not None:
            operation.iteration = directive.action.iteration


def _record_genai_core_tool_starts(
    state: RuntimeSessionState,
    command: core_protocol.Event,
    transition: core_protocol.SessionTransition,
    *,
    pending_actions: list[PendingAction],
    time_unix_ms: int,
) -> None:
    """Record a traced operation for each model tool call that Core executes itself.

    Core reports every model tool call with `ToolExecutionStarted`. Only the
    calls Core flags as `executed_by_core` are recorded here; every other call
    reaches the host as an Action, possibly after an approval or a pre-tool
    Hook, and the host executor traces it. Name and arguments come from the
    tool calls Core accepted in this transition.
    `pending_actions` are the Actions before this transition, which hold a
    post-LLM Hook's candidate.
    Run before `_record_genai_agent_iteration`, so a call keeps the iteration of
    the model call that produced it, and before Actions are materialized, so
    programmatic Actions find the `run_typescript` operation that issued them.
    """
    if not state.genai_agent_operations:
        return
    started = [
        observation
        for observation in transition.observations
        if isinstance(observation, core_protocol.ToolExecutionStartedObservation)
    ]
    if not started:
        return
    model_calls = _accepted_tool_calls(command, pending_actions)
    for observation in started:
        agent = state.genai_agent_operations.get(observation.turn_id)
        call = model_calls.get(observation.call_id)
        if not observation.executed_by_core or agent is None or call is None:
            continue
        state.genai_core_tool_operations[
            _core_tool_key(observation.turn_id, observation.call_id)
        ] = GenAICoreToolOperation(
            turn_id=observation.turn_id,
            call_id=observation.call_id,
            tool_name=call.name,
            operation=GenAIToolOperation(
                parent=agent.span_parent(),
                span_id=derive_span_id(
                    "tool",
                    state.session_id,
                    observation.turn_id,
                    str(agent.iteration),
                    observation.call_id,
                ),
                arguments=_tool_call_arguments(call.arguments_json),
                started_at_unix_ms=time_unix_ms,
            ),
        )


@dataclass(frozen=True, slots=True)
class _AcceptedToolCall:
    name: str
    arguments_json: str


def _not_run_tool_calls(
    state: RuntimeSessionState,
    transition: core_protocol.SessionTransition,
    *,
    previous_actions: list[PendingAction],
    time_unix_ms: int,
    consumed_hook_start: tuple[str, int] | None = None,
) -> list[tuple[str, ToolOperationNotRun]]:
    """Build the settled event of each traced tool call Core settled without running it.

    Core commits such a call's result itself: a pre-tool Hook skipped it or failed, an
    approval refused it, or a program's call never started. Or it abandons the call's
    pre-tool Hook or approval, when the Turn stops while one is pending: the call is
    cancelled. No host executor traces those calls, so their operation is built here, as
    their Action's would have been, and keyed by the Action id of the observation that
    settled them. `previous_actions` are the Actions before this transition, and
    `consumed_hook_start` the id of the Hook Action whose result it consumes, with when that
    Hook started. Run before `_record_genai_agent_iteration`, so the call keeps the iteration
    of the model call that made it.
    """
    if not state.genai_agent_operations:
        return []
    ran = _calls_the_host_runs(previous_actions)
    revisions = tool_call_revisions(previous_actions)
    hook_starts = _pre_tool_hook_starts(previous_actions, consumed_hook_start)
    gates: dict[str, tuple[core_protocol.PreToolCallHookAction | core_protocol.ApprovalAction, int]]
    gates = {
        pending.action.action_id: (pending.action, pending.capability_revision)
        for pending in previous_actions
        if isinstance(pending, PendingHostAction)
        and isinstance(
            pending.action, core_protocol.PreToolCallHookAction | core_protocol.ApprovalAction
        )
    }
    not_run: list[tuple[str, ToolOperationNotRun]] = []
    for observation in transition.observations:
        match observation:
            case core_protocol.ToolResultCommittedObservation() if (
                observation.duration_ms is None and observation.call_id not in ran
            ):
                result = observation.result
                outcome: ToolOperationOutcome = (
                    ToolOperationCompleted(result=result)
                    if isinstance(result, core_protocol.ToolSuccessResult)
                    else ToolOperationFailed(result=result)
                )
                call = _UnrunToolCall.of_call(
                    observation.turn_id,
                    observation.action_id,
                    observation.call_id,
                    observation.call,
                )
            case core_protocol.ActionAbandonedObservation() if observation.action_id in gates:
                outcome = ToolOperationCancelled()
                call = _UnrunToolCall.of_gate(state, *gates[observation.action_id])
            case _:
                continue
        connector_id = (
            provided_tool_connector_id(
                state.capability_materializations.get(
                    revisions.get(call.call_id, state.active_capability_revision)
                ),
                call.provided,
            )
            if call.provided is not None
            else None
        )
        # A call whose pre-tool Hook settled it, or was pending when the Turn stopped, starts
        # with that Hook, so the Hook's span sits inside the call's; any other call never ran
        # and takes no time. The Hook's start comes from another clock than this commit's, so
        # it may be later.
        hook_start = hook_starts.get(call.call_id)
        if hook_start is None:
            hook_start = state.genai_staged_hook_starts.get(
                _core_tool_key(call.turn_id, call.call_id)
            )
        started_at_unix_ms = min(
            hook_start if hook_start is not None else time_unix_ms,
            time_unix_ms,
        )
        operation = genai_not_run_tool_operation(
            state,
            turn_id=call.turn_id,
            call_id=call.call_id,
            arguments=call.arguments,
            started_at_unix_ms=started_at_unix_ms,
            connector_id=connector_id,
        )
        if operation is None:
            continue
        event = ToolOperationNotRun(
            action_id=call.action_id,
            turn_id=call.turn_id,
            call_id=call.call_id,
            tool_name=call.tool_name,
            category=call.category,
            duration_seconds=(time_unix_ms - started_at_unix_ms) / 1000,
            outcome=outcome,
            operation=operation,
        )
        not_run.append((observation.action_id, event))
    return not_run


@dataclass(frozen=True, slots=True)
class _UnrunToolCall:
    """What a tool call that never ran reports, from Core's committed call or its gate."""

    turn_id: str
    action_id: str
    call_id: str
    tool_name: str
    category: ToolCategory
    arguments: core_protocol.JsonObject
    provided: core_protocol.ProvidedToolCall | None

    @classmethod
    def of_call(
        cls,
        turn_id: str,
        action_id: str,
        call_id: str,
        call: core_protocol.RuntimeBuiltinToolCall | core_protocol.ProvidedToolCall,
    ) -> Self:
        tool_name, category = tool_call_identity(call)
        return cls(
            turn_id=turn_id,
            action_id=action_id,
            call_id=call_id,
            tool_name=tool_name,
            category=category,
            arguments=call.arguments,
            provided=call if isinstance(call, core_protocol.ProvidedToolCall) else None,
        )

    @classmethod
    def of_gate(
        cls,
        state: RuntimeSessionState,
        gate: core_protocol.PreToolCallHookAction | core_protocol.ApprovalAction,
        capability_revision: int,
    ) -> Self:
        if isinstance(gate, core_protocol.PreToolCallHookAction):
            tool_call = gate.input.tool_call
            return cls.of_call(gate.turn_id, tool_call.action_id, tool_call.call_id, tool_call.call)
        # No Action carries the call yet, so its call id stands in for the Action id, as for a
        # call Core runs itself.
        call = _approved_tool_call(state, gate, capability_revision=capability_revision)
        return cls.of_call(gate.turn_id, gate.call_id, gate.call_id, call)


def _approved_tool_call(
    state: RuntimeSessionState,
    approval: core_protocol.ApprovalAction,
    *,
    capability_revision: int,
) -> core_protocol.RuntimeBuiltinToolCall | core_protocol.ProvidedToolCall:
    """The call an approval asks about, which it names only by qualified tool id: a built-in's
    name, or a provided tool's `<group>.<tool>`, two identifiers without a dot. Its input is
    the call's public arguments, without a bash call's `description`.

    A caller can provide a tool under a built-in's name in a namespace Core leaves to callers,
    such as `sessions.list` while the session tools are off, so the id is resolved as the
    approval callback resolves it, from the approval's capability revision first.
    """
    try:
        kind = tool_kind_from_revisions(
            state.capability_materializations,
            active_revision=state.active_capability_revision,
            call_revision=capability_revision,
            tool_id=approval.tool_id,
        )
    except LookupError:
        # No built-in's name, and no revision owns its namespace: still a provided tool's id.
        kind = None
    if kind == "builtin":
        return core_protocol.RuntimeBuiltinToolCall.model_validate(
            {"name": approval.tool_id, "arguments": approval.input}
        )
    group_name, _, tool_name = approval.tool_id.partition(".")
    return core_protocol.ProvidedToolCall(
        group_name=group_name, tool_name=tool_name, arguments=approval.input
    )


def _pre_tool_hook_starts(
    pending_actions: list[PendingAction], consumed_hook_start: tuple[str, int] | None
) -> dict[str, int]:
    """When each tool call's pending pre-tool Hook started, by call id.

    The Hook whose result is consumed started when its executor ran it. Any other started at
    its dispatch, as its span does when it is abandoned. A dispatch takes the time of the
    step that made it, from before Core ran that step: for a program's call, before the
    program ran up to it.
    """
    starts: dict[str, int] = {}
    for pending in pending_actions:
        if not isinstance(pending, PendingHostAction) or not isinstance(
            pending.action, core_protocol.PreToolCallHookAction
        ):
            continue
        call_id = pending.action.input.tool_call.call_id
        if consumed_hook_start is not None and consumed_hook_start[0] == pending.action.action_id:
            starts[call_id] = consumed_hook_start[1]
        elif pending.genai_tool_started_at_unix_ms is not None:
            starts[call_id] = pending.genai_tool_started_at_unix_ms
    return starts


def _update_genai_deferred_hook_starts(
    state: RuntimeSessionState,
    transition: core_protocol.SessionTransition,
    *,
    previous_actions: list[PendingAction],
    consumed_hook_start: tuple[str, int] | None,
) -> None:
    """Carry a pre-tool Hook's start across a large-output write until its call commits.

    When a pre-tool Hook settles a call with a payload large enough to write to a file, Core
    emits `LargeOutputSerializedObservation` and dispatches a `FilesystemAction` without
    committing the call yet. The Hook's Action is gone by the time the write commits, so
    keep its start time under `{turn_id}:{call_id}` until the call commits or its Turn ends.
    """
    committed_calls: set[tuple[str, str]] = set()
    ended_turns: set[str] = set()
    for observation in transition.observations:
        if isinstance(observation, core_protocol.ToolResultCommittedObservation):
            committed_calls.add((observation.turn_id, observation.call_id))
            state.genai_staged_hook_starts.pop(
                _core_tool_key(observation.turn_id, observation.call_id), None
            )
        elif isinstance(observation, _TURN_ENDED_OBSERVATIONS):
            ended_turns.add(observation.turn_id)
    if ended_turns and state.genai_staged_hook_starts:
        ended_prefixes = tuple(f"{turn_id}:" for turn_id in ended_turns)
        state.genai_staged_hook_starts = {
            key: started_at
            for key, started_at in state.genai_staged_hook_starts.items()
            if not key.startswith(ended_prefixes)
        }
    if not state.genai_agent_operations:
        return
    hook_starts = _pre_tool_hook_starts(previous_actions, consumed_hook_start)
    if not hook_starts:
        return
    for observation in transition.observations:
        if (
            isinstance(observation, core_protocol.LargeOutputSerializedObservation)
            and observation.turn_id in state.genai_agent_operations
            and observation.turn_id not in ended_turns
            and (observation.turn_id, observation.call_id) not in committed_calls
            and (started_at := hook_starts.get(observation.call_id)) is not None
        ):
            state.genai_staged_hook_starts[
                _core_tool_key(observation.turn_id, observation.call_id)
            ] = started_at


def _calls_the_host_runs(pending_actions: list[PendingAction]) -> set[str]:
    """The ids of the tool calls a host runs or ran: those of a tool call Action, and those of
    a post-tool Hook, which follows only a call that ran."""
    calls: set[str] = set()
    for pending in pending_actions:
        action = pending.action
        if isinstance(
            action,
            core_protocol.RuntimeBuiltinToolCallAction | core_protocol.ProvidedToolCallAction,
        ):
            calls.add(action.call_id)
        elif isinstance(action, core_protocol.PostToolCallHookAction):
            calls.add(action.input.tool_call.call_id)
    return calls


def _accepted_tool_calls(
    command: core_protocol.Event,
    pending_actions: list[PendingAction],
) -> dict[str, _AcceptedToolCall]:
    """Return the model tool calls Core accepted with this command, by call id.

    Core starts a batch when it accepts a completion: directly on the completion
    result, or on the completed post-LLM Hook that reviewed it. A Hook replaces
    only content blocks, so the reviewed candidate holds the calls Core runs.
    """
    if isinstance(command, core_protocol.CompletionSucceededEvent):
        return {
            part.id: _AcceptedToolCall(name=part.name, arguments_json=part.arguments_json)
            for part in command.result.parts
            if isinstance(part, core_protocol.CompletionResultToolCallPart)
        }
    if not isinstance(command, core_protocol.HookCompletedEvent):
        return {}
    hook = next(
        (
            pending.action
            for pending in pending_actions
            if pending.action.action_id == command.action_id
            and isinstance(pending.action, core_protocol.PostLlmCallHookAction)
        ),
        None,
    )
    if hook is None:
        return {}
    return {
        part.id: _AcceptedToolCall(name=part.name, arguments_json=part.arguments.raw)
        for part in hook.input.candidate.message.content
        if isinstance(part, core_protocol.ModelToolCallPart)
    }


def _tool_call_arguments(arguments_json: str) -> core_protocol.JsonObject:
    try:
        arguments = json.loads(arguments_json)
    except json.JSONDecodeError:
        return {"raw": arguments_json}
    return arguments if isinstance(arguments, dict) else {"value": arguments}


def _record_genai_core_tool_ends(
    state: RuntimeSessionState,
    transition: core_protocol.SessionTransition,
    *,
    time_unix_ms: int,
) -> set[str]:
    """Time Core-executed tool calls that finished, or whose Turn ended first.

    Returns the keys of the operations that ended in this transition. They stay
    in state for the emission after the commit, as agent operations do.
    """
    if not state.genai_core_tool_operations:
        return set()
    settled: set[str] = set()
    for observation in transition.observations:
        if isinstance(observation, core_protocol.ToolExecutionFinishedObservation):
            key = _core_tool_key(observation.turn_id, observation.call_id)
            operation = state.genai_core_tool_operations.get(key)
            if operation is not None and operation.finished_at_unix_ms is None:
                operation.finished_at_unix_ms = time_unix_ms
                settled.add(key)
        elif isinstance(observation, _TURN_ENDED_OBSERVATIONS):
            for key, operation in state.genai_core_tool_operations.items():
                if (
                    operation.turn_id == observation.turn_id
                    and operation.finished_at_unix_ms is None
                ):
                    operation.finished_at_unix_ms = time_unix_ms
                    settled.add(key)
    return settled


def _prune_genai_core_tool_operations(state: RuntimeSessionState, settled: set[str]) -> None:
    """Drop operations that ended before these transitions; their span was emitted."""
    if not state.genai_core_tool_operations:
        return
    state.genai_core_tool_operations = {
        key: operation
        for key, operation in state.genai_core_tool_operations.items()
        if operation.finished_at_unix_ms is None or key in settled
    }


def _core_tool_key(turn_id: str, call_id: str) -> str:
    return f"{turn_id}:{call_id}"


def _prune_genai_agent_operations(
    state: RuntimeSessionState,
    ended_turn_ids: set[str],
    *,
    active_turn_id: str | None,
) -> None:
    """Keep the active Turn's operation and newly ended operations for span emission."""
    if not state.genai_agent_operations:
        return

    state.genai_agent_operations = {
        turn_id: operation
        for turn_id, operation in state.genai_agent_operations.items()
        if turn_id in ended_turn_ids or turn_id == active_turn_id
    }


def _publish_completion_failures(transition: core_protocol.SessionTransition) -> None:
    """Give each failed model completion leaving Core the code the Runtime publishes it with."""

    for observation in transition.observations:
        if isinstance(
            observation,
            core_protocol.TurnFailedObservation | core_protocol.ContextCompactionFailedObservation,
        ):
            observation.error = publish_completion_failure(observation.error)


def _record_idle_start(
    state: RuntimeSessionState, kind: IdleStartKind | None, *, hold_after_stop: str | None
) -> None:
    if kind == "automatic":
        state.idle_starts = state.idle_starts.model_copy(
            update={
                "last_turn_automatic": True,
                "automatic_turns": state.idle_starts.automatic_turns + 1,
            }
        )
        # Re-arm the budget notice in case a restore raised the budget after a prior hold.
        if IDLE_START_BUDGET_NOTICE in state.shown_notices:
            state.shown_notices.remove(IDLE_START_BUDGET_NOTICE)
    elif kind == "controller":
        # The controller's input lifts this agent's own hold and renews its budget only. The
        # holds its stop still has to send stay: each child keeps its hold until this agent
        # writes to it.
        state.idle_starts = state.idle_starts.model_copy(
            update={"last_turn_automatic": False, "held_by_interrupt": False, "automatic_turns": 0}
        )
        # The next hold, and the next spent budget, show their own notice.
        for key in (IDLE_START_HELD_NOTICE, IDLE_START_BUDGET_NOTICE):
            if key in state.shown_notices:
                state.shown_notices.remove(key)
    if hold_after_stop is None:
        return
    # A child already waiting for a hold gets no second one: the first holds it.
    waiting = {hold.session_id for hold in state.idle_starts.children_to_hold}
    state.idle_starts = state.idle_starts.model_copy(
        update={
            "held_by_interrupt": True,
            "children_to_hold": [
                *state.idle_starts.children_to_hold,
                *(
                    hold
                    for hold in _children_to_hold(state, hold_after_stop)
                    if hold.session_id not in waiting
                ),
            ],
        }
    )


def session_uuid_namespace(session_id: str) -> UUID:
    """Stable UUID namespace for deriving replay-identical ids within `session_id`."""
    try:
        return UUID(session_id)
    except ValueError:
        return uuid5(NAMESPACE_OID, session_id)


def _children_to_hold(state: RuntimeSessionState, stop_id: str) -> list[ChildHold]:
    """Each child whose Session may still start a Turn, with the stop that holds it, whose id
    every replay derives the same."""

    namespace = session_uuid_namespace(state.session_id)
    sessions = sorted(
        {
            child.session_id
            for child in state.children.values()
            if isinstance(child, RunningChild | IdleChild | FailedChild)
        },
        key=lambda session_id: session_id.int,
    )
    return [
        ChildHold(
            session_id=session_id, command_id=uuid5(namespace, f"hold:{stop_id}:{session_id}")
        )
        for session_id in sessions
    ]


def _log_dropped_held_input(
    state: RuntimeSessionState, dropped: PendingInput, rejection: core_protocol.CommandRejection
) -> None:
    logger.warning(
        "Held input dropped: Core refuses it at the Turn start",
        session_id=state.session_id,
        input_type=dropped.type,
        notification_id=(
            dropped.notification.id if isinstance(dropped, PendingNotificationInput) else None
        ),
        rejection_code=rejection.code,
    )


def _log_held_idle_start(state: RuntimeSessionState) -> None:
    logger.warning("Idle start held after a stop", session_id=state.session_id)


def _record_terminal_outcomes(
    state: RuntimeSessionState,
    transition: core_protocol.SessionTransition,
    *,
    result_delivery_limits: SessionIntakeLimits | None,
    parent_interruption_id: UUID | None = None,
    interruption_cause: CancelledCause | None = None,
) -> None:
    for observation in transition.observations:
        if isinstance(observation, core_protocol.TurnCompletedObservation):
            terminal = CompletedRuntimeTurn(
                output=[
                    block.model_dump(mode="json", by_alias=True, exclude_none=True)
                    for block in observation.output
                ],
                stop_reason=observation.stop_reason,
            )
        elif isinstance(observation, core_protocol.TurnFailedObservation):
            terminal = FailedRuntimeTurn(error=observation.error)
        elif isinstance(observation, core_protocol.TurnInterruptedObservation):
            terminal = InterruptedRuntimeTurn(
                reason=observation.reason,
                output=[
                    block.model_dump(mode="json", by_alias=True, exclude_none=True)
                    for block in observation.output
                ],
                parent_interruption_id=parent_interruption_id,
                cause=interruption_cause,
            )
        else:
            continue
        # Low-level advance() callers need no driver acknowledgement. Keep only
        # the terminal identity whose outcome remains available to a later driver.
        superseded_turn_ids = state.terminal_turns.keys() - {observation.turn_id}
        state.turns_to_drive = [
            turn_id for turn_id in state.turns_to_drive if turn_id not in superseded_turn_ids
        ]
        state.terminal_turns[observation.turn_id] = terminal
        state.latest_terminal_turn_id = observation.turn_id
        if result_delivery_limits is not None:
            enqueue_terminal_result(state, observation.turn_id, result_delivery_limits)
        prune_terminal_outcomes(state)


def with_catalogs(
    config: core_protocol.HarnessConfig, catalogs: core_protocol.CatalogPlacement | None
) -> core_protocol.HarnessConfig:
    """Return a copy of `config` with normalized `settings.context.catalogs`."""
    normalized = None if catalogs is None or catalogs.mode == "system_prompt" else catalogs
    context = config.settings.context.model_copy(update={"catalogs": normalized})
    settings = config.settings.model_copy(update={"context": context})
    return config.model_copy(update={"settings": settings})


def with_bash(
    config: core_protocol.HarnessConfig, bash: core_protocol.BashSettings
) -> core_protocol.HarnessConfig:
    tools = config.settings.tools.model_copy(update={"bash": bash})
    settings = config.settings.model_copy(update={"tools": tools})
    return config.model_copy(update={"settings": settings})


def moved_checkpoint(
    config: core_protocol.HarnessConfig,
    checkpoint: str,
    *,
    moved_from: core_protocol.HarnessConfig | None,
) -> str:
    """Return `checkpoint` restored under `config` and moved there from `moved_from`.

    Raises when Core refuses the move: the saved context cannot continue under
    the new model facts.
    """
    core = HarnessSession.restore(
        config.core_json(),
        checkpoint,
        moved_from_json=_moved_from_context_json(moved_from),
    )
    try:
        return core.checkpoint()
    finally:
        core.close()


def export_checkpoint_conversation(
    config: core_protocol.HarnessConfig,
    checkpoint: str,
) -> core_protocol.ConversationSeed:
    """Export a full `ConversationSeed` from `checkpoint` restored under `config`."""
    core = HarnessSession.restore(
        config.core_json(),
        checkpoint,
    )
    try:
        return core_protocol.ConversationSeed.model_validate_json(
            core.export_conversation(ForkedContext(mode="forked", turns="all").model_dump_json())
        )
    finally:
        core.close()


@contextmanager
def runtime_state_image_omission(
    runtime: RuntimeSessionState,
) -> Iterator[Callable[[int], tuple[RuntimeSessionState, int, int]]]:
    """Restore ``runtime`` once and yield its older-image omission ladder.

    Each call returns the latest Runtime State, the number of images that call replaced, and
    the number of canonical images still holding bytes. A zero-delta or failed call returns the
    identical latest Runtime State and retained count, without taking another checkpoint. The
    cumulative replacement count is kept only for the first failure log.

    The running Turn's input and the context waiting for the next Turn keep their images. The
    restored Session's next model input replaces the whole conversation, as after any restore.
    A pending model call carries its whole request, older images included, with or without a
    completion history plan: the plan only says what the activity sends. Both are left out, as
    ``_clear_pending_history_plans`` does: the restore renders the request again from the
    smaller checkpoint (``_rebuild_model_call_requests``), without a plan, and the history head
    reconciles on the next call. Its Action's model input can hold them too (a run's first call
    replaces the whole conversation), and the restore replaces that Action with the one Core
    refreshes, so its messages are left out as an empty replacement at the same revision. The
    call whose result waits for Core (``pending_command``) keeps all three, as Core no longer
    renders that call.

    When Core cannot omit images (a pending compaction whose request it cannot refit), it
    changes nothing: the call returns the latest state with a zero delta, and the first such
    error is logged as ``older_image_omission_failed``.
    """
    staged_action_id = runtime.pending_command.action_id if runtime.pending_command else None
    pending_actions = [
        _left_to_core(pending)
        if isinstance(pending, PendingLLMAction) and pending.action.action_id != staged_action_id
        else pending
        for pending in runtime.pending_actions
    ]
    core = HarnessSession.restore(runtime.config.core_json(), runtime.core_checkpoint)
    current = runtime
    omitted = 0
    images_kept = core.held_image_count()
    failed = False

    def keeping(keep_latest: int) -> tuple[RuntimeSessionState, int, int]:
        nonlocal current, omitted, images_kept, failed
        try:
            replaced = core.omit_older_images(keep_latest)
        except ValueError as error:
            if not failed:
                failed = True
                logger.warning(
                    "older_image_omission_failed",
                    keep_latest=keep_latest,
                    images_omitted=omitted,
                    images_kept=images_kept,
                    error=str(error),
                )
            return current, 0, images_kept
        if not replaced:
            return current, 0, images_kept
        omitted += replaced
        checkpoint = core.checkpoint()
        images_kept = core.held_image_count()
        current = current.model_copy(
            update={"core_checkpoint": checkpoint, "pending_actions": pending_actions}
        )
        return current, replaced, images_kept

    try:
        yield keeping
    finally:
        core.close()


def _left_to_core(call: PendingLLMAction) -> PendingLLMAction:
    """``call`` with its request, its plan and its Action's messages left out, for Core to render
    again on restore."""

    model_input = call.action.model_input
    messages = core_protocol.ModelMessageReplace(
        revision=model_input.messages.revision, messages=[]
    )
    return call.model_copy(
        update={
            "completion_request": None,
            "completion_history": None,
            "action": call.action.model_copy(
                update={"model_input": model_input.model_copy(update={"messages": messages})}
            ),
        }
    )


def _clear_pending_history_plans(
    state: RuntimeSessionState,
    inspection: core_protocol.SessionInspection,
    *,
    keep_ids: frozenset[str] = frozenset(),
) -> None:
    """Drop carried completion-history plans and mark rebuildable LLM requests for resync."""
    staged_action_id = (
        state.pending_command.action_id if state.pending_command is not None else None
    )
    rebuildable_ids = {
        pending.action_id
        for pending in inspection.pending_actions
        if pending.action_id != staged_action_id
    }
    cleaned_actions: list[PendingAction] = []
    for pending in state.pending_actions:
        if not isinstance(pending, PendingLLMAction) or pending.action.action_id in keep_ids:
            cleaned_actions.append(pending)
            continue
        updates: dict[str, object] = {}
        if pending.completion_history is not None:
            updates["completion_history"] = None
        if pending.action.action_id in rebuildable_ids and pending.completion_request is not None:
            updates["completion_request"] = None
        cleaned_actions.append(pending.model_copy(update=updates) if updates else pending)
    state.pending_actions = cleaned_actions


def _rebuild_model_call_requests(
    state: RuntimeSessionState, core: HarnessSession, *, time_unix_ms: int
) -> int:
    """Give back each pending model call the request the continue-as-new payload left out.

    Core renders the call's whole model input again from its restored checkpoint (a model-input
    resync), and the request is materialized from it as at its dispatch: the restored model-input
    cache is empty, so the resync's full replacement is what fills it. The Action keeps its ID
    and its place among the pending Actions. Returns the next Core input ID.

    Under the same configuration, the rebuilt request is the dispatched one. Core renders it from
    its context and tool catalogue only: its resync reads no clock, so `time_unix_ms` changes
    nothing. And Core changes neither while the call is pending: a steer or other input waits for
    the Turn's next call, and a change to the input of a pending call would have come as a
    `refresh` directive that the Runtime committed with the call.

    When the new run changed the context settings, restore moved the checkpoint first
    (`_moved_from_context_json`), and the request is rendered under the new settings. It can then
    differ from the dispatched one. The call has not run yet: the new run dispatches it, so it
    gets the input Core holds under the configuration it now runs with.
    """

    input_id = 1
    for index, pending in enumerate(state.pending_actions):
        if not isinstance(pending, PendingLLMAction) or pending.completion_request is not None:
            continue
        payload = core_protocol.HarnessInput(
            input_id=input_id,
            determinism=core_protocol.DeterminismContext(time_unix_ms=time_unix_ms, random_seed=0),
            command=core_protocol.CompletionModelInputResyncRequestedEvent(
                action_id=pending.action.action_id
            ),
        )
        result = core_protocol.parse_apply_result(
            core.apply(payload.model_dump_json(exclude_none=False, by_alias=True))
        )
        if not isinstance(result, core_protocol.AcceptedApplyResult):
            raise RuntimeError(
                f"Core refused to render the model input of carried call "
                f"{pending.action.action_id!r} again: {result!r}"
            )
        input_id += 1
        refreshed = _refreshed_action(result.transition, pending.action.action_id)
        rebuilt = build_pending_action(state, refreshed, time_unix_ms=time_unix_ms)
        if not isinstance(rebuilt, PendingLLMAction):
            raise RuntimeError(
                f"carried model call {pending.action.action_id!r} could not be rebuilt: {rebuilt!r}"
            )
        state.pending_actions[index] = rebuilt.model_copy(
            update={"genai_parent": pending.genai_parent}
        )
    return input_id


def _refreshed_action(
    transition: core_protocol.SessionTransition, action_id: str
) -> core_protocol.LLMCallActionVariant:
    if isinstance(transition.next, core_protocol.ActionsNextAction):
        for directive in transition.next.directives:
            if (
                isinstance(directive, core_protocol.RefreshActionDirective)
                and directive.action.action_id == action_id
            ):
                return directive.action
    raise RuntimeError(f"Core's model-input resync did not refresh model call {action_id!r}")


def _plugin_versions(materialization: SessionMaterialization) -> list[tuple[str, str]]:
    """The `(name, version)` of each plugin `materialization` has on, sorted."""

    return sorted(
        (plugin.target.name, plugin.target.version)
        for plugin in materialization.configuration.plugins
    )


def _with_saved_refusal(
    catalogue: CompletionCatalogueSnapshot | None,
    saved: CompletionCatalogueSnapshot | None,
    *,
    route: tuple[str, str] | None = None,
) -> tuple[CompletionCatalogueSnapshot | None, int | None]:
    """`catalogue` with the lower of its refused image limit and `saved`'s, when both
    answer for the same route, and that limit."""
    if catalogue is None:
        if (
            saved is not None
            and saved.refused_max_images is not None
            and route is not None
            and (saved.endpoint, saved.model) == route
        ):
            endpoint, model = route
            return (
                CompletionCatalogueSnapshot.refusal(
                    endpoint,
                    model,
                    saved.refused_max_images,
                ),
                saved.refused_max_images,
            )
        return None, None
    refused = catalogue.refused_max_images
    if (
        saved is not None
        and saved.refused_max_images is not None
        and (saved.endpoint, saved.model) == (catalogue.endpoint, catalogue.model)
        and (refused is None or saved.refused_max_images < refused)
    ):
        refused = saved.refused_max_images
        catalogue = catalogue.model_copy(update={"refused_max_images": refused})
    return catalogue, refused


def _moved_from_context_json(config: core_protocol.HarnessConfig | None) -> str | None:
    """Return the context settings Core moves a restored checkpoint from, as JSON.

    A move reads only `settings.context` of the configuration the checkpoint was taken
    under. Restore already sends Core the whole new configuration, so sending the old one
    too would serialize and parse a second copy of every tool definition for nothing.
    Unset fields are left out: Core reads a missing field as its default, where a `null`
    would be refused by a field that is not optional.
    """
    if config is None:
        return None
    return config.settings.context.model_dump_json(exclude_none=True)


def _core_token_usage_json(usage: SessionTokenUsage | None) -> str | None:
    """Return the usage a new Core counts on from, as Core's committed token usage JSON."""
    committed = committed_token_usage(usage)
    return committed.model_dump_json() if committed is not None else None


def _record_tool_approval(
    pending_actions: list[PendingAction],
    *,
    previous_actions: list[PendingAction],
    approval_action_id: str,
    approval: ToolApprovalResolution,
) -> list[PendingAction]:
    """Copy how an approval was resolved onto the tool call Action it let Core dispatch."""

    if approval in ("denied", "timed_out"):
        # Core completes a refused approval without dispatching the call: no Action to mark.
        return pending_actions

    approval_action = next(
        (
            pending.action
            for pending in previous_actions
            if isinstance(pending, PendingHostAction)
            and isinstance(pending.action, core_protocol.ApprovalAction)
            and pending.action.action_id == approval_action_id
        ),
        None,
    )
    if approval_action is None:
        return pending_actions
    return [
        pending.model_copy(update={"tool_approval": approval})
        if isinstance(pending, PendingHostAction)
        and isinstance(
            pending.action,
            core_protocol.RuntimeBuiltinToolCallAction | core_protocol.ProvidedToolCallAction,
        )
        and pending.action.turn_id == approval_action.turn_id
        and pending.action.call_id == approval_action.call_id
        and pending.tool_approval is None
        else pending
        for pending in pending_actions
    ]


def _record_action_abandonments(
    state: RuntimeSessionState,
    *,
    previous_actions: list[PendingAction],
    consumed_action_id: str | None,
    report_processes: bool,
) -> None:
    retained_ids = {pending.action.action_id for pending in state.pending_actions}
    queued_ids = {entry.action_id for entry in state.abandonment_outbox}
    for pending in previous_actions:
        action_id = pending.action.action_id
        if action_id == consumed_action_id or action_id in retained_ids or action_id in queued_ids:
            continue
        if (
            isinstance(pending, PendingHostAction)
            and isinstance(pending.action, core_protocol.RuntimeBuiltinToolCallAction)
            and pending.action.call.name == "process.start"
        ):
            marker = build_abandoned_process_start(
                pending.action,
                session_id=state.session_id,
                command_environment=state.config.settings.tools.command_environment,
                limit=state.process_limit,
                with_description=report_processes,
            )
            if marker is not None:
                state.abandoned_process_starts.setdefault(action_id, marker)
            continue
        state.abandonment_outbox.append(
            PendingActionAbandonment(
                pending=pending,
            )
        )


def _record_background_process_notification(
    state: RuntimeSessionState,
    command: core_protocol.Event,
) -> None:
    if not isinstance(command, core_protocol.NotificationEvent):
        return
    source = command.notification.source
    if not isinstance(source, core_protocol.BackgroundProcessNotificationSource):
        return
    record = state.process_records.get(source.process_id)
    if record is None or record.status != source.status or record.exit_code != source.exit_code:
        return
    state.process_records[source.process_id] = record.model_copy(
        update={"notification_submitted": True}
    )


def _record_delivered_background_processes(
    state: RuntimeSessionState,
    transition: core_protocol.SessionTransition,
    *,
    emitted_at: int,
    report: bool,
) -> None:
    for observation in transition.observations:
        if not isinstance(observation, core_protocol.NotificationDeliveredObservation):
            continue
        source = observation.notification.source
        if not isinstance(source, core_protocol.BackgroundProcessNotificationSource):
            continue
        record = state.process_records.get(source.process_id)
        if (
            record is None
            or not record.notification_submitted
            or record.status != source.status
            or record.exit_code != source.exit_code
            or source.process_id in state.delivered_process_ids
        ):
            continue
        state.delivered_process_ids.append(source.process_id)
    _prune_delivered_process_records(state, emitted_at=emitted_at, report=report)


def _prune_delivered_process_records(
    state: RuntimeSessionState, *, emitted_at: int, report: bool
) -> None:
    # The record, not a receipt or Core, keeps a delivered notification from being
    # submitted again, so only records whose delivery is confirmed are removed.
    if len(state.delivered_process_ids) <= DELIVERED_PROCESS_RECORD_LIMIT:
        return
    previous = public_background_processes(state)
    while len(state.delivered_process_ids) > DELIVERED_PROCESS_RECORD_LIMIT:
        del state.process_records[state.delivered_process_ids.pop(0)]
    if report:
        append_background_processes_update(state, previous=previous, emitted_at=emitted_at)


def _reconcile_background_processes_on_rewind(
    state: RuntimeSessionState,
    *,
    removed_process_ids: frozenset[str],
    stopped_process_ids: frozenset[str],
    emitted_at: int,
    report: bool,
) -> bool:
    """Drop cut process notices and replace kept terminal notices with typed `:rewind` ones."""
    reconciled_ids: list[str] = []
    dropped_ids: list[str] = []
    seen_ids: set[str] = set()
    updated_inputs: list[PendingInput] = []
    changed = False

    def mark_seen(process_id: str) -> None:
        if process_id not in seen_ids:
            seen_ids.add(process_id)
            reconciled_ids.append(process_id)

    def add_rewind_notification(
        process_id: str,
        *,
        status: Literal["completed", "failed", "stopped", "orphaned"],
        exit_code: int | None,
    ) -> None:
        updated_inputs.append(
            PendingNotificationInput(
                notification=build_rewind_background_process_notification(
                    process_id,
                    status=status,
                    exit_code=exit_code,
                    stopped_by_rewind=process_id in stopped_process_ids,
                )
            )
        )

    for pending in state.pending_inputs:
        if isinstance(pending, PendingNotificationInput) and isinstance(
            pending.notification.source, core_protocol.BackgroundProcessNotificationSource
        ):
            source = pending.notification.source
            mark_seen(source.process_id)
            if source.process_id in removed_process_ids:
                dropped_ids.append(source.process_id)
                changed = True
            elif pending.notification.id == f"background-process:{source.process_id}:rewind":
                updated_inputs.append(pending)
            else:
                add_rewind_notification(
                    source.process_id, status=source.status, exit_code=source.exit_code
                )
                changed = True
        else:
            updated_inputs.append(pending)

    for process in public_background_processes(state):
        record = state.process_records.get(process.process_id)
        if (
            record is not None
            and record.status != "running"
            and not record.notification_submitted
            and record.process_id not in seen_ids
        ):
            mark_seen(record.process_id)
            changed = True
            if record.process_id in removed_process_ids:
                dropped_ids.append(record.process_id)
            else:
                add_rewind_notification(
                    record.process_id, status=record.status, exit_code=record.exit_code
                )

    state.pending_inputs = updated_inputs
    if not reconciled_ids:
        return changed

    for process_id in reconciled_ids:
        record = state.process_records.get(process_id)
        if record is None:
            continue
        if not record.notification_submitted:
            state.process_records[process_id] = record.model_copy(
                update={"notification_submitted": True}
            )
            changed = True

    for process_id in dropped_ids:
        if process_id in state.process_records and process_id not in state.delivered_process_ids:
            state.delivered_process_ids.append(process_id)
            changed = True

    _prune_delivered_process_records(state, emitted_at=emitted_at, report=report)
    return changed


def _reconcile_stopped_background_processes(
    state: RuntimeSessionState,
    *,
    stopped_process_ids: frozenset[str],
) -> bool:
    """Hold finished process notices for the next Turn after ``stop_background_processes``."""
    reconciled_ids: list[str] = []
    seen_ids: set[str] = set()
    updated_inputs: list[PendingInput] = []
    changed = False

    def mark_seen(process_id: str) -> None:
        if process_id not in seen_ids:
            seen_ids.add(process_id)
            reconciled_ids.append(process_id)

    for pending in state.pending_inputs:
        if isinstance(pending, PendingNotificationInput) and isinstance(
            pending.notification.source, core_protocol.BackgroundProcessNotificationSource
        ):
            source = pending.notification.source
            mark_seen(source.process_id)
            if (
                source.process_id in stopped_process_ids
                and source.status == "stopped"
                and pending.notification.id != f"background-process:{source.process_id}:stopped"
            ):
                updated_inputs.append(
                    PendingNotificationInput(
                        notification=build_stopped_background_process_notification(
                            source.process_id, exit_code=source.exit_code
                        )
                    )
                )
                changed = True
            else:
                updated_inputs.append(pending)
        else:
            updated_inputs.append(pending)

    for process in public_background_processes(state):
        record = state.process_records.get(process.process_id)
        if (
            record is not None
            and record.status != "running"
            and not record.notification_submitted
            and record.process_id not in seen_ids
        ):
            mark_seen(record.process_id)
            changed = True
            notification = (
                build_stopped_background_process_notification(
                    record.process_id, exit_code=record.exit_code
                )
                if record.process_id in stopped_process_ids and record.status == "stopped"
                else build_terminal_notification(record)
            )
            updated_inputs.append(PendingNotificationInput(notification=notification))

    state.pending_inputs = updated_inputs
    for process_id in reconciled_ids:
        record = state.process_records.get(process_id)
        if record is not None and not record.notification_submitted:
            state.process_records[process_id] = record.model_copy(
                update={"notification_submitted": True}
            )
            changed = True
    return changed


def _apply_process_state_update(
    state: RuntimeSessionState,
    update: ProcessStateUpdate,
    *,
    recorded_at_unix_ms: int,
    report: bool,
) -> None:
    """Apply ``update``; with ``report``, stamp new records and queue the public list event."""
    previous = public_background_processes(state)
    state.process_records, state.abandoned_process_starts = apply_process_state_update(
        state.process_records,
        state.abandoned_process_starts,
        update,
        recorded_at_unix_ms=recorded_at_unix_ms if report else None,
    )
    if update.change_cursor is not None:
        state.process_change_cursor = update.change_cursor
    if report:
        append_background_processes_update(state, previous=previous, emitted_at=recorded_at_unix_ms)


__all__ = ["SessionTransaction"]
