from __future__ import annotations

import asyncio
import concurrent.futures
import contextlib
import socket as socket_mod
import struct
import sys
import threading
import time
from collections import deque
from collections.abc import Awaitable, Callable, Coroutine, Generator, Sequence
from types import TracebackType
from typing import Annotated, Any, NamedTuple, Self

import httpx2
from httpx2.websockets import (
    AsyncWebSocketSession,
    HTTPXWSException,
    WebSocketDisconnect,
    WebSocketNetworkError,
    WebSocketSession,
    WebSocketUpgradeError,
)
from pydantic import Field, TypeAdapter
from wsproto.connection import ConnectionState
from wsproto.events import CloseConnection, Message
from wsproto.frame_protocol import CloseReason
from wsproto.utilities import LocalProtocolError

from ._errors import _checked
from ._models import (
    CHECK_SECONDS,
    CHUNK_BYTES,
    CLOSE_SECONDS,
    REPLACED_CLOSE_CODE,
    RETRY_SECONDS,
    STDERR,
    STDIN,
    STDOUT,
    UNACKNOWLEDGED_LIMIT_BYTES,
    UNOPENED_SECONDS,
    RelayAck,
    RelayExit,
    RelayMessage,
)

HEADER = struct.Struct(">BQ")
MAX_MESSAGE_BYTES = 1_048_576
SILENCE_TIMEOUT_SECONDS = 20
CLOSE_TIMEOUT_SECONDS = 5
DROP_NOTICE_SECONDS = 1
LOST = "The sandbox ended or was paused before the process reported an exit, so its exit is unknown."
REPLACED_MESSAGE = "Another client attached to the process, which detached this one."
CLOSED = "The attach was closed."
UNDELIVERED = "The attach was closed before the process took all of the input, the end of the input or the signals it was sent. Some of it may be lost."
OVERTAKEN = "Another thread closed the attachment or ended its input while this write was starting, so none of its data was sent."
MAIN_ENDED = "An attachment needs the main thread, which has ended. Keep it running, for example by joining your threads."
FORKED = "An attachment stays with the process that opened it. To use it after a fork, call attach_process again there, which detaches the other process."
LOOP_ENDED = "The event loop that this attachment ran on has ended. Await the attachment before the loop ends."
WAIT_BLOCKS = "wait blocks the event loop that this attachment runs on, so it would never return. Use `await attachment`."
BLOCKED = (
    "No WebSocket to {host} opened, though the Sandcovery API answers. "
    "A proxy or firewall on this network may be blocking it. "
    "Ask whoever runs the network to allow WebSockets to {host}."
)
OUTPUT_NAMES = {STDOUT: "stdout", STDERR: "stderr"}

GONE = (WebSocketNetworkError, LocalProtocolError)
REMOTE_CLOSED = (ConnectionState.REMOTE_CLOSING, ConnectionState.CLOSED)
ANSWERS = (CloseReason.NORMAL_CLOSURE, CloseReason.NO_STATUS_RCVD)

Sink = Callable[[bytes], object]
Check = Callable[[], str | None]
AsyncCheck = Callable[[], Awaitable[str | None]]
Connect = Callable[[], contextlib.AbstractContextManager[WebSocketSession] | None]
AsyncConnect = Callable[
    [], Awaitable[contextlib.AbstractAsyncContextManager[AsyncWebSocketSession] | None]
]


class AttachError(Exception):
    pass


class ProcessExit(NamedTuple):
    code: int
    signal: str | None


_relay_message = TypeAdapter(Annotated[RelayMessage, Field(discriminator="type")])
_dimension = TypeAdapter(Annotated[int, Field(strict=True, ge=1, le=65535)])
_signal_name = TypeAdapter(Annotated[str, Field(strict=True, min_length=1)])


def _frame(stream: int, offset: int, data: bytes) -> bytes:
    return HEADER.pack(stream, offset) + data


class _Done:
    def __bool__(self) -> bool:
        return False

    def __await__(self) -> Generator[Any]:
        yield from ()


class _Pending:
    def __init__(self, task: asyncio.Task[None]) -> None:
        self._task = task

    def __await__(self) -> Generator[Any]:
        return asyncio.shield(self._task).__await__()


class _Closing:
    def __init__(
        self,
        attachment: ProcessAttachment,
        task: asyncio.Task[None] | None = None,
    ) -> None:
        self._attachment = attachment
        self._task = task

    def __await__(self) -> Generator[Any]:
        if self._task is not None:
            yield from asyncio.shield(self._task).__await__()
        if (failure := self._attachment._claim()) is not None:
            raise failure


