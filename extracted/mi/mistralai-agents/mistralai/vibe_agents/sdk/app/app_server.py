"""`agents app-server`: serve a project's agent as in-process Sessions on a Unix socket.

The process runs the agent as `agent.local_runtime()` does, with no worker, Temporal or control
plane, and answers Session API procedures as JSON-RPC 2.0 on its socket, framed as
`unix_jsonrpc` describes. A client in another process, built on another SDK version or none,
drives those Sessions as it would an in-process one: `SocketSessionTransport` is that client.

The wire:

- ``agents/session/create``: ``{history?, agent?, sessionInputs?}`` -> ``SessionStartResponse``.
  Starts a Session of the served agent. ``agent`` is a ``SessionAgentCustomization``. The agent
  definition belongs to the served project, so ``app_server/session/start``, which carries one, is
  refused, as on a deployment.
- ``app_server/info`` and the Session procedures in `SERVED_PROCEDURES`: their Session API params
  and results, as JSON. ``app_server/session/cancel`` ends a Session for good and frees what it
  holds; until then, or until the process stops, the Session stays.
- ``app_server/session/events/read``: ``EventsReadParams`` plus an optional ``waitSeconds`` ->
  ``{batch, streamEnded}``. Long-polled: it answers once events after ``afterEventId`` exist, or
  with an empty batch after ``waitSeconds`` (15 by default). ``streamEnded`` is true once the
  Session's stream has ended and no event will follow.

A failed procedure answers -32000 with ``data.error``, the name of the Session API error the
transport raises (``SessionTurnConflictError`` for instance), and for an unsupported procedure its
``method``, ``backend`` and ``reason``. Bad params answer -32602.

With ``--environment-socket PATH`` the agent's environment is a `SocketSandbox` on that path:
the caller runs the session's commands and file reads, and the SDK's own tools run on top of them.
"""

import asyncio
import contextlib
import json
import os
import signal
import socket
import stat
import sys
from collections.abc import AsyncIterator, Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

from pydantic import BaseModel, ConfigDict, Field, JsonValue, ValidationError
from pydantic.alias_generators import to_camel

from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.app_server.session.local import LocalSessionTransport
from mistralai.vibe_agents import __version__
from mistralai.vibe_agents.sdk.assembly import assemble
from mistralai.vibe_agents.sdk.authoring import contracts
from mistralai.vibe_agents.sdk.authoring.agent import Agent
from mistralai.vibe_agents.sdk.client import handles
from mistralai.vibe_agents.sdk.sandbox.socket import SocketSandbox
from mistralai.vibe_agents.sdk.transport import local, unix_jsonrpc
from mistralai.vibe_agents.sdk.transport.socket import CREATE_SESSION_METHOD, EVENTS_READ_METHOD, wire_error_name
from mistralai.vibe_agents.session_workflow.inputs import SessionAgentCustomization

from . import errors, loader, preflight

BACKEND = "agents-app-server"
DEFAULT_EVENTS_WAIT_SECONDS = 15.0
MAX_EVENTS_WAIT_SECONDS = 60.0

