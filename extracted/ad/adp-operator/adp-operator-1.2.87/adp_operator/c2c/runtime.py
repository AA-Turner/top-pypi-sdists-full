from adp_operator.c2c.dependent import C2CDependent
import logging
import os
import signal
import socket
import threading
import uuid
from typing import Optional

from adp_operator.c2c.config import (
    BROADCAST_BASE_PORT,
    BROADCAST_PORT_RANGE,
    PEER_TTL,
    SERVICE_BASE_PORT,
    SERVICE_PORT_RANGE,
)
from adp_operator.c2c.discovery import (
    announce_leave,
    broadcast_announce,
    expire_peers,
    listen_broadcast,
)
from adp_operator.c2c.event_bus import EventBus
from adp_operator.c2c.operator_executor import OperatorExecutor
from adp_operator.c2c.peer_registry import PeerRegistry
from adp_operator.c2c.protocol import send_json
from adp_operator.c2c.state import RuntimeState
from adp_operator.c2c.tcp_server import start_tcp_server
from adp_operator.c2c.routing import RequestTracker
from adp_operator.c2c.socket_channel import (
    ChannelManager,
    read_json_response_line,
)
from adp_operator.c2c.node_context import C2CNodeContext
from adp_operator.c2c.liveness import LivenessMonitor
from adp_operator.c2c.operator_registry import OperatorRegistry



def bind_port_exclusive(
    base_port: int,
    port_range: int,
    socket_type: int,
    host: str = "",
):
    for offset in range(port_range):
        candidate = socket.socket(socket.AF_INET, socket_type)
        try:
            port = base_port + offset
            candidate.bind((host, port))
            return candidate, port
        except OSError:
            candidate.close()
    raise RuntimeError(f"端口 {base_port}~{base_port + port_range - 1} 全部被占用")


def create_broadcast_send_socket() -> socket.socket:
    send_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    send_socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    return send_socket


