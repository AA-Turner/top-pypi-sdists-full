import asyncio
import logging
import math
import random
import time
import uuid
from collections import deque
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from contextlib import asynccontextmanager, contextmanager
from typing import TYPE_CHECKING, ClassVar

import anyio
from blokhus_common import tunnel_mux as mux
from blokhus_common.input_ledger import InputLedger
from websockets.asyncio.client import ClientConnection
from websockets.exceptions import ConnectionClosed
from websockets.frames import CloseCode

from . import _transport, errors, models
from ._version import __version__

if TYPE_CHECKING:
    from anyio.abc import TaskGroup

logger = logging.getLogger(__name__)

_MIN_BACKOFF_S = 0.1
_MAX_BACKOFF_S = 5.0
_WARNING_INTERVAL_S = 5.0

type _Key = tuple[asyncio.AbstractEventLoop, str, str, str | None]


class Throttle:
    def __init__(self, interval_s: float = _WARNING_INTERVAL_S) -> None:
        self._interval_s = interval_s
        self._next_s = 0.0

    def allow(self) -> bool:
        now = time.monotonic()
        if now < self._next_s:
            return False
        self._next_s = now + self._interval_s
        return True


class Stream:
    def __init__(self, owner: "Mux", request: mux.ConnectRequest) -> None:
        self.owner = owner
        self.request = request
        self.connection: _Connection | None = None
        self.stream_id = 0
        self.session_id: str | None = None
        self.resumable = False
        self.ledger = InputLedger()
        self.send_window = mux.CreditWindow(mux.INITIAL_STREAM_WINDOW)
        self.send_limit = mux.INITIAL_STREAM_WINDOW
        self.receive_window: mux.StreamReceiveWindow | None = None
        self.received = 0
        self.delivered = 0
        self.outbound: deque[bytes] = deque()
        self.outbound_bytes = 0
        self.held = 0
        self.fin_pending = False
        self.fin_sent = False
        self.fin_written = False
        self.fin_received = False
        self.final_acked = False
        self.queued = False
        self.grace: asyncio.TimerHandle | None = None
        self.inbound_writer, self.inbound = anyio.create_memory_object_stream[
            tuple[mux.StreamReceiveWindow | None, memoryview]
        ](math.inf)
        self.opened = anyio.Event()
        self.room = anyio.Event()
        self.settled = anyio.Event()
        self.scope = anyio.CancelScope()
        self.error: Exception | None = None
        self.denied: mux.OpenError | None = None
        self.resuming = False

    @property
    def closed(self) -> bool:
        if self.error is not None:
            return True
        if not (self.fin_sent and self.fin_received):
            return False
        # A resumable stream keeps its FIN and unacked input until the node has
        # them, so a mux that drops first resends them instead of losing them.
        return not self.resumable or (
            self.fin_written and not self.ledger.unacked_bytes
        )

    @property
    def attached(self) -> bool:
        return self.connection is not None and self.opened.is_set()

    def bind(self, connection: "_Connection", stream_id: int) -> None:
        self.connection = connection
        self.stream_id = stream_id
        self.queued = False
        self.final_acked = False
        self.opened = anyio.Event()
        self.denied = None
        self.send_window = mux.CreditWindow(mux.INITIAL_STREAM_WINDOW)
        self.receive_window = mux.StreamReceiveWindow(
            connection.budget,
            max_window=self.owner.config.tunnel_max_stream_window_bytes,
        )
        connection.streams[stream_id] = self

    def attach(self, opened: mux.ConnectOk | None) -> None:
        if opened is not None:
            if self.resuming and not opened.input_acks:
                # The reattach reached a fresh connection: none of the old input
                # may be replayed into it.
                message = "the node no longer holds the tunnel session"
                if self.connection is not None:
                    self.connection.control(
                        mux.reset(self.stream_id, mux.ResetCode.CANCEL, message)
                    )
                self.fail(anyio.BrokenResourceError(message))
                return
            self.session_id = opened.session_id
            self.resumable = self.owner.config.tunnel_resume and opened.input_acks
            self.ledger.attach(self.resumable, opened.session_input_offset)
            if self.resumable and (missing := self.ledger.missing_input()):
                message = f"the node lost {missing} bytes of input"
                if self.connection is not None:
                    self.connection.control(
                        mux.reset(self.stream_id, mux.ResetCode.CANCEL, message)
                    )
                self.fail(anyio.BrokenResourceError(message))
                return
        self._set_outbound(deque(self.ledger.prepare_resend(mux.MAX_DATA_BYTES)))
        self.fin_pending = self.fin_sent
        self.fin_written = False
        self.opened.set()
        self._wake()

    def refused(self, denied: mux.OpenError) -> None:
        self.denied = denied
        if self.resuming:
            self.detach()
        else:
            self.fail(errors.api_error(denied.status, denied.message))

    def detach(self) -> None:
        self._cancel_grace()
        connection, self.connection = self.connection, None
        if connection is not None:
            connection.forget(self)
        if self.receive_window is not None:
            self.receive_window.close()
        self._set_outbound(deque())
        self.fin_pending = False
        self.opened.set()
        self._wake()

    async def wait_room(self) -> int:
        while self.error is None:
            if self.held and not self.owner.has_room(mux.MAX_DATA_BYTES):
                # Bytes the mux holds for every stream are capped; a stream that
                # holds none may still take one frame, so no stream starves.
                await self.owner.room.wait()
                continue
            if not self.resumable and self.attached:
                available = self.send_window.available - self.outbound_bytes
                if available > 0:
                    return min(available, mux.MAX_DATA_BYTES)
            elif self.resumable and self.ledger.has_room(
                mux.MAX_DATA_BYTES,
                int(self.send_limit * self.owner.config.tunnel_resend_window_factor),
            ):
                return mux.MAX_DATA_BYTES
            await self.room.wait()
            self.room = anyio.Event()
        raise anyio.BrokenResourceError from self.error

    def _set_outbound(self, outbound: deque[bytes]) -> None:
        self.outbound = outbound
        self.outbound_bytes = sum(map(len, outbound))
        self._account()

    def _account(self) -> None:
        """Track the input this stream holds against the mux's cap."""
        if self.error is not None:
            held = 0
        elif self.resumable:
            held = self.ledger.unacked_bytes
        else:
            held = self.outbound_bytes
        self.owner.hold(held - self.held)
        self.held = held

    def _wake(self) -> None:
        self.room.set()
        if self.connection is not None and (self.outbound or self.fin_pending):
            self.connection.schedule(self)

    def grant(self, increment: int) -> None:
        self.send_window.grant(increment)
        self.send_limit = max(self.send_limit, self.send_window.available)
        self._wake()

    def acknowledged(self, offset: int) -> None:
        unacked = self.ledger.unacked_bytes
        self.ledger.acknowledge(offset)
        if self.ledger.unacked_bytes < unacked:
            # Ack progress restarts the settle grace.
            self._cancel_grace()
        self._account()
        self._wake()
        self._forget_if_closed()

    def send(self, data: bytes) -> None:
        if self.error is not None:
            raise anyio.BrokenResourceError from self.error
        self.ledger.sent(data)
        if self.attached:
            self.outbound.append(data)
            self.outbound_bytes += len(data)
            self._wake()
        self._account()

    def send_fin(self) -> None:
        if self.error is None:
            self.fin_sent = True
            self.fin_pending = self.attached
            self._wake()
            self._forget_if_closed()

    def receive(self, frame: mux.Frame) -> None:
        offset, data = self.received, memoryview(frame.payload)
        if frame.flags & mux.OUTPUT_OFFSET_FLAG:
            offset, data = mux.split_output(frame)
        assert self.receive_window is not None, "DATA on an unbound stream"
        if self.fin_received or offset > self.received:
            self.reset(
                mux.ResetCode.PROTOCOL, f"DATA at {offset}, expected {self.received}"
            )
            return
        try:
            self.receive_window.on_data(len(data))
        except mux.MuxProtocolError as error:
            self.reset(mux.ResetCode.PROTOCOL, str(error))
            return
        if duplicate := self.received - offset:
            self.consumed(self.receive_window, min(duplicate, len(data)), output=False)
            data = data[duplicate:]
        if data:
            self.received += len(data)
            self.inbound_writer.send_nowait((self.receive_window, data))

    def consumed(
        self, window: mux.StreamReceiveWindow | None, size: int, output: bool = True
    ) -> None:
        if self.error is not None:
            return
        if output:
            self.delivered += size
        connection = self.connection
        if connection is None or window is not self.receive_window:
            return
        assert window is not None, "Delivered bytes from an unbound stream"
        increment = 0 if self.closed else window.on_delivered(size)
        if not self.resumable:
            if increment:
                connection.control(mux.window_update(self.stream_id, increment))
            return
        self._ack_output(increment)

    def _ack_output(self, increment: int) -> None:
        """Ack output when credit returns, and once all of it is delivered after the
        peer's FIN: the node keeps the session for a reattach until that final ack."""
        final = (
            self.fin_received
            and self.delivered == self.received
            and not self.final_acked
        )
        connection, window = self.connection, self.receive_window
        if not (increment or final) or connection is None or window is None:
            return
        self.final_acked = self.final_acked or final
        # The ack's window is the credit the node may use past `delivered`, so the
        # node never sends more than the client accepts.
        connection.control(
            mux.output_ack(
                self.stream_id,
                self.delivered,
                self.received + window.available - self.delivered,
                increment,
            )
        )

    def receive_fin(self) -> None:
        self.fin_received = True
        self.inbound_writer.close()
        if self.resumable and self.error is None:
            self._ack_output(0)
        self._forget_if_closed()

    def _forget_if_closed(self) -> None:
        if self.closed:
            self._cancel_grace()
            self.settled.set()
            if self.connection is not None:
                self.connection.forget(self)
        elif self.fin_written and self.fin_received and self.grace is None:
            # A server that never acks the tail must not strand the stream: settle
            # once the connection stays attached for the grace period.
            self.grace = asyncio.get_running_loop().call_later(
                self.owner.config.tunnel_settle_grace_s, self._grace_expired
            )

    def _grace_expired(self) -> None:
        self.grace = None
        if self.attached and self.error is None:
            logger.debug(
                "Blokhus tunnel stream %s settled with %d input bytes unacked",
                self.stream_id,
                self.ledger.unacked_bytes,
            )
            self.ledger.clear()
            self._account()
            self._forget_if_closed()

    def _cancel_grace(self) -> None:
        if self.grace is not None:
            self.grace.cancel()
            self.grace = None

    def fail(self, error: Exception) -> None:
        if self.error is not None:
            return
        self._cancel_grace()
        self.error = error
        if self.receive_window is not None:
            self.receive_window.close()
        self.inbound_writer.close()
        self.inbound.close()
        self._set_outbound(deque())
        self.fin_pending = False
        self.opened.set()
        self.room.set()
        self.settled.set()
        self.scope.cancel()
        self.owner.forget(self)
        if self.connection is not None:
            self.connection.forget(self)

    def reset(self, code: mux.ResetCode, message: str) -> None:
        if self.closed:
            return
        if self.connection is not None:
            self.connection.control(mux.reset(self.stream_id, code, message))
        self.fail(anyio.BrokenResourceError(f"{code}: {message}"))

    def end(self) -> None:
        self.reset(mux.ResetCode.CANCEL, "tunnel closed")
        if self.error is None:
            if self.receive_window is not None:
                self.receive_window.close()
            self.inbound.close()

    def next_frame(self) -> mux.Frame | None:
        if self.outbound:
            if not (available := self.send_window.available):
                return None
            chunk = self.outbound.popleft()
            if len(chunk) > available:
                chunk, rest = chunk[:available], chunk[available:]
                self.outbound.appendleft(rest)
            self.send_window.consume(len(chunk))
            self.outbound_bytes -= len(chunk)
            if not self.resumable:
                self._account()
            self.room.set()
            return mux.data(self.stream_id, chunk)
        if self.fin_pending:
            self.fin_pending = False
            self.fin_written = True
            self._forget_if_closed()
            return mux.fin(self.stream_id)
        return None


