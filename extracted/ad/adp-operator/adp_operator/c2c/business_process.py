"""长期业务进程及其标准 C2C 本地端点。"""

from __future__ import annotations

import multiprocessing
import logging
import os
import select
import shutil
import socket
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

from adp_operator.c2c.operator_frontend import extract_operator_frontend
from adp_operator.c2c.errors import BusinessGenerationUnavailable
from adp_operator.c2c.protocol import client_handshake, send_json
from adp_operator.c2c.socket_channel import _relay_until_disconnect


class BusinessProcessEndpoint:
    """底层保存的业务进程句柄；业务数据只经过标准 C2C 连接。"""

    remote_endpoint = True

    def __init__(
        self, config, node_id, weight, parent_runtime, *,
        instance_id=None,
    ):
        self.source_config = dict(config)
        self.parent_node_id = node_id
        self.node_id = config["name"]
        self.weight = weight
        parent_node_id, parent_instance_id = parent_runtime.state.identity()
        parent_port = parent_runtime.state.service_port
        self.parent_runtime = parent_runtime
        self.instance_id = instance_id or uuid.uuid4().hex
        self.started_at = time.time()
        self._connection_lock = threading.RLock()
        self._terminate_lock = threading.Lock()
        self._terminated = False
        self._attachment_io_lock = threading.Lock()
        self._attachment = None
        self._status = "starting"
        self._runtime_info = {}
        self._connections = set()
        self._startup_cancel = threading.Event()
        self._startup_thread = None
        self._on_change = None
        self._ready_connection = None
        self.port = None
        self.descriptor = {
            "name": config["name"],
            "operator_name": config["name"],
            "weight": weight or "medium",
        }
        self.operator_name = config["name"]
        self.operator_class = _RemoteOperatorClass(self.descriptor)
        source = Path(config["module_file"]).expanduser().resolve()
        self._staging = tempfile.TemporaryDirectory(
            prefix="c2c-operator-process-"
        )
        self.working_directory = Path(self._staging.name)
        module_file = source
        if config.get("generation_isolated_workspace", True):
            shutil.copytree(
                source.parent,
                self.working_directory,
                ignore=shutil.ignore_patterns(
                    "__pycache__", "*.pyc", ".git", ".c2c-env"
                ),
                dirs_exist_ok=True,
            )
            module_file = self.working_directory / source.name
        extract_operator_frontend(
            module_file, self.working_directory, config["name"]
        )
        self.config = {
            **config,
            "module_file": str(module_file),
            "working_directory": str(self.working_directory),
            "module_name": (
                f"{config['module_name']}.__process_{self.instance_id}"
            ),
        }
        context = multiprocessing.get_context("spawn")
        self.stop_event = context.Event()
        parent, child = context.Pipe(duplex=False)
        self.process = context.Process(
            target=_business_process_main,
            args=(
                self.config,
                self.node_id,
                self.instance_id,
                weight,
                parent_port,
                parent_node_id,
                parent_instance_id,
                parent_runtime.state.started_at,
                self.stop_event,
                child,
            ),
            name=f"c2c-business-{self.node_id}-{self.instance_id[:8]}",
        )
        self.process.start()
        child.close()
        self._ready_connection = parent

    def monitor_startup(self, on_change) -> None:
        with self._connection_lock:
            self._on_change = on_change
            if self._startup_thread is not None:
                return
            self._startup_thread = threading.Thread(
                target=self._await_ready,
                args=(on_change,),
                name=f"c2c-business-start-{self.instance_id[:8]}",
                daemon=True,
            )
            self._startup_thread.start()

    def _await_ready(self, on_change) -> None:
        connection = self._ready_connection
        startup_timeout = float(self.source_config.get(
            "generation_startup_timeout", 30.0,
        ))
        started = time.monotonic()
        warned = False
        try:
            while not self._startup_cancel.is_set():
                if connection.poll(0.2):
                    ready = connection.recv()
                    break
                if not self.process.is_alive():
                    logging.error(
                        "[业务] Generation 启动期间退出: %s exitcode=%s",
                        self.node_id, self.process.exitcode,
                    )
                    on_change(self)
                    return
                if (
                    not warned
                    and time.monotonic() - started >= startup_timeout
                ):
                    warned = True
                    logging.warning(
                        "[业务] Generation 启动超过 %.1fs，保持离线继续等待: %s",
                        startup_timeout, self.node_id,
                    )
            else:
                return
        except (EOFError, OSError):
            if not self._startup_cancel.is_set():
                logging.exception(
                    "[业务] Generation 启动通道断开: %s", self.node_id,
                )
                on_change(self)
            return
        finally:
            with self._connection_lock:
                if self._ready_connection is connection:
                    self._ready_connection = None
            connection.close()
        if ready.get("status") != "ready":
            logging.error(
                "[业务] Generation 启动失败: %s: %s",
                self.node_id, ready.get("error", "未知错误"),
            )
            on_change(self)
            return
        with self._connection_lock:
            self.port = ready["port"]
            self.descriptor = {
                key: value
                for key, value in ready["descriptor"].items()
                if key not in {
                    "tcp_neighbors",
                    "bridge_neighbors",
                    "bridge_observed_at",
                }
            }
            self.operator_name = self.descriptor["name"]
            self.operator_class = _RemoteOperatorClass(self.descriptor)
        while not self._startup_cancel.is_set() and self.process.is_alive():
            try:
                self.connect()
            except (OSError, ConnectionError, RuntimeError) as exc:
                logging.warning(
                    "[业务] Generation 已就绪但挂载失败，1s 后重试: %s: %s",
                    self.node_id, exc,
                )
                self._startup_cancel.wait(1)
                continue
            logging.info(
                "[业务] Generation 已上线: node_id=%s instance_id=%s pid=%s",
                self.node_id, self.instance_id, self.process.pid,
            )
            on_change(self)
            return

    def _register(self) -> None:
        runtime_info = self.get_runtime_info()
        self.parent_runtime.registry.register_internal_peer(
            self.instance_id,
            {
                "node_id": self.node_id,
                "operator_name": self.operator_name,
                "ip": "127.0.0.1",
                "port": self.port,
                "started_at": self.started_at,
                "connection_count": self.connection_count,
                "running_tasks": runtime_info.get("running_tasks", 0),
                "run_started_at": runtime_info.get("run_started_at"),
                "run_finished_at": runtime_info.get("run_finished_at"),
            },
        )

    def _unregister(self) -> None:
        self.parent_runtime.registry.unregister_internal_peer(
            self.instance_id
        )

    @property
    def connection_count(self) -> int:
        with self._connection_lock:
            return len(self._connections)

    def _activity_changed(self) -> None:
        if self.is_online():
            self._register()
        self.parent_runtime.state.identity_changed.set()

    def is_online(self) -> bool:
        with self._connection_lock:
            try:
                process_alive = self.process.is_alive()
            except ValueError:
                process_alive = False
            return (
                process_alive
                and self._status == "online"
                and self._attachment is not None
                and self._attachment.fileno() >= 0
            )

    def status(self) -> str:
        with self._connection_lock:
            try:
                process_alive = self.process.is_alive()
            except ValueError:
                process_alive = False
            return self._status if process_alive else "offline"

    def connect(self) -> None:
        from adp_operator.c2c.socket_channel import read_json_response_line

        with self._connection_lock:
            if (
                self._attachment is not None
                and self._attachment.fileno() >= 0
            ):
                return
            if not self.process.is_alive():
                raise RuntimeError("业务 Generation 已终止")
            if self.port is None:
                raise RuntimeError("业务 Generation 尚在启动")
            connection = socket.create_connection(("127.0.0.1", self.port), 5)
            try:
                client_handshake(connection, self.parent_runtime.state, 5)
                send_json(connection, {
                    "type": "generation_attach",
                    "session": True,
                    "instance_id": self.instance_id,
                })
                response = read_json_response_line(connection)
                if (
                    response.get("type") != "generation_attach_ack"
                    or response.get("status") != "ok"
                    or response.get("instance_id") != self.instance_id
                ):
                    raise RuntimeError(
                        response.get("error", "业务 Generation 挂载失败")
                    )
                connection.settimeout(None)
            except Exception:
                connection.close()
                raise
            self._attachment = connection
            self._status = "online"
            self._register()
            threading.Thread(
                target=self._monitor_attachment,
                args=(connection,),
                name=f"c2c-business-attach-{self.instance_id[:8]}",
                daemon=True,
            ).start()

    def _monitor_attachment(self, connection) -> None:
        from adp_operator.c2c.socket_channel import read_json_response_line
        from adp_operator.c2c.node_context import C2CNodeTransport

        try:
            while True:
                with self._attachment_io_lock:
                    if self._attachment is not connection:
                        return
                    parent_node_id, parent_instance_id = (
                        self.parent_runtime.state.identity()
                    )
                    peers = self.parent_runtime.registry.snapshot_for(
                        self.node_id, self.instance_id
                    )
                    parent = {
                        "node_id": parent_node_id,
                        "ip": "127.0.0.1",
                        "port": self.parent_runtime.state.service_port,
                        "broadcast_port": (
                            self.parent_runtime.state.broadcast_port
                        ),
                        "instance_id": parent_instance_id,
                        "started_at": self.parent_runtime.state.started_at,
                        "last_seen": time.time(),
                        "via": None,
                    }
                    parent_executor = self.parent_runtime.operator_registry
                    if parent_executor is not None:
                        parent.update(parent_executor.get_runtime_info())
                        parent["operator_info"] = (
                            parent_executor.get_extra_info()
                        )
                    parent.update({
                        "node_id": parent_node_id,
                        "ip": "127.0.0.1",
                        "port": self.parent_runtime.state.service_port,
                        "broadcast_port": (
                            self.parent_runtime.state.broadcast_port
                        ),
                        "instance_id": parent_instance_id,
                        "started_at": self.parent_runtime.state.started_at,
                        "last_seen": time.time(),
                        "via": None,
                    })
                    peers[parent_node_id] = parent
                    peers.update(
                        self.parent_runtime.registry.virtual_node_topology()
                    )
                    send_json(connection, {
                        "type": "generation_parent_sync",
                        "session": True,
                        "peers": peers,
                    })
                    while True:
                        response = read_json_response_line(connection)
                        if response.get("type") == "generation_parent_event":
                            self._receive_generation_event(
                                response.get("envelope")
                            )
                            continue
                        if response.get("type") != "generation_parent_request":
                            break
                        request_id = response.get("request_id")
                        command = response.get("command")
                        if command == "topology_route_lookup":
                            routes = C2CNodeTransport(
                                self.parent_runtime,
                                self._startup_cancel.is_set,
                            )._topology_route_group(
                                response.get("target_identifier")
                            )
                            control_response = {
                                "type": "generation_parent_response",
                                "request_id": request_id,
                                "status": (
                                    "ok" if routes is not None
                                    else "unavailable"
                                ),
                                "routes": routes or [],
                                "complete": routes is not None,
                            }
                        else:
                            control_response = {
                                "type": "generation_parent_response",
                                "request_id": request_id,
                                "status": "unsupported",
                                "error": f"不支持的父层控制指令: {command}",
                            }
                        send_json(connection, control_response)
                    if (
                        response.get("type")
                        != "generation_parent_sync_ack"
                        or response.get("status") != "ok"
                        or response.get("instance_id") != self.instance_id
                    ):
                        break
                    runtime_info = response.get("runtime_info")
                    if isinstance(runtime_info, dict):
                        runtime_info = dict(runtime_info)
                        with self._connection_lock:
                            directory_changed = runtime_info.get(
                                "remote_services"
                            ) != self._runtime_info.get("remote_services")
                            execution_changed = any(
                                runtime_info.get(key)
                                != self._runtime_info.get(key)
                                for key in (
                                    "running_tasks",
                                    "run_started_at",
                                    "run_finished_at",
                                )
                            )
                            self._runtime_info = runtime_info
                        if execution_changed:
                            self._activity_changed()
                            on_change = self._on_change
                            if on_change is not None:
                                on_change(self)
                        if directory_changed:
                            logging.info(
                                "[Bridge目录] Generation 回传远端目录: "
                                "node_id=%s services=%s",
                                self.node_id,
                                len(runtime_info.get("remote_services") or {}),
                            )
                            self.parent_runtime.state.identity_changed.set()
                if self._startup_cancel.is_set():
                    return
                select.select([connection], [], [], 5)
        except (OSError, ConnectionError, TypeError, ValueError):
            pass
        with self._connection_lock:
            if self._attachment is not connection:
                return
            self._attachment = None
            self._status = "offline"
            self._unregister()
            self.parent_runtime.state.identity_changed.set()
            on_change = self._on_change
        if on_change is not None:
            on_change(self)

    def _receive_generation_event(self, envelope) -> None:
        event = (
            envelope.get("event") if isinstance(envelope, dict) else None
        )
        if (
            not isinstance(envelope, dict)
            or envelope.get("node_id") != self.node_id
            or envelope.get("sender_instance_id") != self.instance_id
            or not isinstance(event, dict)
        ):
            logging.warning(
                "[事件] 忽略来源身份无效的 Generation 事件: "
                "node_id=%s instance_id=%s",
                self.node_id,
                self.instance_id,
            )
            return
        try:
            self.parent_runtime.event_bus.receive(
                {
                    **envelope,
                    "sender_node_id": self.node_id,
                    "sender_instance_id": self.instance_id,
                },
                mark_received=False,
            )
        except (TypeError, ValueError):
            logging.warning(
                "[事件] 忽略格式无效的 Generation 事件: "
                "node_id=%s instance_id=%s",
                self.node_id,
                self.instance_id,
                exc_info=True,
            )

    def disconnect(self) -> None:
        with self._connection_lock:
            attachment = self._attachment
            self._attachment = None
            self._status = "offline"
            connections = tuple(self._connections)
            self._connections.clear()
            self._unregister()
        for connection in (*connections, attachment):
            if connection is None:
                continue
            try:
                connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            connection.close()
        self.parent_runtime.state.identity_changed.set()

    def get_extra_info(self):
        return dict(self.descriptor)

    def get_runtime_info(self):
        with self._connection_lock:
            runtime_info = dict(self._runtime_info)
        alive = self.process.is_alive()
        return {
            **self.descriptor,
            **runtime_info,
            "instance_id": self.instance_id,
            "business_pid": self.process.pid,
            "business_alive": alive,
            "business_online": self.is_online(),
            "business_status": self.status(),
            "connection_count": self.connection_count,
            "weight": self.descriptor.get("weight", "medium"),
            "dependent": list(self.descriptor.get("dependent", ())),
            "missing_dependencies": [],
            "dependency_ready": True,
            "c2c_capabilities": list(
                self.descriptor.get("c2c_capabilities", ())
            ),
        }

    def missing_dependencies(self):
        return []

    def open_connection(self):
        connection = socket.create_connection(("127.0.0.1", self.port), 5)
        client_handshake(connection, self.parent_runtime.state, 5)
        return connection

    def forward(self, upstream, message):
        if not self.is_online():
            raise BusinessGenerationUnavailable(self.node_id, self.status())
        downstream = self.open_connection()
        with self._connection_lock:
            if not self.is_online():
                downstream.close()
                raise BusinessGenerationUnavailable(
                    self.node_id, self.status()
                )
            self._connections.add(downstream)
        self._activity_changed()
        try:
            send_json(downstream, message)
            disconnected_side = _relay_until_disconnect(upstream, downstream)
        finally:
            with self._connection_lock:
                self._connections.discard(downstream)
            downstream.close()
            self._activity_changed()
        if disconnected_side == "left" and message.get("type") in {"run", "call"}:
            self.parent_runtime.operator_registry.resolve_executor(
                self.operator_name
            ).reclaim_disconnected_generation(self.instance_id, self)

    def request_shutdown(self) -> None:
        from adp_operator.c2c.socket_channel import read_json_response_line

        if not self.process.is_alive():
            return
        if not self.is_online():
            raise RuntimeError("业务 Generation 尚未上线")
        with self._connection_lock:
            self._status = "stopping"
            connection = self._attachment
        try:
            with self._attachment_io_lock:
                if (
                    connection is None
                    or self._attachment is not connection
                    or connection.fileno() < 0
                ):
                    raise RuntimeError("业务 Generation 控制连接已断开")
                previous_timeout = connection.gettimeout()
                connection.settimeout(5)
                send_json(connection, {
                    "type": "generation_shutdown",
                    "session": True,
                })
                try:
                    response = read_json_response_line(connection)
                finally:
                    connection.settimeout(previous_timeout)
            if (
                response.get("type") != "generation_shutdown_ack"
                or response.get("status") != "ok"
                or response.get("instance_id") != self.instance_id
            ):
                raise RuntimeError(
                    response.get("error", "业务 Generation 下线失败")
                )
        except Exception:
            with self._connection_lock:
                if self.process.is_alive():
                    self._status = "online"
            raise

    def stop(self, timeout=None, force=False):
        if force:
            self.terminate()
            return
        self.request_shutdown()
        self.process.join(timeout)
        if not self.process.is_alive():
            self.terminate()

    def terminate(self):
        with self._terminate_lock:
            if self._terminated:
                return
            self._terminated = True
            had_attachment = self._attachment is not None
            self.disconnect()
            if had_attachment and self.process.is_alive():
                self.process.join(2)
            if self.process.is_alive():
                self.process.terminate()
                self.process.join(5)
            if self.process.is_alive():
                self.process.kill()
                self.process.join()
            self._stop_startup_monitor()
            self.process.close()
            if self._staging is not None:
                self._staging.cleanup()

    def _stop_startup_monitor(self) -> None:
        self._startup_cancel.set()
        with self._connection_lock:
            connection = self._ready_connection
            self._ready_connection = None
            thread = self._startup_thread
        if connection is not None:
            connection.close()
        if thread is not None and thread is not threading.current_thread():
            thread.join(1)


