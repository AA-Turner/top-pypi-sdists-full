from __future__ import annotations

import logging
import socket
import threading
import time
import uuid
from concurrent.futures import (
    FIRST_COMPLETED,
    ThreadPoolExecutor,
    as_completed,
    wait,
)
from typing import Any

from adp_operator.c2c.peer_registry import PeerRegistry
from adp_operator.c2c.protocol import connection_closed, read_json_response, send_json, wait_readable
from adp_operator.c2c.socket_channel import relay_sockets
from adp_operator.c2c.capabilities import peer_has_capability


ROUTE_PROBE_GROUP_TIMEOUT = 10
ROUTE_PROBE_GROUP_IDLE_TIMEOUT = 3
WEIGHT_PRIORITY = {"high": 0, "medium": 1, "low": 2}


class RequestTracker:
    def __init__(self, ttl: float):
        self.ttl = ttl
        self._seen: dict[str, float] = {}
        self._lock = threading.Lock()

    def seen_or_add(self, request_id: str) -> bool:
        now = time.time()
        with self._lock:
            self._seen = {
                key: seen_at
                for key, seen_at in self._seen.items()
                if now - seen_at <= self.ttl
            }
            if request_id in self._seen:
                return True
            self._seen[request_id] = now
            return False


def discover_route(
    node_id: str,
    instance_id: str,
    identifier: str,
    registry: PeerRegistry,
    request_tracker: RequestTracker,
    probe_id: str | None = None,
    sender_node_id: str | None = None,
    force_probe: bool = False,
) -> list[str] | None:
    # route_probe 与 route_probe_group 都是网络探测。物理父层邻居和在线
    # 业务 Generation 必须使用同一传播边界，否则 Bridge Generation 无法
    # 把单路径探测继续传播到远端网络。
    source_id = instance_id or node_id
    local = registry.event_peers()
    # route_probe 的返回值只能由探测请求实际经过的实例组成。注册表中的
    # next_hop/via 只描述目录关系，不能据此拼接或压缩 route；否则返回的
    # 相邻 instance_id 之间可能根本没有可用的直接连接。
    probe_id = probe_id or uuid.uuid4().hex
    if request_tracker.seen_or_add(f"route_probe:{probe_id}"):
        return None
    peer_ids = sorted(
        peer_id for peer_id, peer in local.items()
        if peer.get("instance_id") != sender_node_id
        and peer.get("instance_id") != instance_id
    )
    if not peer_ids:
        return None

    def probe_peer(peer_id: str) -> list[str] | None:
        peer_instance_id = local[peer_id].get("instance_id") or peer_id
        try:
            with registry.open_event_connection(
                peer_id, timeout=2
            ) as connection:
                connection.settimeout(2)
                send_json(connection, {
                    "type": "route_probe",
                    "probe_id": probe_id,
                    "identifier": identifier,
                    "sender_node_id": instance_id,
                    "force_probe": force_probe,
                })
                response = read_json_response(connection, limit=64 * 1024)
        except (ConnectionError, OSError, RuntimeError, TimeoutError, ValueError) as error:
            logging.debug(
                "[路由探测] %s -> %s 经 %s 失败: %s",
                node_id, identifier, peer_id, error,
            )
            return None
        route = response.get("route")
        if (
            response.get("type") != "route_probe_ack"
            or response.get("status") != "ok"
            or response.get("identifier") != identifier
            or not isinstance(route, list)
            or not route
            or route[0] != peer_instance_id
            or not isinstance(route[-1], str)
            or not route[-1]
            or source_id in route
            or len(route) != len(set(route))
        ):
            logging.debug(
                "[路由探测] %s -> %s 经 %s 未发现路径: %s",
                node_id, identifier, peer_id, response,
            )
            return None
        return [source_id, *route]

    executor = ThreadPoolExecutor(max_workers=len(peer_ids))
    try:
        futures = [executor.submit(probe_peer, peer_id) for peer_id in peer_ids]
        for future in as_completed(futures):
            route = future.result()
            if route is not None:
                return route
    finally:
        executor.shutdown(wait=False, cancel_futures=True)
    return None


