"""C2C 网络前端面板节点。"""

import asyncio
import json
import logging
import socket
import threading
import uuid
from weakref import WeakValueDictionary
from typing import Optional

from websockets import serve
from websockets.exceptions import ConnectionClosed, InvalidMessage, InvalidUpgrade

from adp_operator.c2c.handlers.operator import collect_info
from adp_operator.c2c.handlers.scan import collect_scan
from adp_operator.c2c.node_context import C2CNodeTransport
from adp_operator.c2c.transport import C2CTransport
from adp_operator.c2c.network_topology import (
    C2CNetworkTopology,
    TOPOLOGY_EVENTS,
)
from adp_operator.c2c.operator import PermanentOperator


class _WebSocketProtocolLogFilter(logging.Filter):
    """将常见的 WebSocket 握手错误压缩成一行可读日志。"""

    def filter(self, record: logging.LogRecord) -> bool:
        error = record.exc_info[1] if record.exc_info else None
        if record.getMessage() != "opening handshake failed":
            return True
        if isinstance(error, InvalidUpgrade):
            header = error.name
            value = error.value
            detail = (
                f"{header}={value!r}" if value is not None
                else f"缺少 {header} 请求头"
            )
            record.levelno = logging.WARNING
            record.levelname = logging.getLevelName(logging.WARNING)
            record.msg = (
                "[面板] WebSocket 握手格式错误：%s；客户端须发送 "
                "Connection: Upgrade 和 Upgrade: websocket"
            )
            record.args = (detail,)
            record.exc_info = None
            record.exc_text = None
        elif (
            isinstance(error, InvalidMessage)
            and str(error) == "did not receive a valid HTTP request"
        ):
            cause = error.__cause__
            if isinstance(cause, EOFError) and str(cause) == (
                "connection closed while reading HTTP request line"
            ):
                record.levelno = logging.WARNING
                record.levelname = logging.getLevelName(logging.WARNING)
                record.msg = (
                    "[面板] WebSocket 握手未完成：对端未发送 HTTP 请求便断开"
                    "（通常是端口扫描）"
                )
                record.args = ()
                record.exc_info = None
                record.exc_text = None
        return True


