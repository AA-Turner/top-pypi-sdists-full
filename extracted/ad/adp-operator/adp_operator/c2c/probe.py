"""C2C 网络无指向探测波。"""
from __future__ import annotations


import logging
import queue
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable

from adp_operator.c2c.protocol import read_json_response, send_json
from adp_operator.c2c.socket_channel import read_json_response_line
from adp_operator.c2c.capabilities import peer_has_capability


PROBE_TTL_SECONDS = 10


def make_probe(
    payload: dict[str, Any],
    timeout: float,
    multiple: bool = False,
) -> dict[str, Any]:
    now = time.time()
    return {
        "type": "probe",
        "probe_id": uuid.uuid4().hex,
        "created_at": now,
        "expires_at": now + min(timeout, PROBE_TTL_SECONDS),
        "payload": dict(payload),
        "route": [],
        "multiple": bool(multiple),
    }


def propagate_probe(
    message: dict[str, Any],
    node_id: str,
    instance_id: str,
    registry,
    request_tracker,
    handler: Callable[[dict[str, Any]], Any] | None = None,
    operator_name: str | None = None,
) -> dict[str, Any] | None:
    probe_id = message.get("probe_id")
    expires_at = message.get("expires_at")
    payload = message.get("payload")
    if not isinstance(probe_id, str) or not probe_id:
        raise ValueError("probe_id 必须是非空字符串")
    if not isinstance(expires_at, (int, float)):
        raise ValueError("probe expires_at 无效")
    if not isinstance(payload, dict):
        raise ValueError("probe payload 必须是对象")
    route = message.get("route", [])
    if (
        not isinstance(route, list)
        or not all(isinstance(peer_id, str) and peer_id for peer_id in route)
        or len(route) != len(set(route))
    ):
        raise ValueError("probe route 必须是不重复的实例 ID 数组")
    if instance_id in route:
        return None
    current_route = [*route, instance_id]
    if expires_at <= time.time():
        return None
    if request_tracker.seen_or_add(f"probe:{probe_id}"):
        return None

    def handle_local() -> dict[str, Any] | None:
        if handler is None:
            return None
        try:
            result = handler(dict(payload))
        except Exception:
            logging.exception(
                "[Probe] 节点处理探测指令失败: probe_id=%s "
                "probe_type=%s identifier=%s node_id=%s instance_id=%s "
                "route=%s",
                probe_id,
                payload.get("type"),
                payload.get("identifier"),
                node_id,
                instance_id,
                current_route,
            )
            return None
        if not result:
            return None
        acknowledgement = {
            "type": "probe_ack",
            "status": "confirmed",
            "probe_id": probe_id,
            "node_id": node_id,
            "instance_id": instance_id,
            "route": current_route,
            "confirmed_at": time.time(),
        }
        if isinstance(operator_name, str) and operator_name:
            acknowledgement["operator_name"] = operator_name
        if isinstance(result, dict):
            acknowledgement["result"] = result
            matched_operator = result.get("operator_name")
            if isinstance(matched_operator, str) and matched_operator:
                acknowledgement["operator_name"] = matched_operator
            matched_instance = result.get("instance_id")
            if (
                isinstance(matched_instance, str)
                and matched_instance
                and matched_instance not in current_route
            ):
                acknowledgement["instance_id"] = matched_instance
                acknowledgement["route"] = [*current_route, matched_instance]
        return acknowledgement

    def forward(peer_id: str) -> dict[str, Any] | None:
        remaining = expires_at - time.time()
        if remaining <= 0:
            return None
        try:
            with registry.open_event_connection(
                peer_id, timeout=min(remaining, 5)
            ) as connection:
                connection.settimeout(remaining)
                forwarded = {
                    **message,
                    "sender_instance_id": instance_id,
                    "route": current_route,
                }
                forwarded.pop("session", None)
                forwarded.pop("session_id", None)
                send_json(connection, forwarded)
                response = read_json_response(connection, limit=64 * 1024)
        except (ConnectionError, OSError, RuntimeError, TimeoutError, ValueError):
            return None
        if (
            response.get("type") == "probe_ack"
            and response.get("status") == "confirmed"
            and response.get("probe_id") == probe_id
            and isinstance(response.get("route"), list)
            and response["route"][:len(current_route)] == current_route
            and all(
                isinstance(route_instance_id, str) and route_instance_id
                for route_instance_id in response["route"]
            )
            and len(response["route"]) == len(set(response["route"]))
            and response["route"][-1] == response.get("instance_id")
        ):
            return response
        return None

    response = handle_local()
    if response is not None:
        return response

    previous_instance_id = message.get(
        "sender_instance_id", message.get("sender_node_id")
    )
    direct_peers = registry.event_peers()
    regular_peers = [
        peer_id
        for peer_id, peer in direct_peers.items()
        if peer.get("instance_id") != previous_instance_id
        and not peer_has_capability(peer, "bridge")
    ]
    bridge_peers = [
        peer_id
        for peer_id, peer in direct_peers.items()
        if peer.get("instance_id") != previous_instance_id
        and peer_has_capability(peer, "bridge")
    ]

    def forward_group(peer_ids: list[str]) -> dict[str, Any] | None:
        if not peer_ids or expires_at <= time.time():
            return None
        executor = ThreadPoolExecutor(max_workers=len(peer_ids))
        futures = [executor.submit(forward, peer_id) for peer_id in peer_ids]
        try:
            for future in as_completed(
                futures, timeout=max(0.0, expires_at - time.time())
            ):
                response = future.result()
                if response is not None:
                    for pending in futures:
                        pending.cancel()
                    return response
        except TimeoutError:
            return None
        finally:
            executor.shutdown(wait=False, cancel_futures=True)
        return None

    # Bridge 不能作为第二阶段等待普通节点全部返回后再探测。普通节点会在
    # 自己的分支中继续等待到 probe 过期，导致跨网路径永远没有机会启动。
    # 保留普通节点优先的排列，但让所有相邻节点在同一轮并发探测中参与。
    response = forward_group([*regular_peers, *bridge_peers])
    if response is not None:
        return response
    return None


