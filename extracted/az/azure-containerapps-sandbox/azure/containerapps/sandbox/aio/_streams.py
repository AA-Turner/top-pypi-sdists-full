"""Owned asyncio sandbox streams."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Iterable
from typing import Any, Self

from azure.core.rest import AsyncHttpResponse
from websockets.asyncio.client import ClientConnection
from websockets.exceptions import ConnectionClosed, ConnectionClosedOK, InvalidHandshake, InvalidStatus

from azure.containerapps.sandbox._websocket_helpers import (
    _NoRedirectConnect,
    _close_async_websocket,
    _connection_options,
    _validate_timeout,
)
from azure.containerapps.sandbox._stream_helpers import (
    SandboxExecEvent,
    SandboxStreamError,
    _exec_frame,
    _input_messages,
    _resize_message,
    _session_id,
)


class SandboxLogStream:
    """Single-pass async iterator over unbuffered log bytes.

    Use ``async with`` or await ``close()`` when stopping early. Chunks need
    not align with lines or JSON records. Only one read may be pending.
    """

    def __init__(self, response: AsyncHttpResponse) -> None:
        self._response = response
        self._chunks = response.iter_bytes()

    @property
    def closed(self) -> bool:
        """Whether the log stream is closed."""
        return self._response.is_closed

    async def close(self) -> None:
        """Close only this log stream."""
        await self._response.close()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()

    def __aiter__(self) -> Self:
        return self

    async def __anext__(self) -> bytes:
        if self.closed:
            raise StopAsyncIteration
        try:
            return await anext(self._chunks)
        except BaseException:
            await self.close()
            raise


class _TextStream:
    def __init__(self, connection: ClientConnection) -> None:
        self._connection = connection
        self._closed = False
        self._writing = False
        self._close_code: int | None = None
        self._close_reason: str | None = None

    @property
    def closed(self) -> bool:
        """Whether the connection has been closed or has reached EOF."""
        return self._closed

    async def _read(self, timeout: float | None) -> str | None:
        if timeout is not None:
            _validate_timeout(timeout, "timeout")
        if self._closed:
            return None
        try:
            async with asyncio.timeout(timeout):
                message = await self._connection.recv()
        except (asyncio.CancelledError, TimeoutError):
            await self.close()
            raise
        except ConnectionClosedOK as exc:
            await self.close()
            if exc.rcvd is None or exc.rcvd.code not in (1000, 1005):
                raise SandboxStreamError("Sandbox stream closed abnormally.") from exc
            self._close_code = exc.rcvd.code
            self._close_reason = exc.rcvd.reason
            return None
        except ConnectionClosed as exc:
            await self.close()
            raise SandboxStreamError("Sandbox stream closed abnormally.") from exc
        if not isinstance(message, str):
            await self.close()
            raise SandboxStreamError("Sandbox stream messages must be text.")
        return message

    async def _write(self, messages: Iterable[str]) -> None:
        if self._closed:
            raise ValueError("Sandbox stream is closed.")
        if self._writing:
            raise RuntimeError("Concurrent exec session writes are not supported.")
        self._writing = True
        try:
            for message in messages:
                await self._connection.send(message)
        except asyncio.CancelledError:
            await self.close()
            raise
        except ConnectionClosed as exc:
            await self.close()
            raise SandboxStreamError("Sandbox stream closed during write.") from exc
        finally:
            self._writing = False

    async def close(self) -> None:
        """Close only this connection, including on cancellation or timeout."""
        if not self._closed:
            self._closed = True
            await _close_async_websocket(self._connection)

    async def __aenter__(self) -> Self:
        if self._closed:
            raise ValueError("Sandbox stream is closed.")
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()


class SandboxProcessStream(_TextStream):
    """Read-only async stream of raw ``top`` snapshots.

    Only one read may be pending. Use ``async with`` or await ``close()``.
    Read timeout or task cancellation releases this connection.
    """

    async def read_snapshot(self, *, timeout: float | None = None) -> str | None:
        """Return the next complete snapshot, or ``None`` at normal EOF."""
        return await self._read(timeout)

    async def __aiter__(self) -> AsyncIterator[str]:
        while (snapshot := await self.read_snapshot()) is not None:
            yield snapshot


class SandboxExecSession(_TextStream):
    """Interactive async exec session with an acknowledged ``session_id``.

    One reader and one writer may operate concurrently. Read while sending
    large inputs to avoid backpressure; serialize writes, resizes, and EOF.
    Use ``async with`` or await ``close()`` to release the connection.
    """

    _session_id: str

    @property
    def session_id(self) -> str:
        """The session ID confirmed by the service during startup."""
        return self._session_id

    async def receive(self, *, timeout: float | None = None) -> SandboxExecEvent:
        """Read an output/status event; cancellation/timeouts close the socket."""
        message = await self._read(timeout)
        if message is None:
            return SandboxExecEvent("closed", code=self._close_code, reason=self._close_reason)
        try:
            event = _exec_frame(message)
            if isinstance(event, str):
                raise SandboxStreamError("Unexpected exec session acknowledgement.")
            return event
        except SandboxStreamError:
            await self.close()
            raise

    async def send_input(self, data: bytes | bytearray | memoryview) -> None:
        """Send stdin bytes in base64-encoded chunks of at most 8 KiB."""
        await self._write(_input_messages(data))

    async def resize(self, height: int, width: int) -> None:
        """Resize the terminal in rows and columns (unsigned 32-bit integers)."""
        await self._write((_resize_message(height, width),))

    async def close_input(self) -> None:
        """Send EOF to stdin without closing the session."""
        await self._write(('{"type":"close_stdin"}',))

    async def __aiter__(self) -> AsyncIterator[SandboxExecEvent]:
        while (event := await self.receive()).type != "closed":
            yield event


async def _connect(
    url: str, token: str, *, connect_timeout: float, close_timeout: float,
) -> ClientConnection:
    try:
        return await _NoRedirectConnect(url, **_connection_options(
            token, connect_timeout=connect_timeout, close_timeout=close_timeout,
        ))
    except InvalidStatus as exc:
        raise SandboxStreamError(f"WebSocket upgrade failed (HTTP {exc.response.status_code}).") from exc
    except TimeoutError:
        raise
    except (InvalidHandshake, OSError) as exc:
        raise SandboxStreamError("Unable to open sandbox WebSocket.") from exc


async def _start_exec_session(
    url: str, token: str, start: str, *,
    connect_timeout: float, handshake_timeout: float, close_timeout: float,
) -> SandboxExecSession:
    session = SandboxExecSession(await _connect(
        url, token, connect_timeout=connect_timeout, close_timeout=close_timeout,
    ))
    try:
        async with asyncio.timeout(handshake_timeout):
            await session._write((start,))
            session._session_id = _session_id(await session._read(None))
        return session
    except BaseException:
        await session.close()
        raise
