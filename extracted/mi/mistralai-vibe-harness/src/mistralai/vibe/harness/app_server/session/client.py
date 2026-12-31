"""Stateful consumer ergonomics over the stateless Session Protocol."""

import asyncio
import contextlib
from collections import deque
from collections.abc import AsyncGenerator, AsyncIterator, Callable, Collection, Set
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel

from ...session_values import EXPERIMENTAL, warn_experimental
from .client_callbacks import CallbackHandler, ClientCallbackProvider
from .file_upload import FileUploader
from .models.base import SessionModel
from .models.callbacks import CallbackKind, CallbackResult
from .models.common import DEFAULT_INTERRUPT_REASON, EventId, OutputType, SessionId, TurnId
from .models.configuration import AgentHarnessState
from .models.content import ContentBlock, EmbeddedResourceContentBlock, ResourceLinkContentBlock
from .models.events import (
    ClientEvent,
    Event,
    EventBatch,
    TransportHeartbeat,
    TransportStreamEnded,
    TransportStreamStarted,
    TurnTerminatedEvent,
)
from .models.state import ListPageRequest, PageRequest, SessionState
from .procedures.session import (
    BackgroundProcessOutputChunk,
    BackgroundProcessOutputParams,
    BackgroundProcessStopParams,
    BackgroundProcessStopResponse,
    BranchingRewindParams,
    BranchingRewindResponse,
    CallbackResultParams,
    CallbackResultResponse,
    CatalogArchiveParams,
    CatalogArchiveResponse,
    CatalogListParams,
    CatalogListResponse,
    CatalogRenameParams,
    CatalogRenameResponse,
    ConfigReadParams,
    ConfigReadResponse,
    ConfigWriteParams,
    ConfigWriteResponse,
    ContextMessage,
    EventsReadParams,
    InfoParams,
    InfoResponse,
    InstructionsDeleteParams,
    InstructionsDeleteResponse,
    InstructionsUpsertParams,
    InstructionsUpsertResponse,
    MessageSendParams,
    MessageSendResponse,
    PluginInfoParams,
    PluginInfoResponse,
    PluginReloadParams,
    PluginReloadResponse,
    RootsScope,
    SessionCancelParams,
    SessionCancelResponse,
    SessionCatalogScope,
    SessionCompactParams,
    SessionCompactResponse,
    SessionForkParams,
    SessionForkResponse,
    SessionHistoryClearParams,
    SessionHistoryClearResponse,
    SessionHistoryListParams,
    SessionHistoryListResponse,
    SessionReadParams,
    SessionReadResponse,
    SessionStartParams,
    SessionStartResponse,
    SessionTurnsListParams,
    SessionTurnsListResponse,
    SubagentsListParams,
    SubagentsListResponse,
    TurnInterruptParams,
    TurnInterruptResponse,
    TurnStartParams,
    TurnStartResponse,
    TurnSteerParams,
    TurnSteerResponse,
)
from .state_reducer import SessionEventSequenceError, reduce_session_event
from .transport import (
    SessionEventStreamLostError,
    SessionTerminatedError,
    SessionTransport,
    UnsupportedSessionProcedureError,
)


class SessionNotAttachedError(RuntimeError):
    """Raised when a session-bound convenience method has no active session."""


@dataclass(frozen=True, slots=True)
class _EventStreamFailure:
    error: BaseException


class _EventStreamEndedError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class _QueuedEvent:
    event: ClientEvent


_EVENT_STREAM_ENDED = object()
type _SubscriberItem = _QueuedEvent | _EventStreamFailure | object


@dataclass(frozen=True, slots=True)
class _Subscriber:
    id: int
    queue: asyncio.Queue[_SubscriberItem]


@dataclass(slots=True)
class _PendingDelivery:
    event_id: EventId
    subscriber_ids: set[int]


