import json
import ipaddress
import logging
import queue
import select
import socket
import threading
import uuid
from typing import Iterator

from adp_operator.c2c.protocol import client_handshake, read_json_request, send_json
from adp_operator.c2c.socket_channel import read_json_response_line, relay_sockets
from adp_operator.c2c.capabilities import (
    capability_executor,
    executor_has_capability,
)


HEARTBEAT_TIMEOUT = 15


class ReverseMultiplexer:
    def __init__(self, connection: socket.socket, local_service_port: int, peer: dict, dial=None):
        self.connection = connection
        self.local_service_port = local_service_port
        self.peer = peer
        self._closed = threading.Event()
        self._local_connections = set()
        self._local_lock = threading.Lock()
        self._dial = dial
        self._write_lock = threading.Lock()
        self._pending = {}
        self._pending_lock = threading.Lock()
        self._streams = {}
        self._stream_lock = threading.Lock()

    def open_socket(self) -> socket.socket:
        client, relay = socket.socketpair()
        threading.Thread(target=self._relay, args=(relay,), daemon=True).start()
        return client

    def open_stream(self) -> socket.socket:
        client, relay = socket.socketpair()
        token = uuid.uuid4().hex
        ready = threading.Event()
        with self._stream_lock:
            self._streams[token] = (relay, ready)
        try:
            self.send({
                "type": "reverse_stream_open",
                "token": token,
                "instance_id": self.peer["instance_id"],
            })
            if not ready.wait(5):
                raise TimeoutError("反向数据连接建立超时")
            return client
        except Exception:
            client.close()
            with self._stream_lock:
                pending = self._streams.pop(token, None)
            if pending is not None:
                pending[0].close()
            raise

    def accept_stream(self, token: str, connection: socket.socket) -> None:
        with self._stream_lock:
            pending = self._streams.pop(token, None)
        if pending is None:
            raise ConnectionError("反向数据连接令牌无效或已经过期")
        relay, ready = pending
        try:
            send_json(connection, {"type": "reverse_stream_attached", "status": "ok"})
            ready.set()
            relay_sockets(connection, relay)
        finally:
            relay.close()

    def open_channel(self, message: dict) -> socket.socket:
        connection = self.open_stream()
        try:
            send_json(connection, message)
            response = read_json_response_line(connection)
            if response.get("type") != "channel_ack" or response.get("status") != "ok":
                raise ConnectionError(response.get("error", "反向通道建立失败"))
            session_id = message.get("channel_session_id")
            if (
                session_id is not None
                and response.get("channel_session_id") != session_id
            ):
                raise ConnectionError("反向通道会话响应不匹配")
            return connection
        except Exception:
            connection.close()
            raise

    def _relay(self, connection: socket.socket) -> None:
        message = None
        stream = None
        try:
            message = read_json_request(connection, timeout=None)
            if message.get("session") is True:
                stream = self.open_stream()
                send_json(stream, message)
                relay_sockets(connection, stream)
                return
            for response in self.request(message):
                send_json(connection, response)
        except RuntimeError as error:
            logging.warning(
                "[反向连接] 请求转发失败 type=%s: %s",
                message.get("type") if message else "unknown", error,
            )
        except (ConnectionError, OSError):
            # 请求方已离开；本次请求结束，不影响反向主连接。
            pass
        finally:
            if stream is not None:
                stream.close()
            connection.close()

    def request(self, message: dict) -> Iterator[dict]:
        request_id = uuid.uuid4().hex
        responses = queue.Queue()
        with self._pending_lock:
            self._pending[request_id] = responses
        try:
            self.send({
                "type": "reverse_request",
                "request_id": request_id,
                "message": message,
            })
            while True:
                response = responses.get()
                if isinstance(response, BaseException):
                    raise response
                if response["type"] == "reverse_error":
                    raise RuntimeError(response["error"])
                if response["done"]:
                    return
                yield response["message"]
        finally:
            with self._pending_lock:
                self._pending.pop(request_id, None)

    def handle_message(self, message: dict) -> bool:
        if self._closed.is_set():
            return False
        message_type = message.get("type")
        if message_type == "reverse_request":
            threading.Thread(
                target=self._handle_request,
                args=(message,),
                daemon=True,
            ).start()
            return True
        if message_type == "reverse_stream_open":
            threading.Thread(
                target=self._handle_stream,
                args=(message,),
                daemon=True,
            ).start()
            return True
        if message_type not in ("reverse_response", "reverse_error"):
            return False
        with self._pending_lock:
            responses = self._pending.get(message.get("request_id"))
        if responses is not None:
            responses.put(message)
        return True

    def _handle_stream(self, message: dict) -> None:
        outbound = None
        local = None
        try:
            gateway_host, gateway_port = self.connection.getpeername()[:2]
            outbound = (
                self._dial(5) if self._dial is not None
                else socket.create_connection((gateway_host, gateway_port), timeout=5)
            )
            client_handshake(outbound, message["instance_id"], 5)
            send_json(outbound, {
                "type": "reverse_stream_attach",
                "token": message["token"],
            })
            attached = read_json_response_line(outbound)
            if attached.get("type") != "reverse_stream_attached":
                raise ConnectionError(attached.get("error", "反向数据连接绑定失败"))
            local = socket.create_connection(
                ("127.0.0.1", self.local_service_port), timeout=5
            )
            client_handshake(local, self.peer["instance_id"], 5)
            outbound.settimeout(None)
            local.settimeout(None)
            relay_sockets(outbound, local)
        except Exception as error:
            if not self._closed.is_set():
                logging.error("[反向连接] 数据连接建立失败: %s", error)
        finally:
            if outbound is not None:
                outbound.close()
            if local is not None:
                local.close()

    def _handle_request(self, envelope: dict) -> None:
        request_id = envelope["request_id"]
        stage = "connect_local"
        try:
            with socket.create_connection(
                ("127.0.0.1", self.local_service_port), timeout=5
            ) as local:
                with self._local_lock:
                    if self._closed.is_set():
                        return
                    self._local_connections.add(local)
                local.settimeout(None)
                stage = "handshake_local"
                client_handshake(
                    local,
                    self.peer["instance_id"],
                )
                stage = "send_local"
                # A reverse_request carries one request, not a TCP session.
                send_json(local, {**envelope["message"], "session": False})
                buffer = bytearray()
                stage = "read_local"
                while True:
                    chunk = local.recv(65536)
                    if not chunk:
                        break
                    buffer.extend(chunk)
                    while b"\n" in buffer:
                        line, _, buffer = buffer.partition(b"\n")
                        if line:
                            stage = "send_response"
                            self.send({
                                "type": "reverse_response",
                                "request_id": request_id,
                                "done": False,
                                "message": json.loads(line),
                            })
                            stage = "read_local"
                if buffer:
                    stage = "send_response"
                    self.send({
                        "type": "reverse_response",
                        "request_id": request_id,
                        "done": False,
                        "message": json.loads(buffer),
                    })
            stage = "send_done"
            self.send({
                "type": "reverse_response",
                "request_id": request_id,
                "done": True,
            })
        except Exception as error:
            if self._closed.is_set():
                return
            logging.warning(
                "[反向连接] 本地请求失败 type=%s stage=%s: %s",
                envelope["message"].get("type"), stage, error,
            )
            try:
                self.send({
                    "type": "reverse_error",
                    "request_id": request_id,
                    "done": True,
                    "error": str(error),
                })
            except OSError:
                pass
        finally:
            with self._local_lock:
                if "local" in locals():
                    self._local_connections.discard(local)

    def send(self, message: dict) -> None:
        with self._write_lock:
            if self._closed.is_set():
                raise ConnectionError("反向连接已关闭")
            send_json(self.connection, message)

    def close(self) -> None:
        if self._closed.is_set():
            return
        self._closed.set()
        with self._local_lock:
            local_connections = tuple(self._local_connections)
        for local in local_connections:
            try:
                local.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            local.close()
        try:
            self.connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.connection.close()
        with self._stream_lock:
            streams = list(self._streams.values())
            self._streams.clear()
        for relay, ready in streams:
            relay.close()
            ready.set()
        error = ConnectionError("反向连接已断开")
        with self._pending_lock:
            pending = list(self._pending.values())
        for responses in pending:
            responses.put(error)


