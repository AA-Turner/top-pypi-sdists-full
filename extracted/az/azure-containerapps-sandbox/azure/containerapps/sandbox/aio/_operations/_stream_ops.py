"""Async exec, process, and log streaming operations for a sandbox."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Literal

from azure.core.exceptions import HttpResponseError
from azure.core.tracing.decorator_async import distributed_trace_async

from azure.containerapps.sandbox._helpers import _raise_if_error
from azure.containerapps.sandbox._stream_helpers import _exec_start_message, _log_request, _stream_url
from azure.containerapps.sandbox._websocket_helpers import _validate_timeout
from azure.containerapps.sandbox.aio._streams import (
    SandboxExecSession, SandboxLogStream, SandboxProcessStream, _connect, _start_exec_session,
)


class AsyncStreamOperationsMixin:
    """Async streaming operations using the client's endpoint and credential."""

    async def start_exec_session(
        self,
        command: str,
        *,
        arguments: Sequence[str] | None = None,
        environment: Mapping[str, str] | None = None,
        working_directory: str | None = None,
        user: str | None = None,
        allocate_terminal: bool = True,
        enable_standard_input: bool = True,
        height: int = 24,
        width: int = 80,
        run_detached: bool = False,
        container_name: str | None = None,
        connect_timeout: float = 10,
        handshake_timeout: float = 10,
        close_timeout: float = 5,
    ) -> SandboxExecSession:
        """Start interactive exec and await the service's session ID.

        ``command`` is an executable, not a shell command line; pass shell
        arguments explicitly. Terminal/stdin are enabled by default. Use
        ``async with await sandbox.start_exec_session(...)`` or await close.
        Read concurrently when sending large inputs; serialize writes.

        Timeouts are positive seconds and bound the upgrade and start/ack
        respectively, not token acquisition. Use ``asyncio.timeout`` to bound
        the entire call. Cancellation releases the owned WebSocket.
        Invalid inputs fail before authentication or network I/O.
        """
        start = _exec_start_message(
            command, arguments=arguments, environment=environment,
            working_directory=working_directory, user=user,
            allocate_terminal=allocate_terminal, enable_standard_input=enable_standard_input,
            height=height, width=width, run_detached=run_detached,
        )
        _validate_timeout(handshake_timeout, "handshake_timeout")
        url = _stream_url(self, "exec/stream", container_name, connect_timeout, close_timeout)
        token = await self._credential.get_token(self._scope)
        return await _start_exec_session(
            url, token.token, start, connect_timeout=connect_timeout,
            handshake_timeout=handshake_timeout, close_timeout=close_timeout,
        )

    async def open_process_stream(
        self,
        *,
        container_name: str | None = None,
        connect_timeout: float = 10,
        close_timeout: float = 5,
    ) -> SandboxProcessStream:
        """Open raw ``top`` snapshots; use ``async with`` or await close.

        Each text message is one snapshot. Timeouts are positive seconds and
        do not bound token acquisition. Read cancellation closes the socket.
        """
        url = _stream_url(self, "processes/stream", container_name, connect_timeout, close_timeout)
        token = await self._credential.get_token(self._scope)
        return SandboxProcessStream(await _connect(
            url, token.token, connect_timeout=connect_timeout, close_timeout=close_timeout,
        ))

    @distributed_trace_async
    async def open_log_stream(
        self,
        *,
        tail_lines: int = 100,
        log_format: Literal["text", "json"] = "text",
        follow: bool = True,
        container_name: str | None = None,
        **kwargs: Any,
    ) -> SandboxLogStream:
        """Open unbuffered HTTP logs and consume the stream with ``async for``.

        ``tail_lines`` is 0-300. ``log_format`` selects plain text or NDJSON.
        Chunks are raw bytes, not necessarily whole lines/records. Use
        ``async with await sandbox.open_log_stream(...)`` to close on early
        exit, cancellation, or error. This uses the existing HTTP pipeline.
        """
        request = _log_request(self, tail_lines, log_format, follow, container_name)
        error_map = kwargs.pop("error_map", None)
        response = await self._generated.send_request(request, stream=True, **kwargs)
        try:
            if response.status_code != 200:
                await response.read()
                _raise_if_error(response, error_map)
                raise HttpResponseError(response=response)
            return SandboxLogStream(response)
        except BaseException:
            await response.close()
            raise
