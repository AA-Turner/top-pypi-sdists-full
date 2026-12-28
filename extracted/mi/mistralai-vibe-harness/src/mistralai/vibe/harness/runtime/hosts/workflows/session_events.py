"""Publish canonical Harness Session events through the Workflow event transport."""

import asyncio
import json
import time
from collections.abc import Awaitable, Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, ClassVar, Protocol

import mistralai.workflows as workflows
from mistralai.extra.workflows.encoding.config import PayloadEncryptionMode
from mistralai.workflows.core.config.config import config as workflows_config
from mistralai.workflows.protocol.v1.events import WorkflowEvent
from mistralai.workflows.protocol.v1.streaming import MAX_EVENT_PAYLOAD_BYTES
from pydantic import Field, JsonValue, TypeAdapter

from .... import sandbox_helpers
from ....app_server import session as harness_session
from ....app_server.session import models as harness_session_models
from ...capabilities.models import ProvidedToolInvocationSucceeded
from ...capabilities.partial_results import ActionResultPublisher
from ...logging import get_logger
from ...model import RuntimeModel
from ...session.events.partial_results import build_tool_partial_result_batch
from ...session.events.publisher import SessionEventPublisher
from ...session.events.state import CompletionEventState, SessionEventBatch
from . import task_lifecycle
from .content_encryption import session_content_sealed

WORKFLOW_SESSION_EVENT_TASK_TYPE = "harness_session_event"
SESSION_EVENT_LIFECYCLE_ACTIVITY_NAME = "harness_emit_session_event_lifecycle"
SESSION_EVENT_LIFECYCLES_ACTIVITY_NAME = "harness_emit_session_event_lifecycles"
type WorkflowJsonObject = dict[str, JsonValue]

_JSON_OBJECT_ADAPTER: TypeAdapter[WorkflowJsonObject] = TypeAdapter(WorkflowJsonObject)
_PAYLOAD_ADAPTER: TypeAdapter[Any] = TypeAdapter(Any)
_LIFECYCLE_TIMEOUT = timedelta(seconds=10)
# A model streams many chunks per second, and each live update is one events API request.
_LIVE_UPDATE_DELAY_SECONDS = 0.1
# Annotations kept out of every published entry: a file's previous content is for the Session
# reader that restores files, not for public events.
_PRIVATE_ANNOTATION_KEYS = frozenset({sandbox_helpers.FILE_PREVIOUS_CONTENT_ANNOTATION_KEY})
# Bounds each live partial result send of a tool activity, as for a completion's live output.
_TOOL_RESULT_SEND_TIMEOUT_SECONDS = 5.0
# One request carries lifecycles whose events, counted as posted, total under 1 MB: half the
# events API's 2 MB cap, so the request fits, and so does the activity input that carries them.
_LIFECYCLES_REQUEST_BYTES = 1_000_000
# Counted for each event on top of its state: the envelope (ids, task type, timestamps).
_EVENT_ENVELOPE_BYTES = 1_024
# The events API refuses an event over MAX_EVENT_PAYLOAD_BYTES, and the Workflows SDK then drops
# it with only a log line, so its entry would stay generating for good. A fully encrypting event
# encoder sends the state as base64 (4 bytes per 3).
# Left under each published entry's limit for its event's envelope and, around a sealed entry,
# its plain fields.
ENTRY_HEADROOM_BYTES = 64 * 1024
_MAX_PUBLISHED_ENTRY_BYTES = MAX_EVENT_PAYLOAD_BYTES - ENTRY_HEADROOM_BYTES
_MAX_PUBLISHED_ENCRYPTED_ENTRY_BYTES = MAX_EVENT_PAYLOAD_BYTES * 3 // 4 - ENTRY_HEADROOM_BYTES
_TOOL_RESULT_TOO_LARGE_CODE = "tool_result_too_large_for_history"
# An app's tool call carries its result in this checkpoint entry's `details`, so the entry meets
# the limit above as a tool result entry does.
_APP_TOOL_CALL_CHECKPOINT_KIND = "app_tool_call"

logger = get_logger(__name__)


class WorkflowTaskProjection(RuntimeModel):
    """The complete projected document for one canonical Session value."""

    state: WorkflowJsonObject


class WorkflowCompletionEventTarget(RuntimeModel):
    """Serializable live-output target passed into a completion activity."""

    publisher_type: str
    completion_events: CompletionEventState
    session_id: str | None = None


class WorkflowToolResultTarget(RuntimeModel):
    """Where a provided tool's activity publishes the call's partial results.

    The Workflow passes it to the activity in the activity's own input. `entry` is the call's
    generating result entry as clients last received it, so each change goes out as a patch from
    it.
    """

    publisher_type: str
    session_id: str | None = None
    entry: harness_session.ToolResultHistoryEntry


class WorkflowStartedHistoryTask(RuntimeModel):
    """Activity-owned live task state adopted before terminal publication."""

    entry: harness_session.HistoryEntry


class WorkflowTaskLifecycle(RuntimeModel):
    """One task's lifecycle, as `emit_workflow_task_lifecycle` takes it, for a batch posted at once.

    `initial_state` is `None` when it is the completed state or nothing reads it, as in the
    single-task activity's input.
    """

    task_id: str
    task_type: str
    initial_state: dict[str, Any] | None = None
    in_progress_states: list[dict[str, Any]] = Field(default_factory=list)
    completed_state: dict[str, Any] | None = None
    failed: bool = False
    failure_message: str | None = None
    include_started: bool = True


type WorkflowTaskLifecycleBatchEmitter = Callable[
    [Sequence[WorkflowTaskLifecycle]], Awaitable[None]
]


class WorkflowTaskLifecycleEmitter(Protocol):
    def __call__(
        self,
        *,
        task_id: str,
        task_type: str,
        initial_state: WorkflowJsonObject,
        in_progress_states: Iterable[WorkflowJsonObject],
        completed_state: WorkflowJsonObject | None,
        failed: bool,
        failure_message: str | None,
        include_started: bool = True,
    ) -> Awaitable[None]: ...


class _OpenHistoryTask(RuntimeModel):
    entry: harness_session.HistoryEntry
    task_id: str
    projection: WorkflowTaskProjection | None
    task_started: bool


@dataclass(frozen=True, slots=True)
class _UnsentEntry:
    """An open entry's latest state, unsent."""

    opened: _OpenHistoryTask


