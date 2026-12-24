import errno
from collections import Counter
import logging
import os
import resource
import socket
import threading
import time
import uuid
from typing import Optional


def _fd_diagnostics() -> dict:
    """Best-effort, payload-free snapshot of this process's open descriptors."""
    soft_limit, hard_limit = resource.getrlimit(resource.RLIMIT_NOFILE)
    result = {"pid": os.getpid(), "soft_limit": soft_limit, "hard_limit": hard_limit}
    try:
        fd_directory = "/proc/self/fd" if os.path.isdir("/proc/self/fd") else "/dev/fd"
        descriptors = os.listdir(fd_directory)
        kinds = Counter()
        socket_inodes = set()
        for descriptor in descriptors:
            try:
                target = os.readlink(f"{fd_directory}/{descriptor}")
            except OSError:
                continue
            kind = (
                "socket" if target.startswith("socket:") else
                "pipe" if target.startswith("pipe:") else
                "anon_inode" if target.startswith("anon_inode:") else
                "file"
            )
            kinds[kind] += 1
            if kind == "socket":
                socket_inodes.add(target[8:-1])
        result.update(fd_count=len(descriptors), fd_kinds=dict(kinds))
        tcp_ports = Counter()
        for table in ("/proc/net/tcp", "/proc/net/tcp6"):
            try:
                with open(table, encoding="ascii") as handle:
                    next(handle)
                    for line in handle:
                        fields = line.split()
                        if len(fields) > 9 and fields[9] in socket_inodes:
                            port = int(fields[1].rsplit(":", 1)[1], 16)
                            tcp_ports[f"{port}/{fields[3]}"] += 1
            except OSError:
                continue
        result["tcp_local_port_state"] = dict(tcp_ports.most_common(10))
    except OSError as error:
        result["fd_error"] = str(error)
    return result

from adp_operator.c2c.handlers.data import handle_data
from adp_operator.c2c.handlers.control import handle_kill
from adp_operator.c2c.handlers.discovery import (
    handle_connect,
    handle_discover,
    handle_handshake,
)
from adp_operator.c2c.handlers.operator import (
    OPERATOR_REQUEST_TYPES,
    handle_info,
    handle_operator_request,
)
from adp_operator.c2c.handlers.scan import handle_scan
from adp_operator.c2c.handlers.identity import handle_identify
from adp_operator.c2c.handlers.http import handle_http_stream
from adp_operator.c2c.handlers.frontend import handle_frontend_stream
from adp_operator.c2c.handlers.proxy import handle_proxy_stream
from adp_operator.c2c.handlers.subscription import handle_subscription_stream
from adp_operator.c2c.capabilities import executor_has_capability
from adp_operator.c2c.handlers.file import (
    handle_file_manifest,
    handle_file_stream,
    handle_receive_file,
    handle_sync_files,
)
from adp_operator.c2c.event_bus import EventBus
from adp_operator.c2c.errors import BusinessGenerationUnavailable
from adp_operator.c2c.operator_executor import OperatorExecutor
from adp_operator.c2c.log_stream import (
    attach_socket_log_handler,
    detach_socket_log_handler,
)
from adp_operator.c2c.peer_registry import PeerRegistry
from adp_operator.c2c.protocol import (
    make_run_event,
    read_json_request,
    read_json_response,
    server_handshake,
    send_json,
)
from adp_operator.c2c.probe import propagate_probe, propagate_probe_many
from adp_operator.c2c.routing import (
    RequestTracker,
    discover_route,
    discover_route_group,
    forward_request,
    send_routing_error,
)
from adp_operator.c2c.reverse_connection import handle_reverse_join
from adp_operator.c2c.socket_channel import (
    close_endpoint_channel_session,
    open_tcp_channel,
)
from adp_operator.c2c.state import RuntimeState


OPERATOR_NAME_ROUTED_TYPES = {
    "run",
    "call",
    "file_stream",
    "proxy_stream",
    "receive_file",
    "file_manifest",
    "sync_files",
    "close_session",
    "business_state",
    "business_create",
    "business_start",
    "business_stop",
    "business_terminate",
    "business_watchdog",
    "generation_environment_create",
    "generation_environment_install",
    "generation_environment_check",
    "operator_environment_create",
    "operator_environment_install",
    "operator_environment_check",
    "generation_restart",
}

BUSINESS_ENDPOINT_TYPES = {
    "run", "call", "close_session", "file_stream", "receive_file",
    "file_manifest", "sync_files", "http_stream", "frontend_stream",
    "proxy_stream",
    "channel", "channel_close", "scan", "data", "subscription_stream",
}