def discover_route_group(
    node_id: str,
    instance_id: str,
    identifier: str,
    registry: PeerRegistry,
    request_tracker: RequestTracker,
    local_match: dict[str, Any] | list[dict[str, Any]] | None = None,
    probe_id: str | None = None,
    sender_instance_id: str | None = None,
    expires_at: float | None = None,
) -> list[dict[str, Any]]:
    """收集所有同名节点的实例路径，并按权重和距离排序。"""
    if probe_id is None:
        probe_id = uuid.uuid4().hex
    elif not isinstance(probe_id, str) or not probe_id:
        raise ValueError("route_probe_group probe_id 必须是非空字符串")
    if expires_at is None:
        expires_at = time.time() + ROUTE_PROBE_GROUP_TIMEOUT
    elif not isinstance(expires_at, (int, float)):
        raise ValueError("route_probe_group expires_at 无效")
    if expires_at <= time.time():
        return []
    if request_tracker.seen_or_add(f"route_probe_group:{probe_id}"):
        return []

    source_id = instance_id or node_id
    routes: list[dict[str, Any]] = []

    def connection_count(value: Any) -> int:
        try:
            return max(0, int(value or 0))
        except (TypeError, ValueError):
            return 0

    local_matches = (
        local_match if isinstance(local_match, list)
        else [local_match] if local_match is not None
        else []
    )
    for match in local_matches:
        weight = match.get("weight", "medium")
        if weight not in WEIGHT_PRIORITY:
            weight = "medium"
        target_instance_id = match.get("instance_id") or source_id
        local_route = [source_id]
        if target_instance_id != source_id:
            local_route.append(target_instance_id)
        routes.append({
            "node_id": match.get("node_id") or node_id,
            "operator_name": match.get("operator_name"),
            "instance_id": target_instance_id,
            "weight": weight,
            "connection_count": connection_count(match.get("connection_count")),
            "running_tasks": connection_count(match.get("running_tasks")),
            "run_started_at": match.get("run_started_at"),
            "route": local_route,
        })

    # 普通和虚拟父层都由当前父层目录完整描述。虚拟父层保留自己的身份，
    # 建连时再由 registry 按 via 选择 Bridge Generation 作为下一跳；任何
    # Generation 都不直接进入组探测传播面。
    local = registry.route_probe_peers()
    peer_ids = []
    seen_next_hops = set()
    for peer_id, peer in sorted(local.items()):
        peer_instance_id = peer.get("instance_id") or peer_id
        next_hop_instance_id = peer.get("via") or peer_instance_id
        if (
            peer_instance_id in {sender_instance_id, instance_id}
            or next_hop_instance_id in {sender_instance_id, instance_id}
            or next_hop_instance_id in seen_next_hops
        ):
            continue
        seen_next_hops.add(next_hop_instance_id)
        peer_ids.append(peer_id)

    def probe_peer(peer_id: str) -> tuple[bool, list[dict[str, Any]]]:
        remaining = expires_at - time.time()
        if remaining <= 0:
            return False, []
        peer = local[peer_id]
        peer_instance_id = peer.get("instance_id") or peer_id
        first_hop_instance_id = peer.get("via") or peer_instance_id
        try:
            with registry.open_event_connection(
                peer_id, timeout=min(remaining, 5)
            ) as connection:
                connection.settimeout(remaining)
                send_json(connection, {
                    "type": "route_probe_group",
                    "probe_id": probe_id,
                    "identifier": identifier,
                    "sender_instance_id": instance_id,
                    "expires_at": expires_at,
                })
                response = read_json_response(connection, limit=1024 * 1024)
        except (ConnectionError, OSError, RuntimeError, TimeoutError, ValueError):
            return False, []
        discovered = response.get("routes")
        if (
            response.get("type") != "route_probe_group_ack"
            or response.get("identifier") != identifier
            or not isinstance(discovered, list)
        ):
            return False, []
        valid = []
        for item in discovered:
            route = item.get("route") if isinstance(item, dict) else None
            target_instance_id = item.get("instance_id") if isinstance(item, dict) else None
            if (
                not isinstance(route, list)
                or not route
                or route[0] != first_hop_instance_id
                or source_id in route
                or len(route) != len(set(route))
                or route[-1] != target_instance_id
                or not all(isinstance(value, str) and value for value in route)
                or not isinstance(item.get("node_id"), str)
                or not item["node_id"]
            ):
                continue
            weight = item.get("weight", "medium")
            if weight not in WEIGHT_PRIORITY:
                weight = "medium"
            valid.append({
                "node_id": item["node_id"],
                "operator_name": item.get("operator_name"),
                "instance_id": target_instance_id,
                "weight": weight,
                "connection_count": connection_count(item.get("connection_count")),
                "running_tasks": connection_count(item.get("running_tasks")),
                "run_started_at": item.get("run_started_at"),
                "route": [source_id, *route],
            })
        # ACK 即使没有匹配 route，也代表该网络分支已经完成探测。
        return True, valid

    if peer_ids:
        executor = ThreadPoolExecutor(max_workers=len(peer_ids))
        pending = {
            executor.submit(probe_peer, peer_id) for peer_id in peer_ids
        }
        last_network_ack_at = None
        try:
            while pending:
                remaining = expires_at - time.time()
                if remaining <= 0:
                    break
                timeout = remaining
                # 空结果 ACK 只说明一个分支探测完毕。尚未找到实例时，
                # 不能用空闲窗口截断仍在探测的其他网络分支。
                if routes and last_network_ack_at is not None:
                    idle_remaining = (
                        ROUTE_PROBE_GROUP_IDLE_TIMEOUT
                        - (time.monotonic() - last_network_ack_at)
                    )
                    if idle_remaining <= 0:
                        break
                    timeout = min(timeout, idle_remaining)
                completed, pending = wait(
                    pending,
                    timeout=timeout,
                    return_when=FIRST_COMPLETED,
                )
                if not completed:
                    break
                for future in completed:
                    received_ack, discovered = future.result()
                    if received_ack:
                        last_network_ack_at = time.monotonic()
                        routes.extend(discovered)
        finally:
            for future in pending:
                future.cancel()
            executor.shutdown(wait=False, cancel_futures=True)

    by_instance: dict[str, dict[str, Any]] = {}
    for item in routes:
        target_instance_id = item.get("instance_id")
        if not isinstance(target_instance_id, str) or not target_instance_id:
            continue
        current = by_instance.get(target_instance_id)
        if current is None or len(item["route"]) < len(current["route"]):
            by_instance[target_instance_id] = item
    return sorted(
        by_instance.values(),
        key=lambda item: (
            WEIGHT_PRIORITY.get(item.get("weight"), WEIGHT_PRIORITY["medium"]),
            len(item["route"]),
            item["instance_id"],
        ),
    )