SERVED_PROCEDURES: dict[str, tuple[type[harness_session.SessionModel], type[harness_session.SessionModel]]] = {
    "app_server/session/read": (harness_session.SessionReadParams, harness_session.SessionReadResponse),
    "app_server/session/history/list": (
        harness_session.SessionHistoryListParams,
        harness_session.SessionHistoryListResponse,
    ),
    "app_server/session/turns/list": (
        harness_session.SessionTurnsListParams,
        harness_session.SessionTurnsListResponse,
    ),
    "app_server/session/message/send": (harness_session.MessageSendParams, harness_session.MessageSendResponse),
    "app_server/session/instructions/upsert": (
        harness_session.InstructionsUpsertParams,
        harness_session.InstructionsUpsertResponse,
    ),
    "app_server/session/instructions/delete": (
        harness_session.InstructionsDeleteParams,
        harness_session.InstructionsDeleteResponse,
    ),
    "app_server/session/turn/start": (harness_session.TurnStartParams, harness_session.TurnStartResponse),
    "app_server/session/turn/steer": (harness_session.TurnSteerParams, harness_session.TurnSteerResponse),
    "app_server/session/turn/interrupt": (
        harness_session.TurnInterruptParams,
        harness_session.TurnInterruptResponse,
    ),
    "app_server/session/config/read": (harness_session.ConfigReadParams, harness_session.ConfigReadResponse),
    "app_server/session/config/write": (harness_session.ConfigWriteParams, harness_session.ConfigWriteResponse),
    "app_server/session/callback/result": (
        harness_session.CallbackResultParams,
        harness_session.CallbackResultResponse,
    ),
    "app_server/session/cancel": (harness_session.SessionCancelParams, harness_session.SessionCancelResponse),
}
"""The procedures forwarded to the local runtime as they are. ``app_server/info``,
`CREATE_SESSION_METHOD` and `EVENTS_READ_METHOD` are this server's own."""