class C2CNodeRuntime(C2CDependent):
    """Own the C2C sockets and background threads for one node."""

    operator_name = None
    manage_liveness = True
    bind_host = ""

    @property
    def runtime_info(self) -> dict:
        return {}

    @property
    def operator_info(self) -> dict:
        return {}

    def __init__(
        self,
        node_id: str,
        network: Optional[str] = None,
        executor: Optional[OperatorExecutor] = None,
    ) -> None:
        self._node_id = node_id
        self.instance_id = uuid.uuid4().hex
        self.network = network
        self.executor = executor
        if executor is not None and not getattr(executor, "instance_id", None):
            executor.instance_id = uuid.uuid5(
                uuid.NAMESPACE_OID,
                f"{self.instance_id}:{executor.operator_name}",
            ).hex
        self.operator_registry = OperatorRegistry(
            (executor,) if executor is not None else ()
        )
        operator_class = getattr(self, "operator_class", None)
        self.state = RuntimeState(
            node_id=node_id,
            instance_id=self.instance_id,
            operator_class=operator_class,
        )
        self.active_operator_online_event = (
            self.state.active_operator_online_event
        )
        self.active_operator_offline_event = (
            self.state.active_operator_offline_event
        )
        self.registry = PeerRegistry(PEER_TTL, self.state)
        self.registry.operator_registry = self.operator_registry
        self.request_tracker = RequestTracker(PEER_TTL)
        self.stop_event = threading.Event()
        self._invalid_generation_routes = set()
        self._invalid_generation_routes_lock = threading.Lock()
        self._provided_virtual_nodes: dict[str, dict] = {}
        self._provided_virtual_nodes_lock = threading.Lock()
        self._init_dependencies(getattr(operator_class, "dependent", ()))
        if executor is not None:
            if not getattr(executor, "remote_endpoint", False):
                executor.missing_dependencies = self.missing_dependencies
            executor.resolve_missing_dependencies = (
                self._resolve_missing_dependencies
            )
            executor.tcp_neighbors = lambda: list(self.registry.tcp_neighbors)
            executor.bridge_neighbors = self.registry.bridge_neighbors
            self.registry.local_operator_info = self.operator_registry.get_extra_info
            self.registry.local_runtime_info = self.operator_registry.get_runtime_info
            executor.execution_c2c_host = "127.0.0.1"
            executor.execution_c2c_state = self.state
        self.channel_manager = ChannelManager(
            self.node_id, self.registry, self.stop_event, self.state,
            self.request_tracker,
        )
        self.event_bus = EventBus(
            self.node_id, self.registry, self.state
        )
        self.event_bus.add_listener(
            self._replay_virtual_nodes_on_observer_edge
        )
        self.liveness = (
            LivenessMonitor(
                self.registry, self.state, self.event_bus, self.stop_event
            )
            if self.manage_liveness else None
        )
        if executor is not None:
            executor.c2c_context = C2CNodeContext(self)
        self.registry.add_listener(self._handle_peer_change)
        self.threads: list[threading.Thread] = []
        self.client_threads: set[threading.Thread] = set()
        self.connections: set[socket.socket] = set()
        self.clients_lock = threading.Lock()
        self._lifecycle_lock = threading.Lock()
        self._started = False
        self._stopped = False
        self.receive_socket: Optional[socket.socket] = None
        self.server: Optional[socket.socket] = None
        self.send_socket: Optional[socket.socket] = None

    @property
    def node_id(self) -> str:
        state = getattr(self, "state", None)
        if state is not None:
            return state.identity()[0]
        return self._node_id

    def _handle_peer_change(self, peer_id, peer, previous, reason=None) -> None:
        return

    def start(self, blocking: bool = True) -> None:
        with self._lifecycle_lock:
            if self._started or self._stopped:
                raise RuntimeError("C2C 节点运行时不能重复启动")
            self._started = True
            try:
                self._start_threads()
                self._after_start()
            except Exception:
                self.stop_event.set()
                self.channel_manager.close()
                self.event_bus.stop()
                for sock in (
                    self.send_socket,
                    self.receive_socket,
                    self.server,
                ):
                    if sock is not None:
                        sock.close()
                for thread in self.threads:
                    if thread.ident is not None:
                        thread.join()
                self.operator_registry.stop()
                self._stopped = True
                raise
        if not blocking:
            return
        previous_handler = None
        if threading.current_thread() is threading.main_thread():
            previous_handler = signal.getsignal(signal.SIGTERM)
            signal.signal(signal.SIGTERM, lambda signum, frame: self.stop_event.set())
        try:
            self.stop_event.wait()
        except KeyboardInterrupt:
            pass
        finally:
            self.stop()
            if previous_handler is not None:
                signal.signal(signal.SIGTERM, previous_handler)

    def _after_start(self) -> None:
        pass

    def _start_threads(self) -> None:
        dependency_stop_thread = threading.Thread(
            target=self._wake_dependencies_on_stop, daemon=True,
            name=f"c2c-{self.node_id}-dependency-stop",
        )
        dependency_stop_thread.start()
        self.threads.append(dependency_stop_thread)
        logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
        generation_runtime = getattr(self, "runtime_layer", None) == "generation"
        logging.info("%s", "=" * 50)
        logging.info(
            "  %s",
            "C2C Generation Runtime" if generation_runtime else "C2C Client v7",
        )
        logging.info("  Node ID: %s", self.node_id)
        if generation_runtime:
            logging.info("  Generation Instance: %s", self.instance_id)
            logging.info("  Generation PID: %s", os.getpid())
            logging.info(
                "  Parent Instance: %s", self.state.parent_instance_id,
            )
        logging.info("  Network: %s", self.network or "默认")
        logging.info("%s", "=" * 50)
        if self.state.listen_udp:
            self.receive_socket, self.state.broadcast_port = bind_port_exclusive(
                BROADCAST_BASE_PORT, BROADCAST_PORT_RANGE, socket.SOCK_DGRAM,
                self.bind_host,
            )
            logging.info("[端口] 广播接收端口: %s (独占)", self.state.broadcast_port)
        if self.state.listen_tcp:
            self.server, self.state.service_port = bind_port_exclusive(
                SERVICE_BASE_PORT, SERVICE_PORT_RANGE, socket.SOCK_STREAM,
                self.bind_host,
            )
            self.server.listen(5)
            logging.info(
                "%s: %s",
                "[Generation] 本地业务端口"
                if generation_runtime else "[服务] TCP 业务端口",
                self.state.service_port,
            )
        if self.state.listen_udp:
            self.send_socket = create_broadcast_send_socket()
            self.registry.discovery_socket = self.send_socket
        self.threads = [threading.Thread(
            target=expire_peers,
            args=(self.registry, self.stop_event),
            daemon=True,
        )]
        if self.receive_socket is not None:
            self.threads.extend((
                threading.Thread(
                    target=listen_broadcast,
                    args=(
                        self.node_id, self.instance_id, self.receive_socket,
                        self.registry, self.state, self.stop_event, self.operator_registry,
                        self.event_bus,
                    ),
                    daemon=True,
                ),
                threading.Thread(
                    target=broadcast_announce,
                    args=(
                        self.node_id, self.instance_id, self.network,
                        self.send_socket, self.stop_event, self.operator_name,
                        self.state, self.operator_registry, self.registry,
                    ),
                    daemon=True,
                ),
            ))
        if self.server is not None:
            self.threads.append(threading.Thread(
                target=start_tcp_server,
                args=(
                    self.node_id, self.instance_id, self.server, self.registry, self.state, self.operator_registry,
                    self.request_tracker, self.stop_event, self.client_threads,
                    self.connections, self.clients_lock,
                    self.event_bus,
                    self.liveness,
                ),
                daemon=True,
            ))
        if self.liveness is not None:
            self.threads.append(threading.Thread(
                target=self.liveness.run,
                name=f"c2c-{self.node_id}-liveness",
                daemon=True,
            ))
        for thread in self.threads:
            thread.start()

    def stop(self) -> None:
        with self._lifecycle_lock:
            if self._stopped:
                return
            self._stopped = True
            self.stop_event.set()
            self.channel_manager.close()
            self.event_bus.stop()
            if self.server is not None:
                self.server.close()
            if self.receive_socket is not None:
                self.receive_socket.close()
        for thread in self.threads:
            if thread is not threading.current_thread():
                thread.join()
        self.operator_registry.stop()
        with self.clients_lock:
            connections = list(self.connections)
            client_threads = list(self.client_threads)
        for connection in connections:
            try:
                connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            connection.close()
        for thread in client_threads:
            if thread is not threading.current_thread():
                thread.join()
        if self.send_socket is not None:
            announce_leave(self.node_id, self.send_socket, self.registry, self.state)
            self.send_socket.close()

    def add_event_listener(self, listener) -> None:
        self.event_bus.add_listener(listener)

    def register_virtual_node(self, node: dict) -> None:
        self._update_parent_virtual_node(node=node)
        instance_id = node.get("instance_id")
        if not isinstance(instance_id, str) or not instance_id:
            raise ValueError("虚拟节点 instance_id 必须是非空字符串")
        with self._provided_virtual_nodes_lock:
            event_type = (
                "node_updated"
                if instance_id in self._provided_virtual_nodes
                else "node_discovered"
            )
            self._provided_virtual_nodes[instance_id] = dict(node)
        self.event_bus.publish({
            "type": event_type,
            "node": self._virtual_node_event(node),
        })

    def unregister_virtual_node(self, instance_id: str) -> None:
        self._update_parent_virtual_node(instance_id=instance_id)
        with self._provided_virtual_nodes_lock:
            node = self._provided_virtual_nodes.pop(instance_id, None)
        if node is not None:
            self.event_bus.publish({
                "type": "node_removed",
                "node": {
                    **self._virtual_node_event(node),
                    "status": "offline",
                },
            })

    def _virtual_node_event(self, node: dict) -> dict:
        return {
            **node,
            "via": self.state.parent_instance_id,
            "scope": "virtual_node",
            "status": "online",
        }

    def _replay_virtual_nodes_on_observer_edge(self, envelope: dict) -> None:
        event = envelope.get("event") or {}
        if (
            event.get("type") != "observer_edge_changed"
            or event.get("action") != "connected"
        ):
            return
        parent_instance_id = self.state.parent_instance_id
        if not parent_instance_id or parent_instance_id not in {
            (event.get("source") or {}).get("instance_id"),
            (event.get("target") or {}).get("instance_id"),
        }:
            return
        with self._provided_virtual_nodes_lock:
            nodes = [
                dict(node)
                for node in self._provided_virtual_nodes.values()
            ]
        for node in nodes:
            self.event_bus.publish({
                "type": "node_discovered",
                "node": self._virtual_node_event(node),
            })

    def _update_parent_virtual_node(
        self,
        *,
        node: Optional[dict] = None,
        instance_id: Optional[str] = None,
    ) -> None:
        parent_instance_id = self.state.parent_instance_id
        if not parent_instance_id:
            raise RuntimeError("只有业务 Generation 可以向父层更新虚拟节点")
        if node is None and not instance_id:
            raise ValueError("删除虚拟节点必须提供 instance_id")
        with self.registry.open_connection(
            parent_instance_id, timeout=5
        ) as connection:
            message = {
                "type": "virtual_node_update",
                "node": node,
            }
            if node is None:
                message["instance_id"] = instance_id
            send_json(connection, message)
            response = read_json_response_line(connection)
        if (
            response.get("type") != "virtual_node_update_ack"
            or response.get("status") != "ok"
        ):
            raise RuntimeError(
                response.get("error", "父层更新虚拟节点失败")
            )

    def invalidate_generation_route(self, route) -> None:
        with self._invalid_generation_routes_lock:
            self._invalid_generation_routes.add(tuple(route))

    def generation_route_invalid(self, route) -> bool:
        with self._invalid_generation_routes_lock:
            candidate = tuple(route)
            return any(
                len(stale) <= len(candidate)
                and candidate[-len(stale):] == stale
                for stale in self._invalid_generation_routes
            )

    def _resolve_missing_dependencies(self, dependencies) -> list[str]:
        available = {
            peer.get("operator_name")
            for peer in self.registry.services().values()
            if peer.get("dependency_ready", True)
            and peer.get("business_status") in {None, "online"}
        }
        local = {
            name
            for name, executor in self.operator_registry.executors_by_name.items()
            if (
                not getattr(executor, "remote_endpoint", False)
                or getattr(executor, "business_online", False)
            )
        }
        return [
            name for name in dependencies
            if name not in available
            and name not in local
            and not self._dependency_reachable(name)
        ]

    def register_operator(self, executor) -> None:
        if not getattr(executor, "instance_id", None):
            executor.instance_id = uuid.uuid5(
                uuid.NAMESPACE_OID,
                f"{self.instance_id}:{executor.operator_name}",
            ).hex
        if not getattr(executor, "remote_endpoint", False):
            executor.missing_dependencies = self.missing_dependencies
        executor.resolve_missing_dependencies = self._resolve_missing_dependencies
        executor.tcp_neighbors = lambda: list(self.registry.tcp_neighbors)
        executor.bridge_neighbors = self.registry.bridge_neighbors
        executor.execution_c2c_host = "127.0.0.1"
        executor.execution_c2c_state = self.state
        executor.c2c_context = C2CNodeContext(self)
        self.operator_registry.register(executor)

    def unregister_operator(self, executor) -> None:
        self.operator_registry.unregister(executor)


def run_node_runtime(
    node_id: str,
    network: Optional[str] = None,
    executor: Optional[OperatorExecutor] = None,
) -> C2CNodeRuntime:
    runtime = C2CNodeRuntime(node_id, network, executor)
    runtime.start()
    return runtime

