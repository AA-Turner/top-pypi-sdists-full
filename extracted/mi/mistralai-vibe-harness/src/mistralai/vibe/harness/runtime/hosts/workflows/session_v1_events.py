"""Publish canonical Runtime events through the Session v1 Workflow contract."""

from collections.abc import Sequence
from typing import ClassVar, assert_never

from mistralai.workflows.protocol.v1.streaming import MAX_EVENT_PAYLOAD_BYTES

from ....app_server import session as harness_session
from ....app_server.session import models as harness_session_models
from ...content_encryption import seal_for_codec, seal_v1_entry, sealed_session_event
from ...logging import get_logger
from ...session.events import state as harness_event_state
from . import session_events as harness_workflow_events
from . import session_v1_wire

logger = get_logger(__name__)


class SessionV1HarnessEventPublisher(harness_workflow_events.WorkflowSessionEventPublisher):
    """Map canonical Runtime events onto Session v1 Workflow tasks.

    ``session_usage_updated`` goes out on the unindexed task type, and only with
    ``publish_unindexed_events``: a reader that does not know that task type stores it as a plain
    custom task, which an encrypted Session refuses. The host sets it when the Session's reader
    asks for that task type.
    """

    publisher_type: ClassVar[str] = "nuage_session_v1_harness"
    withholds_empty_assistant_messages: ClassVar[bool] = True
    # Whether user messages go out; false for a host that publishes each one itself.
    publishes_user_messages: ClassVar[bool] = True
    workflow_task_type: ClassVar[str] = session_v1_wire.SESSION_V1_EVENT_TASK_TYPE
    _session_id: str

    def __init__(
        self,
        *,
        session_id: str,
        root_session_id: str | None = None,
        lifecycle_emitter: harness_workflow_events.WorkflowTaskLifecycleEmitter | None = None,
        lifecycle_batch_emitter: harness_workflow_events.WorkflowTaskLifecycleBatchEmitter
        | None = None,
        publish_unindexed_events: bool = False,
    ) -> None:
        super().__init__(
            lifecycle_emitter=lifecycle_emitter,
            session_id=session_id,
            lifecycle_batch_emitter=lifecycle_batch_emitter,
        )
        self._root_session_id = root_session_id if root_session_id is not None else session_id
        self._publish_unindexed_events = publish_unindexed_events

    def _publication_order(
        self, batch: harness_event_state.SessionEventBatch
    ) -> list[tuple[int, harness_session.SessionEvent]]:
        """The batch's events, each user message's entry after what came with it: its Turn's start
        and status, then its context messages.

        The reader indexes entries as they come, and the model reads each context message before
        its user message, so the reader serves it there too.
        """

        ordered: list[tuple[int, harness_session.SessionEvent]] = []
        held: tuple[int, harness_session.SessionEvent] | None = None
        for event_index, event in enumerate(batch.events):
            if held is not None and not _comes_with_user_message(event, held[1]):
                ordered.append(held)
                held = None
            if isinstance(event, harness_session.HistoryEntryAddedEvent) and _is_user_message(
                event.entry
            ):
                held = (event_index, event)
            else:
                ordered.append((event_index, event))
        if held is not None:
            ordered.append(held)
        return ordered

    def history_task_id(
        self,
        batch: harness_event_state.SessionEventBatch,
        entry: harness_session.HistoryEntry,
    ) -> str:
        # A user message goes out under the id of the command that sent it: the control plane
        # takes its added entry as the proof that the command was accepted.
        command_id = batch.message_commands.get(entry.id)
        return entry.id if command_id is None else command_id

    def project_history_entry(
        self,
        entry: harness_session.HistoryEntry,
    ) -> harness_workflow_events.WorkflowTaskProjection | None:
        if not self.publishes_user_messages and _is_user_message(entry):
            return None
        v1_entry = _to_v1_entry(entry)
        if v1_entry is None:
            logger.debug(
                "Skipping history entry with no Session v1 mapping",
                entry_type=entry.type,
                entry_id=entry.id,
            )
            return None
        state = session_v1_wire.WorkflowSessionV1TaskState(
            session_id=self._session_id,
            root_session_id=self._root_session_id,
            entry=v1_entry,
        ).model_dump(mode="json", exclude_none=True)
        return harness_workflow_events.WorkflowTaskProjection(state=state)

    def project_session_event(
        self,
        event: harness_session.SessionEvent,
        *,
        task_id: str,
    ) -> harness_workflow_events.WorkflowTaskProjection | None:
        del event, task_id
        return None

    async def _publish_one_shot_event(
        self,
        batch: harness_event_state.SessionEventBatch,
        event_index: int,
        event: harness_session.SessionEvent,
    ) -> None:
        # Turn, callback and status transitions are single public events rather than task
        # lifecycle pairs, so each travels on its own task type rather than the history one.
        turn_event = _to_v1_turn_event(event)
        if turn_event is not None:
            await self._emit_started_only(
                batch,
                event_index,
                task_type=session_v1_wire.SESSION_V1_TURN_EVENT_TASK_TYPE,
                state=session_v1_wire.WorkflowSessionV1TurnTaskState(
                    session_id=self._session_id,
                    root_session_id=self._root_session_id,
                    turn_event=turn_event,
                ),
            )
            return

        callback_event = _to_v1_callback_event(event)
        if callback_event is not None:
            await self._emit_started_only(
                batch,
                event_index,
                task_type=session_v1_wire.SESSION_V1_CALLBACK_EVENT_TASK_TYPE,
                state=session_v1_wire.WorkflowSessionV1CallbackTaskState(
                    session_id=self._session_id,
                    callback_event=callback_event,
                ),
            )
            return

        session_event = _to_v1_session_event(event)
        if session_event is not None:
            await self._emit_started_only(
                batch,
                event_index,
                task_type=session_v1_wire.SESSION_V1_STATUS_EVENT_TASK_TYPE,
                state=session_v1_wire.WorkflowSessionV1StatusTaskState(
                    session_id=self._session_id,
                    root_session_id=self._root_session_id,
                    session_event=session_event,
                ),
            )
            return

        if isinstance(event, harness_session_models.SessionUsageUpdatedEvent):
            if self._publish_unindexed_events:
                await self._emit_started_only(
                    batch,
                    event_index,
                    task_type=session_v1_wire.SESSION_V1_UNINDEXED_EVENT_TASK_TYPE,
                    state=session_v1_wire.WorkflowSessionV1UnindexedEventTaskState(event=event),
                )
            return

        await super()._publish_one_shot_event(batch, event_index, event)

    async def _send_tool_call_arguments(self, entry_id: str, json_fragment: str) -> None:
        # Only an in-progress update, with the whole state, on a task that never starts or
        # completes: a control plane that does not know the task type stores nothing for it.
        # The empty initial state says the consumer has no baseline to patch.
        state = session_v1_wire.WorkflowSessionV1ToolCallArgumentsTaskState.model_validate(
            {
                "session_id": self._session_id,
                "root_session_id": self._root_session_id,
                "entry_id": entry_id,
                "json": json_fragment,
            }
        ).model_dump(mode="json", by_alias=True, exclude_none=True)
        await self._emit_lifecycle(
            task_id=f"{entry_id}:arguments",
            task_type=session_v1_wire.SESSION_V1_TOOL_CALL_ARGUMENTS_TASK_TYPE,
            initial_state={},
            in_progress_states=[state],
            completed_state=None,
            failed=False,
            failure_message=None,
            include_started=False,
        )

    async def _emit_started_only(
        self,
        batch: harness_event_state.SessionEventBatch,
        event_index: int,
        *,
        task_type: str,
        state: (
            session_v1_wire.WorkflowSessionV1TurnTaskState
            | session_v1_wire.WorkflowSessionV1StatusTaskState
            | session_v1_wire.WorkflowSessionV1CallbackTaskState
            | session_v1_wire.WorkflowSessionV1UnindexedEventTaskState
        ),
    ) -> None:
        await self._emit_lifecycle(
            task_id=f"{batch.batch_id}:{event_index}",
            task_type=task_type,
            initial_state=state.model_dump(mode="json", exclude_none=True),
            in_progress_states=(),
            completed_state=None,
            failed=False,
            failure_message=None,
        )


