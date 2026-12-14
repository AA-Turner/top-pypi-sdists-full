import logging
import inspect
import socket
import threading
import time
from typing import Any, Optional

from adp_operator.c2c.protocol import send_json
from adp_operator.c2c.file_stream import FILE_STREAM_IDLE_TIMEOUT, read_json_line
from adp_operator.c2c.transport import C2CTransport
from adp_operator.c2c.capabilities import (
    class_capabilities,
    executor_has_capability,
    peer_has_capability,
)


class PeerRegistry:
    DIRECTORY_TTL = 30
    LIVENESS_EVIDENCE_TTL = 30
    def __init__(self, ttl: float, state=None):
        self._remote_catalogs = {}
        self._directory_seen = {}
        self._liveness_seen = {}
        self._display_topologies = {}
        self._virtual_nodes = {}
        self._directory_revision = 0
        self._topology_listeners = []
        self.tcp_neighbors = ()
        self.observer_instances = ()
        self.observer_generation = 0
        self._observer_topology_stable = False
        self.ttl = ttl
        self.state = state
        self._peers: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._listeners = []
        self._listener_reason_support = {}
        self._reverse_connections = {}
        self._internal_peers: dict[str, dict[str, Any]] = {}
        self._generation_route_mismatches: dict[str, int] = {}
        self._operator_cursors: dict[str, int] = {}

    def _storage_id(self, node_id: str, instance_id: Optional[str]) -> str:
        """图谱和目录始终使用 node_id；instance_id 只用于精准寻路。"""
        return node_id

    def add_listener(self, listener) -> None:
        self._listeners.append(listener)
        try:
            parameters = inspect.signature(listener).parameters.values()
            self._listener_reason_support[listener] = (
                any(parameter.kind == parameter.VAR_POSITIONAL for parameter in parameters)
                or len([
                    parameter for parameter in parameters
                    if parameter.kind in (
                        parameter.POSITIONAL_ONLY,
                        parameter.POSITIONAL_OR_KEYWORD,
                    )
                ]) >= 4
            )
        except (TypeError, ValueError):
            self._listener_reason_support[listener] = False

    def remove_listener(self, listener) -> None:
        if listener in self._listeners:
            self._listeners.remove(listener)
        self._listener_reason_support.pop(listener, None)

    def _notify(self, peer_id, peer, previous, reason=None) -> None:
        if not peer:
            with self._lock:
                self._remote_catalogs.pop(peer_id, None)
                self._directory_seen.pop(peer_id, None)
            self.update_display_topology(peer_id, {}, reason=reason)
        for listener in tuple(self._listeners):
            try:
                arguments = (peer_id, dict(peer), previous)
                if self._listener_reason_support.get(listener, False):
                    listener(*arguments, reason)
                else:
                    listener(*arguments)
            except Exception:
                # 节点观察者不能影响 C2C 的发现与路由。
                logging.exception("[节点] 状态观察者处理失败: %s", peer_id)

    def active(self) -> dict[str, dict[str, Any]]:
        now = time.time()
        with self._lock:
            parent_instance_id = getattr(self.state, "parent_instance_id", None)
            active_ids = {
                peer_id for peer_id, peer in self._peers.items()
                if peer.get("via") is None
                and (
                    (parent_instance_id is not None
                     and peer.get("instance_id") == parent_instance_id)
                    or now - peer["last_seen"] <= self.ttl
                )
            }
            while True:
                reachable = {
                    peer_id for peer_id, peer in self._peers.items()
                    if peer.get("via") in active_ids
                }
                updated = active_ids | reachable
                if updated == active_ids:
                    break
                active_ids = updated
            return {
                peer_id: dict(peer) for peer_id, peer in self._peers.items()
                if peer_id in active_ids
            }

    def update_display_topology(self, gateway, topology, reason=None) -> None:
        if not isinstance(topology, dict):
            return
        with self._lock:
            previous = self._display_topologies.get(gateway, {})
            current = {
                key: {
                    "node_id": peer.get("node_id") or key,
                    **peer,
                    "via": gateway,
                }
                for key, peer in topology.items()
                if isinstance(peer, dict)
            }
            self._display_topologies[gateway] = current
            self._directory_seen[gateway] = time.monotonic()
        for listener in tuple(self._topology_listeners):
            for key in previous.keys() | current.keys():
                if previous.get(key) != current.get(key):
                    listener(
                        key,
                        current.get(key, {}),
                        previous.get(key),
                        reason or "topology_updated",
                    )

    def display_nodes(self) -> dict:
        local = self.services()
        result = {}
        with self._lock:
            for gateway, topology in self._display_topologies.items():
                if gateway in local and time.monotonic() - self._directory_seen.get(gateway, 0) <= self.DIRECTORY_TTL:
                    for key, peer in topology.items():
                        result[peer.get("node_id") or key] = peer
        for key, peer in local.items():
            result[peer.get("node_id") or key] = peer
        return result

    def display_topologies_snapshot(self) -> dict[str, dict]:
        local = self.services()
        with self._lock:
            return {
                gateway: {
                    key: dict(peer) for key, peer in topology.items()
                }
                for gateway, topology in self._display_topologies.items()
                if gateway in local
                and time.monotonic() - self._directory_seen.get(gateway, 0)
                <= self.DIRECTORY_TTL
            }

    def is_bridge(self) -> bool:
        operator_registry = getattr(self, "operator_registry", None)
        if operator_registry is not None:
            return executor_has_capability(operator_registry, "bridge")
        return "bridge" in class_capabilities(
            getattr(self.state, "operator_class", None)
        )

    def maintains_full_topology(self) -> bool:
        operator_registry = getattr(self, "operator_registry", None)
        if operator_registry is not None:
            return executor_has_capability(
                operator_registry, "full_topology"
            )
        return "full_topology" in class_capabilities(
            getattr(self.state, "operator_class", None)
        )

    def set_observer_topology_stable(self, stable: bool) -> None:
        with self._lock:
            self._observer_topology_stable = stable

    def observer_topology_stable(self) -> bool:
        with self._lock:
            return self._observer_topology_stable

    def update_instance_runtime(
        self,
        instance_id: str,
        fields: dict[str, Any],
        refresh: bool = False,
    ) -> bool:
        notification = None
        with self._lock:
            if refresh and self.maintains_full_topology():
                self._liveness_seen[instance_id] = time.monotonic()
            peer_id = next((
                stored_id for stored_id, peer in self._peers.items()
                if peer.get("instance_id") == instance_id
            ), None)
            if peer_id is None:
                return False
            peer = self._peers[peer_id]
            previous = dict(peer)
            peer.update(fields)
            if refresh:
                peer["last_seen"] = time.time()
            if peer != previous:
                notification = (peer_id, dict(peer), previous)
        if notification is not None:
            self._notify(*notification)
        return True

    def service_catalog(self) -> dict:
        if not self.is_bridge():
            return {}
        peers = self.active()
        return {
            key: {field: peer[field] for field in (
                "node_id", "operator_name", "channels", "dependency_ready", "dependent",
                "missing_dependencies", "instance_id", "started_at", "operator_info", "tcp_neighbors",
            "observer_exempt",
            ) if field in peer}
            for key, peer in peers.items()
            if peer.get("reverse") or peer.get("bridge_gateway")
            or (peers.get(peer.get("via")) or {}).get("reverse")
        }

    def bridge_export_catalog(self) -> dict[str, dict[str, Any]]:
        """导出当前 Bridge 所在网段的直连节点，不递归传播远端目录。"""
        if not self.is_bridge():
            return {}
        return {
            peer_id: {
                key: value for key, value in peer.items()
                if key not in {
                    "via", "reverse", "bridge_gateway", "remote_services", "scope"
                }
            }
            for peer_id, peer in self.direct_peers().items()
            if not peer.get("reverse")
            and not peer.get("bridge_gateway")
            and peer.get("scope") != "remote_service"
        }

    def update_bridge_catalog(self, bridge_id: str, catalog: Any) -> None:
        if not isinstance(catalog, dict):
            return
        previous = self.service_catalog()
        instance_id = self.state.identity()[1] if self.state is not None else ""
        self.merge_discovered(instance_id, bridge_id, catalog)
        if self.service_catalog() != previous:
            with self._lock:
                self._directory_revision += 1

    def update_remote_catalog(self, gateway: str, catalog: Any) -> None:
        if not isinstance(catalog, dict):
            return
        with self._lock:
            self._directory_seen[gateway] = time.monotonic()
            self._remote_catalogs[gateway] = {
                key: dict(value) for key, value in catalog.items()
                if isinstance(key, str) and isinstance(value, dict)
            }

    def remote_catalog_needs_refresh(self, gateway: str) -> bool:
        with self._lock:
            seen = self._directory_seen.get(gateway)
        return (
            seen is None
            or time.monotonic() - seen >= self.DIRECTORY_TTL / 2
        )

    def services(self) -> dict:
        local = self.active()
        result = dict(local)
        with self._lock:
            catalogs = dict(self._remote_catalogs)
            observed = dict(self._directory_seen)
            virtual_nodes = {
                instance_id: dict(peer)
                for instance_id, peer in self._virtual_nodes.items()
                if peer.get("owner_instance_id") in self._internal_peers
            }
        for gateway, catalog in catalogs.items():
            if gateway not in local or time.monotonic() - observed.get(gateway, 0) > self.DIRECTORY_TTL:
                continue
            for key, service in catalog.items():
                storage_id = service.get("node_id") or key
                if storage_id not in result:
                    result[storage_id] = {
                        "node_id": service.get("node_id") or key,
                        **service,
                        "ip": local[gateway]["ip"],
                        "port": local[gateway]["port"],
                        "via": gateway,
                        "scope": "remote_service",
                    }
        for virtual_instance_id, virtual_node in virtual_nodes.items():
            owner_instance_id = virtual_node.pop("owner_instance_id")
            result[virtual_instance_id] = {
                **virtual_node,
                "owner_instance_id": owner_instance_id,
                "via": owner_instance_id,
                "scope": "virtual_node",
            }
        return result

    def get(self, peer_id: str) -> Optional[dict[str, Any]]:
        peers = self.services()
        peer = peers.get(peer_id)
        if peer is not None:
            return peer
        with self._lock:
            internal = self._internal_peers.get(peer_id)
        if internal is not None:
            return dict(internal)
        return next(
            (
                peer
                for peer in peers.values()
                if peer.get("node_id") == peer_id
                or peer.get("instance_id") == peer_id
            ),
            None,
        )

    def resolve_node_id(self, identifier: str) -> Optional[str]:
        peers = self.services()
        if identifier in peers:
            return identifier
        with self._lock:
            if identifier in self._internal_peers:
                return identifier
        return next(
            (
                node_id
                for node_id, peer in peers.items()
                if peer.get("node_id") == identifier
                or peer.get("instance_id") == identifier
            ),
            None,
        )

    def update(self, peer_id: str, peer: dict[str, Any]) -> Optional[dict[str, Any]]:
        peer = dict(peer)
        peer.setdefault("node_id", peer_id)
        with self._lock:
            storage_id = self._storage_id(peer_id, peer.get("instance_id"))
            previous = self._peers.get(storage_id)
            if previous and previous.get("instance_id") == peer.get("instance_id"):
                if previous.get("bridge_observed_at", 0) > peer.get("bridge_observed_at", 0):
                    peer = {**peer, **{key: previous[key] for key in ("bridge_neighbors", "bridge_observed_at", "remote_services") if key in previous}}
            self._peers[storage_id] = peer
            previous = dict(previous) if previous is not None else None
        self._notify(storage_id, peer, previous)
        return previous

    def update_direct(self, peer_id: str, peer: dict[str, Any]) -> Optional[dict[str, Any]]:
        removed = []
        with self._lock:
            storage_id = self._storage_id(peer_id, peer.get("instance_id"))
            if storage_id in self._reverse_connections:
                current = self._peers.get(storage_id)
                return dict(current) if current is not None else None
            endpoint = (
                peer.get("ip"),
                peer.get("port"),
                peer.get("broadcast_port"),
            )
            if endpoint[0] and endpoint[1]:
                stale_ids = [
                    current_id
                    for current_id, current_peer in self._peers.items()
                    if current_id != storage_id
                    and current_id not in self._reverse_connections
                    and current_peer.get("operator_name") == peer.get("operator_name")
                    and (
                        current_peer.get("ip"),
                        current_peer.get("port"),
                        current_peer.get("broadcast_port"),
                    ) == endpoint
                ]
                for stale_id in stale_ids:
                    removed.extend(self._remove_with_dependents(stale_id))
            current = self._peers.get(storage_id)
            neighbors = (
                list(current["neighbors"])
                if current is not None
                and isinstance(current.get("neighbors"), list)
                else None
            )
        for removed_id, removed_peer in removed:
            self._notify(
                removed_id, {}, removed_peer, "instance_replaced"
            )
        if (not self.is_bridge() and peer_has_capability(peer, "bridge")
                and "remote_services" in peer):
            self.update_remote_catalog(
                storage_id, peer.get("remote_services", {})
            )
        direct_peer = dict(peer)
        direct_peer["via"] = None
        if neighbors is not None and "neighbors" not in direct_peer:
            direct_peer["neighbors"] = neighbors
        return self.update(peer_id, direct_peer)

    def merge_discovered(
        self,
        instance_id: str,
        source_id: str,
        discovered: dict[str, dict[str, Any]],
    ) -> list[str]:
        now = time.time()
        merged = []
        notifications = []
        direct_discovered = {}
        for peer_id, advertised in discovered.items():
            if (
                not isinstance(advertised, dict)
                or peer_id == source_id
                or advertised.get("instance_id") == instance_id
                or not advertised.get("ip")
                or not advertised.get("port")
            ):
                continue
            if not self.is_bridge() and (
                advertised.get("reverse") or advertised.get("bridge_gateway")
                or advertised.get("scope") == "remote_service"
            ):
                continue
            advertised_last_seen = advertised.get("last_seen")
            if not isinstance(advertised_last_seen, (int, float)):
                continue
            advertised_last_seen = min(float(advertised_last_seen), now)
            virtual_node = advertised.get("scope") == "virtual_node"
            if not virtual_node and now - advertised_last_seen > self.ttl:
                continue
            # 虚拟节点由 source/via 对应的 owner Generation 承载。只要本次
            # 仍能从 owner 的目录读到它，就由 owner 的可达性决定存活，不能
            # 再拿虚拟节点自身并不存在的广播时间做第二层 TTL 判断。
            if virtual_node:
                advertised_last_seen = now
            direct_discovered[peer_id] = (advertised, advertised_last_seen)
        with self._lock:
            normalized_discovered = {}
            for advertised_id, value in direct_discovered.items():
                advertised, _ = value
                logical_node_id = advertised.get("node_id") or advertised_id
                storage_id = self._storage_id(
                    logical_node_id, advertised.get("instance_id")
                )
                normalized_discovered[storage_id] = value
            direct_discovered = normalized_discovered
            source = self._peers.get(source_id)
            previous_source = dict(source) if source is not None else None
            if source is not None:
                source["neighbors"] = sorted(
                    peer_id for peer_id, (peer, _) in direct_discovered.items()
                    if peer.get("via") is None
                )
                source_changed = source.get("neighbors") != (
                    previous_source.get("neighbors") or []
                )
            else:
                source_changed = False
            for peer_id, peer in list(self._peers.items()):
                if peer.get("via") == source_id and peer_id not in direct_discovered:
                    notifications.extend(
                        (removed_id, {}, removed_peer, "directory_updated")
                        for removed_id, removed_peer in self._remove_with_dependents(peer_id)
                    )
            for peer_id, (advertised, advertised_last_seen) in direct_discovered.items():
                current = self._peers.get(peer_id)
                if current is not None:
                    if current.get("via") is None:
                        # Fresh observations can propagate over the sparse overlay.
                        # Keep the direct route, but do not extend stale timestamps.
                        if advertised_last_seen > current.get("last_seen", 0):
                            previous = dict(current)
                            for key in (
                                "last_seen", "channels", "operator_info", "bridge_neighbors", "bridge_observed_at",
                                "dependent", "missing_dependencies", "dependency_ready",
                                "parent_node_id", "parent_instance_id",
                                "scope", "virtual_relation", "owner_instance_id",
                                # 远端物理节点的只读拓扑元数据；不会写入
                                # 当前 Generation 的 registry.tcp_neighbors。
                                "last_active_at", "c2c_capabilities", "tcp_neighbors",
                                "observer_instances", "observer_generation",
                                "observer_topology_stable",
                            ):
                                if key in ("bridge_neighbors", "bridge_observed_at", "remote_services") and advertised.get("bridge_observed_at", 0) < current.get("bridge_observed_at", 0):
                                    continue
                                if key in advertised:
                                    current[key] = advertised[key]
                            notifications.append(
                                (peer_id, dict(current), previous, None)
                            )
                        continue
                    if current.get("via") != source_id:
                        continue

                peer = {
                    "node_id": advertised.get("node_id") or peer_id,
                    "ip": advertised["ip"],
                    "port": advertised["port"],
                    "broadcast_port": advertised.get("broadcast_port"),
                    "operator_name": advertised.get("operator_name"),
                    "instance_id": advertised.get("instance_id"),
                    "started_at": advertised.get("started_at"),
                    # 普通间接节点保留原始观测时间；虚拟节点的时间由其
                    # owner/via 在上面的目录响应中刷新。
                    "last_seen": advertised_last_seen,
                    "via": source_id,
                }
                bridge = advertised.get("bridge_gateway")
                if source is not None and source.get("reverse"):
                    bridge = source_id
                if bridge:
                    peer["bridge_gateway"] = bridge
                if "last_active_at" in advertised:
                    peer["last_active_at"] = advertised["last_active_at"]
                if "channels" in advertised:
                    peer["channels"] = advertised["channels"]
                for key in (
                    "dependent", "missing_dependencies", "dependency_ready",
                    "c2c_capabilities", "tcp_neighbors", "bridge_neighbors",
                    "observer_instances", "observer_generation",
                    "observer_topology_stable",
                    "bridge_observed_at", "remote_services",
                    "parent_node_id", "parent_instance_id",
                    "scope", "virtual_relation", "owner_instance_id",
                    "observer_exempt",
                ):
                    if key in advertised:
                        peer[key] = advertised[key]
                if "operator_info" in advertised:
                    peer["operator_info"] = advertised["operator_info"]
                self._peers[peer_id] = peer
                if current is None:
                    merged.append(peer_id)
                notifications.append(
                    (
                        peer_id,
                        dict(self._peers[peer_id]),
                        dict(current) if current else None,
                        None,
                    )
                )
            if source_changed:
                notifications.append(
                    (source_id, dict(source), previous_source, None)
                )
        for peer_id, peer, previous, reason in notifications:
            self._notify(peer_id, peer, previous, reason)
        return merged

    def direct_peers(self) -> dict[str, dict[str, Any]]:
        return {
            peer_id: peer
            for peer_id, peer in self.active().items()
            if peer.get("via") is None
            and not peer.get("reverse")
            and not peer.get("bridge_gateway")
            and peer.get("scope") != "virtual_node"
        }

    def register_internal_peer(
        self,
        instance_id: str,
        peer: dict[str, Any],
    ) -> None:
        """Register an in-process Generation endpoint for event delivery only."""
        if not isinstance(instance_id, str) or not instance_id:
            raise ValueError("内部节点 instance_id 必须是非空字符串")
        internal = {
            **peer,
            "instance_id": instance_id,
            "internal": True,
            "last_seen": time.time(),
        }
        with self._lock:
            self._internal_peers[instance_id] = internal
            self._generation_route_mismatches.pop(instance_id, None)

    def unregister_internal_peer(self, instance_id: str) -> list[dict[str, Any]]:
        with self._lock:
            self._internal_peers.pop(instance_id, None)
            removed_virtual_nodes = [
                dict(peer)
                for peer in self._virtual_nodes.values()
                if peer.get("owner_instance_id") == instance_id
            ]
            if removed_virtual_nodes:
                self._virtual_nodes = {
                    virtual_instance_id: peer
                    for virtual_instance_id, peer in self._virtual_nodes.items()
                    if peer.get("owner_instance_id") != instance_id
                }
                self._directory_revision += 1
            return removed_virtual_nodes

    def note_generation_route_mismatch(self, instance_id: str) -> int:
        with self._lock:
            count = self._generation_route_mismatches.get(instance_id, 0) + 1
            self._generation_route_mismatches[instance_id] = count
            if count >= 3:
                self._internal_peers.pop(instance_id, None)
            return count

    def event_peers(self) -> dict[str, dict[str, Any]]:
        peers = self.direct_peers()
        with self._lock:
            peers.update({
                peer_id: dict(peer)
                for peer_id, peer in self._peers.items()
                if peer.get("reverse") or peer.get("bridge_gateway")
            })
            peers.update({
                instance_id: dict(peer)
                for instance_id, peer in self._internal_peers.items()
            })
            peers.update({
                instance_id: {
                    **peer,
                    "via": peer.get("owner_instance_id"),
                    "scope": "virtual_node",
                }
                for instance_id, peer in self._virtual_nodes.items()
                if peer.get("virtual_relation") == "bridge"
                and peer.get("owner_instance_id") in self._internal_peers
            })
        return peers

    def route_probe_peers(self) -> dict[str, dict[str, Any]]:
        """Return physical and virtual parent nodes used for route probing.

        Internal Generations are execution endpoints, not network nodes. A
        virtual parent is addressed by its own instance_id; ``via`` selects
        the owning Bridge Generation only when the connection is opened.
        """
        peers = self.direct_peers()
        with self._lock:
            peers.update({
                peer_id: dict(peer)
                for peer_id, peer in self._peers.items()
                if peer.get("reverse") or peer.get("bridge_gateway")
            })
            peers.update({
                instance_id: {
                    **{
                        key: value for key, value in peer.items()
                        if key != "owner_instance_id"
                    },
                    "via": peer.get("owner_instance_id"),
                    "scope": "virtual_node",
                }
                for instance_id, peer in self._virtual_nodes.items()
                if peer.get("owner_instance_id") in self._internal_peers
            })
        return peers

    def open_event_connection(
        self,
        peer_id: str,
        timeout: float = 5,
    ) -> socket.socket:
        with self._lock:
            internal = self._internal_peers.get(peer_id)
        if internal is None:
            return self.open_connection(peer_id, timeout)
        return C2CTransport(
            internal["ip"], internal["port"], self.state
        ).open_socket(timeout)

    def snapshot_for(
        self,
        requester_id: Optional[str],
        requester_instance_id: Optional[str] = None,
    ) -> dict[str, dict[str, Any]]:
        return {
            peer_id: (
                peer if self.is_bridge()
                else {key: value for key, value in peer.items() if key != "remote_services"}
            )
            for peer_id, peer in self.active().items()
            if (
                (requester_instance_id is None or peer.get("instance_id") != requester_instance_id)
                and (requester_instance_id is not None or peer_id != requester_id)
                and (requester_id is None or peer.get("via") != requester_id)
            )
        }

    def next_hop(self, peer_id: str) -> Optional[dict[str, Any]]:
        resolved_peer_id = self.resolve_node_id(peer_id)
        if resolved_peer_id is None:
            return None
        target = self.get(resolved_peer_id)
        if target is None:
            return None
        next_hop_id = target.get("via") or resolved_peer_id
        next_hop = self.get(next_hop_id)
        if next_hop is None or next_hop.get("via") is not None:
            return None
        return {"node_id": next_hop_id, **next_hop}

    def open_connection(self, peer_id: str, timeout: float = 5) -> socket.socket:
        target = self.next_hop(peer_id)
        if target is None:
            raise ConnectionError(f"没有到节点 {peer_id} 的可用路由")
        with self._lock:
            transports = self._reverse_connections.get(target.get("instance_id"), ())
            reverse = next(iter(transports), None)
        if reverse is not None:
            return reverse.open_socket()
        return C2CTransport(
            target["ip"], target["port"], self.state
        ).open_socket(timeout)

    def open_stream(self, peer_id: str, message: dict[str, Any]) -> socket.socket:
        target = self.next_hop(peer_id)
        if target is None:
            raise ConnectionError(f"没有到节点 {peer_id} 的可用路由")
        with self._lock:
            transports = self._reverse_connections.get(target.get("instance_id"), ())
            reverse = next(iter(transports), None)
        pull = message.get("type") == "file_stream" and message.get("direction") == "pull"
        if reverse is not None:
            lane_index = message.get("file_stream_lane") if pull else None
            if type(lane_index) is int and lane_index >= 0:
                connection = reverse.open_stream(lane_index=lane_index)
            else:
                connection = reverse.open_stream()
        else:
            return C2CTransport(
                target["ip"], target["port"], self.state
            ).open_stream(message, timeout=FILE_STREAM_IDLE_TIMEOUT if pull else 5)
        try:
            if pull:
                connection.settimeout(FILE_STREAM_IDLE_TIMEOUT)
            send_json(connection, message)
            response = read_json_line(connection)
            if response.get("type") != "stream_ready" or response.get("status") != "ok":
                raise ConnectionError(response.get("error", "二进制流建立失败"))
            connection.settimeout(None)
            return connection
        except Exception:
            connection.close()
            raise

    def accept_reverse_stream(
        self,
        instance_id: str,
        token: str,
        connection: socket.socket,
    ) -> None:
        raise ConnectionError("独立反向数据连接协议已停用")

    def accept_reverse_lane(
        self,
        instance_id: str,
        transport_id: str,
        lane_id: str,
        connection: socket.socket,
    ) -> None:
        with self._lock:
            reverse = next(
                (
                    candidate
                    for candidate in self._reverse_connections.get(
                        instance_id, ()
                    )
                    if getattr(candidate, "transport_id", None)
                    == transport_id
                ),
                None,
            )
        if reverse is None or not hasattr(reverse, "accept_lane"):
            raise ConnectionError("Bridge 数据通道所属控制连接不存在")
        reverse.accept_lane(connection, lane_id)

    def bridge_neighbors(self) -> list[str]:
        with self._lock:
            connected = {
                peer_id for peer_id in self._reverse_connections
                if peer_has_capability(self._peers.get(peer_id), "bridge")
            }
            connected.update(
                peer.get("instance_id")
                for peer in self._virtual_nodes.values()
                if peer.get("virtual_relation") == "bridge"
                and peer.get("instance_id")
            )
            return sorted(connected)

    def register_virtual_node(
        self,
        owner_instance_id: str,
        peer: dict[str, Any],
    ) -> None:
        """登记由业务 Generation 承载的虚拟节点。"""
        instance_id = peer.get("instance_id")
        if not isinstance(instance_id, str) or not instance_id:
            raise ValueError("虚拟节点 instance_id 必须是非空字符串")
        with self._lock:
            if owner_instance_id not in self._internal_peers:
                raise ValueError("虚拟节点所属 Generation 不在线")
            current = self._virtual_nodes.get(instance_id)
            if (
                current is not None
                and current.get("owner_instance_id") != owner_instance_id
            ):
                raise ValueError("虚拟节点 instance_id 已由其他 Generation 承载")
            virtual_node = {
                key: value for key, value in peer.items()
                if key not in {
                    "via", "reverse", "bridge_gateway", "scope",
                    "owner_instance_id", "neighbors", "tcp_neighbors",
                    "bridge_neighbors",
                }
            }
            updated = {
                **virtual_node,
                "last_seen": time.time(),
                "owner_instance_id": owner_instance_id,
            }
            previous_description = {
                key: value for key, value in (current or {}).items()
                if key != "last_seen"
            }
            current_description = {
                key: value for key, value in updated.items()
                if key != "last_seen"
            }
            self._virtual_nodes[instance_id] = updated
            if previous_description != current_description:
                self._directory_revision += 1

    def unregister_virtual_node(
        self,
        owner_instance_id: str,
        instance_id: str,
    ) -> None:
        with self._lock:
            peer = self._virtual_nodes.get(instance_id)
            if peer is not None and peer.get(
                "owner_instance_id"
            ) == owner_instance_id:
                self._virtual_nodes.pop(instance_id, None)
                self._directory_revision += 1

    def directory_revision(self) -> int:
        with self._lock:
            return self._directory_revision

    def virtual_node_topology(self) -> dict[str, dict[str, Any]]:
        now = time.time()
        with self._lock:
            return {
                instance_id: {
                    key: value for key, value in peer.items()
                } | {
                    "last_seen": now,
                    "via": peer.get("owner_instance_id"),
                    "scope": "virtual_node",
                }
                for instance_id, peer in self._virtual_nodes.items()
                if peer.get("owner_instance_id") in self._internal_peers
            }

    def register_reverse(self, peer_id: str, connection, peer: dict[str, Any]) -> None:
        direct_peer = dict(peer)
        direct_peer["via"] = None
        direct_peer.setdefault("node_id", peer_id)
        peer_id = direct_peer["instance_id"]
        if (
            self.state is not None
            and self.is_bridge()
            and peer_has_capability(peer, "bridge")
        ):
            # This is an established transport, not a discovered adjacency.
            direct_peer["bridge_neighbors"] = [self.state.identity()[0]]
        with self._lock:
            transports = self._reverse_connections.setdefault(peer_id, [])
            if any(item is connection for item in transports):
                return
            transports.append(connection)
            previous = self._peers.get(peer_id)
            self._peers[peer_id] = direct_peer
            previous = dict(previous) if previous is not None else None
        self._notify(peer_id, direct_peer, previous)

    def unregister_reverse(self, peer_id: str, connection) -> None:
        with self._lock:
            transports = self._reverse_connections.get(peer_id, [])
            if not any(item is connection for item in transports):
                return
            transports[:] = [item for item in transports if item is not connection]
            if transports:
                return
            del self._reverse_connections[peer_id]
            removed = self._remove_with_dependents(peer_id)
        for removed_id, peer in removed:
            self._notify(removed_id, {}, peer, "reverse_disconnected")

    def find_operator(self, operator_name: str) -> Optional[str]:
        matches = sorted({
            peer.get("node_id") or peer_id
            for peer_id, peer in self.services().items()
            if peer.get("operator_name") == operator_name
            and not (peer.get("node_id") or peer_id).startswith("__")
        })
        if not matches:
            return None
        with self._lock:
            cursor = self._operator_cursors.get(operator_name, 0)
            selected = matches[cursor % len(matches)]
            self._operator_cursors[operator_name] = (cursor + 1) % len(matches)
        return selected

    def find_channel(self, channel: str) -> Optional[str]:
        matches = {
            peer.get("node_id") or peer_id
            for peer_id, peer in self.services().items()
            if channel in peer.get("channels", {})
        }
        if len(matches) > 1:
            raise ValueError(f"发现多个 {channel} 通道节点: {sorted(matches)}")
        return next(iter(matches), None)

    def open_channel(
        self,
        peer_id: str,
        channel: str,
        message: Optional[dict[str, Any]] = None,
    ) -> socket.socket:
        request = dict(message) if message is not None else {
            "type": "channel",
            "identifier": peer_id,
            "channel": channel,
        }
        target = self.next_hop(peer_id)
        if target is None:
            raise ConnectionError(f"没有到节点 {peer_id} 的可用路由")
        with self._lock:
            transports = self._reverse_connections.get(target.get("instance_id"), ())
            reverse = next(iter(transports), None)
        if reverse is not None:
            return reverse.open_channel(request)
        return C2CTransport(
            target["ip"], target["port"], self.state
        ).open_channel(
            request["identifier"],
            channel,
            route=request.get("route"),
            session_id=request.get("channel_session_id"),
        )

    def refresh_if_unchanged(self, peer_id: str, expected: dict[str, Any]) -> None:
        with self._lock:
            current = self._peers.get(peer_id)
            if current is not None and (
                current["ip"], current["port"], current["broadcast_port"]
            ) == (expected["ip"], expected["port"], expected["broadcast_port"]):
                current["last_seen"] = time.time()

    def discard_if_unchanged(
        self,
        peer_id: str,
        expected: dict[str, Any],
        reason: str = "route_failed",
    ) -> bool:
        with self._lock:
            current = self._peers.get(peer_id)
            if current is None or peer_id in self._reverse_connections or any(
                current.get(key) != expected.get(key)
                for key in ("ip", "port", "instance_id", "via")
            ):
                return False
            removed = self._remove_with_dependents(peer_id)
        for removed_id, peer in removed:
            self._notify(
                removed_id,
                {},
                peer,
                reason if removed_id == peer_id else "route_invalidated",
            )
        return True

    def discard_instance(
        self,
        instance_id: str,
        reason: str = "authoritative_offline",
    ) -> bool:
        """立即从全部 Registry 视图删除实例，不等待任何 TTL。"""
        removed = []
        display_updates = []
        changed = False
        with self._lock:
            self._liveness_seen.pop(instance_id, None)
            peer_ids = [
                stored_id
                for stored_id, peer in self._peers.items()
                if peer.get("instance_id") == instance_id
            ]
            for peer_id in peer_ids:
                removed.extend(self._remove_with_dependents(peer_id))

            for gateway, catalog in list(self._remote_catalogs.items()):
                filtered = {
                    key: peer
                    for key, peer in catalog.items()
                    if key != instance_id
                    and peer.get("instance_id") != instance_id
                }
                if len(filtered) != len(catalog):
                    self._remote_catalogs[gateway] = filtered
                    changed = True

            for gateway, topology in self._display_topologies.items():
                filtered = {
                    key: peer
                    for key, peer in topology.items()
                    if key != instance_id
                    and peer.get("instance_id") != instance_id
                }
                if len(filtered) != len(topology):
                    display_updates.append((gateway, filtered))
                    changed = True

            removed_virtual = [
                key
                for key, peer in self._virtual_nodes.items()
                if key == instance_id
                or peer.get("instance_id") == instance_id
            ]
            for key in removed_virtual:
                self._virtual_nodes.pop(key, None)
            if removed_virtual:
                self._directory_revision += 1
                changed = True
        for removed_id, peer in removed:
            self._notify(
                removed_id,
                {},
                peer,
                reason if removed_id in peer_ids else "route_invalidated",
            )
        for gateway, topology in display_updates:
            self.update_display_topology(
                gateway,
                topology,
                reason=reason,
            )
        return bool(removed) or changed

    def _remove_with_dependents(self, peer_id: str) -> list[tuple[str, dict[str, Any]]]:
        """调用方持有锁；同一下一跳失效时，其间接路由也失效。"""
        removed = []
        pending = [peer_id]
        seen = set()
        while pending:
            current_id = pending.pop()
            if current_id in seen:
                continue
            seen.add(current_id)
            pending.extend(
                child_id for child_id, child in self._peers.items()
                if child.get("via") == current_id
            )
            peer = self._peers.pop(current_id, None)
            if peer is not None:
                removed.append((current_id, dict(peer)))
        return removed

    def remove(
        self,
        peer_id: str,
        instance_id: str,
        ip: str,
        broadcast_port: int,
    ) -> bool:
        with self._lock:
            storage_id = next((
                stored_id
                for stored_id, peer in self._peers.items()
                if (stored_id == peer_id or peer.get("node_id") == peer_id)
                and peer.get("instance_id") == instance_id
                and peer.get("ip") == ip
                and peer.get("broadcast_port") == broadcast_port
            ), None)
            if storage_id is None:
                return False
            self._liveness_seen.pop(instance_id, None)
            removed = self._remove_with_dependents(storage_id)
        for removed_id, removed_peer in removed:
            self._notify(
                removed_id,
                {},
                removed_peer,
                "graceful_leave"
                if removed_id == storage_id
                else "route_invalidated",
            )
        return True

    def expire(self) -> list[str]:
        now = time.time()
        with self._lock:
            monotonic_now = time.monotonic()
            parent_instance_id = getattr(self.state, "parent_instance_id", None)
            self._liveness_seen = {
                instance_id: seen
                for instance_id, seen in self._liveness_seen.items()
                if monotonic_now - seen <= self.LIVENESS_EVIDENCE_TTL
            }
            stale_directories = [key for key, seen in self._directory_seen.items()
                                 if time.monotonic() - seen > self.DIRECTORY_TTL]
            directory_peers = {key: dict(self._peers.get(key, {})) for key in stale_directories}
            for key in stale_directories:
                self._remote_catalogs.pop(key, None)
                self._directory_seen.pop(key, None)
            expired = [
                peer_id
                for peer_id, peer in self._peers.items()
                if peer.get("via") is None
                and (
                    parent_instance_id is None
                    or peer.get("instance_id") != parent_instance_id
                )
                and now - peer["last_seen"] > self.ttl
                and not (
                    self.maintains_full_topology()
                    and isinstance(peer.get("instance_id"), str)
                    and peer["instance_id"] in self._liveness_seen
                )
            ]
            removed = []
            for peer_id in expired:
                removed.extend(self._remove_with_dependents(peer_id))
        for removed_id, peer in removed:
            self._notify(removed_id, {}, peer, "directory_expired")
        for key, peer in directory_peers.items():
            self.update_display_topology(key, {}, reason="directory_expired")
            if peer:
                self._notify(key, peer, peer, "directory_expired")
        return [peer_id for peer_id, _ in removed]

    def leave_targets(self) -> list[tuple[str, int]]:
        with self._lock:
            return list({
                (peer["ip"], peer["broadcast_port"])
                for peer in self._peers.values()
                if peer.get("ip") and peer.get("broadcast_port")
            })