class _RemoteOperatorClass:
    def __init__(self, descriptor):
        self.__name__ = descriptor["name"]
        self.weight = descriptor.get("weight", "medium")
        self.dependent = tuple(descriptor.get("dependent", ()))
        self.c2c_capabilities = tuple(
            descriptor.get("c2c_capabilities", ())
        )
        self.__bases__ = ()


def _business_process_main(
    config,
    node_id,
    instance_id,
    weight,
    parent_port,
    parent_node_id,
    parent_instance_id,
    parent_started_at,
    external_stop,
    ready,
):
    runtime = None
    controller = None
    try:
        from adp_operator.c2c.operator import C2COperatorBase
        from adp_operator.c2c.operator_executor import OperatorExecutor
        from adp_operator.c2c.operator_loader import load_operator
        from adp_operator.c2c.runtime import C2CNodeRuntime
        from adp_operator.c2c.node_context import C2CNodeContext
        from adp_operator.c2c.connection import C2CConnectionContext

        working_directory = Path(config["working_directory"])
        os.chdir(working_directory)
        package_path = config.get("generation_package_path")
        if isinstance(package_path, str) and Path(package_path).is_dir():
            sys.path.insert(0, package_path)
        operator_class = load_operator(config)
        if not issubclass(operator_class, C2COperatorBase):
            raise TypeError("业务类必须继承 C2COperatorBase")
        for field, value in config.get("generation_config", {}).items():
            setattr(operator_class, field, value)
        if weight is not None:
            operator_class.weight = weight
        operator_class.listen_udp = False
        operator_class.listen_tcp = True
        executor = OperatorExecutor(
            operator_class,
            node_id,
        )
        executor.operator_config = config
        executor.working_directory = working_directory
        def start_business_thread(
            runtime_self, target, *, args=(), kwargs=None,
            name=None, daemon=True,
        ):
            thread = threading.Thread(
                target=target,
                args=args,
                kwargs=kwargs or {},
                name=name,
                daemon=daemon,
            )
            runtime_self.threads.append(thread)
            thread.start()
            return thread

        local_runtime = type(
            "LocalBusinessRuntime",
            (C2CNodeRuntime,),
            {
                "operator_class": operator_class,
                "manage_liveness": False,
                "bind_host": "127.0.0.1",
                "start_thread": start_business_thread,
            },
        )
        runtime = local_runtime(node_id, "127.0.0.1", executor)
        runtime.runtime_layer = "generation"
        runtime.instance_id = instance_id
        runtime.state.instance_id = instance_id
        runtime.state.attach_parent(parent_node_id, parent_instance_id)
        runtime.state.active_operator_online_event.clear()
        runtime.state.active_operator_offline_event.set()
        runtime.start(blocking=False)
        runtime.registry.update_direct(parent_instance_id, {
            "node_id": parent_node_id,
            "ip": "127.0.0.1",
            "port": parent_port,
            "broadcast_port": None,
            "operator_name": None,
            "instance_id": parent_instance_id,
            "started_at": parent_started_at,
            # Generation 的父层由常驻控制连接管理生命周期，不是
            # 依靠 UDP announce 刷新的普通网络 peer。如果使用当前
            # 时间，该记录会在 TTL 后被删除，导致 Generation 中的
            # probe/event 失去唯一的父层出口。控制连接断开时
            # Generation 会整体终止，因此这里不参与普通 TTL。
            "last_seen": float("inf"),
        })
        parent_context = C2CConnectionContext(
            "127.0.0.1", parent_port, client=runtime,
        )
        executor.c2c_context = parent_context
        background_thread = None
        if (
            callable(getattr(operator_class, "bind_client", None))
            or callable(getattr(operator_class, "background", None))
        ):
            controller = operator_class()
            bind = getattr(controller, "bind_client", None)
            if callable(bind):
                bind(runtime)
            background = getattr(controller, "background", None)
            if callable(background):
                controller.bind_c2c(parent_context)
                background_thread = threading.Thread(
                    target=background, daemon=True
                )
            topology_route_lookup = getattr(
                controller, "topology_route_lookup", None
            )
            if callable(topology_route_lookup):
                executor.topology_route_lookup = topology_route_lookup
        if background_thread is not None:
            runtime.threads.append(background_thread)
            background_thread.start()
        descriptor = {
            key: value
            for key, value in executor.get_extra_info().items()
            if key not in {
                "tcp_neighbors",
                "bridge_neighbors",
                "bridge_observed_at",
            }
        }
        ready.send({
            "status": "ready",
            "port": runtime.state.service_port,
            "descriptor": descriptor,
        })
        ready.close()
        while not external_stop.wait(0.2):
            if runtime.stop_event.is_set():
                break
    except BaseException as error:
        try:
            ready.send({"status": "error", "error": repr(error)})
            ready.close()
        except (BrokenPipeError, EOFError, OSError):
            pass
    finally:
        if runtime is not None:
            try:
                runtime.stop()
            finally:
                close = getattr(controller, "close", None)
                if callable(close):
                    close()