def start_tcp_server(
    node_id: str,
    instance_id: str,
    server: socket.socket,
    registry: PeerRegistry,
    state: RuntimeState,
    executor: Optional[OperatorExecutor],
    request_tracker: RequestTracker,
    stop_event: threading.Event,
    client_threads: set[threading.Thread],
    connections: set[socket.socket],
    clients_lock: threading.Lock,
    event_bus: EventBus,
    liveness_monitor,
) -> None:
    server.settimeout(1.0)
    last_fd_sample = 0.0
    last_fd_snapshot = None
    last_fd_warning = 0.0
    while not stop_event.is_set():
        now = time.monotonic()
        if now - last_fd_sample >= 10:
            last_fd_sample = now
            last_fd_snapshot = _fd_diagnostics()
            fd_count = last_fd_snapshot.get("fd_count")
            soft_limit = last_fd_snapshot["soft_limit"]
            if (
                isinstance(fd_count, int)
                and soft_limit > 0
                and fd_count >= soft_limit * 0.7
                and now - last_fd_warning >= 30
            ):
                last_fd_warning = now
                logging.warning(
                    "[服务] FD 接近上限: node_id=%s instance_id=%s "
                    "port=%s active_connections=%s client_threads=%s fd=%s",
                    node_id, instance_id, server.getsockname()[1],
                    len(connections), len(client_threads), last_fd_snapshot,
                )
        try:
            connection, address = server.accept()
        except socket.timeout:
            continue
        except OSError as error:
            if stop_event.is_set():
                break
            if error.errno in {errno.EMFILE, errno.ENFILE, errno.ENOBUFS, errno.ENOMEM}:
                logging.error(
                    "[服务] accept 资源不足，1 秒后重试: "
                    "node_id=%s instance_id=%s port=%s "
                    "active_connections=%s client_threads=%s "
                    "fd_now=%s fd_last=%s error=%s",
                    node_id, instance_id, server.getsockname()[1],
                    len(connections), len(client_threads),
                    _fd_diagnostics(), last_fd_snapshot, error,
                )
                stop_event.wait(1)
                continue
            raise
        if stop_event.is_set():
            connection.close()
            break
        def serve_client(connection=connection, address=address) -> None:
            try:
                handle_tcp_client(
                    connection, address, node_id, registry, state, executor,
                    request_tracker, stop_event, event_bus, instance_id,
                    connections, liveness_monitor,
                )
            finally:
                with clients_lock:
                    connections.discard(connection)
                    client_threads.discard(threading.current_thread())

        worker = threading.Thread(target=serve_client, daemon=True)
        with clients_lock:
            connections.add(connection)
            client_threads.add(worker)
        try:
            worker.start()
        except Exception:
            connection.close()
            with clients_lock:
                connections.discard(connection)
                client_threads.discard(worker)
            logging.exception("[服务] 无法启动连接处理线程")
            stop_event.wait(1)


def handle_tcp_client(
    connection: socket.socket,
    address: tuple[str, int],
    node_id: str,
    registry: PeerRegistry,
    state: RuntimeState,
    executor: Optional[OperatorExecutor],
    request_tracker: RequestTracker,
    stop_event: threading.Event,
    event_bus: EventBus,
    instance_id: str,
    connections: set[socket.socket],
    liveness_monitor=None,
) -> None:
    session = False
    observed_instance_id = None
    business_attachment = False
    message = None
    peer = None
    try:
        peer = server_handshake(
            connection,
            state,
        )
        while True:
            message = read_json_request(connection, timeout=None if session else 10)
            if message.get("type") == "join" and (
                message.get("instance_id") != peer["instance_id"]
            ):
                raise ValueError("join 节点信息与二进制握手包不一致")
            if message.get("type") == "observe":
                if liveness_monitor is None:
                    raise RuntimeError("节点未启用存活观察")
                if message.get("instance_id") != peer["instance_id"]:
                    raise ValueError("observe 节点信息与二进制握手包不一致")
                observer_node_id = message.get("node_id")
                if not isinstance(observer_node_id, str) or not observer_node_id:
                    raise ValueError("observe 缺少 node_id")
                if observer_node_id == state.identity()[0]:
                    send_json(connection, {
                        "type": "observe_ack",
                        "status": "rejected",
                        "reason": "same_node_id",
                    })
                    return
                if message.get("session") is not True:
                    raise ValueError("observe 必须使用长连接")
                observed_instance_id = peer["instance_id"]
                snapshot = liveness_monitor.register_observer(
                    observed_instance_id, observer_node_id, connection
                )
                if snapshot is None:
                    observed_instance_id = None
                    send_json(connection, {
                        "type": "observe_ack",
                        "status": "rejected",
                        "reason": "observer_limit_reached",
                    })
                    return
                send_json(connection, {
                    "type": "observe_ack",
                    "status": "ok",
                    **snapshot,
                })
                session = True
                if liveness_monitor.resolve_duplicate_observer(observed_instance_id):
                    return
                continue
            if message.get("type") == "observe_end":
                if (
                    liveness_monitor is None
                    or observed_instance_id != peer["instance_id"]
                    or message.get("reason") != "planned_trim"
                ):
                    raise ValueError("observe_end 缺少有效观察会话")
                if not liveness_monitor.close_observer_if_obsolete(
                    observed_instance_id, connection
                ):
                    send_json(connection, {
                        "type": "observe_end_ack", "status": "rejected",
                    })
                    continue
                observed_instance_id = None
                send_json(connection, {
                    "type": "observe_end_ack", "status": "ok",
                })
                return
            if message.get("type") == "generation_attach":
                if state.parent_instance_id is None:
                    raise ValueError("只有业务 Generation 接受父层挂载")
                if peer["instance_id"] != state.parent_instance_id:
                    raise ValueError("Generation 挂载来源不是所属父层")
                if message.get("session") is not True:
                    raise ValueError("Generation 挂载必须使用长连接")
                state.attach_business_connection(connection)
                business_attachment = True
                state.send_business_message(connection, {
                    "type": "generation_attach_ack",
                    "status": "ok",
                    "instance_id": state.identity()[1],
                })
                session = True
                continue
            if message.get("type") == "generation_parent_sync":
                if state.parent_instance_id is None:
                    raise ValueError("只有业务 Generation 接受父层目录同步")
                if peer["instance_id"] != state.parent_instance_id:
                    raise ValueError("Generation 目录同步来源不是所属父层")
                discovered = message.get("peers")
                if not isinstance(discovered, dict):
                    raise ValueError("父层节点目录无效")
                parent = next((
                    item for item in discovered.values()
                    if isinstance(item, dict)
                    and item.get("instance_id") == state.parent_instance_id
                ), None)
                if parent is None:
                    raise ValueError("父层节点目录缺少直属父层")
                parent_node_id = parent.get("node_id") or state.parent_node_id
                state.attach_parent(parent_node_id, state.parent_instance_id)
                registry.update_direct(state.parent_instance_id, {
                    **parent,
                    "node_id": parent_node_id,
                    "ip": "127.0.0.1",
                    "broadcast_port": None,
                    "last_seen": time.time(),
                })
                registry.merge_discovered(
                    state.identity()[1],
                    state.parent_instance_id,
                    {
                        key: item for key, item in discovered.items()
                        if not isinstance(item, dict)
                        or item.get("instance_id") != state.parent_instance_id
                    },
                )
                state.send_business_message(connection, {
                    "type": "generation_parent_sync_ack",
                    "status": "ok",
                    "instance_id": state.identity()[1],
                    "runtime_info": (
                        executor.get_runtime_info()
                        if executor is not None else {}
                    ),
                })
                session = True
                continue
            if message.get("type") == "generation_parent_response":
                if state.parent_instance_id is None:
                    raise ValueError("只有业务 Generation 接受父层控制响应")
                if peer["instance_id"] != state.parent_instance_id:
                    raise ValueError("Generation 控制响应来源不是所属父层")
                state.resolve_parent_request(message)
                session = True
                continue
            if message.get("type") == "generation_shutdown":
                if state.parent_instance_id is None:
                    raise ValueError("只有业务 Generation 接受下线指令")
                if peer["instance_id"] != state.parent_instance_id:
                    raise ValueError("Generation 下线指令来源不是所属父层")
                state.request_business_shutdown()
                state.send_business_message(connection, {
                    "type": "generation_shutdown_ack",
                    "status": "ok",
                    "instance_id": state.identity()[1],
                })
                stop_event.set()
                return
            session = message.get("session", False)
            _handle_tcp_message(
                connection, address, node_id, registry, state, executor,
                request_tracker, stop_event, event_bus, instance_id,
                connections, message,
                peer,
            )
            if not session:
                return
    except BusinessGenerationUnavailable as error:
        logging.info(
            "[Generation路由] 请求未转发: node_id=%s status=%s",
            error.node_id,
            error.status,
        )
        if isinstance(message, dict):
            try:
                send_routing_error(
                    connection,
                    message,
                    node_id,
                    f"业务 Generation 暂不可用: status={error.status}",
                )
            except OSError:
                pass
    except ConnectionError:
        pass
    except socket.timeout:
        logging.debug("[连接] 等待请求超时，关闭连接: peer=%s", address)
    except OSError as error:
        if error.errno != errno.EBADF:
            logging.info(
                "[服务] 连接处理失败: remote=%s:%s peer_node_id=%s "
                "peer_instance_id=%s message_type=%s request_id=%s error=%s",
                address[0],
                address[1],
                (peer or {}).get("node_id"),
                (peer or {}).get("instance_id"),
                (message or {}).get("type"),
                (message or {}).get("request_id"),
                error,
            )
    except Exception as error:
        logging.exception(
            "[服务] 请求处理失败: remote=%s:%s peer_node_id=%s "
            "peer_instance_id=%s message_type=%s request_id=%s error=%s fd=%s",
            address[0],
            address[1],
            (peer or {}).get("node_id"),
            (peer or {}).get("instance_id"),
            (message or {}).get("type"),
            (message or {}).get("request_id"),
            error,
            _fd_diagnostics() if "filedescriptor out of range" in str(error) else None,
        )
    finally:
        if business_attachment:
            state.detach_business_connection(connection)
            if not state.business_shutdown_requested and not stop_event.is_set():
                # 控制连接无下线指令直接消失，说明父层已失联；立即结束进程。
                os._exit(1)
        if observed_instance_id is not None and liveness_monitor is not None:
            liveness_monitor.unregister_observer(observed_instance_id, connection)
        connection.close()