class SessionClient:
    """Compose stateless Session procedures for one currently attached session."""

    def __init__(
        self,
        transport: SessionTransport,
        *,
        uploader: FileUploader | None = None,
    ) -> None:
        self._transport = transport
        self._uploader = uploader
        self._closed = False
        self._state: SessionState | None = None
        # State is reduced when an event is received. Transport reconnects must
        # therefore resume after the latest received event, while the public
        # cursor advances only after every current subscriber consumes it.
        self._last_event_id: EventId | None = None
        self._latest_received_event_id: EventId | None = None
        self._event_task: asyncio.Task[None] | None = None
        self._event_subscribers: dict[int, _Subscriber] = {}
        self._next_subscriber_id = 0
        self._pending_deliveries: deque[_PendingDelivery] = deque()
        self._callback_providers: set[ClientCallbackProvider] = set()
        self._snapshot_lock = asyncio.Lock()
        self._replacing_snapshot = False

    async def __aenter__(self) -> "SessionClient":
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: object | None,
    ) -> None:
        del exc_type, traceback
        try:
            await self.close()
        except BaseException as cleanup_error:
            if exc_value is None:
                raise
            exc_value.add_note(f"Session client cleanup failed: {cleanup_error!r}")

    @property
    def state(self) -> SessionState:
        if self._state is None:
            raise SessionNotAttachedError("The Session client is not attached to a session")
        return self._state

    @property
    def session_id(self) -> str:
        return self.state.session.id

    @property
    def last_event_id(self) -> EventId:
        if self._last_event_id is None:
            raise SessionNotAttachedError("The Session client has no event cursor")
        return self._last_event_id

    async def request[ResultT: SessionModel](
        self,
        method: str,
        params: SessionModel,
        result_type: type[ResultT],
    ) -> ResultT:
        """Call a typed shared or namespaced Session procedure."""

        return await self._transport.request(method, params, result_type)

    async def upload_file(
        self,
        source: str | Path | bytes | AsyncIterator[bytes],
        *,
        name: str | None = None,
        media_type: str | None = None,
    ) -> EmbeddedResourceContentBlock | ResourceLinkContentBlock:
        """Make a caller-local file available as content for a Session message.

        Local NoSandbox clients embed a bounded snapshot. Other local clients store an
        immutable Session File and return its stable link, valid for the Session lifetime.
        Neither submits a message, and other clients refuse before reading the source. Paths
        never disclose the caller's directory. Bytes and streams require name=.
        """
        if self._uploader is None:
            raise UnsupportedSessionProcedureError(
                method="upload_file",
                backend=type(self._transport).__name__,
                reason="File uploads are not available in the current configuration.",
            )
        if self._closed:
            raise SessionTerminatedError("The Session client is closed")
        return await self._uploader(
            self.session_id,
            source,
            name=name,
            media_type=media_type,
        )

    async def info(self, params: InfoParams | None = None) -> InfoResponse:
        return await self.request("app_server/info", params or InfoParams(), InfoResponse)

    async def list_subagents(self, *, page: ListPageRequest | None = None) -> SubagentsListResponse:
        """List the direct children of this session, newest first, one page at a time."""
        return await self.request(
            "app_server/subagents/list",
            SubagentsListParams(parent_session_id=self.session_id, page=page or ListPageRequest()),
            SubagentsListResponse,
        )

    async def list_catalog(
        self,
        *,
        scope: SessionCatalogScope | None = None,
        include_archived: bool = False,
        page: ListPageRequest | None = None,
    ) -> CatalogListResponse:
        """Read ordinary summaries without attaching to or loading their execution."""
        return await self.request(
            "app_server/catalog/list",
            CatalogListParams(
                scope=scope or RootsScope(),
                include_archived=include_archived,
                page=page or ListPageRequest(),
            ),
            CatalogListResponse,
        )

    async def rename_session(self, title: str | None) -> CatalogRenameResponse:
        return await self.request(
            "app_server/catalog/rename",
            CatalogRenameParams(session_id=self.session_id, title=title),
            CatalogRenameResponse,
        )

    async def archive_session(self, archived: bool = True) -> CatalogArchiveResponse:
        return await self.request(
            "app_server/catalog/archive",
            CatalogArchiveParams(session_id=self.session_id, archived=archived),
            CatalogArchiveResponse,
        )

    async def start_session(self, params: SessionStartParams) -> SessionStartResponse:
        response = await self.request("app_server/session/start", params, SessionStartResponse)
        await self.adopt_session_snapshot(response.state, response.last_event_id)
        return response

    async def fork_session(self, params: SessionForkParams) -> SessionForkResponse:
        response = await self.request("app_server/session/fork", params, SessionForkResponse)
        await self.adopt_session_snapshot(response.state, response.last_event_id)
        return response

    async def compact_session(self, instructions: str | None = None) -> SessionCompactResponse:
        response = await self.request(
            "app_server/session/compact",
            SessionCompactParams(session_id=self.session_id, instructions=instructions),
            SessionCompactResponse,
        )
        await self.adopt_session_snapshot(response.state, response.last_event_id)
        return response

    async def rewind_session(
        self,
        before_message_entry_id: str,
        *,
        idempotency_key: str | None = None,
        running_processes: Annotated[Literal["refuse", "stop"], EXPERIMENTAL] = "refuse",
    ) -> BranchingRewindResponse:
        """Rewind this Session in place to just before one of its user messages.

        The message and everything after it leave the model context and the history; the
        response's `rewound_message_entry` is the removed message, to edit and send again.
        Raises `SessionBusyError` while the Session has work in progress (including a running
        background process under `running_processes="refuse"`), `SessionBackgroundProcessError`
        if stopping a running process fails under `running_processes="stop"`, and
        `SessionRewindRejectedError` when it cannot cut at that entry; its `code` says why.
        Neither `SessionBusyError` nor `SessionRewindRejectedError` changes anything. Raises
        `SessionRewindPendingError` when the rewind is saved but not yet published: it has
        happened. Retry: with the same `idempotency_key` the retry returns the answer; without
        a key it is rejected with `unknown_entry` once the rewind is published.

        Args:
            before_message_entry_id: History entry ID of the user message to rewind before.
            idempotency_key: Optional caller-supplied key for safe retries.
            running_processes: Experimental. What to do when background processes are still
                running: `"refuse"` (the default) raises `SessionBusyError`; `"stop"` validates
                the rewind first, stops running processes without starting a Turn, and reconciles
                their notices with the cut.
        """
        if running_processes != "refuse":
            warn_experimental("running_processes=", stacklevel=2)
        response = await self.request(
            "app_server/branching/rewind",
            BranchingRewindParams(
                idempotency_key=idempotency_key,
                session_id=self.session_id,
                before_message_entry_id=before_message_entry_id,
                running_processes=running_processes,
            ),
            BranchingRewindResponse,
        )
        await self.adopt_session_snapshot(response.state, response.last_event_id)
        return response

    async def clear_session_history(
        self, *, idempotency_key: str | None = None
    ) -> SessionHistoryClearResponse:
        response = await self.request(
            "app_server/session/history/clear",
            SessionHistoryClearParams(idempotency_key=idempotency_key, session_id=self.session_id),
            SessionHistoryClearResponse,
        )
        await self.adopt_session_snapshot(response.state, response.last_event_id)
        return response

    async def read_session(
        self,
        *,
        history: PageRequest | None = None,
        turns: PageRequest | None = None,
    ) -> SessionReadResponse:
        """Replace attached state and cursor only when the response is not paginated."""

        response = await self.request(
            "app_server/session/read",
            SessionReadParams(session_id=self.session_id, history=history, turns=turns),
            SessionReadResponse,
        )
        if history is None and turns is None:
            await self.adopt_session_snapshot(response.state, response.last_event_id)
        return response

    async def adopt_session_snapshot(self, state: SessionState, last_event_id: EventId) -> None:
        """Atomically replace local state and restart attached event readers."""

        async with self._snapshot_lock:
            self._replacing_snapshot = True
            try:
                await self._replace_session_snapshot(state, last_event_id)
            finally:
                self._replacing_snapshot = False
                task = self._event_task
                if self._event_subscribers and (task is None or task.done() or task.cancelling()):
                    self._event_task = asyncio.create_task(
                        self._pump_events(100), name=f"session-events:{self.session_id}"
                    )

    async def _replace_session_snapshot(self, state: SessionState, last_event_id: EventId) -> None:
        if self._state is not None and self.session_id != state.session.id:
            await self._close_callback_providers()
        event_task = self._event_task
        if event_task is not None and not event_task.done():
            event_task.cancel()
            await asyncio.gather(event_task, return_exceptions=True)
        self._event_task = None
        self._pending_deliveries.clear()
        for subscriber in self._event_subscribers.values():
            while not subscriber.queue.empty():
                subscriber.queue.get_nowait()
        self._state = state
        self._last_event_id = last_event_id
        self._latest_received_event_id = last_event_id
        for provider in self._callback_providers:
            provider.refresh()

    async def list_history(
        self,
        *,
        turn_id: TurnId | None = None,
        page: PageRequest | None = None,
    ) -> SessionHistoryListResponse:
        return await self.request(
            "app_server/session/history/list",
            SessionHistoryListParams(
                session_id=self.session_id,
                turn_id=turn_id,
                page=page or PageRequest(),
            ),
            SessionHistoryListResponse,
        )

    async def list_turns(self, page: PageRequest | None = None) -> SessionTurnsListResponse:
        return await self.request(
            "app_server/session/turns/list",
            SessionTurnsListParams(session_id=self.session_id, page=page or PageRequest()),
            SessionTurnsListResponse,
        )

    async def send_message(
        self,
        message: list[ContentBlock] | None = None,
        *,
        message_entry_id: str | None = None,
        idempotency_key: str | None = None,
        context_messages: list[ContextMessage] | None = None,
        output_type: type[BaseModel] | OutputType | None = None,
    ) -> MessageSendResponse:
        """Start a Turn when none is active, else steer the active Turn.

        With `message=None`, it sends `context_messages` only: they start a Turn
        when none is active and steer the active Turn otherwise, and the receipt
        names that Turn but no entry. Public history shows them only for a Turn
        they start, as that Turn's first entries. To add context between Turns
        without starting one, call `steer_turn` with `message=None` instead.

        The receipt is returned once the message is durably accepted. Its
        `steered` is true when the message joined the running Turn and false
        when it started one; a host that does not report it leaves it out.
        `SessionBusyError` is raised when the Session cannot take the message yet,
        after the transport's busy retries, if it has any. `SessionMessageRejectedError` is
        raised when the Session refuses the message. An empty or all-blank-text
        message raises `pydantic.ValidationError` before anything is sent. The
        idempotency key defaults to `message_entry_id`. The model reads each of
        `context_messages` in a `<Context>` block at the start of the message;
        with a message, public history records each one after it, as a `context` message of kind
        `input`. A transport that
        cannot deliver them raises `UnsupportedSessionProcedureError`. `output_type`
        applies to the Turn the message starts; a steer accepts only the active Turn's output type.
        """

        return await self.request(
            "app_server/session/message/send",
            MessageSendParams(
                idempotency_key=idempotency_key or message_entry_id,
                session_id=self.session_id,
                message_entry_id=message_entry_id,
                message=message,
                context_messages=context_messages or [],
                output_type=_to_output_type(output_type),
            ),
            MessageSendResponse,
        )

    async def upsert_instructions(
        self, key: str, content: str, *, idempotency_key: str | None = None
    ) -> InstructionsUpsertResponse:
        """Set the instructions held under `key`, replacing any text the key held.

        The change starts no Turn: the running Turn's model reads it at its next call, or the
        next Turn's first call reads it. After a compaction the model reads only the newest
        text for each key. `SessionInstructionsRejectedError` is raised when the instructions
        do not fit the room the Session gives them; nothing is applied. An invalid key or blank
        content raises `pydantic.ValidationError` before anything is sent. The idempotency key
        defaults to a new one per call; reuse one to retry the same change safely.
        """

        return await self.request(
            "app_server/session/instructions/upsert",
            InstructionsUpsertParams(
                idempotency_key=str(uuid4()) if idempotency_key is None else idempotency_key,
                session_id=self.session_id,
                key=key,
                content=content,
            ),
            InstructionsUpsertResponse,
        )

    async def delete_instructions(
        self, key: str, *, idempotency_key: str | None = None
    ) -> InstructionsDeleteResponse:
        """Remove the instructions held under `key`; the model reads that they no longer apply.

        A key that holds no instructions changes nothing. The idempotency key defaults as for
        `upsert_instructions`.
        """

        return await self.request(
            "app_server/session/instructions/delete",
            InstructionsDeleteParams(
                idempotency_key=str(uuid4()) if idempotency_key is None else idempotency_key,
                session_id=self.session_id,
                key=key,
            ),
            InstructionsDeleteResponse,
        )

    async def start_turn(
        self,
        message: list[ContentBlock],
        *,
        message_entry_id: str | None = None,
        idempotency_key: str | None = None,
        context_messages: list[ContextMessage] | None = None,
        output_type: type[BaseModel] | OutputType | None = None,
    ) -> TurnStartResponse:
        """Start one Turn; with `output_type`, its answer is JSON that follows that schema.

        An empty or all-blank-text message raises `pydantic.ValidationError`, a `ValueError`,
        before anything is sent.
        """

        return await self.request(
            "app_server/session/turn/start",
            TurnStartParams(
                idempotency_key=idempotency_key or message_entry_id,
                session_id=self.session_id,
                message_entry_id=message_entry_id,
                message=message,
                context_messages=context_messages or [],
                output_type=_to_output_type(output_type),
            ),
            TurnStartResponse,
        )

    async def run_turn(
        self,
        message: list[ContentBlock],
        *,
        message_entry_id: str | None = None,
        idempotency_key: str | None = None,
        context_messages: list[ContextMessage] | None = None,
        output_type: type[BaseModel] | OutputType | None = None,
    ) -> AsyncGenerator[ClientEvent, None]:
        """Start one turn and yield canonical events through its completion.

        `output_type` and an empty message work as on `start_turn`. On a lost event stream, the
        Turn keeps running: `SessionEventStreamLostError` says how to follow it again. Any other
        failure, a cancelled task, or closing the generator (`aclose()`, or `contextlib.aclosing`)
        interrupts the Turn. A bare `break` does not close the generator, so the Turn runs on until
        Python collects it.
        """
        subscriber = self._subscribe_events()
        response: TurnStartResponse | None = None
        terminated = False
        try:
            response = await self.start_turn(
                message,
                message_entry_id=message_entry_id,
                idempotency_key=idempotency_key,
                context_messages=context_messages,
                output_type=output_type,
            )
            while True:
                event = await self._next_event(subscriber)
                terminated = (
                    isinstance(event.payload, TurnTerminatedEvent)
                    and event.payload.turn.id == response.turn.id
                )
                yield event
                if terminated:
                    return
        except SessionEventStreamLostError as error:
            if response is not None:
                error.add_note(f"Turn {response.turn.id} was not interrupted.")
            raise
        except BaseException:
            if response is not None and not terminated:
                with contextlib.suppress(BaseException):
                    await self.interrupt_turn(response.turn.id)
            raise
        finally:
            self._unsubscribe_events(subscriber)

    async def steer_turn(
        self,
        expected_turn_id: TurnId,
        message: list[ContentBlock] | None = None,
        *,
        message_entry_id: str | None = None,
        idempotency_key: str | None = None,
        context_messages: list[ContextMessage] | None = None,
    ) -> TurnSteerResponse:
        """Steer `expected_turn_id` while it is the active Turn.

        It needs `message`, `context_messages`, or both. A Turn that is not
        active refuses a steer with a message as stale. With `message=None`, it
        sends `context_messages` only and takes no `message_entry_id`: they never
        start or extend a Turn. While `expected_turn_id` runs, its model reads
        them at its next call, or the next Turn's first call when it ends first;
        otherwise they wait for the next Turn's start. An empty message works as
        on `start_turn`.
        """

        return await self.request(
            "app_server/session/turn/steer",
            TurnSteerParams(
                idempotency_key=idempotency_key or message_entry_id,
                session_id=self.session_id,
                expected_turn_id=expected_turn_id,
                message_entry_id=message_entry_id,
                message=message,
                context_messages=context_messages or [],
            ),
            TurnSteerResponse,
        )

    async def interrupt_turn(
        self, expected_turn_id: TurnId, *, reason: str = DEFAULT_INTERRUPT_REASON
    ) -> TurnInterruptResponse:
        return await self.request(
            "app_server/session/turn/interrupt",
            TurnInterruptParams(
                session_id=self.session_id,
                expected_turn_id=expected_turn_id,
                reason=reason,
            ),
            TurnInterruptResponse,
        )

    async def cancel_session(
        self,
        *,
        reason: str = "cancel requested",
        idempotency_key: str | None = None,
    ) -> SessionCancelResponse:
        """Terminally cancel this Session."""

        return await self.request(
            "app_server/session/cancel",
            SessionCancelParams(
                idempotency_key=idempotency_key,
                session_id=self.session_id,
                reason=reason,
            ),
            SessionCancelResponse,
        )

    async def stop_background_process(
        self, process_id: str, *, idempotency_key: str | None = None
    ) -> BackgroundProcessStopResponse:
        """Stop one background process and return it once it has ended.

        A process that had already ended is returned as it is. A retry with the same
        `idempotency_key` gets the first result.

        Experimental: a minor release may change or remove it.
        """

        return await self.request(
            "app_server/session/backgroundProcess/stop",
            BackgroundProcessStopParams(
                idempotency_key=idempotency_key,
                session_id=self.session_id,
                process_id=process_id,
            ),
            BackgroundProcessStopResponse,
        )

    def background_process_output(
        self, process_id: str, *, after_cursor: str | None = None
    ) -> AsyncIterator[BackgroundProcessOutputChunk]:
        """Follow one background process's output until the chunk whose `ended` is true.

        Pass the `cursor` of the last chunk received as `after_cursor` to resume after it.

        Experimental: a minor release may change or remove it.
        """

        params = BackgroundProcessOutputParams(
            session_id=self.session_id,
            process_id=process_id,
            after_cursor=after_cursor,
        )
        # A transport that follows `SessionTransport` without subclassing it may not stream.
        read = getattr(self._transport, "read_background_process_output", None)
        if read is None:
            raise UnsupportedSessionProcedureError(
                method="app_server/session/backgroundProcess/output",
                backend=type(self._transport).__name__,
                reason="this transport cannot stream background process output",
            )
        return read(params)

    async def read_config(self) -> ConfigReadResponse:
        return await self.request(
            "app_server/session/config/read",
            ConfigReadParams(session_id=self.session_id),
            ConfigReadResponse,
        )

    async def write_config(self, config: AgentHarnessState) -> ConfigWriteResponse:
        """Replace the Session's configuration.

        A refused write applies nothing: the configuration and history stay unchanged. Another
        error can come after the Session committed the write, such as a failed save of its read
        model. Such an error does not roll the write back: the Session runs, and reopens, with
        the new configuration and its checkpoint.

        A write that changes the model adds a `model_change` checkpoint to history.

        A local Session changes only the model settings in `completion` (`model`,
        `temperature`, `top_p`, `reasoning_effort`, `thinking`, `think`, `max_tokens`,
        `context_window`, `max_output_tokens`, `input_modalities`, `max_images`),
        `auto_compact_threshold`, `tools`, `hooks`, `mcps`, `connectors` and `subagents`, and
        the same keys in
        `compaction_completion`. To add `compaction_completion`, copy `completion` from
        `read_config()` and change only those keys; a write cannot remove it. Between Turns, a
        write can also move the Session to another model provider: a new value for any of
        `type`, `base_url`, `api_key_env_var`, `access_token_env_var`, `project_id` or `region` in
        `completion`, with
        `compaction_completion`, when set, naming the same ones; during a Turn the move raises
        `SessionTurnActiveError`. Any other change raises `SessionConfigRejectedError` with
        `code="immutable_field"`, naming a refused key as a dotted field such as
        `completion.api_timeout`.

        A `LocalSessionManager` created with `binds_workdir=True` also moves a root Session
        to another folder: a write whose `workdir` names another folder is a move, and may
        also change `instructions`. It adds a `relocation` checkpoint, and the
        model reads before its next message that the working directory changed. A move
        written during a Turn lands between two of its steps: the next model call's tool
        calls run in the new folder. A move is refused while a background process or a
        subagent of the tree runs (`SessionBusyError`), during a Turn when the Session's
        binding holds resources of its own (`SessionTurnActiveError`), and to a `workdir`
        that is not an absolute path to a directory with `code="invalid_workdir"`.
        """
        return await self.request(
            "app_server/session/config/write",
            ConfigWriteParams(session_id=self.session_id, config=config),
            ConfigWriteResponse,
        )

    async def plugin_info(self) -> PluginInfoResponse:
        return await self.request(
            "app_server/session/plugin/info",
            PluginInfoParams(session_id=self.session_id),
            PluginInfoResponse,
        )

    async def reload_plugins(self) -> PluginReloadResponse:
        return await self.request(
            "app_server/session/plugin/reload",
            PluginReloadParams(session_id=self.session_id),
            PluginReloadResponse,
        )

    async def answer_callback(
        self, result: CallbackResult, *, session_id: SessionId | None = None
    ) -> CallbackResultResponse:
        """Answer a pending callback.

        `session_id` names the Session that opened it, so a root client can answer a callback
        of one of its descendants; None means this client's Session.
        """
        return await self.request(
            "app_server/session/callback/result",
            CallbackResultParams(session_id=session_id or self.session_id, result=result),
            CallbackResultResponse,
        )

    @asynccontextmanager
    async def provide_callbacks(
        self,
        *,
        kinds: Collection[CallbackKind],
        handler: CallbackHandler,
        on_pending: Callable[[Set[tuple[SessionId, str]]], None] | None = None,
    ) -> AsyncIterator[None]:
        """Serve claimed callback kinds on this Session and all its descendants.

        On a root, one registration serves the callbacks of the whole agent tree. Each
        callback runs in its own task and is answered at the Session that opened it.
        The handler receives the callback identity for application idempotency, with its
        owner in `session_id`, `parent_session_id` and `agent_path`, and returns its result,
        or None to leave it pending. Closing this registration stops dispatch but never
        resolves the callback or closes its Session.
        Handler failures interrupt this context so its caller cannot keep waiting
        for work that the provider can no longer answer.
        Claims are local participation, not additional authorization or an
        exclusive lease. If a child client also serves the same kinds, the first answer
        wins.
        `on_pending` receives the `(session_id, callback_id)` of every claimed callback still
        pending each time this registration reads them, the first read included. A callback
        missing from a read has settled. A handler is cancelled both when its callback settles
        and when this registration stops; only `on_pending` tells the two apart.
        """
        # A transport that follows `SessionTransport` without subclassing it may not watch the tree.
        provider = ClientCallbackProvider(
            self,
            kinds=kinds,
            handler=handler,
            watch_tree=getattr(self._transport, "watch_callbacks_tree", None),
            on_pending=on_pending,
        )
        if any(provider.kinds & existing.kinds for existing in self._callback_providers):
            raise ValueError("Callback kinds are already registered on this Session client")
        self._callback_providers.add(provider)
        async with asyncio.TaskGroup() as group:
            provider.start(group)
            try:
                yield
            finally:
                self._callback_providers.discard(provider)
                await provider.close()

    async def events(self, *, batch_size: int = 100) -> AsyncGenerator[ClientEvent, None]:
        """Yield one shared event stream to any number of local subscribers."""

        subscriber = self._subscribe_events(batch_size=batch_size)
        try:
            while True:
                yield await self._next_event(subscriber)
        except _EventStreamEndedError:
            return
        finally:
            self._unsubscribe_events(subscriber)

    async def close(self) -> None:
        self._closed = True
        try:
            await self._close_callback_providers()
        finally:
            task = self._event_task
            if task is not None and not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            self._event_task = None
            self._broadcast(_EVENT_STREAM_ENDED)
            await self._transport.close()

    async def _close_callback_providers(self) -> None:
        providers = tuple(self._callback_providers)
        self._callback_providers.clear()
        await asyncio.gather(*(provider.close() for provider in providers))

    def _receive_event(self, event: ClientEvent) -> None:
        if event.session_id != self.session_id:
            raise SessionEventSequenceError(
                f"Expected an event for {self.session_id}, received {event.session_id}"
            )
        if event.event_id == self._latest_received_event_id:
            raise SessionEventSequenceError(f"Duplicate Session event: {event.event_id}")
        self._state = reduce_session_event(
            self.state, event, previous_event_id=self._latest_received_event_id
        )
        self._latest_received_event_id = event.event_id

    def _subscribe_events(self, *, batch_size: int = 100) -> _Subscriber:
        self._next_subscriber_id += 1
        subscriber = _Subscriber(self._next_subscriber_id, asyncio.Queue())
        self._event_subscribers[subscriber.id] = subscriber
        # Snapshot replacement may be awaiting the old reader's cancellation.
        # New subscribers wait for that replacement to start the single reader.
        if not self._replacing_snapshot and (
            self._event_task is None or self._event_task.done() or self._event_task.cancelling()
        ):
            self._event_task = asyncio.create_task(
                self._pump_events(batch_size),
                name=f"session-events:{self.session_id}",
            )
        return subscriber

    def _unsubscribe_events(self, subscriber: _Subscriber) -> None:
        self._event_subscribers.pop(subscriber.id, None)
        if self._event_subscribers:
            for delivery in self._pending_deliveries:
                delivery.subscriber_ids.discard(subscriber.id)
            self._advance_delivery_cursor()
        else:
            self._pending_deliveries.clear()
            self._last_event_id = self._latest_received_event_id
        task = self._event_task
        if not self._event_subscribers and task is not None and not task.done():
            task.cancel()

    async def _next_event(self, subscriber: _Subscriber) -> ClientEvent:
        item = await subscriber.queue.get()
        if item is _EVENT_STREAM_ENDED:
            raise _EventStreamEndedError("The Session event stream ended")
        if isinstance(item, _EventStreamFailure):
            raise item.error
        if not isinstance(item, _QueuedEvent):
            raise TypeError(f"Unexpected Session event stream item: {type(item).__name__}")
        self._acknowledge_delivery(subscriber.id, item.event.event_id)
        return item.event

    async def _pump_events(self, batch_size: int) -> None:
        params = EventsReadParams(
            session_id=self.session_id,
            after_event_id=self._latest_received_event_id,
            batch_size=batch_size,
        )
        try:
            async for item in self._transport.read_events(params):
                if not self._event_subscribers:
                    return
                match item:
                    case Event():
                        self._publish_event(_as_client_event(item))
                    case EventBatch(events=events):
                        for event in events:
                            if not self._event_subscribers:
                                return
                            self._publish_event(_as_client_event(event))
                    case TransportStreamStarted() | TransportHeartbeat() | TransportStreamEnded():
                        continue
        except asyncio.CancelledError:
            raise
        except BaseException as error:
            self._broadcast(_EventStreamFailure(error))
        else:
            self._broadcast(_EVENT_STREAM_ENDED)
        finally:
            if asyncio.current_task() is self._event_task:
                self._event_task = None

    def _publish_event(self, event: ClientEvent) -> None:
        self._receive_event(event)
        subscriber_ids = set(self._event_subscribers)
        if not subscriber_ids:
            return
        self._pending_deliveries.append(
            _PendingDelivery(event_id=event.event_id, subscriber_ids=subscriber_ids)
        )
        self._broadcast(_QueuedEvent(event))

    def _broadcast(self, item: _SubscriberItem) -> None:
        for subscriber in tuple(self._event_subscribers.values()):
            subscriber.queue.put_nowait(item)

    def _acknowledge_delivery(self, subscriber_id: int, event_id: EventId) -> None:
        delivery = next(
            (
                item
                for item in self._pending_deliveries
                if item.event_id == event_id and subscriber_id in item.subscriber_ids
            ),
            None,
        )
        if delivery is None:
            raise SessionEventSequenceError(f"No pending delivery for Session event: {event_id}")
        delivery.subscriber_ids.remove(subscriber_id)
        self._advance_delivery_cursor()

    def _advance_delivery_cursor(self) -> None:
        while self._pending_deliveries and not self._pending_deliveries[0].subscriber_ids:
            self._last_event_id = self._pending_deliveries.popleft().event_id


def _to_output_type(
    output_type: type[BaseModel] | OutputType | None,
) -> OutputType | None:
    if output_type is None or isinstance(output_type, OutputType):
        return output_type
    return OutputType.from_model(output_type)


def _as_client_event(event: Event) -> ClientEvent:
    if isinstance(event, ClientEvent):
        return event
    return ClientEvent.model_validate(event.model_dump(mode="json", by_alias=True))


__all__ = [
    "SessionClient",
    "SessionEventSequenceError",
    "SessionNotAttachedError",
]
