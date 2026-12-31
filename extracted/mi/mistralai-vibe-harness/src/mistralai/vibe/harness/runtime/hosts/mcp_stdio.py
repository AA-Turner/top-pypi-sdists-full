"""Stdio MCP tool discovery through a host process transport."""

import asyncio
import functools
import hashlib
import itertools
import json
import math
import shlex
import uuid
from collections.abc import Sequence
from pathlib import Path
from typing import Literal, Self

from pydantic import BaseModel, JsonValue, ValidationError, model_validator

from ...sandbox_helpers.processes.protocol import (
    MAX_OUTPUT_PAGE_BYTES,
    process_dispose_timeout_seconds,
)
from ...session_values import bounded_wait_seconds
from .._mcp_before_call import before_call_note
from ..capabilities.mcp_stdio_policy import ALLOW_STDIO_MCP_ENV, stdio_mcp_allowed
from ..capabilities.models import (
    McpRemoteToolDefinition,
    McpSourceConfiguration,
    McpStdioSourceConfiguration,
    McpToolCallFailed,
    McpToolCallResult,
    McpToolCatalog,
)
from ..capabilities.plugin_mount import PluginMount, moved_roots
from ..capabilities.plugins.mcp import (
    McpAnswerRefusedError,
    McpCapabilityHost,
    McpServerUnreachableError,
    McpToolCallRequest,
)
from ..capabilities.tool_start_up import tool_start_up
from ..logging import get_logger
from ..process_transport import (
    BackgroundProcessTransport,
    TransportBackgroundProcessGateway,
)
from ..processes import (
    DEFAULT_BACKGROUND_PROCESS_LIMIT,
    BackgroundProcessOperationError,
    ProcessDisposeRequest,
    ProcessListRequest,
    ProcessOutputRequest,
    ProcessRecord,
    ProcessStartRequest,
    ProcessStopRequest,
    ProcessWriteRequest,
    background_process_id,
    validate_process_output_page,
)
from ..sandbox.port import HELPER_COMMAND_PREFIX
from . import streamable_http_bridge
from .mcp import (
    _DEFAULT_CAP,
    MCP_CLIENT_INFO,
    McpReadResourceResult,
    _MaxAnswerBytesArg,
    _resolve_max_answer_bytes,
    build_mcp_read_resource_result,
    build_mcp_remote_tool_definition,
    build_mcp_tool_call_result,
    mcp_types,
    record_answer_refused,
    refusal_reason,
    refused_call_message,
)

logger = get_logger(__name__)
# The longest wait for the process server to keep the stderr tail of a process whose group
# has exited. The drain keeps it within about 0.1 s.
_STDERR_TAIL_WAIT_MS = 1_000

# The handshake versions that this adapter implements, not the newest revision of the installed SDK.
HANDSHAKE_PROTOCOL_VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25")
LATEST_HANDSHAKE_PROTOCOL_VERSION = HANDSHAKE_PROTOCOL_VERSIONS[-1]

PLUGIN_MCP_CLIENT_CAPABILITIES = mcp_types.ClientCapabilities.model_validate(
    {"extensions": {"io.modelcontextprotocol/ui": {"mimeTypes": ["text/html;profile=mcp-app"]}}}
)
"""What a plugin's server is told this client supports: MCP Apps, as Work and the manifest build
announce it, so a server that adapts to MCP Apps answers a call as it answered the build."""


class _JsonRpcErrorObject(BaseModel):
    code: int
    message: str
    data: JsonValue = None


class _JsonRpcMessage(BaseModel):
    """One JSON-RPC 2.0 line from the server: a request, a notification, or a reply.

    The reader owns this envelope instead of using the MCP SDK's message types, whose shape
    changes between MCP 1 and MCP 2. SDK models validate only the `result` payloads.
    """

    jsonrpc: Literal["2.0"]
    id: str | int | None = None
    method: str | None = None
    result: dict[str, JsonValue] | None = None
    error: _JsonRpcErrorObject | None = None

    @model_validator(mode="after")
    def _check_shape(self) -> Self:
        if self.method is not None:
            if self.result is not None or self.error is not None:
                raise ValueError("a request or notification has no result or error")
            return self
        if self.error is not None:
            # JSON-RPC forbids a reply with both, but the error wins, as in the MCP SDK, so
            # the caller fails at once instead of waiting until its timeout.
            return self
        if self.result is None:
            raise ValueError("a reply has a result or an error")
        if self.id is None:
            raise ValueError("a result has a request ID")
        return self


