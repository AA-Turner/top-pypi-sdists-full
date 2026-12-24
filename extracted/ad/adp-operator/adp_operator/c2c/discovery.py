import ipaddress
import json
import logging
import os
import socket
import threading
import time
from itertools import chain
from typing import Optional

from adp_operator.c2c.operator_executor import OperatorExecutor
from adp_operator.c2c.capabilities import peer_has_capability

from adp_operator.c2c.config import (
    BROADCAST_BASE_PORT,
    BROADCAST_INTERVAL,
    BROADCAST_PORT_RANGE,
    BRIDGE_BROADCAST_INTERVAL,
    OBSERVER_RECOVERY_BROADCAST_INTERVAL,
    c2c_debug_local_only,
)
from adp_operator.c2c.peer_registry import PeerRegistry
from adp_operator.c2c.protocol import read_json_response, send_json
from adp_operator.c2c.socket_channel import read_json_response_line
from adp_operator.c2c.state import RuntimeState


def _fixed_advertise_ip(network: Optional[str]) -> Optional[str]:
    if c2c_debug_local_only() or (network and network.startswith("127.")):
        return "127.0.0.1"
    configured = os.getenv("C2C_ADVERTISE_IP") or os.getenv("POD_IP")
    if configured:
        address = ipaddress.IPv4Address(configured)
        if address.is_unspecified or address.is_multicast or str(address) == "255.255.255.255":
            raise ValueError("C2C_ADVERTISE_IP 必须是可连接的 IPv4 地址")
        return str(address)
    return None


def _broadcast_source_ip(network: Optional[str]) -> Optional[str]:
    target = (
        str(ipaddress.IPv4Network(network, strict=False).broadcast_address)
        if network else "255.255.255.255"
    )
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            probe.connect((target, BROADCAST_BASE_PORT))
            address = probe.getsockname()[0]
        if address != "0.0.0.0":
            return address
    except OSError:
        # 网卡切换期间可能暂时没有路由，避免每个应答都记录一次异常。
        return None
    return None


def resolve_advertise_ip(network: Optional[str]) -> Optional[str]:
    return _fixed_advertise_ip(network) or _broadcast_source_ip(network)


def _refresh_advertise_ip(state: RuntimeState, network: Optional[str]) -> None:
    # UDP connect 只查询系统选路，不向网络发送探测包。断网时退回报文源地址。
    address = resolve_advertise_ip(network)
    previous = state.advertise_ip
    if address != previous:
        state.advertise_ip = address
        logging.info(
            "[广播] 通告地址变更: node_id=%s instance_id=%s old=%s new=%s",
            *state.identity(), previous, address,
        )


def broadcast_announce(
    node_id: str,
    instance_id: str,
    network: Optional[str],
    send_socket: socket.socket,
    stop_event: threading.Event,
    operator_name: Optional[str],
    state: RuntimeState,
    executor: Optional[OperatorExecutor],
    registry: PeerRegistry,
) -> None:
    local_only = c2c_debug_local_only() or (network or "").startswith("127.")
    if local_only:
        broadcast_address = "127.0.0.1"
    elif network:
        broadcast_address = str(ipaddress.IPv4Network(network, strict=False).broadcast_address)
    else:
        broadcast_address = "<broadcast>"
    targets = [
        (broadcast_address, BROADCAST_BASE_PORT + offset)
        for offset in range(BROADCAST_PORT_RANGE)
    ]
    logging.info(
        "[广播] %s → %s", "同机模式" if local_only else "网络模式", broadcast_address
    )

    def send_announce() -> None:
        _refresh_advertise_ip(state, network)
        message = _announce_message(state, operator_name, executor, registry)
        destinations = targets
        # 同机补发也必须跟随网卡变化。显式通告地址可能是映射地址。
        if not local_only:
            local_ip = (
                _broadcast_source_ip(network)
                if _fixed_advertise_ip(network) else message["advertise_ip"]
            )
            if local_ip:
                destinations = chain(targets, ((local_ip, port) for _, port in targets))
        _send_datagram(send_socket, destinations, message)

    send_announce()
    is_bridge = registry.is_bridge()
    startup_remaining = 2
    retry_delay = BROADCAST_INTERVAL
    next_broadcast = time.monotonic() + retry_delay
    while not stop_event.is_set():
        timeout = max(0, next_broadcast - time.monotonic())
        runtime_changed = state.identity_changed.wait(min(timeout, 0.5))
        if stop_event.is_set():
            break
        if runtime_changed:
            state.identity_changed.clear()
        if runtime_changed or time.monotonic() >= next_broadcast:
            observer_recovery = not registry.observer_topology_stable()
            send_announce()
            if startup_remaining > 0:
                startup_remaining -= 1
            if is_bridge and startup_remaining == 0:
                retry_delay = BRIDGE_BROADCAST_INTERVAL
            elif observer_recovery and startup_remaining == 0:
                retry_delay = OBSERVER_RECOVERY_BROADCAST_INTERVAL
            elif not registry.active():
                retry_delay = min(retry_delay * 2, 60)
            else:
                retry_delay = BROADCAST_INTERVAL
            next_broadcast = time.monotonic() + retry_delay


