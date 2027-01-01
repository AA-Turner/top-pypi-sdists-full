from __future__ import annotations

import asyncio
import atexit
import logging
import copy
import traceback

from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator, Coroutine, Dict, Optional, Set

from fastapi import FastAPI

from model_proxy.diagnostics import sanitize, secret_values

from agent_server.harnesses import builtin_harness_types
from agent_server.harnesses.registry import HarnessManager
from agent_server.middleware import register_middleware
from agent_server.types.config import AgentServerConfig
from agent_server.types.errors import ApiError, ErrorCode
from agent_server.types.runtime import SessionRuntime
from agent_server.types import state as AgentServerState
from agent_server.utils.time import utcnow


logger = logging.getLogger(__name__)


class TaskSupervisor:
    """Own background tasks created by the Agent Server process."""

    def __init__(self) -> None:
        self._tasks: Set[asyncio.Task] = set()
        self._closing = False

    def spawn(self, coroutine: Coroutine[Any, Any, Any]) -> asyncio.Task:
        if self._closing:
            coroutine.close()
            raise RuntimeError("task supervisor is shutting down")
        task = asyncio.create_task(coroutine)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        task.add_done_callback(self._observe)
        return task

    @staticmethod
    def _observe(task: asyncio.Task) -> None:
        if not task.cancelled():
            task.exception()

    async def wait(self, coroutine: Coroutine[Any, Any, Any], timeout: float) -> Any:
        """Bound wall time even when a child delays cancellation."""
        task = self.spawn(coroutine)
        try:
            done, _ = await asyncio.wait({task}, timeout=timeout)
            if not done:
                raise asyncio.TimeoutError
            return task.result()
        finally:
            if not task.done():
                task.cancel()

    async def close(self, timeout: float) -> None:
        self._closing = True
        tasks = tuple(self._tasks)
        for task in tasks:
            task.cancel()
        if not tasks:
            return
        _, pending = await asyncio.wait(tasks, timeout=timeout)
        for task in pending:
            task.cancel()
        if pending:
            raise RuntimeError("Background tasks did not stop within the shutdown budget.")


