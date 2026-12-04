import socket
import time
from typing import Any, Optional

from adp_operator.c2c.config import BROADCAST_BASE_PORT, SERVICE_BASE_PORT
from adp_operator.c2c.operator_executor import OperatorExecutor
from adp_operator.c2c.peer_registry import PeerRegistry
from adp_operator.c2c.protocol import read_json_response, send_json
from adp_operator.c2c.state import RuntimeState
from adp_operator.c2c.capabilities import peer_has_capability


def connect_peer(
    peer_id: str,
    node_id: str,
    registry: PeerRegistry,
    state: RuntimeState,
) -> dict[str, Any]:
    if not isinstance(peer_id, str) or not peer_id:
        raise ValueError("node_id 必须是非空字符串")
    peer = registry.get(peer_id)
    if peer is None:
        raise ValueError(f"未发现节点: {peer_id}")

    with registry.open_connection(peer_id, timeout=5) as connection:
        send_json(
            connection,
            {
                "type": "handshake",
                "node_id": node_id,
                "service_port": state.service_port,
                "broadcast_port": state.broadcast_port,
            },
        )
        acknowledgement = read_json_response(connection, limit=4096)
        if (
            acknowledgement.get("type") != "handshake_ack"
            or acknowledgement.get("node_id") != peer_id
        ):
            raise ValueError("节点握手响应不匹配")

    registry.refresh_if_unchanged(peer_id, peer)
    return {"node_id": peer_id, **peer}


def handle_discover(
    connection: socket.socket,
    message: dict[str, Any],
    node_id: str,
    instance_id: str,
    registry: PeerRegistry,
    state: RuntimeState,
    executor: Optional[OperatorExecutor],
) -> None:
    sender = message.get("sender_info")
    discovered = registry.snapshot_for(
        message.get("node_id"), message.get("instance_id")
    )
    local_ip = connection.getsockname()[0]
    for peer in discovered.values():
        broadcast_port = peer.get("broadcast_port")
        if (
            peer["ip"].startswith("127.")
            or not isinstance(broadcast_port, int)
            or not 0 < broadcast_port <= 65535
        ):
            continue
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
                probe.connect((peer["ip"], broadcast_port))
                local_ip = probe.getsockname()[0]
            break
        except OSError:
            continue

    runtime_info = executor.get_runtime_info() if executor is not None else {}
    local = {
        **runtime_info,
        "node_id": node_id,
        "ip": local_ip,
        "port": state.service_port,
        "broadcast_port": state.broadcast_port,
        "last_seen": time.time(),
        "operator_name": executor.operator_name if executor else None,
        "instance_id": instance_id,
        "started_at": state.started_at,
        "via": None,
    }
    if executor is not None:
        local["operator_info"] = executor.get_extra_info()
    # discover 返回的是物理节点目录；网络连接状态由父层 Registry 管理，
    # 不能被业务 Generation 的旧运行时快照覆盖。
    local["tcp_neighbors"] = list(registry.tcp_neighbors)
    local["observer_instances"] = list(registry.observer_instances)
    local["observer_generation"] = registry.observer_generation
    local["observer_topology_stable"] = registry.observer_topology_stable()
    local["bridge_neighbors"] = registry.bridge_neighbors()
    discovered[node_id] = local
    discovered.update(registry.virtual_node_topology())
    topology = {}
    if registry.is_bridge() and (
        not isinstance(sender, dict)
        or not peer_has_capability(sender, "bridge")
    ):
        # A local client queries its own bridge's cached directory. Do not
        # broadcast it or obtain it by probing the remote services individually.
        runtime_info = executor.get_runtime_info() if executor else {}
        local["remote_services"] = runtime_info.get(
            "remote_services", registry.service_catalog()
        )
        bridge_topology = {
            key: peer for key, peer in discovered.items()
            if peer.get("reverse") or peer.get("bridge_gateway")
            or (discovered.get(peer.get("via")) or {}).get("reverse")
        }
        topology = bridge_topology
        discovered = {key: peer for key, peer in discovered.items() if key not in topology}
    send_json(
        connection,
        {"type": "discover_ack", "node_id": node_id, "peers": discovered, "topology": topology},
    )


def handle_connect(
    connection: socket.socket,
    message: dict[str, Any],
    node_id: str,
    registry: PeerRegistry,
    state: RuntimeState,
) -> None:
    try:
        peer = connect_peer(message.get("node_id"), node_id, registry, state)
        response = {"type": "connect_ack", "status": "ok", "peer": peer}
    except (OSError, ValueError, TypeError) as error:
        response = {"type": "connect_ack", "status": "error", "error": str(error)}
    send_json(connection, response)


def handle_handshake(
    connection: socket.socket,
    address: tuple[str, int],
    message: dict[str, Any],
    node_id: str,
    registry: PeerRegistry,
) -> str:
    peer_id = message.get("node_id")
    send_json(connection, {"type": "handshake_ack", "node_id": node_id})
    previous = registry.get(peer_id) or {}
    registry.update_direct(
        peer_id,
        {
            "ip": address[0],
            "port": message.get("service_port", SERVICE_BASE_PORT),
            "broadcast_port": message.get("broadcast_port", BROADCAST_BASE_PORT),
            "operator_name": previous.get("operator_name"),
            "instance_id": message.get("instance_id"),
            "last_active_at": previous.get("last_active_at"),
            "last_seen": time.time(),
        },
    )
    return peer_id

