import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class RuntimeState:
    node_id: Optional[str] = None
    instance_id: Optional[str] = None
    operator_class: Optional[type] = None
    started_at: float = field(default_factory=time.time)
    broadcast_port: Optional[int] = None
    service_port: Optional[int] = None
    advertise_ip: Optional[str] = None
    identity_changed: threading.Event = field(default_factory=threading.Event)
    active_operator_online_event: threading.Event = field(
        default_factory=threading.Event
    )
    active_operator_offline_event: threading.Event = field(
        default_factory=threading.Event
    )
    _identity_lock: threading.Lock = field(default_factory=threading.Lock)
    parent_node_id: Optional[str] = None
    parent_instance_id: Optional[str] = None
    _business_connection: object = None
    _business_send_lock: threading.Lock = field(default_factory=threading.Lock)
    _parent_requests_lock: threading.Lock = field(default_factory=threading.Lock)
    _parent_requests: dict = field(default_factory=dict)
    business_shutdown_requested: bool = False
    observer_exempt: bool = False

    def __post_init__(self) -> None:
        self.active_operator_online_event.set()

    @property
    def listen_udp(self) -> bool:
        return getattr(self.operator_class, "listen_udp", True)

    @property
    def listen_tcp(self) -> bool:
        return getattr(self.operator_class, "listen_tcp", True)

    @property
    def handshake_controls(self) -> int:
        return (
            int(self.listen_udp)
            | (int(self.listen_tcp) << 1)
        )

    def identity(self) -> tuple[str, str]:
        with self._identity_lock:
            return self.node_id, self.instance_id

    def attach_parent(self, node_id: str, instance_id: str) -> None:
        with self._identity_lock:
            self.parent_node_id = node_id
            self.parent_instance_id = instance_id

    def attach_business_connection(self, connection) -> None:
        with self._identity_lock:
            self._business_connection = connection
            self.business_shutdown_requested = False
            self.active_operator_offline_event.clear()
            self.active_operator_online_event.set()

    def detach_business_connection(self, connection) -> None:
        with self._identity_lock:
            if self._business_connection is not connection:
                return
            self._business_connection = None
            self.active_operator_online_event.clear()
            self.active_operator_offline_event.set()
        with self._parent_requests_lock:
            requests = list(self._parent_requests.values())
            self._parent_requests.clear()
        for request in requests:
            request["response"] = {
                "status": "unavailable",
                "error": "Generation 与父层控制通道已断开",
            }
            request["event"].set()

    def send_business_message(self, connection, message: dict) -> None:
        from adp_operator.c2c.protocol import send_json

        with self._business_send_lock:
            with self._identity_lock:
                if self._business_connection is not connection:
                    raise ConnectionError("Generation 与父层控制通道已断开")
            send_json(connection, message)

    def request_parent(self, message: dict, timeout: float = 10) -> dict:
        with self._identity_lock:
            connection = self._business_connection
        if connection is None:
            raise ConnectionError("Generation 与父层控制通道尚未建立")
        request_id = uuid.uuid4().hex
        pending = {"event": threading.Event(), "response": None}
        with self._parent_requests_lock:
            self._parent_requests[request_id] = pending
        try:
            self.send_business_message(connection, {
                "type": "generation_parent_request",
                "session": True,
                "request_id": request_id,
                **message,
            })
            if not pending["event"].wait(timeout):
                raise TimeoutError(
                    f"等待父层控制响应超过 {timeout:g} 秒"
                )
            response = pending["response"]
            if not isinstance(response, dict):
                raise ConnectionError("父层控制响应无效")
            return response
        finally:
            with self._parent_requests_lock:
                self._parent_requests.pop(request_id, None)

    def publish_parent_event(self, envelope: dict) -> None:
        with self._identity_lock:
            connection = self._business_connection
        if connection is None:
            raise ConnectionError("Generation 与父层控制通道尚未建立")
        self.send_business_message(connection, {
            "type": "generation_parent_event",
            "session": True,
            "envelope": envelope,
        })

    def resolve_parent_request(self, message: dict) -> bool:
        request_id = message.get("request_id")
        if not isinstance(request_id, str) or not request_id:
            return False
        with self._parent_requests_lock:
            pending = self._parent_requests.get(request_id)
            if pending is None:
                return False
            pending["response"] = dict(message)
            pending["event"].set()
        return True

    def request_business_shutdown(self) -> None:
        with self._identity_lock:
            self.business_shutdown_requested = True
            self.active_operator_online_event.clear()
            self.active_operator_offline_event.set()

    def network_identity(self) -> tuple[str, str]:
        with self._identity_lock:
            return (
                self.parent_node_id or self.node_id,
                self.parent_instance_id or self.instance_id,
            )

