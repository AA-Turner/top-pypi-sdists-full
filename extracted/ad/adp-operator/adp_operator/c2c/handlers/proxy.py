"""C2C HTTP 代理的远端 TCP 出站处理。"""

from __future__ import annotations

import logging
import socket

from adp_operator.c2c.capabilities import executor_has_capability
from adp_operator.c2c.protocol import send_json
from adp_operator.c2c.socket_channel import relay_sockets


def _target(message: dict) -> tuple[str, int]:
    host = message.get("target_host")
    port = message.get("target_port")
    if not isinstance(host, str) or not host or len(host) > 253:
        raise ValueError("代理目标 host 无效")
    if "\x00" in host or any(character.isspace() for character in host):
        raise ValueError("代理目标 host 无效")
    if not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError("代理目标 port 无效")
    return host, port


def handle_proxy_stream(connection, message, node_id, executor) -> None:
    """连接目标 TCP 服务，确认就绪后在 C2C stream 上双向转发。"""

    outbound = None
    ready = False
    try:
        if not executor_has_capability(executor, "proxy_egress"):
            raise ValueError("目标节点不是 ProxyServer")
        host, port = _target(message)
        outbound = socket.create_connection((host, port), timeout=10)
        outbound.settimeout(None)
        connection.settimeout(None)
        send_json(connection, {
            "type": "stream_ready",
            "status": "ok",
            "node_id": node_id,
        })
        ready = True
        logging.debug("[ProxyServer] TCP 出站已连接: %s:%s", host, port)
        relay_sockets(connection, outbound)
        outbound = None
    except Exception as error:
        if not ready:
            try:
                send_json(connection, {
                    "type": "stream_ready",
                    "status": "error",
                    "node_id": node_id,
                    "error": str(error),
                })
            except OSError:
                pass
            return
        logging.debug("[ProxyServer] TCP 出站转发结束: %s", error)
    finally:
        if outbound is not None:
            outbound.close()