def _is_user_message(entry: harness_session.HistoryEntry) -> bool:
    return isinstance(entry, harness_session_models.MessageHistoryEntry) and entry.role == "user"


def _comes_with_user_message(
    event: harness_session.SessionEvent, user_message: harness_session.SessionEvent
) -> bool:
    """Whether `event` is part of what the user message's input brought: the Turn it starts, the
    running status, or a context message of its Turn."""

    if isinstance(event, harness_session.TurnStartedEvent | harness_session.SessionUpdatedEvent):
        return True
    return (
        isinstance(event, harness_session.HistoryEntryAddedEvent)
        and isinstance(user_message, harness_session.HistoryEntryAddedEvent)
        and isinstance(
            event.entry,
            harness_session_models.InputContextMessageHistoryEntry
            | harness_session_models.CapabilityContextMessageHistoryEntry,
        )
        and event.entry.turn_id == user_message.entry.turn_id
    )


def _to_v1_entry(
    entry: harness_session_models.HistoryEntry,
) -> session_v1_wire.WorkflowHistoryEntry | None:
    # The concrete union, not the re-export: that one resolves to Any and assert_never
    # below would never fire.
    if isinstance(entry, harness_session_models.AgentResultContextMessageHistoryEntry):
        return session_v1_wire.WorkflowAgentResultContextMessageHistoryEntry.model_validate(
            entry.model_dump(exclude={"index"})
        )
    if isinstance(entry, harness_session_models.CapabilityContextMessageHistoryEntry):
        return session_v1_wire.WorkflowCapabilityContextMessageHistoryEntry.model_validate(
            entry.model_dump(by_alias=False, exclude={"index"})
        )
    if isinstance(entry, harness_session_models.InputContextMessageHistoryEntry):
        return session_v1_wire.WorkflowInputContextMessageHistoryEntry.model_validate(
            entry.model_dump(by_alias=False, exclude={"index"})
        )
    if isinstance(entry, harness_session_models.AgentContextMessageHistoryEntry):
        return session_v1_wire.WorkflowAgentContextMessageHistoryEntry(
            id=entry.id,
            turn_id=entry.turn_id,
            generation_status=entry.generation_status,
            created_at=entry.created_at,
            updated_at=entry.updated_at,
            annotations=entry.annotations,
            message_id=entry.message_id,
            kind=entry.kind,
            source=entry.source,
            recipient=entry.recipient,
            content=entry.content,
        )
    if isinstance(entry, harness_session_models.MessageHistoryEntry):
        return session_v1_wire.WorkflowMessageHistoryEntry(
            id=entry.id,
            turn_id=entry.turn_id,
            generation_status=entry.generation_status,
            created_at=entry.created_at,
            updated_at=entry.updated_at,
            annotations=entry.annotations,
            role=entry.role,
            content=entry.content,
            outcome=entry.outcome,
        )
    if isinstance(entry, harness_session_models.ReasoningHistoryEntry):
        return session_v1_wire.WorkflowReasoningHistoryEntry(
            id=entry.id,
            turn_id=entry.turn_id,
            generation_status=entry.generation_status,
            created_at=entry.created_at,
            updated_at=entry.updated_at,
            annotations=entry.annotations,
            summary=entry.summary,
            text=entry.text,
        )
    if isinstance(entry, harness_session_models.ToolCallHistoryEntry):
        return session_v1_wire.WorkflowToolCallHistoryEntry(
            id=entry.id,
            turn_id=entry.turn_id,
            generation_status=entry.generation_status,
            created_at=entry.created_at,
            updated_at=entry.updated_at,
            annotations=entry.annotations,
            tool_call_id=entry.tool_call_id,
            tool_kind=entry.tool_kind,
            name=entry.name,
            arguments=entry.arguments,
        )
    if isinstance(entry, harness_session_models.ToolResultHistoryEntry):
        return session_v1_wire.WorkflowToolResultHistoryEntry(
            id=entry.id,
            turn_id=entry.turn_id,
            generation_status=entry.generation_status,
            created_at=entry.created_at,
            updated_at=entry.updated_at,
            annotations=entry.annotations,
            tool_call_id=entry.tool_call_id,
            name=entry.name,
            result=entry.result,
            error=entry.error,
            duration_ms=entry.duration_ms,
            content=entry.content,
            meta=entry.meta,
        )
    if isinstance(entry, harness_session_models.CheckpointHistoryEntry):
        return session_v1_wire.WorkflowCheckpointHistoryEntry(
            id=entry.id,
            turn_id=entry.turn_id,
            generation_status=entry.generation_status,
            created_at=entry.created_at,
            updated_at=entry.updated_at,
            annotations=entry.annotations,
            checkpoint_kind=entry.checkpoint_kind,
            message=entry.message,
            details=entry.details,
        )
    if isinstance(entry, harness_session_models.NoticeHistoryEntry):
        return session_v1_wire.WorkflowNoticeHistoryEntry(
            id=entry.id,
            turn_id=entry.turn_id,
            generation_status=entry.generation_status,
            created_at=entry.created_at,
            updated_at=entry.updated_at,
            annotations=entry.annotations,
            level=entry.level,
            notice_kind=entry.notice_kind,
            message=entry.message,
            details=entry.details,
        )
    if isinstance(entry, harness_session_models.EncryptedHistoryEntry):
        return session_v1_wire.WorkflowEncryptedHistoryEntry(
            id=entry.id,
            turn_id=entry.turn_id,
            generation_status=entry.generation_status,
            created_at=entry.created_at,
            updated_at=entry.updated_at,
            entry_type=entry.entry_type,
            role=entry.role,
            tool_call_id=entry.tool_call_id,
            name=entry.name,
            encrypted=entry.encrypted,
        )
    # No Harness code constructs these four today, so there is nothing to carry yet; the
    # unknown entry and the unknown message are only a reader's fallbacks. Listing them
    # explicitly is what makes assert_never catch a new kind.
    if isinstance(
        entry,
        harness_session_models.UnknownHistoryEntry
        | harness_session_models.UnknownMessageHistoryEntry
        | harness_session_models.PlanHistoryEntry
        | harness_session_models.FileChangeHistoryEntry
        | harness_session_models.ResourceHistoryEntry
        | harness_session_models.ErrorHistoryEntry,
    ):
        return None
    assert_never(entry)


