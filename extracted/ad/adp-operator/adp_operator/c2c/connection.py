"""节点间与节点内部共用的 C2C 连接。"""
from __future__ import annotations


import json
import socket
import uuid
from contextlib import contextmanager
import logging
import threading

from adp_operator.c2c.commands import C2CCommands
from adp_operator.c2c.file_stream import (
    FILE_STREAM_IDLE_TIMEOUT,
    file_sha256,
    send_file_contents,
)
from adp_operator.c2c.protocol import client_handshake, send_json
from adp_operator.c2c.socket_channel import read_json_response_line
from adp_operator.c2c.probe import make_probe
from adp_operator.c2c.transport import C2CTransport


class C2CConnectionTransport:
    def __init__(self, connection, stream, instance_id: str, endpoint_transport) -> None:
        self.connection = connection
        self.stream = stream
        self.instance_id = instance_id
        self.endpoint_transport = endpoint_transport

    def can_reach(self, operator_name: str, session_id: str) -> bool:
        if not isinstance(operator_name, str) or not operator_name:
            raise ValueError("operator_name 必须是非空字符串")
        self.send({"type": "discover"}, session_id)
        response = self.receive()
        if response.get("type") != "discover_ack":
            raise RuntimeError("C2C 节点发现响应异常")
        if any(
            peer.get("operator_name") == operator_name
            for peer in response.get("peers", {}).values()
        ):
            return True
        previous_timeout = self.connection.gettimeout()
        try:
            self.connection.settimeout(10)
            self.send({
                "type": "route_probe",
                "identifier": operator_name,
            }, session_id)
            response = self.receive()
        finally:
            self.connection.settimeout(previous_timeout)
        return (
            response.get("type") == "route_probe_ack"
            and response.get("status") == "ok"
        )

    def probe(
        self,
        payload: dict,
        session_id: str,
        timeout: float,
        multiple: bool = False,
    ):
        if multiple:
            self.send(make_probe(payload, timeout, multiple=True), session_id)

            def responses():
                previous_timeout = self.connection.gettimeout()
                try:
                    self.connection.settimeout(timeout)
                    while True:
                        response = self.receive()
                        if response.get("type") == "probe_end":
                            return
                        if response.get("type") == "probe_ack":
                            yield response
                finally:
                    self.connection.settimeout(previous_timeout)

            return responses()
        previous_timeout = self.connection.gettimeout()
        try:
            self.connection.settimeout(timeout)
            self.send(make_probe(payload, timeout), session_id)
            response = self.receive()
        finally:
            self.connection.settimeout(previous_timeout)
        return response if response.get("type") == "probe_ack" else None

    def route_probe_group(
        self,
        operator_name: str,
        session_id: str,
        timeout: float,
    ) -> list[dict]:
        if not isinstance(operator_name, str) or not operator_name:
            raise ValueError("operator_name 必须是非空字符串")
        previous_timeout = self.connection.gettimeout()
        try:
            self.connection.settimeout(timeout)
            self.send({
                "type": "route_probe_group",
                "identifier": operator_name,
            }, session_id)
            response = self.receive()
        finally:
            self.connection.settimeout(previous_timeout)
        if response.get("type") != "route_probe_group_ack":
            raise RuntimeError("route_probe_group 响应无效")
        routes = response.get("routes")
        if not isinstance(routes, list):
            raise RuntimeError("route_probe_group 路径列表无效")
        return routes

    def request(
        self,
        operator_name: str,
        message: dict,
        session_id: str,
        terminal_types: set[str],
    ):
        self.send(message, session_id)
        while True:
            response = self.receive()
            yield response
            if response.get("type") in terminal_types:
                return

    def send(self, message: dict, session_id: str | None = None) -> None:
        payload = dict(message)
        if session_id is not None:
            payload.update(session=True, session_id=session_id)
        send_json(self.connection, payload)

    def transfer_file(
        self,
        operator_name: str,
        session_id: str,
        path,
        filename: str,
        *,
        route: list[str] | None = None,
    ) -> str:
        target = C2CCommands._target(route)
        connection = socket.create_connection(
            self.connection.getpeername()[:2], timeout=10
        )
        try:
            client_handshake(connection, self.instance_id, 10)
            send_json(connection, {
                "type": "file_stream",
                "operator_name": operator_name,
                "session_id": session_id,
                "filename": filename,
                "size": path.stat().st_size,
                "sha256": file_sha256(path),
                **target,
            })
            response = read_json_response_line(connection)
            if response.get("type") != "stream_ready" or response.get("status") != "ok":
                raise RuntimeError(response.get("error", "文件二进制流建立失败"))
            result = send_file_contents(connection, path)
            return result["path"]
        finally:
            connection.close()

    def open_file_pull(self, message: dict, reconnecting: bool):
        return self.endpoint_transport.open_stream(
            {**message, "force_probe": reconnecting},
            timeout=FILE_STREAM_IDLE_TIMEOUT,
        )

    def receive(self) -> dict:
        line = self.stream.readline()
        if not line:
            raise ConnectionError("C2C 服务已断开连接")
        response = json.loads(line)
        response_type = response.get("type")
        if response_type == "routing_error" or (
            response.get("status") == "error"
            and response_type not in ("run_error", "call_error")
        ):
            raise RuntimeError(response.get("error", "C2C 请求失败"))
        return response

    def close(self) -> None:
        try:
            self.stream.close()
        finally:
            self.connection.close()


