from __future__ import annotations

import os
import hashlib
import logging
import select
import selectors
import socket
import tempfile
import threading
import time
import uuid
from pathlib import Path

from adp_operator.c2c.protocol import connection_closed, send_json


CHANNEL_RECONNECT_DELAY = 0.2
CHANNEL_SESSION_RETENTION = 5 * 60
MAX_DETACHED_CHANNEL_SESSIONS = 256
CHANNEL_SESSION_ENDED = "channel_session_ended"
CHANNEL_REQUEST_TIMEOUT = 30.0


class ChannelSessionBusyError(ConnectionError):
    pass


def _channel_client_closed(client: socket.socket) -> bool:
    """建连期间可能已有未转发的请求。MSG_PEEK 只能看到数据，看不到其后的 EOF。"""
    if client.fileno() < 0:
        return True
    try:
        if hasattr(select, "POLLRDHUP"):
            events = select.poll()
            events.register(client, select.POLLRDHUP)
            # poll 同时返回 HUP、ERR 和 NVAL，普通待发数据不会触发。
            return bool(events.poll(0))
        if hasattr(select, "kqueue"):
            queue = select.kqueue()
            try:
                watch = select.kevent(
                    client, filter=select.KQ_FILTER_READ, flags=select.KQ_EV_ADD,
                )
                return any(
                    event.flags & (select.KQ_EV_EOF | select.KQ_EV_ERROR)
                    for event in queue.control([watch], 1, 0)
                )
            finally:
                queue.close()
        return connection_closed(client)
    except (OSError, ValueError):
        return True


def _channel_peer_pid(client: socket.socket) -> int | None:
    if client.family == getattr(socket, "AF_UNIX", None) and hasattr(socket, "SO_PEERCRED"):
        try:
            import struct
            creds = client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
            return struct.unpack("3i", creds)[0]
        except OSError:
            pass
    return None


def _is_unix_socket_available() -> bool:
    return hasattr(socket, "AF_UNIX")


def _tcp_endpoint(address: tuple[str, int]) -> str:
    return f"tcp://{address[0]}:{address[1]}"


def connect_local_endpoint(endpoint: str, timeout: float | None = None) -> socket.socket:
    """连接本机 IPC 端点；Unix 使用域套接字，Windows 使用回环 TCP。"""
    if endpoint.startswith("tcp://"):
        host, port = endpoint[6:].rsplit(":", 1)
        connection = socket.create_connection((host, int(port)), timeout=timeout)
    else:
        if not _is_unix_socket_available():
            raise ConnectionError(f"当前平台不支持 Unix socket: {endpoint}")
        connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        if timeout is not None:
            connection.settimeout(timeout)
        connection.connect(endpoint)
    if timeout is not None:
        connection.settimeout(timeout)
    return connection


def local_endpoint_available(endpoint: str | None) -> bool:
    if not endpoint:
        return False
    return endpoint.startswith("tcp://") or Path(endpoint).exists()


def local_tcp_address(endpoint: str) -> tuple[str, int] | None:
    if not endpoint.startswith("tcp://"):
        return None
    host, port = endpoint[6:].rsplit(":", 1)
    return host, int(port)


def _relay_until_disconnect(
    left: socket.socket,
    right: socket.socket,
) -> str:
    """Relay bytes without closing either side and report which side failed."""
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(left, selectors.EVENT_READ)
            selector.register(right, selectors.EVENT_READ)
            while True:
                readable = selector.select()
                for key, _ in readable:
                    source = key.fileobj
                    try:
                        data = source.recv(65536)
                    except OSError:
                        return "left" if source is left else "right"
                    if not data:
                        return "left" if source is left else "right"
                    target = right if source is left else left
                    try:
                        target.sendall(data)
                    except OSError:
                        return "left" if target is left else "right"
    except (OSError, ValueError):
        return "error"


