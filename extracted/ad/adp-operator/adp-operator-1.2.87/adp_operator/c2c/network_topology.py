"""由 C2C 事件驱动维护的进程内全局网络拓扑。"""

import logging
import threading
import time
import uuid
from collections.abc import Callable
from typing import Optional

from adp_operator.c2c.capabilities import peer_has_capability
from adp_operator.c2c.node_context import C2CNodeTransport


TOPOLOGY_EVENTS = {
    "node_discovered", "node_updated", "node_removed", "node_offline",
}
NODE_LIFECYCLE_EVENTS = {"node_online", "node_offline"}
SYNC_INTERVAL = 5
RECONCILE_INTERVAL = 360
BOOTSTRAP_RETRY = 30


class C2CNetworkTopology:
    """消费标准节点/观察边事件并维护同一套拓扑事实。"""

    def __init__(self, client, bootstrap_delay: float = 10) -> None:
        self.client = client
        self.registry = client.registry
        self.state = client.state
        self.bootstrap_delay = bootstrap_delay
        self.nodes: dict[str, dict] = {}
        self.remote_bootstrap_due: dict[str, float] = {}
        self.bootstrapped_virtual_nodes: set[str] = set()
        self.lock = threading.Lock()
        self._listeners: list[Callable[[dict], None]] = []
        self._sync_thread: threading.Thread | None = None

    def add_listener(self, listener: Callable[[dict], None]) -> None:
        self._listeners.append(listener)

    def seed(self, peers: dict[str, dict]) -> None:
        with self.lock:
            for peer_id, peer in peers.items():
                instance_id = peer.get("instance_id")
                if not isinstance(instance_id, str) or not instance_id:
                    continue
                self.nodes[instance_id] = {
                    "node_id": peer.get("node_id") or peer_id,
                    **peer,
                    "network_id": peer.get("network_id"),
                    "status": "online",
                }
                if peer.get("scope") == "virtual_node" or peer.get("via"):
                    self.remote_bootstrap_due[instance_id] = (
                        time.monotonic() + self.bootstrap_delay
                    )
            self._relabel_locked(set(self.nodes))

    def start(self, stop_event: threading.Event) -> threading.Thread:
        if self._sync_thread is not None:
            return self._sync_thread
        self._sync_thread = threading.Thread(
            target=self._sync,
            args=(stop_event,),
            name=f"c2c-{self.state.identity()[0]}-network-topology",
            daemon=True,
        )
        self._sync_thread.start()
        return self._sync_thread

    def _sync(self, stop_event: threading.Event) -> None:
        next_reconcile = time.monotonic() + RECONCILE_INTERVAL
        while not stop_event.wait(SYNC_INTERVAL):
            now = time.monotonic()
            with self.lock:
                bootstraps = [
                    (instance_id, dict(self.nodes[instance_id]))
                    for instance_id, due in tuple(
                        self.remote_bootstrap_due.items()
                    )
                    if due <= now and instance_id in self.nodes
                ]
                for instance_id, _ in bootstraps:
                    self.remote_bootstrap_due.pop(instance_id, None)
            changed = False
            for instance_id, virtual_node in bootstraps:
                discovered, _ = self.crawl((
                    instance_id,
                    instance_id,
                    virtual_node.get("via"),
                    virtual_node.get("virtual_relation"),
                ))
                if instance_id not in discovered:
                    with self.lock:
                        if (
                            instance_id in self.nodes
                            and instance_id not in self.bootstrapped_virtual_nodes
                        ):
                            self.remote_bootstrap_due[instance_id] = (
                                time.monotonic() + BOOTSTRAP_RETRY
                            )
                    continue
                with self.lock:
                    self.bootstrapped_virtual_nodes.add(instance_id)
                    for discovered_instance_id, peer in discovered.items():
                        current = self.nodes.get(discovered_instance_id)
                        if current is None:
                            self.nodes[discovered_instance_id] = peer
                        else:
                            merged = {**peer, **current}
                            if current.get("network_id") is None:
                                merged["network_id"] = peer.get("network_id")
                            self.nodes[discovered_instance_id] = merged
                        if peer.get("via"):
                            self.bootstrapped_virtual_nodes.add(
                                discovered_instance_id
                            )
                    self._relabel_locked(set(discovered))
                changed = True
            if time.monotonic() >= next_reconcile:
                next_reconcile = time.monotonic() + RECONCILE_INTERVAL
                changed = self._reconcile() or changed
            if changed:
                self._notify("topology_reconciled", {}, set())

    def _reconcile(self) -> bool:
        with self.lock:
            before = dict(self.nodes)
        discovered, stable_networks = self.crawl()
        local_instance_id = self.state.network_identity()[1]
        local_network_id = discovered.get(local_instance_id, {}).get(
            "network_id", local_instance_id
        )
        changed = False
        removed = set()
        with self.lock:
            for instance_id, previous in before.items():
                if self.nodes.get(instance_id) is not previous:
                    continue
                network_id = previous.get("network_id")
                if network_id is None:
                    continue
                if network_id == local_instance_id:
                    network_id = local_network_id
                if instance_id not in discovered and network_id in stable_networks:
                    self.nodes.pop(instance_id, None)
                    self.remote_bootstrap_due.pop(instance_id, None)
                    self.bootstrapped_virtual_nodes.discard(instance_id)
                    removed.add(instance_id)
                    changed = True
            for instance_id, peer in discovered.items():
                if self.nodes.get(instance_id) is before.get(instance_id):
                    if self.nodes.get(instance_id) != peer:
                        changed = True
                    self.nodes[instance_id] = peer
            self._relabel_locked(set(discovered))
        if removed:
            self._notify("topology_reconciled", {}, removed)
        return changed

    def crawl(
        self,
        start: Optional[
            tuple[str, str, Optional[str], Optional[str]]
        ] = None,
    ) -> tuple[dict[str, dict], set[str]]:
        node_id, instance_id = self.state.identity()
        _, local_instance_id = self.state.network_identity()
        pending = [
            start
            if start is not None
            else (local_instance_id, local_instance_id, None, None)
        ]
        visited = set()
        discovered = {}
        unstable_networks = set()
        while pending:
            target_instance_id, network_id, provider, relation = pending.pop()
            visit_key = (network_id, target_instance_id)
            if visit_key in visited:
                continue
            visited.add(visit_key)
            try:
                responses = C2CNodeTransport(
                    self.client, lambda: False
                ).request(
                    target_instance_id,
                    {
                        "type": "discover",
                        "identifier": target_instance_id,
                        "node_id": node_id,
                        "instance_id": instance_id,
                        "session": False,
                    },
                    uuid.uuid4().hex,
                    {"discover_ack"},
                )
                try:
                    response = next(responses, None)
                finally:
                    responses.close()
                if not isinstance(response, dict) or response.get(
                    "type"
                ) != "discover_ack":
                    raise ValueError("观察节点未返回 discover_ack")
                peers = {
                    key: peer
                    for section in ("peers", "topology")
                    for key, peer in (response.get(section) or {}).items()
                    if isinstance(peer, dict)
                }
                current = next((
                    (peer_id, peer) for peer_id, peer in peers.items()
                    if peer.get("instance_id") == target_instance_id
                    and peer.get("scope") != "virtual_node"
                ), None)
                if current is None:
                    raise ValueError(
                        f"观察节点未返回自身快照: {target_instance_id}"
                    )
                peer_id, peer = current
                discovered[target_instance_id] = {
                    "node_id": peer.get("node_id") or peer_id,
                    **peer,
                    "network_id": network_id,
                    "status": "online",
                    "_lifecycle_generation": int(
                        peer.get("observer_generation") or 0
                    ),
                }
                if provider is not None:
                    discovered[target_instance_id]["via"] = provider
                    discovered[target_instance_id]["virtual_relation"] = relation
                observers = peer.get("observer_instances")
                if (
                    not isinstance(observers, list)
                    or not all(isinstance(value, str) and value for value in observers)
                ):
                    unstable_networks.add(network_id)
                    observers = []
                elif peer.get("observer_topology_stable") is not True:
                    unstable_networks.add(network_id)
                pending.extend(
                    (neighbor, network_id, None, None)
                    for neighbor in observers
                )
                pending.extend(
                    (
                        virtual_instance_id,
                        virtual_instance_id,
                        target_instance_id,
                        virtual_peer.get("virtual_relation"),
                    )
                    for virtual_peer in peers.values()
                    if virtual_peer.get("scope") == "virtual_node"
                    and isinstance(
                        virtual_instance_id := virtual_peer.get("instance_id"),
                        str,
                    )
                    and virtual_instance_id
                )
            except (
                OSError, ValueError, TypeError, ConnectionError,
                RuntimeError, TimeoutError,
            ) as error:
                unstable_networks.add(network_id)
                logging.warning(
                    "[拓扑] 观察图遍历失败: instance_id=%s network_id=%s "
                    "error=%s",
                    target_instance_id, network_id, error,
                )
        network_bridges = {}
        for peer in discovered.values():
            if peer_has_capability(peer, "bridge"):
                network_bridges.setdefault(peer["network_id"], []).append(
                    peer["instance_id"]
                )
        network_ids = {
            network_id: sorted(bridge_instances)[0]
            for network_id, bridge_instances in network_bridges.items()
        }
        stable_networks = {
            network_ids.get(peer["network_id"], peer["network_id"])
            for peer in discovered.values()
            if peer["network_id"] not in unstable_networks
        }
        stable_networks.difference_update(
            network_ids.get(network_id, network_id)
            for network_id in unstable_networks
        )
        for peer in discovered.values():
            peer["network_id"] = network_ids.get(
                peer["network_id"], peer["network_id"]
            )
        return discovered, stable_networks

    def consume(self, envelope: dict) -> bool:
        event = dict(envelope.get("event") or {})
        event_type = event.get("type")
        if event_type in TOPOLOGY_EVENTS - {"node_offline"}:
            node = dict(event.get("node") or {})
            instance_id = node.get("instance_id")
            if not isinstance(instance_id, str) or not instance_id:
                return True
            removed = set()
            with self.lock:
                if event_type == "node_removed":
                    previous = self.nodes.pop(instance_id, None)
                    self.remote_bootstrap_due.pop(instance_id, None)
                    self.bootstrapped_virtual_nodes.discard(instance_id)
                    node = {**(previous or {}), **node}
                    removed.add(instance_id)
                else:
                    previous = self.nodes.get(instance_id) or {}
                    network_id = (
                        node.get("network_id")
                        if "network_id" in node
                        else previous.get("network_id")
                    )
                    node = {**previous, **node, "network_id": network_id}
                    self.nodes[instance_id] = node
                    if (
                        instance_id not in self.bootstrapped_virtual_nodes
                        and instance_id not in self.remote_bootstrap_due
                        and (node.get("scope") == "virtual_node" or node.get("via"))
                    ):
                        self.remote_bootstrap_due[instance_id] = (
                            time.monotonic() + self.bootstrap_delay
                        )
            self._notify(event_type, node, removed)
            return True
        if event_type == "observer_edge_changed":
            self._apply_observer_edge(event)
            return True
        if event_type not in NODE_LIFECYCLE_EVENTS:
            return False

        instance_id = event.get("instance_id")
        generation = event.get("generation")
        if (
            not isinstance(instance_id, str)
            or not instance_id
            or not isinstance(generation, int)
        ):
            return True
        removed = set()
        if event_type == "node_online":
            node = dict(event.get("node") or {})
            node.update({
                "node_id": event.get("node_id") or node.get("node_id"),
                "instance_id": instance_id,
                "status": "online",
                "_lifecycle_generation": generation,
            })
            with self.lock:
                previous = self.nodes.get(instance_id) or {}
                if generation < int(previous.get("_lifecycle_generation") or -1):
                    return True
                node = {**previous, **node}
                node["network_id"] = previous.get("network_id")
                self.nodes[instance_id] = node
            emitted_type = "node_discovered"
        else:
            with self.lock:
                previous = self.nodes.get(instance_id)
                if generation < int(
                    (previous or {}).get("_lifecycle_generation") or -1
                ):
                    return True
                self.nodes.pop(instance_id, None)
                self.remote_bootstrap_due.pop(instance_id, None)
                self.bootstrapped_virtual_nodes.discard(instance_id)
            node = {
                **(previous or {}),
                "node_id": event.get("node_id") or (previous or {}).get("node_id"),
                "instance_id": instance_id,
                "status": "offline",
                "reason": event.get("reason", "observer_consensus"),
            }
            emitted_type = "node_offline"
            removed.add(instance_id)
        self._notify(emitted_type, node, removed)
        return True

    def snapshot(self, reachable_only: bool = True) -> list[dict]:
        with self.lock:
            allowed = self._reachable_locked() if reachable_only else set(self.nodes)
            return [
                dict(node)
                for instance_id, node in self.nodes.items()
                if instance_id in allowed
            ]

    def relabel(self, seeds: set[str]) -> None:
        with self.lock:
            self._relabel_locked(seeds)

    def reachable(self) -> set[str]:
        with self.lock:
            return self._reachable_locked()

    def _apply_observer_edge(self, event: dict) -> None:
        action = event.get("action")
        source = dict(event.get("source") or {})
        target = dict(event.get("target") or {})
        source_instance_id = source.get("instance_id")
        target_instance_id = target.get("instance_id")
        generation = event.get("generation")
        if (
            action not in {"connected", "disconnected"}
            or not isinstance(source_instance_id, str)
            or not source_instance_id
            or not isinstance(target_instance_id, str)
            or not target_instance_id
            or source_instance_id == target_instance_id
            or not isinstance(generation, int)
        ):
            logging.warning("[拓扑] 忽略无效观察边事件: %s", event)
            return

        removed = set()
        duplicate_node_ids: dict[str, set[str]] = {}
        with self.lock:
            previous_source = self.nodes.get(source_instance_id)
            if generation < int(
                (previous_source or {}).get("observer_generation") or 0
            ):
                return
            if action == "connected":
                previous_target = self.nodes.get(target_instance_id)
                source = {
                    **(previous_source or {}), **source,
                    "network_id": (previous_source or {}).get("network_id"),
                    "status": "online",
                }
                target = {
                    **(previous_target or {}), **target,
                    "network_id": (previous_target or {}).get("network_id"),
                    "status": "online",
                }
                source_neighbors = set(source.get("observer_instances") or ())
                target_neighbors = set(target.get("observer_instances") or ())
                source_neighbors.add(target_instance_id)
                target_neighbors.add(source_instance_id)
                source["observer_instances"] = sorted(source_neighbors)
                target["observer_instances"] = sorted(target_neighbors)
                source["observer_generation"] = generation
                self.nodes[source_instance_id] = source
                self.nodes[target_instance_id] = target
                for endpoint_instance_id, endpoint in (
                    (source_instance_id, source),
                    (target_instance_id, target),
                ):
                    node_id = endpoint.get("node_id")
                    if not isinstance(node_id, str) or not node_id:
                        continue
                    matches = {
                        instance_id for instance_id, node in self.nodes.items()
                        if node.get("node_id") == node_id
                        and node.get("scope") != "virtual_node"
                    }
                    if len(matches) > 1:
                        duplicate_node_ids.setdefault(node_id, set()).add(
                            endpoint_instance_id
                        )
                self._relabel_locked({source_instance_id, target_instance_id})
            else:
                for instance_id, other_instance_id in (
                    (source_instance_id, target_instance_id),
                    (target_instance_id, source_instance_id),
                ):
                    node = self.nodes.get(instance_id)
                    if node is None:
                        continue
                    node = dict(node)
                    neighbors = set(node.get("observer_instances") or ())
                    neighbors.discard(other_instance_id)
                    node["observer_instances"] = sorted(neighbors)
                    if instance_id == source_instance_id:
                        node["observer_generation"] = generation
                    self.nodes[instance_id] = node
                reachable = self._reachable_locked()
                removed = set(self.nodes) - reachable
                for instance_id in removed:
                    self.nodes.pop(instance_id, None)
                self._relabel_locked(
                    {source_instance_id, target_instance_id} - removed
                )

        invalid_instances = self._probe_duplicate_nodes(duplicate_node_ids)
        if invalid_instances:
            with self.lock:
                for instance_id, node in tuple(self.nodes.items()):
                    if instance_id in invalid_instances:
                        self.nodes.pop(instance_id, None)
                        continue
                    neighbors = set(node.get("observer_instances") or ())
                    updated = neighbors - invalid_instances
                    if updated != neighbors:
                        self.nodes[instance_id] = {
                            **node, "observer_instances": sorted(updated),
                        }
                reachable = self._reachable_locked()
                invalid_instances.update(set(self.nodes) - reachable)
                for instance_id in invalid_instances:
                    self.nodes.pop(instance_id, None)
                self._relabel_locked(
                    {source_instance_id, target_instance_id} - invalid_instances
                )
            removed.update(invalid_instances)

        with self.lock:
            for instance_id in removed:
                self.remote_bootstrap_due.pop(instance_id, None)
                self.bootstrapped_virtual_nodes.discard(instance_id)
        self._notify("observer_edge_changed", {
            "source": source,
            "target": target,
            "action": action,
            "generation": generation,
        }, removed)

    def _probe_duplicate_nodes(
        self, duplicate_node_ids: dict[str, set[str]],
    ) -> set[str]:
        invalid_instances = set()
        for node_id, endpoint_instances in duplicate_node_ids.items():
            try:
                routes = C2CNodeTransport(
                    self.client, lambda: False
                ).route_probe_group(node_id, uuid.uuid4().hex, 10)
            except (
                OSError, TypeError, ValueError, ConnectionError,
                RuntimeError, TimeoutError,
            ) as error:
                logging.warning(
                    "[拓扑] 同名节点组探测失败，保留现状: node_id=%s error=%s",
                    node_id, error,
                )
                continue
            live_instances = endpoint_instances | {
                route.get("instance_id")
                for route in routes
                if isinstance(route, dict)
                and route.get("node_id") == node_id
                and isinstance(route.get("instance_id"), str)
                and route["instance_id"]
            }
            with self.lock:
                invalid_instances.update({
                    instance_id for instance_id, node in self.nodes.items()
                    if node.get("node_id") == node_id
                    and node.get("scope") != "virtual_node"
                    and instance_id not in live_instances
                })
        return invalid_instances

    def _relabel_locked(self, seeds: set[str]) -> None:
        local_instance_id = self.state.network_identity()[1]
        visited = set()
        for seed in seeds:
            if seed in visited or seed not in self.nodes:
                continue
            component = set()
            pending = [seed]
            while pending:
                instance_id = pending.pop()
                if instance_id in component or instance_id not in self.nodes:
                    continue
                component.add(instance_id)
                pending.extend(
                    self.nodes[instance_id].get("observer_instances", ())
                )
            visited.update(component)
            bridges = sorted(
                instance_id for instance_id in component
                if peer_has_capability(self.nodes[instance_id], "bridge")
            )
            if local_instance_id in component:
                network_id = bridges[0] if bridges else local_instance_id
            elif bridges and len(component) > 1:
                network_id = bridges[0]
            else:
                network_id = None
            for instance_id in component:
                self.nodes[instance_id]["network_id"] = network_id

    def _reachable_locked(self) -> set[str]:
        adjacency: dict[str, set[str]] = {}
        for instance_id, node in self.nodes.items():
            adjacency.setdefault(instance_id, set())
            for neighbor in node.get("observer_instances") or ():
                adjacency[instance_id].add(neighbor)
                adjacency.setdefault(neighbor, set()).add(instance_id)
            via = node.get("via")
            if isinstance(via, str) and via:
                adjacency[instance_id].add(via)
                adjacency.setdefault(via, set()).add(instance_id)
        reachable = set()
        pending = [self.state.network_identity()[1]]
        while pending:
            instance_id = pending.pop()
            if instance_id in reachable:
                continue
            reachable.add(instance_id)
            pending.extend(adjacency.get(instance_id, ()) - reachable)
        return reachable

    def _notify(self, event_type: str, node: dict, removed: set[str]) -> None:
        change = {
            "type": event_type,
            "node": node,
            "removed_instance_ids": sorted(removed),
        }
        for listener in tuple(self._listeners):
            try:
                listener(change)
            except Exception:
                logging.exception("[拓扑] 状态监听器处理失败")