@dataclass(frozen=True, slots=True)
class _UnsentArguments:
    """A tool call's argument fragments written since the last send, joined."""

    entry_id: str
    json_fragment: str


class _LiveUpdateBatcher:
    """Send changed history entries from a background task, one send at a time.

    A send goes out `_LIVE_UPDATE_DELAY_SECONDS` after the first change, and carries every entry
    changed and every tool call's arguments written since the previous send, in the order each
    first changed, so clients get them in the model's order. A send that fails or takes longer
    than the timeout is logged and stops all later sends: a consumer may hold a part of it, so a
    later change could not apply.
    """

    def __init__(
        self,
        send_entry: Callable[[_OpenHistoryTask], Awaitable[None]],
        send_arguments: Callable[[str, str], Awaitable[None]],
        *,
        timeout_seconds: float,
    ) -> None:
        self._send_entry = send_entry
        self._send_arguments = send_arguments
        self.timeout_seconds = timeout_seconds
        self._lock = asyncio.Lock()
        # In the order each first changed since the last send, by kind and entry ID.
        self._unsent: dict[tuple[type, str], _UnsentEntry | _UnsentArguments] = {}
        self._task: asyncio.Task[None] | None = None
        self.stopped = False

    def add(self, opened: _OpenHistoryTask) -> None:
        self._unsent[_UnsentEntry, opened.entry.id] = _UnsentEntry(opened)
        self._start()

    def add_arguments(self, entry_id: str, json_fragment: str) -> None:
        key = (_UnsentArguments, entry_id)
        unsent = self._unsent.get(key)
        joined = unsent.json_fragment if isinstance(unsent, _UnsentArguments) else ""
        self._unsent[key] = _UnsentArguments(entry_id, joined + json_fragment)
        self._start()

    def _start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._send_after_delay())

    async def send_unsent(self) -> None:
        async with self._lock:
            if self.stopped:
                return
            unsent = list(self._unsent.values())
            self._unsent.clear()
            try:
                for change in unsent:
                    async with asyncio.timeout(self.timeout_seconds):
                        match change:
                            case _UnsentEntry(opened):
                                await self._send_entry(opened)
                            case _UnsentArguments(entry_id, json_fragment):
                                await self._send_arguments(entry_id, json_fragment)
            except Exception as error:  # noqa: BLE001 - live updates are observational.
                self.stopped = True
                logger.warning(
                    "Harness Workflow live update publication failed; "
                    "live updates stop for this call",
                    error_type=type(error).__name__,
                    exc_info=error,
                )

    async def close(self, *, send_unsent: bool) -> None:
        try:
            if send_unsent:
                await self.send_unsent()
            else:
                self._unsent.clear()
                # A send in flight finishes first, so it cannot reach clients after what the
                # caller sends next, such as the call's result.
                async with self._lock:
                    pass
        finally:
            # Also on cancellation: no send may finish after the call ends.
            self.stopped = True
            task, self._task = self._task, None
            if task is not None:
                task.cancel()
                # Unlike awaiting the task, this raises only the caller's own cancellation.
                await asyncio.wait([task])

    async def _send_after_delay(self) -> None:
        while self._unsent and not self.stopped:
            await asyncio.sleep(_LIVE_UPDATE_DELAY_SECONDS)
            await self.send_unsent()


async def emit_workflow_task_lifecycle_events(
    task_id: str,
    task_type: str,
    initial_state: object,
    in_progress_states: Sequence[object],
    completed_state: object | None,
    failed: bool,
    failure_message: str | None,
    include_started: bool = True,
) -> None:
    """Build one lifecycle batch and publish it in the current event context."""

    task_lifecycle.require_task_lifecycle_event_context()
    await task_lifecycle.publish_task_lifecycle_events(
        _build_task_lifecycle_events(
            task_id,
            task_type,
            initial_state,
            in_progress_states,
            completed_state,
            failed,
            failure_message,
            include_started,
        )
    )


def _build_task_lifecycle_events(
    task_id: str,
    task_type: str,
    initial_state: object,
    in_progress_states: Sequence[object],
    completed_state: object | None,
    failed: bool,
    failure_message: str | None,
    include_started: bool,
) -> list[WorkflowEvent]:
    events: list[WorkflowEvent] = []
    if include_started:
        events.append(
            task_lifecycle.build_task_started_event(
                task_id=task_id,
                task_type=task_type,
                state=initial_state,
            )
        )
    # An update of a task that never starts, given no initial state, such as live tool call
    # arguments, carries its whole state: the consumer has no baseline to apply a patch to.
    # (The payload converter reads a null state as `{}`.)
    consumer_has_baseline = include_started or bool(initial_state)
    previous_state = initial_state
    for state in in_progress_states:
        event = task_lifecycle.build_task_progress_event(
            task_id=task_id,
            task_type=task_type,
            previous_state=previous_state,
            next_state=state,
            consumer_has_baseline=consumer_has_baseline,
        )
        previous_state = state
        if event is not None:
            events.append(event)
    if failed:
        events.append(
            task_lifecycle.build_task_failed_event(
                task_id=task_id,
                task_type=task_type,
                message=failure_message or "task failed",
            )
        )
    elif completed_state is not None:
        events.append(
            task_lifecycle.build_task_completed_event(
                task_id=task_id,
                task_type=task_type,
                state=completed_state,
            )
        )
    return events


@workflows.activity(
    name=SESSION_EVENT_LIFECYCLE_ACTIVITY_NAME,
    start_to_close_timeout=_LIFECYCLE_TIMEOUT,
)
async def emit_workflow_task_lifecycle_activity(
    task_id: str,
    task_type: str,
    # Optional so None survives decoding: the Workflows payload converter turns null into {}
    # for hints that exclude None.
    initial_state: object | None,
    in_progress_states: list[Any],
    completed_state: object | None,
    failed: bool,
    failure_message: str | None,
    include_started: bool = True,
) -> None:
    if initial_state is None:
        # Omitted by the sender when it is the completed state or nothing reads it.
        initial_state = completed_state
    await emit_workflow_task_lifecycle_events(
        task_id,
        task_type,
        initial_state,
        in_progress_states,
        completed_state,
        failed,
        failure_message,
        include_started,
    )