def relay_sockets(left: socket.socket, right: socket.socket) -> None:
    sockets = (left, right)
    endpoints = []
    for connection in sockets:
        try:
            endpoints.append({
                "local": connection.getsockname(),
                "remote": connection.getpeername(),
            })
        except OSError:
            endpoints.append({"local": None, "remote": None})
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(left, selectors.EVENT_READ)
            selector.register(right, selectors.EVENT_READ)
            while True:
                readable = selector.select()
                for key, _ in readable:
                    source = key.fileobj
                    data = source.recv(65536)
                    if not data:
                        return
                    target = right if source is left else left
                    target.sendall(data)
    except (OSError, ValueError) as error:
        logging.warning(
            "[通道] 转发失败: left=%s right=%s error=%s",
            endpoints[0],
            endpoints[1],
            error,
        )
    finally:
        for connection in sockets:
            try:
                connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            connection.close()


class UnixChannelProxy:
    def __init__(
        self, path: Path, channel: str, registry, stop_event,
        connector=None, disconnect=None, *, resumable=True,
    ):
        self.path = str(path)
        self.channel = channel
        self.registry = registry
        self.stop_event = stop_event
        self.connector = connector
        self.disconnect = disconnect
        self.resumable = resumable
        self._unix = _is_unix_socket_available()
        self.server = socket.socket(
            socket.AF_UNIX if self._unix else socket.AF_INET,
            socket.SOCK_STREAM,
        )
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self._started = False
        self._connections = set()
        self._connections_lock = threading.Lock()
        self._closed = False

    def start(self) -> None:
        path = Path(self.path)
        path.parent.mkdir(parents=True, exist_ok=True)
        if self._unix:
            if path.exists():
                path.unlink()
            self.server.bind(self.path)
        else:
            self.server.bind(("127.0.0.1", 0))
            self.path = _tcp_endpoint(self.server.getsockname())
        self.server.listen()
        self.server.settimeout(1)
        self.thread.start()
        self._started = True

    def _serve(self) -> None:
        while not self.stop_event.is_set():
            try:
                client, _ = self.server.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            threading.Thread(target=self._connect, args=(client,), daemon=True).start()

    def _connect(self, client: socket.socket) -> None:
        remote = None
        # 普通长连接跟随本地客户端的生命周期。只有支持恢复的协议
        # 才要求末端在 TCP 断开后保留后端 socket。
        session_id = uuid.uuid4().hex if self.resumable else None
        reconnect = False
        disconnect = None
        try:
            with self._connections_lock:
                if self._closed:
                    client.close()
                    return
                self._connections.add(client)
            logging.info(
                "[通道] 本地接入: channel=%s session_id=%s proxy_pid=%s client_pid=%s",
                self.channel, session_id, os.getpid(), _channel_peer_pid(client),
            )
            while not self.stop_event.is_set():
                if self._closed or _channel_client_closed(client):
                    return
                try:
                    if self.connector is not None:
                        remote = self.connector(session_id, reconnect, client)
                        if session_id is not None:
                            disconnect = self.disconnect
                    else:
                        peer_id = self.registry.find_channel(self.channel)
                        if peer_id is None:
                            raise ConnectionError(f"未发现通道: {self.channel}")
                        remote = self.registry.open_channel(
                            peer_id,
                            self.channel,
                            message={
                                "type": "channel",
                                "identifier": peer_id,
                                "channel": self.channel,
                                "channel_session_id": session_id,
                            },
                        )
                    if _channel_client_closed(client):
                        return
                    with self._connections_lock:
                        if self._closed:
                            return
                        self._connections.add(remote)
                    disconnected = _relay_until_disconnect(client, remote)
                    if (session_id is None or disconnected != "right"
                            or _channel_client_closed(client)):
                        return
                    logging.warning(
                        "[通道] %s 中间链路断开，正在重新建立会话 %s",
                        self.channel,
                        session_id,
                    )
                    reconnect = True
                except Exception as error:
                    if CHANNEL_SESSION_ENDED in str(error):
                        disconnect = None
                        logging.info(
                            "[通道] %s 末端已结束，停止重连会话 %s",
                            self.channel, session_id,
                        )
                        return
                    # 首次拨号已在路由层刷新重试过。没有已建立的会话可恢复，
                    # 让客户端决定下一次需求，避免每个失败请求都留下重连线程。
                    if not reconnect:
                        logging.debug("[通道] %s 首次连接结束: %s", self.channel, error)
                        return
                    logging.debug(
                        "[通道] %s 重连失败", self.channel, exc_info=True
                    )
                    if _channel_client_closed(client):
                        return
                finally:
                    if remote is not None:
                        remote.close()
                        with self._connections_lock:
                            self._connections.discard(remote)
                        remote = None
                if self.stop_event.wait(CHANNEL_RECONNECT_DELAY):
                    return
        except Exception:
            logging.debug("[通道] %s 连接结束", self.channel, exc_info=True)
        finally:
            client.close()
            with self._connections_lock:
                self._connections.discard(client)
            if disconnect is not None:
                try:
                    disconnect(session_id)
                except Exception:
                    logging.debug(
                        "[通道] %s 会话清理失败", self.channel, exc_info=True
                    )

    def close(self) -> None:
        with self._connections_lock:
            self._closed = True
            connections = tuple(self._connections)
        for connection in connections:
            try:
                connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            connection.close()
        self.server.close()
        if self._started and self.thread is not threading.current_thread():
            self.thread.join()
        if self._unix:
            try:
                os.unlink(self.path)
            except FileNotFoundError:
                pass