class Listener:
    def __init__(self, sandbox_id: str, sidecar: str) -> None:
        self.sandbox_id = sandbox_id
        self.sidecar = sidecar
        self.port = 0
        self.address: str | None = None
        self.error: errors.SandboxSDKError | None = None
        self.closed = False
        self.ready = anyio.Event()
        self.binding: tuple[_Connection, int] | None = None
        self.accepted_writer, self.accepted = anyio.create_memory_object_stream[Stream](
            math.inf
        )

    @property
    def live(self) -> bool:
        return self.error is None and not self.closed

    def bind(self, connection: "_Connection") -> None:
        if not self.live or (self.binding and self.binding[0] is connection):
            return
        self.unbind("relisten")
        stream_id = connection.listen(self)
        self.binding = (connection, stream_id)

    def unbind(self, reason: str) -> None:
        if self.binding is not None:
            connection, stream_id = self.binding
            self.binding = None
            connection.unlisten(stream_id, reason)

    def listening(self, address: str) -> None:
        if self.address is not None and address != self.address:
            self.fail(_lost(f"listener moved from {self.address} to {address}"))
            return
        self.address = address
        self.port = int(address.rpartition(":")[2])
        self.ready.set()

    def close(self) -> None:
        self.closed = True
        self.accepted_writer.close()
        self.accepted.close()
        self.unbind("exposure closed")

    def fail(self, error: errors.SandboxSDKError) -> None:
        if not self.live:
            return
        self.error = error
        self.ready.set()
        self.accepted_writer.close()
        if self.address is not None:
            logger.warning(
                "Blokhus listener %s for %s stopped serving: %s",
                self.address,
                self.sandbox_id,
                error,
            )