def _announce_message(
    state: RuntimeState,
    operator_name: Optional[str],
    executor: Optional[OperatorExecutor],
    registry: PeerRegistry,
    *,
    reply_requested: bool = True,
) -> dict:
    node_id, instance_id = state.identity()
    message = {
            "type": "announce",
            "node_id": node_id,
            "instance_id": instance_id,
            "operator_name": operator_name,
            "service_port": state.service_port,
            "advertise_ip": state.advertise_ip,
            "broadcast_port": state.broadcast_port,
            "started_at": state.started_at,
            "observer_exempt": state.observer_exempt,
            "reply_requested": reply_requested,
            "timestamp": time.time(),
        }
    if executor is not None:
        runtime_info = executor.get_runtime_info()
        for key in (
            "last_active_at", "channels", "dependent",
            "missing_dependencies", "dependency_ready",
            "c2c_capabilities", "business_alive", "business_online",
            "business_status", "bridge_observed_at",
            "remote_directory_revision",
        ):
            if key in runtime_info:
                message[key] = runtime_info[key]
        discovery_info = getattr(executor, "get_discovery_info", None)
        message["operator_info"] = (
            discovery_info()
            if callable(discovery_info)
            else executor.get_extra_info()
        )
    # 观察者和 Bridge 拓扑属于物理父层。业务 Generation 的运行时描述
    # 可能仍带有启动时快照，不能覆盖父层当前维护的连接关系。
    message["tcp_neighbors"] = list(registry.tcp_neighbors)
    message["bridge_neighbors"] = registry.bridge_neighbors()
    message["directory_revision"] = registry.directory_revision()
    return message


def _sync_direct_peer_directory(
    peer_id: str,
    registry: PeerRegistry,
    state: RuntimeState,
    executor: Optional[OperatorExecutor],
) -> None:
    try:
        with registry.open_connection(peer_id, timeout=5) as connection:
            node_id, instance_id = state.identity()
            send_json(connection, {
                "type": "discover",
                "node_id": node_id,
                "instance_id": instance_id,
                "session": False,
                "sender_info": {
                    "operator_name": executor.operator_name if executor else None,
                    "instance_id": instance_id,
                    **(executor.get_runtime_info() if executor else {}),
                },
            })
            response = read_json_response_line(connection)
        if response.get("type") != "discover_ack":
            return
        discovered = response.get("peers")
        if isinstance(discovered, dict):
            source = discovered.get(peer_id)
            if isinstance(source, dict):
                registry.update_remote_catalog(
                    peer_id, source.get("remote_services")
                )
            registry.merge_discovered(instance_id, peer_id, discovered)
        topology = response.get("topology")
        if isinstance(topology, dict):
            registry.update_display_topology(peer_id, topology)
    except (ConnectionError, OSError, RuntimeError, TimeoutError, ValueError):
        return