@workflows.activity(
    name=SESSION_EVENT_LIFECYCLES_ACTIVITY_NAME,
    start_to_close_timeout=_LIFECYCLE_TIMEOUT,
)
async def emit_workflow_task_lifecycles_activity(lifecycles: list[WorkflowTaskLifecycle]) -> None:
    """Publish the lifecycles of one request in order, in one events API request.

    `emit_workflow_task_lifecycles` sizes each request under the cap before it schedules this, so
    a retry repeats this request only.
    """

    task_lifecycle.require_task_lifecycle_event_context()
    await task_lifecycle.publish_task_lifecycle_events(
        [
            event
            for lifecycle in lifecycles
            for event in _build_task_lifecycle_events(
                lifecycle.task_id,
                lifecycle.task_type,
                # Omitted by the sender when it is the completed state or nothing reads it.
                lifecycle.completed_state
                if lifecycle.initial_state is None
                else lifecycle.initial_state,
                lifecycle.in_progress_states,
                lifecycle.completed_state,
                lifecycle.failed,
                lifecycle.failure_message,
                lifecycle.include_started,
            )
        ]
    )


async def emit_workflow_task_lifecycles(lifecycles: Sequence[WorkflowTaskLifecycle]) -> None:
    """Activity-wrap the lifecycles of one Session event batch: one activity per request, in order.

    Requests are sized here, before any is scheduled, so each activity posts one request under the
    cap and its retry repeats that request only. A request of one lifecycle, such as one larger
    than the cap, goes through the one-task activity, as a batch of one event does.
    """

    for request in _lifecycle_requests(lifecycles):
        if len(request) > 1:
            await emit_workflow_task_lifecycles_activity(request)
            continue
        [lifecycle] = request
        await emit_workflow_task_lifecycle_activity(
            lifecycle.task_id,
            lifecycle.task_type,
            lifecycle.initial_state,
            lifecycle.in_progress_states,
            lifecycle.completed_state,
            lifecycle.failed,
            lifecycle.failure_message,
            lifecycle.include_started,
        )


def _lifecycle_requests(
    lifecycles: Sequence[WorkflowTaskLifecycle],
) -> list[list[WorkflowTaskLifecycle]]:
    """Split lifecycles, in order, into requests whose events, counted as posted, stay under the
    cap. A lifecycle larger than the cap goes alone."""

    requests: list[list[WorkflowTaskLifecycle]] = []
    request_bytes = 0
    for lifecycle in lifecycles:
        size = _posted_bytes(lifecycle)
        if not requests or request_bytes + size > _LIFECYCLES_REQUEST_BYTES:
            requests.append([])
            request_bytes = 0
        requests[-1].append(lifecycle)
        request_bytes += size
    return requests


def _posted_bytes(lifecycle: WorkflowTaskLifecycle) -> int:
    """At least what a lifecycle's events weigh in a request: each event, with the state it carries.

    task.started carries the initial state, and task.completed the completed one: a lifecycle that
    starts complete carries its state twice. An update carries a patch, counted at most as the
    state it leads to.
    """

    states: list[object] = []
    if lifecycle.include_started:
        states.append(
            lifecycle.completed_state
            if lifecycle.initial_state is None
            else lifecycle.initial_state
        )
    states.extend(lifecycle.in_progress_states)
    if lifecycle.failed:
        states.append(lifecycle.failure_message)
    elif lifecycle.completed_state is not None:
        states.append(lifecycle.completed_state)
    return sum(_EVENT_ENVELOPE_BYTES + len(_PAYLOAD_ADAPTER.dump_json(state)) for state in states)


def build_workflow_task_lifecycle(
    *,
    task_id: str,
    task_type: str,
    initial_state: WorkflowJsonObject,
    in_progress_states: Iterable[WorkflowJsonObject] = (),
    completed_state: WorkflowJsonObject | None = None,
    failed: bool = False,
    failure_message: str | None = None,
    include_started: bool = True,
) -> WorkflowTaskLifecycle:
    """The batched form of one `emit_workflow_task_lifecycle` call, with the same states sent."""

    in_progress = list(in_progress_states)
    # As in `emit_workflow_task_lifecycle`: the initial state is read only to publish
    # task.started or diff progress, and a row that starts complete passes one state as both.
    initial_state_read = include_started or bool(in_progress)
    return WorkflowTaskLifecycle(
        task_id=task_id,
        task_type=task_type,
        initial_state=initial_state
        if initial_state_read and completed_state is not initial_state
        else None,
        in_progress_states=in_progress,
        completed_state=completed_state,
        failed=failed,
        failure_message=failure_message,
        include_started=include_started,
    )


async def emit_workflow_task_lifecycle(
    *,
    task_id: str,
    task_type: str,
    initial_state: WorkflowJsonObject,
    in_progress_states: Iterable[WorkflowJsonObject] = (),
    completed_state: WorkflowJsonObject | None = None,
    failed: bool = False,
    failure_message: str | None = None,
    include_started: bool = True,
) -> None:
    """Activity-wrap Workflow emissions and publish directly inside activities."""

    completed_payload: object | None = None
    if completed_state is not None:
        completed_payload = _PAYLOAD_ADAPTER.dump_python(completed_state, mode="json")
    in_progress_payloads = [
        _PAYLOAD_ADAPTER.dump_python(state, mode="json") for state in in_progress_states
    ]
    # The activity input never repeats a state, so large content enters Workflow history once.
    # The initial state is read only to publish task.started or diff progress, and a row that
    # starts complete passes one state as both: then the activity uses the completed state.
    initial_payload: object | None = None
    initial_state_read = include_started or bool(in_progress_payloads)
    if initial_state_read and completed_state is not initial_state:
        initial_payload = _PAYLOAD_ADAPTER.dump_python(initial_state, mode="json")
    args = [
        task_id,
        task_type,
        initial_payload,
        in_progress_payloads,
        completed_payload,
        failed,
        failure_message,
        include_started,
    ]
    await emit_workflow_task_lifecycle_activity(*args)


# The Runtime's implementation remains canonical when another distribution registers
# the same publisher type before or after this module is imported.
_RUNTIME_PUBLISHER_MODULE_PREFIX = "mistralai.vibe.harness."


def _is_runtime_publisher_module(module: str) -> bool:
    return module.startswith(_RUNTIME_PUBLISHER_MODULE_PREFIX)