class McpStdioCapabilityHost(McpCapabilityHost):
    """Start or find again a retained stdio MCP process, and write tool requests to it.

    The process server's records are the only state shared by the Hosts of one Session, such
    as the Hosts of successive durable activities. The starts of one source configuration form
    a chain of stable identities: a Host lists the Session's records once per source, takes the
    last start of the chain, reuses it while it runs, and otherwise starts the next one.
    """

    def __init__(
        self,
        transport: BackgroundProcessTransport,
        *,
        session_id: str,
        process_limit: int = DEFAULT_BACKGROUND_PROCESS_LIMIT,
        instance_id: str | None = None,
        plugin_mount: PluginMount | None = None,
        bridge_max_in_flight: int | None = None,
        allow_configured_sources: bool = False,
        announce_mcp_apps: bool = False,
        max_answer_bytes: _MaxAnswerBytesArg = _DEFAULT_CAP,
    ) -> None:
        # `bridge_max_in_flight`: how many calls a plugin's Streamable HTTP bridge relays at
        # once, the next ones waiting for a slot. None keeps the bridge's own default.
        if bridge_max_in_flight is not None and bridge_max_in_flight < 1:
            raise ValueError("bridge_max_in_flight must be positive")
        resolved_max_answer_bytes = _resolve_max_answer_bytes(max_answer_bytes)
        # Stdio MCP support is incomplete, so the operator must opt in, or the host that builds
        # this Host, with `allow_configured_sources`. The check is here because this Host starts
        # the processes that run the configured commands. A plugin's
        # servers need no opt-in: they run in the sandbox, as `bash` does, so a Host given a
        # plugin mount starts them and checks the opt-in per source for the others.
        self._allow_configured_sources = allow_configured_sources or stdio_mcp_allowed()
        if plugin_mount is None and not self._allow_configured_sources:
            raise RuntimeError(
                f"stdio MCP support is incomplete; set {ALLOW_STDIO_MCP_ENV}=1 "
                "to enable experimental use"
            )
        self._plugin_mount = plugin_mount
        self._transport = transport
        self._process_gateway = TransportBackgroundProcessGateway(transport)
        self._session_id = session_id
        self._process_limit = process_limit
        self._bridge_max_in_flight = bridge_max_in_flight
        self._announce_mcp_apps = announce_mcp_apps
        self._max_answer_bytes = resolved_max_answer_bytes
        self._processes_by_source_id: dict[str, _McpStdioProcess] = {}
        # Concurrent first calls of a source must resolve one process, not one each.
        self._resolving = asyncio.Lock()
        self._closed = False
        self._instance_id = instance_id or uuid.uuid4().hex

    async def list_tools(
        self,
        source: McpSourceConfiguration,
    ) -> McpToolCatalog:
        stdio_source = _require_stdio_source(source)
        try:
            process = await self._process_for(stdio_source)
            tools: list[McpRemoteToolDefinition] = []
            cursor: str | None = None
            seen_cursors: set[str] = set()
            while True:
                payload = await process.request(
                    "tools/list",
                    None if cursor is None else {"cursor": cursor},
                    timeout_seconds=stdio_source.startup_timeout_seconds,
                )
                logger.info(
                    "Received stdio MCP tools/list response",
                    process_id=process.process_id,
                    source_id=stdio_source.id,
                    method="tools/list",
                )
                try:
                    result = mcp_types.ListToolsResult.model_validate(payload)
                except ValidationError as error:
                    raise BackgroundProcessOperationError(
                        "invalid_process_server_response",
                        f"process_output returned an invalid MCP tools/list response: {error}",
                    ) from error
                tools.extend(build_mcp_remote_tool_definition(tool) for tool in result.tools)
                # The raw result is read because MCP 1 and MCP 2 name this attribute differently.
                next_cursor = payload.get("nextCursor")
                if next_cursor is None:
                    break
                if not isinstance(next_cursor, str) or next_cursor in seen_cursors:
                    raise BackgroundProcessOperationError(
                        "invalid_process_server_response",
                        "stdio MCP tools/list returned an invalid or repeated nextCursor",
                    )
                cursor = next_cursor
                seen_cursors.add(cursor)
            return McpToolCatalog(tools=tools, instructions=process.instructions)
        except McpAnswerRefusedError as error:
            record_answer_refused(phase="listing", refusal=error.refusal)
            raise

    async def call_tool(
        self,
        request: McpToolCallRequest,
    ) -> McpToolCallResult:
        source = _require_stdio_source(request.source)
        # Mounting the plugin's files, or finding the server's last start, sends nothing to the
        # tool yet; `ensure_ready()` finishes startup/handshake before `tools/call` is written.
        try:
            with tool_start_up():
                process = await self._process_for(source)
                await process.ensure_ready()
        except McpAnswerRefusedError as error:
            record_answer_refused(phase="listing", refusal=error.refusal)
            return McpToolCallFailed(
                message=f"{error}. {before_call_note('initialize', retry_cannot_help=True)}"
            )
        except Exception as error:
            if source.bridge is not None:
                # The model gets the bridge's reason; this line makes the failure visible to us.
                logger.warning(
                    "A bridged HTTP MCP call failed",
                    source_id=source.id,
                    tool_name=request.remote_tool_name,
                    error_type=type(error).__name__,
                    error_code=getattr(error, "code", None),
                )
            raise
        try:
            payload = await process.request(
                "tools/call",
                {"name": request.remote_tool_name, "arguments": request.arguments},
                call_identity=(request.action_id, request.call_id),
                timeout_seconds=source.tool_timeout_seconds,
            )
        except McpAnswerRefusedError as error:
            record_answer_refused(phase="call", refusal=error.refusal)
            return McpToolCallFailed(
                message=refused_call_message(error.refusal, max_answer_bytes=self._max_answer_bytes)
            )
        except Exception as error:
            if source.bridge is not None:
                # The model gets the bridge's reason; this line makes the failure visible to us.
                logger.warning(
                    "A bridged HTTP MCP call failed",
                    source_id=source.id,
                    tool_name=request.remote_tool_name,
                    error_type=type(error).__name__,
                    error_code=getattr(error, "code", None),
                )
            raise
        logger.info(
            "Received stdio MCP tools/call response",
            process_id=process.process_id,
            source_id=source.id,
            tool_name=request.remote_tool_name,
        )
        try:
            result = mcp_types.CallToolResult.model_validate(payload)
        except ValidationError as error:
            raise BackgroundProcessOperationError(
                "invalid_process_server_response",
                f"process_output returned an invalid MCP tools/call response: {error}",
            ) from error
        return build_mcp_tool_call_result(result)

    async def read_resource(
        self,
        source: McpSourceConfiguration,
        uri: str,
        *,
        timeout_seconds: float | None = None,
    ) -> McpReadResourceResult:
        if not uri:
            raise ValueError("uri must be non-empty")
        if timeout_seconds is not None and (
            isinstance(timeout_seconds, bool)
            or not math.isfinite(timeout_seconds)
            or timeout_seconds <= 0
        ):
            raise ValueError("timeout_seconds must be a finite positive number")
        stdio_source = _require_stdio_source(source)
        phase: Literal["listing", "call"] = "listing"
        try:
            with tool_start_up():
                process = await self._process_for(stdio_source)
                await process.ensure_ready()
            phase = "call"
            payload = await process.request(
                "resources/read",
                {"uri": uri},
                timeout_seconds=(
                    stdio_source.tool_timeout_seconds
                    if timeout_seconds is None
                    else timeout_seconds
                ),
            )
        except McpAnswerRefusedError as error:
            record_answer_refused(phase=phase, refusal=error.refusal)
            raise
        try:
            result = mcp_types.ReadResourceResult.model_validate(payload)
        except ValidationError as error:
            raise BackgroundProcessOperationError(
                "invalid_process_server_response",
                f"process_output returned an invalid MCP resources/read response: {error}",
            ) from error
        return build_mcp_read_resource_result(result)

    async def close(self) -> None:
        """Cancel the background work of every source and fail the calls that still wait.

        The processes continue to run: they belong to the Session, so that a new Host for the
        same Session can use them. `stop_sources` and `dispose_processes` stop them.
        """
        self._closed = True
        await asyncio.gather(
            *(process.close() for process in self._processes_by_source_id.values())
        )

    @property
    def releases_processes(self) -> bool:
        return True

    async def stop_sources(self, sources: Sequence[McpStdioSourceConfiguration]) -> None:
        """Stop the running processes of `sources`, as configured, whichever Host started them."""
        if not sources:
            return
        # Bounded here, not by the caller: a local Session calls this Host with no activity
        # timeout around it.
        async with (
            asyncio.timeout(process_dispose_timeout_seconds(self._process_limit)),
            self._resolving,
        ):
            for source in sources:
                process = self._processes_by_source_id.get(source.id)
                if process is not None and process.runs(source):
                    self._processes_by_source_id.pop(source.id)
                    await process.close()
            records = await self._list_records()
            stops: list[tuple[str, str]] = []
            for source in sources:
                generation = 0
                while (
                    record := records.get(_start_process_id(self._session_id, source, generation))
                ) is not None:
                    if record.status == "running":
                        stops.append((record.process_id, _start_action_id(source, generation)))
                    generation += 1
            await self._stop_records(stops)

    async def dispose_processes(self) -> None:
        """Dispose of this Session's process server, which stops every process it runs.

        The Runtime asks at the Session's end when no process supervisor disposes of it. The
        process server is per Session, so another Session's servers on the same sandbox keep
        running.
        """
        async with (
            asyncio.timeout(process_dispose_timeout_seconds(self._process_limit)),
            self._resolving,
        ):
            for process in self._processes_by_source_id.values():
                await process.close()
            self._processes_by_source_id.clear()
            await self._process_gateway.dispose_session(
                ProcessDisposeRequest(
                    session_id=self._session_id, targets={}, limit=self._process_limit
                )
            )
            logger.info("Disposed of the stdio MCP processes", session_id=self._session_id)

    async def _list_records(self) -> dict[str, ProcessRecord]:
        listed = await self._process_gateway.list(
            # Only this Host's processes: the model's are not part of any chain.
            ProcessListRequest(
                session_id=self._session_id, owner="mcp_host", limit=self._process_limit
            )
        )
        return {record.process_id: record for record in listed.processes}

    async def _stop_records(self, stops: Sequence[tuple[str, str]]) -> None:
        """Ask each `(process_id, action_id)` to stop, even after one fails.

        The first failure is raised once every stop was tried, so a retry tries again the
        ones that failed (a stop replays its receipt) and no later server is skipped.
        """
        first_error: Exception | None = None
        for process_id, action_id in stops:
            try:
                await self._stop_record(process_id, action_id)
            except Exception as error:  # noqa: BLE001 - raised below, after the other stops
                logger.warning(
                    "Failed to stop a stdio MCP process",
                    process_id=process_id,
                    error_type=type(error).__name__,
                )
                first_error = first_error or error
        if first_error is not None:
            raise first_error

    async def _stop_record(self, process_id: str, action_id: str) -> None:
        await self._process_gateway.stop(
            ProcessStopRequest(
                session_id=self._session_id,
                action_id=action_id,
                call_id="stop",
                process_id=process_id,
                owner="mcp_host",
                limit=self._process_limit,
            )
        )
        logger.info("Stopped stdio MCP process", process_id=process_id)

    async def _process_for(self, source: McpStdioSourceConfiguration) -> "_McpStdioProcess":
        if self._closed:
            raise _closed_error()
        if source.plugin is None and not self._allow_configured_sources:
            raise RuntimeError(
                f"stdio MCP source {source.id!r} is not a plugin server, and stdio MCP support "
                f"is incomplete; set {ALLOW_STDIO_MCP_ENV}=1 to enable experimental use"
            )
        process = self._processes_by_source_id.get(source.id)
        if process is not None and process.runs(source) and process.usable:
            return process
        async with self._resolving:
            if self._closed:
                raise _closed_error()
            process = self._processes_by_source_id.get(source.id)
            if process is not None and process.runs(source) and process.usable:
                return process
            if process is not None and process.runs(source):
                if process.abandoned_start:
                    # The server rejected the start before storing a record (for instance
                    # `command_not_found`), so re-check the chain instead of leaving a gap.
                    generation, attach = await self._find_current_start(source)
                else:
                    # It ended, broke or failed to start in this Host: the next start of its chain.
                    # One operation starts at most one process, so a crashing server fails fast.
                    generation, attach = process.generation + 1, False
            else:
                if process is not None:
                    # A refresh changed the command, args, cwd or env, so the old process does
                    # not run the configured server.
                    await process.stop()
                generation, attach = await self._find_current_start(source)
            launch = bridge_launch(source, max_in_flight=self._bridge_max_in_flight)
            if not attach and source.plugin is not None and source.bridge is None:
                # A new process runs from the plugin's files: mount them first. A process
                # found running needs no mount, and a recycled sandbox has none, so it starts.
                # A bridge runs from its own source and reads none of them.
                if self._plugin_mount is None:
                    raise RuntimeError(
                        f"stdio MCP source {source.id!r} belongs to plugin "
                        f"{source.plugin.name!r}, and this Host has no plugin mount"
                    )
                launch = relocated_plugin_source(
                    launch, await self._plugin_mount.mount(source.plugin)
                )
            replacement = _McpStdioProcess(
                self._transport,
                session_id=self._session_id,
                source=source,
                launch=launch,
                process_limit=self._process_limit,
                instance_id=self._instance_id,
                generation=generation,
                attach=attach,
                announce_mcp_apps=self._announce_mcp_apps,
                max_answer_bytes=self._max_answer_bytes,
            )
            self._processes_by_source_id[source.id] = replacement
            return replacement

    async def _find_current_start(self, source: McpStdioSourceConfiguration) -> tuple[int, bool]:
        """Return the generation this Host uses for `source`, and whether its process runs.

        The process server keeps every record of a Session, so the chain of starts can be
        walked from its first generation. A running last start is reused; otherwise the next
        generation starts, with new write identities, so no old receipt is replayed.
        """
        records = await self._list_records()
        generation = 0
        last: ProcessRecord | None = None
        while (
            record := records.get(_start_process_id(self._session_id, source, generation))
        ) is not None:
            last = record
            generation += 1
        if last is not None and last.status == "running":
            return generation - 1, True
        return generation, False


