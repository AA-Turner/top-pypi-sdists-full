"""从 C2C 节点内部直接访问相邻节点。"""
from __future__ import annotations


import json
import logging
import queue
import select
import threading
import time
import uuid
from contextlib import contextmanager
from typing import Callable

from adp_operator.c2c.commands import C2CCommands
from adp_operator.c2c.file_stream import file_sha256, send_file_contents
from adp_operator.c2c.handlers.control import handle_kill
from adp_operator.c2c.handlers.operator import handle_operator_request
from adp_operator.c2c.protocol import send_json
from adp_operator.c2c.probe import (
    make_probe,
    propagate_probe,
    propagate_probe_many,
)
from adp_operator.c2c.routing import discover_route, discover_route_group
from adp_operator.c2c.capabilities import executor_has_capability



class C2CNodeTransport:
    def __init__(self, client, cancelled: Callable[[], bool]) -> None:
        self.client = client
        self.cancelled = cancelled
        self.cleaning_up = False

    def _begin_cleanup(self) -> None:
        self.cleaning_up = True

    def can_reach(self, operator_name: str, session_id: str) -> bool:
        del session_id
        if operator_name in {
            self.client.node_id,
            self.client.instance_id,
            getattr(getattr(self.client, "executor", None), "operator_name", None),
        }:
            return True
        if self._local_executor(operator_name) is not None:
            return True
        return self._route(operator_name) is not None

    def probe(
        self,
        payload: dict,
        session_id: str,
        timeout: float,
        multiple: bool = False,
    ):
        del session_id
        message = make_probe(payload, timeout, multiple=multiple)
        if multiple:
            return propagate_probe_many(
                message,
                self.client.node_id,
                self.client.instance_id,
                self.client.registry,
                self.client.request_tracker,
            )
        return propagate_probe(
            message,
            self.client.node_id,
            self.client.instance_id,
            self.client.registry,
            self.client.request_tracker,
        )

    def route_probe_group(
        self,
        operator_name: str,
        session_id: str,
        timeout: float,
    ) -> list[dict]:
        del session_id
        executor = self.client.executor
        local_match = None
        local_executor = self._local_executor(operator_name)
        if local_executor is not None or operator_name in {
            self.client.node_id,
            self.client.instance_id,
            executor.operator_name,
        }:
            local_match = {
                "node_id": self.client.node_id,
                "operator_name": (
                    local_executor.operator_name if local_executor else executor.operator_name
                ),
                "instance_id": getattr(
                    local_executor or executor,
                    "instance_id",
                    self.client.instance_id,
                ),
                "weight": getattr(
                    (local_executor or executor).operator_class,
                    "weight",
                    "medium",
                ),
            }
        topology_routes = self._topology_route_group(operator_name)
        if topology_routes:
            return topology_routes
        routes = discover_route_group(
            self.client.node_id,
            self.client.instance_id,
            operator_name,
            self.client.registry,
            self.client.request_tracker,
            local_match=local_match,
            expires_at=time.time() + timeout,
        )
        return routes

    def discover_topology_provider(self, timeout: float = 3) -> dict | None:
        """探测并缓存拓扑中心的完整 C2C route。"""
        if executor_has_capability(
            self.client.operator_registry, "topology_route_lookup"
        ):
            return None
        responses = self.probe(
            {"capability": "topology_route_lookup"},
            uuid.uuid4().hex,
            timeout,
            multiple=True,
        )
        candidates = []
        for response in responses:
            if not isinstance(response, dict):
                continue
            route = response.get("route")
            result = response.get("result") or {}
            if (
                not isinstance(route, list)
                or len(route) < 2
                or route[0] != self.client.instance_id
                or len(route) != len(set(route))
                or not all(isinstance(item, str) and item for item in route)
                or result.get("capability") != "topology_route_lookup"
                or not isinstance(result.get("operator_name"), str)
                or not result["operator_name"]
            ):
                continue
            candidates.append((response, result, route))
        if not candidates:
            return None
        response, result, route = min(
            candidates, key=lambda item: (len(item[2]), tuple(item[2]))
        )
        provider = {
            "route": list(route),
            "operator_name": result["operator_name"],
            "instance_id": response.get("instance_id"),
            "discovered_at": time.time(),
        }
        self.client.topology_provider = provider
        logging.info(
            "[路由] 已发现拓扑中心: operator=%s route=%s",
            provider["operator_name"],
            " -> ".join(provider["route"]),
        )
        return provider

    def _topology_route_group(self, operator_name: str) -> list[dict] | None:
        capability_executor = getattr(
            self.client.operator_registry, "find_capability", lambda value: None
        )("topology_route_lookup")
        lookup = getattr(capability_executor, "topology_route_lookup", None)
        source_instance_id = self.client.state.network_identity()[1]
        if callable(lookup):
            result = lookup(source_instance_id, operator_name)
        elif self.client.state.parent_instance_id is not None:
            try:
                response = self.client.state.request_parent({
                    "command": "topology_route_lookup",
                    "target_identifier": operator_name,
                })
            except (ConnectionError, OSError, RuntimeError, TimeoutError):
                return None
            if response.get("status") != "ok":
                return None
            result = response
        else:
            if time.time() - self.client.state.started_at < 10:
                return None
            provider = getattr(self.client, "topology_provider", None)
            if not isinstance(provider, dict):
                provider = self.discover_topology_provider()
            if not isinstance(provider, dict):
                return None
            try:
                responses = self.request(
                    provider["operator_name"],
                    {
                        "type": "topology_route_lookup",
                        "operator_name": provider["operator_name"],
                        "source_instance_id": source_instance_id,
                        "target_identifier": operator_name,
                        "route": provider["route"],
                    },
                    uuid.uuid4().hex,
                    {"topology_route_lookup_ack"},
                )
                result = next(responses, None)
                responses.close()
            except (
                OSError, TypeError, ValueError, ConnectionError,
                RuntimeError, TimeoutError,
            ):
                self.client.topology_provider = None
                return None
        if (
            not isinstance(result, dict)
            or result.get("status", "ok") != "ok"
            or not isinstance(result.get("routes"), list)
        ):
            return None
        routes = []
        for item in result["routes"]:
            route = item.get("route") if isinstance(item, dict) else None
            if (
                not isinstance(route, list)
                or not route
                or route[0] != source_instance_id
                or len(route) != len(set(route))
            ):
                continue
            if self.client.instance_id != source_instance_id:
                route = [self.client.instance_id, *route]
            routes.append({**item, "route": route})
        if routes or result.get("complete") is True:
            return routes
        return None

    def request(
        self,
        operator_name: str,
        message: dict,
        session_id: str,
        terminal_types: set[str],
    ):
        cleanup_deadline = message.get("_cleanup_deadline")
        if cleanup_deadline is not None and time.monotonic() >= cleanup_deadline:
            return
        local_executor = self._local_executor(operator_name)
        explicit_route = message.get("route")
        local_route = (
            explicit_route is None
            or explicit_route[-1:] == [self.client.instance_id]
            or (
                local_executor is not None
                and explicit_route[-1:] == [
                    getattr(local_executor, "instance_id", None)
                ]
            )
        )
        if local_executor is not None and local_route:
            yield from self._local_request(local_executor, message, session_id)
            return
        target = C2CCommands._target(message.get("route"))
        if cleanup_deadline is not None:
            selected_route = target.get("route")
            if (selected_route is None or len(selected_route) < 2
                    or self.client.registry.get(selected_route[1]) is None):
                return
        else:
            selected_route = self._select_route(
                operator_name, self._network_route(target.get("route"))
            )
        if cleanup_deadline is not None and time.monotonic() >= cleanup_deadline:
            return
        if selected_route is None:
            raise ConnectionError(f"探测不到节点 {operator_name}")
        self._validate_local_route(selected_route)
        payload = {
            **{key: value for key, value in message.items()
               if key != "_cleanup_deadline"},
            **target,
            "session_id": session_id,
            "request_id": message.get("request_id") or uuid.uuid4().hex,
            "route": selected_route[1:],
        }
        try:
            with self.client.registry.open_connection(
                selected_route[1], timeout=(
                    max(0.1, min(2.0, cleanup_deadline - time.monotonic()))
                    if cleanup_deadline is not None else 5
                )
            ) as connection:
                connection.settimeout(
                    max(0.1, cleanup_deadline - time.monotonic())
                    if cleanup_deadline is not None else None
                )
                send_json(connection, payload)
                buffer = bytearray()
                while True:
                    if (cleanup_deadline is not None
                            and time.monotonic() >= cleanup_deadline):
                        return
                    if not self.cleaning_up and self.cancelled():
                        self._begin_cleanup()
                        raise ConnectionAbortedError("C2C 上游连接已断开")
                    readable, _, _ = select.select([connection], [], [], 0.1)
                    if not readable:
                        continue
                    chunk = connection.recv(65536)
                    if not chunk:
                        break
                    buffer.extend(chunk)
                    while b"\n" in buffer:
                        line, _, buffer = buffer.partition(b"\n")
                        if not line:
                            continue
                        response = json.loads(line)
                        invalid_route = response.get("invalid_route")
                        if isinstance(invalid_route, list) and invalid_route:
                            self.client.invalidate_generation_route(invalid_route)
                        yield response
                        if response.get("type") == "routing_error":
                            return
                        if response.get("type") in terminal_types:
                            return
                if buffer:
                    yield json.loads(buffer)
        except (ConnectionError, OSError, RuntimeError, TimeoutError, ValueError):
            raise

    def transfer_file(
        self,
        operator_name: str,
        session_id: str,
        path,
        filename: str,
        *,
        route: list[str] | None = None,
    ) -> str:
        target = C2CCommands._target(route)
        selected_route = self._select_route(
            operator_name, self._network_route(target.get("route"))
        )
        if selected_route is None:
            raise ConnectionError(f"探测不到节点 {operator_name}")
        self._validate_local_route(selected_route)
        message = {
            "type": "file_stream",
            **target,
            "operator_name": operator_name,
            "route": selected_route[1:],
            "session_id": session_id,
            "filename": filename,
            "size": path.stat().st_size,
            "sha256": file_sha256(path),
        }
        try:
            with self.client.registry.open_stream(
                selected_route[1], message
            ) as connection:
                response = send_file_contents(connection, path)
        except (ConnectionError, OSError, RuntimeError, TimeoutError, ValueError):
            raise
        return response["path"]

    def open_file_pull(self, message: dict, reconnecting: bool):
        operator_name = message["operator_name"]
        route = None
        if reconnecting:
            route = discover_route(
                self.client.node_id, self.client.instance_id, operator_name,
                self.client.registry, self.client.request_tracker, force_probe=True,
            )
        route = route or self._route(operator_name)
        if route is None:
            raise ConnectionError(f"探测不到节点 {operator_name}")
        self._validate_local_route(route)
        return self.client.registry.open_stream(
            route[1], {**message, "route": route[1:], "force_probe": reconnecting},
        )

    def close(self) -> None:
        pass

    def _route(self, operator_name: str) -> list[str] | None:
        if self._local_executor(operator_name) is not None:
            return [self.client.instance_id]
        topology_routes = self._topology_route_group(operator_name)
        if topology_routes:
            return topology_routes[0]["route"]
        peer_id = self.client.registry.find_operator(operator_name) or operator_name
        return discover_route(
            self.client.node_id,
            self.client.instance_id,
            peer_id,
            self.client.registry,
            self.client.request_tracker,
        )

    def _select_route(
        self,
        operator_name: str,
        explicit_route: list[str] | None,
    ) -> list[str] | None:
        if explicit_route is None:
            return self._route(operator_name)
        self._validate_local_route(explicit_route)
        if self.client.generation_route_invalid(explicit_route[1:]):
            recovered_route = discover_route(
                self.client.node_id,
                self.client.instance_id,
                operator_name,
                self.client.registry,
                self.client.request_tracker,
                force_probe=True,
            )
            logging.warning(
                "[路由] 已失效的 Generation 路径重新探测: operator=%s "
                "old=%s recovered=%s",
                operator_name, explicit_route, recovered_route,
            )
            return recovered_route
        next_hop = self.client.registry.get(explicit_route[1])
        if next_hop is not None and next_hop.get("via") is None:
            return explicit_route
        return discover_route(
            self.client.node_id,
            self.client.instance_id,
            explicit_route[-1],
            self.client.registry,
            self.client.request_tracker,
            force_probe=True,
        )

    def _validate_local_route(self, route: list[str]) -> None:
        if route[0] != self.client.instance_id:
            raise ValueError("明确目标路由不是从当前节点开始")
        if len(route) < 2:
            raise ValueError("不能通过网络向当前节点发送请求")

    def _network_route(self, route: list[str] | None) -> list[str] | None:
        return route

    def _local_executor(self, operator_name: str):
        resolver = getattr(
            getattr(self.client, "operator_registry", None),
            "resolve_executor",
            None,
        )
        if not callable(resolver):
            return None
        return resolver(operator_name)

    def _local_request(self, executor, message, session_id):
        message = {**message, "session_id": session_id}
        responses = queue.Queue()
        finished = object()
        errors = []

        def execute():
            try:
                if message.get("type") == "kill":
                    handle_kill(
                        message,
                        self.client.node_id,
                        self.client.operator_registry,
                        self.client.registry,
                        responses.put,
                    )
                else:
                    handle_operator_request(
                        message,
                        executor.node_id,
                        executor,
                        self.client.event_bus.publish,
                        responses.put,
                    )
            except Exception as error:
                errors.append(error)
            finally:
                responses.put(finished)

        worker = threading.Thread(
            target=execute,
            name=f"c2c-local-{executor.node_id}",
            daemon=True,
        )
        worker.start()
        while True:
            response = responses.get()
            if response is finished:
                worker.join()
                if errors:
                    raise errors[0]
                return
            yield response


class C2CNodeContext:
    """为节点内的当前业务执行绑定 C2CCommands。"""

    def __init__(self, client) -> None:
        self.client = client
        self._local = threading.local()

    @contextmanager
    def execution(self, session_id: str, cancelled=lambda: False):
        if getattr(self._local, "commands", None) is not None:
            raise RuntimeError("同一线程不能嵌套 C2C 执行作用域")
        transport = C2CNodeTransport(self.client, cancelled)
        commands = C2CCommands(transport, session_id=session_id)
        self._local.commands = commands
        try:
            yield commands
        finally:
            transport._begin_cleanup()
            try:
                commands.close_best_effort()
            finally:
                del self._local.commands

    def __getattr__(self, name):
        commands = getattr(self._local, "commands", None)
        if commands is None:
            raise RuntimeError("C2C 指令必须在 execution 作用域内发送")
        return getattr(commands, name)