class WorkflowSessionEventPublisher(SessionEventPublisher):
    """Workflow transport for canonical cursorless Session events.

    The base class owns stable task identity, canonical open-entry state,
    context-aware publication, and lifecycle ordering. Hosts override complete
    entry projection hooks only; the host-local lifecycle adapter owns JSON patches.
    """

    publisher_type: ClassVar[str] = "harness_session_protocol"
    workflow_task_type: ClassVar[str] = WORKFLOW_SESSION_EVENT_TASK_TYPE
    # Withhold an assistant message with no content until its task has started, so a
    # tool-call-only reply publishes no message row. An entry already shown, such as one a
    # retried completion closes empty, still completes.
    withholds_empty_assistant_messages: ClassVar[bool] = False
    # Whether the publisher seals Session content, so an encrypted Session may use it.
    seals_content: ClassVar[bool] = False
    _publisher_types: ClassVar[dict[str, type["WorkflowSessionEventPublisher"]]] = {}

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        existing = cls._publisher_types.get(cls.publisher_type)
        if existing is None or (
            existing.__module__ == cls.__module__ and existing.__qualname__ == cls.__qualname__
        ):
            cls._publisher_types[cls.publisher_type] = cls
            return
        existing_is_runtime = _is_runtime_publisher_module(existing.__module__)
        incoming_is_runtime = _is_runtime_publisher_module(cls.__module__)
        if existing_is_runtime and not incoming_is_runtime:
            # The stale foreign copy must not shadow the Runtime owner of the type.
            return
        if incoming_is_runtime and not existing_is_runtime:
            # The Runtime owner supersedes a foreign mirror registered earlier.
            cls._publisher_types[cls.publisher_type] = cls
            return
        raise RuntimeError(
            f"Workflow Session event publisher type {cls.publisher_type!r} is already "
            f"registered by {existing.__module__}.{existing.__qualname__}"
        )

    def __init__(
        self,
        *,
        lifecycle_emitter: WorkflowTaskLifecycleEmitter | None = None,
        session_id: str | None = None,
        lifecycle_batch_emitter: WorkflowTaskLifecycleBatchEmitter | None = None,
    ) -> None:
        # Fail closed: a publisher that does not seal would send an encrypted Session's content
        # in clear.
        if session_content_sealed() and not self.seals_content:
            raise RuntimeError(
                f"{type(self).__name__} sends content in clear and cannot publish the events of "
                "an encrypted Session"
            )
        self._lifecycle_emitter = lifecycle_emitter or emit_workflow_task_lifecycle
        # With it, Workflow code posts each batch's lifecycles in one request (`publish`).
        self._lifecycle_batch_emitter = lifecycle_batch_emitter
        # The lifecycles of the batch being posted at once; None when each goes out on its own.
        self._collected_lifecycles: list[WorkflowTaskLifecycle] | None = None
        self._open_history_tasks: dict[str, _OpenHistoryTask] = {}
        self._session_id = session_id
        self._batcher: _LiveUpdateBatcher | None = None

    @property
    def session_id(self) -> str | None:
        return self._session_id

    @classmethod
    def for_completion_target(
        cls,
        target: WorkflowCompletionEventTarget,
        *,
        lifecycle_emitter: WorkflowTaskLifecycleEmitter | None = None,
    ) -> "WorkflowSessionEventPublisher":
        """Create an activity-local publisher for one already-open task."""

        return cls._for_publisher_type(
            target.publisher_type,
            session_id=target.session_id,
            lifecycle_emitter=lifecycle_emitter,
        )

    @classmethod
    def for_tool_result_target(cls, target: WorkflowToolResultTarget) -> ActionResultPublisher:
        """Open the publisher of one provided tool call's partial results, in its activity.

        Patches go out in batches from a background task: close the publisher before the
        activity returns.
        """

        publisher = cls._for_publisher_type(
            target.publisher_type,
            session_id=target.session_id,
            lifecycle_emitter=None,
        )
        return _WorkflowToolPartialResults(publisher, target.entry)

    @classmethod
    def _for_publisher_type(
        cls,
        publisher_type: str,
        *,
        session_id: str | None,
        lifecycle_emitter: WorkflowTaskLifecycleEmitter | None,
    ) -> "WorkflowSessionEventPublisher":
        publisher_class = cls._publisher_types.get(publisher_type)
        if publisher_class is None:
            raise RuntimeError(f"Unknown Workflow Session event publisher type {publisher_type!r}")
        # Only pass session_id when the target carries one, so a subclass whose __init__ predates
        # the session_id parameter is still reconstructed with the lifecycle_emitter-only call.
        if session_id is None:
            return publisher_class(lifecycle_emitter=lifecycle_emitter)
        return publisher_class(
            lifecycle_emitter=lifecycle_emitter,
            session_id=session_id,
        )

    def batch_live_updates(self, *, timeout_seconds: float) -> None:
        """Send entry patches in batches from a background task, until `close_live_updates()`.

        For activities only: Workflow code cannot run a background task. Each send, of patches or
        of another event, is bounded by `timeout_seconds`. A failed send stops all later sends of
        this publisher: a failed patch send is logged, a failed send of another event raises.
        """

        self._batcher = _LiveUpdateBatcher(
            lambda opened: self._send_entry_state(opened, opened.entry),
            self._send_tool_call_arguments,
            timeout_seconds=timeout_seconds,
        )

    async def close_live_updates(self, *, send_unsent: bool) -> None:
        """End the batching, after sending the unsent changes when `send_unsent` is true."""

        batcher = self._batcher
        if batcher is None:
            return
        try:
            await batcher.close(send_unsent=send_unsent)
        finally:
            self._batcher = None

    @property
    def live_updates_running(self) -> bool:
        """Whether `batch_live_updates()` batching is on and no failed send has stopped it."""

        return self._batcher is not None and not self._batcher.stopped

    async def publish(self, batch: SessionEventBatch) -> None:
        batcher = self._batcher
        if batcher is not None and batcher.stopped:
            return
        if batcher is None and self._posts_batch_at_once(batch):
            await self._publish_events_in_one_post(batch)
            return
        try:
            await self._publish_events(batch)
        except BaseException:
            # A consumer may hold a part of the failed send: a later change could not apply.
            if batcher is not None:
                batcher.stopped = True
            raise

    def _posts_batch_at_once(self, batch: SessionEventBatch) -> bool:
        return self._lifecycle_batch_emitter is not None and len(batch.events) > 1

    async def _publish_events_in_one_post(self, batch: SessionEventBatch) -> None:
        """Publish the batch's lifecycles in order, in one request: each awaited post costs a
        round trip, and a batch, such as a Turn start with its context messages, holds several.

        The open entries are restored when the post fails, so the batch publishes again from the
        baselines clients hold, as when the post of one event fails.
        """

        assert self._lifecycle_batch_emitter is not None
        open_history_tasks = {
            entry_id: opened.model_copy() for entry_id, opened in self._open_history_tasks.items()
        }
        self._collected_lifecycles = []
        try:
            await self._publish_events(batch)
            lifecycles = self._collected_lifecycles
            self._collected_lifecycles = None
            if lifecycles:
                await self._lifecycle_batch_emitter(lifecycles)
        except BaseException:
            self._collected_lifecycles = None
            self._open_history_tasks = open_history_tasks
            raise

    async def _emit_lifecycle(
        self,
        *,
        task_id: str,
        task_type: str,
        initial_state: WorkflowJsonObject,
        in_progress_states: Iterable[WorkflowJsonObject],
        completed_state: WorkflowJsonObject | None,
        failed: bool,
        failure_message: str | None,
        include_started: bool = True,
    ) -> None:
        """Send one task's lifecycle, or keep it for the batch being posted at once."""

        if self._collected_lifecycles is not None:
            self._collected_lifecycles.append(
                build_workflow_task_lifecycle(
                    task_id=task_id,
                    task_type=task_type,
                    initial_state=initial_state,
                    in_progress_states=in_progress_states,
                    completed_state=completed_state,
                    failed=failed,
                    failure_message=failure_message,
                    include_started=include_started,
                )
            )
            return
        await self._lifecycle_emitter(
            task_id=task_id,
            task_type=task_type,
            initial_state=initial_state,
            in_progress_states=in_progress_states,
            completed_state=completed_state,
            failed=failed,
            failure_message=failure_message,
            include_started=include_started,
        )

    async def _publish_events(self, batch: SessionEventBatch) -> None:
        for event_index, event in self._publication_order(batch):
            batcher = self._batcher
            if batcher is None or isinstance(
                event,
                harness_session.HistoryEntryPatchedEvent
                | harness_session.ToolCallArgumentsAppendedEvent,
            ):
                await self._publish_event(batch, event_index, event)
                continue
            # Later events go out after the earlier changes.
            await batcher.send_unsent()
            if batcher.stopped:
                return
            async with asyncio.timeout(batcher.timeout_seconds):
                await self._publish_event(batch, event_index, event)

    async def _publish_event(
        self,
        batch: SessionEventBatch,
        event_index: int,
        event: harness_session.SessionEvent,
    ) -> None:
        if isinstance(event, harness_session.HistoryEntryAddedEvent):
            await self._publish_added_entry(
                event.entry, task_id=self.history_task_id(batch, event.entry)
            )
        elif isinstance(event, harness_session.HistoryEntryPatchedEvent):
            await self._publish_entry_patch(event)
        elif isinstance(event, harness_session.ToolCallArgumentsAppendedEvent):
            await self._publish_tool_call_arguments(event)
        elif isinstance(event, harness_session.HistoryEntryCompletedEvent):
            await self._publish_completed_entry(
                event.entry, task_id=self.history_task_id(batch, event.entry)
            )
        else:
            await self._publish_one_shot_event(batch, event_index, event)

    def _publication_order(
        self, batch: SessionEventBatch
    ) -> list[tuple[int, harness_session.SessionEvent]]:
        """The batch's events, each with its index in the batch, in the order they go out."""

        return list(enumerate(batch.events))

    def history_task_id(self, batch: SessionEventBatch, entry: harness_session.HistoryEntry) -> str:
        """The id of the task that carries `entry` from its start to its end: the entry's id."""

        del batch
        return entry.id

    def project_history_entry(
        self,
        entry: harness_session.HistoryEntry,
    ) -> WorkflowTaskProjection | None:
        state = _JSON_OBJECT_ADAPTER.validate_python(
            {
                "type": "history_entry",
                "entry": entry.model_dump(mode="json", by_alias=True, exclude_none=True),
            }
        )
        return WorkflowTaskProjection(state=state)

    def project_session_event(
        self,
        event: harness_session.SessionEvent,
        *,
        task_id: str,
    ) -> WorkflowTaskProjection | None:
        state = _JSON_OBJECT_ADAPTER.validate_python(
            {
                "type": event.type,
                "event": event.model_dump(mode="json", by_alias=True, exclude_none=True),
            }
        )
        return WorkflowTaskProjection(state=state)

    def completion_event_target(
        self,
        completion_events: CompletionEventState | None,
    ) -> WorkflowCompletionEventTarget | None:
        if completion_events is None:
            return None
        return WorkflowCompletionEventTarget(
            publisher_type=self.publisher_type,
            completion_events=completion_events.model_copy(deep=True),
            session_id=self._session_id,
        )

    def tool_result_target(self, entry_id: str) -> WorkflowToolResultTarget | None:
        """Where a tool activity publishes partial results on its result entry, once clients see it.

        `None` when the entry is not a generating tool result this publisher has started.
        """

        opened = self._open_history_tasks.get(entry_id)
        if (
            opened is None
            or not opened.task_started
            or not isinstance(opened.entry, harness_session.ToolResultHistoryEntry)
            or not self._projects_partial_results(opened.entry)
        ):
            return None
        return WorkflowToolResultTarget(
            publisher_type=self.publisher_type,
            session_id=self._session_id,
            entry=opened.entry.model_copy(deep=True),
        )

    def _projects_partial_results(self, entry: harness_session.ToolResultHistoryEntry) -> bool:
        """Whether this publisher's projection of a generating `entry` shows its result at all.

        A projection that leaves it out, such as an older task protocol's, would turn every
        partial result into an empty change: the tool activity then gets no target and opens no
        publisher.
        """

        probe = entry.model_copy(update={"result": "partial result probe"})
        with_result = self.project_history_entry(probe)
        without_result = self.project_history_entry(entry.model_copy(update={"result": None}))
        return with_result is not None and with_result != without_result

    async def complete_started_entries(self, tasks: Sequence[WorkflowStartedHistoryTask]) -> None:
        """Complete the entries of `tasks` as they are: their model call's Turn no longer runs.

        Nothing to do here: the Agents API completes them from the patches it relayed.
        """

    def started_history_tasks(self) -> list[WorkflowStartedHistoryTask]:
        return [
            WorkflowStartedHistoryTask(entry=opened.entry.model_copy(deep=True))
            for opened in self._open_history_tasks.values()
            if opened.task_started
        ]

    def adopt_started_history_tasks(self, tasks: Sequence[WorkflowStartedHistoryTask]) -> None:
        """Adopt activity-owned live baselines before terminal Session events."""

        for task in tasks:
            projection = self._project_public_entry(task.entry, task_started=True)
            if projection is None:
                raise RuntimeError(f"Harness cannot adopt unprojectable entry {task.entry.id!r}")
            self._open_history_tasks[task.entry.id] = _OpenHistoryTask(
                entry=task.entry.model_copy(deep=True),
                task_id=task.entry.id,
                projection=projection,
                task_started=True,
            )

    def _project_public_entry(
        self,
        entry: harness_session.HistoryEntry,
        *,
        task_started: bool,
    ) -> WorkflowTaskProjection | None:
        """Project `entry` without its private annotations, so no host publishes them.

        A tool result whose projection is too large to publish is projected without its result
        while it runs, and as an error that gives its size once complete, so clients see the entry
        complete. The running model still got the result; a Session rebuilt from its history gets
        the error. An app's tool call carries its result in the same way and follows the same
        rule, so the call stays in the history: the events API refuses an entry over its limit,
        and the Workflows SDK drops it with only a log line, which would lose the call itself.
        """

        if (
            self.withholds_empty_assistant_messages
            and not task_started
            and _is_empty_assistant_message(entry)
        ):
            return None
        if not _PRIVATE_ANNOTATION_KEYS.isdisjoint(entry.annotations):
            annotations = {
                key: value
                for key, value in entry.annotations.items()
                if key not in _PRIVATE_ANNOTATION_KEYS
            }
            entry = entry.model_copy(update={"annotations": annotations})
        app_call = _app_tool_call_entry(entry)
        if app_call is not None:
            return self._app_tool_call_within_the_entry_limit(app_call)
        projection = self.project_history_entry(entry)
        if projection is None or not isinstance(entry, harness_session.ToolResultHistoryEntry):
            return projection
        size, limit = self._published_state_bytes(projection.state)
        if size <= limit:
            return projection
        # Annotations and meta go too: they can be as large as the result, as a file's diff is.
        cleared: dict[str, object] = {
            "result": None,
            "content": None,
            "meta": None,
            "annotations": {},
        }
        if entry.generation_status != "complete":
            # A running result may still shrink, so only its completion is an error: clients
            # read `error` before the generation status.
            return self.project_history_entry(entry.model_copy(update=cleared))
        logger.warning(
            "Tool result too large for history, published as an error",
            code=_TOOL_RESULT_TOO_LARGE_CODE,
            session_id=self._session_id,
            entry_id=entry.id,
            tool_name=entry.name,
            publisher_type=self.publisher_type,
            entry_bytes=size,
            limit_bytes=limit,
        )
        # A rebuilt Session gives this message to the model as the call's failure.
        message = (
            "This tool call ran, but its result was not kept in the Session history: it was "
            f"{size} bytes, over the {limit} bytes a history entry can hold (sizes before any "
            "encryption). Do not run the call again only to see its result. If you need it, "
            "call the tool for a narrower result, such as fewer lines or a filter."
        )
        too_large = harness_session_models.ProtocolError(
            code=_TOOL_RESULT_TOO_LARGE_CODE,
            message=message,
            retryable=False,
            details={"entry_bytes": size, "limit_bytes": limit},
        )
        return self.project_history_entry(entry.model_copy(update={**cleared, "error": too_large}))

    def _published_state_bytes(self, state: WorkflowJsonObject) -> tuple[int, int]:
        """The size of `state` as the event encoder encodes it, and the limit it must meet."""

        encryption = workflows_config.worker.temporal_payload_encryption
        if (
            encryption is not None
            and encryption.custom_event_config.mode == PayloadEncryptionMode.FULL
        ):
            # The encoder encrypts `json.dumps(state)`, whose escapes and spaces can triple
            # non-ASCII text, so that is what this measures.
            return len(json.dumps(state)), _MAX_PUBLISHED_ENCRYPTED_ENTRY_BYTES
        return len(_PAYLOAD_ADAPTER.dump_json(state)), _MAX_PUBLISHED_ENTRY_BYTES

    def _app_tool_call_within_the_entry_limit(
        self,
        entry: harness_session_models.CheckpointHistoryEntry,
    ) -> WorkflowTaskProjection | None:
        """An app's tool call, without what makes it too large to publish.

        The app that made the call already has the result, from the call's answer. The entry says
        that the history does not keep it, as an error, so a reader of the Session's events sees
        the call and knows the result is missing, instead of reading an empty content as one.
        """

        projection = self.project_history_entry(entry)
        if projection is None:
            return None
        size, limit = self._published_state_bytes(projection.state)
        if size <= limit:
            return projection
        details = entry.details if isinstance(entry.details, dict) else {}
        # A rebuilt Session, and the host of the app that made the call, read this as its failure.
        # A call that already failed keeps its own code and, while the entry then fits, its own
        # message, so a Hook's skip stays `tool_skipped` with its reason, even when the arguments
        # alone are what is too large.
        failed_message = details.get("error_message")

        def without(dropped: str, *, keep_message: bool) -> dict[str, JsonValue]:
            note = (
                f"Not kept in the Session history: this call's {dropped}, as the entry was {size} "
                f"bytes, over the {limit} bytes one can hold (sizes before any encryption)."
            )
            if keep_message and isinstance(failed_message, str):
                message = f"{failed_message} ({note})"
            else:
                message = (
                    f"{note} The app that made the call got the result or error in the call's "
                    "answer."
                )
            return {
                **details,
                "content": [],
                "structured_content": None,
                "is_error": True,
                "error_code": details.get("error_code") or _TOOL_RESULT_TOO_LARGE_CODE,
                "error_message": message,
            }

        # Each step leaves out more, until the entry fits; the last keeps the call's identity only.
        # A message too large on its own goes before arguments that would fit.
        steps = [
            (left_out, {**without(left_out, keep_message=keep_message), **cleared})
            for left_out, keep_message, cleared in (
                ("result", True, {}),
                ("result and arguments", True, {"arguments": {}}),
                ("result and error message", False, {}),
                ("result, arguments and error message", False, {"arguments": {}}),
            )
        ]
        reduced = None
        left_out, published_bytes = "", size
        for step, details_left in steps:
            reduced = self.project_history_entry(entry.model_copy(update={"details": details_left}))
            if reduced is None:
                return None
            published_bytes = self._published_state_bytes(reduced.state)[0]
            left_out = step
            if published_bytes <= limit:
                break
        log_fields: dict[str, object] = {
            "code": _TOOL_RESULT_TOO_LARGE_CODE,
            "entry_error_code": details.get("error_code"),
            "tool_name": details.get("tool"),
            "session_id": self._session_id,
            "entry_id": entry.id,
            "publisher_type": self.publisher_type,
            "left_out": left_out,
            "entry_bytes": size,
            "published_bytes": published_bytes,
            "limit_bytes": limit,
        }
        if published_bytes > limit:
            # Even the call's identity alone is over the limit: the events API refuses the entry.
            logger.error(
                "App tool call too large for history even with its identity alone", **log_fields
            )
        else:
            logger.warning(
                "App tool call too large for history, published without part of it", **log_fields
            )
        return reduced

    async def _publish_added_entry(
        self, entry: harness_session.HistoryEntry, *, task_id: str
    ) -> None:
        projection = self._project_public_entry(entry, task_started=False)
        if entry.generation_status == "generating":
            self._open_history_tasks[entry.id] = _OpenHistoryTask(
                entry=entry.model_copy(deep=True),
                task_id=task_id,
                projection=projection,
                task_started=False,
            )
            if projection is None:
                return
            await self._emit_lifecycle(
                task_id=task_id,
                task_type=self.workflow_task_type,
                initial_state=projection.state,
                in_progress_states=(),
                completed_state=None,
                failed=False,
                failure_message=None,
            )
            self._open_history_tasks[entry.id].task_started = True
            return
        if projection is None:
            return
        await self._emit_lifecycle(
            task_id=task_id,
            task_type=self.workflow_task_type,
            initial_state=projection.state,
            in_progress_states=(),
            completed_state=projection.state,
            failed=False,
            failure_message=None,
        )

    async def _publish_entry_patch(
        self,
        event: harness_session.HistoryEntryPatchedEvent,
    ) -> None:
        opened = self._open_history_tasks.get(event.entry_id)
        if opened is None:
            raise RuntimeError(f"Harness patched unknown history entry {event.entry_id!r}")
        if opened.entry.index != event.entry_index:
            raise RuntimeError(
                f"Harness patch index {event.entry_index} does not match "
                f"history entry {opened.entry.id!r} at {opened.entry.index}"
            )
        patched_entry = _apply_history_entry_patches(opened.entry, event.patches)
        if self._batcher is not None:
            opened.entry = patched_entry
            self._batcher.add(opened)
            return
        await self._send_entry_state(opened, patched_entry)
        opened.entry = patched_entry

    async def _publish_tool_call_arguments(
        self,
        event: harness_session.ToolCallArgumentsAppendedEvent,
    ) -> None:
        opened = self._open_history_tasks.get(event.entry_id)
        if opened is None or not opened.task_started:
            # Clients never saw the call's entry, so they have nothing to show the arguments on.
            return
        if opened.entry.index != event.entry_index:
            raise RuntimeError(
                f"Harness arguments index {event.entry_index} does not match "
                f"history entry {opened.entry.id!r} at {opened.entry.index}"
            )
        if self._batcher is not None:
            self._batcher.add_arguments(event.entry_id, event.json_fragment)
            return
        await self._send_tool_call_arguments(event.entry_id, event.json_fragment)

    async def _send_tool_call_arguments(self, entry_id: str, json_fragment: str) -> None:
        """Send the arguments the model wrote for the tool call `entry_id` since the last send.

        A host whose protocol has no live tool call arguments sends nothing.
        """

        del entry_id, json_fragment

    async def _send_entry_state(
        self,
        opened: _OpenHistoryTask,
        entry: harness_session.HistoryEntry,
    ) -> None:
        """Send `entry` as a change from the state last sent for it.

        Leaves `opened.entry` to the caller: a batched entry may change during the send.
        """

        entry_id = entry.id
        projection = self._project_public_entry(entry, task_started=opened.task_started)
        if projection is None:
            if opened.task_started:
                raise RuntimeError(f"Harness stopped projecting open history entry {entry_id!r}")
            opened.projection = None
            return
        if opened.task_started:
            if opened.projection is None:
                raise RuntimeError(
                    f"Harness open history entry {entry_id!r} has no projected baseline"
                )
            await self._emit_lifecycle(
                task_id=opened.task_id,
                task_type=self.workflow_task_type,
                initial_state=opened.projection.state,
                in_progress_states=[projection.state],
                completed_state=None,
                failed=False,
                failure_message=None,
                include_started=False,
            )
        else:
            await self._emit_lifecycle(
                task_id=opened.task_id,
                task_type=self.workflow_task_type,
                initial_state=projection.state,
                in_progress_states=(),
                completed_state=None,
                failed=False,
                failure_message=None,
                include_started=True,
            )
        opened.projection = projection
        opened.task_started = True

    async def _publish_completed_entry(
        self, entry: harness_session.HistoryEntry, *, task_id: str | None = None
    ) -> None:
        """Complete `entry` on the task it started on, else on `task_id`, else its own id."""

        opened = self._open_history_tasks.get(entry.id)
        if opened is not None:
            task_id = opened.task_id
        completed_task_id: str = entry.id if task_id is None else task_id
        if opened is not None and opened.entry.index != entry.index:
            raise RuntimeError(
                f"Harness completion index {entry.index} does not match "
                f"history entry {opened.entry.id!r} at {opened.entry.index}"
            )
        projection = self._project_public_entry(
            entry, task_started=opened is not None and opened.task_started
        )
        if projection is None:
            if opened is not None and opened.task_started:
                raise RuntimeError(f"Harness stopped projecting open history entry {entry.id!r}")
            self._open_history_tasks.pop(entry.id, None)
            return
        task_started = opened is not None and opened.task_started
        initial_projection = opened.projection if opened is not None else None
        await self._emit_lifecycle(
            task_id=completed_task_id,
            task_type=self.workflow_task_type,
            initial_state=(initial_projection or projection).state,
            in_progress_states=(),
            completed_state=projection.state,
            failed=False,
            failure_message=None,
            include_started=not task_started,
        )
        if opened is not None:
            self._open_history_tasks.pop(entry.id)

    async def _publish_one_shot_event(
        self,
        batch: SessionEventBatch,
        event_index: int,
        event: harness_session.SessionEvent,
    ) -> None:
        task_id = f"{batch.batch_id}:{event_index}"
        projection = self.project_session_event(
            event,
            task_id=task_id,
        )
        if projection is None:
            return
        await self._emit_lifecycle(
            task_id=task_id,
            task_type=self.workflow_task_type,
            initial_state=projection.state,
            in_progress_states=(),
            completed_state=projection.state,
            failed=False,
            failure_message=None,
        )