class ReverseConnection:
    def __init__(
        self,
        connection: socket.socket,
        service_port: int,
        peer: dict,
        dial=None,
    ):
        self.connection = connection
        self.multiplexer = ReverseMultiplexer(
            connection, service_port, peer, dial=dial
        )
        self._closed = threading.Event()

    def open_socket(self) -> socket.socket:
        return self.multiplexer.open_socket()

    def open_stream(self) -> socket.socket:
        return self.multiplexer.open_stream()

    def accept_stream(self, token: str, connection: socket.socket) -> None:
        self.multiplexer.accept_stream(token, connection)

    def open_channel(self, message: dict) -> socket.socket:
        return self.multiplexer.open_channel(message)

    def serve(self, on_heartbeat=None) -> None:
        buffer = bytearray()
        while not self._closed.is_set():
            try:
                readable, _, _ = select.select(
                    [self.connection], [], [], HEARTBEAT_TIMEOUT
                )
            except OSError:
                if self._closed.is_set():
                    return
                raise
            if not readable:
                raise ConnectionError("反向连接心跳超时")
            try:
                chunk = self.connection.recv(65536)
            except OSError:
                if self._closed.is_set():
                    return
                raise
            if not chunk:
                return
            buffer.extend(chunk)
            while b"\n" in buffer:
                line, _, buffer = buffer.partition(b"\n")
                if not line:
                    continue
                message = json.loads(line)
                if message["type"] == "heartbeat":
                    if on_heartbeat is not None:
                        on_heartbeat(message)
                    else:
                        self.multiplexer.send({"type": "heartbeat_ack"})
                    continue
                self.multiplexer.handle_message(message)

    def send(self, message: dict) -> None:
        self.multiplexer.send(message)

    def close(self) -> None:
        if self._closed.is_set():
            return
        self._closed.set()
        self.multiplexer.close()