class _Connection:
    def __init__(self, websocket: ClientConnection, owner: "Mux") -> None:
        self.websocket = websocket
        self.owner = owner
        self.ids = mux.StreamIds(client=True)
        self.streams: dict[int, Stream] = {}
        self.listeners: dict[int, Listener] = {}
        self.retired: dict[int, Listener] = {}
        self.budget = mux.WindowGrowthBudget(
            owner.config.tunnel_mux_window_budget_bytes
        )
        response = websocket.response
        assert response is not None, "Opened mux WebSocket has no handshake response"
        max_streams = response.headers.get(mux.MAX_STREAMS_HEADER)
        self.max_streams = mux.MAX_STREAMS if max_streams is None else int(max_streams)
        self.version = mux.version_of(websocket.subprotocol or mux.SUBPROTOCOL)
        self.goaway: mux.GoAway | None = None
        self.unusable = anyio.Event()
        self.closed = False
        self.lost_streams = 0
        self._control: deque[mux.Frame] = deque()
        self._ready: deque[Stream] = deque()
        self._wakeup = anyio.Event()

    def control(self, frame: mux.Frame) -> None:
        self._control.append(frame)
        self._wakeup.set()

    def schedule(self, stream: Stream) -> None:
        if not stream.queued:
            stream.queued = True
            self._ready.append(stream)
        self._wakeup.set()

    def open(self, stream: Stream, request: mux.ConnectRequest) -> None:
        if self.closed:
            stream.detach()
            return
        stream.bind(self, self.ids.next())
        self.control(mux.connect(stream.stream_id, request))

    def listen(self, listener: Listener) -> int:
        stream_id = self.ids.next()
        self.listeners[stream_id] = listener
        request = mux.ListenRequest(
            sandbox_id=listener.sandbox_id,
            sidecar=listener.sidecar or None,
            port=listener.port,
        )
        self.control(mux.listen(stream_id, request))
        return stream_id

    def unlisten(self, stream_id: int, reason: str) -> None:
        listener = self.listeners.pop(stream_id, None)
        if listener is not None and not self.closed:
            self.retired[stream_id] = listener
            self.control(mux.reset(stream_id, mux.ResetCode.CANCEL, reason))
            self._released()

    def forget(self, stream: Stream) -> None:
        if self.streams.get(stream.stream_id) is stream:
            del self.streams[stream.stream_id]
            self._released()

    def _released(self) -> None:
        self.owner.close_when_idle()

    def _next_frame(self) -> mux.Frame | None:
        if self._control:
            return self._control.popleft()
        for _ in range(len(self._ready)):
            stream = self._ready.popleft()
            if stream.connection is not self:
                # The stream moved to another mux; its frames belong there.
                continue
            frame = stream.next_frame()
            if stream.outbound or stream.fin_pending:
                self._ready.append(stream)
            else:
                stream.queued = False
            if frame is not None:
                return frame
        return None

    async def _write(self) -> None:
        while True:
            frame = self._next_frame()
            if frame is None:
                await self._wakeup.wait()
                self._wakeup = anyio.Event()
                continue
            with anyio.move_on_after(self.owner.timeout_s) as sending:
                await self.websocket.send(mux.encode(frame))
            if sending.cancelled_caught:
                return

    async def _read(self) -> None:
        async for message in self.websocket:
            if isinstance(message, str):  # noqa: APS007
                await self.websocket.close(CloseCode.UNSUPPORTED_DATA, "text frame")
                return
            try:
                self._dispatch(mux.decode(message, self.version))
            except mux.MuxProtocolError as error:
                stream = self.streams.get(error.stream_id)
                if stream is None:
                    await self.websocket.close(CloseCode.PROTOCOL_ERROR, str(error))
                    return
                stream.reset(mux.ResetCode.PROTOCOL, str(error))

    def _dispatch(self, frame: mux.Frame) -> None:
        match frame.type:
            case mux.FrameType.LISTEN_OK:
                listener = self.listeners.get(frame.stream_id)
                if listener is not None:
                    listener.listening(mux.parse_control(frame, mux.ListenOk).address)
            case mux.FrameType.ACCEPTED:
                self._accepted(frame)
            case mux.FrameType.OPEN_ERR | mux.FrameType.RST:
                self._closed(frame)
            case mux.FrameType.GOAWAY:
                self.goaway = mux.parse_control(frame, mux.GoAway)
                self.unusable.set()
            case mux.FrameType.LISTEN | mux.FrameType.CONNECT:
                raise mux.MuxProtocolError(f"server sent {frame.type.name}")
            case (
                mux.FrameType.CONNECT_OK
                | mux.FrameType.DATA
                | mux.FrameType.FIN
                | mux.FrameType.WINDOW_UPDATE
                | mux.FrameType.ACK
            ):
                self._stream_frame(frame)

    def _accepted(self, frame: mux.Frame) -> None:
        accepted = mux.parse_control(frame, mux.Accepted)
        listener = self.listeners.get(accepted.listener) or self.retired.get(
            accepted.listener
        )
        if listener is None or not listener.live:
            self.control(
                mux.reset(frame.stream_id, mux.ResetCode.CANCEL, "listener closed")
            )
            return
        stream = Stream(
            self.owner,
            mux.ConnectRequest(
                sandbox_id=listener.sandbox_id,
                sidecar=listener.sidecar or None,
                port=listener.port,
            ),
        )
        stream.bind(self, frame.stream_id)
        stream.attach(_accepted_open(accepted))
        listener.accepted_writer.send_nowait(stream)

    def _closed(self, frame: mux.Frame) -> None:
        stream = self.streams.get(frame.stream_id)
        listener = self.listeners.pop(frame.stream_id, None)
        if listener is not None:
            listener.binding = None
            self._released()
        if frame.type is mux.FrameType.OPEN_ERR:
            denied = mux.parse_control(frame, mux.OpenError)
            if stream is not None:
                stream.refused(denied)
            elif listener is not None:
                self.owner.listen_denied(
                    listener, errors.api_error(denied.status, denied.message)
                )
            return
        reset = mux.parse_control(frame, mux.Reset)
        if stream is not None:
            self.owner.stream_reset(stream, reset)
        elif listener is not None:
            self.owner.listener_reset(listener, reset)

    def _stream_frame(self, frame: mux.Frame) -> None:
        stream = self.streams.get(frame.stream_id)
        if stream is None:
            return
        match frame.type:
            case mux.FrameType.DATA:
                stream.receive(frame)
            case mux.FrameType.CONNECT_OK:
                stream.attach(
                    mux.parse_control(frame, mux.ConnectOk)
                    if self.version == 2
                    else None
                )
            case mux.FrameType.FIN:
                stream.receive_fin()
            case mux.FrameType.WINDOW_UPDATE:
                stream.grant(mux.window_increment(frame))
            case mux.FrameType.ACK:
                offset, credit = mux.parse_input_ack(frame)
                stream.acknowledged(offset)
                if credit:
                    stream.grant(credit)

    async def run(self) -> None:
        async def until_done(task: Callable[[], Awaitable[None]]) -> None:
            try:
                await task()
            except ConnectionClosed:
                pass
            finally:
                tasks.cancel_scope.cancel()

        try:
            async with anyio.create_task_group() as tasks:
                tasks.start_soon(until_done, self._read)
                tasks.start_soon(until_done, self._write)
        except Exception:
            logger.exception("Blokhus tunnel mux %s failed", self.owner.url)
        finally:
            self.closed = True
            self.lost_streams = len(self.streams)
            self.unusable.set()
            lost = anyio.BrokenResourceError("Blokhus tunnel mux connection lost")
            for stream in list(self.streams.values()):
                if stream.resumable or stream.resuming:
                    self.owner.reattach(stream)
                else:
                    stream.fail(lost)
            for listener in self.listeners.values():
                listener.binding = None
            self.listeners.clear()
            self.retired.clear()
            self._released()
            with anyio.move_on_after(5, shield=True) as scope:
                await self.websocket.close()
            if scope.cancel_called:
                self.websocket.transport.abort()