class _WorkflowToolPartialResults(ActionResultPublisher):
    """Publish a tool's partial results from its activity, as patches of its generating entry.

    Patches go out in batches from a background task, so a tool that updates its result often
    costs one events API request per batch, and `close()` ends that task.
    """

    def __init__(
        self,
        publisher: WorkflowSessionEventPublisher,
        entry: harness_session.ToolResultHistoryEntry,
    ) -> None:
        self._publisher = publisher
        self._entry_id = entry.id
        self._entry_index = entry.index
        self._sequence = 0
        # The Workflow already started the entry's task: patches build on the state it sent.
        publisher.adopt_started_history_tasks([WorkflowStartedHistoryTask(entry=entry)])
        publisher.batch_live_updates(timeout_seconds=_TOOL_RESULT_SEND_TIMEOUT_SECONDS)

    async def publish(self, partial: ProvidedToolInvocationSucceeded) -> None:
        batch = build_tool_partial_result_batch(
            entry_id=self._entry_id,
            entry_index=self._entry_index,
            partial=partial,
            emitted_at=time.time_ns() // 1_000_000,
            sequence=self._sequence,
        )
        self._sequence += 1
        await self._publisher.publish(batch)

    async def close(self, *, send_unsent: bool) -> None:
        await self._publisher.close_live_updates(send_unsent=send_unsent)


