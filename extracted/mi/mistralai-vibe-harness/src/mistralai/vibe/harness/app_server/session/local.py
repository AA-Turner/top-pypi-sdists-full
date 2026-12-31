"""Local client attachments, with explicit embedded execution ownership."""

import asyncio
from collections.abc import AsyncGenerator, AsyncIterator, Callable, Mapping, Sequence
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import cast

from ...core import protocol as core_protocol
from ...runtime.capabilities import (
    DEFAULT_CALLBACK_TIMEOUT,
    CapabilityRegistrationRegistry,
    McpCapabilityHost,
    MistralConnectorHost,
    SkillHost,
)
from ...runtime.capabilities.app_tool_calls import (
    DEFAULT_APP_TOOL_CALL_POLICY,
    AppToolCallPolicy,
)
from ...runtime.completion.config import CompletionConfig, build_completion_provider
from ...runtime.completion.policy import DEFAULT_COMPLETION_REQUEST_POLICY, CompletionRequestPolicy
from ...runtime.completion.provider import CompletionProvider
from ...runtime.session.definition import SessionDefinition
from ...runtime.session.determinism import DeterminismSource
from ...runtime.session.processes import (
    DEFAULT_BACKGROUND_NOTIFICATION_POLICY,
    DEFAULT_PROCESS_WATCHER_POLICY,
    BackgroundNotificationPolicy,
    ProcessWatcherPolicy,
)
from ...runtime.session.turn_policy import DEFAULT_TURN_EXECUTION_POLICY, TurnExecutionPolicy
from ...runtime.tools.handler import BuiltinToolHandler, FilesystemHandler
from ...runtime.tools.processes import BackgroundProcessToolHandler
from .local_admission import LocalMessageFiles
from .local_execution import (
    LOCAL_BRANCHING_PROCEDURES,
    LOCAL_SESSION_PROCEDURES,
    LocalSessionClosedError,
    LocalSessionExecution,
    LocalSessionProcedureError,
    LocalSessionResource,
)
from .local_manager import CallingSession, LocalSessionManager
from .local_record import LocalSessionRecord, build_callbacks_tree, watch_callbacks_tree
from .models.base import SessionModel
from .models.events import ClientTransportStreamItem
from .procedures.session import (
    BackgroundProcessOutputChunk,
    BackgroundProcessOutputParams,
    CallbacksTreeParams,
    CallbacksTreeResponse,
    CatalogDeleteParams,
    CatalogListParams,
    EventsReadParams,
    InfoParams,
    InfoResponse,
    ServerInfo,
    SessionForkParams,
    SessionStartParams,
    SessionStartResponse,
    SubagentsListParams,
    app_server_capability,
)
from .transport import SessionTransport


class _LocalAttachment(SessionTransport):
    """Reader bookkeeping shared by owned and manager-backed local transports."""

    def __init__(self) -> None:
        self._closed = False
        self._closed_signal = asyncio.Event()
        self._readers: dict[object, LocalSessionRecord] = {}

    @property
    def closed(self) -> bool:
        return self._closed

    async def _dispose(self) -> None:
        return None

    @asynccontextmanager
    async def _track_reader(self, record: LocalSessionRecord) -> AsyncIterator[None]:
        reader = object()
        self._readers[reader] = record
        try:
            yield
        finally:
            self._readers.pop(reader, None)

    async def close(self) -> None:
        try:
            await self._dispose()
        finally:
            self._closed = True
            self._closed_signal.set()
            for worker in tuple(self._readers.values()):
                await worker.notify_subscribers()
            self._notify_tree_watchers()

    def _notify_tree_watchers(self) -> None:
        return None

    def _ensure_open(self) -> None:
        if self._closed:
            raise LocalSessionClosedError("The local Session transport is closed")


