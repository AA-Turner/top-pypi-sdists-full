"""C2C 网络前端面板节点。"""

import asyncio
import json
import logging
import threading
import time
import uuid
from typing import Optional

from websockets import serve
from websockets.exceptions import ConnectionClosed

from adp_operator.c2c.capabilities import peer_has_capability
from adp_operator.c2c.handlers.operator import collect_info
from adp_operator.c2c.handlers.scan import collect_scan
from adp_operator.c2c.node_context import C2CNodeTransport
from adp_operator.c2c.operator import PermanentOperator


protocol_logger = logging.getLogger("adp_operator.panel.websocket_protocol")
protocol_logger.setLevel(logging.WARNING)

TOPOLOGY_SYNC_INTERVAL = 5
TOPOLOGY_RECONCILE_INTERVAL = 360
TOPOLOGY_EVENTS = {
    "node_discovered", "node_updated", "node_removed", "node_offline",
}
NODE_LIFECYCLE_EVENTS = {"node_online", "node_offline"}
RUN_STATE_EVENTS = {"run_start", "run_error", "run_end"}
GENERATION_STATE_EVENTS = {"generation_state"}
SUBSCRIPTION_EVENTS = (
    TOPOLOGY_EVENTS | RUN_STATE_EVENTS | GENERATION_STATE_EVENTS
)
VISIBLE_PEER_FIELDS = (
    "instance_id",
    "ip",
    "port",
    "operator_name",
    "announced_at",
    "last_active_at",
    "neighbors",
    "tcp_neighbors",
    "bridge_gateway",
    "bridge_neighbors",
    "bridge_observed_at",
    "business_status",
    "parent_node_id",
    "parent_instance_id",
)
class C2CPanelNode(PermanentOperator):
    c2c_capabilities = ("full_topology",)
    websocket_port = 61000

    def run(self) -> None:
        return None

    def background(self) -> None:
        client = self.c2c.client
        self.node_id = client.node_id
        self.registry = client.registry
        self.state = client.state
        self.executor = client.operator_registry
        self.request_tracker = client.request_tracker
        self.loop: Optional[asyncio.AbstractEventLoop] = None
        self.subscribers: dict[asyncio.Queue, set[str]] = {}
        self.running_tasks: dict[str, int] = {}
        self.generation_states: dict[tuple[str, str], dict] = {}
        self.lifecycle_nodes: dict[str, dict] = {}
        self.lifecycle_lock = threading.Lock()
        for peer_id, peer in self.registry.services().items():
            instance_id = peer.get("instance_id")
            if isinstance(instance_id, str) and instance_id:
                self.lifecycle_nodes[instance_id] = {
                    "node_id": peer.get("node_id") or peer_id,
                    **peer,
                    "network_id": peer.get("network_id"),
                    "status": "online",
                }
        self._relabel_observer_components_locked(
            set(self.lifecycle_nodes)
        )
        client.event_bus.add_listener(self.relay_event)
        logging.info(
            "[面板] WebSocket 监听 0.0.0.0:%s",
            self.websocket_port,
        )
        topology_thread = threading.Thread(
            target=self._sync_topology,
            name=f"c2c-{self.node_id}-panel-topology",
            daemon=True,
        )
        topology_thread.start()
        try:
            asyncio.run(self._run_websocket())
        finally:
            topology_thread.join()

    def _sync_topology(self) -> None:
        """周期遍历无向观察图，分别校准已稳定的网络。"""
        # 启动期间生命周期事件和观察边仍在收敛。兜底扫描不能抢在第一轮
        # 观察关系建立前用“稳定空图”覆盖启动种子目录。
        next_reconcile = time.monotonic() + TOPOLOGY_RECONCILE_INTERVAL
        while not self.stop_event.wait(TOPOLOGY_SYNC_INTERVAL):
            remaining = max(0.0, next_reconcile - time.monotonic())
            if remaining > 0:
                continue
            next_reconcile = time.monotonic() + TOPOLOGY_RECONCILE_INTERVAL
            with self.lifecycle_lock:
                before_scan = dict(self.lifecycle_nodes)
            discovered, stable_networks = self._crawl_observer_graph()
            local_instance_id = self.state.network_identity()[1]
            local_network_id = discovered.get(local_instance_id, {}).get(
                "network_id", local_instance_id
            )
            with self.lifecycle_lock:
                for instance_id, previous in before_scan.items():
                    if self.lifecycle_nodes.get(instance_id) is not previous:
                        continue
                    network_id = previous.get("network_id")
                    if network_id is None:
                        continue
                    if network_id == local_instance_id:
                        network_id = local_network_id
                    if (
                        instance_id not in discovered
                        and network_id in stable_networks
                    ):
                        self.lifecycle_nodes.pop(instance_id)
                        for key in tuple(self.generation_states):
                            if key[0] == instance_id:
                                self.generation_states.pop(key, None)
                for instance_id, peer in discovered.items():
                    current = self.lifecycle_nodes.get(instance_id)
                    if current is before_scan.get(instance_id):
                        self.lifecycle_nodes[instance_id] = peer
            if self.loop is not None and not self.loop.is_closed():
                self.loop.call_soon_threadsafe(
                    self._publish_message,
                    {
                        "type": "subscribe_ack",
                        "status": "ok",
                        "events": sorted(SUBSCRIPTION_EVENTS),
                        "entry_node_id": self.state.network_identity()[1],
                        "nodes": self._nodes(),
                    },
                    True,
                )

    def _crawl_observer_graph(self) -> tuple[dict[str, dict], set[str]]:
        node_id, instance_id = self.state.identity()
        _, local_instance_id = self.state.network_identity()
        pending = [(local_instance_id, local_instance_id, None, None)]
        visited = set()
        discovered = {}
        unstable_networks = set()
        while pending:
            (
                target_instance_id,
                network_id,
                virtual_provider,
                virtual_relation,
            ) = pending.pop()
            visit_key = (network_id, target_instance_id)
            if visit_key in visited:
                continue
            visited.add(visit_key)
            try:
                transport = C2CNodeTransport(self.c2c.client, lambda: False)
                responses = transport.request(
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
                if virtual_provider is not None:
                    discovered[target_instance_id]["via"] = virtual_provider
                    discovered[target_instance_id][
                        "virtual_relation"
                    ] = virtual_relation
                observer_instances = peer.get("observer_instances")
                if not isinstance(observer_instances, list) or not all(
                    isinstance(value, str) and value
                    for value in observer_instances
                ):
                    unstable_networks.add(network_id)
                    logging.warning(
                        "[面板] 观察边缺失或无效: node_id=%s instance_id=%s network_id=%s",
                        peer.get("node_id") or peer_id, target_instance_id, network_id,
                    )
                    observer_instances = []
                elif peer.get("observer_topology_stable") is not True:
                    unstable_networks.add(network_id)
                    logging.warning(
                        "[面板] 观察关系未收敛: node_id=%s instance_id=%s network_id=%s",
                        peer.get("node_id") or peer_id, target_instance_id, network_id,
                    )
                pending.extend(
                    (neighbor_instance_id, network_id, None, None)
                    for neighbor_instance_id in observer_instances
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
                OSError,
                ValueError,
                TypeError,
                ConnectionError,
                RuntimeError,
                TimeoutError,
            ) as error:
                unstable_networks.add(network_id)
                logging.warning(
                    "[面板] 观察图遍历失败: instance_id=%s network_id=%s "
                    "error=%s",
                    target_instance_id,
                    network_id,
                    error,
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

    async def _run_websocket(self) -> None:
        self.loop = asyncio.get_running_loop()
        async with serve(
            self._handle,
            "0.0.0.0",
            self.websocket_port,
            max_size=16 * 1024 * 1024,
            logger=protocol_logger,
        ):
            await asyncio.to_thread(self.stop_event.wait)

    async def _handle(self, websocket) -> None:
        queue: asyncio.Queue = asyncio.Queue(maxsize=256)
        sender = asyncio.create_task(self._send_events(websocket, queue))
        try:
            try:
                async for payload in websocket:
                    try:
                        message = json.loads(payload)
                        if not isinstance(message, dict):
                            raise ValueError("WebSocket 消息必须是 JSON 对象")
                        response = await self._handle_message(message, queue)
                    except (
                        json.JSONDecodeError,
                        OSError,
                        RuntimeError,
                        TypeError,
                        ValueError,
                    ) as error:
                        response = {
                            "type": "websocket_error",
                            "status": "error",
                            "error": str(error),
                        }
                    await queue.put(response)
            except ConnectionClosed as error:
                logging.info(
                    "[面板] WebSocket 客户端已断开: client=%s code=%s reason=%s",
                    getattr(websocket, "remote_address", None),
                    error.code,
                    error.reason or "未提供原因",
                )
        finally:
            self.subscribers.pop(queue, None)
            sender.cancel()
            await asyncio.gather(sender, return_exceptions=True)

    async def _handle_message(
        self,
        message: dict,
        queue: asyncio.Queue,
    ) -> dict:
        self.node_id, _ = self.state.identity()
        message_type = message.get("type")
        if message_type == "scan":
            return await asyncio.to_thread(
                collect_scan,
                message,
                self.node_id,
                self.registry,
                self.executor,
                self.request_tracker,
            )
        if message_type == "info":
            requested_node_id = message.get("node_id")
            if not isinstance(requested_node_id, str) or not requested_node_id:
                raise ValueError("info 指令必须提供 node_id")
            requested_graph_id = message.get("graph_id")
            requested_parent = message.get("parent_instance_id")
            requested_operator = message.get("operator_name")
            requested_generation = message.get("generation_instance_id")
            physical_graph_id = (
                requested_graph_id.split("::", 1)[0]
                if isinstance(requested_graph_id, str)
                else requested_graph_id
            )
            target = next((
                node for node in self._nodes()
                if node["node_id"] == requested_node_id
                and (
                    not physical_graph_id
                    or node["graph_id"] == physical_graph_id
                )
                and (
                    not requested_parent
                    or node.get("instance_id") == requested_parent
                )
            ), None)
            if target is None:
                raise ValueError(f"未发现节点: {requested_node_id}")
            if requested_operator is not None:
                members = (target.get("operator") or {}).get("members") or []
                matched_member = next((
                    member for member in members
                    if member.get("operator_name") == requested_operator
                ), None)
                if matched_member is None:
                    raise ValueError(
                        f"节点组 {requested_node_id} 不包含指定 Generation: "
                        f"{requested_operator}/{requested_generation}"
                    )
            if target["graph_id"] == self.state.identity()[1]:
                resolver = getattr(self.executor, "resolve_executor", None)
                target_executor = (
                    resolver(requested_generation or requested_operator)
                    if (
                        requested_operator is not None
                        and callable(resolver)
                    )
                    else self.executor
                )
                response = collect_info(self.node_id, target_executor)
            else:
                response = await asyncio.to_thread(
                    self._remote_info,
                    target.get("instance_id") or requested_node_id,
                    requested_operator,
                    requested_generation,
                )
            response["graph_id"] = requested_graph_id or target["graph_id"]
            return response
        if message_type == "business":
            action = message.get("action")
            if action not in {
                "create", "start", "stop", "terminate", "member_terminate",
            }:
                raise ValueError(
                    "业务操作必须是 create、start、stop、terminate "
                    "或 member_terminate"
                )
            requested_node_id = message.get("node_id")
            requested_graph_id = message.get("graph_id")
            requested_parent = message.get("parent_instance_id")
            requested_operator = message.get("operator_name")
            requested_generation = message.get("generation_instance_id")
            if not all(
                isinstance(value, str) and value
                for value in (requested_node_id, requested_operator)
            ):
                raise ValueError("业务操作必须提供节点和成员算子")
            if action in {"stop", "terminate"} and (
                not isinstance(requested_generation, str)
                or not requested_generation
            ):
                raise ValueError(
                    f"{action} 必须提供 Generation instance_id"
                )
            physical_graph_id = (
                requested_graph_id.split("::", 1)[0]
                if isinstance(requested_graph_id, str)
                else requested_graph_id
            )
            target = next((
                node for node in self._nodes()
                if node["node_id"] == requested_node_id
                and (
                    not physical_graph_id
                    or node["graph_id"] == physical_graph_id
                )
                and (
                    not requested_parent
                    or node.get("instance_id") == requested_parent
                )
            ), None)
            if target is None:
                raise ValueError(f"未发现节点: {requested_node_id}")
            members = (target.get("operator") or {}).get("members") or []
            matched_member = next((
                member for member in members
                if member.get("operator_name") == requested_operator
            ), None)
            if matched_member is None:
                raise ValueError(
                    f"节点组 {requested_node_id} 不包含指定 Generation: "
                    f"{requested_operator}/{requested_generation}"
                )
            identifier = target.get("instance_id") or requested_node_id
            operator_name = requested_operator
            if target["graph_id"] == self.state.identity()[1]:
                if action == "member_terminate":
                    terminate_member = getattr(
                        self.executor, "terminate_member", None
                    )
                    if not callable(terminate_member):
                        raise RuntimeError("当前节点不支持动态 member")
                    result = terminate_member(requested_operator)
                    response = {"status": "ok", "result": result}
                else:
                    resolver = getattr(self.executor, "resolve_executor", None)
                    target_executor = (
                        resolver(requested_generation or requested_operator)
                        if callable(resolver) else None
                    )
                    if target_executor is None:
                        raise ValueError("当前父层未登记指定 Generation")
                    if action == "create":
                        result = target_executor.create_business()
                    elif action == "start":
                        result = target_executor.start_business(
                            requested_generation
                        )
                    elif action == "stop":
                        result = target_executor.stop_business(
                            requested_generation
                        )
                    else:
                        result = target_executor.terminate_business(
                            requested_generation
                        )
                    response = {"status": "ok", "business": result}
            elif action == "member_terminate":
                response = await asyncio.to_thread(
                    self._remote_member_terminate,
                    target,
                    requested_operator,
                )
            else:
                response = await asyncio.to_thread(
                    self._remote_business,
                    identifier,
                    operator_name,
                    action,
                    requested_generation,
                )
            return {
                "type": "business_ack",
                "status": response.get("status", "ok"),
                "graph_id": requested_graph_id,
                "operator_name": requested_operator,
                "action": action,
                "business": response.get("business"),
                **({"result": response["result"]} if response.get("result") else {}),
                **({"error": response["error"]} if response.get("error") else {}),
            }
        if message_type == "subscribe":
            events = message.get("events", sorted(SUBSCRIPTION_EVENTS))
            if not isinstance(events, list) or not all(
                isinstance(event, str) and event in SUBSCRIPTION_EVENTS
                for event in events
            ):
                raise ValueError("包含不支持的订阅事件")
            self.subscribers[queue] = set(events)
            return {
                "type": "subscribe_ack",
                "status": "ok",
                "events": events,
                "entry_node_id": self.state.network_identity()[1],
                "nodes": self._nodes(),
            }
        raise ValueError(f"WebSocket 不支持指令: {message_type}")

    async def _send_events(
        self,
        websocket,
        queue: asyncio.Queue,
    ) -> None:
        while True:
            event = await queue.get()
            await websocket.send(json.dumps(event, ensure_ascii=False))

    def _publish(self, event_type: str, node: dict) -> None:
        if event_type in TOPOLOGY_EVENTS:
            nodes = self._nodes()
            graph_id = node.get("graph_id") or node.get("instance_id")
            if graph_id:
                node = next((
                    current for current in nodes
                    if current.get("graph_id") == graph_id
                ), node)
            self._publish_message({"type": event_type, "node": node})
            # 图谱以 instance_id 区分同名节点。任何拓扑变化后发送完整快照，
            # 避免仅凭 node_id 的删除事件误删其他网络中的同名实例。
            self._publish_message({
                "type": "subscribe_ack",
                "status": "ok",
                "events": sorted(SUBSCRIPTION_EVENTS),
                "entry_node_id": self.state.network_identity()[1],
                "nodes": nodes,
            }, force=True)
            return
        self._publish_message({"type": event_type, "node": node})

    def _relabel_observer_components_locked(
        self, seeds: set[str],
    ) -> None:
        local_instance_id = self.state.network_identity()[1]
        visited = set()
        for seed in seeds:
            if seed in visited or seed not in self.lifecycle_nodes:
                continue
            component = set()
            pending = [seed]
            while pending:
                instance_id = pending.pop()
                if (
                    instance_id in component
                    or instance_id not in self.lifecycle_nodes
                ):
                    continue
                component.add(instance_id)
                pending.extend(
                    self.lifecycle_nodes[instance_id].get(
                        "observer_instances", ()
                    )
                )
            visited.update(component)
            bridge_instances = sorted(
                instance_id
                for instance_id in component
                if peer_has_capability(
                    self.lifecycle_nodes[instance_id], "bridge"
                )
            )
            if local_instance_id in component:
                network_id = (
                    bridge_instances[0]
                    if bridge_instances
                    else local_instance_id
                )
            elif bridge_instances and len(component) > 1:
                network_id = bridge_instances[0]
            else:
                network_id = None
            for instance_id in component:
                self.lifecycle_nodes[instance_id]["network_id"] = network_id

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
            logging.warning("[面板] 忽略无效观察边事件: %s", event)
            return

        removed_instances = set()
        with self.lifecycle_lock:
            previous_source = self.lifecycle_nodes.get(source_instance_id)
            if generation < int(
                (previous_source or {}).get("observer_generation") or 0
            ):
                return

            if action == "connected":
                previous_target = self.lifecycle_nodes.get(target_instance_id)
                source = {
                    **(previous_source or {}),
                    **source,
                    "network_id": (previous_source or {}).get("network_id"),
                    "status": "online",
                }
                target = {
                    **(previous_target or {}),
                    **target,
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
                self.lifecycle_nodes[source_instance_id] = source
                self.lifecycle_nodes[target_instance_id] = target
                self._relabel_observer_components_locked({
                    source_instance_id, target_instance_id,
                })
            else:
                for instance_id, other_instance_id in (
                    (source_instance_id, target_instance_id),
                    (target_instance_id, source_instance_id),
                ):
                    node = self.lifecycle_nodes.get(instance_id)
                    if node is None:
                        continue
                    node = dict(node)
                    neighbors = set(node.get("observer_instances") or ())
                    neighbors.discard(other_instance_id)
                    node["observer_instances"] = sorted(neighbors)
                    if instance_id == source_instance_id:
                        node["observer_generation"] = generation
                    self.lifecycle_nodes[instance_id] = node

                for instance_id in (source_instance_id, target_instance_id):
                    node = self.lifecycle_nodes.get(instance_id)
                    if node is None:
                        continue
                    relationships = set(
                        node.get("observer_instances") or ()
                    ) | set(node.get("bridge_neighbors") or ())
                    if not relationships:
                        self.lifecycle_nodes.pop(instance_id, None)
                        removed_instances.add(instance_id)

                self._relabel_observer_components_locked({
                    source_instance_id, target_instance_id,
                } - removed_instances)

            for instance_id in removed_instances:
                for key in tuple(self.generation_states):
                    if key[0] == instance_id:
                        self.generation_states.pop(key, None)

        if self.loop is not None and not self.loop.is_closed():
            self.loop.call_soon_threadsafe(
                self._publish_message,
                {
                    "type": "subscribe_ack",
                    "status": "ok",
                    "events": sorted(SUBSCRIPTION_EVENTS),
                    "entry_node_id": self.state.network_identity()[1],
                    "nodes": self._nodes(),
                },
                True,
            )

    def relay_event(self, envelope: dict) -> None:
        event = dict(envelope.get("event") or {})
        if event.get("type") in TOPOLOGY_EVENTS - {"node_offline"}:
            node = dict(event.get("node") or {})
            instance_id = node.get("instance_id")
            if not isinstance(instance_id, str) or not instance_id:
                return
            event_type = event["type"]
            with self.lifecycle_lock:
                if event_type == "node_removed":
                    previous = self.lifecycle_nodes.pop(instance_id, None)
                    node = {**(previous or {}), **node}
                    for key in tuple(self.generation_states):
                        if key[0] == instance_id:
                            self.generation_states.pop(key, None)
                else:
                    previous = self.lifecycle_nodes.get(instance_id) or {}
                    network_id = (
                        node.get("network_id")
                        if "network_id" in node
                        else previous.get("network_id")
                    )
                    node = {
                        **previous,
                        **node,
                        "network_id": network_id,
                    }
                    self.lifecycle_nodes[instance_id] = node
            if self.loop is not None and not self.loop.is_closed():
                self.loop.call_soon_threadsafe(
                    self._publish, event_type, node
                )
            return
        if event.get("type") == "observer_edge_changed":
            self._apply_observer_edge(event)
            return
        if event.get("type") in NODE_LIFECYCLE_EVENTS:
            instance_id = event.get("instance_id")
            if not isinstance(instance_id, str) or not instance_id:
                return
            generation = event.get("generation")
            if not isinstance(generation, int):
                return
            if event["type"] == "node_online":
                node = dict(event.get("node") or {})
                node.update({
                    "node_id": event.get("node_id") or node.get("node_id"),
                    "instance_id": instance_id,
                    "status": "online",
                    "_lifecycle_generation": generation,
                })
                with self.lifecycle_lock:
                    previous = self.lifecycle_nodes.get(instance_id) or {}
                    if generation < int(
                        previous.get("_lifecycle_generation") or -1
                    ):
                        return
                    node = {**previous, **node}
                    node["network_id"] = previous.get("network_id")
                    self.lifecycle_nodes[instance_id] = node
                event_type = "node_discovered"
            else:
                with self.lifecycle_lock:
                    previous = self.lifecycle_nodes.get(instance_id)
                    if generation < int(
                        (previous or {}).get("_lifecycle_generation") or -1
                    ):
                        return
                    self.lifecycle_nodes.pop(instance_id, None)
                for key in tuple(self.generation_states):
                    if key[0] == instance_id:
                        self.generation_states.pop(key, None)
                node = {
                    **(previous or {}),
                    "node_id": event.get("node_id") or (previous or {}).get("node_id"),
                    "instance_id": instance_id,
                    "status": "offline",
                    "reason": event.get("reason", "observer_consensus"),
                }
                event_type = "node_offline"
            if self.loop is not None and not self.loop.is_closed():
                self.loop.call_soon_threadsafe(self._publish, event_type, node)
            return
        if event.get("type") not in (
            RUN_STATE_EVENTS | GENERATION_STATE_EVENTS
        ):
            return
        event.setdefault("node_id", envelope.get("node_id"))
        if event["type"] in GENERATION_STATE_EVENTS:
            parent_instance_id = event.get("parent_instance_id")
            operator_name = event.get("operator_name")
            observed_at = float(event.get("observed_at") or 0)
            if (
                isinstance(parent_instance_id, str)
                and isinstance(operator_name, str)
            ):
                key = (parent_instance_id, operator_name)
                if event.get("member_removed") is True:
                    self.generation_states.pop(key, None)
                else:
                    previous_state = self.generation_states.get(key) or {}
                    if observed_at >= float(
                        previous_state.get("observed_at") or 0
                    ):
                        self.generation_states[key] = {
                            "business": event.get("business"),
                            "business_status": event.get(
                                "business_status", "offline"
                            ),
                            "suspension": event.get("suspension"),
                            "observed_at": observed_at,
                        }
            if isinstance(parent_instance_id, str) and isinstance(
                operator_name, str
            ):
                with self.lifecycle_lock:
                    parent = self.lifecycle_nodes.get(parent_instance_id)
                    if parent is not None:
                        operator_info = dict(
                            parent.get("operator_info") or {}
                        )
                        members = [
                            dict(member)
                            for member in (
                                operator_info.get("members") or []
                            )
                        ]
                        member = next((
                            item for item in members
                            if item.get("operator_name") == operator_name
                        ), None)
                        if event.get("member_removed") is True:
                            members = [
                                item for item in members
                                if item.get("operator_name") != operator_name
                            ]
                        else:
                            if member is None:
                                member = {"operator_name": operator_name}
                                members.append(member)
                            if observed_at >= float(
                                member.get("business_observed_at") or 0
                            ):
                                business = event.get("business") or {
                                    "current": None,
                                    "draining": [],
                                }
                                current = business.get("current")
                                member["business"] = business
                                member["business_status"] = event.get(
                                    "business_status", "offline"
                                )
                                member["suspension"] = event.get(
                                    "suspension"
                                )
                                member["business_observed_at"] = observed_at
                                if isinstance(current, dict) and current.get(
                                    "instance_id"
                                ):
                                    member["instance_id"] = current[
                                        "instance_id"
                                    ]
                                else:
                                    member.pop("instance_id", None)
                        operator_info["members"] = members
                        parent["operator_info"] = operator_info
            if self.loop is not None and not self.loop.is_closed():
                self.loop.call_soon_threadsafe(self._publish_message, event)
            return
        if self.loop is None or self.loop.is_closed():
            return
        node_id = event.get("node_id")
        if isinstance(node_id, str) and node_id:
            running_tasks = self.running_tasks.get(node_id, 0)
            if event["type"] == "run_start":
                running_tasks += 1
            else:
                running_tasks = max(0, running_tasks - 1)
            self.running_tasks[node_id] = running_tasks
            event["running_tasks"] = running_tasks
        self.loop.call_soon_threadsafe(self._publish_message, event)

    def _publish_message(self, event: dict, force: bool = False) -> None:
        event_type = event.get("type")
        for queue, subscriptions in tuple(self.subscribers.items()):
            if not force and event_type not in subscriptions:
                continue
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(event)

    def _remote_info(
        self,
        identifier: str,
        operator_name: Optional[str] = None,
        generation_instance_id: Optional[str] = None,
    ) -> dict:
        request = {
            "type": "info",
            "identifier": identifier,
        }
        if operator_name is not None:
            request["operator_name"] = operator_name
        if generation_instance_id is not None:
            request["generation_instance_id"] = generation_instance_id
        transport = C2CNodeTransport(self.c2c.client, lambda: False)
        responses = transport.request(
            identifier,
            request,
            uuid.uuid4().hex,
            {"info_ack"},
        )
        for response in responses:
            if response.get("type") != "info_ack":
                raise ConnectionError(
                    response.get("error", f"节点 {identifier} 未返回 info_ack")
                )
            if response.get("status") != "ok":
                raise ConnectionError(
                    response.get("error", f"节点 {identifier} info 失败")
                )
            return response
        raise ConnectionError(f"节点 {identifier} 未返回 info 响应")

    def _remote_business(
        self,
        identifier: str,
        operator_name: Optional[str],
        action: str,
        generation_instance_id: Optional[str] = None,
    ) -> dict:
        message_type = f"business_{action}"
        transport = C2CNodeTransport(self.c2c.client, lambda: False)
        request = {
            "type": message_type,
            "identifier": identifier,
        }
        if operator_name is not None:
            request["operator_name"] = operator_name
        if generation_instance_id is not None:
            request["generation_instance_id"] = generation_instance_id
        responses = transport.request(
            identifier,
            request,
            uuid.uuid4().hex,
            {f"{message_type}_ack"},
        )
        for response in responses:
            return response
        raise ConnectionError(
            f"节点 {identifier} 未返回 {message_type} 响应"
        )

    def _remote_member_terminate(
        self, target: dict, operator_name: str,
    ) -> dict:
        target_instance_id = target.get("instance_id")
        if not isinstance(target_instance_id, str) or not target_instance_id:
            raise ValueError("目标父层缺少 instance_id")
        transport = C2CNodeTransport(self.c2c.client, lambda: False)
        request = {
            "type": "operator_member_terminate",
            "identifier": target_instance_id,
            "operator_name": operator_name,
            "requester_instance_id": self.c2c.client.instance_id,
            "requester_operator_name": self.executor.operator_name,
        }
        for response in transport.request(
            target_instance_id, request, uuid.uuid4().hex,
            {"operator_member_terminate_ack"},
        ):
            if response.get("type") == "operator_member_terminate_ack":
                if response.get("status") != "ok":
                    raise RuntimeError(response.get("error", "注销 member 失败"))
                return {"status": "ok", "result": response.get("result")}
        raise ConnectionError("目标父层注销 member 响应中断")

    def _nodes(self) -> list[dict]:
        _, generation_instance_id = self.state.identity()
        local_node_id, local_instance_id = self.state.network_identity()
        with self.lifecycle_lock:
            lifecycle_nodes = list(self.lifecycle_nodes.items())
        nodes = [
            self._visible_node(
                peer.get("node_id") or instance_id,
                peer,
                peer.get("network_id"),
            )
            for instance_id, peer in lifecycle_nodes
            if instance_id != generation_instance_id
        ]
        local = next((
            node for node in nodes
            if node.get("instance_id") == local_instance_id
        ), None)
        if local is None:
            local = {
                "node_id": local_node_id,
                "instance_id": local_instance_id,
                "graph_id": local_instance_id,
                "network_id": local_instance_id,
                "status": "online",
                "port": self.state.service_port,
                "operator_name": self.executor.operator_name,
                "operator": self.executor.get_extra_info(),
                "tcp_neighbors": list(self.registry.observer_instances),
                "running_tasks": self.executor.running_tasks,
            }
            nodes.append(local)
        local.update({
            "websocket_port": self.websocket_port,
            "connection": "local",
            "via": None,
        })
        network_bridges = {}
        for _, peer in lifecycle_nodes:
            if (
                peer.get("network_id") is not None
                and peer_has_capability(peer, "bridge")
            ):
                network_bridges.setdefault(
                    peer["network_id"], []
                ).append(peer["instance_id"])
        network_ids = {
            network_id: sorted(bridge_instances)[0]
            for network_id, bridge_instances in network_bridges.items()
        }
        for node in nodes:
            if node["network_id"] is not None:
                node["network_id"] = network_ids.get(
                    node["network_id"], node["network_id"]
                )
        return nodes

    def _visible_node(
        self,
        peer_id: str,
        peer: dict,
        network_id: Optional[str] = None,
    ) -> dict:
        instance_id = peer.get("instance_id")
        graph_id = instance_id or f"{network_id}:{peer_id}"
        operator_info = dict(peer.get("operator_info") or {})
        if instance_id:
            members = [
                dict(member)
                for member in (operator_info.get("members") or [])
            ]
            known_operators = {
                member.get("operator_name") for member in members
            }
            members.extend(
                {"operator_name": operator_name}
                for parent_instance_id, operator_name
                in self.generation_states
                if parent_instance_id == instance_id
                and operator_name not in known_operators
            )
            for member in members:
                state = self.generation_states.get((
                    instance_id,
                    member.get("operator_name"),
                ))
                if state is None:
                    continue
                business = state.get("business") or {
                    "current": None,
                    "draining": [],
                }
                current = business.get("current")
                member["business"] = business
                member["business_status"] = state["business_status"]
                member["suspension"] = state.get("suspension")
                member["business_observed_at"] = state["observed_at"]
                if isinstance(current, dict) and current.get("instance_id"):
                    member["instance_id"] = current["instance_id"]
                else:
                    member.pop("instance_id", None)
            if members:
                operator_info["members"] = self._expand_generation_members(
                    members
                )
        business_status = peer.get("business_status")
        is_collect = operator_info.get("node_type") in {
            "collect", "multi_operator",
        }
        dependency_ready = peer.get(
            "dependency_ready", operator_info.get("dependency_ready", True),
        )
        node = {
            "node_id": peer_id,
            "instance_id": instance_id,
            "graph_id": graph_id,
            "network_id": network_id,
            "status": "online" if (
                dependency_ready
                and (
                    is_collect
                    or business_status not in {"offline", "terminated"}
                )
            ) else "offline",
            "dependent": peer.get("dependent", (peer.get("operator_info") or {}).get("dependent", [])),
            "missing_dependencies": peer.get("missing_dependencies", (peer.get("operator_info") or {}).get("missing_dependencies", [])),
            "dependency_ready": dependency_ready,
            **{key: peer.get(key) for key in VISIBLE_PEER_FIELDS},
            "operator": operator_info,
            "running_tasks": self.running_tasks.get(peer_id, 0),
        }
        node["channels"] = sorted(peer.get("channels", {}))
        node["tcp_neighbors"] = list(
            peer.get("observer_instances")
            or peer.get("tcp_neighbors")
            or ()
        )
        node["via"] = peer.get("via")
        node["connection"] = (
            "indirect" if peer.get("via")
            else "reverse" if peer.get("reverse")
            else "direct"
        )
        return node

    @staticmethod
    def _expand_generation_members(members: list[dict]) -> list[dict]:
        expanded = []
        for member in members:
            business = member.get("business") or {}
            generations = business.get("generations")
            if not isinstance(generations, list) or len(generations) <= 1:
                expanded.append(member)
                continue
            for generation in generations:
                if not isinstance(generation, dict):
                    continue
                instance_id = generation.get("instance_id")
                if not isinstance(instance_id, str) or not instance_id:
                    continue
                expanded.append({
                    **member,
                    "instance_id": instance_id,
                    "business_status": generation.get(
                        "status", "offline",
                    ),
                    "connection_count": generation.get(
                        "connection_count", 0,
                    ),
                    "business": {
                        **business,
                        "current": dict(generation),
                    },
                })
        return expanded

    @staticmethod
    def get_desc(lang: str = "zh") -> str:
        if lang == "en":
            return "Provide the WebSocket entry point for the C2C network panel."
        return "为 C2C 网络面板提供唯一的 WebSocket 入口。"

if __name__ == '__main__':
    from adp_operator import serve as adp_serve
    adp_serve(C2CPanelNode)