WorkflowSessionEventPublisher._publisher_types[WorkflowSessionEventPublisher.publisher_type] = (
    WorkflowSessionEventPublisher
)


def _app_tool_call_entry(
    entry: harness_session.HistoryEntry,
) -> harness_session_models.CheckpointHistoryEntry | None:
    """`entry` when it records an app's tool call, which carries the call's result."""

    if (
        isinstance(entry, harness_session_models.CheckpointHistoryEntry)
        and entry.checkpoint_kind == _APP_TOOL_CALL_CHECKPOINT_KIND
    ):
        return entry
    return None


def _is_empty_assistant_message(entry: harness_session.HistoryEntry) -> bool:
    if (
        not isinstance(entry, harness_session_models.MessageHistoryEntry)
        or entry.role != "assistant"
    ):
        return False
    return all(
        isinstance(block, harness_session_models.TextContentBlock) and not block.text
        for block in entry.content
    )


def _apply_history_entry_patches(
    entry: harness_session.HistoryEntry,
    patches: list[harness_session.JsonPatchOperation],
) -> harness_session.HistoryEntry:
    document: JsonValue = entry.model_dump(mode="json", by_alias=True, exclude_none=False)
    for patch in patches:
        if isinstance(patch, harness_session.JsonPatchAppendOperation):
            _append_json_pointer(document, patch.path, patch.value)
        elif isinstance(patch, harness_session.JsonPatchAddOperation):
            _add_json_pointer(document, patch.path, patch.value)
        else:
            raise ValueError(f"Unsupported Harness history patch {patch.op!r} at {patch.path!r}")
    return harness_session.HistoryEntryAdapter.validate_python(document)