class ChannelManager:
    def __init__(
        self, node_id: str, registry, stop_event, identity_state=None,
        request_tracker=None,
    ):
        instance_id = (
            identity_state.identity()[1]
            if identity_state is not None else ""
        )
        identity = hashlib.sha256(
            f"{node_id}:{instance_id}".encode()
        ).hexdigest()[:16]
        self.directory = Path(tempfile.gettempdir()) / f"c2c-channels-{identity}"
        self.node_id = node_id
        self.registry = registry
        self.stop_event = stop_event
        self.identity_state = identity_state
        self.request_tracker = request_tracker
        self._proxies = {}
        self._providers = {}
        self._socket_envs = {}
        self._config_envs = {}
        self._provider_channels = {}
        self._channel_details = {}
        self._lock = threading.Lock()
        registry.add_listener(self._on_peer_updated)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.control_path = self.directory / "control.sock"
        self._control_unix = _is_unix_socket_available()
        if self._control_unix and self.control_path.exists():
            self.control_path.unlink()
        self.control_server = socket.socket(
            socket.AF_UNIX if self._control_unix else socket.AF_INET,
            socket.SOCK_STREAM,
        )
        if self._control_unix:
            self.control_server.bind(str(self.control_path))
            self.control_endpoint = str(self.control_path)
        else:
            self.control_server.bind(("127.0.0.1", 0))
            self.control_endpoint = _tcp_endpoint(
                self.control_server.getsockname()
            )
        self.control_server.listen()
        self.control_server.settimeout(1)
        os.environ["C2C_CHANNEL_CONTROL_SOCKET"] = self.control_endpoint
        self.control_thread = threading.Thread(target=self._serve_control, daemon=True)
        self.control_thread.start()

    def _on_peer_updated(self, peer_id, peer, previous, reason=None) -> None:
        del previous
        node_id = (
            self.identity_state.identity()[0]
            if self.identity_state is not None
            else self.node_id
        )
        if peer_id == node_id:
            return
        if not peer and reason not in {
            "authoritative_offline",
            "graceful_leave",
        }:
            return
        channels = peer.get("channels", {})
        if not isinstance(channels, dict):
            return
        with self._lock:
            removed = [
                name
                for name, provider_id in self._providers.items()
                if provider_id == peer_id and name not in channels
            ]
        for name in removed:
            self._remove_channel(name)
        for name, config in channels.items():
            if (
                not isinstance(name, str)
                or not isinstance(config, dict)
                or not isinstance(config.get("port"), int)
            ):
                continue
            with self._lock:
                proxy = self._proxies.get(name)
                if proxy is None:
                    proxy = UnixChannelProxy(
                        self.directory / f"{name}.sock",
                        name,
                        self.registry,
                        self.stop_event,
                        resumable=config.get("resumable", True),
                    )
                    proxy.start()
                    self._proxies[name] = proxy
                self._providers[name] = peer_id
                socket_env = config.get("socket_env")
                if isinstance(socket_env, str) and socket_env:
                    os.environ[socket_env] = str(proxy.path)
                    self._socket_envs[name] = socket_env
                environment = config.get("config", {})
                if isinstance(environment, dict):
                    environment = {
                        key: str(value)
                        for key, value in environment.items()
                        if isinstance(key, str) and value is not None
                    }
                    os.environ.update(environment)
                    self._config_envs[name] = set(environment)

    def _serve_control(self) -> None:
        while not self.stop_event.is_set():
            try:
                connection, _ = self.control_server.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            try:
                request = read_json_response_line(connection)
                path, socket_env, environment = self.request(
                    request.get("identifier")
                )
                send_json(connection, {
                    "status": "ok",
                    "path": str(path),
                    "socket_env": socket_env,
                    "config": environment,
                })
            except Exception as error:
                try:
                    send_json(
                        connection,
                        {"status": "error", "error": str(error)},
                    )
                except OSError:
                    logging.debug(
                        "[通道] 调用方已断开，无法返回控制响应",
                        exc_info=True,
                    )
            finally:
                connection.close()

    def request(self, identifier: str) -> tuple[str, str | None, dict[str, str]]:
        if not isinstance(identifier, str) or not identifier:
            raise ValueError("通道节点不能为空")
        with self._lock:
            existing_name = self._provider_channels.get(identifier)
            existing_proxy = self._proxies.get(existing_name)
            existing_details = self._channel_details.get(existing_name)
            if existing_proxy is not None and existing_details is not None:
                socket_env, environment = existing_details
                return str(existing_proxy.path), socket_env, dict(environment)
        route = self._channel_route(identifier, force_probe=True)
        info = self._route_info(identifier, route)
        channels = (info.get("operator") or {}).get("channels") or {}
        if not isinstance(channels, dict) or len(channels) != 1:
            raise ValueError(f"节点 {identifier} 必须声明且仅声明一个通道")
        name, config = next(iter(channels.items()))
        if not isinstance(name, str) or not isinstance(config, dict):
            raise ValueError(f"节点 {identifier} 的通道配置无效")
        route_state = {"route": route, "lock": threading.Lock()}
        connector = lambda session_id, reconnect, client: self._open_resilient_channel(
            identifier, name, route_state, session_id, reconnect, client
        )
        disconnect = lambda session_id: self._close_channel_session(
            identifier, name, route_state, session_id
        )
        with self._lock:
            proxy = self._proxies.get(name)
            if proxy is None:
                proxy = UnixChannelProxy(
                    self.directory / f"{name}.sock",
                    name,
                    self.registry,
                    self.stop_event,
                    connector,
                    disconnect,
                    resumable=config.get("resumable", True),
                )
                proxy.start()
                self._proxies[name] = proxy
                self._providers[name] = identifier
                self._provider_channels[identifier] = name
            else:
                proxy.connector = connector
                proxy.disconnect = disconnect
                proxy.resumable = config.get("resumable", True)
                self._providers[name] = identifier
                self._provider_channels[identifier] = name
            socket_env = config.get("socket_env")
            if isinstance(socket_env, str) and socket_env:
                os.environ[socket_env] = str(proxy.path)
                self._socket_envs[name] = socket_env
            else:
                socket_env = None
            environment = config.get("config", {})
            if not isinstance(environment, dict):
                raise ValueError(f"通道配置无效: {name}.config")
            environment = {
                key: str(value)
                for key, value in environment.items()
                if isinstance(key, str) and value is not None
            }
            os.environ.update(environment)
            self._config_envs[name] = set(environment)
            self._channel_details[name] = (socket_env, dict(environment))
            return str(proxy.path), socket_env, environment

    def _channel_route(
        self, identifier: str, force_probe: bool = False
    ) -> list[str]:
        from adp_operator.c2c.routing import discover_route

        if self.request_tracker is None:
            raise ConnectionError("当前节点无法执行路由探测")
        node_id, instance_id = self.identity_state.identity()
        route = discover_route(
            node_id, instance_id, identifier,
            self.registry, self.request_tracker,
            force_probe=force_probe,
        )
        if route is None:
            raise ConnectionError(f"探测不到节点: {identifier}")
        return route

    def _route_info(self, identifier: str, route: list[str]) -> dict:
        from adp_operator.c2c.protocol import read_json_response, send_json

        with self.registry.open_connection(route[1], timeout=5) as connection:
            connection.settimeout(5)
            send_json(connection, {
                "type": "info",
                "identifier": route[-1],
                "route": route[1:],
            })
            response = read_json_response(connection, limit=1024 * 1024)
        if response.get("type") != "info_ack" or response.get("status") != "ok":
            raise ConnectionError(response.get("error", f"节点 {identifier} 信息无效"))
        return response

    def _open_routed_channel(self, name: str, route: list[str]):
        return self._open_routed_channel_session(name, route, None)

    def _open_routed_channel_session(
        self,
        name: str,
        route: list[str],
        session_id: str | None,
    ):
        message = {
            "type": "channel",
            "identifier": route[-1],
            "channel": name,
            "route": route[1:],
        }
        if session_id is not None:
            message["channel_session_id"] = session_id
        return self.registry.open_channel(
            route[1], name,
            message=message,
        )

    def _open_resilient_channel(
        self,
        identifier: str,
        name: str,
        route_state: dict,
        session_id: str | None,
        reconnect: bool,
        client: socket.socket,
    ):
        def ensure_active():
            if self.stop_event.is_set() or _channel_client_closed(client):
                raise ConnectionAbortedError("本地通道已关闭")

        with route_state["lock"]:
            ensure_active()
            route = (
                self._channel_route(identifier, force_probe=True)
                if reconnect
                else route_state["route"]
            )
            route_state["route"] = route
            ensure_active()
            try:
                return self._open_routed_channel_session(
                    name, route, session_id
                )
            except (
                ConnectionError,
                OSError,
                RuntimeError,
                TimeoutError,
                ValueError,
            ) as error:
                if CHANNEL_SESSION_ENDED in str(error):
                    raise
                ensure_active()
                route = self._channel_route(identifier, force_probe=True)
                route_state["route"] = route
                ensure_active()
                return self._open_routed_channel_session(
                    name, route, session_id
                )

    def _close_channel_session(
        self,
        identifier: str,
        name: str,
        route_state: dict,
        session_id: str,
    ) -> None:
        from adp_operator.c2c.protocol import read_json_response

        with route_state["lock"]:
            route = route_state["route"]
        try:
            with self.registry.open_connection(route[1], timeout=5) as connection:
                connection.settimeout(5)
                send_json(connection, {
                    "type": "channel_close",
                    "identifier": route[-1],
                    "channel": name,
                    "channel_session_id": session_id,
                    "route": route[1:],
                })
                response = read_json_response(connection, limit=1024 * 1024)
            if response.get("type") != "channel_close_ack":
                raise ConnectionError("通道会话清理响应无效")
        except (ConnectionError, OSError, RuntimeError, TimeoutError, ValueError):
            route = self._channel_route(identifier, force_probe=True)
            with route_state["lock"]:
                route_state["route"] = route
            with self.registry.open_connection(route[1], timeout=5) as connection:
                connection.settimeout(5)
                send_json(connection, {
                    "type": "channel_close",
                    "identifier": route[-1],
                    "channel": name,
                    "channel_session_id": session_id,
                    "route": route[1:],
                })
                read_json_response(connection, limit=1024 * 1024)

    def _remove_channel(self, name: str) -> None:
        with self._lock:
            proxy = self._proxies.pop(name, None)
            provider = self._providers.pop(name, None)
            if provider is not None:
                self._provider_channels.pop(provider, None)
            self._channel_details.pop(name, None)
            socket_env = self._socket_envs.pop(name, None)
            config_envs = self._config_envs.pop(name, set())
        if socket_env is not None:
            os.environ.pop(socket_env, None)
        for config_env in config_envs:
            os.environ.pop(config_env, None)
        if proxy is not None:
            proxy.close()

    def close(self) -> None:
        self.control_server.close()
        if self.control_thread is not threading.current_thread():
            self.control_thread.join()
        os.environ.pop("C2C_CHANNEL_CONTROL_SOCKET", None)
        if self._control_unix:
            try:
                self.control_path.unlink()
            except FileNotFoundError:
                pass
        with self._lock:
            names = list(self._proxies)
        for name in names:
            self._remove_channel(name)
        try:
            self.directory.rmdir()
        except (FileNotFoundError, OSError):
            pass