class _McpStdioProcess:
    """One retained stdio MCP process: startup, writes, and response routing by request ID.

    This class makes every process-server write identity and every JSON-RPC request ID.
    The process server replays the stored receipt of a known identity, so each identity
    must be new unless a replay is intended. Each start of a source configuration has a
    stable identity, made of the configuration's fingerprint and its generation in the
    chain of starts, so a new Host for the same Session finds the current one again. The
    `initialize` and `initialized` writes are under that identity, so each start has its own.

    A process found again (`attach`) is already initialized: its output is read from its end,
    so the old responses, which the process server may have pruned, are never read.
    """

    def __init__(
        self,
        transport: BackgroundProcessTransport,
        *,
        session_id: str,
        source: McpStdioSourceConfiguration,
        process_limit: int,
        instance_id: str,
        generation: int,
        attach: bool,
        launch: McpStdioSourceConfiguration | None = None,
        announce_mcp_apps: bool = False,
        max_answer_bytes: int | None = None,
    ) -> None:
        self._process_gateway = TransportBackgroundProcessGateway(transport)
        self._session_id = session_id
        self._source = source
        # What the start runs: the source, or a plugin server's source with the folder its
        # plugin was mounted in, when the sandbox placed it elsewhere than its root. The
        # process keeps the source's identity either way.
        self._launch = launch or source
        self._process_limit = process_limit
        self._fingerprint = _configuration_fingerprint(source)
        self._generation = generation
        self._attach = attach
        self._announce_mcp_apps = announce_mcp_apps
        # The counter orders the discoveries of this Host, and the instance ID keeps them
        # apart from the discoveries of another Host for the same Session.
        self._instance_id = instance_id
        self._discovery_numbers = itertools.count()
        self._wait_ms = math.ceil(bounded_wait_seconds(source.startup_timeout_seconds) * 1_000)
        self._process_id: str | None = None
        self._ready_task: asyncio.Task[str] | None = None
        self._instructions: str | None = None
        # Set once the process is known to have ended: the Host then starts the next one.
        self._ended = False
        self._abandoned_start = False
        self._cursor = 0
        self._max_answer_bytes = max_answer_bytes
        self._line_buffer = _BoundedLineBuffer(max_answer_bytes)
        self._stderr_tail: str | None = None
        self._stderr_logged = False
        # Set when a request may be partly in the server's stdin: no later line can be read.
        # It resolves to the error once the process is stopped and its stderr tail is read.
        self._broken: asyncio.Future[BackgroundProcessOperationError] | None = None
        # Keys are JSON-RPC request IDs. This class sends string IDs only.
        self._subscribers: dict[str | int, asyncio.Future[dict[str, JsonValue]]] = {}
        self._task: asyncio.Task[None] | None = None
        self._closed = False

    @property
    def process_id(self) -> str | None:
        return self._process_id

    @property
    def generation(self) -> int:
        return self._generation

    @property
    def abandoned_start(self) -> bool:
        return self._abandoned_start

    @property
    def usable(self) -> bool:
        """Whether later calls can still use this process: it did not end, break or fail."""
        if self._ended or self._broken is not None:
            return False
        ready = self._ready_task
        return (
            ready is None
            or not ready.done()
            or (not ready.cancelled() and ready.exception() is None)
        )

    @property
    def _action_id(self) -> str:
        return _start_action_id(self._source, self._generation)

    @property
    def stderr_tail(self) -> str | None:
        """The last stderr of the server that the process server keeps."""
        return self._stderr_tail

    @property
    def instructions(self) -> str | None:
        """The server's `initialize` instructions, set after a successful startup."""
        return self._instructions

    def runs(self, source: McpStdioSourceConfiguration) -> bool:
        """Return whether this process runs the command, args, cwd and env of `source`."""
        return _configuration_fingerprint(source) == self._fingerprint

    async def ensure_ready(self) -> str:
        if self._closed:
            raise _closed_error()
        await self._raise_if_broken()
        return await self._wait_until_ready()

    async def request(
        self,
        method: str,
        params: dict[str, JsonValue] | None = None,
        *,
        call_identity: tuple[str, str] | None = None,
        timeout_seconds: float,
    ) -> dict[str, JsonValue]:
        """Send one request and return the `result` of its response.

        A tool call gives its stable `call_identity`, so a retried call replays its write.
        Without it, the request gets a new identity, so a repeated discovery is sent again.
        """
        if self._closed:
            raise _closed_error()
        await self._raise_if_broken()
        if call_identity is None:
            call_identity = (
                self._action_id,
                f"{method}-{self._instance_id}-{next(self._discovery_numbers)}",
            )
        # Starting the server and its MCP handshake send nothing to a tool yet: an app's call
        # whose limit passes here answers that its tool did not run.
        with tool_start_up():
            process_id = await self._wait_until_ready()
        return await self._send(
            process_id,
            method,
            params,
            write_identity=call_identity,
            timeout_seconds=timeout_seconds,
        )

    async def stop(self) -> None:
        """Close this object and stop its process."""
        await self.close()
        await self._stop_process()

    async def close(self) -> None:
        """Cancel the startup and the output reader, and fail the calls that still wait."""
        self._closed = True
        tasks: list[asyncio.Task[object]] = [
            task for task in (self._ready_task, self._task) if task is not None
        ]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        subscribers = list(self._subscribers.values())
        self._subscribers.clear()
        for subscriber in subscribers:
            if not subscriber.done():
                subscriber.set_exception(_closed_error())

    async def _send(
        self,
        process_id: str,
        method: str,
        params: dict[str, JsonValue] | None = None,
        *,
        write_identity: tuple[str, str],
        timeout_seconds: float | None,
        shared_identity: bool = False,
    ) -> dict[str, JsonValue]:
        # The request ID comes from the write identity, so a replayed write waits for the
        # response to the original request. A `shared_identity` is the start's own, which
        # another Host starting the same process also writes under.
        request_id = ":".join(write_identity)
        message: dict[str, JsonValue] = {"jsonrpc": "2.0", "id": request_id, "method": method}
        if params is not None:
            message["params"] = params
        action_id, call_id = write_identity
        await self._raise_if_broken()
        subscriber = self._subscribe(request_id)
        try:
            try:
                await self._write_line(
                    process_id,
                    json.dumps(message, separators=(",", ":")),
                    action_id=action_id,
                    call_id=call_id,
                )
            except BackgroundProcessOperationError as error:
                if error.code == "process_not_running":
                    # The server ended while no call waited, so no output reader saw it.
                    self._ended = True
                    raise await self._ended_error(error) from error
                if error.code != "indeterminate_process_operation":
                    raise
                if not (shared_identity and _another_host_writes_it(error)):
                    raise await self._break(error) from error
                # Another Host writes the same request under the same identity at this
                # moment: the server reads it once, and its response has this request ID.
            try:
                return await asyncio.wait_for(subscriber, timeout_seconds)
            except TimeoutError:
                raise BackgroundProcessOperationError(
                    "process_server_response_timeout",
                    f"timed out waiting for the stdio MCP {method} response",
                    retryable=True,
                ) from None
        finally:
            self._unsubscribe(request_id, subscriber)

    async def _wait_until_ready(self) -> str:
        if self._ready_task is None:
            self._ready_task = asyncio.create_task(self._initialize())
        # Concurrent first calls share one startup; a cancelled caller must not cancel it.
        # A failed startup is not retried here: the object is then no longer `usable`, and
        # the Host starts the next process of the chain, with new write identities.
        try:
            return await asyncio.shield(self._ready_task)
        except asyncio.CancelledError:
            # close() cancelled the startup. Only a caller that is itself cancelled gets
            # the cancellation.
            current_task = asyncio.current_task()
            if self._closed and current_task is not None and not current_task.cancelling():
                raise _closed_error() from None
            raise

    async def _initialize(self) -> str:
        if self._attach:
            process_id = await self._find_again()
            if process_id is not None:
                return process_id
            # It ended after the Host listed it: start the next process of its chain.
            self._generation += 1
            self._attach = False
        # One deadline covers the start, the initialize request and response, and the
        # initialized notification, because the transport does not limit each request.
        try:
            async with asyncio.timeout(self._source.startup_timeout_seconds):
                process_id = await self._start()
                self._process_id = process_id
                # Under the start's identity, so each start sends its own initialize, and no
                # Host reads the response of an earlier one.
                payload = await self._send(
                    process_id,
                    "initialize",
                    mcp_types.InitializeRequestParams(
                        protocolVersion=LATEST_HANDSHAKE_PROTOCOL_VERSION,
                        capabilities=(
                            PLUGIN_MCP_CLIENT_CAPABILITIES
                            if self._source.plugin is not None or self._announce_mcp_apps
                            else mcp_types.ClientCapabilities()
                        ),
                        clientInfo=MCP_CLIENT_INFO,
                    ).model_dump(mode="json", by_alias=True, exclude_none=True),
                    write_identity=(self._action_id, "initialize"),
                    timeout_seconds=None,
                    shared_identity=True,
                )
                result = _accept_initialize_result(payload)
                protocol_version = str(
                    result.model_dump(mode="json", by_alias=True)["protocolVersion"]
                )
                self._instructions = result.instructions
                await self._write_initialized(process_id)
        except asyncio.CancelledError:
            # The activity was cancelled during the startup: a process left running with no
            # handshake would hold its source until a Host gives up waiting on it.
            await asyncio.shield(self._stop_process())
            raise
        except Exception as error:
            # A process that did not complete its startup only holds a process slot.
            await self._stop_process()
            # The output reader can still wait for stdout, so the tail of a server that hung
            # comes from one more page of the stopped process.
            await self._read_stderr_tail()
            self._log_stderr("stdio MCP process failed to start")
            if isinstance(error, TimeoutError):
                raise BackgroundProcessOperationError(
                    "process_server_response_timeout",
                    "timed out starting the stdio MCP process",
                    retryable=True,
                    details=self._stderr_details(),
                ) from None
            if isinstance(error, BackgroundProcessOperationError) and self._stderr_details():
                raise _with_details(error, self._stderr_details()) from error
            raise
        logger.info(
            "Initialized stdio MCP process",
            process_id=process_id,
            source_id=self._source.id,
            protocol_version=protocol_version,
        )
        return process_id

    async def _find_again(self) -> str | None:
        """Use the running process of an earlier Host from the end of its output, or `None`."""
        process_id = _start_process_id(self._session_id, self._source, self._generation)
        page = await self._process_gateway.output(
            ProcessOutputRequest(
                session_id=self._session_id,
                process_id=process_id,
                from_="end",
                max_bytes=1,
                owner="mcp_host",
                limit=self._process_limit,
            )
        )
        if page.status != "running":
            return None
        self._process_id = process_id
        try:
            async with asyncio.timeout(self._source.startup_timeout_seconds):
                found = await self._read_initialize_response(process_id)
        except TimeoutError:
            # No `initialize` response in a whole startup: its starter died or gave up before
            # the handshake, and nobody will answer. The next process of the chain starts.
            logger.warning(
                "Stopping a stdio MCP process that never completed its startup",
                process_id=process_id,
                source_id=self._source.id,
            )
            await self._stop_process()
            self._process_id = None
            return None
        except McpAnswerRefusedError:
            await self._stop_process()
            self._process_id = None
            raise
        if found is None:
            # The process ended while starting: the next process of the chain starts.
            self._process_id = None
            return None
        payload, initialize_end = found
        if payload is not None:
            self._instructions = _accept_initialize_result(payload).instructions
        # Its starter's identity, so the server reads it once, whichever Host writes it
        # first: a call sent from here never reaches a server still waiting for it.
        await self._write_initialized(process_id)
        # The responses this Host waits for are written after its first request, so the
        # output before the end holds none of them.
        self._cursor = max(page.next_cursor, initialize_end)
        logger.info(
            "Found the running stdio MCP process again",
            process_id=process_id,
            source_id=self._source.id,
            generation=self._generation,
        )
        return process_id

    async def _read_initialize_response(
        self, process_id: str
    ) -> tuple[dict[str, JsonValue] | None, int] | None:
        """Read the `initialize` result of this start from the start of its output.

        The process server's output is the state between Hosts: the result carries the
        server's instructions, and a start without it yet is still starting, so this waits
        as its starter does. Returns the result and the cursor after it, or `None` when the
        process ended first. When the process server pruned the response, the server
        started long ago: the result is `None` (its instructions are unknown) and the server
        is kept, with its state.
        """
        request_id = f"{self._action_id}:initialize"
        cursor = 0
        line_buffer = _BoundedLineBuffer(self._max_answer_bytes)
        while True:
            request = ProcessOutputRequest(
                session_id=self._session_id,
                process_id=process_id,
                cursor=cursor,
                wait_ms=self._wait_ms,
                max_bytes=_INITIALIZE_PAGE_BYTES,
                owner="mcp_host",
                limit=self._process_limit,
            )
            page = await self._process_gateway.output(request)
            validate_process_output_page(request, page)
            if page.truncated_before:
                logger.warning(
                    "Lost the initialize response of a running stdio MCP process",
                    process_id=process_id,
                    source_id=self._source.id,
                    output_start_cursor=page.output_start_cursor,
                )
                return None, page.next_cursor
            cursor = page.next_cursor
            for line in line_buffer.feed(page.output):
                try:
                    message = _JsonRpcMessage.model_validate_json(line.rstrip("\r"))
                except ValidationError:
                    continue
                if message.method is not None or message.id != request_id:
                    continue
                if message.error is not None:
                    raise BackgroundProcessOperationError(
                        "mcp_server_error_response",
                        f"stdio MCP server returned error {message.error.code}: "
                        f"{message.error.message}",
                        details={"jsonrpcErrorCode": message.error.code},
                    )
                assert message.result is not None
                return message.result, cursor
            if page.status != "running" and not page.has_more:
                return None

    async def _write_initialized(self, process_id: str) -> None:
        """Send `notifications/initialized` under the start's identity, once for the server.

        Another Host that starts or finds the same process writes it under the same identity:
        the process server replays the receipt of the first, or reports the one still being
        written as indeterminate, which means it is written.
        """
        try:
            await self._write_line(
                process_id,
                _INITIALIZED_NOTIFICATION,
                action_id=self._action_id,
                call_id="initialized",
            )
        except BackgroundProcessOperationError as error:
            if not _another_host_writes_it(error):
                raise

    async def _stop_process(self) -> None:
        if self._process_id is None:
            return
        try:
            await self._process_gateway.stop(
                ProcessStopRequest(
                    session_id=self._session_id,
                    action_id=self._action_id,
                    call_id="stop",
                    process_id=self._process_id,
                    owner="mcp_host",
                    limit=self._process_limit,
                )
            )
        except BackgroundProcessOperationError as error:
            logger.warning(
                "Failed to stop stdio MCP process",
                process_id=self._process_id,
                source_id=self._source.id,
                error_code=error.code,
            )

    async def _start(self) -> str:
        request = ProcessStartRequest(
            session_id=self._session_id,
            action_id=self._action_id,
            call_id="start",
            command=shlex.join([self._launch.command, *self._launch.args]),
            command_environment="unix",
            direct=True,
            # A terminal cuts long request lines, echoes them, and mixes stderr into the
            # JSON-RPC output. Pipes pass each line whole and keep stderr apart.
            stdio="pipes",
            cwd=self._launch.cwd or "",
            env=dict(self._launch.env),
            # The server starts from a fixed PATH, LANG, HOME and TMPDIR, not from the
            # sandbox's environment: a stdio server gets only what its source configures.
            env_base="clean",
            # The model's `process.*` tools never list, stop, read or write this process.
            owner="mcp_host",
            limit=self._process_limit,
        )
        try:
            result = await self._process_gateway.start(request)
        except BackgroundProcessOperationError as error:
            if error.code == "command_not_found":
                self._abandoned_start = True
                raise McpServerUnreachableError(error.message) from error
            if not _another_host_writes_it(error):
                raise
            # Another Host starts this generation under the same identity: the process is
            # its, and this Host waits for its output as it does.
            logger.info(
                "Another Host is starting the stdio MCP process",
                process_id=request.process_id,
                source_id=self._source.id,
            )
            return request.process_id
        if result.process_id != request.process_id:
            raise BackgroundProcessOperationError(
                "invalid_process_server_response",
                "process start returned an unexpected process ID",
            )
        if result.status != "running":
            raise BackgroundProcessOperationError(
                "process_start_failed",
                "stdio MCP process did not remain running after start",
                details={"processId": result.process_id, "status": result.status},
            )
        logger.info(
            "Started stdio MCP process",
            process_id=result.process_id,
            source_id=self._source.id,
        )
        return result.process_id

    async def _write_line(
        self,
        process_id: str,
        line: str,
        *,
        action_id: str,
        call_id: str,
    ) -> None:
        text = line + "\n"
        result = await self._process_gateway.write(
            ProcessWriteRequest(
                session_id=self._session_id,
                action_id=action_id,
                call_id=call_id,
                process_id=process_id,
                text=text,
                owner="mcp_host",
                limit=self._process_limit,
            )
        )
        expected = len(text.encode())
        if result.bytes_written != expected:
            # The process server reports a full pipe as `process_input_full` and a cut write
            # as an indeterminate operation, so a short count is not expected on pipes.
            raise BackgroundProcessOperationError(
                "process_write_incomplete",
                "the stdio MCP server did not accept the whole request",
                details={"bytesWritten": result.bytes_written, "bytesExpected": expected},
            )

    async def _raise_if_broken(self) -> None:
        if self._broken is not None:
            raise await asyncio.shield(self._broken)

    async def _break(
        self, cause: BackgroundProcessOperationError
    ) -> BackgroundProcessOperationError:
        """Stop a process whose stdin can hold part of a request, and fail its calls.

        The process server reports a write that stopped part way as an indeterminate
        operation. The server would read the next request after the cut one, so it could
        parse no later line: each later call would wait for its whole timeout. The calls fail
        only once the stderr tail is in the error, so none of them reports it without the tail.
        """
        if self._broken is None:
            broken = self._broken = asyncio.get_running_loop().create_future()
            # Detached first, so the output reader does not fail them when the stop ends the
            # process.
            subscribers = list(self._subscribers.values())
            self._subscribers.clear()
            details: dict[str, JsonValue] = {"causeCode": cause.code, **cause.details}
            try:
                await self._stop_process()
                # The server can have crashed with a child alive in its group, so the write
                # got a broken pipe instead of `process_not_running`. The stopped process has
                # its tail.
                await self._read_stderr_tail()
                self._log_stderr("stdio MCP process ended")
                details.update(self._stderr_details())
            finally:
                error = BackgroundProcessOperationError(
                    "mcp_server_stdin_broken",
                    "the stdio MCP server did not accept a whole request, so it was stopped",
                    details=details,
                )
                for subscriber in subscribers:
                    if not subscriber.done():
                        subscriber.set_exception(error)
                broken.set_result(error)
        return await asyncio.shield(self._broken)

    async def _read_stderr_tail(self) -> None:
        if self._process_id is None or self._stderr_tail is not None:
            return
        try:
            page = await self._process_gateway.output(
                ProcessOutputRequest(
                    session_id=self._session_id,
                    process_id=self._process_id,
                    # The end of the output: a page from the cursor would return at once
                    # with unread stdout, before the process ends.
                    from_="end",
                    max_bytes=1,
                    owner="mcp_host",
                    limit=self._process_limit,
                )
            )
            if page.status == "running":
                # The process server refuses a write once the process group has exited, but
                # the drain keeps the tail a little later. Wait for the record to end.
                page = await self._process_gateway.output(
                    ProcessOutputRequest(
                        session_id=self._session_id,
                        process_id=self._process_id,
                        cursor=page.next_cursor,
                        wait_ms=_STDERR_TAIL_WAIT_MS,
                        max_bytes=1,
                        owner="mcp_host",
                        limit=self._process_limit,
                    )
                )
        except BackgroundProcessOperationError:
            return
        self._stderr_tail = page.stderr_tail

    async def _ended_error(
        self, error: BackgroundProcessOperationError
    ) -> BackgroundProcessOperationError:
        """Return `error` with the stderr tail of the ended server, and log the tail once."""
        await self._read_stderr_tail()
        self._log_stderr("stdio MCP process ended")
        return _with_details(error, self._stderr_details())

    def _stderr_details(self) -> dict[str, JsonValue]:
        return {"stderrTail": self._stderr_tail} if self._stderr_tail else {}

    def _log_stderr(self, event: str) -> None:
        if not self._stderr_tail or self._stderr_logged:
            return
        self._stderr_logged = True
        logger.warning(
            event,
            process_id=self._process_id,
            source_id=self._source.id,
            stderr_tail=self._stderr_tail,
        )

    def _subscribe(self, request_id: str | int) -> asyncio.Future[dict[str, JsonValue]]:
        # A JSON-RPC error completes the subscriber with an exception, so the future's
        # value is the `result` of a successful reply.
        if request_id in self._subscribers:
            raise BackgroundProcessOperationError(
                "duplicate_mcp_request_id",
                "stdio MCP process already has a request with this JSON-RPC ID",
            )
        subscriber = asyncio.get_running_loop().create_future()
        self._subscribers[request_id] = subscriber
        if self._task is None:
            self._task = asyncio.create_task(self._watch_output())
        return subscriber

    def _unsubscribe(
        self,
        request_id: str | int,
        subscriber: asyncio.Future[dict[str, JsonValue]],
    ) -> None:
        if self._subscribers.get(request_id) is subscriber:
            self._subscribers.pop(request_id)
        # `_break` can fail this future while its own write still runs. That caller then
        # raises the write's error, so mark this one as read.
        if subscriber.done() and not subscriber.cancelled():
            subscriber.exception()

    async def _watch_output(self) -> None:
        assert self._process_id is not None
        try:
            while self._subscribers:
                request = ProcessOutputRequest(
                    session_id=self._session_id,
                    process_id=self._process_id,
                    cursor=self._cursor,
                    wait_ms=self._wait_ms,
                    owner="mcp_host",
                    # The largest page, since each page is one round trip to the sandbox: a
                    # 1 MB result takes 16 pages instead of 64.
                    max_bytes=MAX_OUTPUT_PAGE_BYTES,
                    limit=self._process_limit,
                )
                page = await self._process_gateway.output(request)
                validate_process_output_page(request, page)
                if page.stderr_tail is not None:
                    self._stderr_tail = page.stderr_tail
                if page.status != "running":
                    self._ended = True
                if page.truncated_before:
                    # The process server pruned output that this reader did not read. The
                    # buffered partial line cannot be completed, and a response in the
                    # pruned output is lost, so its caller waits until its timeout.
                    logger.warning(
                        "Lost pruned stdio MCP process output",
                        process_id=self._process_id,
                        cursor=self._cursor,
                        output_start_cursor=page.output_start_cursor,
                    )
                    self._line_buffer.clear()
                self._cursor = page.next_cursor
                for line in self._line_buffer.feed(page.output):
                    try:
                        message = _JsonRpcMessage.model_validate_json(line.rstrip("\r"))
                    except ValidationError as error:
                        logger.warning(
                            "Failed to validate stdio MCP process output",
                            process_id=self._process_id,
                            # The raw line can contain tool data, so the log omits it.
                            validation_error=error.errors(
                                include_url=False, include_context=False, include_input=False
                            ),
                        )
                        continue
                    if message.method is not None:
                        # Server requests and notifications are not replies to our calls.
                        continue
                    if message.id is None:
                        # Only an error can have no request ID. No caller can be identified,
                        # so the affected caller waits until its timeout.
                        assert message.error is not None
                        logger.warning(
                            "Received stdio MCP error without a request ID",
                            process_id=self._process_id,
                            jsonrpc_error_code=message.error.code,
                            jsonrpc_error_message=message.error.message,
                        )
                        continue
                    subscriber = self._subscribers.pop(message.id, None)
                    if subscriber is None or subscriber.done():
                        continue
                    if message.error is not None:
                        subscriber.set_exception(
                            BackgroundProcessOperationError(
                                "mcp_server_error_response",
                                f"stdio MCP server returned error {message.error.code}: "
                                f"{message.error.message}",
                                details={"jsonrpcErrorCode": message.error.code},
                            )
                        )
                    else:
                        assert message.result is not None
                        subscriber.set_result(message.result)
                if page.status != "running" and not page.has_more and self._subscribers:
                    self._log_stderr("stdio MCP process ended")
                    raise BackgroundProcessOperationError(
                        "invalid_process_server_response",
                        "stdio MCP process ended before returning all expected responses",
                        details={"exitCode": page.exit_code, **self._stderr_details()},
                    )
        except Exception as error:
            if isinstance(error, McpAnswerRefusedError):
                self._ended = True
                await self._stop_process()
            subscribers = list(self._subscribers.values())
            self._subscribers.clear()
            for subscriber in subscribers:
                if not subscriber.done():
                    subscriber.set_exception(error)
        finally:
            self._task = None