class Mux:
    _muxes: ClassVar[dict[_Key, list["Mux"]]] = {}

    def __init__(self, key: _Key, config: models.ClientConfig) -> None:
        self.key = key
        self.config = config
        self.timeout_s = config.request_timeout_s
        self.sandboxes: dict[str, int] = {}
        self.listeners: set[Listener] = set()
        self.connection: _Connection | None = None
        self.draining: list[_Connection] = []
        self.detached: set[Stream] = set()
        self.held = 0
        self.room = anyio.Event()
        self.error: Exception | None = None
        self.unsupported: errors.SandboxSDKError | None = None
        self.changed = anyio.Event()
        self._next_open_s = 0.0
        self._task: asyncio.Task[None] | None = None
        self._idle: asyncio.TimerHandle | None = None
        self._tasks: TaskGroup | None = None
        self._rng = random.Random()
        self._warnings = Throttle()

    @property
    def url(self) -> str:
        return self.key[1]

    @property
    def limit(self) -> int:
        max_streams = (
            mux.MAX_STREAMS if self.connection is None else self.connection.max_streams
        )
        return max(1, int(max_streams * self.config.tunnel_mux_load_fraction))

    @property
    def load(self) -> int:
        if self.connection is None:
            return 0
        listeners = len(self.connection.listeners) * self.config.tunnel_listener_slots
        return len(self.connection.streams) + listeners

    def has_room(self, size: int) -> bool:
        return self.held + size <= self.config.tunnel_mux_queued_bytes

    def hold(self, delta: int) -> None:
        self.held += delta
        if delta < 0 and self.has_room(mux.MAX_DATA_BYTES):
            self.room.set()
            self.room = anyio.Event()

    @classmethod
    def acquire(cls, target: _transport.Target) -> "Mux":
        key = (
            asyncio.get_running_loop(),
            target.endpoint.path("/v1/tunnels/mux"),
            target.config.model_dump_json(),
            target.config._mistral_env("MISTRAL_SA_TOKEN_PATH"),
        )
        muxes = cls._muxes.setdefault(key, [])
        chosen = next((m for m in muxes if target.sandbox_id in m.sandboxes), None)
        if chosen is None:
            open_muxes = [
                m
                for m in muxes
                if len(m.sandboxes) < target.config.tunnel_mux_max_sandboxes
                and m.load <= m.limit
            ]
            if open_muxes:
                chosen = min(open_muxes, key=lambda m: len(m.sandboxes))
            else:
                chosen = cls._open(key, target.config)
        chosen.sandboxes[target.sandbox_id] = (
            chosen.sandboxes.get(target.sandbox_id, 0) + 1
        )
        chosen._keep_open()
        return chosen

    @classmethod
    def _open(cls, key: _Key, config: models.ClientConfig) -> "Mux":
        opened = cls(key, config)
        cls._muxes[key].append(opened)
        opened._task = key[0].create_task(opened._supervise())
        return opened

    def _keep_open(self) -> None:
        if self._idle is not None:
            self._idle.cancel()
            self._idle = None

    def release(self, sandbox_id: str) -> None:
        self.sandboxes[sandbox_id] -= 1
        if self.sandboxes[sandbox_id] == 0:
            del self.sandboxes[sandbox_id]
        self.close_when_idle()

    def close_when_idle(self) -> None:
        if self.sandboxes or self.load or self.detached or self._idle is not None:
            return
        if self in self._muxes.get(self.key, ()):
            self._idle = asyncio.get_running_loop().call_later(
                self.config.tunnel_mux_idle_close_s, self._close
            )

    async def _spill(self) -> _Connection:
        while True:
            others = [
                m for m in self._muxes[self.key] if m is not self and m.load < m.limit
            ]
            target = (
                min(others, key=lambda m: m.load)
                if others
                else self._open(self.key, self.config)
            )
            target._keep_open()
            try:
                connection = await target.ready()
            finally:
                target.close_when_idle()
            if target.load < target.limit:
                return connection

    def _close(self) -> None:
        if self.sandboxes or self.load or self.detached:
            self._idle = None
            return
        muxes = self._muxes[self.key]
        muxes.remove(self)
        if not muxes:
            del self._muxes[self.key]
        assert self._task is not None, f"Mux {self.url} closed before it started"
        self._task.cancel()

    def _notify(self) -> None:
        self.changed.set()
        self.changed = anyio.Event()

    def _backoff_s(self, attempt: int) -> float:
        return self._rng.uniform(
            0, min(_MAX_BACKOFF_S, _MIN_BACKOFF_S * 2 ** min(attempt, 16))
        )

    async def _supervise(self) -> None:
        attempt = 0
        connected = False
        refused_since: float | None = None
        async with anyio.create_task_group() as tasks:
            self._tasks = tasks
            while self.unsupported is None:
                try:
                    websocket = await _transport.open_websocket(
                        _transport.SandboxEndpoint(self.url),
                        "",
                        min(self.timeout_s, self.config.connect_timeout_s),
                        self.config,
                        subprotocol=mux.SUBPROTOCOLS,
                        max_size=mux.MAX_FRAME_BYTES,
                    )
                except (errors.SandboxSDKError, OSError) as error:
                    self.error = error
                    refused_since = _refused_since(error, refused_since)
                    if refused_since is not None and (
                        not connected
                        or time.monotonic() - refused_since
                        >= self.config.tunnel_reconnect_refusal_s
                    ):
                        self._give_up(error)
                        break
                    self._notify()
                    delay = self._backoff_s(attempt)
                    attempt += 1
                    if self._warnings.allow():
                        logger.warning(
                            "Blokhus tunnel mux %s failed to connect, "
                            "retrying in %.2f s: %s",
                            self.url,
                            delay,
                            self.error,
                        )
                    await anyio.sleep(delay)
                    continue
                attempt = 0
                connected = True
                refused_since = None
                connection = _Connection(websocket, self)
                self.connection = connection
                self.error = None
                self._notify()
                tasks.start_soon(self._run, connection)
                tasks.start_soon(self._relisten, connection)
                if connection.version == 2:
                    self._migrate()
                await connection.unusable.wait()
                self.connection = None
                self._notify()
                if connection.goaway is not None:
                    self.draining.append(connection)
                    delay = connection.goaway.reconnect_after_ms / 1000
                    cause = f"server is draining ({connection.goaway.reason})"
                else:
                    delay = self._backoff_s(attempt)
                    attempt += 1
                    cause = "connection lost"
                if self._warnings.allow():
                    logger.warning(
                        "Blokhus tunnel mux %s %s; reconnecting in %.2f s with "
                        "%d listeners for %d sandboxes, resetting %d streams",
                        self.url,
                        cause,
                        delay,
                        len(self.listeners),
                        len(self.sandboxes),
                        connection.lost_streams,
                    )
                await anyio.sleep(delay)

    def _give_up(self, error: Exception) -> None:
        self.unsupported = _unsupported(self.url, error)
        for listener in list(self.listeners):
            listener.fail(errors.ListenerLostError(self.unsupported.detail))
        self._notify()

    async def _run(self, connection: _Connection) -> None:
        try:
            await connection.run()
        finally:
            if connection in self.draining:
                self.draining.remove(connection)

    def _migrate(self) -> None:
        for draining in self.draining:
            for stream in list(draining.streams.values()):
                if stream.resumable:
                    self.reattach(stream)

    async def _pace(self) -> None:
        now = time.monotonic()
        slot = max(now, self._next_open_s)
        self._next_open_s = slot + 1 / self.config.tunnel_reattach_per_s
        if slot > now:
            await anyio.sleep(slot - now)

    async def _relisten(self, connection: _Connection) -> None:
        for listener in list(self.listeners):
            if connection is not self.connection:
                return
            if listener in self.listeners:
                await self._pace()
                listener.bind(connection)

    def forget(self, stream: Stream) -> None:
        self.detached.discard(stream)

    def stream_reset(self, stream: Stream, reset: mux.Reset) -> None:
        error = anyio.BrokenResourceError(f"{reset.code}: {reset.message}")
        if reset.code is mux.ResetCode.DETACHED and stream.resumable:
            self.reattach(stream)
        else:
            stream.fail(error)

    def reattach(self, stream: Stream) -> None:
        stream.detach()
        if stream.error is None and stream not in self.detached:
            self.detached.add(stream)
            assert self._tasks is not None, "Mux detached a stream before it started"
            self._tasks.start_soon(self._reattach, stream)

    async def _reattach(self, stream: Stream) -> None:
        timeout_s = self.config.tunnel_resume_timeout_s
        error: Exception = TimeoutError(
            f"Blokhus tunnel stream to {stream.request.sandbox_id} port "
            f"{stream.request.port} did not reattach within {timeout_s} s"
        )
        backoff = _transport.RESET_FIRST_DELAY_S
        with anyio.move_on_after(timeout_s):
            while stream.error is None:
                try:
                    connection = await self._resumable_connection()
                except errors.SandboxSDKError as unsupported:
                    error = unsupported
                    break
                await self._pace()
                if stream.error is not None:
                    # Closed while this waited: opening it would replay its input
                    # and keep the mux busy forever.
                    return
                stream.resuming = True
                connection.open(
                    stream,
                    stream.request.model_copy(
                        update={
                            "session_id": stream.session_id,
                            "output_offset": stream.received,
                            "resume_only": True,
                        }
                    ),
                )
                await stream.opened.wait()
                stream.resuming = False
                if stream.attached:
                    if stream.resumable:
                        self.detached.discard(stream)
                        return
                    error = anyio.BrokenResourceError("resumed stream lost input acks")
                    break
                denied, stream.denied = stream.denied, None
                if denied is None:
                    continue
                error = errors.api_error(denied.status, denied.message)
                if denied.status not in errors.TRANSIENT_STATUSES:
                    break
                retry_after = None
                if denied.retry_after_s is not None:
                    retry_after = min(
                        max(denied.retry_after_s, 0.0), _transport.RETRY_AFTER_CAP_S
                    )
                await anyio.sleep(
                    _transport.jittered_delay(self._rng, backoff, retry_after)
                )
                backoff = min(backoff * 2, _transport.RETRY_AFTER_CAP_S)
        if stream.error is not None:
            return
        if self._warnings.allow():
            logger.warning(
                "Blokhus tunnel mux %s gave up on a stream to %s: %s",
                self.url,
                stream.request.sandbox_id,
                error,
            )
        if stream.connection is not None:
            stream.connection.control(
                mux.reset(stream.stream_id, mux.ResetCode.CANCEL, "reattach failed")
            )
        stream.fail(error)

    async def _resumable_connection(self) -> _Connection:
        while True:
            connection = self.connection
            if (
                connection is not None
                and connection.version == 2
                and not connection.unusable.is_set()
            ):
                return connection
            if self.unsupported is not None:
                raise errors.SandboxSDKError(self.unsupported.detail)
            await self.changed.wait()

    async def _relisten_later(self, listener: Listener) -> None:
        await anyio.sleep(self._rng.uniform(_MIN_BACKOFF_S, _MAX_BACKOFF_S))
        if listener in self.listeners and self.connection is not None:
            listener.bind(self.connection)

    def listen_denied(self, listener: Listener, error: errors.SandboxSDKError) -> None:
        if listener.address is None and (_status(error) == 404 or not error.transient):
            listener.fail(error)
            return
        if _status(error) == 404:
            listener.fail(_lost(f"listener {listener.address} is gone: {error}"))
            return
        if self._warnings.allow():
            logger.warning(
                "Blokhus listener %s for %s was refused, retrying: %s",
                listener.address or f"port {listener.port}",
                listener.sandbox_id,
                error,
            )
        assert self._tasks is not None, "Mux refused a listener before it started"
        self._tasks.start_soon(self._relisten_later, listener)

    def listener_reset(self, listener: Listener, reset: mux.Reset) -> None:
        if reset.code is mux.ResetCode.LISTENER_GONE:
            listener.fail(
                _lost(f"listener {listener.address} is gone: {reset.message}")
            )
            return
        self.listen_denied(
            listener, errors.api_error(0, f"{reset.code}: {reset.message}")
        )

    async def ready(self) -> _Connection:
        with anyio.move_on_after(self.timeout_s):
            while True:
                if self.connection is not None:
                    return self.connection
                if self.unsupported is not None:
                    raise errors.SandboxSDKError(self.unsupported.detail)
                await self.changed.wait()
        if isinstance(self.error, errors.SandboxSDKError):
            raise errors.SandboxSDKError(self.error.detail) from self.error
        raise TimeoutError(
            f"Blokhus tunnel mux {self.url} did not connect within {self.timeout_s} s"
        ) from self.error

    async def connect(self, target: _transport.Target, port: int) -> Stream:
        request = mux.ConnectRequest(
            sandbox_id=target.sandbox_id, sidecar=target.sidecar or None, port=port
        )
        deadline = time.monotonic() + self.timeout_s
        backoff = _transport.RESET_FIRST_DELAY_S
        while True:
            connection = await self.ready()
            if self.load >= self.limit:
                connection = await self._spill()
            stream = Stream(self, request)
            if self.config.tunnel_resume and connection.version == 2:
                stream.request = request.model_copy(
                    update={"session_id": str(uuid.uuid4())}
                )
            connection.open(stream, stream.request)
            try:
                with anyio.fail_after(self.timeout_s):
                    await stream.opened.wait()
            except BaseException:
                stream.reset(mux.ResetCode.CANCEL, "connect abandoned")
                raise
            if stream.error is None:
                return stream
            denied = stream.denied
            if denied is not None and denied.status not in errors.TRANSIENT_STATUSES:
                raise stream.error
            retry_after = None
            if denied is not None and denied.retry_after_s is not None:
                retry_after = min(
                    max(denied.retry_after_s, 0.0), _transport.RETRY_AFTER_CAP_S
                )
            delay = _transport.jittered_delay(self._rng, backoff, retry_after)
            if time.monotonic() + delay > deadline:
                raise stream.error
            await anyio.sleep(delay)
            backoff = min(backoff * 2, _transport.RETRY_AFTER_CAP_S)

    @asynccontextmanager
    async def listen(self, target: _transport.Target) -> AsyncIterator[Listener]:
        listener = Listener(target.sandbox_id, target.sidecar)
        self.listeners.add(listener)
        try:
            with anyio.fail_after(self.timeout_s):
                listener.bind(await self.ready())
                await listener.ready.wait()
            if listener.error is not None:
                raise listener.error
            yield listener
        finally:
            self.listeners.discard(listener)
            listener.close()