def _append_json_pointer(document: JsonValue, pointer: str, value: str) -> None:
    target = _resolve_json_pointer(document, pointer)
    if not isinstance(target, str):
        raise ValueError(f"Harness append path {pointer!r} does not target a string")
    parent, key = _resolve_json_pointer_parent(document, pointer)
    if isinstance(parent, list):
        parent[int(key)] = target + value
        return
    if isinstance(parent, dict):
        parent[key] = target + value
        return
    raise ValueError(f"Harness append path {pointer!r} has no mutable parent")


def _add_json_pointer(document: JsonValue, pointer: str, value: JsonValue) -> None:
    parent, key = _resolve_json_pointer_parent(document, pointer)
    if isinstance(parent, list):
        if key == "-":
            parent.append(value)
        else:
            parent.insert(int(key), value)
        return
    if isinstance(parent, dict):
        parent[key] = value
        return
    raise ValueError(f"Harness add path {pointer!r} has no mutable parent")


def _resolve_json_pointer(document: JsonValue, pointer: str) -> JsonValue:
    current = document
    for token in _json_pointer_tokens(pointer):
        if isinstance(current, list):
            current = current[int(token)]
        elif isinstance(current, dict):
            current = current[token]
        else:
            raise ValueError(f"JSON pointer {pointer!r} traverses a scalar")
    return current


