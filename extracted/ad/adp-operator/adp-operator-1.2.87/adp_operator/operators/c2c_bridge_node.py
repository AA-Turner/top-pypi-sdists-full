"""通过指定目标节点主动回连 C2C 网络的常驻桥接节点。"""

import argparse
import ipaddress
import json
import logging
import select
import socket
import shutil
import subprocess
import tempfile
import os
import threading
import sys
import time
import uuid
from pathlib import Path

from adp_operator.c2c.operator import PermanentOperator
from adp_operator.c2c.protocol import client_handshake, send_json
from adp_operator.c2c.reverse_connection import ReverseConnection, ReverseMultiplexer
from adp_operator.c2c.socket_channel import read_json_response_line, relay_sockets

HEARTBEAT_INTERVAL = 5
HEARTBEAT_TIMEOUT = 15
CONNECT_TIMEOUT = 3
HANDSHAKE_TIMEOUT = 5
DIRECT_PROBE_TIMEOUT = 5
JOIN_TIMEOUT = DIRECT_PROBE_TIMEOUT + 5
RECONNECT_DELAY = 2
RECOVERY_RETRY_DELAY = 60
RECOVERY_RETRY_LIMIT = 3
DIRECT_SYNC_INTERVAL = 10
PUBLIC_IP_PROBE_TIMEOUT = 2