_INITIALIZED_NOTIFICATION = json.dumps(
    {"jsonrpc": "2.0", "method": "notifications/initialized"}, separators=(",", ":")
)
# The initialize response is the server's first line, so a small page holds it, without
# re-reading the output that follows it.
_INITIALIZE_PAGE_BYTES = 16 * 1024


class _BoundedLineBuffer:
    def __init__(self, max_bytes: int | None) -> None:
        self._max_bytes = max_bytes
        self._chunks: list[str] = []
        self._buffered_bytes = 0

    def clear(self) -> None:
        self._chunks.clear()
        self._buffered_bytes = 0

    def feed(self, chunk: str) -> list[str]:
        if not chunk:
            return []
        lines: list[str] = []
        start = 0
        while True:
            newline = chunk.find("\n", start)
            if newline == -1:
                tail = chunk[start:]
                if tail:
                    if self._max_bytes is not None:
                        tail_bytes = len(tail.encode("utf-8"))
                        if self._buffered_bytes + tail_bytes > self._max_bytes:
                            self.clear()
                            raise _answer_over_limit_error(self._max_bytes)
                        self._buffered_bytes += tail_bytes
                    self._chunks.append(tail)
                return lines
            part = chunk[start:newline]
            if self._max_bytes is not None:
                part_bytes = len(part.encode("utf-8"))
                if self._buffered_bytes + part_bytes > self._max_bytes:
                    self.clear()
                    raise _answer_over_limit_error(self._max_bytes)
            if self._chunks:
                if part:
                    self._chunks.append(part)
                lines.append("".join(self._chunks))
                self.clear()
            else:
                lines.append(part)
            start = newline + 1