def handle_reverse_join(
    connection,
    address,
    message,
    node_id,
    instance_id,
    registry,
    service_port,
    executor,
    peer_handshake,
    stop_event,
) -> None:
    peer_id = message["node_id"]
    bridge_executor = capability_executor(executor, "bridge")
    connection_mode = message.get("connection_mode", "reverse")
    if connection_mode not in {"direct", "reverse"}:
        raise ValueError("Bridge connection_mode 无效")
    direct_probe = message.get("direct_probe")
    direct = None
    if (
        isinstance(direct_probe, dict)
        and isinstance(direct_probe.get("host"), str)
        and isinstance(direct_probe.get("port"), int)
        and isinstance(direct_probe.get("ingress_port"), int)
        and isinstance(direct_probe.get("token"), str)
        and executor_has_capability(executor, "bridge")
    ):
        try:
            ipaddress.IPv4Address(direct_probe["host"])
            if not 1 <= direct_probe["port"] <= 65535:
                raise ValueError("direct_probe port 无效")
            if not 1 <= direct_probe["ingress_port"] <= 65535:
                raise ValueError("direct_probe ingress_port 无效")
            if not direct_probe["token"]:
                raise ValueError("direct_probe token 为空")
            from adp_operator.operators.c2c_bridge_node import DirectBridgeTransport

            direct = DirectBridgeTransport(
                target=(direct_probe["host"], direct_probe["port"]),
                remote_ingress_port=direct_probe["ingress_port"],
                method=bridge_executor.current_operator_class.ss_method,
                password=bridge_executor.current_operator_class.ss_password,
                state=registry.state,
                registry=registry,
                peer_id=peer_id,
                instance_id=message.get("instance_id"),
                stop_event=stop_event,
            )
            direct.probe(direct_probe["token"], peer_id)
        except (ConnectionError, OSError, RuntimeError, ValueError) as error:
            if direct is not None:
                direct.close()
            direct = None
            logging.info("[桥接] direct 探测失败，启动模式固定为 reverse: %s", error)

    if direct is not None:
        peer = {
            "ip": direct_probe["host"],
            "port": message.get("service_port"),
            "broadcast_port": 0,
            "operator_name": message["operator_name"],
            "instance_id": message.get("instance_id"),
            "last_seen": float("inf"),
            "reverse": False,
            "bridge_gateway": True,
            "via": None,
        }
        for field in ("parent_node_id", "parent_instance_id"):
            if message.get(field):
                peer[field] = message[field]
        if isinstance(message.get("parent_info"), dict):
            peer["parent_info"] = message["parent_info"]
        if "channels" in message:
            peer["channels"] = message["channels"]
        if "operator_info" in message:
            peer["operator_info"] = message["operator_info"]
        try:
            registry.register_reverse(peer_id, direct, peer)
            registry.update_bridge_catalog(peer_id, message.get("services"))
            acknowledgement = {
                "type": "join_ack",
                "node_id": node_id,
                "instance_id": instance_id,
                "operator_name": bridge_executor.operator_name,
                "service_port": service_port,
                "services": registry.bridge_export_catalog(),
                "connection_mode": "direct",
                "parent_node_id": registry.state.parent_node_id,
                "parent_instance_id": registry.state.parent_instance_id,
                "parent_info": registry.get(
                    registry.state.parent_instance_id
                ),
            }
            acknowledgement.update(bridge_executor.get_runtime_info())
            send_json(connection, acknowledgement)
            direct.start()
            logging.info(
                "[桥接] 启动探测选择 direct: %s @ %s:%s",
                peer_id, direct_probe["host"], direct_probe["port"],
            )
            return
        except Exception:
            registry.unregister_reverse(peer_id, direct)
            direct.close()
            raise

    dial = None
    if connection_mode == "direct":
        if not executor_has_capability(executor, "bridge"):
            raise ValueError("只有 Bridge 节点接受 direct join")
        dial = lambda timeout: socket.create_connection(
            ("127.0.0.1", bridge_executor.current_operator_class.ss_local_port),
            timeout=timeout,
        )
    reverse = ReverseConnection(
        connection,
        service_port,
        peer_handshake,
        dial=dial,
    )
    peer = {
        "ip": address[0],
        "port": message.get("service_port"),
        "broadcast_port": 0,
        "operator_name": message["operator_name"],
        "instance_id": message.get("instance_id"),
        "last_seen": float("inf"),
        "reverse": connection_mode == "reverse",
        "bridge_gateway": connection_mode == "direct",
        "via": None,
    }
    for field in ("parent_node_id", "parent_instance_id"):
        if message.get(field):
            peer[field] = message[field]
    if isinstance(message.get("parent_info"), dict):
        peer["parent_info"] = message["parent_info"]
    if "last_active_at" in message:
        peer["last_active_at"] = message["last_active_at"]
    if "channels" in message:
        peer["channels"] = message["channels"]
    if "operator_info" in message:
        peer["operator_info"] = message["operator_info"]
    registry.register_reverse(peer_id, reverse, peer)
    try:
        registry.update_bridge_catalog(peer_id, message.get("services"))
        acknowledgement = {
            "type": "join_ack",
            "node_id": node_id,
            "instance_id": instance_id,
            "operator_name": executor.operator_name if executor else None,
            "service_port": service_port,
            "services": registry.bridge_export_catalog(),
            "connection_mode": connection_mode,
            "parent_node_id": registry.state.parent_node_id,
            "parent_instance_id": registry.state.parent_instance_id,
            "parent_info": registry.get(
                registry.state.parent_instance_id
            ),
        }
        if executor is not None:
            acknowledgement.update(executor.get_runtime_info())
        reverse.send(acknowledgement)
        if connection_mode == "direct":
            logging.info("[直连] Bridge 复用连接已接入: %s", peer_id)
        def handle_heartbeat(heartbeat: dict) -> None:
            registry.update_bridge_catalog(peer_id, heartbeat.get("services"))
            reverse.send({
                "type": "heartbeat_ack",
                "services": registry.bridge_export_catalog(),
            })
        reverse.serve(handle_heartbeat)
    finally:
        registry.unregister_reverse(peer_id, reverse)
        reverse.close()