def _resolve_json_pointer_parent(
    document: JsonValue,
    pointer: str,
) -> tuple[list[JsonValue] | WorkflowJsonObject, str]:
    tokens = _json_pointer_tokens(pointer)
    if not tokens:
        raise ValueError("Cannot append to the JSON document root")
    parent_pointer = "/" + "/".join(_encode_json_pointer_token(token) for token in tokens[:-1])
    parent = document if len(tokens) == 1 else _resolve_json_pointer(document, parent_pointer)
    if not isinstance(parent, list | dict):
        raise ValueError(f"JSON pointer {pointer!r} has a scalar parent")
    return parent, tokens[-1]


def _json_pointer_tokens(pointer: str) -> list[str]:
    if not pointer.startswith("/"):
        raise ValueError(f"Invalid JSON pointer {pointer!r}")
    return [token.replace("~1", "/").replace("~0", "~") for token in pointer[1:].split("/")]


def _encode_json_pointer_token(token: str) -> str:
    return token.replace("~", "~0").replace("/", "~1")


__all__ = [
    "SESSION_EVENT_LIFECYCLES_ACTIVITY_NAME",
    "SESSION_EVENT_LIFECYCLE_ACTIVITY_NAME",
    "WORKFLOW_SESSION_EVENT_TASK_TYPE",
    "WorkflowCompletionEventTarget",
    "WorkflowJsonObject",
    "WorkflowSessionEventPublisher",
    "WorkflowStartedHistoryTask",
    "WorkflowTaskLifecycle",
    "WorkflowTaskLifecycleBatchEmitter",
    "WorkflowTaskLifecycleEmitter",
    "WorkflowTaskProjection",
    "WorkflowToolResultTarget",
    "build_workflow_task_lifecycle",
    "emit_workflow_task_lifecycle_activity",
    "emit_workflow_task_lifecycle_events",
    "emit_workflow_task_lifecycles",
    "emit_workflow_task_lifecycles_activity",
]