class LocalSessionTransport(_LocalAttachment):
    """Own one embedded worker, closed with the transport.

    `attach()` instead connects to a manager's Sessions and only detaches on close.
    """

    def __init__(
        self,
        *,
        completion_provider_factory: Callable[
            [CompletionConfig], CompletionProvider
        ] = build_completion_provider,
        registrations: CapabilityRegistrationRegistry | None = None,
        runtime_builtin_tools: Mapping[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler]
        | None = None,
        callback_timeout: timedelta = DEFAULT_CALLBACK_TIMEOUT,
        mcp_host: McpCapabilityHost | None = None,
        connector_host: MistralConnectorHost | None = None,
        skill_host: SkillHost | None = None,
        command_environment: core_protocol.CommandEnvironment | None = None,
        large_output: core_protocol.LargeOutputPolicy | None = None,
        bash: core_protocol.BashSettings | None = None,
        filesystem: FilesystemHandler | None = None,
        background_process_handler: BackgroundProcessToolHandler | None = None,
        completion_policy: CompletionRequestPolicy = DEFAULT_COMPLETION_REQUEST_POLICY,
        turn_policy: TurnExecutionPolicy = DEFAULT_TURN_EXECUTION_POLICY,
        notification_policy: BackgroundNotificationPolicy = DEFAULT_BACKGROUND_NOTIFICATION_POLICY,
        process_watcher_policy: ProcessWatcherPolicy = DEFAULT_PROCESS_WATCHER_POLICY,
        app_tool_call_policy: AppToolCallPolicy = DEFAULT_APP_TOOL_CALL_POLICY,
        resources: Sequence[LocalSessionResource] = (),
        session_resources: Sequence[LocalSessionResource] = (),
        determinism: DeterminismSource | None = None,
        session_id_factory: Callable[[], str] | None = None,
        message_files: LocalMessageFiles | None = None,
    ) -> None:
        super().__init__()
        self._owned = LocalSessionExecution(
            message_files=message_files,
            completion_provider_factory=completion_provider_factory,
            registrations=registrations,
            runtime_builtin_tools=runtime_builtin_tools,
            callback_timeout=callback_timeout,
            mcp_host=mcp_host,
            connector_host=connector_host,
            skill_host=skill_host,
            command_environment=command_environment,
            large_output=large_output,
            bash=bash,
            filesystem=filesystem,
            background_process_handler=background_process_handler,
            completion_policy=completion_policy,
            turn_policy=turn_policy,
            notification_policy=notification_policy,
            process_watcher_policy=process_watcher_policy,
            app_tool_call_policy=app_tool_call_policy,
            resources=resources,
            session_resources=session_resources,
            determinism=determinism,
            session_id_factory=session_id_factory,
        )

    @staticmethod
    def attach(
        manager: LocalSessionManager,
        *,
        session_id_factory: Callable[[], str] | None = None,
        definition: SessionDefinition | None = None,
    ) -> "LocalManagerAttachment":
        """Attach to a manager, whose own settings configure Session execution."""
        return LocalManagerAttachment(
            manager, session_id_factory=session_id_factory, definition=definition
        )

    async def request[ResultT: SessionModel](
        self, method: str, params: SessionModel, result_type: type[ResultT]
    ) -> ResultT:
        self._ensure_open()
        return await self._owned.request(method, params, result_type)

    async def read_events(
        self, params: EventsReadParams
    ) -> AsyncIterator[ClientTransportStreamItem]:
        self._ensure_open()
        record = self._owned.record
        async with self._track_reader(record):
            stream = record.read_events(params, attachment_closed=lambda: self._closed)
            try:
                async for item in stream:
                    yield item
            finally:
                if isinstance(stream, AsyncGenerator):
                    await stream.aclose()

    def watch_callbacks_tree(
        self, params: CallbacksTreeParams
    ) -> AsyncIterator[CallbacksTreeResponse]:
        self._ensure_open()
        record = self._owned.record
        record._require_session(params.session_id)
        return watch_callbacks_tree(
            lambda: build_callbacks_tree(params.session_id, (record,)),
            record.tree_changes,
            ended=lambda: record.closed or record.failure is not None or self._closed,
        )

    def _notify_tree_watchers(self) -> None:
        self._owned.record.tree_changes.notify()

    def read_background_process_output(
        self, params: BackgroundProcessOutputParams
    ) -> AsyncIterator[BackgroundProcessOutputChunk]:
        self._ensure_open()
        return self._owned.read_background_process_output(params)

    async def _dispose(self) -> None:
        await self._owned.dispose()


