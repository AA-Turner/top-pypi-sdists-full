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
from adp_operator.c2c.reverse_connection import ReverseMultiplexer
from adp_operator.c2c.socket_channel import read_json_response_line, relay_sockets

HEARTBEAT_INTERVAL = 5
HEARTBEAT_TIMEOUT = 15
CONNECT_TIMEOUT = 3
HANDSHAKE_TIMEOUT = 5
JOIN_TIMEOUT = 10
RECONNECT_DELAY = 2
RECOVERY_RETRY_DELAY = 60
RECOVERY_RETRY_LIMIT = 3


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
        entry_instance_id = peer.get("instance_id")
        if not isinstance(entry_instance_id, str) or not entry_instance_id:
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
            "entry_instance_id": entry_instance_id,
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
            return "Bridge C2C networks through persistent bidirectional connections."
        return "通过长期双向连接桥接 C2C 网络。"

    def open_socket(self) -> socket.socket:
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

    def has_stream(self, token: str) -> bool:
        return self.multiplexer is not None and self.multiplexer.has_stream(token)

    def accept_stream(self, token: str, connection: socket.socket) -> None:
        self.multiplexer.accept_stream(token, connection)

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
                join = {
                    "type": "join",
                    "session": True,
                    "connection_mode": "direct",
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
                join.update(
                    self.c2c.client.operator_registry.get_runtime_info()
                )
                join["operator_info"] = (
                    self.c2c.client.operator_registry.get_extra_info()
                )
                self._send(join)
                stage = "等待 join_ack / 维护反向连接"
                self._read_loop()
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
        connection = self.connection
        multiplexer = self.multiplexer
        buffer = bytearray()
        next_heartbeat = time.monotonic() + HEARTBEAT_INTERVAL
        last_received = time.monotonic()
        join_deadline = last_received + JOIN_TIMEOUT
        while not self.c2c.client.stop_event.is_set():
            now = time.monotonic()
            try:
                readable, _, _ = select.select(
                    [connection], [], [], max(0, min(
                        next_heartbeat, join_deadline if self.gateway_node_id is None else next_heartbeat,
                    ) - now)
                )
            except OSError:
                if self.c2c.client.stop_event.is_set():
                    return
                raise
            if readable:
                try:
                    chunk = connection.recv(65536)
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
                        continue
                    if message["type"] == "heartbeat_ack":
                        self.c2c.client.registry.update_bridge_catalog(
                            self.gateway_node_id, message.get("services")
                        )
                        continue
                    multiplexer.handle_message(message)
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
        gateway_node_id = message["instance_id"]
        self.mode = message.get("connection_mode", "reverse")
        peer = {
            "node_id": message["node_id"],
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
        self.c2c.client.registry.register_reverse(gateway_node_id, self, peer)
        try:
            self._register_virtual_bridge(gateway_node_id, peer)
        except (ConnectionError, OSError, RuntimeError, ValueError) as error:
            logging.warning("[桥接] 向父层注册虚拟节点失败: %s", error)
        self.c2c.client.registry.update_bridge_catalog(
            gateway_node_id, message.get("services")
        )
        self.gateway_node_id = gateway_node_id
        logging.info("[桥接] 通道已接入: mode=%s peer_instance_id=%s @ %s:%s", self.mode, gateway_node_id, self.host, self.port)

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