class DirectBridgeTransport:
    """通过 Shadowsocks 隧道维持一条可并发复用的 Bridge 连接。"""

    def __init__(
        self,
        target: tuple[str, int],
        remote_ingress_port: int,
        method: str,
        password: str,
        state,
        registry,
        peer_id: str,
        instance_id: str,
        stop_event: threading.Event,
    ) -> None:
        self.target = target
        self.remote_ingress_port = remote_ingress_port
        self.state = state
        self.registry = registry
        self.peer_id = peer_id
        self.instance_id = instance_id
        self.stop_event = stop_event
        self.closed = threading.Event()
        self.directory = tempfile.TemporaryDirectory(prefix="c2c-direct-ss-")
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        probe.bind(("127.0.0.1", 0))
        self.local_port = probe.getsockname()[1]
        probe.close()
        config = Path(self.directory.name) / "tunnel.json"
        config.write_text(json.dumps({
            "method": method,
            "password": password,
            "timeout": 60,
            "server": target[0],
            "server_port": target[1],
        }), encoding="utf-8")
        os.chmod(config, 0o600)
        self.command = [
            "ss-tunnel", "-c", str(config), "-b", "127.0.0.1",
            "-l", str(self.local_port),
            "-L", f"127.0.0.1:{remote_ingress_port}",
        ]
        self.process = None
        self.process_lock = threading.Lock()
        self.transport = None
        self.transport_lock = threading.Lock()
        threading.Thread(target=self._supervise, daemon=True).start()

    def _supervise(self) -> None:
        while not self.stop_event.is_set() and not self.closed.is_set():
            try:
                process = subprocess.Popen(self.command)
            except OSError:
                logging.exception("[直连] 启动 ss-tunnel 失败: %s", self.target)
                if self.closed.wait(2):
                    return
                continue
            with self.process_lock:
                self.process = process
            while process.poll() is None:
                if self.stop_event.wait(1) or self.closed.is_set():
                    process.terminate()
                    break
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            with self.process_lock:
                if self.process is process:
                    self.process = None
            if not self.stop_event.is_set() and not self.closed.wait(2):
                logging.warning("[直连] ss-tunnel 已退出，准备重启: %s", self.target)

    def _open_direct_socket(self, timeout: float = 5) -> socket.socket:
        connection = socket.create_connection(
            ("127.0.0.1", self.local_port), timeout=timeout,
        )
        try:
            client_handshake(connection, self.state, timeout)
            return connection
        except Exception:
            connection.close()
            raise

    def _current_transport(self) -> ReverseConnection:
        with self.transport_lock:
            transport = self.transport
        if transport is None:
            raise ConnectionError("Bridge direct 复用连接尚未建立")
        return transport

    def open_socket(self, timeout: float = 5) -> socket.socket:
        del timeout
        return self._current_transport().open_socket()

    def open_stream(self) -> socket.socket:
        return self._current_transport().open_stream()

    def open_channel(self, message: dict) -> socket.socket:
        return self._current_transport().open_channel(message)

    def probe(self, token: str, expected_node_id: str) -> None:
        deadline = time.monotonic() + DIRECT_PROBE_TIMEOUT
        last_error = None
        while time.monotonic() < deadline and not self.stop_event.is_set():
            try:
                with self._open_direct_socket(timeout=0.5) as connection:
                    send_json(connection, {
                        "type": "bridge_direct_probe",
                        "token": token,
                    })
                    response = read_json_response_line(connection)
                if (
                    response.get("type") != "bridge_direct_probe_ack"
                    or response.get("status") != "ok"
                    or response.get("token") != token
                    or response.get("node_id") != expected_node_id
                ):
                    raise ConnectionError("Bridge 直连探测响应无效")
                return
            except (ConnectionError, OSError, ValueError) as error:
                last_error = error
                self.stop_event.wait(0.1)
        raise ConnectionError(f"无法通过 Shadowsocks 回连 Bridge: {last_error}")

    def start(self) -> None:
        threading.Thread(target=self._session_loop, daemon=True).start()
        threading.Thread(target=self._sync_loop, daemon=True).start()
        threading.Thread(target=self._close_on_stop, daemon=True).start()

    def _session_loop(self) -> None:
        while not self.stop_event.is_set() and not self.closed.is_set():
            connection = None
            transport = None
            try:
                connection = self._open_direct_socket()
                send_json(connection, {
                    "type": "join",
                    "session": True,
                    "connection_mode": "direct",
                    "node_id": self.state.identity()[0],
                    "instance_id": self.state.identity()[1],
                    "parent_node_id": self.state.parent_node_id,
                    "parent_instance_id": self.state.parent_instance_id,
                    "operator_name": "C2CBridgeNode",
                    "service_port": self.state.service_port,
                    "services": self.registry.bridge_export_catalog(),
                })
                response = read_json_response_line(connection)
                if (
                    response.get("type") != "join_ack"
                    or response.get("connection_mode") != "direct"
                ):
                    raise ConnectionError(
                        response.get("error", "Bridge direct join 失败")
                    )
                transport = ReverseConnection(
                    connection,
                    self.state.service_port,
                    {"instance_id": self.instance_id},
                    dial=self._open_direct_socket,
                )
                with self.transport_lock:
                    if self.closed.is_set():
                        transport.close()
                        return
                    self.transport = transport
                logging.info("[直连] Bridge 复用连接已建立: %s", self.peer_id)

                def heartbeat() -> None:
                    while (
                        not self.stop_event.wait(HEARTBEAT_INTERVAL)
                        and not self.closed.is_set()
                    ):
                        with self.transport_lock:
                            if self.transport is not transport:
                                return
                        try:
                            transport.send({
                                "type": "heartbeat",
                                "services": self.registry.bridge_export_catalog(),
                            })
                        except (ConnectionError, OSError):
                            return

                threading.Thread(target=heartbeat, daemon=True).start()
                transport.serve()
            except (ConnectionError, OSError, RuntimeError, ValueError) as error:
                if not self.closed.is_set() and not self.stop_event.is_set():
                    logging.warning("[直连] Bridge 复用连接断开: %s", error)
            finally:
                with self.transport_lock:
                    if self.transport is transport:
                        self.transport = None
                if transport is not None:
                    transport.close()
                elif connection is not None:
                    connection.close()
            if not self.closed.wait(RECONNECT_DELAY):
                logging.info("[直连] 正在重建 Bridge 复用连接: %s", self.peer_id)

    def _sync_loop(self) -> None:
        while not self.stop_event.wait(DIRECT_SYNC_INTERVAL) and not self.closed.is_set():
            try:
                with self.open_socket() as connection:
                    send_json(connection, {
                        "type": "bridge_sync",
                        "node_id": self.state.identity()[0],
                        "instance_id": self.state.identity()[1],
                        "services": self.registry.bridge_export_catalog(),
                    })
                    response = read_json_response_line(connection)
                if response.get("type") != "bridge_sync_ack" or response.get("status") != "ok":
                    raise ConnectionError(response.get("error", "Bridge 目录同步失败"))
                self.registry.update_bridge_catalog(
                    self.peer_id, response.get("services")
                )
            except (ConnectionError, OSError, ValueError):
                logging.warning("[直连] Bridge 目录同步失败: %s", self.peer_id)

    def _close_on_stop(self) -> None:
        self.stop_event.wait()
        self.registry.unregister_reverse(self.peer_id, self)
        self.close()

    def close(self) -> None:
        if self.closed.is_set():
            return
        self.closed.set()
        with self.transport_lock:
            transport = self.transport
            self.transport = None
        if transport is not None:
            transport.close()
        with self.process_lock:
            process = self.process
        if process is not None and process.poll() is None:
            process.terminate()
        self.directory.cleanup()