def request_local_channel(
    identifier: str,
    timeout: float | None = None,
) -> str:
    control_path = os.environ.get("C2C_CHANNEL_CONTROL_SOCKET")
    if not control_path:
        raise ConnectionError("当前进程未接入 C2C 通道管理器")
    if timeout is None:
        timeout = float(os.getenv(
            "C2C_CHANNEL_REQUEST_TIMEOUT",
            str(CHANNEL_REQUEST_TIMEOUT),
        ))
    if timeout <= 0:
        raise ValueError("通道申请超时必须大于 0")
    connection = connect_local_endpoint(control_path, timeout=timeout)
    try:
        send_json(connection, {"identifier": identifier})
        response = read_json_response_line(connection)
    finally:
        connection.close()
    if response.get("status") != "ok":
        raise ConnectionError(response.get("error", f"节点 {identifier} 通道申请失败"))
    socket_env = response.get("socket_env")
    path = response["path"]
    if isinstance(socket_env, str) and socket_env:
        os.environ[socket_env] = path
    environment = response.get("config", {})
    if not isinstance(environment, dict):
        raise ConnectionError(f"节点 {identifier} 返回了无效通道配置")
    os.environ.update({key: str(value) for key, value in environment.items()})
    return path


def open_tcp_channel(
    connection: socket.socket,
    message: dict,
    port: int,
) -> None:
    session_id = message.get("channel_session_id")
    channel_started = time.monotonic()
    if session_id is not None:
        if not isinstance(session_id, str) or not session_id:
            raise ValueError("channel_session_id 必须是非空字符串")
        session = _endpoint_channel_session(session_id, port)
        try:
            disconnected = session.attach(
                connection,
                acknowledge=lambda: send_json(connection, {
                    "type": "channel_ack",
                    "channel": message["channel"],
                    "channel_session_id": session_id,
                    "status": "ok",
                }),
            )
        except ChannelSessionBusyError:
            logging.warning(
                "[通道] 末端拒绝重复连接: session_id=%s port=%s reason=already_attached",
                session_id,
                port,
            )
            raise
        except BaseException:
            _discard_endpoint_channel_session(session_id, session, "relay_error")
            raise
        if disconnected != "left":
            _discard_endpoint_channel_session(session_id, session, disconnected)
        else:
            logging.info(
                "[通道] 末端连接断开: session_id=%s port=%s side=client "
                "elapsed=%.3fs",
                session_id,
                port,
                time.monotonic() - channel_started,
            )
        return
    upstream = socket.create_connection(("127.0.0.1", port), timeout=5)
    try:
        upstream.settimeout(None)
        send_json(connection, {
            "type": "channel_ack",
            "channel": message["channel"],
            "status": "ok",
        })
        relay_sockets(connection, upstream)
    finally:
        upstream.close()
        logging.info(
            "[通道] 普通末端连接关闭: channel=%s port=%s elapsed=%.3fs",
            message.get("channel"),
            port,
            time.monotonic() - channel_started,
        )


