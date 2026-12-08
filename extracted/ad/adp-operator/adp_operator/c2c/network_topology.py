"""由完整扫描维护的进程内全局网络拓扑。"""

import logging
import threading
import time
import uuid
from collections import deque
from collections.abc import Callable
from typing import Optional

from adp_operator.c2c.capabilities import peer_has_capability
from adp_operator.c2c.node_context import C2CNodeTransport


TOPOLOGY_EVENTS: set[str] = set()
NODE_LIFECYCLE_EVENTS = {"node_online", "node_offline"}
RECONCILE_INTERVAL = 360
VIRTUAL_NODE_METADATA = {
    "scope", "owner_instance_id", "via", "entry_instance_id",
    "virtual_relation",
}


class C2CNetworkTopology:
    """周期或按需执行完整扫描，并维护唯一拓扑快照。"""

    def __init__(self, client) -> None:
        self.client = client
        self.registry = client.registry
        self.state = client.state
        self.nodes: dict[str, dict] = {}
        self._physical_instances: set[str] = set()
        self.virtual_links: dict[tuple[str, str], dict] = {}
        self.lock = threading.Lock()
        self._reconcile_lock = threading.Lock()
        self._listeners: list[Callable[[dict], None]] = []
        self._sync_thread: threading.Thread | None = None
        self._revision = 0
        self._complete = False
        self._offline_generations: dict[str, int] = {}

    def add_listener(self, listener: Callable[[dict], None]) -> None:
        self._listeners.append(listener)

    def seed(self, peers: dict[str, dict]) -> None:
        """兼容旧调用；拓扑不再从本地 Registry 种子增量构建。"""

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
        while not stop_event.wait(RECONCILE_INTERVAL):
            self.reconcile()

    def reconcile(self) -> dict:
        """立即执行与 360 秒周期任务完全相同的一次全量拓扑扫描。"""
        started_at = time.monotonic()
        with self._reconcile_lock:
            changed, removed = self._reconcile()
            with self.lock:
                node_count = len(self.nodes)
            self._notify("topology_reconciled", {}, removed)
        return {
            "type": "topology_reconcile_ack",
            "status": "ok",
            "changed": changed,
            "node_count": node_count,
            "removed_instance_ids": sorted(removed),
            "elapsed_ms": round((time.monotonic() - started_at) * 1000),
        }

    def _reconcile(self) -> tuple[bool, set[str]]:
        with self.lock:
            before_refs = dict(self.nodes)
            before = {
                instance_id: dict(node)
                for instance_id, node in self.nodes.items()
            }
            before_link_refs = dict(self.virtual_links)
            before_links = {
                key: dict(link) for key, link in self.virtual_links.items()
            }
        discovered, stable_networks, discovered_links = self.crawl()
        local_instance_id = self.state.network_identity()[1]
        local_network_id = discovered.get(local_instance_id, {}).get(
            "network_id", local_instance_id
        )
        removed = set()
        with self.lock:
            for instance_id, peer in discovered.items():
                if self.nodes.get(instance_id) is not before_refs.get(instance_id):
                    continue
                self.nodes[instance_id] = peer
                if peer.get("via"):
                    self._physical_instances.discard(instance_id)
                else:
                    self._physical_instances.add(instance_id)
            for link_key in tuple(self.virtual_links):
                if link_key in discovered_links:
                    continue
                if self.virtual_links.get(link_key) is not before_link_refs.get(
                    link_key
                ):
                    continue
                self.virtual_links.pop(link_key, None)
            for link_key, link in discovered_links.items():
                if self.virtual_links.get(link_key) is before_link_refs.get(
                    link_key
                ):
                    self.virtual_links[link_key] = link
            for instance_id in before:
                if self.nodes.get(instance_id) is not before_refs.get(instance_id):
                    continue
                if instance_id in discovered:
                    continue
                self._physical_instances.discard(instance_id)
                remaining_links = [
                    link for (_, target_instance_id), link
                    in self.virtual_links.items()
                    if target_instance_id == instance_id
                ]
                if remaining_links:
                    self.nodes[instance_id] = dict(
                        remaining_links[0]["node"]
                    )
                else:
                    self.nodes.pop(instance_id, None)
                    removed.add(instance_id)
            for instance_id in tuple(self.nodes):
                if (
                    instance_id in self._physical_instances
                    or any(
                        target_instance_id == instance_id
                        for _, target_instance_id in self.virtual_links
                    )
                ):
                    continue
                self.nodes.pop(instance_id, None)
                removed.add(instance_id)
            reachable = self._reachable_instances(
                self.nodes,
                self.virtual_links,
                local_instance_id,
            )
            for instance_id in set(self.nodes) - reachable:
                self.nodes.pop(instance_id, None)
                self._physical_instances.discard(instance_id)
                removed.add(instance_id)
            for link_key in tuple(self.virtual_links):
                if set(link_key) <= reachable:
                    continue
                self.virtual_links.pop(link_key, None)
            self._relabel_locked(reachable)
            self._complete = (
                bool(discovered) and local_network_id in stable_networks
            )
            changed = (
                self.nodes != before
                or self.virtual_links != before_links
            )
        return changed, removed

    def crawl(
        self,
        start: Optional[
            tuple[
                str, str, Optional[str], Optional[str], Optional[str],
                Optional[str],
            ]
        ] = None,
    ) -> tuple[
        dict[str, dict], set[str], dict[tuple[str, str], dict],
    ]:
        node_id, instance_id = self.state.identity()
        _, local_instance_id = self.state.network_identity()
        pending = [
            start
            if start is not None
            else (
                local_instance_id, local_instance_id,
                None, None, None, None,
            )
        ]
        visited = set()
        discovered = {}
        discovered_links = {}
        unstable_networks = set()
        while pending:
            (
                target_instance_id,
                network_id,
                provider_instance_id,
                owner_instance_id,
                relation,
                entry_instance_id,
            ) = pending.pop()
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
                    and not peer.get("via")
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
                observers = peer.get("observer_instances")
                if (
                    not isinstance(observers, list)
                    or not all(
                        isinstance(value, str) and value
                        for value in observers
                    )
                    or peer.get("observer_topology_stable") is not True
                ):
                    unstable_networks.add(network_id)
                    observers = [] if not isinstance(observers, list) else [
                        value for value in observers
                        if isinstance(value, str) and value
                    ]
                if owner_instance_id is not None:
                    if provider_instance_id is not None:
                        discovered[target_instance_id].update({
                            "via": owner_instance_id,
                            "bridge_gateway": provider_instance_id,
                        })
                        discovered_links[(
                            provider_instance_id, target_instance_id,
                        )] = {
                            "owner_instance_id": owner_instance_id,
                            "entry_instance_id": entry_instance_id,
                            "virtual_relation": relation,
                            "node": dict(discovered[target_instance_id]),
                        }
                pending.extend(
                    (neighbor, network_id, None, None, None, None)
                    for neighbor in observers
                )
                for virtual_peer_id, virtual_peer in peers.items():
                    # `via` 也用于普通目录的间接路由，不能据此把物理节点
                    # 认作虚拟节点。只有父层明确登记的 virtual_node 才能
                    # 产生跨父层边并携带 owner Generation 跳点。
                    if virtual_peer.get("scope") != "virtual_node":
                        continue
                    via = virtual_peer.get("via")
                    virtual_instance_id = virtual_peer.get("instance_id")
                    if (
                        not isinstance(via, str)
                        or not via
                        or not isinstance(virtual_instance_id, str)
                        or not virtual_instance_id
                    ):
                        continue
                    virtual_snapshot = {
                        "node_id": (
                            virtual_peer.get("node_id") or virtual_peer_id
                        ),
                        **virtual_peer,
                        "bridge_gateway": target_instance_id,
                        "network_id": virtual_instance_id,
                        "status": "online",
                        "_lifecycle_generation": int(
                            virtual_peer.get("observer_generation") or 0
                        ),
                    }
                    discovered.setdefault(
                        virtual_instance_id, virtual_snapshot
                    )
                    discovered_links[(
                        target_instance_id, virtual_instance_id,
                    )] = {
                        "owner_instance_id": via,
                        "entry_instance_id": virtual_peer.get(
                            "entry_instance_id"
                        ),
                        "virtual_relation": virtual_peer.get(
                            "virtual_relation"
                        ),
                        "node": dict(virtual_snapshot),
                    }
                    pending.append((
                        virtual_instance_id,
                        virtual_instance_id,
                        target_instance_id,
                        via,
                        virtual_peer.get("virtual_relation"),
                        virtual_peer.get("entry_instance_id"),
                    ))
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
        return discovered, stable_networks, discovered_links

    def consume(self, envelope: dict) -> bool:
        event = dict(envelope.get("event") or {})
        event_type = event.get("type")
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
        with self.lock:
            if event_type == "node_online":
                offline_generation = self._offline_generations.get(
                    instance_id
                )
                if (
                    offline_generation is not None
                    and generation <= offline_generation
                ):
                    return True
                previous = self.nodes.get(instance_id) or {}
                previous_lifecycle_generation = previous.get(
                    "_lifecycle_generation"
                )
                previous_generation = (
                    previous_lifecycle_generation
                    if isinstance(previous_lifecycle_generation, int)
                    else -1
                )
                if generation < previous_generation:
                    return True
                self._offline_generations.pop(instance_id, None)
                node = {
                    key: value for key, value in previous.items()
                    if key not in VIRTUAL_NODE_METADATA
                }
                node.update({
                    key: value
                    for key, value in (event.get("node") or {}).items()
                    if key not in VIRTUAL_NODE_METADATA
                })
                node.update({
                    "node_id": event.get("node_id") or node.get("node_id"),
                    "instance_id": instance_id,
                    "status": "online",
                    "_lifecycle_generation": generation,
                })
                if "observer_instances" not in node and isinstance(
                    event.get("observers"), list
                ):
                    node["observer_instances"] = list(event["observers"])
                self.nodes[instance_id] = node
                self._physical_instances.add(instance_id)
            else:
                previous = self.nodes.pop(instance_id, None)
                previous_lifecycle_generation = (previous or {}).get(
                    "_lifecycle_generation"
                )
                previous_generation = (
                    previous_lifecycle_generation
                    if isinstance(previous_lifecycle_generation, int)
                    else -1
                )
                if (
                    event.get("reason") != "graceful_leave"
                    and generation < previous_generation
                ):
                    if previous is not None:
                        self.nodes[instance_id] = previous
                    return True
                self._offline_generations[instance_id] = max(
                    generation,
                    previous_generation,
                    self._offline_generations.get(instance_id, -1),
                )
                self._physical_instances.discard(instance_id)
                for link_key in tuple(self.virtual_links):
                    if instance_id in link_key:
                        self.virtual_links.pop(link_key, None)
                stale_identifiers = {
                    instance_id,
                    event.get("node_id"),
                    (previous or {}).get("node_id"),
                } - {None}
                for node in self.nodes.values():
                    for field in (
                        "observer_instances", "tcp_neighbors", "neighbors",
                        "bridge_neighbors",
                    ):
                        values = node.get(field)
                        if isinstance(values, list):
                            node[field] = [
                                value for value in values
                                if value not in stale_identifiers
                            ]
                removed.add(instance_id)
            self._relabel_locked(set(self.nodes))
            self._complete = False

        self._notify("topology_reconciled", {}, removed)
        return True

    def snapshot(self, reachable_only: bool = False) -> list[dict]:
        with self.lock:
            allowed = self._reachable_locked() if reachable_only else set(self.nodes)
            return [
                dict(node)
                for instance_id, node in self.nodes.items()
                if instance_id in allowed
            ]

    def lookup_routes(
        self, source_instance_id: str, identifier: str,
    ) -> dict:
        """从当前拓扑快照返回路径；不触发新的全网探测。"""
        if not isinstance(source_instance_id, str) or not source_instance_id:
            raise ValueError("source_instance_id 必须是非空字符串")
        if not isinstance(identifier, str) or not identifier:
            raise ValueError("identifier 必须是非空字符串")
        with self.lock:
            nodes = {
                instance_id: dict(node)
                for instance_id, node in self.nodes.items()
            }
            virtual_links = {
                key: dict(link) for key, link in self.virtual_links.items()
            }
            revision = self._revision
            complete = self._complete
        (
            adjacency,
            generations,
            edge_routes,
            graph_complete,
        ) = self._parent_graph(nodes, virtual_links)
        complete = (
            complete
            and graph_complete
            and source_instance_id in adjacency
        )

        previous: dict[str, str | None] = {source_instance_id: None}
        pending = (
            deque([source_instance_id])
            if source_instance_id in adjacency else deque()
        )
        while pending:
            current = pending.popleft()
            for neighbor in sorted(adjacency.get(current, ())):
                if neighbor in previous:
                    continue
                previous[neighbor] = current
                pending.append(neighbor)

        def parent_path_to(target: str) -> list[str] | None:
            if target not in previous:
                return None
            path = []
            current = target
            while current is not None:
                path.append(current)
                current = previous[current]
            return list(reversed(path))

        def expand_parent_path(path: list[str] | None) -> list[str] | None:
            if path is None:
                return None
            route = [path[0]]
            for left, right in zip(path, path[1:]):
                route.extend(edge_routes.get((left, right), ()))
                route.append(right)
            return route

        routes = []
        for member_instance_id, generation in generations.items():
            if identifier not in {
                generation.get("operator_name"), member_instance_id,
            }:
                continue
            parent_path = parent_path_to(generation["parent_instance_id"])
            route = expand_parent_path(parent_path)
            if route is None:
                continue
            route.append(member_instance_id)
            routes.append({
                "node_id": generation["node_id"],
                "operator_name": generation.get("operator_name"),
                "instance_id": member_instance_id,
                "weight": generation.get("weight", "medium"),
                "connection_count": generation.get("connection_count", 0),
                "route": route,
            })
        if not routes:
            for parent_instance_id, node in nodes.items():
                if identifier not in {
                    parent_instance_id,
                    node.get("node_id"),
                }:
                    continue
                route = expand_parent_path(parent_path_to(parent_instance_id))
                if route is None:
                    continue
                routes.append({
                    "node_id": node.get("node_id") or parent_instance_id,
                    "operator_name": node.get("operator_name"),
                    "instance_id": parent_instance_id,
                    "weight": node.get("weight", "medium"),
                    "connection_count": node.get("connection_count", 0),
                    "route": route,
                })
        routes.sort(key=lambda item: (
            {"high": 0, "medium": 1, "low": 2}.get(item["weight"], 1),
            len(item["route"]),
            item["instance_id"],
        ))
        return {
            "routes": routes,
            "topology_revision": revision,
            "complete": complete,
        }

    def relabel(self, seeds: set[str]) -> None:
        with self.lock:
            self._relabel_locked(seeds)

    def reachable(self) -> set[str]:
        with self.lock:
            return self._reachable_locked()

    def _relabel_locked(self, seeds: set[str]) -> None:
        local_instance_id = self.state.network_identity()[1]
        adjacency = {
            instance_id: set() for instance_id in self.nodes
        }
        for instance_id, node in self.nodes.items():
            for neighbor in node.get("observer_instances") or ():
                if neighbor not in self.nodes:
                    continue
                adjacency[instance_id].add(neighbor)
                adjacency[neighbor].add(instance_id)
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
                pending.extend(adjacency[instance_id] - component)
            visited.update(component)
            bridges = sorted(
                instance_id for instance_id in component
                if peer_has_capability(self.nodes[instance_id], "bridge")
            )
            if local_instance_id in component:
                network_id = bridges[0] if bridges else local_instance_id
            elif bridges:
                network_id = bridges[0]
            else:
                known_network_ids = sorted({
                    value
                    for instance_id in component
                    if isinstance(
                        value := self.nodes[instance_id].get("network_id"),
                        str,
                    ) and value
                })
                network_id = (
                    known_network_ids[0]
                    if known_network_ids else min(component)
                )
            for instance_id in component:
                self.nodes[instance_id]["network_id"] = network_id

    def _reachable_locked(self) -> set[str]:
        return self._reachable_instances(
            self.nodes,
            self.virtual_links,
            self.state.network_identity()[1],
        )

    @classmethod
    def _reachable_instances(
        cls,
        nodes: dict[str, dict],
        virtual_links: dict[tuple[str, str], dict],
        entry_instance_id: str,
    ) -> set[str]:
        adjacency, _, _, _ = cls._parent_graph(
            nodes, virtual_links
        )
        reachable = set()
        pending = [entry_instance_id]
        while pending:
            instance_id = pending.pop()
            if instance_id in reachable:
                continue
            reachable.add(instance_id)
            pending.extend(adjacency.get(instance_id, set()) - reachable)
        return reachable & set(nodes)

    @staticmethod
    def _parent_graph(
        nodes: dict[str, dict],
        virtual_links: dict[tuple[str, str], dict],
    ) -> tuple[
        dict[str, set[str]],
        dict[str, dict],
        dict[tuple[str, str], tuple[str, ...]],
        bool,
    ]:
        """构建纯父层图，并单独保存跨父层边所需的 Generation 跳点。"""
        adjacency: dict[str, set[str]] = {
            instance_id: set() for instance_id in nodes
        }
        generations: dict[str, dict] = {}
        edge_routes: dict[tuple[str, str], tuple[str, ...]] = {}

        def connect(left: str, right: str) -> None:
            adjacency.setdefault(left, set()).add(right)
            adjacency.setdefault(right, set()).add(left)

        for parent_instance_id, node in nodes.items():
            for neighbor in node.get("observer_instances") or ():
                if neighbor in nodes:
                    connect(parent_instance_id, neighbor)
            operator_info = node.get("operator_info") or {}
            for member in operator_info.get("members") or ():
                if not isinstance(member, dict):
                    continue
                business = member.get("business") or {}
                member_generations = business.get("generations")
                if not isinstance(member_generations, list):
                    member_generations = [member]
                for generation in member_generations:
                    if not isinstance(generation, dict):
                        continue
                    member_instance_id = generation.get("instance_id")
                    business_status = generation.get(
                        "status", member.get("business_status")
                    )
                    if (
                        not isinstance(member_instance_id, str)
                        or not member_instance_id
                        or business_status in {"offline", "terminated"}
                    ):
                        continue
                    generations[member_instance_id] = {
                        **member,
                        **generation,
                        "operator_name": member.get("operator_name"),
                        "business_status": business_status,
                        "node_id": (
                            node.get("node_id") or parent_instance_id
                        ),
                        "parent_instance_id": parent_instance_id,
                    }
        complete = True
        for (
            provider_instance_id, virtual_instance_id
        ), link in virtual_links.items():
            owner_instance_id = link.get("owner_instance_id")
            if (
                not isinstance(owner_instance_id, str)
                or not isinstance(provider_instance_id, str)
                or provider_instance_id not in nodes
                or virtual_instance_id not in nodes
            ):
                complete = False
                continue
            route_hops = [owner_instance_id]
            if link.get("virtual_relation") == "bridge":
                entry_instance_id = link.get("entry_instance_id")
                if not isinstance(entry_instance_id, str) or not entry_instance_id:
                    complete = False
                    continue
                route_hops.append(entry_instance_id)
            connect(provider_instance_id, virtual_instance_id)
            edge_routes[(provider_instance_id, virtual_instance_id)] = tuple(
                route_hops
            )
            edge_routes[(virtual_instance_id, provider_instance_id)] = tuple(
                reversed(route_hops)
            )
        return adjacency, generations, edge_routes, complete

    def _notify(self, event_type: str, node: dict, removed: set[str]) -> None:
        with self.lock:
            self._revision += 1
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
