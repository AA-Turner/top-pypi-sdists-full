import asyncio
import contextlib
import time
from typing import TYPE_CHECKING, Any, Awaitable, Callable, Dict, List

import structlog
from a2a.types import Part, Task, TaskState
from google.protobuf.json_format import ParseDict, ParseError

from rasa.agents.constants import (
    AGENT_METADATA_SENDER_ID_KEY,
    ASYNC_AGENT_PROCESSING_TIMEOUT_SECONDS,
)
from rasa.api.tracker._exceptions import MissingMandatoryEventPropertiesError
from rasa.core._tracker_store_outage import log_unsolicited_turn_dropped
from rasa.core.a2a_server.proto_convert import as_plain_dict, part_data
from rasa.core.lock_store import LockStore
from rasa.core.tracker_stores.tracker_store import TrackerStore
from rasa.dialogue_understanding.stack.frames.flow_stack_frame import (
    AgentState,
)
from rasa.exceptions import TrackerStoreUnavailable
from rasa.shared.core.constants import (
    ACTION_METADATA_MESSAGE_KEY,
    ACTION_METADATA_TEXT_KEY,
)

if TYPE_CHECKING:
    from rasa.core.processor import MessageProcessor
    from rasa.shared.core.trackers import DialogueStateTracker

logger = structlog.get_logger(__name__)

_STREAM_TASK_KEYS = ("task",)
_STREAM_STATUS_KEYS = ("statusUpdate", "status_update")
_STREAM_ARTIFACT_KEYS = ("artifactUpdate", "artifact_update")

# Upper bound on remembered ``task_id -> conversation_id`` routes. Routes are
# dropped once a task reaches a terminal state; the cap only guards against
# tasks whose terminal update never arrives.
_MAX_TASK_ROUTES = 10_000

_TERMINAL_TASK_STATES = frozenset(
    {
        TaskState.TASK_STATE_COMPLETED,
        TaskState.TASK_STATE_AUTH_REQUIRED,
        TaskState.TASK_STATE_CANCELED,
        TaskState.TASK_STATE_REJECTED,
        TaskState.TASK_STATE_FAILED,
    }
)


def _require_object(document: Dict[str, Any], field: str, variant: str) -> None:
    """Raise when ``document[field]`` is missing or not a JSON object."""
    if not isinstance(document.get(field), dict):
        raise InvalidAsyncTaskUpdateError(
            f"Task update payload: {variant} must include the {field!r} object."
        )


def _task_document(result: Dict[str, Any]) -> Dict[str, Any]:
    """Return a Task document from a bare task or a 1.0 stream response.

    Push notifications send ``MessageToDict(StreamResponse)``, so the task
    sits under ``task``. A ``statusUpdate`` or ``artifactUpdate`` is rebuilt
    into a partial task carrying the event's own ``metadata``; the full task
    metadata (including ``sender_id``) only travels on ``task`` documents, so
    the processor remembers the route per task id (see
    ``AsyncTaskResultProcessor._resolve_conversation_id``).

    The selected variant is checked for its required payload before it is
    parsed: a ``task`` (bare or wrapped) needs ``status``, a ``statusUpdate``
    needs ``status``, and an ``artifactUpdate`` needs ``artifact``. Without this
    check ``ParseDict`` accepts an empty shape and the update would be
    acknowledged, queued, and then silently dropped as
    ``TASK_STATE_UNSPECIFIED``.

    Raises InvalidAsyncTaskUpdateError when the variant is incomplete.
    """
    for key in _STREAM_TASK_KEYS:
        task = result.get(key)
        if isinstance(task, dict):
            _require_object(task, "status", "task")
            return task

    for key in _STREAM_STATUS_KEYS:
        update = result.get(key)
        if isinstance(update, dict):
            _require_object(update, "status", key)
            return {
                "id": update.get("taskId") or update.get("task_id") or "",
                "contextId": update.get("contextId") or update.get("context_id") or "",
                "status": update.get("status"),
                "metadata": update.get("metadata"),
            }

    for key in _STREAM_ARTIFACT_KEYS:
        update = result.get(key)
        if isinstance(update, dict):
            _require_object(update, "artifact", key)
            return {
                "id": update.get("taskId") or update.get("task_id") or "",
                "contextId": update.get("contextId") or update.get("context_id") or "",
                "artifacts": [update["artifact"]],
                "metadata": update.get("metadata"),
            }

    _require_object(result, "status", "task")
    return result


class InvalidAsyncTaskUpdateError(ValueError):
    """Raised when `/agent/task_update` receives an invalid payload."""