def request_channel(
    connection: socket.socket,
    identifier: str,
    channel: str,
    route: list[str] | None = None,
    session_id: str | None = None,
    request_id: str | None = None,
) -> None:
    request = {
        "type": "channel",
        "identifier": identifier,
        "channel": channel,
    }
    if route is not None:
        request["route"] = route
    if session_id is not None:
        request["channel_session_id"] = session_id
    if request_id is not None:
        request["request_id"] = request_id
    send_json(connection, request)
    response = read_json_response_line(connection)
    if response.get("type") != "channel_ack" or response.get("status") != "ok":
        raise ConnectionError(response.get("error", f"通道 {channel} 建立失败"))
    if (
        session_id is not None
        and response.get("channel_session_id") != session_id
    ):
        raise ConnectionError("通道会话响应不匹配")


class _EndpointChannelSession:
    def __init__(self, session_id: str, port: int) -> None:
        self.session_id = session_id
        self.port = port
        self.upstream = socket.create_connection(("127.0.0.1", port), timeout=5)
        self.upstream.settimeout(None)
        self.lock = threading.Lock()
        self.relay_lock = threading.Lock()
        self.attached = False
        self.last_detached = time.monotonic()
        self.closed = False
        self.created_at = time.monotonic()

    def attach(self, connection: socket.socket, acknowledge=None) -> str:
        if not self.relay_lock.acquire(blocking=False):
            raise ChannelSessionBusyError("通道末端会话已有活动连接")
        try:
            with self.lock:
                if self.closed:
                    raise ConnectionError("通道末端会话已关闭")
                self.attached = True
            try:
                if acknowledge is not None:
                    acknowledge()
                logging.info(
                    "[通道] 末端会话已连接: session_id=%s port=%s",
                    self.session_id,
                    self.port,
                )
                disconnected = _relay_until_disconnect(connection, self.upstream)
                logging.info(
                    "[通道] 末端会话已分离: session_id=%s port=%s side=%s "
                    "session_age=%.3fs",
                    self.session_id,
                    self.port,
                    disconnected,
                    time.monotonic() - self.created_at,
                )
                return disconnected
            finally:
                with self.lock:
                    self.attached = False
                    self.last_detached = time.monotonic()
        finally:
            self.relay_lock.release()

    def close(self) -> None:
        with self.lock:
            if self.closed:
                return
            self.closed = True
        try:
            self.upstream.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.upstream.close()


