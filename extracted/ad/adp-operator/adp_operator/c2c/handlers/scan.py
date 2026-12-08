from __future__ import annotations

import socket
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional

from adp_operator.c2c.operator_executor import OperatorExecutor
from adp_operator.c2c.peer_registry import PeerRegistry
from adp_operator.c2c.protocol import read_json_response, send_json
from adp_operator.c2c.routing import RequestTracker


SCAN_TTL_SECONDS = 5


def collect_scan(
    message: dict,
    node_id: str,
    registry: PeerRegistry,
    executor: Optional[OperatorExecutor],
    request_tracker: RequestTracker,
) -> dict:
    scan_id = message.get("scan_id") or uuid.uuid4().hex
    expires_at = message.get("expires_at") or time.time() + SCAN_TTL_SECONDS
    if not isinstance(scan_id, str) or not scan_id:
        raise ValueError("scan_id 必须是非空字符串")
    if not isinstance(expires_at, (int, float)):
        raise ValueError("scan expires_at 无效")
    if expires_at <= time.time() or request_tracker.seen_or_add(f"scan:{scan_id}"):
        return {"type": "scan_end", "scan_id": scan_id, "operators": []}

    operators = []
    errors = []
    local_executors = (
        executor.executors() if executor is not None
        and callable(getattr(executor, "executors", None))
        else (executor,) if executor is not None else ()
    )
    for candidate in local_executors:
        scan_handler = vars(candidate).get("scan")
        if not callable(scan_handler):
            continue
        try:
            operators.extend(scan_handler())
        except Exception as error:
            errors.append({"node_id": node_id, "error": str(error)})

    previous_node_id = message.get("sender_node_id")
    peers = [
        peer_id
        for peer_id in registry.event_peers()
        if peer_id != previous_node_id
    ]

    def forward(peer_id: str) -> dict | None:
        remaining = expires_at - time.time()
        if remaining <= 0:
            return None
        try:
            with registry.open_event_connection(
                peer_id, timeout=min(remaining, 5)
            ) as remote:
                remote.settimeout(remaining)
                send_json(remote, {
                    "type": "scan",
                    "scan_id": scan_id,
                    "expires_at": expires_at,
                    "sender_node_id": node_id,
                })
                return read_json_response(remote, limit=16 * 1024 * 1024)
        except (ConnectionError, OSError, RuntimeError, TimeoutError, ValueError) as error:
            errors.append({"node_id": peer_id, "error": str(error)})
            return None

    if peers:
        pool = ThreadPoolExecutor(max_workers=len(peers))
        futures = [pool.submit(forward, peer_id) for peer_id in peers]
        try:
            for future in as_completed(
                futures,
                timeout=max(0.0, expires_at - time.time()),
            ):
                response = future.result()
                if response is None:
                    continue
                if response.get("type") not in {"scan_ack", "scan_end"}:
                    continue
                operators.extend(response.get("operators", []))
                errors.extend(response.get("errors", []))
        except TimeoutError:
            pass
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

    unique_operators = {}
    for operator in operators:
        if not isinstance(operator, dict):
            continue
        key = (
            operator.get("name"),
            operator.get("module_name"),
            operator.get("module_file"),
        )
        unique_operators.setdefault(key, operator)

    response = {
        "type": "scan_ack" if unique_operators else "scan_end",
        "node_id": node_id,
        "scan_id": scan_id,
        "operators": list(unique_operators.values()),
    }
    if errors:
        response["errors"] = errors
    return response


def handle_scan(
    connection: socket.socket,
    message: dict,
    node_id: str,
    registry: PeerRegistry,
    executor: Optional[OperatorExecutor],
    request_tracker: RequestTracker,
) -> None:
    send_json(
        connection,
        collect_scan(message, node_id, registry, executor, request_tracker),
    )