def send_routing_error(
    connection: socket.socket,
    message: dict[str, Any],
    node_id: str,
    error: str,
    invalid_route: list[str] | None = None,
) -> None:
    request_type = message.get("type")
    logging.debug(
        "[路由] %s -> %s 失败: %s",
        node_id,
        message.get("identifier"),
        error,
    )
    response_type = f"{request_type}_error" if request_type in ("run", "call") else "routing_error"
    response = {
        "type": response_type,
        "status": "error",
        "node_id": node_id,
        "identifier": message.get("identifier"),
        "error": error,
    }
    if request_type == "run" and "pipeline_id" in message:
        response["pipeline_id"] = message["pipeline_id"]
    if invalid_route is not None:
        response["invalid_route"] = invalid_route
    send_json(connection, response, newline=request_type in (
        "run", "call", "frontend_stream", "http_stream", "file_stream",
        "proxy_stream", "channel",
    ))


def forward_request(
    connection: socket.socket,
    message: dict[str, Any],
    node_id: str,
    registry: PeerRegistry,
    route: list[str] | None = None,
) -> None:
    identifier = (
        route[-1]
        if isinstance(route, list) and route
        else message.get("identifier") or message.get("operator_name")
    )
    if (
        not isinstance(route, list)
        or len(route) < 2
        or route[-1] != identifier
    ):
        send_routing_error(connection, message, node_id, f"到节点 {identifier} 的指令链路无效")
        return
    next_hop_id = route[1]
    next_hop = registry.get(next_hop_id)
    if (
        next_hop is None
        or next_hop.get("via") is not None
    ):
        send_routing_error(connection, message, node_id, f"直连节点 {next_hop_id} 不可用")
        return

    forwarded = dict(message)
    forwarded["route"] = route[1:]
    forwarded["sender_node_id"] = node_id
    if (peer_has_capability(next_hop, "bridge")
            and not registry.is_bridge() and identifier != next_hop_id
            and "route" not in message):
        forwarded.pop("route", None)
    # 入口维持会话；下游每次只处理当前指令，响应结束后关闭。
    forwarded.pop("session", None)
    if message.get("type") == "get_path":
        path = message.get("path", [])
        if not isinstance(path, list):
            send_routing_error(connection, message, node_id, "path 必须是数组")
            return
        forwarded["path"] = [*path, node_id]
    try:
        if message.get("type") in (
            "file_stream", "http_stream", "frontend_stream", "proxy_stream",
        ):
            with registry.open_stream(next_hop_id, forwarded) as downstream:
                send_json(connection, {
                    "type": "stream_ready",
                    "status": "ok",
                })
                relay_sockets(connection, downstream)
            return
        if message.get("type") == "channel":
            with registry.open_channel(
                next_hop_id,
                message["channel"],
                message=forwarded,
            ) as downstream:
                send_json(connection, {
                    "type": "channel_ack",
                    "channel": message["channel"],
                    "channel_session_id": message.get("channel_session_id"),
                    "status": "ok",
                })
                relay_sockets(connection, downstream)
            return
        with registry.open_connection(next_hop_id, timeout=5) as downstream:
            downstream.settimeout(None)
            send_json(downstream, forwarded)
            while True:
                if connection_closed(connection):
                    return
                if not wait_readable(downstream, 0.1):
                    continue
                chunk = downstream.recv(65536)
                if not chunk:
                    break
                connection.sendall(chunk)
    except (OSError, KeyError, RuntimeError, ValueError) as error:
        send_routing_error(
            connection,
            message,
            node_id,
            f"转发到 {next_hop_id} 失败: {error}",
        )