def propagate_probe_many(
    message: dict[str, Any],
    node_id: str,
    instance_id: str,
    registry,
    request_tracker,
    handler: Callable[[dict[str, Any]], Any] | None = None,
    operator_name: str | None = None,
):
    """流式返回探测窗口内的全部 probe_ack。"""
    probe_id = message.get("probe_id")
    expires_at = message.get("expires_at")
    payload = message.get("payload")
    route = message.get("route", [])
    if not isinstance(probe_id, str) or not probe_id:
        raise ValueError("probe_id 必须是非空字符串")
    if not isinstance(expires_at, (int, float)):
        raise ValueError("probe expires_at 无效")
    if not isinstance(payload, dict):
        raise ValueError("probe payload 必须是对象")
    if (
        not isinstance(route, list)
        or not all(isinstance(peer_id, str) and peer_id for peer_id in route)
        or len(route) != len(set(route))
    ):
        raise ValueError("probe route 必须是不重复的实例 ID 数组")
    if instance_id in route or expires_at <= time.time():
        return
    if request_tracker.seen_or_add(f"probe:{probe_id}"):
        return

    current_route = [*route, instance_id]
    if handler is not None:
        try:
            result = handler(dict(payload))
        except Exception:
            logging.exception(
                "[Probe] 节点处理探测指令失败: probe_id=%s "
                "probe_type=%s identifier=%s node_id=%s instance_id=%s "
                "route=%s",
                probe_id,
                payload.get("type"),
                payload.get("identifier"),
                node_id,
                instance_id,
                current_route,
            )
            result = None
        if result:
            acknowledgement = {
                "type": "probe_ack",
                "status": "confirmed",
                "probe_id": probe_id,
                "node_id": node_id,
                "instance_id": instance_id,
                "route": current_route,
                "confirmed_at": time.time(),
            }
            if isinstance(operator_name, str) and operator_name:
                acknowledgement["operator_name"] = operator_name
            if isinstance(result, dict):
                acknowledgement["result"] = result
                matched_operator = result.get("operator_name")
                if isinstance(matched_operator, str) and matched_operator:
                    acknowledgement["operator_name"] = matched_operator
                matched_instance = result.get("instance_id")
                if (
                    isinstance(matched_instance, str)
                    and matched_instance
                    and matched_instance not in current_route
                ):
                    acknowledgement["instance_id"] = matched_instance
                    acknowledgement["route"] = [
                        *current_route, matched_instance,
                    ]
            yield acknowledgement

    previous_instance_id = message.get(
        "sender_instance_id", message.get("sender_node_id")
    )
    direct_peers = registry.event_peers()
    peer_ids = [
        peer_id for peer_id, peer in direct_peers.items()
        if peer.get("instance_id") != previous_instance_id
        and peer.get("instance_id") not in current_route
    ]
    if not peer_ids:
        return

    responses: queue.Queue = queue.Queue()
    completed = object()

    def forward(peer_id: str) -> None:
        remaining = expires_at - time.time()
        if remaining <= 0:
            responses.put(completed)
            return
        try:
            with registry.open_event_connection(
                peer_id, timeout=min(remaining, 5)
            ) as connection:
                connection.settimeout(remaining)
                forwarded = {
                    **message,
                    "multiple": True,
                    "sender_instance_id": instance_id,
                    "route": current_route,
                }
                forwarded.pop("session", None)
                forwarded.pop("session_id", None)
                send_json(connection, forwarded)
                while time.time() < expires_at:
                    response = read_json_response_line(connection)
                    if (
                        response.get("type") == "probe_end"
                        and response.get("probe_id") == probe_id
                    ):
                        break
                    response_route = response.get("route")
                    if (
                        response.get("type") == "probe_ack"
                        and response.get("status") == "confirmed"
                        and response.get("probe_id") == probe_id
                        and isinstance(response_route, list)
                        and response_route[:len(current_route)] == current_route
                        and response_route[-1:] == [response.get("instance_id")]
                        and len(response_route) == len(set(response_route))
                        and all(
                            isinstance(value, str) and value
                            for value in response_route
                        )
                    ):
                        responses.put(response)
        except (ConnectionError, OSError, RuntimeError, TimeoutError, ValueError):
            pass
        finally:
            responses.put(completed)

    executor = ThreadPoolExecutor(max_workers=len(peer_ids))
    for peer_id in peer_ids:
        executor.submit(forward, peer_id)
    finished = 0
    seen_instances = {instance_id}
    try:
        while finished < len(peer_ids):
            remaining = expires_at - time.time()
            if remaining <= 0:
                break
            try:
                response = responses.get(timeout=remaining)
            except queue.Empty:
                break
            if response is completed:
                finished += 1
                continue
            target_instance_id = response.get("instance_id")
            if target_instance_id in seen_instances:
                continue
            seen_instances.add(target_instance_id)
            yield response
    finally:
        executor.shutdown(wait=False, cancel_futures=True)