def _to_v1_turn_event(
    event: harness_session.SessionEvent,
) -> session_v1_wire.WorkflowSessionV1TurnEvent | None:
    if isinstance(event, harness_session_models.TurnStartedEvent):
        return session_v1_wire.WorkflowTurnStartedEvent(turn=event.turn)
    if isinstance(event, harness_session_models.TurnUpdatedEvent):
        return session_v1_wire.WorkflowTurnUpdatedEvent(turn=event.turn)
    if isinstance(event, harness_session_models.TurnTerminatedEvent):
        return session_v1_wire.WorkflowTurnTerminatedEvent(turn=event.turn)
    return None


def _to_v1_callback_event(
    event: harness_session.SessionEvent,
) -> session_v1_wire.WorkflowSessionV1CallbackEvent | None:
    if isinstance(event, harness_session_models.CallbackOpenedEvent):
        return session_v1_wire.WorkflowCallbackOpenedEvent(callback=event.callback)
    if isinstance(event, harness_session_models.CallbackResolvedEvent):
        return session_v1_wire.WorkflowCallbackResolvedEvent(
            callback_id=event.callback_id,
            outcome=event.outcome,
            turn_id=event.turn_id,
        )
    return None


def _to_v1_session_event(
    event: harness_session.SessionEvent,
) -> session_v1_wire.WorkflowSessionUpdatedEvent | None:
    # Workflow termination remains the only source for the public terminal session state.
    if isinstance(event, harness_session_models.SessionUpdatedEvent):
        return session_v1_wire.WorkflowSessionUpdatedEvent(session=event.session)
    return None


