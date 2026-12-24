"""基于双观察者 TCP 会话的 C2C 节点存活检测。"""
from __future__ import annotations

import logging
import threading
import time
from typing import Any

from adp_operator.c2c.protocol import connection_closed, send_json
from adp_operator.c2c.socket_channel import read_json_response_line


OBSERVE_INTERVAL = 10
OBSERVER_LEASE = 30
STABLE_OBSERVER_COUNT = 2
# 两条目标边之外，换边时可能还保留两条旧边。需要先接入目标边，
# 才能按接收方确认的裁撤协议关闭旧边，避免三条旧边占满后互相等待。
MAX_OBSERVER_CONNECTIONS = 4
STARTUP_GRACE = 10
CONSECUTIVE_FAILURE_LIMIT = 3
TRIM_RECONNECT_SUPPRESSION = 60


class LivenessMonitor:
    def __init__(self, registry, state, event_bus, stop_event) -> None:
        self.registry = registry
        self.state = state
        self.event_bus = event_bus
        self.stop_event = stop_event
        self._lock = threading.Lock()
        self._observers: dict[str, dict[str, Any]] = {}
        self._formal_observers: set[str] = set()
        self._generation = 0
        self._snapshots: dict[str, dict[str, Any]] = {}
        self._suspects: dict[tuple[str, int], set[str]] = {}
        self._consecutive_failures: dict[
            tuple[str, int, str], dict[str, float | int]
        ] = {}
        # 当前观察者已经提交 suspect 证据、正在等待全体观察者共识的目标。
        # 这里只阻止重复观察连接；权威下线后仍由 Registry 负责真正删除。
        self._observation_blacklist: set[str] = set()
        self._offline: set[str] = set()
        self._online_announced: set[str] = set()
        self._connections = {}
        self._connection_instances: dict[str, str] = {}
        self._connection_endpoints: dict[str, tuple[str, int]] = {}
        self._connection_started: dict[str, float] = {}
        self._peer_observation: dict[str, dict[str, Any]] = {}
        self._trimmed_until: dict[str, float] = {}
        self._ready_at = float("inf")
        self.event_bus.add_listener(self._on_event)
        self.registry.add_listener(self._on_peer_updated)

    def _on_peer_updated(self, peer_id, peer, previous) -> None:
        instance_id = peer.get("instance_id")
        if (
            not previous or not instance_id
            or previous.get("instance_id") != instance_id
            or peer.get("via") or previous.get("via")
            or peer.get("reverse") or previous.get("reverse")
            or not peer.get("ip") or not peer.get("port")
            or (previous.get("ip"), previous.get("port")) == (peer["ip"], peer["port"])
        ):
            return
        # 旧地址的连续失败不能阻止尝试新地址。通告本身不能充当存活证据。
        with self._lock:
            self._observation_blacklist.discard(instance_id)
            for key in list(self._consecutive_failures):
                if key[0] == instance_id:
                    self._consecutive_failures.pop(key)
        self.registry.set_observer_topology_stable(False)

    def run(self) -> None:
        try:
            # TCP 已监听并完成首次上线广播后，给算子和同批节点留出启动时间。
            self._ready_at = time.monotonic() + STARTUP_GRACE
            if self.stop_event.wait(max(0, self._ready_at - time.monotonic())):
                return
            while not self.stop_event.is_set():
                self._prune_closed_observers()
                desired = self._select_targets()
                self._refresh_outbound_connections()
                self._connect_missing_neighbors(desired)
                self._promote_stable_neighbors(desired)
                with self._lock:
                    relationships = sorted(self._relationship_instances_locked())
                    inbound = sorted(self._observers)
                    outbound = dict(sorted(self._connection_instances.items()))
                if len(relationships) > STABLE_OBSERVER_COUNT:
                    logging.info(
                        "[存活] 观察选边超额: own=%s direct=%s desired=%s "
                        "relationships=%s inbound=%s outbound=%s",
                        self.state.identity()[1],
                        sorted((peer_id, peer.get("instance_id")) for peer_id, peer
                               in self.registry.direct_peers().items()),
                        sorted((peer_id, peer["instance_id"]) for peer_id, peer
                               in desired.items()),
                        relationships, inbound, outbound,
                    )
                self._close_obsolete_connections(desired)
                self._update_registry_neighbors()
                self._update_topology_stability(desired)
                self._expire_leases(time.monotonic())
                self.stop_event.wait(OBSERVE_INTERVAL)
        finally:
            self.registry.remove_listener(self._on_peer_updated)
            for peer_id, connection in list(self._connections.items()):
                connection.close()
            self._connections.clear()
            self._connection_instances.clear()
            self._connection_endpoints.clear()
            self._connection_started.clear()
            self._peer_observation.clear()
            self._trimmed_until.clear()
            self.registry.tcp_neighbors = ()
            self.registry.observer_instances = ()
            self.registry.observer_generation = self._generation
            self.registry.set_observer_topology_stable(False)

    def _prune_closed_observers(self) -> None:
        with self._lock:
            candidates = [
                (instance_id, observer.get("session"))
                for instance_id, observer in self._observers.items()
            ]
        for instance_id, session in candidates:
            if session is None or connection_closed(session):
                self.unregister_observer(instance_id, session)

    def register_observer(
        self, instance_id: str, node_id: str, session=None
    ) -> dict[str, Any] | None:
        now = time.monotonic()
        own_node_id, own_instance_id = self.state.identity()
        if node_id == own_node_id or instance_id == own_instance_id:
            return None
        # 对端能主动建立合法 observe 会话，已经证明该实例恢复可达。
        with self._lock:
            self._observation_blacklist.discard(instance_id)
        desired = self._desired_instance_ids({instance_id: node_id})
        with self._lock:
            previous = self._observers.get(instance_id)
            relationships = self._relationship_instances_locked()
            if (
                previous is None
                and instance_id not in relationships
                and len(relationships) >= MAX_OBSERVER_CONNECTIONS
            ):
                logging.info(
                    "[存活] 拒绝入站观察: own=%s peer=%s desired=%s "
                    "relationships=%s",
                    own_instance_id, instance_id, sorted(desired),
                    sorted(relationships),
                )
                return None
            if previous is None and len(relationships) >= STABLE_OBSERVER_COUNT:
                logging.info(
                    "[存活] 接纳第三条入站观察: own=%s peer=%s desired=%s "
                    "relationships=%s",
                    own_instance_id, instance_id, sorted(desired),
                    sorted(relationships),
                )
            self._promote_stable_locked(desired)
            changed = previous is None or previous.get("node_id") != node_id
            connected_at = (
                previous.get("connected_at", now)
                if previous is not None and previous.get("session") is session
                else now
            )
            if changed:
                self._observers[instance_id] = {
                    "node_id": node_id,
                    "last_seen": now,
                    "session": session,
                    "connected_at": connected_at,
                }
            else:
                previous["last_seen"] = now
                previous["session"] = session
                previous["connected_at"] = connected_at
            self._promote_stable_locked(desired)
            snapshot = self._own_snapshot_locked(desired)
        self.registry.update_instance_runtime(instance_id, {}, refresh=True)
        if changed:
            self.registry.set_observer_topology_stable(False)
        self._update_registry_neighbors()
        return snapshot

    def unregister_observer(self, instance_id: str, session=None) -> None:
        peer = None
        with self._lock:
            current = self._observers.get(instance_id)
            if current is None or (
                session is not None and current.get("session") is not session
            ):
                return
            peer = {
                "instance_id": instance_id,
                "node_id": current.get("node_id"),
            }
            self._observers.pop(instance_id, None)
            should_suspect = (
                instance_id in self._formal_observers
                and instance_id not in self._connection_instances.values()
            )
        self.registry.set_observer_topology_stable(False)
        self._update_registry_neighbors()
        if should_suspect:
            self._publish_suspect(peer)

    def close_observer_if_obsolete(self, instance_id: str, session) -> bool:
        """接收方在确认时重新检查换边条件，避免依据过期快照裁边。"""
        desired = self._desired_instance_ids({instance_id: ""})
        with self._lock:
            current = self._observers.get(instance_id)
            if current is None or current.get("session") is not session:
                return False
            relationships = self._relationship_instances_locked()
            if instance_id in desired or not desired <= relationships - {instance_id}:
                return False
            if len(relationships) > STABLE_OBSERVER_COUNT:
                oldest = self._oldest_obsolete_locked(desired)
                if oldest is None or oldest[0] != instance_id:
                    return False
            self._observers.pop(instance_id, None)
            self._promote_stable_locked(desired)
        self.registry.set_observer_topology_stable(False)
        self._update_registry_neighbors()
        return True

    def _select_targets(
        self, exclude_instance_ids: set[str] | None = None
    ) -> dict[str, dict[str, Any]]:
        own_node_id, own_instance_id = self.state.identity()
        ready_before = time.time() - STARTUP_GRACE
        direct_peers = self.registry.direct_peers()
        with self._lock:
            observation_blacklist = set(self._observation_blacklist)
            now = time.monotonic()
            for instance_id, until in list(self._trimmed_until.items()):
                if until <= now:
                    self._trimmed_until.pop(instance_id, None)
            trimmed = set(self._trimmed_until)
        peers = {
            peer_id: peer
            for peer_id, peer in direct_peers.items()
            if isinstance(peer.get("instance_id"), str)
            and peer["instance_id"] not in observation_blacklist
            and peer["instance_id"] not in trimmed
            and peer["instance_id"] not in (exclude_instance_ids or ())
            and peer_id != own_node_id
            and peer["instance_id"] != own_instance_id
            and peer.get("port")
            and not peer.get("reverse")
            and not peer.get("observer_exempt")
            and (
                not isinstance(peer.get("started_at"), (int, float))
                or peer["started_at"] <= ready_before
            )
        }
        if not peers:
            return {}
        by_instance = {peer["instance_id"]: peer_id for peer_id, peer in peers.items()}
        ring = sorted([own_instance_id, *by_instance])
        position = ring.index(own_instance_id)
        neighbor_instances = {
            ring[(position - 1) % len(ring)],
            ring[(position + 1) % len(ring)],
        } - {own_instance_id}
        return {
            by_instance[instance_id]: peers[by_instance[instance_id]]
            for instance_id in neighbor_instances
        }

    def _desired_instance_ids(
        self, extra: dict[str, str] | None = None
    ) -> set[str]:
        _, own_instance_id = self.state.identity()
        instances = {
            peer["instance_id"]
            for peer in self._select_targets().values()
        }
        if extra:
            own_node_id, _ = self.state.identity()
            all_instances = {
                peer["instance_id"]
                for peer_id, peer in self.registry.direct_peers().items()
                if isinstance(peer.get("instance_id"), str)
                and peer_id != own_node_id
                and peer["instance_id"] != own_instance_id
                and not peer.get("reverse")
                and not peer.get("observer_exempt")
            }
            all_instances.update(extra)
            all_instances.add(own_instance_id)
            ring = sorted(all_instances)
            position = ring.index(own_instance_id)
            instances = {
                ring[(position - 1) % len(ring)],
                ring[(position + 1) % len(ring)],
            } - {own_instance_id}
        return instances

    def _relationship_instances_locked(self) -> set[str]:
        return set(self._observers) | set(self._connection_instances.values())

    def _relationship_node_ids_locked(self) -> set[str]:
        node_ids = {
            observer["node_id"]
            for observer in self._observers.values()
            if isinstance(observer.get("node_id"), str)
        }
        node_ids.update(self._connections)
        return node_ids

    def _update_registry_neighbors(self) -> None:
        with self._lock:
            neighbors = tuple(sorted(self._relationship_node_ids_locked()))
            observer_instances = tuple(sorted(
                self._relationship_instances_locked()
            ))
        if (
            self.registry.tcp_neighbors == neighbors
            and self.registry.observer_instances == observer_instances
            and self.registry.observer_generation == self._generation
        ):
            return
        self.registry.tcp_neighbors = neighbors
        self.registry.observer_instances = observer_instances
        self.registry.observer_generation = self._generation
        self.state.identity_changed.set()

    def _update_topology_stability(
        self, desired: dict[str, dict[str, Any]]
    ) -> None:
        desired_instances = {peer["instance_id"] for peer in desired.values()}
        own_node_id, own_instance_id = self.state.identity()
        ready_before = time.time() - STARTUP_GRACE
        known_physical_peers = [
            peer
            for peer_id, peer in self.registry.direct_peers().items()
            if isinstance(peer.get("instance_id"), str)
            and peer_id != own_node_id
            and peer["instance_id"] != own_instance_id
            and not peer.get("reverse")
            and not peer.get("observer_exempt")
        ]
        startup_converged = all(
            not isinstance(peer.get("started_at"), (int, float))
            or peer["started_at"] <= ready_before
            for peer in known_physical_peers
        )
        with self._lock:
            stable = (
                startup_converged
                and desired_instances <= self._relationship_instances_locked()
                and self._formal_observers == desired_instances
            )
        self.registry.set_observer_topology_stable(stable)

    def _refresh_outbound_connections(self) -> None:
        for peer_id in list(self._connections):
            peer = self.registry.get(peer_id)
            if peer is None:
                self._drop_outbound(peer_id)
                continue
            with self._lock:
                connected_instance_id = self._connection_instances.get(
                    peer_id
                )
                endpoint = self._connection_endpoints.get(peer_id)
            current_instance_id = peer.get("instance_id")
            if current_instance_id != connected_instance_id:
                self._drop_outbound(peer_id)
                logging.info(
                    "[存活] 节点实例已替换，关闭旧观察连接: "
                    "peer_node=%s old_instance=%s new_instance=%s",
                    peer_id, connected_instance_id, current_instance_id,
                )
                continue
            # 在观察线程内切换连接，避免发现线程关闭正在读写的 socket。
            # 本轮 _connect_missing_neighbors 会按选边结果连接新地址。
            if endpoint is not None and endpoint != (peer.get("ip"), peer.get("port")):
                self._drop_outbound(peer_id)
                continue
            self._observe(peer_id, peer)

    def _connect_missing_neighbors(
        self, desired: dict[str, dict[str, Any]]
    ) -> None:
        for peer_id, peer in desired.items():
            peer_instance_id = peer["instance_id"]
            with self._lock:
                relationships = self._relationship_instances_locked()
            if peer_instance_id in relationships:
                continue
            # 先接入缺失的目标边，再裁撤旧边；两条旧边尚未裁撤时
            # 可能短暂需要第 4 条连接。
            if len(relationships) >= MAX_OBSERVER_CONNECTIONS:
                continue
            self._observe(peer_id, peer)

    def _promote_stable_locked(self, desired: set[str]) -> bool:
        relationships = self._relationship_instances_locked()
        formal_count = min(STABLE_OBSERVER_COUNT, len(desired))
        if desired <= relationships:
            target = set(desired)
        else:
            target = set()
            for instance_id in sorted(desired & relationships):
                if len(target) >= formal_count:
                    break
                target.add(instance_id)
            for instance_id in sorted(self._formal_observers & relationships):
                if len(target) >= formal_count:
                    break
                target.add(instance_id)
            if len(target) < formal_count:
                return False
        if target == self._formal_observers:
            return False
        self._formal_observers = target
        self._generation += 1
        return True

    def _promote_stable_neighbors(
        self, desired: dict[str, dict[str, Any]]
    ) -> None:
        desired_instances = {peer["instance_id"] for peer in desired.values()}
        with self._lock:
            self._promote_stable_locked(desired_instances)

    def _close_obsolete_connections(
        self, desired: dict[str, dict[str, Any]]
    ) -> None:
        desired_instances = {peer["instance_id"] for peer in desired.values()}
        own_instance_id = self.state.identity()[1]
        with self._lock:
            relationships = self._relationship_instances_locked()
            nominations = [
                (instance_id, self._connection_started.get(peer_id, float("inf")))
                for peer_id, instance_id in self._connection_instances.items()
                if (view := self._peer_observation.get(instance_id))
                and view["ready"]
                and view["relationship_count"] > STABLE_OBSERVER_COUNT
                and view["trim_candidate"] == own_instance_id
            ]
        if nominations:
            nominated_instance = min(nominations, key=lambda item: (item[1], item[0]))[0]
            if len(relationships - {nominated_instance}) < STABLE_OBSERVER_COUNT:
                replacement = self._select_targets({nominated_instance})
                self._connect_missing_neighbors(replacement)
        with self._lock:
            relationships = self._relationship_instances_locked()
            requested = [
                (instance_id, peer_id,
                 self._connection_started.get(peer_id, float("inf")))
                for peer_id, instance_id in self._connection_instances.items()
                if (view := self._peer_observation.get(instance_id))
                and view["ready"]
                and view["relationship_count"] > STABLE_OBSERVER_COUNT
                and view["trim_candidate"] == own_instance_id
                # 对端的超额不能以本节点跌破两条观察边为代价。
                and len(relationships - {instance_id}) >= STABLE_OBSERVER_COUNT
            ]
            remote_requested = bool(requested)
            if remote_requested:
                oldest = min(
                    requested, key=lambda item: (item[2], item[0])
                )
            elif (
                len(relationships) > STABLE_OBSERVER_COUNT
                and desired_instances <= relationships
            ):
                oldest = self._oldest_obsolete_locked(desired_instances)
            else:
                return
            if oldest is None:
                return
            instance_id, peer_id, _ = oldest
            # 每条边仅由建立 TCP 的一端裁撤；入站边等待其发起方处理。
            if peer_id is None:
                return
            peer_view = self._peer_observation.get(instance_id)
            if not peer_view or not peer_view["ready"]:
                return
            if not remote_requested:
                if own_instance_id in peer_view["desired"]:
                    return
                if (
                    peer_view["relationship_count"] > STABLE_OBSERVER_COUNT
                    and peer_view["trim_candidate"] != own_instance_id
                ):
                    return
            connection = self._connections.get(peer_id)
        if connection is None:
            return
        acknowledged = False
        response = {}
        try:
            send_json(connection, {"type": "observe_end", "reason": "planned_trim"})
            response = read_json_response_line(connection)
            acknowledged = (
                response.get("type") == "observe_end_ack"
                and response.get("status") == "ok"
            )
        except (OSError, ConnectionError, ValueError, TimeoutError):
            logging.warning(
                "[存活] 观察连接主动关闭未获确认: own=%s peer=%s",
                own_instance_id, instance_id,
            )
        if acknowledged:
            if remote_requested:
                with self._lock:
                    self._trimmed_until[instance_id] = (
                        time.monotonic() + TRIM_RECONNECT_SUPPRESSION
                    )
            self._drop_outbound(peer_id)
            logging.info(
                "[存活] 发起方关闭观察连接: own=%s peer=%s "
                "requested_by_peer=%s reconnect_suppression=%ss "
                "desired=%s relationships=%s",
                own_instance_id, instance_id,
                remote_requested,
                TRIM_RECONNECT_SUPPRESSION if remote_requested else 0,
                sorted(desired_instances), sorted(relationships),
            )
        elif response.get("status") == "rejected":
            logging.info(
                "[存活] 对端拒绝裁撤观察连接: own=%s peer=%s",
                own_instance_id, instance_id,
            )
        else:
            self._drop_outbound(peer_id)

    def _oldest_obsolete_locked(
        self, desired_instances: set[str]
    ) -> tuple[str, str | None, float] | None:
        candidates: list[tuple[str, str | None, float]] = []
        for instance_id, observer in self._observers.items():
            if instance_id not in desired_instances:
                candidates.append((
                    instance_id, None, observer.get("connected_at", float("inf")),
                ))
        for peer_id, instance_id in self._connection_instances.items():
            if instance_id not in desired_instances:
                candidates.append((
                    instance_id, peer_id,
                    self._connection_started.get(peer_id, float("inf")),
                ))
        return min(candidates, key=lambda item: (item[2], item[0])) if candidates else None

    def _drop_outbound(self, peer_id: str) -> None:
        with self._lock:
            connection = self._connections.pop(peer_id, None)
            instance_id = self._connection_instances.pop(peer_id, None)
            self._connection_endpoints.pop(peer_id, None)
            self._connection_started.pop(peer_id, None)
            if instance_id is not None:
                self._peer_observation.pop(instance_id, None)
        if connection is None:
            return
        self.registry.set_observer_topology_stable(False)
        connection.close()

    def resolve_duplicate_observer(self, instance_id: str) -> bool:
        """Keep one TCP session when both peers initiated an observation."""
        _, own_instance_id = self.state.identity()
        with self._lock:
            inbound = self._observers.get(instance_id)
            outbound_peer = next((
                peer_id for peer_id, connected_instance in
                self._connection_instances.items()
                if connected_instance == instance_id
            ), None)
            if inbound is None or outbound_peer is None:
                return False
            if own_instance_id < instance_id:
                # Both sides choose the smaller instance as the initiator.
                self._observers.pop(instance_id, None)
                discarded = inbound.get("session")
                outbound_peer = None
            else:
                discarded = None
        if outbound_peer is not None:
            self._drop_outbound(outbound_peer)
        elif discarded is not None:
            discarded.close()
        self.registry.set_observer_topology_stable(False)
        self._update_registry_neighbors()
        logging.info(
            "[存活] 去除重复观察连接: own=%s peer=%s retained=%s",
            own_instance_id, instance_id,
            "outbound" if outbound_peer is None else "inbound",
        )
        return outbound_peer is None

    def _observe(self, peer_id: str, peer: dict[str, Any]) -> None:
        connection = self._connections.get(peer_id)
        try:
            if connection is None:
                logging.info(
                    "[存活] 发起出站观察: own=%s peer_node=%s peer_instance=%s",
                    self.state.identity()[1], peer_id, peer.get("instance_id"),
                )
                connection = self.registry.open_connection(peer_id, timeout=5)
                with self._lock:
                    self._connections[peer_id] = connection
                    self._connection_instances[peer_id] = peer["instance_id"]
                    self._connection_endpoints[peer_id] = (peer["ip"], peer["port"])
                    self._connection_started[peer_id] = time.monotonic()
                self.registry.set_observer_topology_stable(False)
            connection.settimeout(5)
            node_id, instance_id = self.state.identity()
            send_json(connection, {
                "type": "observe",
                "session": True,
                "node_id": node_id,
                "instance_id": instance_id,
            })
            response = read_json_response_line(connection)
            if (
                response.get("type") == "observe_ack"
                and response.get("status") == "rejected"
            ):
                self._drop_outbound(peer_id)
                logging.info(
                    "[存活] 出站观察被拒绝: own=%s peer_node=%s "
                    "peer_instance=%s reason=%s",
                    self.state.identity()[1], peer_id,
                    peer.get("instance_id"), response.get("reason", "rejected"),
                )
                return
            if response.get("type") != "observe_ack" or response.get("status") != "ok":
                raise ValueError("observe 响应无效")
            self._remember_snapshot(response)
            remote_desired = response.get("desired_observers")
            remote_ready = response.get("desired_ready")
            relationship_count = response.get("relationship_count")
            trim_candidate = response.get("trim_candidate")
            if (
                isinstance(remote_desired, list)
                and all(isinstance(item, str) for item in remote_desired)
                and isinstance(remote_ready, bool)
                and isinstance(relationship_count, int)
                and not isinstance(relationship_count, bool)
                and relationship_count >= 0
                and (trim_candidate is None or isinstance(trim_candidate, str))
            ):
                with self._lock:
                    self._peer_observation[peer["instance_id"]] = {
                        "desired": set(remote_desired),
                        "ready": remote_ready,
                        "relationship_count": relationship_count,
                        "trim_candidate": trim_candidate,
                    }
            else:
                with self._lock:
                    self._peer_observation.pop(peer["instance_id"], None)
            # observe_ack 证明同一实例仍可达，不能继续沿用最初发现时间触发 TTL。
            self.registry.refresh_if_unchanged(peer_id, peer)
            self.resolve_duplicate_observer(peer["instance_id"])
        except (ConnectionError, OSError, RuntimeError, TimeoutError, ValueError) as error:
            self._drop_outbound(peer_id)
            current = self.registry.get(peer_id)
            if current is None or any(
                current.get(key) != peer.get(key) for key in ("instance_id", "ip", "port")
            ):
                # 连接期间目录已换址或替换实例，丢弃旧连接的失败结果。
                return
            logging.info(
                "[存活] 观察连接断开，等待观察者共识确认下线 %s: %s",
                peer.get("instance_id"),
                error,
            )
            with self._lock:
                still_observed = peer.get("instance_id") in self._observers
            if not still_observed:
                self._publish_suspect(peer)

    def _own_snapshot_locked(self, desired: set[str]) -> dict[str, Any]:
        node_id, instance_id = self.state.identity()
        relationships = self._relationship_instances_locked()
        oldest = self._oldest_obsolete_locked(desired)
        return {
            "node_id": node_id,
            "instance_id": instance_id,
            "generation": self._generation,
            "observers": sorted(self._formal_observers),
            "tcp_neighbors": sorted(self._relationship_node_ids_locked()),
            "desired_observers": sorted(desired),
            "desired_ready": desired <= relationships,
            "relationship_count": len(relationships),
            "trim_candidate": (
                oldest[0] if oldest is not None
                and oldest[1] is None
                and len(relationships) > STABLE_OBSERVER_COUNT
                else None
            ),
            "observed_at": time.time(),
        }

    def _remember_snapshot(self, snapshot: dict[str, Any]) -> None:
        instance_id = snapshot.get("instance_id")
        generation = snapshot.get("generation")
        observers = snapshot.get("observers")
        tcp_neighbors = snapshot.get("tcp_neighbors", [])
        if (
            not isinstance(instance_id, str)
            or not isinstance(generation, int)
            or not isinstance(observers, list)
            or not all(isinstance(value, str) and value for value in observers)
            or not isinstance(tcp_neighbors, list)
            or not all(isinstance(value, str) and value for value in tcp_neighbors)
        ):
            raise ValueError("存活观察快照无效")
        _, observer_instance_id = self.state.identity()
        publish_online = False
        with self._lock:
            current = self._snapshots.get(instance_id)
            observed_at = snapshot.get("observed_at")
            if not isinstance(observed_at, (int, float)):
                raise ValueError("存活观察时间无效")
            if current is not None and (
                generation < current["generation"]
                or (
                    generation == current["generation"]
                    and observed_at <= current["observed_at"]
                )
            ):
                return
            self._snapshots[instance_id] = {
                "node_id": snapshot.get("node_id"),
                "generation": generation,
                "observers": set(observers),
                "last_seen": time.monotonic(),
                "observed_at": observed_at,
            }
            self._observation_blacklist.discard(instance_id)
            self._offline.discard(instance_id)
            if (
                observers
                and observer_instance_id == min(observers)
                and instance_id not in self._online_announced
            ):
                self._online_announced.add(instance_id)
                publish_online = True
            for key in list(self._suspects):
                if key[0] == instance_id and key[1] <= generation:
                    self._suspects.pop(key, None)
            for key in list(self._consecutive_failures):
                if key[0] == instance_id and key[1] <= generation:
                    self._consecutive_failures.pop(key, None)
        if publish_online:
            peer = self.registry.get(instance_id) or {}
            self.event_bus.publish({
                "type": "node_online",
                "node_id": snapshot.get("node_id"),
                "instance_id": instance_id,
                "generation": generation,
                "observers": sorted(observers),
                "observed_at": observed_at,
                "node": {
                    **peer,
                    "node_id": snapshot.get("node_id"),
                    "instance_id": instance_id,
                    "status": "online",
                },
            })
        if self.registry.maintains_full_topology():
            self.registry.update_instance_runtime(
                instance_id,
                {"tcp_neighbors": sorted(tcp_neighbors)},
                refresh=True,
            )

    def _publish_suspect(self, peer: dict[str, Any]) -> None:
        target_instance_id = peer.get("instance_id")
        if not isinstance(target_instance_id, str):
            return
        with self._lock:
            snapshot = self._snapshots.get(target_instance_id)
        _, observer_instance_id = self.state.identity()
        inferred_single_observer = False
        if snapshot is None:
            advertised_observers = peer.get("observer_instances")
            advertised_single_observer = (
                peer.get("observer_topology_stable") is True
                and isinstance(advertised_observers, list)
                and set(advertised_observers) == {observer_instance_id}
            )
            physical_instances = {observer_instance_id}
            physical_instances.update(
                candidate["instance_id"]
                for candidate in self.registry.direct_peers().values()
                if isinstance(candidate.get("instance_id"), str)
                and candidate["instance_id"]
                and not candidate.get("reverse")
                and not candidate.get("observer_exempt")
            )
            inferred_single_observer = (
                advertised_single_observer
                or physical_instances == {
                    observer_instance_id,
                    target_instance_id,
                }
            )
            # observe_ack 不是观察关系的唯一事实来源。目标已经明确公布
            # 单观察者，或当前物理网络只有两个实例时，本机就是它的全部
            # 观察者；三次失败即可完成共识。其他情况仍只做本地熔断。
            snapshot = {
                "generation": int(peer.get("observer_generation") or 0),
                "observers": (
                    {observer_instance_id}
                    if inferred_single_observer else set()
                ),
            }
        if not self._record_consecutive_failure(
            target_instance_id,
            snapshot,
            observer_instance_id,
        ):
            return
        if inferred_single_observer:
            self._declare_offline(
                target_instance_id,
                peer.get("node_id"),
                snapshot["generation"],
                [observer_instance_id],
            )
            return
        self.event_bus.publish(
            {
                "type": "node_suspect",
                "scope": "local_network",
                "instance_id": target_instance_id,
                "node_id": peer.get("node_id"),
                "generation": snapshot["generation"],
                "observer_instance_id": observer_instance_id,
            },
            target_instance_ids=sorted(snapshot["observers"]),
            relay=False,
        )

    def _record_consecutive_failure(
        self,
        target_instance_id: str,
        snapshot: dict[str, Any],
        observer_instance_id: str,
    ) -> bool:
        generation = snapshot["generation"]
        key = (target_instance_id, generation, observer_instance_id)
        now = time.monotonic()
        with self._lock:
            failure = self._consecutive_failures.get(key)
            # 同一轮里的连接失败和租约检查只能算一次。
            if failure is not None and now - float(failure["recorded_at"]) < OBSERVE_INTERVAL:
                return False
            count = int(failure["count"]) + 1 if failure is not None else 1
            self._consecutive_failures[key] = {
                "count": count,
                "recorded_at": now,
            }
            if count >= CONSECUTIVE_FAILURE_LIMIT:
                self._observation_blacklist.add(target_instance_id)
        if count < CONSECUTIVE_FAILURE_LIMIT:
            return False
        if not snapshot["observers"]:
            if count == CONSECUTIVE_FAILURE_LIMIT:
                logging.info(
                    "[存活] 实例连续 %s 次不可达且无观察快照，停止重复连接: "
                    "instance_id=%s observer_instance_id=%s",
                    count,
                    target_instance_id,
                    observer_instance_id,
                )
            return False
        if count == CONSECUTIVE_FAILURE_LIMIT:
            logging.info(
                "[存活] 实例连续 %s 次不可达，发布观察者下线证据: "
                "instance_id=%s observer_instance_id=%s",
                count,
                target_instance_id,
                observer_instance_id,
            )
        return True

    def _on_event(self, envelope: dict) -> None:
        event = envelope.get("event") or {}
        event_type = event.get("type")
        if event_type == "node_suspect":
            self._record_suspect(event)
            return
        if event_type == "node_online":
            instance_id = event.get("instance_id")
            if isinstance(instance_id, str):
                with self._lock:
                    self._observation_blacklist.discard(instance_id)
                    self._offline.discard(instance_id)
            return
        if event_type == "node_offline":
            self._accept_offline(event)

    def _record_suspect(self, event: dict[str, Any]) -> None:
        target = event.get("instance_id")
        observer = event.get("observer_instance_id")
        generation = event.get("generation")
        if not isinstance(target, str) or not isinstance(observer, str) or not isinstance(generation, int):
            return
        with self._lock:
            snapshot = self._snapshots.get(target)
            if snapshot is None or snapshot["generation"] != generation:
                return
            suspects = self._suspects.setdefault((target, generation), set())
            if observer not in snapshot["observers"]:
                return
            suspects.add(observer)
            should_offline = bool(snapshot["observers"]) and snapshot["observers"] <= suspects
            node_id = snapshot.get("node_id")
        _, own_instance_id = self.state.identity()
        if (
            should_offline
            and snapshot["observers"]
            and own_instance_id == min(snapshot["observers"])
        ):
            self._declare_offline(
                target,
                node_id,
                generation,
                sorted(snapshot["observers"]),
            )

    def _declare_offline(
        self,
        instance_id: str,
        node_id: str | None,
        generation: int,
        observers: list[str],
    ) -> None:
        with self._lock:
            if instance_id in self._offline:
                return
            self._offline.add(instance_id)
        event = {
            "type": "node_offline",
            "instance_id": instance_id,
            "node_id": node_id,
            "generation": generation,
            "observers": observers,
            "evidence": observers,
            "reason": "observer_consensus",
        }
        self._accept_offline(event)
        self.event_bus.publish(event)

    def _accept_offline(self, event: dict[str, Any]) -> None:
        instance_id = event.get("instance_id")
        generation = event.get("generation")
        observers = event.get("observers")
        evidence = event.get("evidence")
        reason = event.get("reason")
        consensus_confirmed = (
            isinstance(observers, list)
            and isinstance(evidence, list)
            and set(observers) <= set(evidence)
        )
        graceful_leave = (
            reason == "graceful_leave"
            and isinstance(evidence, list)
            and evidence == [instance_id]
        )
        if (
            not isinstance(instance_id, str)
            or not isinstance(generation, int)
            or not isinstance(observers, list)
            or not all(isinstance(value, str) and value for value in observers)
            or not isinstance(evidence, list)
            or not all(isinstance(value, str) and value for value in evidence)
            or not (consensus_confirmed or graceful_leave)
        ):
            return
        with self._lock:
            snapshot = self._snapshots.get(instance_id)
            if snapshot is not None and (
                snapshot["generation"] != generation
                or snapshot["observers"] != set(observers)
            ):
                return
            self._offline.add(instance_id)
            self._observation_blacklist.discard(instance_id)
            self._snapshots.pop(instance_id, None)
            self._suspects.pop((instance_id, generation), None)
            for key in list(self._consecutive_failures):
                if key[0] == instance_id:
                    self._consecutive_failures.pop(key, None)
            affected = [
                (target, snapshot)
                for target, snapshot in self._snapshots.items()
                if instance_id in snapshot["observers"] and target not in self._offline
            ]
        self.registry.discard_instance(
            instance_id,
            reason="authoritative_offline",
        )
        for target, snapshot in affected:
            self._record_suspect({
                "instance_id": target,
                "generation": snapshot["generation"],
                "observer_instance_id": instance_id,
            })

    def _expire_leases(self, now: float) -> None:
        _, observer_instance_id = self.state.identity()
        with self._lock:
            expired = [
                (instance_id, snapshot)
                for instance_id, snapshot in self._snapshots.items()
                if observer_instance_id in snapshot["observers"]
                and instance_id not in self._offline
                and now - snapshot["last_seen"] > OBSERVER_LEASE
            ]
        for instance_id, snapshot in expired:
            event = {
                "type": "node_suspect",
                "scope": "local_network",
                "instance_id": instance_id,
                "node_id": snapshot.get("node_id"),
                "generation": snapshot["generation"],
                "observer_instance_id": observer_instance_id,
                "reason": "observer_lease_expired",
            }
            self._record_suspect(event)
            self.event_bus.publish(
                event,
                target_instance_ids=sorted(snapshot["observers"]),
                relay=False,
            )
