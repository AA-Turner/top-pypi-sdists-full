from __future__ import annotations

import logging
import queue
import threading
import time
import uuid
from typing import Callable

from adp_operator.c2c.connection import C2CTransport
from adp_operator.c2c.peer_registry import PeerRegistry
from adp_operator.c2c.protocol import read_json_response, send_json
from adp_operator.c2c.state import RuntimeState


EVENT_TTL_SECONDS = 60
NODE_STARTUP_GRACE = 10
EVENT_FORWARD_RETRY_SECONDS = 10
LIVENESS_EVENTS = {"node_suspect"}


class EventTracker:
    def __init__(self) -> None:
        self._seen: dict[str, float] = {}
        self._lock = threading.Lock()

    def seen_or_add(self, event_id: str, expires_at: float) -> bool:
        now = time.time()
        with self._lock:
            self._seen = {
                key: expiry for key, expiry in self._seen.items() if expiry > now
            }
            if event_id in self._seen:
                return True
            self._seen[event_id] = expires_at
            return False


class EventBus:
    def __init__(
        self,
        node_id: str,
        registry: PeerRegistry,
        identity_state: RuntimeState | None = None,
    ) -> None:
        self.node_id = node_id
        self.registry = registry
        self.identity_state = identity_state
        self.tracker = EventTracker()
        self.listeners: list[Callable[[dict], None]] = []
        self.queue: queue.Queue[dict | None] = queue.Queue()
        self._stop_lock = threading.Lock()
        self._stopped = False
        self._unreachable_until: dict[str, tuple[tuple, float]] = {}
        self.worker = threading.Thread(
            target=self._run,
            name=f"c2c-{node_id}-events",
            daemon=True,
        )
        self.worker.start()

    def add_listener(self, listener: Callable[[dict], None]) -> None:
        self.listeners.append(listener)

    def remove_listener(self, listener: Callable[[dict], None]) -> None:
        if listener in self.listeners:
            self.listeners.remove(listener)

    def publish(
        self,
        event: dict,
        target_instance_ids: list[str] | None = None,
        relay: bool = True,
    ) -> None:
        if not isinstance(event, dict):
            raise TypeError("事件必须是对象")
        event_type = event.get("type")
        if not isinstance(event_type, str) or not event_type:
            raise ValueError("事件 type 必须是非空字符串")
        now = time.time()
        if self.identity_state is None:
            node_id = self.node_id
            instance_id = None
        else:
            node_id, instance_id = self.identity_state.identity()
        event = dict(event)
        event.setdefault("node_id", node_id)
        operator_class = (
            self.identity_state.operator_class
            if self.identity_state is not None
            else None
        )
        if operator_class is not None:
            event.setdefault("operator_name", operator_class.__name__)
            if operator_class.__bases__:
                event.setdefault("operator_base", operator_class.__bases__[0].__name__)
        if instance_id is not None:
            event.setdefault("instance_id", instance_id)
        envelope = {
            "type": "event",
            "event_id": uuid.uuid4().hex,
            "node_id": node_id,
            "sender_node_id": node_id,
            "sender_instance_id": instance_id,
            "created_at": now,
            "expires_at": now + EVENT_TTL_SECONDS,
            "event": event,
        }
        if (
            event_type in {"node_online", "node_offline"}
            and isinstance(event.get("instance_id"), str)
            and isinstance(event.get("generation"), int)
        ):
            envelope["dedupe_key"] = ":".join((
                event_type,
                event["instance_id"],
                str(event["generation"]),
            ))
        if target_instance_ids is not None:
            if not all(
                isinstance(target, str) and target
                for target in target_instance_ids
            ):
                raise ValueError("事件目标 instance_id 必须是非空字符串")
            envelope["target_instance_ids"] = sorted(set(target_instance_ids))
        if event.get("scope") == "local_network":
            if target_instance_ids is None:
                raise ValueError("本地控制事件必须提供明确的 target_instance_ids")
            relay = False
        if not relay:
            envelope["relay"] = False
        self.tracker.seen_or_add(envelope["event_id"], envelope["expires_at"])
        dedupe_key = envelope.get("dedupe_key")
        if isinstance(dedupe_key, str):
            self.tracker.seen_or_add(dedupe_key, envelope["expires_at"])
        self.queue.put(envelope)

    def receive(self, envelope: dict, *, mark_received: bool = True) -> str:
        event_id = envelope.get("event_id")
        expires_at = envelope.get("expires_at")
        if not isinstance(event_id, str) or not isinstance(expires_at, (int, float)):
            raise ValueError("event_id 和 expires_at 无效")
        event = envelope.get("event")
        if not isinstance(event, dict):
            raise TypeError("event 必须是对象")
        event_type = event.get("type")
        if not isinstance(event_type, str) or not event_type:
            raise ValueError("event.type 必须是非空字符串")
        if event.get("scope") == "local_network" and (
            not isinstance(envelope.get("target_instance_ids"), list)
            or envelope.get("relay") is not False
        ):
            # 滚动更新期间可能仍收到旧节点生成的无边界本地事件。接收端
            # 必须就地丢弃并正常 ACK，不能抛错断链后引发目录和观察关系抖动。
            return "ignored"
        if expires_at <= time.time():
            return "expired"
        if self.tracker.seen_or_add(event_id, expires_at):
            return "duplicate"
        dedupe_key = envelope.get("dedupe_key")
        if isinstance(dedupe_key, str) and self.tracker.seen_or_add(
            dedupe_key, expires_at
        ):
            return "duplicate"
        received = dict(envelope)
        if mark_received and received.get("relay") is False:
            received["_received"] = True
        self.queue.put(received)
        return "accepted"

    def stop(self) -> None:
        with self._stop_lock:
            if self._stopped:
                return
            self._stopped = True
            self.queue.put(None)
        if self.worker is not threading.current_thread():
            self.worker.join()

    def _run(self) -> None:
        while True:
            envelope = self.queue.get()
            try:
                if envelope is None:
                    return
                for listener in tuple(self.listeners):
                    try:
                        listener(envelope)
                    except Exception:
                        event = envelope.get("event") or {}
                        logging.exception(
                            "[事件] 监听器处理失败: listener=%s "
                            "event_type=%s event_id=%s source_node_id=%s "
                            "event_instance_id=%s",
                            getattr(listener, "__qualname__", repr(listener)),
                            event.get("type"),
                            envelope.get("event_id"),
                            envelope.get("node_id"),
                            event.get("instance_id"),
                        )
                self._forward(envelope)
            except Exception:
                event = envelope.get("event") or {}
                logging.exception(
                    "[事件] 处理失败: event_type=%s event_id=%s "
                    "source_node_id=%s event_instance_id=%s",
                    event.get("type"),
                    envelope.get("event_id"),
                    envelope.get("node_id"),
                    event.get("instance_id"),
                )
            finally:
                self.queue.task_done()

    def _forward(self, envelope: dict) -> None:
        if envelope.get("relay") is False and envelope.get("_received") is True:
            return
        if self.identity_state is None:
            node_id = self.node_id
            instance_id = None
        else:
            node_id, instance_id = self.identity_state.identity()
            if self.identity_state.parent_instance_id is not None:
                if (
                    envelope.get("sender_instance_id")
                    == self.identity_state.parent_instance_id
                ):
                    return
                self.identity_state.publish_parent_event({
                    **envelope,
                    "sender_node_id": node_id,
                    "sender_instance_id": instance_id,
                })
                return
        sender_node_id = envelope.get("sender_node_id")
        sender_instance_id = envelope.get("sender_instance_id")
        forwarded = {
            **envelope,
            "sender_node_id": node_id,
            "sender_instance_id": instance_id,
        }
        event = envelope.get("event") or {}
        subject_instance_id = (
            (event.get("node") or {}).get("instance_id")
            or (event.get("target") or {}).get("instance_id")
            or event.get("instance_id")
        )
        local_only = event.get("scope") == "local_network"
        liveness_event = event.get("type") in LIVENESS_EVENTS
        excluded_target_instance_id = None
        if event.get("type") == "node_offline":
            excluded_target_instance_id = event.get("instance_id")
        target_instance_ids = envelope.get("target_instance_ids")
        targets = (
            set(target_instance_ids)
            if isinstance(target_instance_ids, list)
            else None
        )
        observer_instances = set(self.registry.observer_instances)
        ready_before = time.time() - NODE_STARTUP_GRACE
        for peer_id, peer in self.registry.event_peers().items():
            if peer_id in (node_id, sender_node_id):
                continue
            peer_instance_id = peer.get("instance_id")
            if peer_instance_id == sender_instance_id:
                continue
            if peer_instance_id == excluded_target_instance_id:
                # 已确认离线的节点，或本次断边的对端，不需要接收描述自己
                # 已断开的事件。避免退出与 Registry 清理之间的正常竞态告警。
                continue
            if targets is not None and peer_instance_id not in targets:
                continue
            if (
                targets is None
                and not peer.get("internal")
                and not peer.get("reverse")
                and not peer.get("bridge_gateway")
                and peer.get("virtual_relation") != "bridge"
                and peer_instance_id not in observer_instances
            ):
                # 广播发现目录只说明节点近期出现过，不代表当前仍存在事件
                # 传播边。普通物理节点只沿实时观察关系接收无目标事件。
                continue
            endpoint = (peer.get("ip"), peer.get("port"))
            failure = self._unreachable_until.get(peer_instance_id)
            if (
                targets is None and failure is not None
                and failure[0] == endpoint and failure[1] > time.monotonic()
            ):
                # 同一实例换址后应立即尝试新地址，旧地址的失败不影响它。
                continue
            if local_only and (
                peer.get("reverse") or peer.get("bridge_gateway")
                or peer.get("virtual_relation") == "bridge"
            ):
                # 存活观察只属于当前物理网段，绝不穿过 Bridge 反向隧道。
                continue
            if (
                liveness_event
                and isinstance(peer.get("started_at"), (int, float))
                and peer["started_at"] > ready_before
            ):
                # 新节点完成上线广播后仍可能正在初始化，不发送检测事件。
                continue
            route_type = (
                "virtual" if peer.get("scope") == "virtual_node"
                else "reverse" if peer.get("reverse")
                else "bridge" if peer.get("bridge_gateway")
                else "indirect" if peer.get("via")
                else "internal" if peer.get("internal")
                else "direct"
            )
            edge = (
                "targeted" if targets is not None
                else "observer" if peer_instance_id in observer_instances
                else "virtual" if peer.get("scope") == "virtual_node"
                else "internal" if peer.get("internal")
                else "other"
            )
            started_at = time.monotonic()
            stage = "connect"
            try:
                message = forwarded
                virtual_bridge = peer.get("scope") == "virtual_node" and (
                    peer.get("virtual_relation") == "bridge"
                )
                if virtual_bridge:
                    message = {
                        "type": "event_bridge",
                        "identifier": peer_instance_id,
                        "event_id": envelope.get("event_id"),
                        "envelope": forwarded,
                    }
                connection = (
                    C2CTransport(
                        "127.0.0.1", self.identity_state.service_port,
                        self.identity_state,
                    ).open_socket(timeout=2)
                    if virtual_bridge else
                    self.registry.open_event_connection(peer_id, timeout=2)
                )
                with connection:
                    connection.settimeout(2)
                    stage = "send"
                    send_json(connection, message)
                    stage = "wait_ack"
                    response = read_json_response(connection, limit=4096)
                stage = "validate_ack"
                if virtual_bridge and (
                    response.get("type") != "event_ack"
                    or response.get("event_id") != envelope.get("event_id")
                    or response.get("status") not in {
                        "accepted", "duplicate", "expired", "ignored",
                    }
                ):
                    raise ValueError(
                        "Bridge 目标父层未确认事件: "
                        f"type={response.get('type')} "
                        f"status={response.get('status')}"
                    )
                if peer.get("virtual_relation") == "bridge":
                    logging.info(
                        "[事件] Bridge 目标父层已接收: event_type=%s event_id=%s "
                        "target_instance_id=%s status=%s",
                        event.get("type"), envelope.get("event_id"),
                        peer_instance_id, response.get("status"),
                    )
                if isinstance(peer_instance_id, str):
                    self._unreachable_until.pop(peer_instance_id, None)
            except (ConnectionError, OSError, TimeoutError) as error:
                # 直连实体节点是否下线只能由观察者共识决定。EventBus 的
                # 单次请求失败只足以淘汰间接/虚拟链路，不能越权删除父层节点。
                removable_route = bool(
                    peer.get("via")
                    or peer.get("reverse")
                    or peer.get("bridge_gateway")
                    or peer.get("scope") in {"virtual_node", "remote_service"}
                )
                removed = (
                    self.registry.discard_if_unchanged(peer_id, peer)
                    if removable_route else False
                )
                if isinstance(peer_instance_id, str):
                    self._unreachable_until[peer_instance_id] = (
                        endpoint,
                        time.monotonic() + EVENT_FORWARD_RETRY_SECONDS
                    )
                logging.warning(
                    "[事件] 转发失败: event_type=%s event_id=%s "
                    "source_node_id=%s publisher_instance_id=%s "
                    "subject_instance_id=%s relay_node_id=%s "
                    "target_node_id=%s target_instance_id=%s "
                    "target=%s:%s edge=%s route_type=%s stage=%s "
                    "elapsed_ms=%s removed=%s error_type=%s error=%s",
                    event.get("type"),
                    envelope.get("event_id"),
                    envelope.get("node_id"),
                    event.get("instance_id"),
                    subject_instance_id,
                    sender_node_id,
                    peer.get("node_id") or peer_id,
                    peer.get("instance_id"),
                    peer.get("ip"),
                    peer.get("port"),
                    edge,
                    route_type,
                    stage,
                    round((time.monotonic() - started_at) * 1000),
                    removed,
                    type(error).__name__,
                    error,
                )
            except Exception as error:
                logging.warning(
                    "[事件] 转发响应无效: event_type=%s event_id=%s "
                    "source_node_id=%s publisher_instance_id=%s "
                    "subject_instance_id=%s relay_node_id=%s "
                    "target_node_id=%s target_instance_id=%s "
                    "target=%s:%s edge=%s route_type=%s stage=%s "
                    "elapsed_ms=%s error_type=%s error=%s",
                    event.get("type"),
                    envelope.get("event_id"),
                    envelope.get("node_id"),
                    event.get("instance_id"),
                    subject_instance_id,
                    sender_node_id,
                    peer.get("node_id") or peer_id,
                    peer.get("instance_id"),
                    peer.get("ip"),
                    peer.get("port"),
                    edge,
                    route_type,
                    stage,
                    round((time.monotonic() - started_at) * 1000),
                    type(error).__name__,
                    error,
                )
