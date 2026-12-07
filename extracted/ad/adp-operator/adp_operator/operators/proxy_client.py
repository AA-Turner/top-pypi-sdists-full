"""把本地 HTTP/CONNECT 代理请求转发给远端 ProxyServer。"""

from __future__ import annotations

import errno
import logging
import os
import socket
import sys
import threading
import time
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from adp_operator import serve
from adp_operator.c2c.operator import PermanentOperator
from adp_operator.c2c.routing import discover_route_group
from adp_operator.c2c.socket_channel import relay_sockets


MAX_HEADER_SIZE = 64 * 1024


def _read_request_header(connection: socket.socket) -> tuple[bytes, bytes]:
    data = bytearray()
    while b"\r\n\r\n" not in data:
        chunk = connection.recv(min(8192, MAX_HEADER_SIZE + 1 - len(data)))
        if not chunk:
            raise ConnectionError("HTTP 代理请求头传输提前关闭")
        data.extend(chunk)
        if len(data) > MAX_HEADER_SIZE:
            raise ValueError("HTTP 代理请求头超过 64 KiB")
    header, remainder = bytes(data).split(b"\r\n\r\n", 1)
    return header + b"\r\n\r\n", remainder


def _parse_authority(authority: str, default_port: int) -> tuple[str, int]:
    try:
        parsed = urlsplit(f"//{authority}")
        host = parsed.hostname
        port = parsed.port or default_port
    except ValueError as error:
        raise ValueError("HTTP 代理目标地址无效") from error
    if not host or not 1 <= port <= 65535:
        raise ValueError("HTTP 代理目标地址无效")
    return host, port


def _prepare_request(header: bytes) -> tuple[str, int, bool, bytes]:
    try:
        text = header.decode("iso-8859-1")
    except UnicodeDecodeError as error:
        raise ValueError("HTTP 代理请求头编码无效") from error
    lines = text[:-4].split("\r\n")
    try:
        method, target, version = lines[0].split(" ", 2)
    except ValueError as error:
        raise ValueError("HTTP 代理请求行无效") from error
    if not method or not version.startswith("HTTP/1."):
        raise ValueError("仅支持 HTTP/1.x 代理请求")

    if method.upper() == "CONNECT":
        host, port = _parse_authority(target, 443)
        return host, port, True, b""

    headers = []
    host_header = None
    for line in lines[1:]:
        if not line or ":" not in line:
            raise ValueError("HTTP 代理请求头无效")
        name, value = line.split(":", 1)
        lower_name = name.strip().lower()
        if lower_name == "host":
            host_header = value.strip()
        if lower_name in {
            "host", "proxy-authorization", "proxy-connection", "connection",
        }:
            continue
        headers.append(f"{name}:{value}")

    parsed = urlsplit(target)
    if parsed.scheme:
        if (
            parsed.scheme.lower() != "http"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
        ):
            raise ValueError("普通代理请求仅支持 http URL；https 请使用 CONNECT")
        try:
            port = parsed.port or 80
        except ValueError as error:
            raise ValueError("HTTP 代理目标端口无效") from error
        host = parsed.hostname
        forwarded_host = parsed.netloc
        origin_target = urlunsplit(("", "", parsed.path or "/", parsed.query, ""))
    else:
        if host_header is None:
            raise ValueError("HTTP 代理请求缺少 Host")
        host, port = _parse_authority(host_header, 80)
        forwarded_host = host_header
        origin_target = target

    rewritten = "\r\n".join([
        f"{method} {origin_target} {version}",
        f"Host: {forwarded_host}",
        *headers,
        "Connection: close",
        "",
        "",
    ]).encode("iso-8859-1")
    return host, port, False, rewritten


def _send_error(
    connection: socket.socket,
    status: int,
    message: str | None = None,
) -> None:
    reason = {400: "Bad Request", 502: "Bad Gateway"}.get(
        status, "Proxy Error"
    )
    body = (message or reason).encode("utf-8", errors="replace")
    try:
        connection.sendall(
            f"HTTP/1.1 {status} {reason}\r\n"
            "Content-Type: text/plain; charset=utf-8\r\n"
            f"Content-Length: {len(body)}\r\n"
            "Connection: close\r\n\r\n".encode("utf-8")
            + body
        )
    except OSError:
        pass


