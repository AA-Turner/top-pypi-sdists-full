import json
import selectors
import socket
import threading
from typing import Any, Callable, Optional

from adp_operator.c2c.config import MAX_REQUEST_SIZE


C2C_HANDSHAKE_SIZE = 64
C2C_HANDSHAKE_VERSION = 1


def _handshake_field(value: str, size: int) -> bytes:
    data = value.encode("utf-8")[:size]
    return data.ljust(size, b"\x00")


def make_handshake(node) -> bytes:
    if isinstance(node, str):
        instance_id = node
        controls = 0
    else:
        _, instance_id = node.identity()
        controls = node.handshake_controls
    if controls & 0b11111000:
        raise ValueError("C2C 握手控制区格式错误")
    return b"".join((
        b"ADP",
        C2C_HANDSHAKE_VERSION.to_bytes(2, "big"),
        _handshake_field(instance_id, 32),
        bytes((controls,)),
        b"\x00" * 26,
    ))


def _read_handshake(connection: socket.socket) -> dict[str, Any]:
    packet = bytearray()
    while len(packet) < C2C_HANDSHAKE_SIZE:
        chunk = connection.recv(C2C_HANDSHAKE_SIZE - len(packet))
        if not chunk:
            raise ConnectionError("C2C 握手包接收不完整")
        packet.extend(chunk)
    if bytes(packet[:3]) != b"ADP":
        raise ValueError("C2C 握手标识错误")
    version = int.from_bytes(packet[3:5], "big")
    controls = packet[37]
    if controls & 0b11111000:
        raise ValueError("C2C 握手控制区格式错误")
    if any(packet[38:]):
        raise ValueError("C2C 握手保留区格式错误")
    instance_field = bytes(packet[5:37])
    instance_id = instance_field.rstrip(b"\x00").decode("utf-8")
    if not instance_id:
        raise ValueError("C2C 握手缺少 instance_id")
    if instance_field != _handshake_field(instance_id, 32):
        raise ValueError("C2C 握手 instance_id 填充错误")
    return {
        "version": version,
        "instance_id": instance_id,
        "listen_udp": bool(controls & 0b00000001),
        "listen_tcp": bool(controls & 0b00000010),
    }


def client_handshake(
    connection: socket.socket,
    node,
    timeout: float = 10,
) -> dict[str, Any]:
    previous_timeout = connection.gettimeout()
    try:
        connection.settimeout(timeout)
        connection.sendall(make_handshake(node))
        try:
            peer = _read_handshake(connection)
        except TimeoutError as error:
            raise ConnectionError(
                "C2C 握手响应超时：请检查目标可达性、隧道转发和对端协议"
            ) from error
        except ConnectionError as error:
            raise ConnectionError(
                "连接在 C2C 握手完成前关闭：请检查隧道目标、对端服务和协议"
            ) from error
        if peer["version"] < C2C_HANDSHAKE_VERSION:
            raise ConnectionError(
                f"目标 C2C 协议版本 {peer['version']} 低于当前版本 "
                f"{C2C_HANDSHAKE_VERSION}"
            )
        return peer
    except Exception:
        try:
            connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        connection.close()
        raise
    finally:
        if connection.fileno() != -1:
            connection.settimeout(previous_timeout)


def server_handshake(
    connection: socket.socket,
    node,
    timeout: float = 10,
) -> dict[str, Any]:
    previous_timeout = connection.gettimeout()
    try:
        connection.settimeout(timeout)
        peer = _read_handshake(connection)
        connection.sendall(make_handshake(node))
        return peer
    except Exception:
        try:
            connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        connection.close()
        raise
    finally:
        if connection.fileno() != -1:
            connection.settimeout(previous_timeout)


def make_run_event(message: dict, event_type: str, status: str, **fields) -> dict:
    event = {"type": event_type, "status": status, **fields}
    request_id = message.get("request_id")
    if isinstance(request_id, str) and request_id:
        event["request_id"] = request_id
    if event_type == "run_error":
        operator_name = message.get("operator_name")
        if isinstance(operator_name, str) and operator_name:
            event["operator_name"] = operator_name
    event_params = message.get("event_params")
    if isinstance(event_params, dict):
        event["event_params"] = dict(event_params)
    return event


def wait_readable(connection: socket.socket, timeout: float | None) -> bool:
    with selectors.DefaultSelector() as selector:
        selector.register(connection, selectors.EVENT_READ)
        return bool(selector.select(timeout))


def connection_closed(connection: socket.socket) -> bool:
    """Probe disconnects even when an operator does not produce logs."""
    try:
        return wait_readable(connection, 0) and not connection.recv(1, socket.MSG_PEEK)
    except (OSError, ValueError):
        return True


def read_json_request(connection: socket.socket, timeout: Optional[float] = 10) -> dict[str, Any]:
    data = bytearray()
    connection.settimeout(timeout)
    while True:
        chunk = connection.recv(4096)
        if not chunk:
            raise ConnectionError("客户端在请求完成前断开连接")
        data.extend(chunk)
        if len(data) > MAX_REQUEST_SIZE:
            raise ValueError("请求不能超过 1MB")
        try:
            message = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
        if not isinstance(message, dict):
            raise ValueError("请求必须是 JSON 对象")
        connection.settimeout(None)
        return message


def read_json_response(connection: socket.socket, limit: Optional[int] = None) -> dict[str, Any]:
    data = bytearray()
    while limit is None or len(data) < limit:
        size = 4096 if limit is None else min(4096, limit - len(data))
        chunk = connection.recv(size)
        if not chunk:
            break
        data.extend(chunk)
    response = json.loads(data.decode("utf-8"))
    if not isinstance(response, dict):
        raise ValueError("响应必须是 JSON 对象")
    return response


def send_json(connection: socket.socket, message: dict[str, Any], newline: bool = True) -> None:
    suffix = "\n" if newline else ""
    payload = (json.dumps(message, ensure_ascii=False, default=str) + suffix).encode("utf-8")
    connection.sendall(payload)


class EventSender:
    def __init__(
        self,
        connection: Optional[socket.socket],
        node_id: str,
        pipeline_id: Optional[str] = None,
        publish_event=None,
        send_response: Optional[Callable[[dict[str, Any]], None]] = None,
        operator_name: Optional[str] = None,
    ):
        self.connection = connection
        self.node_id = node_id
        self.pipeline_id = pipeline_id
        self.publish_event = publish_event
        self.send_response = send_response
        self.operator_name = operator_name
        self._lock = threading.Lock()

    def send(self, event: dict[str, Any]) -> None:
        payload = self._payload(event)
        with self._lock:
            if self.send_response is not None:
                self.send_response(payload)
            elif self.connection is not None:
                send_json(self.connection, payload, newline=True)
            else:
                raise RuntimeError("事件发送器缺少响应出口")
        self._publish(payload)

    def publish(self, event: dict[str, Any]) -> None:
        self._publish(self._payload(event))

    def _publish(self, payload: dict[str, Any]) -> None:
        if (
            payload.get("type") not in {"log", "run_result"}
            and self.publish_event is not None
        ):
            self.publish_event(payload)

    def _payload(self, event: dict[str, Any]) -> dict[str, Any]:
        payload = dict(event)
        payload["node_id"] = self.node_id
        if self.operator_name is not None:
            payload["operator_name"] = self.operator_name
        if self.pipeline_id is not None:
            payload["pipeline_id"] = self.pipeline_id
        return payload