def _send_datagram(send_socket, targets, message) -> None:
    message = json.dumps(
        message, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")
    for target in targets:
        try:
            send_socket.sendto(message, target)
        except OSError:
            pass


def listen_broadcast(
    node_id: str,
    instance_id: str,
    receive_socket: socket.socket,
    registry: PeerRegistry,
    state: RuntimeState,
    stop_event: threading.Event,
    executor: Optional[OperatorExecutor],
    event_bus,
    network: Optional[str] = None,
) -> None:
    local_only = c2c_debug_local_only()
    receive_socket.settimeout(1.0)
    while not stop_event.is_set():
        address = None
        message = None
        try:
            data, address = receive_socket.recvfrom(65535)
            if (
                local_only
                and not ipaddress.ip_address(address[0]).is_loopback
            ):
                continue
            message = json.loads(data.decode("utf-8"))
            if message.get("type") not in ("announce", "leave"):
                continue

            node_id, instance_id = state.identity()
            peer_id = message["node_id"]
            peer_instance_id = message.get("instance_id")
            if peer_id == node_id and peer_instance_id == instance_id:
                continue
            advertised_ip = message.get("advertise_ip")
            try:
                advertised_ip = str(ipaddress.IPv4Address(advertised_ip))
                if (
                    advertised_ip in {"0.0.0.0", "255.255.255.255"}
                    or ipaddress.IPv4Address(advertised_ip).is_multicast
                ):
                    advertised_ip = None
            except (ipaddress.AddressValueError, TypeError):
                advertised_ip = None
            peer_ip = advertised_ip or address[0]
            if message["type"] == "leave":
                leaving_instance_id = message.get("instance_id")
                if not isinstance(leaving_instance_id, str) or not leaving_instance_id:
                    continue
                leaving_peer = registry.get(leaving_instance_id) or {}
                if registry.remove(
                    peer_id,
                    leaving_instance_id,
                    peer_ip,
                    message.get("broadcast_port"),
                ):
                    generation = message.get("observer_generation")
                    if not isinstance(generation, int):
                        generation = int(
                            leaving_peer.get("observer_generation") or 0
                        )
                    observers = message.get("observer_instances")
                    if not isinstance(observers, list) or not all(
                        isinstance(value, str) and value
                        for value in observers
                    ):
                        observers = list(
                            leaving_peer.get("observer_instances") or ()
                        )
                    event_bus.publish({
                        "type": "node_offline",
                        "node_id": peer_id,
                        "instance_id": leaving_instance_id,
                        "generation": generation,
                        "observers": sorted(set(observers)),
                        "evidence": [leaving_instance_id],
                        "reason": "graceful_leave",
                        "node": {
                            **leaving_peer,
                            "node_id": peer_id,
                            "instance_id": leaving_instance_id,
                            "status": "offline",
                        },
                    })
                    logging.info(
                        "[离线] 节点主动离开: %s (instance_id=%s)",
                        peer_id,
                        leaving_instance_id,
                    )
                continue

            announced_at = message.get("timestamp")
            current = registry.get(peer_instance_id or peer_id)
            if (
                isinstance(announced_at, (int, float))
                and current is not None
                and current.get("instance_id") == peer_instance_id
                and current.get("announced_at", 0) > announced_at
            ):
                # 同一父层的 Generation 状态更新可能连续触发多次 UDP
                # 广播；旧报文晚到时不能把成员状态覆盖回去。
                continue

            peer = {
                "ip": peer_ip,
                "port": message.get("service_port"),
                "broadcast_port": message.get("broadcast_port"),
                "operator_name": message.get("operator_name"),
                "instance_id": peer_instance_id,
                "started_at": message.get("started_at"),
                "last_seen": time.time(),
            }
            if isinstance(announced_at, (int, float)):
                peer["announced_at"] = announced_at
            if "last_active_at" in message:
                peer["last_active_at"] = message["last_active_at"]
            if "channels" in message:
                peer["channels"] = message["channels"]
            for key in (
                "dependent", "missing_dependencies", "dependency_ready",
                "c2c_capabilities", "business_alive", "business_online",
                "business_status", "tcp_neighbors", "bridge_neighbors",
                "bridge_observed_at", "directory_revision",
                "remote_directory_revision",
                "observer_exempt",
            ):
                if key in message:
                    peer[key] = message[key]
            if "operator_info" in message:
                peer["operator_info"] = message["operator_info"]

            previous = registry.update_direct(peer_id, peer)
            directory_changed = (
                previous is None
                or previous.get("instance_id") != peer_instance_id
                or previous.get("directory_revision")
                != peer.get("directory_revision")
                or previous.get("remote_directory_revision")
                != peer.get("remote_directory_revision")
                or (
                    peer_has_capability(peer, "bridge")
                    and registry.remote_catalog_needs_refresh(peer_id)
                )
            )
            if previous is None:
                logging.info("[发现] %s @ %s:%s", peer_id, peer_ip, peer["port"])
            elif previous.get("instance_id") != peer_instance_id:
                logging.info(
                    "[刷新] %s 新实例 %s @ %s:%s",
                    peer_id, peer_instance_id, peer_ip, peer["port"],
                )
            elif not previous.get("reverse") and (
                previous["ip"], previous["port"], previous["broadcast_port"]
            ) != (peer_ip, peer["port"], peer["broadcast_port"]):
                logging.info(
                    "[刷新] 直连地址变更: node_id=%s instance_id=%s "
                    "old=%s:%s new=%s:%s udp=%s->%s",
                    peer_id, peer_instance_id, previous["ip"], previous["port"],
                    peer_ip, peer["port"], previous["broadcast_port"], peer["broadcast_port"],
                )
            # UDP 回包本身不可靠，不能只在首次看见节点时应答一次。主动
            # announce 每次都请求应答；应答包显式关闭 reply_requested，避免
            # 两端把单播应答继续互相应答形成回声环。
            if message.get("reply_requested", True):
                broadcast_port = peer.get("broadcast_port")
                if isinstance(broadcast_port, int) and 0 < broadcast_port <= 65535:
                    _refresh_advertise_ip(state, network)
                    _send_datagram(
                        receive_socket,
                        [(peer_ip, broadcast_port)],
                        _announce_message(
                            state,
                            executor.operator_name if executor else None,
                            executor,
                            registry,
                            reply_requested=False,
                        ),
                    )
            if directory_changed and peer.get("port"):
                threading.Thread(
                    target=_sync_direct_peer_directory,
                    args=(peer_id, registry, state, executor),
                    daemon=True,
                    name=f"c2c-directory-{peer_id}",
                ).start()
        except socket.timeout:
            continue
        except OSError:
            if stop_event.is_set():
                break
            raise
        except json.JSONDecodeError:
            continue
        except Exception as error:
            logging.info(
                "[监听] 广播处理失败: remote=%s message_type=%s "
                "peer_node_id=%s peer_instance_id=%s error=%s",
                address,
                (message or {}).get("type"),
                (message or {}).get("node_id"),
                (message or {}).get("instance_id"),
                error,
            )
            time.sleep(0.1)


def expire_peers(registry: PeerRegistry, stop_event: threading.Event) -> None:
    while not stop_event.wait(5):
        expired = registry.expire()
        if expired:
            logging.info("[目录] TTL过期: %s", ", ".join(expired))


def announce_leave(
    node_id: str,
    send_socket: socket.socket,
    registry: PeerRegistry,
    state: RuntimeState,
) -> None:
    current_node_id, instance_id = state.identity()
    message = json.dumps(
        {
            "type": "leave",
            "node_id": current_node_id or node_id,
            "instance_id": instance_id,
            "broadcast_port": state.broadcast_port,
            "advertise_ip": state.advertise_ip,
            "observer_generation": registry.observer_generation,
            "observer_instances": list(registry.observer_instances),
        }
    ).encode("utf-8")
    for target in registry.leave_targets():
        try:
            send_socket.sendto(message, target)
        except OSError:
            pass