class C2CBridgeNode(PermanentOperator):
    c2c_capabilities = ("bridge", "full_topology")
    generation_config_fields = ("target",)
    target = None
    ss_local_port = 16000
    ss_port = 8388
    ingress_port = 16001
    ss_method = "aes-256-gcm"
    ss_password = "c2c-bridge-default-v1"

    def bind_client(self, client) -> None:
        self._check_ss_commands()
        self._start_thread = client.start_thread
        self._runtime = client
        self._virtual_bridge_instances = set()
        self._virtual_bridge_by_peer = {}
        client.operator_class.target = self.target
        client.registry.add_listener(self._on_bridge_peer_change)
        for peer_id, peer in client.registry.active().items():
            self._on_bridge_peer_change(peer_id, peer, None)

    def _register_virtual_bridge(self, peer_id: str, peer: dict) -> None:
        instance_id = peer.get("parent_instance_id")
        if not instance_id:
            return
        previous_instance_id = self._virtual_bridge_by_peer.get(peer_id)
        if previous_instance_id and previous_instance_id != instance_id:
            self._unregister_virtual_bridge(
                peer_id, previous_instance_id
            )
        registered = instance_id in self._virtual_bridge_instances
        parent_info = peer.get("parent_info")
        virtual_node = {
            **(parent_info if isinstance(parent_info, dict) else {}),
            **peer,
            "node_id": peer.get("parent_node_id") or peer_id,
            "instance_id": instance_id,
            "operator_name": "C2CBridgeNode",
            "virtual_relation": "bridge",
        }
        virtual_node.pop("parent_info", None)
        virtual_node.pop("internal_parent", None)
        self._runtime.register_virtual_node(virtual_node)
        self._virtual_bridge_by_peer[peer_id] = instance_id
        self._virtual_bridge_instances.add(instance_id)
        if not registered:
            logging.info(
                "[桥接] 已向父层注册虚拟节点: %s (instance_id=%s)",
                virtual_node["node_id"],
                instance_id,
            )

    def _unregister_virtual_bridge(
        self,
        peer_id: str,
        instance_id: str | None = None,
    ) -> None:
        registered_instance_id = self._virtual_bridge_by_peer.pop(peer_id, None)
        instance_id = registered_instance_id or instance_id
        if not instance_id or instance_id not in self._virtual_bridge_instances:
            return
        if instance_id in self._virtual_bridge_by_peer.values():
            return
        self._runtime.unregister_virtual_node(instance_id)
        self._virtual_bridge_instances.discard(instance_id)
        logging.info(
            "[桥接] 已从父层注销虚拟节点: instance_id=%s",
            instance_id,
        )

    def _on_bridge_peer_change(
        self,
        peer_id: str,
        peer: dict,
        previous: dict | None,
        reason: str | None = None,
    ) -> None:
        candidate = peer or previous
        if (
            candidate
            and not candidate.get("internal_parent")
            and not candidate.get("reverse")
            and not candidate.get("bridge_gateway")
            and candidate.get("scope") != "remote_service"
        ):
            self._publish_local_peer_change(peer, previous, reason)
        if (
            not candidate
            or candidate.get("operator_name") != "C2CBridgeNode"
            or candidate.get("internal_parent")
            or not (
                candidate.get("reverse")
                or candidate.get("bridge_gateway")
            )
        ):
            return
        if peer:
            try:
                self._register_virtual_bridge(peer_id, peer)
            except (ConnectionError, OSError, RuntimeError, ValueError) as error:
                logging.warning("[桥接] 向父层注册虚拟节点失败: %s", error)
            return
        try:
            self._unregister_virtual_bridge(
                peer_id,
                candidate.get("parent_instance_id")
            )
        except (ConnectionError, OSError, RuntimeError, ValueError) as error:
            logging.warning("[桥接] 向父层注销虚拟节点失败: %s", error)

    def _publish_local_peer_change(
        self,
        peer: dict,
        previous: dict | None,
        reason: str | None,
    ) -> None:
        current_instance_id = peer.get("instance_id")
        previous_instance_id = (previous or {}).get("instance_id")
        if peer:
            event_type = (
                "node_discovered"
                if previous_instance_id != current_instance_id
                else "node_updated"
            )
            self._runtime.event_bus.publish({
                "type": event_type,
                "node": {**peer, "status": "online"},
            })
        elif previous_instance_id:
            self._runtime.event_bus.publish({
                "type": "node_removed",
                "node": {
                    **(previous or {}),
                    "status": "offline",
                    "reason": reason,
                },
            })

        previous_observers = set(
            (previous or {}).get("observer_instances") or ()
        )
        current_observers = set(peer.get("observer_instances") or ())
        source = peer or previous or {}
        for action, instance_ids in (
            ("disconnected", previous_observers - current_observers),
            ("connected", current_observers),
        ):
            for instance_id in sorted(instance_ids):
                target = self._runtime.registry.get(instance_id)
                if target is None:
                    continue
                self._runtime.event_bus.publish({
                    "type": "observer_edge_changed",
                    "action": action,
                    "generation": source.get("observer_generation", 0),
                    "source": source,
                    "target": target,
                    "observed_at": time.time(),
                })

    def _check_ss_commands(self) -> None:
        required = ["ss-server", "ss-tunnel"]
        missing = [name for name in required if shutil.which(name) is None]
        if missing:
            raise SystemExit(
                "C2CBridgeNode 无法启动：未找到 " + ", ".join(missing)
                + "。请安装 shadowsocks-libev 并确保命令在 PATH 中。"
                + " Debian/Ubuntu 可执行：apt-get update && apt-get install -y shadowsocks-libev"
            )

    def background(self) -> None:
        self.run()

    @staticmethod
    def get_desc(lang: str = "zh") -> str:
        if lang == "en":
            return "Bridge C2C networks through a startup-selected direct or reverse connection."
        return "启动时探测并选择正向或反向连接，桥接 C2C 网络。"

    def open_socket(self) -> socket.socket:
        if getattr(self, "mode", None) == "direct":
            return self.open_stream()
        if self.multiplexer is None:
            raise ConnectionError("反向连接尚未建立")
        return self.multiplexer.open_socket()

    def open_stream(self) -> socket.socket:
        connection = self._dial(5)
        try:
            client_handshake(connection, self.c2c.client.state, 5)
            return connection
        except Exception:
            connection.close()
            raise

    def open_channel(self, message: dict) -> socket.socket:
        connection = self.open_stream()
        try:
            send_json(connection, message)
            response = read_json_response_line(connection)
            if response.get("type") != "channel_ack" or response.get("status") != "ok":
                raise ConnectionError(response.get("error", "通道建立失败"))
            return connection
        except Exception:
            connection.close()
            raise

    def _dial(self, timeout=5):
        endpoint = ("127.0.0.1", self.ss_local_port)
        return socket.create_connection(endpoint, timeout=timeout)

    def _detect_public_ipv4(self) -> str | None:
        token = uuid.uuid4().hex
        request = json.dumps({
            "type": "bridge_ip_probe",
            "token": token,
        }).encode("utf-8")
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.settimeout(PUBLIC_IP_PROBE_TIMEOUT)
        try:
            probe.sendto(request, self.target)
            payload, address = probe.recvfrom(1024)
            response = json.loads(payload)
            if (
                address != self.target
                or response.get("type") != "bridge_ip_probe_ack"
                or response.get("token") != token
            ):
                raise ValueError("公网 IPv4 探测响应无效")
            host = response.get("host")
            ipaddress.IPv4Address(host)
            logging.info("[桥接] 目标 Bridge 观察到本机公网 IPv4: %s", host)
            return host
        except (OSError, ValueError, json.JSONDecodeError) as error:
            logging.info(
                "[桥接] 目标 Bridge 未返回公网 IPv4，本次启动固定使用 reverse: %s",
                error,
            )
            return None
        finally:
            probe.close()

    def _supervise_ss(self, command) -> None:
        """SS only owns encryption; bridge join/reverse protocols stay separate."""
        while not self.stop_event.is_set():
            try:
                process = subprocess.Popen(command)
            except OSError:
                logging.exception("[SS] 启动失败: %s", command[0])
                self.stop_event.wait(5)
                continue
            try:
                while process.poll() is None and not self.stop_event.wait(1):
                    pass
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
            if not self.stop_event.is_set():
                logging.warning("[SS] %s 已退出，准备重启", command[0])
                self.stop_event.wait(5)

    def _serve_ingress(self, server) -> None:
        def forward(connection):
            upstream = None
            try:
                logging.info("[桥接入口] 隧道请求已到达 127.0.0.1:%s，转发到本地 C2C :%s",
                             self.ingress_port, self.c2c.client.state.service_port)
                upstream = socket.create_connection(
                    ("127.0.0.1", self.c2c.client.state.service_port), timeout=5,
                )
                upstream.settimeout(None)
                relay_sockets(connection, upstream)
            except OSError:
                logging.exception("[桥接入口] 转发到本地 C2C 失败")
            finally:
                connection.close()
                if upstream is not None:
                    upstream.close()
        while not self.stop_event.is_set():
            try:
                connection, _ = server.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            self._start_thread(target=forward, args=(connection,))

    def _serve_ip_reflector(self, server) -> None:
        while not self.stop_event.is_set():
            try:
                payload, address = server.recvfrom(1024)
                message = json.loads(payload)
                if (
                    message.get("type") != "bridge_ip_probe"
                    or not isinstance(message.get("token"), str)
                    or not message["token"]
                ):
                    continue
                response = json.dumps({
                    "type": "bridge_ip_probe_ack",
                    "token": message["token"],
                    "host": address[0],
                }).encode("utf-8")
                server.sendto(response, address)
            except socket.timeout:
                continue
            except (OSError, ValueError, json.JSONDecodeError):
                if self.stop_event.is_set():
                    return

    def run(self) -> None:
        self._check_ss_commands()
        workers = []
        directory = tempfile.TemporaryDirectory(prefix="c2c-ss-")
        ingress = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        ingress.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            ingress.bind(("127.0.0.1", self.ingress_port))
            ingress.listen()
            ingress.settimeout(1)
            logging.info("[桥接入口] 127.0.0.1:%s → C2C 127.0.0.1:%s；SS 公网入口 :%s",
                         self.ingress_port, self.c2c.client.state.service_port, self.ss_port)
        except Exception:
            ingress.close()
            directory.cleanup()
            raise
        worker = self._start_thread(target=self._serve_ingress, args=(ingress,))
        workers.append(worker)
        reflector = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            reflector.bind(("0.0.0.0", self.ss_port))
            reflector.settimeout(1)
        except OSError as error:
            reflector.close()
            reflector = None
            logging.warning(
                "[桥接] 无法监听公网地址探测 UDP :%s，其他 Bridge 将使用 reverse: %s",
                self.ss_port,
                error,
            )
        if reflector is not None:
            worker = self._start_thread(
                target=self._serve_ip_reflector,
                args=(reflector,),
            )
            workers.append(worker)
        common = {"method": self.ss_method, "password": self.ss_password, "timeout": 60}
        server_config = Path(directory.name) / "server.json"
        server_config.write_text(json.dumps({**common, "server": "0.0.0.0", "server_port": self.ss_port}), encoding="utf-8")
        os.chmod(server_config, 0o600)
        commands = [["ss-server", "-c", str(server_config)]]
        if self.target:
            tunnel_config = Path(directory.name) / "tunnel.json"
            tunnel_config.write_text(json.dumps({**common, "server": self.target[0], "server_port": self.target[1]}), encoding="utf-8")
            os.chmod(tunnel_config, 0o600)
            commands.append([
                "ss-tunnel", "-c", str(tunnel_config), "-b", "127.0.0.1",
                "-l", str(self.ss_local_port), "-L", f"127.0.0.1:{self.ingress_port}",
            ])
        for command in commands:
            worker = self._start_thread(
                target=self._supervise_ss, args=(command,)
            )
            workers.append(worker)
        try:
            if self.target is None:
                logging.info("[桥接] 被动监听模式，等待其他 Bridge 接入")
                self.stop_event.wait()
            else:
                connection = None
                deadline = time.monotonic() + 5
                last_error = None
                while not self.stop_event.is_set() and time.monotonic() < deadline:
                    try:
                        connection = self._dial(0.2)
                        break
                    except OSError as error:
                        last_error = error
                        self.stop_event.wait(0.05)
                if connection is None:
                    if self.stop_event.is_set():
                        return
                    raise RuntimeError(
                        f"ss-tunnel 未在 5 秒内监听 127.0.0.1:{self.ss_local_port}"
                    ) from last_error
                self._run_bridge(connection)
        finally:
            self.stop_event.set()
            ingress.close()
            if reflector is not None:
                reflector.close()
            for worker in workers:
                worker.join()
            directory.cleanup()

    def _run_bridge(self, initial_connection=None) -> None:
        self.host, self.port = self.target
        self.connection = None
        self.multiplexer = None
        self.gateway_node_id = None
        self.mode = None
        recovering = False
        recovery_failures = 0
        while not self.c2c.client.stop_event.is_set():
            started = time.monotonic()
            stage = "连接本地加密隧道"
            joined_this_connection = False
            error = None
            try:
                connection = initial_connection or self._dial(CONNECT_TIMEOUT)
                initial_connection = None
                self.connection = connection
                stage = "通过 SS 等待远端 C2C 握手"
                gateway = client_handshake(connection, self.c2c.client.state, HANDSHAKE_TIMEOUT)
                self.multiplexer = ReverseMultiplexer(
                    connection, self.c2c.client.state.service_port, gateway, dial=self._dial
                )
                public_host = self._detect_public_ipv4()
                join = {
                    "type": "join",
                    "node_id": self.c2c.client.node_id,
                    "instance_id": self.c2c.client.instance_id,
                    "parent_node_id": self.c2c.client.state.parent_node_id,
                    "parent_instance_id": self.c2c.client.state.parent_instance_id,
                    "operator_name": (
                        self.c2c.client.operator_registry.operator_name
                    ),
                    "service_port": self.c2c.client.state.service_port,
                    "services": self.c2c.client.registry.bridge_export_catalog(),
                    "parent_info": self.c2c.client.registry.get(
                        self.c2c.client.state.parent_instance_id
                    ),
                }
                if public_host is not None:
                    logging.info(
                        "[桥接] 启动直连探测，回连候选为 %s:%s",
                        public_host,
                        self.ss_port,
                    )
                    join["direct_probe"] = {
                        "host": public_host,
                        "port": self.ss_port,
                        "ingress_port": self.ingress_port,
                        "token": uuid.uuid4().hex,
                    }
                join.update(
                    self.c2c.client.operator_registry.get_runtime_info()
                )
                join["operator_info"] = (
                    self.c2c.client.operator_registry.get_extra_info()
                )
                self._send(join)
                stage = "等待 join_ack / 维护反向连接"
                selected_mode = self._read_loop()
                if selected_mode == "direct":
                    self.close()
                    logging.info(
                        "[桥接] 启动探测选择 direct，等待对端回连建立复用连接 %s",
                        self.gateway_node_id,
                    )
                    self.stop_event.wait()
                    return
                error = ConnectionError("反向连接已断开")
            except (ConnectionError, OSError, ValueError) as caught:
                error = caught
            finally:
                joined_this_connection = self.gateway_node_id is not None
                if self.gateway_node_id is not None:
                    self.c2c.client.registry.unregister_reverse(self.gateway_node_id, self)
                    self.gateway_node_id = None
                self.close()
            if self.c2c.client.stop_event.is_set():
                return
            if joined_this_connection:
                recovering = True
                recovery_failures = 0
                logging.warning(
                    "[桥接] 已建立的连接断开：%s；%ss 后开始第 1/%s 次恢复",
                    error, RECOVERY_RETRY_DELAY, RECOVERY_RETRY_LIMIT,
                )
                delay = RECOVERY_RETRY_DELAY
            elif recovering:
                recovery_failures += 1
                if recovery_failures >= RECOVERY_RETRY_LIMIT:
                    logging.error(
                        "[桥接] 连续 %s 次恢复失败，停止节点；最后阶段=%s，错误=%s",
                        RECOVERY_RETRY_LIMIT, stage, error,
                    )
                    self.stop_event.set()
                    return
                logging.warning(
                    "[桥接] 第 %s/%s 次恢复失败，阶段=%s，错误=%s；%ss 后重试",
                    recovery_failures, RECOVERY_RETRY_LIMIT, stage, error,
                    RECOVERY_RETRY_DELAY,
                )
                delay = RECOVERY_RETRY_DELAY
            else:
                logging.warning(
                    "[反向连接] %s:%s 阶段=%s 耗时=%.1fs：%s；%ss 后重试",
                    self.host, self.port, stage, time.monotonic() - started,
                    error, RECONNECT_DELAY,
                )
                delay = RECONNECT_DELAY
            self.c2c.client.stop_event.wait(delay)

    def _read_loop(self) -> str:
        buffer = bytearray()
        next_heartbeat = time.monotonic() + HEARTBEAT_INTERVAL
        last_received = time.monotonic()
        join_deadline = last_received + JOIN_TIMEOUT
        while not self.c2c.client.stop_event.is_set():
            now = time.monotonic()
            try:
                readable, _, _ = select.select(
                    [self.connection], [], [], max(0, min(
                        next_heartbeat, join_deadline if self.gateway_node_id is None else next_heartbeat,
                    ) - now)
                )
            except OSError:
                if self.c2c.client.stop_event.is_set():
                    return
                raise
            if readable:
                try:
                    chunk = self.connection.recv(65536)
                except OSError:
                    if self.c2c.client.stop_event.is_set():
                        return
                    raise
                if not chunk:
                    return
                last_received = time.monotonic()
                buffer.extend(chunk)
                while b"\n" in buffer:
                    line, _, buffer = buffer.partition(b"\n")
                    if not line:
                        continue
                    message = json.loads(line)
                    if message["type"] == "join_ack":
                        self._register_gateway(message)
                        if self.mode == "direct":
                            return "direct"
                        continue
                    if message["type"] == "heartbeat_ack":
                        self.c2c.client.registry.update_bridge_catalog(
                            self.gateway_node_id, message.get("services")
                        )
                        continue
                    self.multiplexer.handle_message(message)
            now = time.monotonic()
            if self.gateway_node_id is None and now >= join_deadline:
                raise TimeoutError("C2C 握手已通过，但未收到 join_ack")
            if now - last_received >= HEARTBEAT_TIMEOUT:
                raise ConnectionError("反向连接心跳超时")
            if now >= next_heartbeat:
                self._send({
                    "type": "heartbeat",
                    "services": self.c2c.client.registry.bridge_export_catalog(),
                })
                next_heartbeat = now + HEARTBEAT_INTERVAL
        return self.mode or "reverse"

    def _register_gateway(self, message: dict) -> None:
        gateway_node_id = message["node_id"]
        self.mode = message.get("connection_mode", "reverse")
        peer = {
            "ip": self.host,
            "port": message["service_port"],
            "broadcast_port": 0,
            "operator_name": message.get("operator_name"),
            "instance_id": message.get("instance_id"),
            "last_seen": float("inf"),
            "reverse": self.mode == "reverse",
            "bridge_gateway": self.mode == "direct",
            "via": None,
        }
        for field in ("parent_node_id", "parent_instance_id"):
            if message.get(field):
                peer[field] = message[field]
        if isinstance(message.get("parent_info"), dict):
            peer["parent_info"] = message["parent_info"]
        if "channels" in message:
            peer["channels"] = message["channels"]
        if self.mode == "reverse":
            self.c2c.client.registry.register_reverse(gateway_node_id, self, peer)
        try:
            self._register_virtual_bridge(gateway_node_id, peer)
        except (ConnectionError, OSError, RuntimeError, ValueError) as error:
            logging.warning("[桥接] 向父层注册虚拟节点失败: %s", error)
        self.c2c.client.registry.update_bridge_catalog(
            gateway_node_id, message.get("services")
        )
        self.gateway_node_id = gateway_node_id
        logging.info("[反向连接] 已接入 %s @ %s:%s", gateway_node_id, self.host, self.port)

    def _send(self, message: dict) -> None:
        if self.multiplexer is None:
            raise ConnectionError("反向连接尚未建立")
        self.multiplexer.send(message)

    def close(self) -> None:
        if getattr(self, "multiplexer", None) is not None:
            self.multiplexer.close()
            self.multiplexer = None
        if getattr(self, "connection", None) is not None:
            self.connection.close()
            self.connection = None


if __name__ == "__main__":
    from adp_operator import serve

    parser = argparse.ArgumentParser(description="C2C 桥接节点")
    parser.add_argument("--target", metavar="IP[:PORT]")
    parser.add_argument("--name", "--node-id", dest="name", help="网络入口名称，默认 C2CBridgeNode_<UUID>")
    args, remaining = parser.parse_known_args(sys.argv[1:])
    if args.name is not None and (not args.name.strip() or args.name.startswith("__")):
        parser.error("--name 必须是非空名称，且不能以 __ 开头")
    node_id = args.name.strip() if args.name is not None else f"C2CBridgeNode_{uuid.uuid4().hex}"
    host, separator, port_text = (args.target or "127.0.0.1:8388").partition(":")
    try:
        ipaddress.IPv4Address(host)
        port = int(port_text) if separator else 8388
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        parser.error("--target 必须是 IPv4 地址或 IPv4:端口")
    C2CBridgeNode.target = (host, port) if args.target else None
    serve(
        C2CBridgeNode,
        ["--node-id", node_id, *remaining],
        weight="high",
    )