def _answer_over_limit_error(max_answer_bytes: int) -> McpAnswerRefusedError:
    reason = refusal_reason("over_limit", max_answer_bytes=max_answer_bytes)
    return McpAnswerRefusedError(f"MCP request failed: {reason}", refusal="over_limit")


def _accept_initialize_result(payload: dict[str, JsonValue]) -> mcp_types.InitializeResult:
    try:
        result = mcp_types.InitializeResult.model_validate(payload)
    except ValidationError as error:
        raise BackgroundProcessOperationError(
            "invalid_process_server_response",
            f"process_output returned an invalid MCP initialize response: {error}",
        ) from error
    protocol_version = str(result.model_dump(mode="json", by_alias=True)["protocolVersion"])
    if protocol_version not in HANDSHAKE_PROTOCOL_VERSIONS:
        raise BackgroundProcessOperationError(
            "unsupported_mcp_protocol_version",
            f"stdio MCP server selected unsupported protocol version {protocol_version}",
            details={"protocolVersion": protocol_version},
        )
    return result


def _with_details(
    error: BackgroundProcessOperationError, details: dict[str, JsonValue]
) -> BackgroundProcessOperationError:
    if not details:
        return error
    return BackgroundProcessOperationError(
        error.code,
        error.message,
        retryable=error.retryable,
        details={**error.details, **details},
    )