# The codec replaces the sealed text with its ciphertext in base64, then the event encoder turns
# the state into base64 again (16 bytes per 9).
_MAX_PUBLISHED_SEALED_ENTRY_BYTES = (
    MAX_EVENT_PAYLOAD_BYTES * 9 // 16 - harness_workflow_events.ENTRY_HEADROOM_BYTES
)


class EncryptedSessionV1HarnessEventPublisher(SessionV1HarnessEventPublisher):
    """Publish the Session v1 events of an encrypted Session, with all content sealed.

    Entries go out as ``WorkflowEncryptedHistoryEntry``, callbacks as ``EncryptedCallback`` and
    Turn outputs in ``encrypted_output``. Error texts become a fixed text, cancel reasons are
    dropped, and the Session's title and preview stay empty. A streaming entry sends each update
    as a whole task state whose ``encrypted_patches`` seals the Runtime's patches since the last
    update, because a JSON patch into a sealed value cannot be applied. Live tool call arguments
    are not sent. A publisher an activity rebuilds from ``publisher_type`` seals too; any other
    publisher built for an encrypted Session refuses to start. Experimental.
    """

    publisher_type: ClassVar[str] = "nuage_session_v1_harness_encrypted"
    seals_content: ClassVar[bool] = True

    def __init__(
        self,
        *,
        session_id: str,
        root_session_id: str | None = None,
        lifecycle_emitter: harness_workflow_events.WorkflowTaskLifecycleEmitter | None = None,
        lifecycle_batch_emitter: harness_workflow_events.WorkflowTaskLifecycleBatchEmitter
        | None = None,
        publish_unindexed_events: bool = False,
    ) -> None:
        super().__init__(
            session_id=session_id,
            root_session_id=root_session_id,
            lifecycle_emitter=lifecycle_emitter,
            lifecycle_batch_emitter=lifecycle_batch_emitter,
            publish_unindexed_events=publish_unindexed_events,
        )
        # The Runtime's patches of each started entry that no update has sent yet.
        self._unsent_patches: dict[str, list[harness_session.JsonPatchOperation]] = {}

    def project_history_entry(
        self,
        entry: harness_session.HistoryEntry,
    ) -> harness_workflow_events.WorkflowTaskProjection | None:
        if not self.publishes_user_messages and _is_user_message(entry):
            return None
        v1_entry = _to_v1_entry(entry)
        if v1_entry is None:
            return None
        state = session_v1_wire.WorkflowSessionV1TaskState(
            session_id=self._session_id,
            root_session_id=self._root_session_id,
            entry=seal_v1_entry(v1_entry),
        ).model_dump(mode="json", exclude_none=True)
        return harness_workflow_events.WorkflowTaskProjection(state=state)

    def _published_state_bytes(
        self, state: harness_workflow_events.WorkflowJsonObject
    ) -> tuple[int, int]:
        # An encrypted Session runs only on a worker whose custom event encoding is partial (the
        # Controller fails the Session otherwise); that codec encrypts the sealed text as UTF-8,
        # so its JSON escapes in `state` do not count.
        sealed = session_v1_wire.WorkflowSessionV1TaskState.model_validate(state).entry
        assert isinstance(sealed, session_v1_wire.WorkflowEncryptedHistoryEntry)
        return len(sealed.encrypted.data.encode()), _MAX_PUBLISHED_SEALED_ENTRY_BYTES

    async def _publish_entry_patch(self, event: harness_session.HistoryEntryPatchedEvent) -> None:
        self._unsent_patches.setdefault(event.entry_id, []).extend(event.patches)
        await super()._publish_entry_patch(event)

    async def _send_entry_state(
        self,
        opened: harness_workflow_events._OpenHistoryTask,  # pyright: ignore[reportPrivateUsage]
        entry: harness_session.HistoryEntry,
    ) -> None:
        patches = self._unsent_patches.pop(entry.id, [])
        if not opened.task_started or opened.projection is None:
            # The started state seals the whole entry, so it holds every patch so far.
            await super()._send_entry_state(opened, entry)
            return
        if not patches:
            return
        started_entry = opened.projection.state["entry"]
        state = session_v1_wire.WorkflowSessionV1TaskState.model_validate(
            {
                "session_id": self._session_id,
                "root_session_id": self._root_session_id,
                "entry": started_entry,
                "encrypted_patches": seal_for_codec(
                    [
                        patch.model_dump(mode="json", by_alias=True, exclude_none=True)
                        for patch in patches
                    ]
                ),
            }
        ).model_dump(mode="json", exclude_none=True)
        # No initial state: each update carries its whole state, which the consumer reads as is.
        await self._emit_lifecycle(
            task_id=opened.task_id,
            task_type=self.workflow_task_type,
            initial_state={},
            in_progress_states=[state],
            completed_state=None,
            failed=False,
            failure_message=None,
            include_started=False,
        )

    async def _publish_completed_entry(
        self, entry: harness_session.HistoryEntry, *, task_id: str | None = None
    ) -> None:
        self._unsent_patches.pop(entry.id, None)
        await super()._publish_completed_entry(entry, task_id=task_id)

    async def complete_started_entries(
        self, tasks: Sequence[harness_workflow_events.WorkflowStartedHistoryTask]
    ) -> None:
        # The Agents API cannot apply sealed patches: it leaves a sealed entry open for the worker.
        for task in tasks:
            await self._publish_completed_entry(
                task.entry.model_copy(update={"generation_status": "complete"})
            )

    async def _send_tool_call_arguments(self, entry_id: str, json_fragment: str) -> None:
        del entry_id, json_fragment

    async def _publish_one_shot_event(
        self,
        batch: harness_event_state.SessionEventBatch,
        event_index: int,
        event: harness_session.SessionEvent,
    ) -> None:
        await super()._publish_one_shot_event(batch, event_index, sealed_session_event(event))


__all__ = ["EncryptedSessionV1HarnessEventPublisher", "SessionV1HarnessEventPublisher"]