class _Passes(contextlib.AbstractContextManager[None]):
    def __init__(
        self,
        attachment: ProcessAttachment,
        session: WebSocketSession | AsyncWebSocketSession,
        message: bytes | dict[str, object],
        unsent: tuple[type[Exception], ...],
    ) -> None:
        self._attachment = attachment
        self._session = session
        self._message = message
        self._unsent = unsent

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool:
        self._attachment._passed(self._session, self._message, error)
        return isinstance(error, self._unsent)


class _Settles(contextlib.AbstractContextManager[None]):
    def __init__(self, attachment: ProcessAttachment) -> None:
        self._attachment = attachment

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool:
        if isinstance(error, Exception):
            self._attachment._settle(error)
            return True
        return False


class _Reports(contextlib.AbstractContextManager[None]):
    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool:
        if isinstance(error, Exception):
            sys.excepthook(type(error), error, traceback)
            return True
        return False


def _limit_silence(raw: socket_mod.socket | None, seconds: int) -> None:
    if sys.platform == "linux" and raw is not None:
        with contextlib.suppress(OSError):
            raw.setsockopt(
                socket_mod.IPPROTO_TCP, socket_mod.TCP_USER_TIMEOUT, seconds * 1000
            )


def _hang_up(session: WebSocketSession, sending: threading.Lock) -> None:
    raw = session.stream.get_extra_info("socket")
    if raw is None or raw.fileno() < 0 or session.connection.state in REMOTE_CLOSED:
        return
    with contextlib.suppress(OSError):
        socket_mod.socket.shutdown(raw, socket_mod.SHUT_RDWR)
    with sending:
        if raw.fileno() < 0:
            return
    with contextlib.suppress(TimeoutError, HTTPXWSException):
        while True:
            session.receive(CLOSE_TIMEOUT_SECONDS)


def _payload(data: bytes | str) -> bytes:
    return data.encode() if isinstance(data, str) else bytes(memoryview(data))