class C2CConnection(C2CCommands):
    def __init__(
        self,
        connection,
        stream,
        *,
        host: str | None = None,
        tcp_port: int | None = None,
        udp_port: int | None = None,
        instance_id: str | None = None,
    ):
        self.connection = connection
        self.stream = stream
        peer_host, peer_port = connection.getpeername()[:2]
        self.host = host or peer_host
        self.tcp_port = tcp_port or peer_port
        self.udp_port = udp_port
        self.instance_id = instance_id or uuid.uuid4().hex
        self.endpoint_transport = C2CTransport(
            self.host,
            self.tcp_port,
            self.instance_id,
            udp_port=self.udp_port,
        )
        self._connection_transport = C2CConnectionTransport(
            connection, stream, self.instance_id, self.endpoint_transport
        )
        super().__init__(self._connection_transport)

    @classmethod
    def connect(cls, host, port, *, udp_port: int | None = None):
        connection = socket.create_connection((host, port), timeout=10)
        instance_id = uuid.uuid4().hex
        try:
            client_handshake(
                connection,
                instance_id,
            )
            connection.settimeout(None)
            return cls(
                connection,
                connection.makefile("rb"),
                host=host,
                tcp_port=port,
                udp_port=udp_port,
                instance_id=instance_id,
            )
        except BaseException:
            connection.close()
            raise

    def open_tcp(self, timeout: float = 5) -> socket.socket:
        """建立一条与节点间连接使用相同握手的独立 TCP 连接。"""
        return self.endpoint_transport.open_socket(timeout)

    @contextmanager
    def execution(self, session_id, cancelled=lambda: False):
        del session_id, cancelled
        yield self

    def open_stream(
        self, message: dict, timeout: float = 5
    ) -> socket.socket:
        """建立标准 C2C 二进制流；跨网转发由所属节点选择 Bridge。"""
        return self.endpoint_transport.open_stream(message, timeout)

    def open_channel(
        self,
        identifier: str,
        channel: str,
        *,
        route: list[str] | None = None,
        channel_session_id: str | None = None,
        timeout: float = 5,
    ) -> socket.socket:
        """建立标准 C2C Channel；支持 Bridge 正向和反向转发。"""
        return self.endpoint_transport.open_channel(
            identifier,
            channel,
            route=route,
            session_id=channel_session_id,
            timeout=timeout,
        )

    def send_datagram(self, message: dict) -> None:
        """把现有 C2C UDP 数据报交给所属节点的 UDP 入口。"""
        self.endpoint_transport.send_datagram(message)

    def send(self, message):
        if message.get("type") in ("run", "call", "receive_file", "sync_files"):
            route = message.get("route")
            self._operators.add(
                route[-1]
                if isinstance(route, list) and route
                else message["operator_name"]
            )
        self._connection_transport.send(message, self.session_id)

    def receive(self):
        return self._connection_transport.receive()

    def receive_until(self, terminal_types):
        while True:
            event = self.receive()
            yield event
            if event.get("type") in terminal_types:
                return


class C2CConnectionContext:
    """为当前业务执行建立到所属底层的标准 C2C 会话。"""

    def __init__(
        self,
        host: str,
        port: int,
        *,
        client=None,
        udp_port: int | None = None,
    ) -> None:
        self.host = host
        self.port = int(port)
        self.udp_port = udp_port
        self.client = client
        self._local = threading.local()

    @contextmanager
    def execution(self, session_id: str, cancelled=lambda: False):
        del cancelled
        if getattr(self._local, "connection", None) is not None:
            raise RuntimeError("同一线程不能嵌套 C2C 执行作用域")
        connection = C2CConnection.connect(
            self.host,
            self.port,
            udp_port=self.udp_port,
        )
        connection.session_id = session_id
        connection.client = self.client
        self._local.connection = connection
        try:
            yield connection
        finally:
            try:
                connection.close()
            except Exception:
                logging.exception(
                    "[会话] 关闭业务进程 C2C 会话失败: "
                    "session_id=%s target=%s:%s",
                    session_id,
                    self.host,
                    self.port,
                )
            finally:
                del self._local.connection

    def __getattr__(self, name):
        connection = getattr(self._local, "connection", None)
        if connection is None:
            raise RuntimeError("C2C 指令必须在 execution 作用域内发送")
        return getattr(connection, name)