class LocalManagerAttachment(_LocalAttachment):
    """Attach to a manager's Sessions; closing only detaches this client."""

    def __init__(
        self,
        manager: LocalSessionManager,
        *,
        session_id_factory: Callable[[], str] | None = None,
        definition: SessionDefinition | None = None,
        caller: CallingSession | None = None,
    ) -> None:
        super().__init__()
        self._manager = manager
        # A call the Session runs, when this attachment is that Session's own Session API client.
        self._caller = caller
        self._session_id_factory = session_id_factory
        self._definition = definition
        self._started_session_id: str | None = None
        self._start_key: str | None = None
        self._start_lock = asyncio.Lock()

    async def request[ResultT: SessionModel](
        self, method: str, params: SessionModel, result_type: type[ResultT]
    ) -> ResultT:
        self._ensure_open()
        manager = self._manager
        if method == "app_server/info" and isinstance(params, InfoParams):
            result = InfoResponse(
                server_info=ServerInfo(name="mistralai-vibe-harness-local", version="1"),
                capabilities={
                    # Only a manager can end a whole Session Tree, so only it cancels, and only
                    # it creates the new Session a fork is.
                    "app_server/session": app_server_capability(
                        (
                            *LOCAL_SESSION_PROCEDURES,
                            "app_server/session/fork",
                            "app_server/session/cancel",
                        )
                    ),
                    "app_server/branching": app_server_capability(LOCAL_BRANCHING_PROCEDURES),
                    "app_server/subagents": app_server_capability(("app_server/subagents/list",)),
                    "app_server/catalog": app_server_capability(
                        (
                            "app_server/catalog/list",
                            "app_server/catalog/rename",
                            "app_server/catalog/archive",
                            "app_server/catalog/delete",
                        )
                    ),
                },
            )
        elif method == "app_server/session/start" and isinstance(params, SessionStartParams):
            result = await self._start_session(manager, params)
        elif method == "app_server/subagents/list" and isinstance(params, SubagentsListParams):
            result = manager.list_subagents(params)
        elif method == "app_server/catalog/list" and isinstance(params, CatalogListParams):
            result = await manager.list_saved_catalog(params)
        elif method == "app_server/catalog/delete" and isinstance(params, CatalogDeleteParams):
            result = await manager.delete_tree(params.session_id)
        else:
            session_id = (
                params.source_session_id
                if isinstance(params, SessionForkParams)
                else getattr(params, "session_id", None)
            )
            if not isinstance(session_id, str):
                raise LocalSessionProcedureError(
                    f"Procedure {method!r} requires a Session identity"
                )
            return await manager.request(
                session_id, method, params, result_type, caller=self._caller
            )
        if not isinstance(result, result_type):
            raise TypeError(f"Procedure {method!r} expected {result_type.__name__}")
        return cast(ResultT, result)

    async def _start_session(
        self, manager: LocalSessionManager, params: SessionStartParams
    ) -> SessionStartResponse:
        async with self._start_lock:
            self._ensure_open()
            if self._started_session_id is not None:
                if params.idempotency_key is None or params.idempotency_key != self._start_key:
                    raise LocalSessionProcedureError(
                        "This local attachment already started a Session"
                    )
                return await manager.request(
                    self._started_session_id,
                    "app_server/session/start",
                    params,
                    SessionStartResponse,
                )
            result = await manager.create_session(
                params,
                session_id=self._session_id_factory() if self._session_id_factory else None,
                definition=self._definition,
            )
            self._started_session_id = result.state.session.id
            self._start_key = params.idempotency_key
            return result

    async def read_events(
        self, params: EventsReadParams
    ) -> AsyncIterator[ClientTransportStreamItem]:
        self._ensure_open()
        stream = self._manager.read_events(
            params,
            attachment_closed=lambda: self._closed,
            closed_signal=self._closed_signal,
            track_record=self._track_reader,
        )
        try:
            async for item in stream:
                yield item
        finally:
            if isinstance(stream, AsyncGenerator):
                await stream.aclose()

    def watch_callbacks_tree(
        self, params: CallbacksTreeParams
    ) -> AsyncIterator[CallbacksTreeResponse]:
        self._ensure_open()
        return self._manager.watch_callbacks_tree(params, attachment_closed=lambda: self._closed)

    def _notify_tree_watchers(self) -> None:
        self._manager.notify_tree_watchers()

    def read_background_process_output(
        self, params: BackgroundProcessOutputParams
    ) -> AsyncIterator[BackgroundProcessOutputChunk]:
        self._ensure_open()
        return self._manager.read_background_process_output(
            params, attachment_closed=lambda: self._closed
        )


__all__ = [
    "LOCAL_SESSION_PROCEDURES",
    "LocalManagerAttachment",
    "LocalSessionClosedError",
    "LocalSessionProcedureError",
    "LocalSessionResource",
    "LocalSessionTransport",
]
