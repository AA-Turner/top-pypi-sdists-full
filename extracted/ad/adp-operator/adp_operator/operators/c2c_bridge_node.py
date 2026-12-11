"""通过指定目标节点主动回连 C2C 网络的常驻桥接节点。"""

import argparse
import ipaddress
import json
import logging
import os
import re
import select
import socket
import ssl
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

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
TLS_SERVER_NAME = "c2c-bridge"
TLS_CERTIFICATE_LIFETIME_DAYS = 3650
DEFAULT_DATA_LANES = 4
MAX_DATA_LANES = 8
DATA_LANE_RECONNECT_DELAY = 1


def parse_bridge_target(value: str) -> tuple[str, int]:
    host, separator, port_text = value.partition(":")
    try:
        port = int(port_text) if separator else 8388
        if not 1 <= port <= 65535:
            raise ValueError
        try:
            ipaddress.IPv4Address(host)
        except ValueError:
            ascii_host = host.removesuffix(".").encode("idna").decode("ascii")
            labels = ascii_host.split(".")
            if (
                not host
                or len(ascii_host) > 253
                or not all(
                    1 <= len(label) <= 63
                    and re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?", label)
                    for label in labels
                )
            ):
                raise ValueError
    except (UnicodeError, ValueError) as error:
        raise ValueError("--target 必须是 IPv4 地址或域名，可附加 :端口") from error
    return host, port


