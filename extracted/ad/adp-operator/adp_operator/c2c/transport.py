"""与节点角色无关的 C2C 传输端点。"""

from __future__ import annotations

import json
import socket

from adp_operator.c2c.protocol import client_handshake, send_json
from adp_operator.c2c.socket_channel import (
    read_json_response_line,
    request_channel,
)


class C2CTransport:
    """使用统一身份建立 TCP、Stream、Channel 和 UDP 数据报。"""

    def __init__(
        self,
        host: str,
        tcp_port: int,
        identity,
        *,
        udp_port: int | None = None,
    ) -> None:
        self.host = host
        self.tcp_port = int(tcp_port)
        self.udp_port = udp_port
        self.identity = identity

    def open_socket(self, timeout: float = 5) -> socket.socket:
        connection = socket.create_connection(
            (self.host, self.tcp_port), timeout=timeout
        )
        try:
            client_handshake(connection, self.identity, timeout)
            return connection
        except BaseException:
            connection.close()
            raise

    def open_stream(
        self, message: dict, timeout: float = 5
    ) -> socket.socket:
        connection = self.open_socket(timeout)
        try:
            send_json(connection, message)
            response = read_json_response_line(connection)
            if (
                response.get("type") != "stream_ready"
                or response.get("status") != "ok"
            ):
                raise ConnectionError(
                    response.get("error", "二进制流建立失败")
                )
            connection.settimeout(None)
            return connection
        except BaseException:
            connection.close()
            raise

    def open_channel(
        self,
        identifier: str,
        channel: str,
        *,
        route: list[str] | None = None,
        session_id: str | None = None,
        request_id: str | None = None,
        timeout: float = 5,
    ) -> socket.socket:
        connection = self.open_socket(timeout)
        try:
            request_channel(
                connection,
                identifier,
                channel,
                route=route,
                session_id=session_id,
                request_id=request_id,
            )
            connection.settimeout(None)
            return connection
        except BaseException:
            connection.close()
            raise

    def send_datagram(self, message: dict) -> None:
        if self.udp_port is None:
            raise RuntimeError("当前 C2C transport 未配置 UDP 入口")
        payload = json.dumps(
            message, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8")
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as datagram:
            datagram.sendto(payload, (self.host, self.udp_port))
