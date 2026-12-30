# SPDX-License-Identifier: Apache-2.0

"""Calls fail, and the client recovers, when a connection dies silently."""

import contextlib
import socket
import threading
import time
from collections.abc import Iterator
from concurrent import futures

import grpc
import pytest

from openshell import sandbox as sandbox_module
from openshell._proto import openshell_pb2 as pb
from openshell._proto import openshell_pb2_grpc as rpc
from openshell.errors import GatewayError
from openshell.sandbox import SandboxClient


class Gateway(rpc.OpenShellServicer):
    def __init__(self) -> None:
        self.execs = 0
        self.exec_started = threading.Event()
        self.stopped = threading.Event()

    def Health(self, request, context):
        _ = request, context
        return pb.HealthResponse()

    def ExecSandbox(self, request, context):
        _ = context
        self.execs += 1
        self.exec_started.set()
        if request.command[0] == "print":
            yield pb.ExecSandboxEvent(stdout=pb.ExecSandboxStdout(data=b"started"))
        self.stopped.wait()


class Proxy:
    """TCP proxy that can drop all traffic without closing its connections."""

    def __init__(self, backend_port: int) -> None:
        self._backend_port = backend_port
        self._sockets: list[socket.socket] = []
        self._dropped: set[socket.socket] = set()
        self._listener = socket.create_server(("127.0.0.1", 0))
        self.port = self._listener.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()

    def drop_open_connections(self) -> None:
        self._dropped.update(self._sockets)

    def close(self) -> None:
        for sock in (self._listener, *self._sockets):
            with contextlib.suppress(OSError):
                sock.shutdown(socket.SHUT_RDWR)
            sock.close()

    def _accept(self) -> None:
        with contextlib.suppress(OSError):
            while True:
                client, _ = self._listener.accept()
                backend = socket.create_connection(("127.0.0.1", self._backend_port))
                self._sockets += [client, backend]
                for pair in ((client, backend), (backend, client)):
                    threading.Thread(target=self._copy, args=pair, daemon=True).start()

    def _copy(self, source: socket.socket, target: socket.socket) -> None:
        with contextlib.suppress(OSError):
            while data := source.recv(65536):
                if source not in self._dropped:
                    target.sendall(data)


@pytest.fixture
def connection(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[tuple[Gateway, Proxy, SandboxClient]]:
    # The production options, with every duration 50 times shorter.
    monkeypatch.setattr(
        sandbox_module,
        "_CHANNEL_OPTIONS",
        tuple(
            (name, value // 50 if name.endswith("_ms") else value)
            for name, value in sandbox_module._CHANNEL_OPTIONS
        ),
    )
    gateway = Gateway()
    # Like the real gateway, do not rate limit client pings.
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=4),
        options=[("grpc.http2.max_ping_strikes", 0)],
    )
    rpc.add_OpenShellServicer_to_server(gateway, server)
    proxy = Proxy(server.add_insecure_port("127.0.0.1:0"))
    server.start()
    try:
        with SandboxClient(f"127.0.0.1:{proxy.port}", timeout=20) as client:
            client.health()
            yield gateway, proxy, client
    finally:
        gateway.stopped.set()
        proxy.close()
        server.stop(None)


def test_open_stream_fails_when_connection_dies(connection) -> None:
    _, proxy, client = connection
    stream = client.exec_stream("sandbox", ["print"], workspace="default")
    assert next(stream).data == b"started"

    proxy.drop_open_connections()

    with pytest.raises(GatewayError) as error:
        next(stream)
    assert error.value.code() == grpc.StatusCode.UNAVAILABLE


def test_client_reconnects_after_connection_dies(connection) -> None:
    _, proxy, client = connection
    proxy.drop_open_connections()

    with pytest.raises(GatewayError) as error:
        client.health()
    assert error.value.code() == grpc.StatusCode.UNAVAILABLE

    client.health()


def test_idle_connection_is_replaced_before_the_next_call(connection) -> None:
    _, proxy, client = connection
    disconnected = threading.Event()

    def on_state(state: grpc.ChannelConnectivity) -> None:
        if state != grpc.ChannelConnectivity.READY:
            disconnected.set()

    client._channel.subscribe(on_state)
    client.health()
    # Let gRPC's own bandwidth probe finish, or its timeout hides a missing ping.
    time.sleep(0.2)
    disconnected.clear()
    proxy.drop_open_connections()

    assert disconnected.wait(timeout=10)
    client.health()


def test_exec_is_not_sent_again_when_connection_dies(connection) -> None:
    gateway, proxy, client = connection
    # A known owner takes the path that retries calls the gateway never got.
    client._owners.put("default", "sandbox", "gateway-0")
    stream = client.exec_stream("sandbox", ["silent"], workspace="default")

    with futures.ThreadPoolExecutor(max_workers=1) as executor:
        first = executor.submit(next, stream)
        assert gateway.exec_started.wait(timeout=10)
        proxy.drop_open_connections()
        with pytest.raises(GatewayError) as error:
            first.result()

    assert error.value.code() == grpc.StatusCode.UNAVAILABLE
    assert gateway.execs == 1