class ProcessAttachment:
    _socket: Any
    _outbox: deque[Any]
    _leaving: Sequence[Any]

    def __init__(
        self,
        *,
        leaving: Sequence[ProcessAttachment],
        unreported: set[Any],
        stdout: Sink | None,
        stderr: Sink | None,
    ) -> None:
        self._leaving = leaving
        self._unreported = unreported
        self._sinks = {STDOUT: stdout, STDERR: stderr}
        self._lock = threading.Condition()
        self._done: concurrent.futures.Future[ProcessExit] = concurrent.futures.Future()
        self._done.set_running_or_notify_cancel()
        self._outcome: ProcessExit | Exception | None = None
        self._received: dict[int, int] = {}
        self._unacknowledged: list[tuple[int, bytes]] = []
        self._signals: list[tuple[int, bool, dict[str, object]]] = []
        self._passing: bytes | dict[str, object] | None = None
        self._eof_passed = False
        self._eof_sent = False
        self._lost = False
        self._exited: ProcessExit | None = None
        self._size: tuple[int, int] | None = None
        self._socket = None
        self._check_at: float | None = None
        self._closing = False
        self._closed = CLOSED
        self._close_by = 0.0
        self._ended = False
        self._undelivered = False
        self._told = False
        self._opened = False
        self._parting = False
        self._process_over = False
        self._overtaken: bytes | dict[str, object] | None = None
        self._ready = False
        self._refused_by: str | None = None
        self._synced = False
        self._tried_at: float | None = None
        self._unconfirmed: set[object] = set()
        self._retries = 0
        self._stdin_acked = 0
        self._stdin_end = 0
        self._writes = 0
        self._untaken = 0

    def __enter__(self) -> Self:
        return self

    def __exit__(self, kind: type[BaseException] | None, *_: object) -> None:
        try:
            self.close()
        except Exception:
            if kind is None:
                raise
            self._told = False
            self._remember()

    def write(self, data: bytes | str) -> Awaitable[None]:
        raise NotImplementedError

    def end_stdin(self) -> Awaitable[None]:
        raise NotImplementedError

    def resize(self, cols: int, rows: int) -> None:
        size = (
            _checked(_dimension.validate_python)(cols),
            _checked(_dimension.validate_python)(rows),
        )
        with self._lock:
            self._size = size
            if self._live():
                self._send({"cols": cols, "rows": rows, "type": "resize"})
        self._sent()

    def send_signal(self, name: str) -> None:
        name = _checked(_signal_name.validate_python)(name)
        with self._lock:
            if self._late():
                return
            message: dict[str, object] = {"name": name, "type": "signal"}
            self._signals.append((self._stdin_end, self._ended, message))
            if self._live():
                self._send(message)
        self._sent()

    def wait(self, timeout: float | None = None) -> ProcessExit:
        try:
            return self._done.result(timeout)
        except Exception as error:
            if error is self._outcome:
                self._tell()
            raise

    def __await__(self) -> Generator[Any, None, ProcessExit]:
        done = asyncio.wrap_future(self._done)
        try:
            return (yield from done.__await__())
        except BaseException as error:
            if done.done() and not done.cancelled() and error is done.exception():
                self._tell()
            raise

    def close(self) -> Awaitable[None]:
        raise NotImplementedError

    def _finish(self) -> None:
        raise NotImplementedError

    def _forked(self) -> None:
        self._lock = threading.Condition()
        self._socket = None
        self._closing = True
        self._done = concurrent.futures.Future()
        self._resolve(self._outcome or AttachError(FORKED))

    def _over(self) -> bool:
        raise NotImplementedError

    def _patience(self) -> float:
        if self._leaving:
            if not all(attachment._over() for attachment in self._leaving):
                return CLOSE_SECONDS
            self._follow()
        return self._close_by - time.monotonic()

    def _follow(self) -> None:
        self._leaving = ()
        self._close_by = max(self._close_by, time.monotonic() + CLOSE_SECONDS)

    def _waiting(self) -> bool:
        return bool(
            self._writes
            or self._unacknowledged
            or self._signals
            or (self._ended and not (self._live() and self._eof_passed))
        )

    def _missing(self) -> bool:
        return not self._process_over and bool(
            self._lost
            or self._writes
            or self._unacknowledged
            or self._signals
            or (self._ended and not self._eof_sent)
            or (self._closing and self._unconfirmed)
            or (self._closing and self._ended and not self._eof_passed)
        )

    def _leave(self) -> None:
        with self._lock:
            closed = AttachError(UNDELIVERED if self._missing() else self._closed)
            self._settle(self._exited or closed)

    def _late(self) -> bool:
        if not self._done.done():
            return False
        self._undelivered = self._undelivered or not self._closing
        self._remember()
        return True

    def _remember(self) -> None:
        if self._failure() is not None:
            self._unreported.add(self)

    def _tell(self) -> None:
        self._told = True
        self._unreported.discard(self)

    def _claim(self) -> Exception | None:
        with self._lock:
            failure = self._failure()
            if failure is not None:
                self._tell()
            return failure

    def _failure(self) -> Exception | None:
        if (
            self._undelivered
            and not self._told
            and isinstance(self._outcome, Exception)
        ):
            return self._outcome
        return None

    def _depart(self) -> None:
        if not self._closing or self._parting:
            return
        self._close_by = max(self._close_by, time.monotonic() + CLOSE_SECONDS)
        if self._waiting():
            return
        if self._live():
            self._parting = True
            self._finish()
        else:
            self._leave()

    def _doubt(self) -> None:
        self._lost = self._lost or (self._closing and "signal" in self._unconfirmed)

    def _passed(
        self,
        session: WebSocketSession | AsyncWebSocketSession,
        message: bytes | dict[str, object],
        error: BaseException | None,
    ) -> None:
        with self._lock:
            self._passing = None
            if isinstance(message, bytes):
                return
            current = session is self._socket and message is not self._overtaken
            if message["type"] == "eof":
                self._eof_sent = self._eof_sent or error is None
                self._eof_passed = self._eof_passed or (error is None and current)
            elif message["type"] == "signal":
                if not isinstance(error, LocalProtocolError):
                    self._signals = [
                        signal for signal in self._signals if signal[2] is not message
                    ]
                    self._lost = (
                        self._lost
                        or error is not None
                        or (self._closing and not current)
                    )
                elif self._live() and not current:
                    self._resend()
            delivers = message["type"] in ("eof", "signal")
            if delivers and error is None and current:
                self._unconfirmed.add(message["type"])
            if delivers and (error is None or isinstance(error, Exception)):
                self._depart()

    def _send(self, message: bytes | dict[str, object]) -> None:
        raise NotImplementedError

    def _sent(self) -> None:
        pass

    def _wake(self) -> None:
        self._lock.notify_all()

    def _stop(self) -> None:
        raise NotImplementedError

    def _live(self) -> bool:
        return self._ready and self._synced

    def _eof(self) -> dict[str, object]:
        return {"offset": self._stdin_end, "stream": "stdin", "type": "eof"}

    def _room(self) -> bool:
        return (
            self._ended
            or self._done.done()
            or self._stdin_end - self._stdin_acked <= UNACKNOWLEDGED_LIMIT_BYTES
        )

    def _stdin(self, chunk: bytes) -> bool:
        if self._ended or self._late():
            return False
        offset = self._stdin_end
        self._unacknowledged.append((offset, chunk))
        self._stdin_end += len(chunk)
        if self._live():
            self._send(_frame(STDIN, offset, chunk))
        return True

    def _end(self) -> None:
        with self._lock:
            if self._ended or self._late():
                return
            self._ended = True
            if self._live():
                self._send(self._eof())
            self._wake()

    def _settle(self, outcome: ProcessExit | Exception) -> None:
        with self._lock:
            if self._done.done():
                return
            self._undelivered = self._missing()
            self._unacknowledged = []
            self._ready = False
            self._check_at = None
            try:
                self._stop()
            finally:
                self._resolve(outcome)
                self._remember()
                self._wake()

    def _resolve(self, outcome: ProcessExit | Exception) -> None:
        self._outcome = outcome
        if isinstance(outcome, ProcessExit):
            self._done.set_result(outcome)
        else:
            self._done.set_exception(outcome)

    def _retry(self, code: int | None) -> float | None:
        if code == REPLACED_CLOSE_CODE:
            self._settle(AttachError(REPLACED_MESSAGE))
        with self._lock:
            if self._parting:
                self._leave()
            if self._done.done():
                return None
            delay = RETRY_SECONDS[min(self._retries, len(RETRY_SECONDS) - 1)]
            self._retries += 1
            return delay

    def _attached(self, socket: WebSocketSession | AsyncWebSocketSession) -> bool:
        with self._lock:
            if self._parting:
                self._leave()
            if self._done.done():
                return False
            self._socket = socket
            self._doubt()
            self._unconfirmed.clear()
            self._eof_passed = False
            self._opened = True
            self._check_at = time.monotonic() + CHECK_SECONDS
            return True

    def _answered(
        self, socket: WebSocketSession | AsyncWebSocketSession, code: int
    ) -> None:
        with self._lock:
            if socket.connection.state is ConnectionState.CLOSED and code in ANSWERS:
                self._unconfirmed.clear()

    def _trying(self) -> None:
        if self._tried_at is None:
            self._tried_at = time.monotonic()

    def _refused(self, request: httpx2.Request) -> None:
        self._refused_by = request.url.host

    def _blocked(self) -> bool:
        return (
            not self._opened
            and self._tried_at is not None
            and time.monotonic() - self._tried_at >= UNOPENED_SECONDS
        )

    def _detached(self, socket: WebSocketSession | AsyncWebSocketSession) -> None:
        with self._lock:
            if self._socket is socket:
                self._socket = None
                self._ready = False
                self._outbox.clear()

    def _timeout(self) -> float:
        with self._lock:
            check_at = self._check_at
        return (
            DROP_NOTICE_SECONDS
            if check_at is None
            else min(DROP_NOTICE_SECONDS, max(0.0, check_at - time.monotonic()))
        )

    def _due(self) -> bool:
        with self._lock:
            return self._check_at is not None and self._check_at <= time.monotonic()

    def _watch(self, alive: bool) -> None:
        with self._lock:
            watching = alive and not self._ready and self._socket is not None
            self._check_at = time.monotonic() + CHECK_SECONDS if watching else None

    def _status(self, status: str | None) -> bool:
        if status == "lost":
            self._settle(AttachError(LOST))
        elif status is None:
            self._tried_at = None
        elif self._blocked():
            self._settle(AttachError(BLOCKED.format(host=self._refused_by)))
        return not self._done.done()

    def _message(self, message: str | bytes | bytearray) -> None:
        if not isinstance(message, str):
            self._output(bytes(message))
            return
        try:
            decoded = _relay_message.validate_json(message)
        except ValueError:
            return
        if isinstance(decoded, RelayExit) and not self._parting:
            self._exit(ProcessExit(decoded.code, decoded.signal))
            return
        with self._lock:
            if self._done.done():
                return
            if isinstance(decoded, RelayExit):
                self._process_over = True
                self._unconfirmed.clear()
                if not self._outbox and self._passing is None:
                    self._leave()
                return
            if isinstance(decoded, RelayAck):
                self._acknowledge_stdin(decoded.offset)
            elif decoded.type == "ready":
                self._ready = True
                self._retries = 0
                self._check_at = None
                if self._synced and not self._parting:
                    self._resend()
                    self._depart()
            else:
                self._ready = False
                self._doubt()
                self._overtaken = self._passing
                self._outbox.clear()
                self._check_at = time.monotonic() + CHECK_SECONDS
                if self._closing and (self._parting or not self._waiting()):
                    self._leave()

    def _exit(self, exit: ProcessExit) -> None:
        self._settle(exit)

    def _queue_output_ack(self, name: str, offset: int) -> None:
        for queued in self._output_acks():
            if queued["stream"] == name:
                queued["offset"] = offset
                return
        self._send({"offset": offset, "stream": name, "type": "ack"})

    def _output_acks(self) -> deque[Any]:
        return deque(
            entry
            for entry in self._outbox
            if isinstance(entry, dict) and entry["type"] == "ack"
        )

    def _resend(self) -> None:
        self._eof_passed = False
        self._outbox = self._output_acks()
        signals = deque(
            signal for signal in self._signals if signal[2] is not self._passing
        )
        for offset, data in self._unacknowledged:
            while signals and signals[0][0] <= offset:
                self._send(signals.popleft()[2])
            self._send(_frame(STDIN, offset, data))
        while signals and not signals[0][1]:
            self._send(signals.popleft()[2])
        if self._ended:
            self._send(self._eof())
        for *_, message in signals:
            self._send(message)
        if self._size is not None:
            cols, rows = self._size
            self._send({"cols": cols, "rows": rows, "type": "resize"})

    def _rebase(self, base: int) -> None:
        self._synced = True
        self._stdin_acked = base
        self._stdin_end += base
        self._unacknowledged = [
            (offset + base, data) for offset, data in self._unacknowledged
        ]
        self._signals = [
            (offset + base, ended, message) for offset, ended, message in self._signals
        ]
        if self._ready:
            self._resend()
            self._depart()

    def _acknowledge_stdin(self, offset: int) -> None:
        if not self._synced:
            self._rebase(offset)
            return
        acked = self._stdin_acked
        self._stdin_acked = min(self._stdin_end, max(acked, offset))
        self._unacknowledged = [
            (start, data)
            for start, data in self._unacknowledged
            if start + len(data) > self._stdin_acked
        ]
        if self._room():
            self._wake()
        if self._stdin_acked > acked:
            self._depart()

    def _output(self, message: bytes) -> None:
        if len(message) < HEADER.size:
            return
        stream, offset = HEADER.unpack_from(message)
        name = OUTPUT_NAMES.get(stream)
        if name is None:
            return
        sink = self._sinks[stream]
        with self._lock:
            unread = sink is None and not (self._untaken or self._unacknowledged)
            leaving = self._parting or (self._closing and unread)
            if self._done.done() or leaving or not self._synced:
                return
            known = self._received.get(stream, offset)
            if offset > known:
                return
            fresh = message[HEADER.size + known - offset :]
            received = known + len(fresh)
            if fresh:
                self._received[stream] = received
        if fresh and sink is not None:
            with _Settles(self):
                sink(fresh)
        with self._lock:
            if not self._done.done():
                self._queue_output_ack(name, received)