def _another_host_writes_it(error: BackgroundProcessOperationError) -> bool:
    """Whether a start, `initialize` or `initialized` under the start's shared identity failed
    only because another Host makes the same operation at this moment.

    The process server records an operation's intent before it acts, and reports a second one
    with that identity, while the first runs, as indeterminate. The start's identity is shared
    by every Host that starts or finds that process, so this is another Host's same write.
    """
    return error.code == "indeterminate_process_operation"


def _configuration_fingerprint(source: McpStdioSourceConfiguration) -> str:
    # Without `env`, the fingerprint of the processes started before `env` existed, so a new
    # Host finds them again after a deploy.
    key = source.process_key if source.env else source.namespace_owner_key
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def _start_action_id(source: McpStdioSourceConfiguration, generation: int) -> str:
    return f"mcp-stdio:{source.id}:{_configuration_fingerprint(source)}:{generation}"


def _start_process_id(session_id: str, source: McpStdioSourceConfiguration, generation: int) -> str:
    return background_process_id(session_id, _start_action_id(source, generation), "start")


def _closed_error() -> BackgroundProcessOperationError:
    return BackgroundProcessOperationError(
        "mcp_host_closed", "the stdio MCP Host closed before the response arrived"
    )


def relocated_plugin_source(
    source: McpStdioSourceConfiguration, mounted_root: str
) -> McpStdioSourceConfiguration:
    """`source` with its plugin's root replaced by `mounted_root`, where the sandbox put the files.

    A sandbox whose commands see its file paths as written mounts a plugin at its root, and
    `source` stays as it is.
    """

    if source.plugin is None or mounted_root == source.plugin.root:
        return source
    moves = [(source.plugin.root, mounted_root)]

    def moved(value: str) -> str:
        # Only the whole root, as `located_plugin` moves it: a sibling plugin's path stays.
        return moved_roots(value, moves)

    return source.model_copy(
        update={
            "command": moved(source.command),
            "args": [moved(arg) for arg in source.args],
            "cwd": moved(source.cwd) if source.cwd is not None else None,
            "env": {name: moved(value) for name, value in source.env.items()},
        }
    )