def _refused_since(error: Exception, since: float | None) -> float | None:
    if _status(error) not in {403, 404}:
        return None
    return time.monotonic() if since is None else since


def _unsupported(url: str, error: Exception) -> errors.SandboxSDKError:
    return errors.api_error(
        _status(error),
        f"The Blokhus API at {url} doesn't support {mux.SUBPROTOCOL} tunnels "
        f"({error}). blokhus-sdk {__version__} needs an API release that serves "
        "/v1/tunnels/mux; upgrade the API or pin blokhus-sdk<0.26.",
    )


def _accepted_open(accepted: mux.Accepted) -> mux.ConnectOk | None:
    if accepted.session_id is None:
        return None
    return mux.ConnectOk(
        session_id=accepted.session_id,
        input_acks=accepted.input_acks,
        session_input_offset=accepted.session_input_offset,
        output_offset=accepted.output_offset,
    )


def _lost(message: str) -> errors.ListenerLostError:
    return errors.ListenerLostError(errors.ApiError(status=404, message=message))


def _status(error: Exception) -> int:
    match error:
        case errors.SandboxSDKError(detail=errors.ApiError(status=status)):
            return status
    return 0


@contextmanager
def lease(target: _transport.Target) -> Iterator[Mux]:
    assigned = Mux.acquire(target)
    try:
        yield assigned
    finally:
        assigned.release(target.sandbox_id)