class C2CBridgeNode(PermanentOperator):
    c2c_capabilities = ("bridge", "full_topology")
    generation_config_fields = ("target",)
    target = None
    tls_port = 8388

    def bind_client(self, client) -> None:
        self._check_tls_support()
        self.data_lane_count = self._configured_data_lane_count()
        self._tls_client_context = self._create_client_tls_context()
        self._tls_server_context = self._create_server_tls_context()
        self._start_thread = client.start_thread
        self._runtime = client
        self._virtual_bridge_instances = set()
        self._virtual_bridge_by_peer = {}
        client.operator_class.target = self.target
        client.registry.add_listener(self._on_bridge_peer_change)
        for peer_id, peer in client.registry.active().items():
            self._on_bridge_peer_change(peer_id, peer, None)

    @staticmethod
    def _configured_data_lane_count() -> int:
        configured = os.getenv(
            "C2C_BRIDGE_DATA_LANES", str(DEFAULT_DATA_LANES)
        )
        try:
            count = int(configured)
        except ValueError as error:
            raise SystemExit("C2C_BRIDGE_DATA_LANES 必须是整数") from error
        if not 1 <= count <= MAX_DATA_LANES:
            raise SystemExit(
                "C2C_BRIDGE_DATA_LANES 必须位于 1 到 %s 之间"
                % MAX_DATA_LANES
            )
        return count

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
            or candidate.get("instance_id")
            == self._runtime.state.parent_instance_id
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

    @property
    def tls_directory(self) -> Path:
        configured = os.getenv("C2C_BRIDGE_TLS_DIR")
        if configured:
            return Path(configured).expanduser()
        return Path.home() / ".config" / "adp_operator" / "bridge-tls"

    def _check_tls_support(self) -> None:
        if not getattr(ssl, "HAS_TLSv1_3", False):
            raise SystemExit("C2CBridgeNode 需要 OpenSSL TLS 1.3 支持")
        directory = self.tls_directory
        if not directory.is_absolute():
            raise SystemExit("C2C_BRIDGE_TLS_DIR 必须是绝对路径")
        try:
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        except OSError as error:
            raise SystemExit(
                f"C2CBridgeNode 无法创建或访问 TLS 证书目录 {directory}: {error}"
            ) from error
        certificate = directory / "bridge_cert.pem"
        key = directory / "bridge_key.pem"
        if certificate.exists() != key.exists():
            raise SystemExit(
                "C2CBridgeNode 本地 TLS 身份文件不完整，请同时删除后重启: "
                f"{certificate}, {key}"
            )
        if not certificate.exists():
            self._generate_tls_identity(certificate, key)
        if os.name == "posix" and key.stat().st_mode & 0o077:
            raise SystemExit(f"Bridge 私钥只能由运行用户读取: {key}")

    @staticmethod
    def _generate_tls_identity(certificate: Path, key: Path) -> None:
        private_key = ec.generate_private_key(ec.SECP256R1())
        now = datetime.now(timezone.utc)
        subject = x509.Name([
            x509.NameAttribute(NameOID.COMMON_NAME, TLS_SERVER_NAME),
        ])
        certificate_data = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(subject)
            .public_key(private_key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5))
            .not_valid_after(
                now + timedelta(days=TLS_CERTIFICATE_LIFETIME_DAYS)
            )
            .add_extension(
                x509.SubjectAlternativeName([x509.DNSName(TLS_SERVER_NAME)]),
                critical=False,
            )
            .sign(private_key, hashes.SHA256())
        )
        key.write_bytes(private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ))
        key.chmod(0o600)
        certificate.write_bytes(certificate_data.public_bytes(
            serialization.Encoding.PEM
        ))
        certificate.chmod(0o644)
        logging.info("[桥接入口] 已自动生成本地 TLS 加密身份: %s", certificate)

    def _create_tls_context(self, protocol: int) -> ssl.SSLContext:
        directory = self.tls_directory
        context = ssl.SSLContext(protocol)
        context.minimum_version = ssl.TLSVersion.TLSv1_3
        context.maximum_version = ssl.TLSVersion.TLSv1_3
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        if protocol == ssl.PROTOCOL_TLS_SERVER:
            context.load_cert_chain(
                certfile=str(directory / "bridge_cert.pem"),
                keyfile=str(directory / "bridge_key.pem"),
            )
        return context

    def _create_client_tls_context(self) -> ssl.SSLContext:
        return self._create_tls_context(ssl.PROTOCOL_TLS_CLIENT)

    def _create_server_tls_context(self) -> ssl.SSLContext:
        return self._create_tls_context(ssl.PROTOCOL_TLS_SERVER)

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

    def open_stream(self, *, lane_index=None) -> socket.socket:
        if self.multiplexer is None:
            raise ConnectionError("Bridge 长期数据通道尚未建立")
        return self.multiplexer.open_stream(lane_index=lane_index)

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

    @staticmethod
    def _configure_tcp_connection(connection: socket.socket) -> None:
        connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        connection.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        for option, value in (
            (getattr(socket, "TCP_KEEPIDLE", None), 30),
            (getattr(socket, "TCP_KEEPINTVL", None), 10),
            (getattr(socket, "TCP_KEEPCNT", None), 3),
        ):
            if option is None:
                continue
            try:
                connection.setsockopt(socket.IPPROTO_TCP, option, value)
            except OSError:
                pass

    def _dial(self, timeout=5):
        raw_connection = socket.create_connection(self.target, timeout=timeout)
        try:
            self._configure_tcp_connection(raw_connection)
            connection = self._tls_client_context.wrap_socket(
                raw_connection,
                server_hostname=TLS_SERVER_NAME,
            )
            if connection.version() != "TLSv1.3":
                raise ssl.SSLError(
                    f"Bridge TLS 协议版本无效: {connection.version()}"
                )
            return connection
        except Exception:
            raw_connection.close()
            raise

    def _forward_tls_connection(
        self,
        raw_connection: socket.socket,
        address: tuple,
    ) -> None:
        connection = None
        upstream = None
        try:
            self._configure_tcp_connection(raw_connection)
            raw_connection.settimeout(HANDSHAKE_TIMEOUT)
            connection = self._tls_server_context.wrap_socket(
                raw_connection,
                server_side=True,
            )
            if connection.version() != "TLSv1.3":
                raise ssl.SSLError(
                    f"Bridge TLS 协议版本无效: {connection.version()}"
                )
            connection.settimeout(None)
            upstream = socket.create_connection(
                ("127.0.0.1", self.c2c.client.state.service_port),
                timeout=5,
            )
            upstream.settimeout(None)
            logging.info(
                "[桥接入口] TLS 1.3 加密连接已建立: remote=%s:%s cipher=%s；"
                "转发到本地 C2C :%s",
                address[0],
                address[1],
                connection.cipher()[0],
                self.c2c.client.state.service_port,
            )
            relay_sockets(connection, upstream)
        except ssl.SSLError as error:
            if not self.stop_event.is_set():
                logging.warning(
                    "[桥接入口] TLS 握手失败: remote=%s:%s error=%s",
                    address[0], address[1], error,
                )
        except OSError as error:
            if not self.stop_event.is_set():
                logging.warning(
                    "[桥接入口] 转发到本地 C2C 失败: remote=%s:%s error=%s",
                    address[0], address[1], error,
                )
        finally:
            for active in (connection, upstream):
                if active is not None:
                    active.close()
            if connection is None:
                raw_connection.close()

    def _serve_tls(self, server: socket.socket) -> None:
        while not self.stop_event.is_set():
            try:
                connection, address = server.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            self._start_thread(
                target=self._forward_tls_connection,
                args=(connection, address),
            )

    def run(self) -> None:
        self._check_tls_support()
        workers = []
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            server.bind(("0.0.0.0", self.tls_port))
            server.listen()
            server.settimeout(1)
            logging.info(
                "[桥接入口] TLS 1.3 监听 0.0.0.0:%s → "
                "C2C 127.0.0.1:%s",
                self.tls_port,
                self.c2c.client.state.service_port,
            )
        except Exception:
            server.close()
            raise
        worker = self._start_thread(target=self._serve_tls, args=(server,))
        workers.append(worker)
        try:
            if self.target is None:
                logging.info("[桥接] 被动监听模式，等待其他 Bridge 接入")
                self.stop_event.wait()
            else:
                self._run_bridge()
        finally:
            self.stop_event.set()
            server.close()
            for worker in workers:
                worker.join()

    def _run_bridge(self) -> None:
        self.host, self.port = self.target
        self.connection = None
        self.multiplexer = None
        self.gateway_node_id = None
        self.mode = None
        recovering = False
        recovery_failures = 0
        while not self.c2c.client.stop_event.is_set():
            started = time.monotonic()
            stage = "建立 TLS 1.3 加密连接"
            joined_this_connection = False
            error = None
            try:
                transport_id = uuid.uuid4().hex
                connection = self._dial(CONNECT_TIMEOUT)
                self.connection = connection
                stage = "通过 TLS 等待远端 C2C 握手"
                gateway = client_handshake(connection, self.c2c.client.state, HANDSHAKE_TIMEOUT)
                self.multiplexer = ReverseMultiplexer(
                    connection, self.c2c.client.state.service_port, gateway
                )
                join = {
                    "type": "join",
                    "session": True,
                    "connection_mode": "direct",
                    "transport_id": transport_id,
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
                    "[桥接] 已建立的连接断开：%s；立即开始第 1/%s 次恢复",
                    error, RECOVERY_RETRY_LIMIT,
                )
                continue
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
        transport_id = message.get("transport_id")
        if not isinstance(transport_id, str) or not transport_id:
            raise ValueError("Bridge join_ack 缺少 transport_id")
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
        logging.info(
            "[桥接] 控制通道已接入: mode=%s peer_instance_id=%s @ %s:%s；"
            "开始维持 %s 条长期数据通道",
            self.mode,
            gateway_node_id,
            self.host,
            self.port,
            self.data_lane_count,
        )
        multiplexer = self.multiplexer
        for lane_number in range(self.data_lane_count):
            self._start_thread(
                target=self._maintain_data_lane,
                args=(
                    multiplexer,
                    gateway_node_id,
                    transport_id,
                    lane_number,
                ),
            )

    def _maintain_data_lane(
        self,
        multiplexer: ReverseMultiplexer,
        gateway_instance_id: str,
        transport_id: str,
        lane_number: int,
    ) -> None:
        lane_id = "%s-%s" % (
            self.c2c.client.instance_id[:8],
            lane_number + 1,
        )
        failures = 0
        while (
            not self.c2c.client.stop_event.is_set()
            and self.multiplexer is multiplexer
            and not multiplexer.closed
        ):
            connection = None
            try:
                connection = self._dial(CONNECT_TIMEOUT)
                peer = client_handshake(
                    connection,
                    self.c2c.client.state,
                    HANDSHAKE_TIMEOUT,
                )
                if peer.get("instance_id") != gateway_instance_id:
                    raise ConnectionError(
                        "Bridge 数据通道连接到了错误实例: %s"
                        % peer.get("instance_id")
                    )
                send_json(connection, {
                    "type": "bridge_lane_attach",
                    "instance_id": self.c2c.client.instance_id,
                    "transport_id": transport_id,
                    "lane_id": lane_id,
                })
                acknowledgement = read_json_response_line(connection)
                if (
                    acknowledgement.get("type")
                    != "bridge_lane_attach_ack"
                    or acknowledgement.get("status") != "ok"
                    or acknowledgement.get("transport_id") != transport_id
                    or acknowledgement.get("lane_id") != lane_id
                ):
                    raise ConnectionError(
                        acknowledgement.get(
                            "error", "Bridge 长期数据通道绑定失败"
                        )
                    )
                lane = multiplexer.add_lane(connection, name=lane_id)
                connection = None
                failures = 0
                logging.info(
                    "[桥接数据] 长期通道已就绪: lane=%s peer_instance_id=%s "
                    "ready=%s/%s",
                    lane_id,
                    gateway_instance_id,
                    multiplexer.lane_count,
                    self.data_lane_count,
                )
                lane.wait_closed()
            except (ConnectionError, OSError, ValueError) as error:
                failures += 1
                if (
                    not self.c2c.client.stop_event.is_set()
                    and self.multiplexer is multiplexer
                    and not multiplexer.closed
                ):
                    logging.warning(
                        "[桥接数据] 长期通道建立失败: lane=%s failures=%s "
                        "error=%s；%ss 后重试",
                        lane_id,
                        failures,
                        error,
                        DATA_LANE_RECONNECT_DELAY,
                    )
            finally:
                if connection is not None:
                    connection.close()
            if (
                self.c2c.client.stop_event.wait(DATA_LANE_RECONNECT_DELAY)
                or self.multiplexer is not multiplexer
                or multiplexer.closed
            ):
                return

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
    parser.add_argument("--target", metavar="HOST[:PORT]")
    parser.add_argument("--name", "--node-id", dest="name", help="网络入口名称，默认 C2CBridgeNode_<UUID>")
    args, remaining = parser.parse_known_args(sys.argv[1:])
    if args.name is not None and (not args.name.strip() or args.name.startswith("__")):
        parser.error("--name 必须是非空名称，且不能以 __ 开头")
    node_id = args.name.strip() if args.name is not None else f"C2CBridgeNode_{uuid.uuid4().hex}"
    try:
        host, port = parse_bridge_target(args.target or "127.0.0.1:8388")
    except ValueError as error:
        parser.error(str(error))
    C2CBridgeNode.target = (host, port) if args.target else None
    serve(
        C2CBridgeNode,
        ["--node-id", node_id, *remaining],
        weight="high",
    )