class AgentServerContext:
    """Process-wide Agent Server dependencies, runtime state, and ASGI app.

    The server process owns exactly one context. Session and Turn services use
    ``AgentServerContext.get_context()`` instead of importing the module-level
    singleton or carrying service objects solely to retain this reference.
    """

    def __init__(self) -> None:
        self._config: Optional[AgentServerConfig] = None
        self._harness_manager: Optional[HarnessManager] = None
        self.state = AgentServerState.AgentServerState()
        self.sessions: Dict[str, SessionRuntime] = {}
        self.turn_events: Dict[tuple[str, str], asyncio.Event] = {}
        self.supervisor = TaskSupervisor()

    @property
    def config(self) -> AgentServerConfig:
        if self._config is None:
            raise RuntimeError("Agent Server context has not been configured")
        return self._config

    @property
    def harness_manager(self) -> HarnessManager:
        if self._harness_manager is None:
            raise RuntimeError("Agent Server context has not been configured")
        return self._harness_manager

    def configure(
        self,
        config: AgentServerConfig,
        harness_manager: Optional[HarnessManager] = None,
    ) -> None:
        """Initialize the singleton for one Agent Server process lifecycle."""
        self._config = config
        self._harness_manager = harness_manager or HarnessManager(
            builtin_harness_types()
        )
        self.state = AgentServerState.AgentServerState()
        self.sessions = {}
        self.turn_events = {}
        self.supervisor = TaskSupervisor()

    def create_app(self, config: AgentServerConfig) -> FastAPI:
        """Configure this context and create its ASGI application."""
        self.configure(config)
        atexit.unregister(self.flush_artifacts_on_exit)
        atexit.register(self.flush_artifacts_on_exit)

        @asynccontextmanager
        async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
            await self.start()
            try:
                yield
            finally:
                await self.close()

        # Local imports keep the global context available while API modules
        # import their service functions.
        from agent_server.api.v1.health import router as health_router
        from agent_server.api.v1.router import router as v1_router

        app = FastAPI(title="Accio Agent Server", version="0.1.0", lifespan=lifespan)
        register_middleware(app)
        app.include_router(health_router)
        app.include_router(v1_router)
        return app

    @classmethod
    def get_context(cls) -> AgentServerContext:
        """Return the process-owned Agent Server context."""

        return agent_server_context

    @property
    def unique_session(self) -> SessionRuntime:
        """Return the only registered Session runtime owned by this process.

        The current process contract is one Agent Server, one Agent Harness,
        and one Session runtime. The runtime is registered before resource
        initialization and remains present after initialization failure or
        cleanup. Its presence is therefore the process-wide proof that the
        one-shot Create opportunity has been consumed.

        ``sessions`` remains keyed by the public ``session_id`` established by
        Create Session (normally the caller's ``session_id``, with a generated
        fallback) so API and state lookups keep an explicit identity boundary
        and the model can later admit more than one Session without replacing
        every lookup path.

        Callers use this property only when they need the process-owned runtime
        and do not need to perform an ID-addressed lookup. An empty mapping means
        Session creation has not registered a runtime; multiple entries violate
        the current ownership contract. Both cases are errors rather than a
        reason to select an arbitrary entry.

        If one Harness is extended to serve multiple Sessions, this property
        and its callers must be redesigned at the same time. In particular, the
        single Harness runtime must be separated from per-Session state instead
        of treating one item in ``sessions`` as implicitly authoritative.
        """
        count = len(self.sessions)
        if count == 0:
            raise RuntimeError("Agent Server has no registered Session runtime")
        if count != 1:
            raise RuntimeError(
                "Agent Server expected exactly one Session runtime, found %d" % count
            )
        return next(iter(self.sessions.values()))


    async def update_session_status(
        self, exc: BaseException, *, error: Optional[AgentServerState.ErrorInfo] = None,
    ) -> None:
        """Record terminal initialization failure on the unique runtime."""

        if error is None:
            runtime = self.unique_session
            secrets = secret_values(runtime.harness.config, runtime.model_proxy.config.provider)
            error = AgentServerState.ErrorInfo(
                ErrorCode.BACKEND_ERROR.value,
                sanitize("Session initialization failed (%s): %s" % (type(exc).__name__, exc), secrets),
                sanitize({"component": "agent_server", "operation": "resources.initialize",
                          "exception_type": type(exc).__name__, "exception_message": str(exc),
                          "traceback": "".join(traceback.format_exception(
                              type(exc), exc, exc.__traceback__))}, secrets),
            )
        async with self.state.locks.lifecycle:
            runtime = self.unique_session
            runtime.initialized_at = utcnow()
            runtime.initialization_error = error
            self.state.last_error = error
            self.state.server_status = AgentServerState.ServerStatus.ERROR

    async def publish_session(self) -> None:
        """Atomically publish API state for the initialized unique runtime."""

        async with self.state.locks.lifecycle:
            runtime = self.unique_session
            harness = runtime.harness
            context = harness.context
            published_at = utcnow()
            runtime.initialized_at = published_at
            context_record = AgentServerState.SessionContextRecord(
                runtime_id=runtime.id,
                harness_id=harness.id,
                session_id=context.session_id,
                metadata=copy.deepcopy(dict(context.metadata)),
                created_at=runtime.created_at,
            )
            session_record = AgentServerState.SessionRecord(
                session_id=context.session_id,
                harness_id=harness.id,
                backend_session_id=harness.resume_session_id,
                history=[],
                turns={},
                active_turn_id=None,
                cleanup=AgentServerState.CleanupRecord(),
                created_at=runtime.created_at,
                updated_at=published_at,
            )
            self.state.contexts[context.session_id] = context_record
            self.state.sessions[context.session_id] = session_record
            self.state.server_status = AgentServerState.ServerStatus.READY

    async def start(self) -> None:
        self.config.server_root.mkdir(parents=True, exist_ok=True)

    async def close(self) -> None:
        deadline = asyncio.get_running_loop().time() + self.config.timeouts.shutdown_seconds
        async with self.state.locks.lifecycle:
            self.state.server_status = AgentServerState.ServerStatus.SHUTTING_DOWN
            runtimes = list(self.sessions.items())
        try:
            await self._close_runtimes(runtimes, deadline)
        finally:
            await self.supervisor.close(max(0, deadline - asyncio.get_running_loop().time()))
        if any(
            session.cleanup.status is not AgentServerState.CleanupStatus.COMPLETED
               for session in self.state.sessions.values()):
            raise RuntimeError("Agent Server resource cleanup failed.")

    async def _close_runtimes(self, runtimes: list[tuple[str, SessionRuntime]], deadline: float) -> None:
        from agent_server.services.session import abort_session

        for session_id, runtime in runtimes:
            if session_id in self.state.sessions:
                try:
                    await abort_session(session_id, deadline=deadline)
                except ApiError as exc:
                    if exc.code != ErrorCode.CLEANUP_FAILED.value:
                        raise
                continue
            try:
                remaining = max(0, deadline - asyncio.get_running_loop().time())
                await self.supervisor.wait(runtime.harness.close(), remaining)
            finally:
                remaining = max(0, deadline - asyncio.get_running_loop().time())
                await self.supervisor.wait(runtime.model_proxy.close(timeout=remaining), remaining)
        cleanup_tasks = {runtime.cleanup_task for _, runtime in runtimes
                         if runtime.cleanup_task is not None}
        # Each cleanup bounds its resource waits and must get to attempt every
        # resource, including those reached after the deadline has expired.
        for task in cleanup_tasks:
            await asyncio.shield(task)

    def flush_artifacts_on_exit(self) -> bool:
        """Best-effort synchronous persistence when normal async shutdown is skipped.

        This is not resource cleanup or a successful Turn settlement. It preserves
        only observed data and leaves completed artifacts unchanged. Python does
        not invoke atexit for SIGKILL, os._exit(), or a fatal interpreter crash.
        """
        saved = True
        for session_id, runtime in tuple(self.sessions.items()):
            try:
                runtime.model_proxy.flush_logs_on_exit()
            except Exception as exc:
                saved = False
                logger.warning("Exit artifact snapshot failed: kind=llmcall error_type=%s", type(exc).__name__)
            session = self.state.sessions.get(session_id)
            if session is None:
                continue
            for turn in tuple(session.turns.values()):
                if turn.completed_at is not None and not (
                    turn.error is not None and turn.error.code == ErrorCode.TRAJECTORY_WRITE_FAILED.value
                ):
                    continue
                try:
                    artifacts = runtime.model_proxy.artifacts
                    runtime.trajectory_storage.write_pending_turn(
                        artifacts.root / ".pending/trajectories" / f"{turn.turn_id}.jsonl", turn.turn_id)
                    artifacts.checkpoint(status="interrupted", capture_complete=False)
                except Exception as exc:
                    saved = False
                    logger.warning("Exit artifact snapshot failed: kind=trajectory error_type=%s", type(exc).__name__)
        return saved

    async def status_snapshot(
        self,
    ) -> tuple[
        AgentServerState.ServerStatus,
        Optional[AgentServerState.SessionContextRecord],
        Optional[AgentServerState.SessionRecord],
    ]:
        async with self.state.locks.lifecycle:
            status = self.state.server_status
            context = next(iter(self.state.contexts.values()), None)
            context_copy = copy.deepcopy(context)
        async with self.state.locks.turn:
            session = next(iter(self.state.sessions.values()), None)
            session_copy = copy.deepcopy(session)
        return status, context_copy, session_copy

    async def session_snapshot(
        self, session_id: str
    ) -> Optional[AgentServerState.SessionRecord]:
        async with self.state.locks.turn:
            session = self.state.sessions.get(session_id)
            return copy.deepcopy(session) if session is not None else None

    async def turn_snapshot(
        self, session_id: str, turn_id: str
    ) -> tuple[
        Optional[AgentServerState.SessionRecord],
        Optional[AgentServerState.TurnRecord],
    ]:
        async with self.state.locks.turn:
            session = self.state.sessions.get(session_id)
            if session is None:
                return None, None
            turn = session.turns.get(turn_id)
            return (
                copy.deepcopy(session),
                copy.deepcopy(turn) if turn is not None else None,
            )

    def public_config(self) -> dict:
        return {
            "host": self.config.host,
            "port": self.config.port,
            "log_level": self.config.log_level,
            "server_root": str(self.config.server_root),
            "max_turn_records": self.config.max_turn_records,
            "max_sessions": self.config.max_sessions,
            "timeouts": {
                "initialize_seconds": self.config.timeouts.initialize_seconds,
                "turn_seconds": self.config.timeouts.turn_seconds,
                "stop_seconds": self.config.timeouts.stop_seconds,
                "proxy_start_seconds": self.config.timeouts.proxy_start_seconds,
                "proxy_drain_seconds": self.config.timeouts.proxy_drain_seconds,
                "shutdown_seconds": self.config.timeouts.shutdown_seconds,
            },
            "model_proxy": {
                "host": "127.0.0.1",
                "langfuse_enabled": self.config.model_proxy.langfuse is not None,
                "instance_name": self.config.model_proxy.instance_name,
                "port": self.config.model_proxy.port,
                "health_check_interval_seconds": (
                    self.config.model_proxy.health_check_interval_seconds
                ),
            },
        }


agent_server_context = AgentServerContext()