class CreateSessionParams(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")

    history: list[harness_session.HistoryImportEntry] = Field(default_factory=list)
    agent: SessionAgentCustomization | None = None
    session_inputs: dict[str, JsonValue] = Field(default_factory=dict)


class AppServerReady(BaseModel):
    """The line `agents app-server` prints on stdout once its socket accepts connections."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ready: bool = True
    socket: str
    agent_name: str
    sdk_version: str
    pid: int


@dataclass
class LocalSessionServer:
    """Answer the Session procedures of one local runtime's Sessions.

    The server holds no client per Session: the runtime keeps each one until it is cancelled, which
    ends it and frees what it holds, or until the runtime closes.

    Attributes:
        agent: The served agent, bound to the runtime.
        attachment: One manager attachment, which routes each procedure to its Session by ID.
    """

    agent: Agent
    attachment: harness_session.SessionTransport

    async def handle(self, method: str, params: JsonValue) -> JsonValue:
        try:
            return await self._dispatch(method, params)
        except unix_jsonrpc.JsonRpcError:
            raise
        except ValidationError as error:
            raise unix_jsonrpc.JsonRpcError(unix_jsonrpc.INVALID_PARAMS, f"invalid {method} params: {error}") from error
        except harness_session.UnsupportedSessionProcedureError as error:
            raise unix_jsonrpc.JsonRpcError(
                unix_jsonrpc.SERVER_ERROR,
                str(error),
                {
                    "error": "UnsupportedSessionProcedureError",
                    "method": error.method,
                    "backend": error.backend,
                    "reason": error.reason,
                },
            ) from error
        except harness_session.SessionIdempotencyConflictError as error:
            raise unix_jsonrpc.JsonRpcError(
                unix_jsonrpc.SERVER_ERROR,
                str(error),
                {"error": "SessionIdempotencyConflictError", "idempotencyKey": error.idempotency_key},
            ) from error
        except Exception as error:
            data: dict[str, JsonValue] = {"error": wire_error_name(error) or "SessionProcedureError"}
            if isinstance(error, harness_session.SessionTurnActiveError):
                data["activeTurnId"] = error.active_turn_id
            if isinstance(error, harness_session.SessionMessageRejectedError) and (
                error.code is not None or error.upload_id is not None
            ):
                data.update(error.rejection().model_dump(mode="json", by_alias=True))
            if isinstance(error, harness_session.SessionConfigRejectedError):
                data.update({"message": str(error), "code": error.code, "fields": list(error.fields)})
            if isinstance(error, harness_session.SessionInstructionsRejectedError):
                data["message"] = str(error)
                if error.code is not None:
                    data["code"] = error.code
            raise unix_jsonrpc.JsonRpcError(
                unix_jsonrpc.SERVER_ERROR, f"{type(error).__name__}: {error}", data
            ) from error

    async def _dispatch(self, method: str, params: JsonValue) -> JsonValue:
        if method == CREATE_SESSION_METHOD:
            return await self._create_session(CreateSessionParams.model_validate({} if params is None else params))
        if method == EVENTS_READ_METHOD:
            return await self._read_events(params)
        if method == "app_server/info":
            return await self._info({} if params is None else params)
        if method == "app_server/session/start":
            raise harness_session.UnsupportedSessionProcedureError(
                method=method,
                backend=BACKEND,
                reason=f"the agent belongs to the served project; start a Session with {CREATE_SESSION_METHOD}",
            )
        procedure = SERVED_PROCEDURES.get(method)
        if procedure is None:
            raise unix_jsonrpc.JsonRpcError(unix_jsonrpc.METHOD_NOT_FOUND, f"no method {method!r}")
        params_type, result_type = procedure
        request = harness_session.validate_request(params_type, {} if params is None else params)
        result = await self.attachment.request(method, request, result_type)
        return _to_wire(result)

    async def _create_session(self, params: CreateSessionParams) -> JsonValue:
        """Start a Session; one whose creator leaves, or that cannot be read, is cancelled.

        Its ID would reach no one, so nothing else could ever cancel it. The start runs shielded
        from the request's cancellation, so a Session started meanwhile is known, and ended.
        """

        session_inputs = _session_inputs(self.agent, params.session_inputs)
        starting = asyncio.ensure_future(
            self.agent.start_session(history=params.history, agent=params.agent, session_inputs=session_inputs)
        )
        try:
            session = await asyncio.shield(starting)
            read = await self.attachment.request(
                "app_server/session/read",
                harness_session.SessionReadParams(session_id=session.id),
                harness_session.SessionReadResponse,
            )
        except BaseException:
            await asyncio.shield(self._cancel_started(starting))
            raise
        return _to_wire(harness_session.SessionStartResponse(state=read.state, last_event_id=read.last_event_id))

    async def _cancel_started(self, starting: asyncio.Future[handles.Session]) -> None:
        with contextlib.suppress(Exception):
            session = await starting
            await self.attachment.request(
                "app_server/session/cancel",
                harness_session.SessionCancelParams(
                    session_id=session.id, reason="its creator left before it learned the Session's ID"
                ),
                harness_session.SessionCancelResponse,
            )

    async def _info(self, params: JsonValue) -> JsonValue:
        """The local runtime's server info, advertising exactly the procedures this server dispatches."""

        request = harness_session.validate_request(harness_session.InfoParams, params)
        info = await self.attachment.request("app_server/info", request, harness_session.InfoResponse)
        return _to_wire(info.model_copy(update={"capabilities": served_capabilities()}))

    async def _read_events(self, params: JsonValue) -> JsonValue:
        raw = dict(params) if isinstance(params, dict) else {}
        wait = raw.pop("waitSeconds", DEFAULT_EVENTS_WAIT_SECONDS)
        if not isinstance(wait, int | float) or isinstance(wait, bool) or wait < 0:
            raise unix_jsonrpc.JsonRpcError(unix_jsonrpc.INVALID_PARAMS, f"waitSeconds must be >= 0, got {wait!r}")
        request = harness_session.validate_request(harness_session.EventsReadParams, raw)
        events, ended = await _first_events(self.attachment.read_events(request), min(wait, MAX_EVENTS_WAIT_SECONDS))
        batch = _to_wire(harness_session.EventBatch(events=events))
        return {"batch": batch, "streamEnded": ended}

    async def close(self) -> None:
        await self.attachment.close()


async def _first_events(
    stream: AsyncIterator[harness_session.ClientTransportStreamItem], wait_seconds: float
) -> tuple[list[harness_session.Event], bool]:
    """Read ``stream`` until it yields events, ends, or ``wait_seconds`` pass; then close it."""

    events: list[harness_session.Event] = []
    ended = False
    try:
        async with asyncio.timeout(wait_seconds):
            async for item in stream:
                match item:
                    case harness_session.EventBatch(events=batch) if batch:
                        events.extend(batch)
                        break
                    case harness_session.Event():
                        events.append(item)
                        break
                    case harness_session.TransportStreamEnded():
                        ended = True
                        break
                    case _:
                        continue
            else:
                ended = True
    except TimeoutError:
        pass
    finally:
        aclose = getattr(stream, "aclose", None)
        if aclose is not None:
            with contextlib.suppress(Exception):
                await aclose()
    return events, ended


def _session_inputs(agent: Agent, values: dict[str, JsonValue]) -> dict[str, contracts.SessionInput] | None:
    if not values:
        return None
    classes = assemble.declared_session_input_classes(
        agent._to_agent_config(), agent._resolve_harness(None), subagents=agent.subagents
    )
    unknown = sorted(values.keys() - classes.keys())
    if unknown:
        raise unix_jsonrpc.JsonRpcError(
            unix_jsonrpc.INVALID_PARAMS, f"the served agent declares no Session input {unknown!r}"
        )
    return {input_id: classes[input_id].model_validate(value) for input_id, value in values.items()}


def served_capabilities() -> dict[str, harness_session.Capability]:
    """Each namespace's procedures this server dispatches, as ``app_server/info`` advertises them."""

    namespaces: dict[str, list[str]] = {}
    for method in (*SERVED_PROCEDURES, EVENTS_READ_METHOD, CREATE_SESSION_METHOD):
        namespaces.setdefault("/".join(method.split("/")[:2]), []).append(method)
    return {namespace: harness_session.app_server_capability(methods) for namespace, methods in namespaces.items()}


def _to_wire(model: BaseModel) -> JsonValue:
    return json.loads(model.model_dump_json(by_alias=True))


def with_socket_sandbox(agent: Agent, path: str) -> Agent:
    """Return a copy of ``agent`` whose sandbox is the caller's, served on ``path``.

    The sandbox's hooks and access level carry over: only where its commands run changes.
    """

    harness = agent._resolve_harness(None)
    authored = harness.sandbox
    copied = agent.model_copy()
    copied._bundle.harness = harness.with_sandbox(SocketSandbox(path, hooks=authored.hooks, access=authored.access))
    return copied


def load_app(path: Path, *, environment_socket: str | None) -> loader.AgentApp:
    """Load the project, checking only what a local Session needs: no worker credentials.

    The agent's own sandbox is checked only when the caller does not serve one.
    """

    app = loader.load_app(path)
    if environment_socket is None:
        issues = preflight.sandbox_dependency_issues(app)
        if issues:
            raise preflight.PreflightError(issues)
        preflight.require_worker_sandbox_config(app.agent._resolve_harness(app.harness))
    return app


async def serve(
    app: loader.AgentApp,
    *,
    socket_path: Path,
    environment_socket: str | None = None,
    on_ready: Callable[[AppServerReady], None] | None = None,
    stop: asyncio.Event | None = None,
) -> None:
    """Serve ``app``'s agent on ``socket_path`` until ``stop`` is set.

    The socket is created with mode 0600; a stale socket at its path is replaced. Signals are
    the caller's: `run` stops on SIGTERM, SIGINT or stdin closing, and an application that
    embeds this sets ``stop`` itself. On stop, requests in flight are cancelled and awaited
    before the Sessions close.
    """

    agent = app.agent if environment_socket is None else with_socket_sandbox(app.agent, environment_socket)
    stop = stop or asyncio.Event()
    runtime = local._AgentsSdkLocalRuntime()
    async with agent._bind_local_runtime(runtime) as bound:
        server = LocalSessionServer(agent=bound, attachment=LocalSessionTransport.attach(runtime.manager))
        listening = bind_private_socket(socket_path)
        identity = _identity(socket_path)

        def remove_own_socket() -> None:
            # Another server may have replaced a path this one left: remove only its own socket.
            if _identity(socket_path) == identity:
                socket_path.unlink()

        connections: set[asyncio.Task[None]] = set()

        async def accept(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
            if stop.is_set():
                # Accepted just before the stop, but started after its cancellations: serve nothing.
                writer.close()
                return
            # asyncio serves each connection in a task of its own.
            task = asyncio.current_task()
            if task is not None:
                connections.add(task)
            try:
                await unix_jsonrpc.serve_connection(reader, writer, server.handle)
            finally:
                if task is not None:
                    connections.discard(task)

        try:
            listener = await asyncio.start_unix_server(accept, sock=listening, limit=unix_jsonrpc.LINE_LIMIT_BYTES)
        except BaseException:
            listening.close()
            remove_own_socket()
            raise
        try:
            if on_ready is not None:
                on_ready(
                    AppServerReady(
                        socket=str(socket_path), agent_name=app.name, sdk_version=__version__, pid=os.getpid()
                    )
                )
            await stop.wait()
        finally:
            # Also when cancelled rather than stopped: a connection accepted from here on serves nothing.
            stop.set()
            listener.close()
            # Requests in flight would run on Sessions about to close: cancel them, and wait.
            for task in tuple(connections):
                task.cancel()
            await asyncio.gather(*connections, return_exceptions=True)
            await listener.wait_closed()
            await server.close()
            remove_own_socket()


@contextlib.contextmanager
def stop_on_signals(stop: asyncio.Event) -> Iterator[None]:
    """Set ``stop`` on SIGTERM or SIGINT while in the context. For the CLI, which owns the process."""

    loop = asyncio.get_running_loop()
    installed: list[signal.Signals] = []
    for signum in (signal.SIGTERM, signal.SIGINT):
        with contextlib.suppress(NotImplementedError, RuntimeError):
            loop.add_signal_handler(signum, stop.set)
            installed.append(signum)
    try:
        yield
    finally:
        for signum in installed:
            loop.remove_signal_handler(signum)


def remove_stale_socket(path: Path) -> None:
    """Remove a socket a previous server left at ``path``; refuse to replace anything else.

    The file is removed only if it is still the one probed: something that replaced it meanwhile is
    refused, not removed. POSIX has no unlink conditional on a file's identity, so only the instant
    between the last check and the unlink remains, and a file created after the socket was deleted
    may reuse its inode number.

    Raises:
        FileExistsError: ``path`` is not a Unix socket, a server may be listening on it, or it was
            replaced while it was probed.
    """

    try:
        status = path.lstat()
    except FileNotFoundError:
        return
    if not stat.S_ISSOCK(status.st_mode):
        raise FileExistsError(f"{path} exists and is not a Unix socket; choose another --session-socket path")
    if _may_accept_connections(path):
        raise FileExistsError(f"another server is listening on {path}; choose another --session-socket path")
    current = _identity(path)
    if current is None:
        return
    if current != (status.st_dev, status.st_ino):
        raise FileExistsError(f"{path} was replaced while it was probed; choose another --session-socket path")
    with contextlib.suppress(FileNotFoundError):
        path.unlink()


def bind_private_socket(path: Path) -> socket.socket:
    """A Unix socket bound at ``path`` with mode 0600 from its creation, and listening.

    A stale socket at ``path`` is replaced, anything else refused. The umask is narrowed around
    `bind` alone; it is process-wide, so a file another thread creates in that instant is private
    too. It listens at once: a bound socket that does not listen refuses connections as a stale
    one does, so another server starting at that path would take it for stale and replace it. Only
    the instant between the two calls remains.

    Raises:
        FileExistsError: Something that is not a stale socket holds ``path``.
    """

    remove_stale_socket(path)
    bound = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    previous = os.umask(0o177)
    try:
        bound.bind(str(path))
        bound.listen()
    except BaseException:
        bound.close()
        raise
    finally:
        os.umask(previous)
    return bound


def _identity(path: Path) -> tuple[int, int] | None:
    """The device and inode of the file at ``path``, or None when there is none."""

    try:
        status = path.lstat()
    except FileNotFoundError:
        return None
    return status.st_dev, status.st_ino


def _may_accept_connections(path: Path) -> bool:
    """Whether a server may listen on the Unix socket at ``path``; only a refused connection proves it stale.

    The probe never blocks. On Linux, a listener whose backlog is full answers "in progress", which
    counts as live; macOS refuses it as it refuses a stale socket, so there it reads as stale.
    """

    probe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    probe.setblocking(False)
    try:
        probe.connect(str(path))
    except (ConnectionRefusedError, FileNotFoundError):
        return False
    except (BlockingIOError, InterruptedError):
        return True
    finally:
        probe.close()
    return True


@contextlib.contextmanager
def stop_when_stdin_closes(stop: asyncio.Event) -> Iterator[None]:
    """Set ``stop`` once stdin reaches end of file, while in the context: a parent that dies closes it.

    Watched by the event loop, not a blocking thread, so leaving the context on another stop
    leaves nothing waiting on stdin. Only a pipe or a socket is watched, which is how a parent
    process's death shows. A regular file or `/dev/null` is at end of file from the start, and a
    terminal is left alone: watching it would swallow what is typed, and a SIGKILL would leave the
    shell's terminal non-blocking. Those stop on a signal alone, Ctrl+C for a terminal.
    """

    loop = asyncio.get_running_loop()
    try:
        fd = sys.stdin.fileno()
    except (AttributeError, OSError, ValueError):
        yield
        return
    mode = os.fstat(fd).st_mode
    if not (stat.S_ISFIFO(mode) or stat.S_ISSOCK(mode)):
        yield
        return

    def readable() -> None:
        try:
            data = os.read(fd, 65536)
        except BlockingIOError:
            return
        if not data:
            loop.remove_reader(fd)
            stop.set()

    # The blocking mode belongs to the open file, which the parent may share: restore it.
    was_blocking = os.get_blocking(fd)
    os.set_blocking(fd, False)
    loop.add_reader(fd, readable)
    try:
        yield
    finally:
        loop.remove_reader(fd)
        os.set_blocking(fd, was_blocking)


def run(path: Path, *, session_socket: Path, environment_socket: str | None) -> None:
    """The `agents app-server` command's operation: load, then serve until stopped.

    Raises PreflightError and AgentProjectError for a project that cannot run.
    """

    ready_output = _reserve_stdout()
    app = load_app(path, environment_socket=environment_socket)

    def print_ready(ready: AppServerReady) -> None:
        ready_output.write(ready.model_dump_json(by_alias=True) + "\n")
        ready_output.flush()

    async def main() -> None:
        stop = asyncio.Event()
        with stop_on_signals(stop), stop_when_stdin_closes(stop):
            await serve(
                app,
                socket_path=session_socket,
                environment_socket=environment_socket,
                on_ready=print_ready,
                stop=stop,
            )

    asyncio.run(main())


def _reserve_stdout() -> TextIO:
    """Keep stdout for the ready line alone: return a stream on it, and point stdout at stderr.

    A parent reads the first stdout line as the ready record, so what the project or a command it
    starts prints goes to stderr. The swap is on file descriptors, so it also holds for processes
    started later, which inherit them.
    """

    sys.stdout.flush()
    ready_output = os.fdopen(os.dup(sys.stdout.fileno()), "w", encoding="utf-8")
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
    return ready_output


__all__ = [
    "BACKEND",
    "CREATE_SESSION_METHOD",
    "EVENTS_READ_METHOD",
    "SERVED_PROCEDURES",
    "CreateSessionParams",
    "LocalSessionServer",
    "AppServerReady",
    "errors",
    "load_app",
    "run",
    "serve",
    "with_socket_sandbox",
]
