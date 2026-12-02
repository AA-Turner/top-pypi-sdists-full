import logging
import socket
import struct
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

import anyio
from anyio.abc import SocketAttribute, SocketListener, SocketStream
from blokhus_common import tunnel_mux as mux

from . import _transport, _tunnel_mux, errors

logger = logging.getLogger(__name__)

_ACCEPT_RETRY_DELAY_S = 0.1
_ZERO_LINGER = struct.pack("ii", 1, 0)


def _reset(local: SocketStream) -> None:
    transport = local._transport  # type: ignore[attr-defined]
    raw_socket = transport.get_extra_info("socket")
    if raw_socket is not None:
        with suppress(OSError):
            raw_socket.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, _ZERO_LINGER)
    transport.abort()


def _paused(local: SocketStream) -> SocketStream:
    local._transport.pause_reading()  # type: ignore[attr-defined]
    return local


async def _upload(local: SocketStream, stream: _tunnel_mux.Stream) -> None:
    try:
        while True:
            size = await stream.wait_room()
            try:
                data = await local.receive(size)
            except anyio.EndOfStream:
                stream.send_fin()
                return
            stream.send(data)
    except (anyio.BrokenResourceError, anyio.ClosedResourceError, OSError) as exc:
        stream.reset(mux.ResetCode.CANCEL, f"local read failed: {exc!r}")


async def _download(stream: _tunnel_mux.Stream, local: SocketStream) -> None:
    try:
        async for window, data in stream.inbound:
            await local.send(data)
            stream.consumed(window, len(data))
        if stream.fin_received:
            await local.send_eof()
    except (anyio.BrokenResourceError, anyio.ClosedResourceError, OSError) as exc:
        stream.reset(mux.ResetCode.CANCEL, f"local write failed: {exc!r}")


async def _relay(local: SocketStream, stream: _tunnel_mux.Stream) -> None:
    async with local:
        try:
            with stream.scope:
                async with anyio.create_task_group() as tasks:
                    tasks.start_soon(_upload, local, stream)
                    tasks.start_soon(_download, stream, local)
                # Close cleanly only once the node holds every input byte; a stream
                # that fails first resets the local side instead.
                await stream.settled.wait()
        finally:
            stream.end()
            if stream.error is not None:
                if stream.fin_sent and stream.fin_received:
                    # Both directions already closed cleanly, so the reset below
                    # reaches no one: report the input the node may not have.
                    logger.warning(
                        "Blokhus forward to %s port %s failed after the local "
                        "connection closed; its last input may be lost: %s",
                        stream.request.sandbox_id,
                        stream.request.port,
                        stream.error,
                    )
                _reset(local)


@asynccontextmanager
async def forward_port(
    target: _transport.Target, *, remote_port: int, local_port: int
) -> AsyncIterator[int]:
    open_failures = _tunnel_mux.Throttle()
    accept_failures = _tunnel_mux.Throttle()

    async def handle(local: SocketStream) -> None:
        try:
            stream = await tunnel_mux.connect(target, remote_port)
        except (errors.SandboxSDKError, TimeoutError, anyio.BrokenResourceError) as exc:
            if open_failures.allow():
                logger.warning(
                    "Blokhus forward to %s port %s failed to open: %s",
                    target.scope,
                    remote_port,
                    exc,
                )
            _reset(local)
            await local.aclose()
            return
        await _relay(local, stream)

    listener = await anyio.create_tcp_listener(
        local_host="127.0.0.1", local_port=local_port
    )
    [socket_listener] = listener.listeners
    assert isinstance(socket_listener, SocketListener), (
        f"Expected one TCP socket listener, got {socket_listener!r}"
    )

    async def serve() -> None:
        while True:
            try:
                local = _paused(await socket_listener.accept())
            except OSError as exc:
                if accept_failures.allow():
                    logger.warning(
                        "Blokhus forward to %s port %s failed to accept: %r",
                        target.scope,
                        remote_port,
                        exc,
                    )
                await anyio.sleep(_ACCEPT_RETRY_DELAY_S)
            else:
                tasks.start_soon(handle, local)

    with _tunnel_mux.lease(target) as tunnel_mux:
        async with listener:
            await tunnel_mux.ready()
            async with anyio.create_task_group() as tasks:
                tasks.start_soon(serve)
                yield listener.extra(SocketAttribute.local_port)
                tasks.cancel_scope.cancel()


@asynccontextmanager
async def expose_local_port(
    target: _transport.Target, *, host: str, port: int
) -> AsyncIterator[str]:
    connect_failures = _tunnel_mux.Throttle()

    async def relay_to_local(stream: _tunnel_mux.Stream) -> None:
        try:
            with anyio.fail_after(
                min(target.config.request_timeout_s, target.config.connect_timeout_s)
            ):
                local = _paused(await anyio.connect_tcp(host, port))
        except OSError as exc:
            if connect_failures.allow():
                logger.warning(
                    "Blokhus listener %s for %s failed to connect to %s:%s: %r",
                    address,
                    target.scope,
                    host,
                    port,
                    exc,
                )
            stream.reset(mux.ResetCode.CONNECT_FAILED, str(exc) or repr(exc))
            return
        await _relay(local, stream)

    async def serve(listener: _tunnel_mux.Listener) -> None:
        async for stream in listener.accepted:
            tasks.start_soon(relay_to_local, stream)
        tasks.cancel_scope.cancel()

    with _tunnel_mux.lease(target) as tunnel_mux:
        async with tunnel_mux.listen(target) as listener:
            address = listener.address
            assert address is not None, "Listener is ready without an address"
            async with anyio.create_task_group() as tasks:
                tasks.start_soon(serve, listener)
                yield address
                tasks.cancel_scope.cancel()
            if listener.error is not None:
                raise listener.error