_running: set[_Attachment] = set()
_main_ended = threading.Event()


def _close_running() -> None:
    _main_ended.set()
    for attachment in _running.copy():
        if not attachment._over():
            attachment._closed = MAIN_ENDED
            with _Reports():
                attachment.close()
            attachment._reader.join(CLOSE_TIMEOUT_SECONDS)


try:
    import concurrent.futures.thread

    threading._register_atexit(_close_running)  # ty: ignore[missing-attribute]
except RuntimeError:
    _main_ended.set()


class _Attachment(ProcessAttachment):
    _socket: WebSocketSession | None

    def __init__(
        self,
        *,
        connect: Connect,
        check: Check,
        leaving: Sequence[_Attachment],
        unreported: set[_Attachment],
        stdout: Sink | None,
        stderr: Sink | None,
    ) -> None:
        import httpcore2

        super().__init__(
            leaving=leaving, unreported=unreported, stdout=stdout, stderr=stderr
        )
        self._connect = connect
        self._check = check
        self._unsent = (*GONE, OSError, httpcore2.WriteTimeout)
        self._writing = threading.Lock()
        self._sending = threading.Lock()
        self._outbox: deque[bytes | dict[str, object] | None] = deque()
        self._outbound = threading.Event()
        self._reader = threading.Thread(
            target=self._run, name="sandcovery-attach", daemon=True
        )
        threading.Thread(
            target=self._drain, name="sandcovery-attach-send", daemon=True
        ).start()
        _running.add(self)
        self._reader.start()

    def write(self, data: bytes | str) -> Awaitable[None]:
        if self._closing or self._ended:
            return _Done()
        payload = _payload(data)
        if not payload:
            return _Done()
        with self._lock:
            if self._closing or self._ended:
                raise AttachError(OVERTAKEN)
            if self._late():
                return _Done()
            self._writes += 1
            self._untaken += 1
        untaken = 1
        try:
            with self._writing:
                for start in range(0, len(payload), CHUNK_BYTES):
                    with self._lock:
                        self._lock.wait_for(self._room)
                        if not self._stdin(payload[start : start + CHUNK_BYTES]):
                            self._lost = True
                            break
                        if start + CHUNK_BYTES >= len(payload):
                            self._untaken -= untaken
                            untaken = 0
        finally:
            with self._lock:
                self._writes -= 1
                self._untaken -= untaken
                self._depart()
        return _Done()

    def end_stdin(self) -> Awaitable[None]:
        self._end()
        return _Done()

    def close(self) -> Awaitable[None]:
        if threading.current_thread() is self._reader:
            threading.Thread(
                target=self._detach, name="sandcovery-attach-close"
            ).start()
            return _Done()
        self._detach()
        if (failure := self._claim()) is not None:
            raise failure
        return _Done()

    def _detach(self) -> None:
        try:
            with self._lock:
                self._closing = True
                self._depart()
                while not self._done.done() and (left := self._patience()) > 0:
                    self._lock.wait(left)
        finally:
            self._leave()

    def _over(self) -> bool:
        return not self._reader.is_alive()

    def _finish(self) -> None:
        self._send(None)

    def _send(self, message: bytes | dict[str, object] | None) -> None:
        if self._socket is not None:
            self._outbox.append(message)
            self._outbound.set()

    def _drain(self) -> None:
        while True:
            self._outbound.wait()
            while True:
                with self._lock:
                    if self._done.done():
                        return
                    if not self._outbox or self._socket is None:
                        self._outbound.clear()
                        break
                    session = self._socket
                    message = self._outbox.popleft()
                    if message is None and not self._unconfirmed:
                        self._leave()
                        return
                    self._passing = message
                if message is None:
                    try:
                        with self._sending:
                            session.send(CloseConnection(CloseReason.NORMAL_CLOSURE))
                    except self._unsent:
                        self._leave()
                    continue
                with self._sending, _Passes(self, session, message, self._unsent):
                    if isinstance(message, bytes):
                        session.send_bytes(message)
                    else:
                        session.send_json(message)

    def _stop(self) -> None:
        with self._lock:
            session, self._socket = self._socket, None
            self._outbox.clear()
        self._outbound.set()
        if session is None:
            return
        raw = session.stream.get_extra_info("socket")
        _limit_silence(raw, CLOSE_TIMEOUT_SECONDS)
        if self._sending.acquire(blocking=False):
            try:
                with contextlib.suppress(*self._unsent):
                    session.send(CloseConnection(CloseReason.NORMAL_CLOSURE))
            finally:
                self._sending.release()
        if raw is None:
            session.stream.close()
            return
        with contextlib.suppress(OSError):
            socket_mod.socket.shutdown(raw, socket_mod.SHUT_RDWR)

    def _alive(self) -> bool:
        return self._status(self._check())

    def _run(self) -> None:
        try:
            with _Settles(self):
                if _main_ended.is_set():
                    raise AttachError(MAIN_ENDED)
                for attachment in self._leaving:
                    while (
                        not attachment._over() and (left := attachment._patience()) > 0
                    ):
                        attachment._reader.join(left)
                with self._lock:
                    self._follow()
                    self._wake()
                while (delay := self._retry(self._serve())) is not None:
                    with self._lock:
                        if self._lock.wait_for(self._done.done, delay):
                            return
                    if not self._alive():
                        return
        finally:
            _running.discard(self)

    def _serve(self) -> int | None:
        connecting = self._connect()
        if connecting is None:
            return None
        self._trying()
        try:
            with connecting as socket:
                return self._read(socket)
        except WebSocketUpgradeError as error:
            if 300 <= error.response.status_code < 400:
                raise
            self._refused(error.response.request)
            return None
        except httpx2.PoolTimeout:
            self._tried_at = None
            return None
        except httpx2.TransportError as error:
            if not self._opened:
                self._refused(error.request)
            return None

    def _read(self, socket: WebSocketSession) -> int | None:
        _limit_silence(socket.stream.get_extra_info("socket"), SILENCE_TIMEOUT_SECONDS)
        try:
            if not self._attached(socket):
                return None
            while not self._done.done():
                try:
                    event = socket.receive(self._timeout())
                except TimeoutError:
                    if (
                        socket.connection.state is ConnectionState.LOCAL_CLOSING
                        and not self._parting
                    ):
                        return None
                    if self._due():
                        self._watch(self._alive())
                    continue
                if isinstance(event, Message):
                    self._message(event.data)
        except WebSocketDisconnect as closed:
            self._answered(socket, closed.code)
            return closed.code
        except WebSocketNetworkError:
            return None
        finally:
            self._detached(socket)
            _hang_up(socket, self._sending)
        return None


