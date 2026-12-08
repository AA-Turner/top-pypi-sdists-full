"""Owned synchronous sandbox streams."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from threading import Event, Lock, Timer
from typing import Any, Self

from azure.core.rest import HttpResponse
from websockets.exceptions import ConnectionClosed, ConnectionClosedOK, InvalidHandshake, InvalidStatus
from websockets.sync.client import ClientConnection, connect

from azure.containerapps.sandbox._websocket_helpers import (
    _close_sync_websocket,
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
    """Single-pass iterator over unbuffered log bytes.

    Use ``with`` or ``close()`` when stopping early. Chunks need not align
    with lines or JSON records.
    """

    def __init__(self, response: HttpResponse) -> None:
        self._response = response
        self._chunks = response.iter_bytes()

    @property
    def closed(self) -> bool:
        """Whether the log stream is closed."""
        return self._response.is_closed

    def close(self) -> None:
        """Close only this log stream."""
        self._response.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def __iter__(self) -> Self:
        return self

    def __next__(self) -> bytes:
        if self.closed:
            raise StopIteration
        try:
            return next(self._chunks)
        except BaseException:
            self.close()
            raise


class _TextStream:
    def __init__(self, connection: ClientConnection) -> None:
        self._connection = connection
        self._closed = False
        self._close_lock = Lock()
        self._write_lock = Lock()
        self._close_code: int | None = None
        self._close_reason: str | None = None

    @property
    def closed(self) -> bool:
        """Whether the connection has been closed or has reached EOF."""
        return self._closed

    def _read(self, timeout: float | None) -> str | None:
        if timeout is not None:
            _validate_timeout(timeout, "timeout")
        if self._closed:
            return None
        try:
            message = self._connection.recv(timeout=timeout)
        except TimeoutError:
            self.close()
            raise
        except ConnectionClosedOK as exc:
            self.close()
            if exc.rcvd is None or exc.rcvd.code not in (1000, 1005):
                raise SandboxStreamError("Sandbox stream closed abnormally.") from exc
            self._close_code = exc.rcvd.code
            self._close_reason = exc.rcvd.reason
            return None
        except ConnectionClosed as exc:
            self.close()
            raise SandboxStreamError("Sandbox stream closed abnormally.") from exc
        if not isinstance(message, str):
            self.close()
            raise SandboxStreamError("Sandbox stream messages must be text.")
        return message

    def _write(self, messages: Iterable[str]) -> None:
        if self._closed:
            raise ValueError("Sandbox stream is closed.")
        if not self._write_lock.acquire(blocking=False):
            raise RuntimeError("Concurrent exec session writes are not supported.")
        try:
            for message in messages:
                self._connection.send(message)
        except ConnectionClosed as exc:
            self.close()
            raise SandboxStreamError("Sandbox stream closed during write.") from exc
        finally:
            self._write_lock.release()

    def close(self) -> None:
        """Close only this connection, idempotently, within its close timeout."""
        with self._close_lock:
            if self._closed:
                return
            self._closed = True
        # A blocked send may hold the protocol lock before close's own timeout.
        _close_sync_websocket(self._connection)

    def __enter__(self) -> Self:
        if self._closed:
            raise ValueError("Sandbox stream is closed.")
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()


class SandboxProcessStream(_TextStream):
    """Read-only stream of raw ``top`` snapshots, one per text message.

    Use ``with`` or ``close()``. Only one read may be pending. A read timeout
    closes this connection and raises ``TimeoutError``.
    """

    def read_snapshot(self, *, timeout: float | None = None) -> str | None:
        """Return the next complete snapshot, or ``None`` at normal EOF."""
        return self._read(timeout)

    def __iter__(self) -> Iterator[str]:
        while (snapshot := self.read_snapshot()) is not None:
            yield snapshot


class SandboxExecSession(_TextStream):
    """Interactive exec session with a service-acknowledged ``session_id``.

    One reader and one writer may operate concurrently. Read while sending
    large inputs to avoid backpressure; serialize writes, resizes, and EOF.
    Use ``with`` or ``close()`` to release the connection.
    """

    _session_id: str

    @property
    def session_id(self) -> str:
        """The session ID confirmed by the service during startup."""
        return self._session_id

    def receive(self, *, timeout: float | None = None) -> SandboxExecEvent:
        """Read an output/status event; timeouts close the connection."""
        message = self._read(timeout)
        if message is None:
            return SandboxExecEvent("closed", code=self._close_code, reason=self._close_reason)
        try:
            event = _exec_frame(message)
            if isinstance(event, str):
                raise SandboxStreamError("Unexpected exec session acknowledgement.")
            return event
        except SandboxStreamError:
            self.close()
            raise

    def send_input(self, data: bytes | bytearray | memoryview) -> None:
        """Send bytes to stdin, base64-encoded in chunks of at most 8 KiB."""
        self._write(_input_messages(data))

    def resize(self, height: int, width: int) -> None:
        """Resize the terminal in rows and columns (unsigned 32-bit integers)."""
        self._write((_resize_message(height, width),))

    def close_input(self) -> None:
        """Send EOF to stdin without closing the session."""
        self._write(('{"type":"close_stdin"}',))

    def __iter__(self) -> Iterator[SandboxExecEvent]:
        while (event := self.receive()).type != "closed":
            yield event


def _connect(
    url: str, token: str, *, connect_timeout: float, close_timeout: float,
) -> ClientConnection:
    try:
        return connect(url, **_connection_options(
            token, connect_timeout=connect_timeout, close_timeout=close_timeout,
        ))
    except InvalidStatus as exc:
        raise SandboxStreamError(f"WebSocket upgrade failed (HTTP {exc.response.status_code}).") from exc
    except TimeoutError:
        raise
    except (InvalidHandshake, OSError) as exc:
        raise SandboxStreamError("Unable to open sandbox WebSocket.") from exc


def _start_exec_session(
    url: str, token: str, start: str, *,
    connect_timeout: float, handshake_timeout: float, close_timeout: float,
) -> SandboxExecSession:
    session = SandboxExecSession(_connect(
        url, token, connect_timeout=connect_timeout, close_timeout=close_timeout,
    ))
    expired = Event()

    def expire() -> None:
        expired.set()
        session._connection.close_socket()

    deadline = Timer(handshake_timeout, expire)
    deadline.daemon = True
    try:
        deadline.start()
        session._write((start,))
        session._session_id = _session_id(session._read(handshake_timeout))
    except BaseException as exc:
        session.close()
        if expired.is_set():
            raise TimeoutError("Exec session handshake timed out.") from exc
        raise
    finally:
        deadline.cancel()
        if deadline.ident is not None:
            deadline.join()
    if expired.is_set():
        session.close()
        raise TimeoutError("Exec session handshake timed out.")
    return session