_endpoint_channel_sessions: dict[str, _EndpointChannelSession] = {}
_ended_channel_sessions: dict[str, float] = {}
_endpoint_channel_sessions_lock = threading.Lock()
_endpoint_channel_sweeper_started = False


def _reap_endpoint_channel_sessions() -> None:
    now = time.monotonic()
    expired = []
    with _endpoint_channel_sessions_lock:
        for session_id, ended_at in tuple(_ended_channel_sessions.items()):
            if now - ended_at > CHANNEL_SESSION_RETENTION:
                _ended_channel_sessions.pop(session_id, None)
        detached = sorted(
            (session.last_detached, session_id, session)
            for session_id, session in _endpoint_channel_sessions.items()
            if not session.attached
        )
        excess = max(0, len(detached) - MAX_DETACHED_CHANNEL_SESSIONS)
        for index, (last_detached, session_id, session) in enumerate(detached):
            if index >= excess and now - last_detached <= CHANNEL_SESSION_RETENTION:
                continue
            if _endpoint_channel_sessions.get(session_id) is session:
                _endpoint_channel_sessions.pop(session_id)
                expired.append(session)
        active = len(_endpoint_channel_sessions) - (len(detached) - len(expired))
        total = len(_endpoint_channel_sessions)
    for session in expired:
        session.close()
        logging.info(
            "[通道] 回收末端会话: session_id=%s port=%s reason=detached_expired",
            session.session_id,
            session.port,
        )
    if expired:
        logging.info(
            "[通道] 回收断线会话: closed=%s retained=%s active=%s",
            len(expired), total, active,
        )