# `-I -S -c`: what follows the interpreter in the helper's command prefix.
_HELPER_FLAGS = tuple(shlex.split(HELPER_COMMAND_PREFIX)[1:])


@functools.cache
def _bridge_source() -> str:
    return Path(streamable_http_bridge.__file__).read_text(encoding="utf-8")


def bridge_launch(
    source: McpStdioSourceConfiguration, *, max_in_flight: int | None = None
) -> McpStdioSourceConfiguration:
    """What the process runs for `source`: the source itself, or, for a Streamable HTTP server,
    the Runtime's bridge, passed to the interpreter as `-c` with the server's URL after it.

    The bridge's source is added here, not in the configuration, which activity inputs carry
    at every turn. `-I` keeps the sandbox's `PYTHON*` variables and folders out of it. The
    bridge waits for an answer as long as the source's tool timeout, and relays at most
    `max_in_flight` calls at once (the Host's setting; None keeps the bridge's default). Neither
    is in the process's key: a new value applies to the next process.
    """

    if source.bridge is None:
        return source
    return source.model_copy(
        update={
            # The flags the sandbox helper starts with, read from its own prefix so a change to
            # them reaches the bridge too: `-I -S` keeps the image `python3`'s variables, own
            # packages and `.pth` files out of it.
            "args": [*_HELPER_FLAGS, _bridge_source(), *source.args],
            "env": {
                **source.env,
                streamable_http_bridge.TIMEOUT_ENV: str(
                    bounded_wait_seconds(source.tool_timeout_seconds)
                ),
                **(
                    {streamable_http_bridge.MAX_IN_FLIGHT_ENV: str(max_in_flight)}
                    if max_in_flight is not None
                    else {}
                ),
            },
        }
    )


def _require_stdio_source(source: McpSourceConfiguration) -> McpStdioSourceConfiguration:
    if not isinstance(source, McpStdioSourceConfiguration):
        raise ValueError(f"stdio MCP Host cannot resolve {source.transport!r} source {source.id!r}")
    return source


__all__ = ["McpStdioCapabilityHost"]