class AsyncTaskResultProcessor:
    """Process async A2A task updates from push notifications.

    Updates are queued per-conversation and processed sequentially to
    maintain ordering.
    """

    def __init__(
        self,
        lock_store: LockStore,
        tracker_store: TrackerStore,
        processor: "MessageProcessor",
        on_task_updated: Callable[[str, str], Awaitable[None]] | None = None,
    ) -> None:
        """Initialize the processor with dependencies for persisting task updates."""
        self.lock_store = lock_store
        self.tracker_store = tracker_store
        self.processor = processor
        self.on_task_updated = on_task_updated
        self._task_update_queues: dict[str, asyncio.Queue[Task]] = {}
        self._queue_processor_tasks: dict[str, asyncio.Task[None]] = {}
        # ``task_id -> conversation_id`` learned from the first push that
        # carries ``sender_id``. Later ``task`` bodies cannot move it. 1.0
        # ``statusUpdate`` / ``artifactUpdate`` bodies only carry the event's
        # own metadata, so they are routed through this map.
        self._task_routes: dict[str, str] = {}

    async def stop(self) -> None:
        """Cancel all background queue processors and drop any pending updates."""
        queue_processor_tasks = list(self._queue_processor_tasks.values())
        for task in queue_processor_tasks:
            task.cancel()
        for task in queue_processor_tasks:
            with contextlib.suppress(asyncio.CancelledError):
                await task
        self._task_update_queues.clear()

        # shutdown: OK to drop any remaining tasks in the queues
        self._queue_processor_tasks.clear()
        self._task_routes.clear()

    async def process_push_notification(self, result: Dict[str, Any]) -> bool:
        """Entry point for push notifications.

        Validates payload and enqueues task update for async processing.

        Raises InvalidAsyncTaskUpdateError if the payload is malformed or the
        task cannot be routed to a conversation.
        """
        agent_task = self._parse_task_update(result)
        conversation_id = self._resolve_conversation_id(agent_task)
        if not conversation_id:
            logger.error(
                "async_task_result.process_push_notification.missing_conversation_id",
                task_id=agent_task.id,
            )
            raise InvalidAsyncTaskUpdateError(
                "Task update payload must include sender_id in task metadata, "
                "or follow an earlier update for the same task id that did."
            )

        self._enqueue_task_update(conversation_id, agent_task)
        return True

    def _parse_task_update(self, result: Dict[str, Any]) -> Task:
        """Parse and validate the incoming task update payload.

        Raises InvalidAsyncTaskUpdateError if malformed.
        """
        if not isinstance(result, dict):
            raise InvalidAsyncTaskUpdateError(
                "Task update payload must be a JSON object."
            )

        try:
            agent_task = Task()
            ParseDict(_task_document(result), agent_task, ignore_unknown_fields=True)
        except ParseError as e:
            raise InvalidAsyncTaskUpdateError(
                f"Invalid A2A task update payload: {e}"
            ) from e

        if not agent_task.id:
            raise InvalidAsyncTaskUpdateError(
                "Task update payload must include a task id."
            )

        return agent_task

    def _resolve_conversation_id(self, agent_task: Task) -> str | None:
        """Return the conversation an update belongs to.

        The first ``sender_id`` for a task id wins. A later ``task`` body that
        names a different conversation is rejected and the route is left as it
        is. An update with no metadata uses the remembered route. Routes are
        forgotten once the task is terminal, and also when the bound
        conversation has no tracker or agent frame for the task.
        """
        conversation_id = self._conversation_id_from_task(agent_task)
        if conversation_id:
            self._remember_task_route(agent_task.id, conversation_id)
        else:
            conversation_id = self._task_routes.pop(agent_task.id, None)
            if conversation_id is not None:
                self._task_routes[agent_task.id] = conversation_id

        if agent_task.status.state in _TERMINAL_TASK_STATES:
            self._task_routes.pop(agent_task.id, None)

        return conversation_id

    def _remember_task_route(self, task_id: str, conversation_id: str) -> None:
        """Bind ``task_id`` to ``conversation_id``, or reject a conflicting bind.

        Raises InvalidAsyncTaskUpdateError when the task is already bound to
        another conversation.
        """
        existing = self._task_routes.get(task_id)
        if existing is not None and existing != conversation_id:
            logger.warning(
                "async_task_result.task_route_conflict",
                task_id=task_id,
                conversation_id=existing,
            )
            raise InvalidAsyncTaskUpdateError(
                "Task update payload sender_id does not match the conversation "
                "already bound to this task id."
            )
        if existing == conversation_id:
            self._task_routes.pop(task_id, None)
        while len(self._task_routes) >= _MAX_TASK_ROUTES:
            oldest_task_id = next(iter(self._task_routes))
            self._task_routes.pop(oldest_task_id, None)
        self._task_routes[task_id] = conversation_id

    def _drop_task_route(self, task_id: str, conversation_id: str) -> None:
        """Forget the route when ``conversation_id`` is the one it points at."""
        if self._task_routes.get(task_id) == conversation_id:
            self._task_routes.pop(task_id, None)

    async def _persist_task_update(
        self, conversation_id: str, agent_task: Task
    ) -> bool:
        """Lock conversation and persist task update.

        Retrieves tracker, updates agent frame state, and persists to store.
        """
        logger.info(
            "async_task_result.process_async_task_result",
            conversation_id=conversation_id,
            task_id=agent_task.id,
            task_status=agent_task.status.state,
        )

        updated = False
        async with self.lock_store.lock(conversation_id):
            try:
                tracker = await self.tracker_store.retrieve(conversation_id)
            except MissingMandatoryEventPropertiesError as error:
                # The task result belongs to a conversation that will restart on
                # the user's next message, so there is no frame to update.
                logger.warning(
                    "async_task_result.process_async_task_result"
                    ".unreadable_conversation",
                    task_id=agent_task.id,
                    **error.log_fields,
                )
                self._drop_task_route(agent_task.id, conversation_id)
                return False
            if not tracker:
                logger.debug(
                    "async_task_result.process_async_task_result.tracker_not_found",
                    conversation_id=conversation_id,
                )
                self._drop_task_route(agent_task.id, conversation_id)
                return False

            if self._update_tracker_with_task(tracker, agent_task) is None:
                return False

            await self.processor.save_tracker(tracker)
            updated = True

        return updated

    def _enqueue_task_update(self, conversation_id: str, agent_task: Task) -> None:
        """Add task to conversation queue.

        Starts a background processor if not already running.
        """
        queue = self._task_update_queues.get(conversation_id)
        if queue is None:
            queue = asyncio.Queue()
            self._task_update_queues[conversation_id] = queue

        queue.put_nowait(agent_task)

        current_task = self._queue_processor_tasks.get(conversation_id)
        if current_task is not None and not current_task.done():
            return

        task: asyncio.Task[None] = asyncio.create_task(
            self._process_task_update_queue(conversation_id)
        )
        self._queue_processor_tasks[conversation_id] = task

        def _cleanup(done_task: asyncio.Task[None]) -> None:
            if self._queue_processor_tasks.get(conversation_id) is done_task:
                self._queue_processor_tasks.pop(conversation_id, None)
            with contextlib.suppress(asyncio.CancelledError):
                exc = done_task.exception()
                if exc is not None:
                    logger.error(
                        "async_task_result.process_task_update_queue.error",
                        conversation_id=conversation_id,
                        error=str(exc),
                        exc_info=exc,
                    )

        task.add_done_callback(_cleanup)

    async def _process_task_update_queue(self, conversation_id: str) -> None:
        """Background worker that drains queue for a single conversation.

        Ensures sequential processing.
        """
        queue = self._task_update_queues[conversation_id]

        if queue is None:
            logger.error(
                "async_task_result.process_task_update_queue.no_queue",
                conversation_id=conversation_id,
            )
            return

        while True:
            try:
                agent_task = queue.get_nowait()
            except asyncio.QueueEmpty:
                self._task_update_queues.pop(conversation_id, None)
                return

            try:
                updated = await self._persist_task_update(conversation_id, agent_task)
                if updated:
                    await self._notify_task_updated(conversation_id, agent_task.id)
            except TrackerStoreUnavailable as error:
                # The update is dropped, but its route is kept: the conversation
                # exists, it only could not be read or saved, and a later update
                # for the same task must still find it.
                log_unsolicited_turn_dropped(
                    "async_task_result", conversation_id, error
                )
            except Exception as e:
                logger.error(
                    "async_task_result.process_task_update.error",
                    conversation_id=conversation_id,
                    task_id=agent_task.id,
                    error=str(e),
                    exc_info=e,
                )
            finally:
                queue.task_done()

    async def _notify_task_updated(self, conversation_id: str, task_id: str) -> None:
        """Invoke the on_task_updated callback hook if provided.

        Allows external notification of state changes.
        """
        if self.on_task_updated is None:
            return

        try:
            await self.on_task_updated(conversation_id, task_id)
        except Exception as e:
            logger.error(
                "async_task_result.on_task_updated.error",
                conversation_id=conversation_id,
                task_id=task_id,
                error=str(e),
                exc_info=e,
            )

    @staticmethod
    def _conversation_id_from_task(agent_task: Task) -> str | None:
        """Extract the conversation ID from task metadata."""
        metadata = as_plain_dict(agent_task.metadata)
        if not metadata:
            return None
        conversation_id = metadata.get(AGENT_METADATA_SENDER_ID_KEY)
        return str(conversation_id) if conversation_id else None

    def _update_tracker_with_task(
        self, tracker: "DialogueStateTracker", agent_task: Task
    ) -> bool | None:
        """Map A2A task state to agent frame state and update the tracker stack."""
        agent_frame = tracker.stack.find_agent_stack_frame_by_task_id(agent_task.id)

        if not agent_frame:
            logger.debug(
                "async_task_result.process_async_task_result.agent_frame_not_found",
                agent_task_id=agent_task.id,
            )
            # The binding was learned from an untrusted push. Without a frame
            # it never belonged to this conversation, so a later task body can
            # bind the id again.
            self._drop_task_route(agent_task.id, tracker.sender_id)
            return None

        top_frame = tracker.stack.top()
        if agent_frame != top_frame:
            logger.debug(
                "async_task_result.process_async_task_result.agent_frame_not_on_stack_top",
                task_id=agent_task.id,
                top_frame_name=type(top_frame) if top_frame else None,
            )

        if agent_task.status.state == TaskState.TASK_STATE_WORKING:
            agent_frame.state = AgentState.PROCESSING
            agent_frame.processing_deadline = (
                time.time() + ASYNC_AGENT_PROCESSING_TIMEOUT_SECONDS
            )
            self._set_message_metadata(agent_frame, agent_task)
        elif agent_task.status.state == TaskState.TASK_STATE_INPUT_REQUIRED:
            agent_frame.state = AgentState.WAITING_FOR_INPUT_FROM_PUSH_NOTIFICATION
            agent_frame.processing_deadline = None
            self._set_message_metadata(agent_frame, agent_task)
        elif agent_task.status.state == TaskState.TASK_STATE_COMPLETED:
            agent_frame.state = AgentState.COMPLETED
            agent_frame.processing_deadline = None
            if agent_task.status.message and agent_task.status.message.parts:
                self._set_message_metadata(agent_frame, agent_task)
            else:
                agent_frame.metadata = agent_frame.metadata or {}
                agent_frame.metadata[ACTION_METADATA_MESSAGE_KEY] = None
        elif agent_task.status.state in {
            TaskState.TASK_STATE_AUTH_REQUIRED,
            TaskState.TASK_STATE_CANCELED,
            TaskState.TASK_STATE_REJECTED,
            TaskState.TASK_STATE_FAILED,
        }:
            agent_frame.state = AgentState.TERMINAL
            agent_frame.processing_deadline = None
            self._set_message_metadata(agent_frame, agent_task)
        else:
            logger.debug(
                "async_task_result.process_async_task_result.unsupported_task_state",
                task_id=agent_task.id,
                task_status=agent_task.status.state,
            )
            return None

        stack = tracker.stack
        stack.update_agent_stack_frame(agent_frame)
        tracker.update_stack(stack)
        return True

    def _set_message_metadata(self, agent_frame: Any, agent_task: Task) -> None:
        """Extract message from task status.

        Stores it in agent frame metadata for later rendering.
        """
        agent_frame.metadata = agent_frame.metadata or {}
        message = agent_frame.metadata.get(ACTION_METADATA_MESSAGE_KEY, {})
        if agent_task.status.message:
            message[ACTION_METADATA_TEXT_KEY] = (
                self._generate_response_message_from_parts(
                    agent_task.status.message.parts
                )
            )
        agent_frame.metadata[ACTION_METADATA_MESSAGE_KEY] = message

    @staticmethod
    def _generate_response_message_from_parts(parts: List[Part]) -> str:
        """Convert A2A message parts to a single string.

        Extracts text and file URIs while skipping data parts.
        """
        result = ""
        if not parts:
            return result
        for part in parts:
            if part.HasField("text") and part.text:
                result += part.text + "\n"
            elif part_data(part) is not None:
                continue
            elif part.HasField("url") and part.url:
                # 1.x file URIs are the ``url`` content variant, not a nested file part.
                result += f"File: {part.url}\n"
            else:
                logger.warning(
                    "async_task_result._parts_to_single_message.warning",
                    event_info="Unsupported part type encountered",
                    part_type=part.WhichOneof("content"),
                )
        return result.strip()