def _sweep_endpoint_channel_sessions() -> None:
    while True:
        time.sleep(30)
        _reap_endpoint_channel_sessions()
        with _endpoint_channel_sessions_lock:
            total = len(_endpoint_channel_sessions)
            attached = sum(session.attached for session in _endpoint_channel_sessions.values())
        fd_directory = "/proc/self/fd" if os.path.isdir("/proc/self/fd") else "/dev/fd"
        try:
            descriptors = os.listdir(fd_directory)
            fd_count = len(descriptors)
            max_fd = max((int(fd) for fd in descriptors if fd.isdigit()), default=-1)
        except OSError:
            fd_count = max_fd = -1
        logging.info(
            "[通道] 末端会话资源: pid=%s fd_count=%s max_fd=%s "
            "sessions=%s attached=%s detached=%s",
            os.getpid(), fd_count, max_fd, total, attached, total - attached,
        )


def _endpoint_channel_session(session_id: str, port: int) -> _EndpointChannelSession:
    global _endpoint_channel_sweeper_started
    _reap_endpoint_channel_sessions()
    with _endpoint_channel_sessions_lock:
        if session_id in _ended_channel_sessions:
            raise ConnectionError(CHANNEL_SESSION_ENDED)
        session = _endpoint_channel_sessions.get(session_id)
        if session is not None and session.port != port:
            raise ConnectionError("通道末端会话端口不匹配")
    if session is None:
        candidate = _EndpointChannelSession(session_id, port)
        with _endpoint_channel_sessions_lock:
            session = _endpoint_channel_sessions.get(session_id)
            ended = session_id in _ended_channel_sessions
            if session is None and not ended:
                session = candidate
                _endpoint_channel_sessions[session_id] = session
        if session is not candidate:
            candidate.close()
        if ended:
            raise ConnectionError(CHANNEL_SESSION_ENDED)
        if session.port != port:
            raise ConnectionError("通道末端会话端口不匹配")
    with _endpoint_channel_sessions_lock:
        if not _endpoint_channel_sweeper_started:
            _endpoint_channel_sweeper_started = True
            threading.Thread(
                target=_sweep_endpoint_channel_sessions,
                name="c2c-channel-session-sweeper",
                daemon=True,
            ).start()
    return session