def _handle_tcp_message(
    connection, address, node_id, registry, state, executor,
    request_tracker, stop_event, event_bus, instance_id, connections, message,
    peer_handshake,
):
    node_id, instance_id = state.identity()
    message_type = message.get("type")
    # probe.route 仅记录已经过路径，不是业务指令的目标路由。
    route_supplied = message_type != "probe" and "route" in message
    route = message.get("route") if message_type != "probe" else None
    resolve_executor = getattr(executor, "resolve_executor", None)
    parent_terminal_route = (
        isinstance(route, list)
        and route in ([node_id], [instance_id])
    )
    # 两跳可能是父层 -> Generation，也可能是父层 -> 另一个父层。
    last_hop = (
        isinstance(route, list)
        and len(route) == 2
        and route[0] in (node_id, instance_id)
    )
    is_channel = message_type in {"channel", "channel_close"}
    if is_channel and callable(resolve_executor):
        # resolve_executor(None) 会选中默认 Generation，可能把外部请求
        # 送回发起连接的业务进程。只有目标在本机时才交给业务进程。
        target_executor = None
        if last_hop or parent_terminal_route or not route_supplied:
            target = route[-1] if route_supplied else message.get("identifier")
            if target in (None, node_id, instance_id):
                target = message.get("operator_name")
            if target:
                target_executor = resolve_executor(target)
                if target_executor is not None and target != target_executor.operator_name:
                    message["_generation_instance_id"] = target
            elif not last_hop:
                target_executor = executor.resolve_channel(message.get("channel"))
                if target_executor is None:
                    send_routing_error(
                        connection, message, node_id,
                        f"无法唯一确定通道提供者: {message.get('channel')}",
                    )
                    return
    else:
        target_executor = (
            resolve_executor(message.get("operator_name"))
            if callable(resolve_executor)
            else executor
        )
        if last_hop and callable(resolve_executor):
            generation_executor = resolve_executor(route[1])
            if generation_executor is not None:
                target_executor = generation_executor
                message["_generation_instance_id"] = route[1]

    def executor_online(candidate) -> bool:
        return not getattr(candidate, "remote_endpoint", False) or bool(
            getattr(candidate, "business_online", False)
        )

    if (
        getattr(target_executor, "remote_endpoint", False)
        and message_type in BUSINESS_ENDPOINT_TYPES
        and (not route_supplied or parent_terminal_route or last_hop)
    ):
        if not executor_online(target_executor):
            runtime_info = target_executor.get_runtime_info()
            business_status = runtime_info.get(
                "business_status", "offline"
            )
            logging.info(
                "[Generation路由] 请求未转发: node_id=%s status=%s "
                "type=%s",
                getattr(target_executor, "node_id", node_id),
                business_status,
                message_type,
            )
            send_routing_error(
                connection,
                message,
                node_id,
                f"业务 Generation 暂不可用: status={business_status}",
            )
            return
        if route_supplied and not parent_terminal_route:
            generation_instance_id = route[-1]
            if route not in (
                [node_id, generation_instance_id],
                [instance_id, generation_instance_id],
            ):
                mismatch_count = registry.note_generation_route_mismatch(
                    route[-1]
                )
                if mismatch_count in {1, 3}:
                    logging.warning(
                        "[路由] Generation 路径不属于当前父层%s: node_id=%s "
                        "instance_id=%s route=%s operator=%s target_instance_id=%s",
                        "，连续 3 次已清除旧末跳"
                        if mismatch_count == 3 else "",
                        node_id,
                        instance_id,
                        route,
                        getattr(target_executor, "operator_name", None),
                        generation_instance_id,
                    )
                send_routing_error(
                    connection,
                    message,
                    node_id,
                    "明确目标路由没有到达对应业务 Generation",
                    invalid_route=route if mismatch_count >= 3 else None,
                )
                return
        # 最后一跳是底层内部的 Generation 槽位。底层在此消费它；
        # 业务进程只接收标准业务消息，不需要认识宿主的内部实例 ID。
        business_message = dict(message)
        business_message.pop("route", None)
        if is_channel or message_type == "subscription_stream":
            # identifier 指向已经消费本次路由的物理父层。继续传给
            # Generation 会让它把长连接重新路由回父层，形成循环。
            business_message.pop("identifier", None)
        target_executor.forward(connection, business_message)
        return
    if message_type == "bridge_sync":
        if message.get("instance_id") != peer_handshake["instance_id"]:
            raise ValueError("bridge_sync 节点信息与二进制握手包不一致")
        peer_id = message.get("node_id")
        if not isinstance(peer_id, str) or not peer_id:
            raise ValueError("bridge_sync 缺少 node_id")
        registry.update_bridge_catalog(peer_id, message.get("services"))
        send_json(connection, {
            "type": "bridge_sync_ack",
            "status": "ok",
            "services": registry.bridge_export_catalog(),
        })
        return
    if message_type == "virtual_node_update":
        owner_instance_id = peer_handshake["instance_id"]
        owner_executor = (
            resolve_executor(owner_instance_id)
            if callable(resolve_executor)
            else None
        )
        if owner_executor is None or not getattr(
            owner_executor, "remote_endpoint", False
        ):
            raise ValueError("只有本父层的业务 Generation 可以更新虚拟节点")
        virtual_node = message.get("node")
        if virtual_node is not None:
            if not isinstance(virtual_node, dict):
                raise ValueError("虚拟节点格式无效")
            if any(
                not isinstance(virtual_node.get(field), str)
                or not virtual_node[field]
                for field in ("node_id", "instance_id")
            ):
                raise ValueError("虚拟节点缺少 node_id 或 instance_id")
            registry.register_virtual_node(
                owner_instance_id,
                virtual_node,
            )
        else:
            virtual_instance_id = message.get("instance_id")
            if not isinstance(virtual_instance_id, str) or not virtual_instance_id:
                raise ValueError("删除虚拟节点必须提供 instance_id")
            previous_virtual_node = registry.get(virtual_instance_id)
            registry.unregister_virtual_node(
                owner_instance_id,
                virtual_instance_id,
            )
        state.identity_changed.set()
        send_json(connection, {
            "type": "virtual_node_update_ack",
            "status": "ok",
        })
        return
    if message_type == "bridge_lane_attach":
        if message.get("instance_id") != peer_handshake["instance_id"]:
            raise ValueError("Bridge 数据通道实例与握手身份不一致")
        transport_id = message.get("transport_id")
        lane_id = message.get("lane_id")
        if not isinstance(transport_id, str) or not transport_id:
            raise ValueError("Bridge 数据通道缺少 transport_id")
        if not isinstance(lane_id, str) or not lane_id:
            raise ValueError("Bridge 数据通道缺少 lane_id")
        registry.accept_reverse_lane(
            peer_handshake["instance_id"],
            transport_id,
            lane_id,
            connection,
        )
        return
    if message_type == "reverse_stream_attach":
        raise ValueError("独立反向数据连接协议已停用")
    identifier = (
        route[-1]
        if isinstance(route, list) and route
        else message.get("identifier") or (
            message.get("operator_name")
            if message_type in OPERATOR_NAME_ROUTED_TYPES
            else None
        )
    )
    if identifier is not None:
        if not isinstance(identifier, str) or not identifier:
            raise ValueError("identifier 必须是非空字符串")
        virtual_node = registry.get(identifier)
        virtual_owner = (
            virtual_node.get("via")
            if virtual_node is not None
            and virtual_node.get("scope") == "virtual_node"
            else None
        )
        virtual_executor = (
            resolve_executor(virtual_owner)
            if virtual_owner is not None and callable(resolve_executor)
            else None
        )
        generation_instance_id = (
            getattr(target_executor, "instance_id", None)
            if target_executor is not executor else None
        )
        internal_next = (
            generation_instance_id is not None
            and route == [instance_id, generation_instance_id]
        )
        local_operator = (
            callable(resolve_executor)
            and resolve_executor(identifier) is not None
        )
        consume_here = (
            identifier in (node_id, instance_id)
            or internal_next
            or local_operator
        )
        if virtual_executor is not None and executor_online(virtual_executor):
            business_message = dict(message)
            if message_type == "route_probe":
                route_prefix = message.get("route_prefix")
                business_message["route_prefix"] = [
                    *(
                        route_prefix
                        if isinstance(route_prefix, list)
                        and all(
                            isinstance(item, str) and item
                            for item in route_prefix
                        )
                        else []
                    ),
                    instance_id,
                ]
            elif (
                isinstance(route, list)
                and route
                and route[0] in (node_id, instance_id)
            ):
                business_message["route"] = route[1:]
            else:
                business_message.pop("route", None)
            virtual_executor.forward(connection, business_message)
            return
        if message_type == "route_probe":
            matched_executor = (
                resolve_executor(identifier)
                if callable(resolve_executor)
                else executor
            )
            matched_generation_instance_id = (
                getattr(matched_executor, "instance_id", None)
                if matched_executor is not executor else None
            )
            probe_here = (
                identifier in (node_id, instance_id)
                or executor_online(matched_executor)
            ) and (consume_here or (
                executor is not None
                and (
                    identifier == executor.operator_name
                    or (
                        callable(resolve_executor)
                        and resolve_executor(identifier) is not None
                    )
                )
            ))
            discovered = (
                [instance_id, matched_generation_instance_id]
                if probe_here and matched_generation_instance_id
                else [instance_id]
                if probe_here
                else discover_route(
                    node_id,
                    instance_id,
                    identifier,
                    registry,
                    request_tracker,
                    probe_id=message.get("probe_id"),
                    sender_node_id=message.get("sender_node_id"),
                    force_probe=message.get("force_probe") is True,
                    cancel_connection=connection,
                )
            )
            send_json(
                connection,
                {
                    "type": "route_probe_ack",
                    "status": "ok" if discovered is not None else "not_found",
                    "identifier": identifier,
                    "route": (
                        [
                            *message.get("route_prefix", []),
                            *discovered,
                        ]
                        if discovered is not None
                        and isinstance(message.get("route_prefix", []), list)
                        else discovered
                    ),
                },
            )
            return
        if message_type == "route_probe_group":
            matched_executor = (
                resolve_executor(identifier)
                if callable(resolve_executor)
                else executor
            ) or executor
            probe_here = (
                identifier in (node_id, instance_id)
                or executor_online(matched_executor)
            ) and (consume_here or (
                executor is not None
                and (
                    identifier == executor.operator_name
                    or (
                        callable(resolve_executor)
                        and resolve_executor(identifier) is not None
                    )
                )
            ))
            local_match = None
            if probe_here:
                candidates = getattr(
                    matched_executor, "route_candidates", None
                )
                local_match = (
                    candidates()
                    if callable(candidates)
                    else {
                        "node_id": node_id,
                        "operator_name": (
                            matched_executor.operator_name
                            if matched_executor is not None else None
                        ),
                        "weight": (
                            getattr(
                                matched_executor.operator_class,
                                "weight",
                                "medium",
                            )
                            if matched_executor is not None else "medium"
                        ),
                        "instance_id": getattr(
                            matched_executor, "instance_id", instance_id
                        ),
                        "connection_count": 0,
                    }
                )
            discovered = discover_route_group(
                node_id,
                instance_id,
                identifier,
                registry,
                request_tracker,
                local_match=local_match,
                probe_id=message.get("probe_id"),
                sender_instance_id=message.get("sender_instance_id"),
                expires_at=message.get("expires_at"),
            )
            send_json(connection, {
                "type": "route_probe_group_ack",
                "status": "ok" if discovered else "not_found",
                "identifier": identifier,
                "routes": discovered,
            })
            return
        if consume_here and route_supplied:
            operator_name = message.get("operator_name")
            if operator_name is not None:
                local_identifiers = {node_id, instance_id}
                if executor is not None:
                    local_identifiers.add(executor.operator_name)
                if target_executor is not None:
                    local_identifiers.add(target_executor.operator_name)
                    target_instance_id = getattr(
                        target_executor, "instance_id", None
                    )
                    if target_instance_id:
                        local_identifiers.add(target_instance_id)
                if operator_name not in local_identifiers:
                    send_routing_error(
                        connection,
                        message,
                        node_id,
                        f"目标节点与算子 {operator_name} 不匹配",
                    )
                    return
        if not consume_here:
            if (
                isinstance(route, list)
                and len(route) >= 2
                and route[0] not in (node_id, instance_id)
            ):
                if route_supplied:
                    send_routing_error(
                        connection, message, node_id, "明确目标路由与当前节点不匹配"
                    )
                    return
                logging.debug(
                    "[路由] 路径当前节点不匹配 %s != %s，重新探测 %s",
                    route[0], node_id, identifier,
                )
                route = None
            elif isinstance(route, list) and len(route) >= 2:
                next_hop = registry.get(route[1])
                if next_hop is None or next_hop.get("via") is not None:
                    if route_supplied:
                        route = discover_route(
                            node_id,
                            instance_id,
                            route[-1],
                            registry,
                            request_tracker,
                            force_probe=True,
                        )
                        if route is None:
                            send_routing_error(
                                connection,
                                message,
                                node_id,
                                f"明确目标实例 {identifier} 已无法到达",
                            )
                            return
                        logging.debug(
                            "[路由] 旧路径下一跳失效，已重新探测实例 %s: %s",
                            identifier,
                            " -> ".join(route),
                        )
                    else:
                        logging.debug(
                            "[路由] 续接 %s，重新探测 %s",
                            route[1],
                            identifier,
                        )
                        route = None
            if route is None:
                if route_supplied:
                    send_routing_error(
                        connection, message, node_id, "明确目标路由无效"
                    )
                    return
                route = discover_route(
                    node_id,
                    instance_id,
                    identifier,
                    registry,
                    request_tracker,
                    sender_node_id=message.get("sender_node_id"),
                    force_probe=(
                        message_type == "file_stream"
                        and message.get("direction") == "pull"
                        and message.get("force_probe") is True
                    ),
                )
                if route is None:
                    send_routing_error(
                        connection,
                        message,
                        node_id,
                        f"探测不到节点 {identifier}",
                    )
                    return
                logging.debug(
                    "[路由] %s: %s",
                    identifier,
                    " -> ".join(route),
                )
            identifier = route[-1]
            request_id = message.get("request_id") or str(uuid.uuid4())
            message["request_id"] = request_id
            if request_tracker.seen_or_add(request_id):
                send_routing_error(connection, message, node_id, "检测到循环请求")
                return
            forward_request(connection, message, node_id, registry, route=route)
            return
    elif message_type in {"route_probe", "route_probe_group"}:
        raise ValueError(f"{message_type} 指令必须提供 identifier")
    # Frozen nodes keep discovery and lifecycle control alive for recovery.
    missing_dependencies = (
        target_executor.missing_dependencies()
        if target_executor is not None else []
    )
    if missing_dependencies and message_type == "sync_files":
        send_json(connection, {
            "type": "sync_files_ack",
            "status": "error",
            "node_id": node_id,
            "error": "节点依赖不满足: " + ", ".join(missing_dependencies),
        })
        return
    if missing_dependencies and message_type not in {
        "identify", "info", "discover", "join", "handshake",
        "shutdown", "kill", "close_session", "event",
        "frontend_stream", "http_stream", "proxy_stream", "subscription_stream",
        "operator_member_create", "operator_member_terminate",
    }:
        return
    if message_type == "probe":
        probe_handler = None
        if executor is not None:
            def probe_handler(payload):
                capability = payload.get("capability")
                if (
                    isinstance(capability, str)
                    and capability
                    and executor_has_capability(executor, capability)
                ):
                    capability_executor = getattr(
                        executor, "find_capability", lambda value: executor
                    )(capability)
                    return {
                        "capability": capability,
                        "operator_name": getattr(
                            capability_executor, "operator_name", None
                        ),
                        "instance_id": getattr(
                            capability_executor, "instance_id", instance_id
                        ),
                    }
                if payload.get("capability") == "http_route":
                    method = payload.get("method")
                    path = payload.get("path")
                    if isinstance(method, str) and isinstance(path, str):
                        candidates = getattr(
                            executor, "executors_by_name", {None: executor}
                        ).values()
                        for candidate in candidates:
                            if not executor_online(candidate):
                                continue
                            operator_info = candidate.get_extra_info()
                            for http_route in operator_info.get("http_routes") or ():
                                if (
                                    isinstance(http_route, dict)
                                    and http_route.get("method") == method
                                    and http_route.get("path") == path
                                ):
                                    return {
                                        "http_route": dict(http_route),
                                        "operator_name": candidate.operator_name,
                                        "instance_id": getattr(
                                            candidate, "instance_id", None
                                        ),
                                    }
                candidates = getattr(executor, "executors", None)
                candidates = (
                    candidates() if callable(candidates) else (executor,)
                )
                for candidate in candidates:
                    if not executor_online(candidate):
                        continue
                    custom_probe_handler = getattr(
                        candidate, "probe_handler", None
                    )
                    if custom_probe_handler is None:
                        continue
                    result = custom_probe_handler(payload)
                    if not result:
                        continue
                    if isinstance(result, dict):
                        matched = dict(result)
                        matched.setdefault(
                            "operator_name", candidate.operator_name
                        )
                        matched.setdefault(
                            "instance_id",
                            getattr(candidate, "instance_id", instance_id),
                        )
                        return matched
                    return {
                        "operator_name": candidate.operator_name,
                        "instance_id": getattr(
                            candidate, "instance_id", instance_id
                        ),
                    }
                return None

        if message.get("multiple") is True:
            for response in propagate_probe_many(
                message,
                node_id,
                instance_id,
                registry,
                request_tracker,
                probe_handler,
                executor.operator_name if executor else None,
            ):
                send_json(connection, response)
            send_json(connection, {
                "type": "probe_end",
                "probe_id": message.get("probe_id"),
                "status": "completed",
            })
            return
        response = propagate_probe(
            message,
            node_id,
            instance_id,
            registry,
            request_tracker,
            probe_handler,
            executor.operator_name if executor else None,
        )
        send_json(connection, response or {
            "type": "probe_end",
            "probe_id": message.get("probe_id"),
            "status": "not_confirmed",
        })
        return
    if message_type == "file_stream":
        handle_file_stream(connection, message, node_id, target_executor)
        return
    if message_type == "http_stream":
        handle_http_stream(connection, message, node_id, target_executor)
        return
    if message_type == "frontend_stream":
        handle_frontend_stream(connection, message, node_id, target_executor)
        return
    if message_type == "proxy_stream":
        handle_proxy_stream(connection, message, node_id, target_executor)
        return
    if message_type == "subscription_stream":
        handle_subscription_stream(
            connection, message, node_id, target_executor
        )
        return
    if message_type == "channel_close":
        session_id = message.get("channel_session_id")
        if not isinstance(session_id, str) or not session_id:
            raise ValueError("channel_close 必须提供 channel_session_id")
        closed = close_endpoint_channel_session(session_id)
        send_json(connection, {
            "type": "channel_close_ack",
            "status": "ok",
            "channel_session_id": session_id,
            "closed": closed,
        })
        return
    if message_type == "channel":
        channel = message.get("channel")
        channel_session_id = message.get("channel_session_id")
        channel_started = time.monotonic()
        logging.info(
            "[通道] 收到请求: node_id=%s instance_id=%s peer_instance_id=%s "
            "channel=%s session_id=%s remote=%s:%s active_connections=%s",
            node_id,
            instance_id,
            (peer_handshake or {}).get("instance_id"),
            channel,
            channel_session_id,
            address[0],
            address[1],
            len(connections),
        )
        try:
            channels = target_executor.get_runtime_info().get("channels", {}) if target_executor else {}
            config = channels.get(channel, {})
            port = config.get("port") if isinstance(config, dict) else None
            if not isinstance(port, int):
                raise ValueError(f"节点 {node_id} 未提供通道: {channel}")
            # Channel 是原始 TCP 转发连接，不是算子 run。把每次建连都
            # 发布成 run_start/run_end 会污染运行事件并放大跨节点事件流。
            # 当前连接处理线程直接完成握手并 relay，各 channel 之间以及
            # channel 与普通 run/call 之间保持并发。
            open_tcp_channel(connection, message, port)
            logging.info(
                "[通道] 连接结束: node_id=%s instance_id=%s peer_instance_id=%s "
                "channel=%s session_id=%s elapsed=%.3fs active_connections=%s",
                node_id,
                instance_id,
                (peer_handshake or {}).get("instance_id"),
                channel,
                channel_session_id,
                time.monotonic() - channel_started,
                len(connections),
            )
        except Exception as error:
            logging.warning(
                "[通道] 建立或转发失败: node_id=%s instance_id=%s "
                "peer_instance_id=%s channel=%s session_id=%s error=%s "
                "active_connections=%s",
                node_id,
                instance_id,
                (peer_handshake or {}).get("instance_id"),
                channel,
                channel_session_id,
                error,
                len(connections),
            )
            try:
                send_json(connection, {
                    "type": "channel_ack",
                    "channel": channel,
                    "status": "error",
                    "error": str(error),
                })
            except OSError:
                pass
        return
    if message_type == "kill":
        handle_kill(
            message,
            node_id,
            executor,
            registry,
            lambda response: send_json(connection, response),
        )
    elif message_type in OPERATOR_REQUEST_TYPES:
        request_node_id = getattr(target_executor, "node_id", node_id)
        handle_operator_request(
            message,
            request_node_id,
            target_executor,
            event_bus.publish,
            lambda response: send_json(connection, response),
            connection,
        )
    elif message_type in {"event", "event_bridge"}:
        if message_type == "event_bridge":
            if (
                state.parent_instance_id is not None
                or message.get("identifier") != instance_id
            ):
                send_routing_error(
                    connection, message, node_id,
                    "EventBus 封装未到达目标父层",
                )
                return
            envelope = message.get("envelope")
            if not isinstance(envelope, dict) or envelope.get("type") != "event":
                raise ValueError("EventBus 封装缺少有效事件")
            if message.get("event_id") != envelope.get("event_id"):
                raise ValueError("EventBus 封装 event_id 不一致")
        else:
            envelope = message
        status = event_bus.receive(envelope)
        send_json(
            connection,
            {
                "type": "event_ack",
                "event_id": envelope.get("event_id"),
                "status": status,
            },
        )
    elif message_type == "identify":
        handle_identify(connection, node_id, target_executor, instance_id)
    elif message_type == "info":
        expected_generation = message.get("generation_instance_id")
        generation_instance_ids = set(getattr(
            target_executor, "generation_instance_ids", (),
        ))
        if (
            expected_generation is not None
            and expected_generation not in generation_instance_ids
            and getattr(target_executor, "instance_id", None) != expected_generation
        ):
            raise ValueError("父层未登记查询目标 Generation")
        info_executor = target_executor
        if (
            message.get("operator_name") is None
            and expected_generation is None
            and message.get("_generation_instance_id") is None
        ):
            info_executor = executor
        handle_info(connection, node_id, info_executor)
    elif message_type in {
        "business_state",
        "business_create",
        "business_start",
        "business_stop",
        "business_terminate",
        "business_watchdog",
        "generation_environment_create",
        "generation_environment_install",
        "generation_environment_check",
        "operator_environment_create",
        "operator_environment_install",
        "operator_environment_check",
        "generation_restart",
    }:
        business_executor = target_executor
        if business_executor is None and message_type == "business_state":
            send_json(connection, {
                "type": "business_state_ack",
                "status": "not_found",
                "node_id": node_id,
                "business": None,
            })
            return
        if (
            business_executor is None
            or getattr(business_executor, "business_supervisor", None) is None
        ):
            raise ValueError("当前节点未启用独立业务层")
        expected_generation = message.get("generation_instance_id")
        if message_type in {
            "generation_environment_create",
            "generation_environment_install",
            "generation_environment_check",
            "generation_restart",
        }:
            if not isinstance(expected_generation, str) or not expected_generation:
                raise ValueError("环境操作必须提供 Generation instance_id")
        elif message_type == "business_start":
            if expected_generation is not None and (
                not isinstance(expected_generation, str)
                or not expected_generation
            ):
                raise ValueError("Generation instance_id 无效")
        elif message_type == "business_stop":
            if not isinstance(expected_generation, str) or not expected_generation:
                raise ValueError("停止 Generation 必须提供 instance_id")
        elif message_type == "business_terminate":
            if not isinstance(expected_generation, str) or not expected_generation:
                raise ValueError("终止 Generation 必须提供 instance_id")

        request_id = message.get("request_id")
        send_json(connection, {
            "type": f"{message_type}_accepted",
            "status": "accepted",
            "request_id": request_id,
            "node_id": node_id,
            "operator_name": message.get("operator_name"),
            "generation_instance_id": expected_generation,
        })
        log_handler, loggers = attach_socket_log_handler(
            lambda event: send_json(connection, {
                **event,
                "request_id": request_id,
            })
        )
        try:
            if message_type == "operator_environment_create":
                result = business_executor.create_operator_environment()
            elif message_type == "operator_environment_install":
                result = business_executor.install_operator_package(
                    message.get("package"), message.get("version"),
                )
            elif message_type == "operator_environment_check":
                result = business_executor.check_operator_package(
                    message.get("package"), message.get("version"),
                )
            elif message_type == "generation_environment_create":
                result = business_executor.create_generation_environment(
                    expected_generation
                )
            elif message_type == "generation_environment_install":
                result = business_executor.install_generation_package(
                    expected_generation,
                    message.get("package"),
                    message.get("version"),
                )
            elif message_type == "generation_environment_check":
                result = business_executor.check_generation_package(
                    expected_generation,
                    message.get("package"),
                    message.get("version"),
                )
            elif message_type == "generation_restart":
                result = business_executor.restart_generation(
                    expected_generation
                )
            elif message_type == "business_state":
                result = business_executor.business_state()
            elif message_type == "business_create":
                result = business_executor.create_business()
            elif message_type == "business_start":
                result = business_executor.start_business(expected_generation)
            elif message_type == "business_stop":
                result = business_executor.stop_business(expected_generation)
            elif message_type == "business_terminate":
                result = business_executor.terminate_business(
                    expected_generation
                )
            elif message_type == "business_watchdog":
                result = business_executor.set_watchdog(message.get("enabled"))
        except Exception as error:
            send_json(connection, {
                "type": f"{message_type}_ack",
                "status": "error",
                "request_id": request_id,
                "node_id": node_id,
                "error": str(error),
            })
            return
        finally:
            detach_socket_log_handler(log_handler, loggers)
        response = {
            "type": f"{message_type}_ack",
            "status": "ok",
            "request_id": request_id,
            "node_id": node_id,
            "business": result,
        }
        if message_type.startswith("generation_"):
            response["result"] = result
        send_json(connection, response)
    elif message_type in {"operator_member_create", "operator_member_terminate"}:
        if message_type == "operator_member_create":
            create_member = getattr(executor, "create_member", None)
            if not callable(create_member):
                raise RuntimeError("当前节点不支持动态 member")
            result = create_member(
                message.get("operator_config"),
                message.get("weight"),
            )
        else:
            terminate_member = getattr(executor, "terminate_member", None)
            if not callable(terminate_member):
                raise RuntimeError("当前节点不支持动态 member")
            result = terminate_member(message.get("operator_name"))
        send_json(connection, {
            "type": f"{message_type}_ack",
            "status": "ok",
            "node_id": node_id,
            "result": result,
        })
    elif message_type == "shutdown":
        current_last_active_at = (
            executor.get_runtime_info().get("last_active_at")
            if executor is not None
            else None
        )
        expected_last_active_at = message.get("expected_last_active_at")
        if (
            "expected_last_active_at" in message
            and expected_last_active_at != current_last_active_at
        ):
            send_json(
                connection,
                {
                    "type": "shutdown_ack",
                    "node_id": node_id,
                    "status": "stale",
                    "last_active_at": current_last_active_at,
                },
            )
            return
        send_json(
            connection,
            {"type": "shutdown_ack", "node_id": node_id, "status": "ok"},
        )
        try:
            sender = connection.getpeername()
        except (AttributeError, OSError):
            sender = "unknown"
        logging.info(
            "[关闭] 收到 shutdown 指令: source=%s expected_last_active_at=%s",
            sender, message.get("expected_last_active_at", "未提供"),
        )
        stop_event.set()
    elif message_type == "receive_file":
        handle_receive_file(connection, message, node_id, target_executor)
    elif message_type == "file_manifest":
        handle_file_manifest(connection, message, node_id, target_executor)
    elif message_type == "sync_files":
        handle_sync_files(
            connection,
            message,
            node_id,
            instance_id,
            target_executor,
            registry,
            request_tracker,
            (
                getattr(target_executor, "instance_id", instance_id)
                if target_executor is not executor
                else instance_id
            ),
        )
    elif message_type == "discover":
        handle_discover(
            connection,
            message,
            node_id,
            instance_id,
            registry,
            state,
            executor,
        )
    elif message_type == "scan":
        handle_scan(
            connection,
            message,
            node_id,
            registry,
            executor,
            request_tracker,
        )
    elif message_type == "join":
        handle_reverse_join(
            connection, address, message, node_id, instance_id, registry,
            state.service_port, executor, peer_handshake, stop_event,
        )
    elif message_type == "connect":
        handle_connect(connection, message, node_id, registry, state)
    elif message_type == "handshake":
        peer_id = handle_handshake(connection, address, message, node_id, registry)
        logging.info("[握手] 与 %s @ %s 建立连接", peer_id, address[0])
    elif message_type == "data":
        handle_data(connection, address, message)
    elif message_type == "get_path":
        path = message.get("path", [])
        if not isinstance(path, list):
            raise ValueError("path 必须是数组")
        send_json(
            connection,
            {
                "type": "get_path_ack",
                "identifier": node_id,
                "path": [*path, node_id],
            },
        )