protocol_logger = logging.getLogger("adp_operator.panel.websocket_protocol")
protocol_logger.setLevel(logging.WARNING)
protocol_logger.addFilter(_WebSocketProtocolLogFilter())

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
        self.websocket_subscriptions: dict[asyncio.Queue, dict[str, tuple]] = {}
        self.upstream_subscriptions: dict[tuple, dict] = {}
        self._subscription_locks = WeakValueDictionary()
        self.running_tasks: dict[str, int] = {}
        self.member_running_tasks: dict[tuple[str, str], int] = {}
        self.generation_states: dict[tuple[str, str], dict] = {}
        self.topology = C2CNetworkTopology(client)
        self.topology.add_listener(self._topology_changed)
        client.event_bus.add_listener(self.relay_event)
        logging.info(
            "[面板] WebSocket 监听 0.0.0.0:%s",
            self.websocket_port,
        )
        topology_thread = self.topology.start(self.stop_event)
        try:
            asyncio.run(self._run_websocket())
        finally:
            topology_thread.join()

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
                    if response.get("type") == "node_subscribe_ack":
                        self._replay_subscription(queue, response["subscription_id"])
            except ConnectionClosed as error:
                logging.info(
                    "[面板] WebSocket 客户端已断开: client=%s code=%s reason=%s",
                    getattr(websocket, "remote_address", None),
                    error.code,
                    error.reason or "未提供原因",
                )
        finally:
            self.subscribers.pop(queue, None)
            await self._remove_websocket_subscriptions(queue)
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
        if message_type == "topology_reconcile":
            return await asyncio.to_thread(self.topology.reconcile)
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
                "watchdog",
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
            watchdog_enabled = message.get("enabled")
            if action == "watchdog" and not isinstance(watchdog_enabled, bool):
                raise ValueError("守护开关必须是布尔值")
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
                    elif action == "watchdog":
                        result = target_executor.set_watchdog(watchdog_enabled)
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
                    watchdog_enabled,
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
        if message_type == "node_subscribe":
            return await self._node_subscribe(message, queue)
        if message_type == "node_unsubscribe":
            subscription_id = message.get("subscription_id")
            if not isinstance(subscription_id, str) or not subscription_id:
                raise ValueError("node_unsubscribe 必须提供 subscription_id")
            removed = await self._remove_websocket_subscription(
                queue, subscription_id
            )
            return {
                "type": "node_unsubscribe_ack",
                "status": "ok" if removed else "not_found",
                "subscription_id": subscription_id,
            }
        raise ValueError(f"WebSocket 不支持指令: {message_type}")

    async def _node_subscribe(
        self,
        message: dict,
        queue: asyncio.Queue,
    ) -> dict:
        subscription_id = message.get("subscription_id")
        instance_id = message.get("instance_id")
        operator_name = message.get("operator_name")
        topic = message.get("topic")
        params = message.get("params", {})
        if not isinstance(subscription_id, str) or not subscription_id:
            raise ValueError("node_subscribe 必须提供 subscription_id")
        if not isinstance(instance_id, str) or not instance_id:
            raise ValueError("node_subscribe 必须提供 instance_id")
        if not isinstance(operator_name, str) or not operator_name:
            raise ValueError("node_subscribe 必须提供 operator_name")
        if not isinstance(topic, str) or not topic:
            raise ValueError("node_subscribe 必须提供 topic")
        if not isinstance(params, dict):
            raise ValueError("node_subscribe params 必须是对象")
        params = self._normalize_subscription_params(
            instance_id, operator_name, topic, params
        )
        params_key = json.dumps(
            params, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        )
        key = (instance_id, operator_name, topic, params_key)
        if self.websocket_subscriptions.get(queue, {}).get(subscription_id) != key:
            await self._remove_websocket_subscription(queue, subscription_id)
        # 并发打开页面时，同一主题只建立一条上游，其他主题互不阻塞。
        async with self._subscription_locks.setdefault(key, asyncio.Lock()):
            upstream = self.upstream_subscriptions.get(key)
            if upstream is None:
                connection = await asyncio.to_thread(
                    self._open_subscription_stream,
                    instance_id, operator_name, topic, params,
                )
                upstream = {
                    "instance_id": instance_id,
                    "operator_name": operator_name,
                    "topic": topic,
                    "params": dict(params),
                    "clients": set(),
                    "connection": connection,
                }
                self.upstream_subscriptions[key] = upstream
        upstream["clients"].add((queue, subscription_id))
        self.websocket_subscriptions.setdefault(queue, {})[
            subscription_id
        ] = key
        if "thread" not in upstream:
            thread = threading.Thread(
                target=self._read_subscription_stream,
                args=(key, upstream),
                name=f"c2c-panel-subscription-{topic}",
                daemon=True,
            )
            upstream["thread"] = thread
            thread.start()
        return {
            "type": "node_subscribe_ack",
            "status": "ok",
            "subscription_id": subscription_id,
            "instance_id": instance_id,
            "operator_name": operator_name,
            "topic": topic,
            "effective_params": dict(params),
        }

    def _normalize_subscription_params(
        self,
        instance_id: str,
        operator_name: str,
        topic: str,
        params: dict,
    ) -> dict:
        operator = None
        node = next((
            item for item in self._nodes()
            if item.get("instance_id") == instance_id
        ), None)
        if node is not None:
            if node.get("operator_name") == operator_name:
                operator = node.get("operator")
            if operator is None:
                member = next((
                    item for item in (node.get("operator") or {}).get("members", ())
                    if item.get("operator_name") == operator_name
                ), None)
                if member is not None:
                    operator = member.get("operator")
        route = next((
            item for item in (operator or {}).get("subscription_routes", ())
            if item.get("topic") == topic
        ), None)
        if route is None:
            return dict(params)
        normalized = dict(params)
        default = route.get("default_interval")
        minimum = route.get("min_interval")
        maximum = route.get("max_interval")
        if default is None and minimum is None and maximum is None:
            return normalized
        requested = normalized.get("interval_seconds", default)
        if not isinstance(requested, (int, float)) or requested <= 0:
            raise ValueError("interval_seconds 必须是正数")
        if minimum is not None:
            requested = max(requested, minimum)
        if maximum is not None:
            requested = min(requested, maximum)
        normalized["interval_seconds"] = requested
        return normalized

    async def _remove_websocket_subscriptions(
        self, queue: asyncio.Queue,
    ) -> None:
        for subscription_id in tuple(
            self.websocket_subscriptions.get(queue, {})
        ):
            await self._remove_websocket_subscription(queue, subscription_id)

    async def _remove_websocket_subscription(
        self,
        queue: asyncio.Queue,
        subscription_id: str,
    ) -> bool:
        subscriptions = self.websocket_subscriptions.get(queue)
        if not subscriptions or subscription_id not in subscriptions:
            return False
        key = subscriptions.pop(subscription_id)
        if not subscriptions:
            self.websocket_subscriptions.pop(queue, None)
        upstream = self.upstream_subscriptions.get(key)
        if upstream is None:
            return True
        upstream["clients"].discard((queue, subscription_id))
        if upstream["clients"]:
            return True
        self.upstream_subscriptions.pop(key, None)
        self._close_subscription_stream(upstream)
        return True

    def _open_subscription_stream(
        self,
        instance_id: str,
        operator_name: str,
        topic: str,
        params: dict,
    ) -> socket.socket:
        transport = C2CNodeTransport(self.c2c.client, lambda: False)
        route = transport._route(instance_id)
        if route is None:
            raise ConnectionError(f"探测不到节点 {operator_name}")
        message = {
            "type": "subscription_stream",
            "operator_name": operator_name,
            "identifier": instance_id,
            "route": route[1:],
            "topic": topic,
            "params": params,
        }
        if len(route) == 1:
            message["route"] = [self.c2c.client.instance_id]
            return C2CTransport(
                "127.0.0.1",
                self.state.service_port,
                self.state,
            ).open_stream(message)
        transport._validate_local_route(route)
        return self.registry.open_stream(route[1], message)

    @staticmethod
    def _close_subscription_stream(upstream: dict) -> None:
        connection = upstream.get("connection")
        if connection is None:
            return
        upstream["connection"] = None
        try:
            connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        connection.close()

    def _read_subscription_stream(self, key: tuple, upstream: dict) -> None:
        connection = upstream.get("connection")
        buffer = bytearray()
        error = None
        try:
            while connection is not None:
                chunk = connection.recv(65536)
                if not chunk:
                    break
                buffer.extend(chunk)
                while b"\n" in buffer:
                    line, _, buffer = buffer.partition(b"\n")
                    if not line:
                        continue
                    message = json.loads(line)
                    if self.loop is not None and not self.loop.is_closed():
                        self.loop.call_soon_threadsafe(
                            self._deliver_subscription_message,
                            key,
                            upstream,
                            message,
                        )
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            error = str(exc)
        finally:
            self._close_subscription_stream(upstream)
            if self.loop is not None and not self.loop.is_closed():
                self.loop.call_soon_threadsafe(
                    self._subscription_stream_ended, key, upstream, error
                )

    def _replay_subscription(self, queue: asyncio.Queue, subscription_id: str) -> None:
        key = self.websocket_subscriptions.get(queue, {}).get(subscription_id)
        upstream = self.upstream_subscriptions.get(key)
        if upstream is not None and "latest" in upstream:
            self._queue_subscription_event(queue, subscription_id, upstream["latest"])

    @staticmethod
    def _queue_subscription_event(queue, subscription_id, event):
        if queue.full():
            queue.get_nowait()
        queue.put_nowait({**event, "subscription_id": subscription_id})

    def _deliver_subscription_message(
        self, key: tuple, upstream: dict, message: dict,
    ) -> None:
        if self.upstream_subscriptions.get(key) is not upstream:
            return
        is_error = message.get("type") == "subscription_error"
        event = {
            "type": "node_subscription_error" if is_error else "node_subscription_event",
            "instance_id": upstream["instance_id"],
            "operator_name": upstream["operator_name"],
            "topic": upstream["topic"],
            "data": message.get("data"),
        }
        if message.get("error"):
            event["error"] = message["error"]
        if not is_error and message.get("replay_latest") is True:
            upstream["latest"] = event
        for queue, subscription_id in tuple(upstream["clients"]):
            self._queue_subscription_event(queue, subscription_id, event)

    def _subscription_stream_ended(
        self, key: tuple, upstream: dict, error: Optional[str],
    ) -> None:
        if self.upstream_subscriptions.get(key) is not upstream:
            return
        self.upstream_subscriptions.pop(key, None)
        for queue, subscription_id in tuple(upstream["clients"]):
            subscriptions = self.websocket_subscriptions.get(queue, {})
            subscriptions.pop(subscription_id, None)
            if not subscriptions:
                self.websocket_subscriptions.pop(queue, None)
            message = {
                "type": "node_subscription_end",
                "subscription_id": subscription_id,
                "instance_id": upstream["instance_id"],
                "operator_name": upstream["operator_name"],
                "topic": upstream["topic"],
            }
            if error:
                message["error"] = error
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(message)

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

    def _topology_changed(self, change: dict) -> None:
        for instance_id in change.get("removed_instance_ids") or ():
            for key in tuple(self.generation_states):
                if key[0] == instance_id:
                    self.generation_states.pop(key, None)
        if self.loop is None or self.loop.is_closed():
            return
        event_type = change.get("type")
        node = change.get("node") or {}
        if event_type == "topology_reconciled":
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
            return
        self.loop.call_soon_threadsafe(self._publish, event_type, node)

    def relay_event(self, envelope: dict) -> None:
        event = dict(envelope.get("event") or {})
        if self.topology.consume(envelope):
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
                    previous_state = self.generation_states.get(key) or {}
                    if observed_at >= float(
                        previous_state.get("observed_at") or 0
                    ):
                        self.generation_states[key] = {
                            "member_removed": True,
                            "observed_at": observed_at,
                        }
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
            operator_name = event.get("operator_name")
            if isinstance(operator_name, str) and operator_name:
                member_key = (node_id, operator_name)
                member_tasks = self.member_running_tasks.get(member_key, 0)
                if event["type"] == "run_start":
                    member_tasks += 1
                else:
                    member_tasks = max(0, member_tasks - 1)
                self.member_running_tasks[member_key] = member_tasks
                event["member_running_tasks"] = member_tasks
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
        watchdog_enabled: Optional[bool] = None,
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
        if action == "watchdog":
            request["enabled"] = watchdog_enabled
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
        topology_nodes = [
            (peer["instance_id"], peer)
            for peer in self.topology.snapshot(reachable_only=True)
            if isinstance(peer.get("instance_id"), str)
        ]
        nodes = [
            self._visible_node(
                peer.get("node_id") or instance_id,
                peer,
                peer.get("network_id"),
            )
            for instance_id, peer in topology_nodes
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
                if not (
                    self.generation_states.get((
                        instance_id, member.get("operator_name")
                    )) or {}
                ).get("member_removed")
                or float(peer.get("announced_at") or 0) >= float((
                    self.generation_states.get((
                        instance_id, member.get("operator_name")
                    )) or {}
                ).get("observed_at") or 0)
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
                and not self.generation_states[
                    (parent_instance_id, operator_name)
                ].get("member_removed")
            )
            for member in members:
                state = self.generation_states.get((
                    instance_id,
                    member.get("operator_name"),
                ))
                if state is None or (
                    member.get("business") is not None
                    and float(peer.get("announced_at") or 0)
                    >= float(state.get("observed_at") or 0)
                ):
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