def close_endpoint_channel_session(session_id: str) -> bool:
    with _endpoint_channel_sessions_lock:
        _ended_channel_sessions[session_id] = time.monotonic()
        session = _endpoint_channel_sessions.pop(session_id, None)
    if session is None:
        logging.info(
            "[通道] 末端会话关闭请求: session_id=%s found=false",
            session_id,
        )
        return False
    session.close()
    logging.info(
        "[通道] 末端会话关闭请求: session_id=%s found=true port=%s",
        session_id,
        session.port,
    )
    return True


def _discard_endpoint_channel_session(
    session_id: str, session: _EndpointChannelSession, reason: str,
) -> None:
    with _endpoint_channel_sessions_lock:
        current = _endpoint_channel_sessions.get(session_id)
        if current is session:
            _endpoint_channel_sessions.pop(session_id)
        if current is None or current is session:
            _ended_channel_sessions[session_id] = time.monotonic()
    session.close()
    logging.info("[通道] 末端会话结束: session_id=%s reason=%s", session_id, reason)


def read_json_response_line(connection: socket.socket) -> dict:
    # Never use a disposable buffered reader on a socket that transitions to
    # raw relay: readline can prefetch the following request/binary payload.
    import json
    line = bytearray()
    while len(line) <= 1024 * 1024:
        chunk = connection.recv(1)
        if not chunk:
            raise ConnectionError("通道建立前连接已断开")
        if chunk == b"\n":
            response = json.loads(line)
            if not isinstance(response, dict):
                raise ValueError("通道响应必须是 JSON 对象")
            return response
        line.extend(chunk)
    raise ValueError("通道响应头不能超过 1MB")