class _AsyncAttachment(ProcessAttachment):
    _socket: AsyncWebSocketSession | None

    def __init__(
        self,
        *,
        connect: AsyncConnect,
        check: AsyncCheck,
        leaving: Sequence[_AsyncAttachment],
        unreported: set[_AsyncAttachment],
        stdout: Sink | None,
        stderr: Sink | None,
    ) -> None:
        super().__init__(
            leaving=leaving, unreported=unreported, stdout=stdout, stderr=stderr
        )
        self._connect = connect
        self._check = check
        self._writing = asyncio.Lock()
        self._sending = asyncio.Lock()
        self._flushes = 0
        self._acked = asyncio.Event()
        self._outbox: deque[bytes | dict[str, object]] = deque()
        self._steps: set[asyncio.Task[None]] = set()
        self._closer: asyncio.Task[None] | None = None
        self._ending: Awaitable[None] | None = None
        self._task = asyncio.create_task(self._run())

    def write(self, data: bytes | str) -> Awaitable[None]:
        payload = _payload(data)
        if not payload or self._ending is not None:
            return _Done()
        if not self._closing:
            self._untaken += 1
        return self._queue(self._write, payload)

    def end_stdin(self) -> Awaitable[None]:
        if self._ending is None:
            self._ending = self._queue(self._end_stdin)
        elif self._over():
            return _Done()
        return self._ending

    def close(self) -> Awaitable[None]:
        self._outlive()
        if self._done.done():
            self._closing = True
            return _Closing(self)
        if self._closer is None:
            with self._lock:
                self._closing = True
                self._depart()
            self._closer = self._step(self._close())
        return _Closing(self, self._closer)

    async def _close_quietly(self) -> None:
        self.close()
        if (
            self._closer is not None
            and self._closer.get_loop() is asyncio.get_running_loop()
        ):
            await asyncio.wait([self._closer])

    async def _close(self) -> None:
        try:
            while not self._done.done() and (left := self._patience()) > 0:
                leaving = [
                    attachment._task
                    for attachment in self._leaving
                    if not attachment._task.done()
                ]
                await asyncio.wait(
                    [self._task, *leaving],
                    timeout=left,
                    return_when=asyncio.FIRST_COMPLETED,
                )
        finally:
            self._leave()

    def wait(self, timeout: float | None = None) -> ProcessExit:
        self._outlive()
        if (
            timeout is None
            and not self._done.done()
            and asyncio._get_running_loop() is self._task.get_loop()
        ):
            raise RuntimeError(WAIT_BLOCKS)
        return super().wait(timeout)

    def __await__(self) -> Generator[Any, None, ProcessExit]:
        self._outlive()
        return super().__await__()

    def _outlive(self) -> None:
        if self._task.get_loop().is_closed():
            self._settle(self._exited or AttachError(LOOP_ENDED))

    def _over(self) -> bool:
        loop = self._task.get_loop()
        return (
            self._task.done()
            or loop.is_closed()
            or (self._done.done() and loop is not asyncio._get_running_loop())
        )

    def _finish(self) -> None:
        self._later(self._flush_and_settle())

    async def _flush_and_settle(self) -> None:
        await asyncio.sleep(0)
        await self._flush()
        while self._outbox and self._socket is not None:
            await self._flush()
        if self._exited is not None:
            return
        session = self._socket
        if session is None or not self._unconfirmed:
            self._leave()
            return
        try:
            async with self._sending:
                await session.send(CloseConnection(CloseReason.NORMAL_CLOSURE))
        except (*GONE, OSError):
            self._leave()

    def _queue(
        self, step: Callable[..., Coroutine[Any, Any, None]], *arguments: bytes
    ) -> Awaitable[None]:
        if self._closing:
            return _Done()
        self._late()
        self._writes += 1
        return self._later(self._counted(step(*arguments)))

    async def _counted(self, step: Coroutine[Any, Any, None]) -> None:
        try:
            await step
        finally:
            self._writes -= 1
            with self._lock:
                self._depart()

    def _later(self, step: Coroutine[Any, Any, None]) -> _Pending:
        return _Pending(self._step(step))

    def _step(self, step: Coroutine[Any, Any, None]) -> asyncio.Task[None]:
        task = asyncio.create_task(step)
        self._steps.add(task)
        task.add_done_callback(self._steps.discard)
        return task

    async def _write(self, payload: bytes) -> None:
        async with self._writing:
            for start in range(0, len(payload), CHUNK_BYTES):
                while not self._room():
                    self._acked.clear()
                    await self._acked.wait()
                with self._lock:
                    taken = self._stdin(payload[start : start + CHUNK_BYTES])
                    if not taken or start + CHUNK_BYTES >= len(payload):
                        self._untaken -= 1
                await self._flush()
                if not taken:
                    return

    async def _end_stdin(self) -> None:
        async with self._writing:
            self._end()
            await self._flush()

    def _send(self, message: bytes | dict[str, object]) -> None:
        if self._socket is not None:
            self._outbox.append(message)

    def _sent(self) -> None:
        if self._outbox and self._socket is not None and self._flushes == 0:
            self._later(self._flush())

    async def _flush(self) -> None:
        self._flushes += 1
        try:
            await self._flush_queued()
        finally:
            self._flushes -= 1
        self._sent()

    async def _flush_queued(self) -> None:
        async with self._sending:
            for _ in range(len(self._outbox)):
                with self._lock:
                    if not self._outbox or self._socket is None:
                        return
                    session = self._socket
                    message = self._outbox.popleft()
                    self._passing = message
                with _Passes(self, session, message, (*GONE, OSError)):
                    if isinstance(message, bytes):
                        await session.send_bytes(message)
                    else:
                        await session.send_json(message)

    def _wake(self) -> None:
        if not self._task.get_loop().is_closed():
            self._acked.set()

    def _exit(self, exit: ProcessExit) -> None:
        self._exited = exit
        self._close_by = time.monotonic() + SILENCE_TIMEOUT_SECONDS

    async def _acknowledge_output(self) -> None:
        with self._lock:
            self._outbox = self._output_acks()
            passing = self._passing
            owed = isinstance(passing, dict) and passing["type"] == "ack"
        if self._outbox or owed:
            await self._flush()

    def _stop(self) -> None:
        with self._lock:
            session, self._socket = self._socket, None
            self._outbox.clear()
        if session is not None and self._sending.locked():
            raw = session.stream.get_extra_info("socket")
            if raw is not None:
                with contextlib.suppress(OSError):
                    raw.shutdown(socket_mod.SHUT_RDWR)
        if not self._task.get_loop().is_closed():
            self._task.cancel()

    async def _alive(self) -> bool:
        return self._status(await self._check())

    async def _run(self) -> None:
        try:
            with _Settles(self):
                if self._leaving:
                    await asyncio.wait(
                        [attachment._task for attachment in self._leaving]
                    )
                while (delay := self._retry(await self._serve())) is not None:
                    await asyncio.sleep(delay)
                    if not await self._alive():
                        return
        finally:
            self._settle(self._exited or AttachError(LOOP_ENDED))

    async def _serve(self) -> int | None:
        connecting = await self._connect()
        if connecting is None:
            return None
        self._trying()
        try:
            async with connecting as socket:
                return await self._read(socket)
        except WebSocketUpgradeError as error:
            if 300 <= error.response.status_code < 400:
                raise
            self._refused(error.response.request)
            return None
        except httpx2.PoolTimeout:
            self._tried_at = None
            return None
        except httpx2.TransportError as error:
            if not self._opened:
                self._refused(error.request)
            return None
        except ExceptionGroup as errors:
            if errors.split(GONE)[1] is not None:
                raise
            return None

    async def _read(self, socket: AsyncWebSocketSession) -> int | None:
        if not self._attached(socket):
            return None
        try:
            while not self._done.done():
                try:
                    event = await socket.receive(self._timeout())
                except TimeoutError:
                    if (
                        socket.connection.state is ConnectionState.LOCAL_CLOSING
                        and not self._parting
                    ):
                        return None
                    if self._due():
                        with _Settles(self):
                            self._watch(await self._alive())
                    continue
                if isinstance(event, Message):
                    self._message(event.data)
                    self._sent()
                if self._exited is not None:
                    await self._acknowledge_output()
                    self._settle(self._exited)
        except WebSocketDisconnect as closed:
            self._answered(socket, closed.code)
            return closed.code
        except WebSocketNetworkError:
            return None
        finally:
            self._detached(socket)
        return None
