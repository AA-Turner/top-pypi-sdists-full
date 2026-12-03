import threading
import time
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
    business_shutdown_requested: bool = False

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