class ProxyClient(PermanentOperator):
    listen_host = os.getenv("C2C_PROXY_HOST", "127.0.0.1")
    listen_port = int(os.getenv("C2C_PROXY_PORT", "8430"))
    server_operator = os.getenv("C2C_PROXY_SERVER", "ProxyServer")
    route_cache_ttl = float(os.getenv("C2C_PROXY_ROUTE_CACHE_TTL", "30"))
    c2c_capabilities = ("http_proxy",)

    @staticmethod
    def get_desc(lang: str = "zh") -> str:
        if lang == "en":
            return "Expose a loopback HTTP proxy backed by a remote C2C ProxyServer."
        return "在本机回环地址提供由远端 C2C ProxyServer 出站的 HTTP 代理。"

    def __init__(self) -> None:
        self.server = None
        self._runtime = None
        self._connections = set()
        self._connections_lock = None
        self._route_lock = threading.Lock()
        self._cached_route = None
        self._route_cached_at = 0.0

    def bind_client(self, client) -> None:
        self._runtime = client
        self._connections_lock = threading.Lock()
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind((self.listen_host, self.listen_port))
        self.server.listen(socket.SOMAXCONN)
        self.server.settimeout(1)
        logging.info(
            "[ProxyClient] HTTP 代理监听 %s:%s，远端节点 %s",
            *self.server.getsockname(),
            self.server_operator,
        )
        client.start_thread(target=self._serve, args=(client.stop_event,))
        client.start_thread(target=self._close_on_stop, args=(client.stop_event,))

    def _close_on_stop(self, stop_event) -> None:
        stop_event.wait()
        if self.server is not None:
            self.server.close()
        with self._connections_lock:
            connections = tuple(self._connections)
        for connection in connections:
            try:
                connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            connection.close()

    def _select_proxy_route(self, force: bool = False) -> tuple[list[str], bool]:
        runtime = self._runtime
        with self._route_lock:
            if (
                not force
                and self._cached_route is not None
                and time.monotonic() - self._route_cached_at <= self.route_cache_ttl
                and runtime.registry.get(self._cached_route[1]) is not None
            ):
                return list(self._cached_route), True
            routes = discover_route_group(
                runtime.node_id,
                runtime.instance_id,
                self.server_operator,
                runtime.registry,
                runtime.request_tracker,
            )
            selected = next((item for item in routes if (
                item.get("operator_name") == self.server_operator
                and isinstance(item.get("route"), list)
                and len(item["route"]) >= 2
            )), None)
            if selected is None:
                raise ConnectionError(f"探测不到节点 {self.server_operator}")
            self._cached_route = list(selected["route"])
            self._route_cached_at = time.monotonic()
            return list(self._cached_route), False

    def _open_routed_stream(
        self, route: list[str], target: dict
    ) -> socket.socket:
        return self._runtime.registry.open_stream(route[1], {
            "type": "proxy_stream",
            "identifier": route[-1],
            "operator_name": self.server_operator,
            "route": route[1:],
            **target,
        })

    def _connect_route(self, route: list[str], host: str, port: int) -> socket.socket:
        return self._open_routed_stream(route, {"target_host": host, "target_port": port})

    def _open_proxy_stream(
        self,
        host: str,
        port: int,
        request_id: str,
    ) -> socket.socket:
        route_started_at = time.monotonic()
        route, cached = self._select_proxy_route()
        route_ms = (time.monotonic() - route_started_at) * 1000
        logging.info(
            "[ProxyClient] 路由查找完成: request_id=%s target=%s:%s "
            "cached=%s hops=%s route_ms=%.1f",
            request_id,
            host,
            port,
            cached,
            max(len(route) - 1, 0),
            route_ms,
        )
        stream_started_at = time.monotonic()
        try:
            connection = self._connect_route(route, host, port)
            logging.info(
                "[ProxyClient] 按需代理流建立完成: request_id=%s "
                "target=%s:%s open_ms=%.1f",
                request_id,
                host,
                port,
                (time.monotonic() - stream_started_at) * 1000,
            )
            return connection
        except (ConnectionError, OSError, RuntimeError, TimeoutError, ValueError) as error:
            with self._route_lock:
                if self._cached_route == route:
                    self._cached_route = None
                    self._route_cached_at = 0.0
            if not cached:
                raise
            logging.warning(
                "[ProxyClient] 缓存路由建流失败，重新探测: request_id=%s "
                "target=%s:%s route_ms=%.1f stream_ms=%.1f error=%s",
                request_id,
                host,
                port,
                route_ms,
                (time.monotonic() - stream_started_at) * 1000,
                error,
            )

        retry_route_started_at = time.monotonic()
        route, _ = self._select_proxy_route(force=True)
        logging.info(
            "[ProxyClient] 路由重新探测完成: request_id=%s "
            "target=%s:%s hops=%s route_ms=%.1f",
            request_id,
            host,
            port,
            max(len(route) - 1, 0),
            (time.monotonic() - retry_route_started_at) * 1000,
        )
        retry_stream_started_at = time.monotonic()
        connection = self._connect_route(route, host, port)
        logging.info(
            "[ProxyClient] 重试代理流建立完成: request_id=%s "
            "target=%s:%s open_ms=%.1f",
            request_id,
            host,
            port,
            (time.monotonic() - retry_stream_started_at) * 1000,
        )
        return connection

    def _handle_client(
        self,
        connection: socket.socket,
        client_address,
        accepted_at: float,
        request_id: str,
    ) -> None:
        remote = None
        stage = "accepted"
        started_at = time.monotonic()
        host = None
        port = None
        try:
            with self._connections_lock:
                self._connections.add(connection)
            logging.info(
                "[ProxyClient] 本地请求接入: request_id=%s client=%s:%s queue_ms=%.1f",
                request_id,
                *client_address[:2],
                (started_at - accepted_at) * 1000,
            )
            stage = "read_header"
            connection.settimeout(10)
            header_started_at = time.monotonic()
            header, remainder = _read_request_header(connection)
            header_ms = (time.monotonic() - header_started_at) * 1000
            logging.info(
                "[ProxyClient] 请求头读取完成: request_id=%s header_ms=%.1f",
                request_id,
                header_ms,
            )
            stage = "parse_header"
            host, port, is_connect, forwarded_header = _prepare_request(header)
            logging.info(
                "[ProxyClient] 代理目标解析完成: request_id=%s "
                "target=%s:%s connect=%s",
                request_id,
                host,
                port,
                is_connect,
            )
            stage = "open_stream"
            remote = self._open_proxy_stream(host, port, request_id)
            with self._connections_lock:
                self._connections.add(remote)
            logging.info(
                "[ProxyClient] 初始代理连接完成: request_id=%s "
                "target=%s:%s setup_ms=%.1f",
                request_id,
                host,
                port,
                (time.monotonic() - accepted_at) * 1000,
            )
            stage = "start_relay"
            if is_connect:
                connection.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            else:
                remote.sendall(forwarded_header)
            if remainder:
                remote.sendall(remainder)
            connection.settimeout(None)
            stage = "relay"
            relay_sockets(connection, remote)
        except ValueError as error:
            logging.warning(
                "[ProxyClient] 代理请求失败: request_id=%s stage=%s "
                "target=%s:%s elapsed_ms=%.1f error=%s",
                request_id,
                stage,
                host,
                port,
                (time.monotonic() - accepted_at) * 1000,
                error,
            )
            _send_error(connection, 400, str(error))
        except (ConnectionError, OSError, RuntimeError, TimeoutError) as error:
            logging.warning(
                "[ProxyClient] 代理连接失败: request_id=%s stage=%s "
                "target=%s:%s elapsed_ms=%.1f error=%s",
                request_id,
                stage,
                host,
                port,
                (time.monotonic() - accepted_at) * 1000,
                error,
            )
            _send_error(connection, 502)
        finally:
            connection.close()
            with self._connections_lock:
                self._connections.discard(connection)
            if remote is not None:
                with self._connections_lock:
                    self._connections.discard(remote)
                remote.close()

    def _serve(self, stop_event) -> None:
        while not stop_event.is_set():
            try:
                connection, client_address = self.server.accept()
            except socket.timeout:
                continue
            except OSError as error:
                if stop_event.is_set():
                    return
                if error.errno in {errno.EMFILE, errno.ENFILE, errno.ENOBUFS, errno.ENOMEM}:
                    logging.error("[ProxyClient] accept 资源不足，稍后重试: %s", error)
                    stop_event.wait(1)
                    continue
                logging.exception("[ProxyClient] 本地代理监听失败")
                return
            try:
                request_id = f"{id(connection):x}"
                self._runtime.start_thread(
                    target=self._handle_client,
                    args=(
                        connection,
                        client_address,
                        time.monotonic(),
                        request_id,
                    ),
                )
            except Exception:
                connection.close()
                logging.exception("[ProxyClient] 无法启动代理连接线程")

    def run(self, storage: Any = None) -> None:
        del storage


if __name__ == "__main__":
    serve(ProxyClient, sys.argv, weight="high")

