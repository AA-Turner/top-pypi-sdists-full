"""通过 C2C socket 通道暴露真实 MyScale 服务的常驻算子。"""
import os
import socket
import threading
from pathlib import Path
from typing import Any

from clickhouse_driver import Client

from adp_operator.c2c.operator import PermanentOperator
from adp_operator.c2c.socket_channel import (
    connect_local_endpoint,
    local_endpoint_available,
    relay_sockets,
    request_local_channel,
)


class _MyScaleLocalProxy:
    def __init__(self, socket_path: str) -> None:
        self.socket_path = socket_path
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind(("127.0.0.1", 0))
        self.server.listen()
        self.host, self.port = self.server.getsockname()
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self) -> None:
        while True:
            try:
                client, _ = self.server.accept()
            except OSError:
                return
            upstream = None
            try:
                upstream = connect_local_endpoint(self.socket_path, timeout=5)
                upstream.settimeout(None)
            except OSError:
                client.close()
                if upstream is not None:
                    upstream.close()
                continue
            threading.Thread(
                target=relay_sockets,
                args=(client, upstream),
                daemon=True,
            ).start()

    def close(self) -> None:
        self.server.close()


class _MyScaleSession:
    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.client = None

    def __enter__(self):
        self.client = Client(**self.config)
        return self.client

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self.client is not None:
            self.client.disconnect()
            self.client = None


class ADPMyScale(PermanentOperator):
    proxy_port = int(os.getenv("ADP_MYSCALE_PORT", "49998"))
    _client_lock = threading.Lock()
    _local_proxy = None

    @staticmethod
    def get_desc(lang: str = "zh") -> str:
        if lang == "en":
            return "Expose MyScale to C2C nodes through a discoverable local socket channel."
        return "通过可发现的本地 Socket 通道，为 C2C 节点提供 MyScale 数据库访问能力。"

    def __init__(self) -> None:
        self.myscale_host = os.getenv("MYSCALE_HOST", "localhost")
        self.myscale_port = int(os.getenv("MYSCALE_PORT", "9000"))
        self.server = None

    @classmethod
    def get_extra_info(cls) -> dict[str, Any]:
        return {
            "channels": {
                "myscale": {
                    "port": cls.proxy_port,
                    "socket_env": "ADP_MYSCALE_SOCKET",
                    "config": {
                        "MYSCALE_USER": os.getenv("MYSCALE_USER", ""),
                        "MYSCALE_PASSWORD": os.getenv("MYSCALE_PASSWORD", ""),
                        "MYSCALE_DATABASE": os.getenv("MYSCALE_DATABASE", ""),
                    },
                }
            }
        }

    @classmethod
    def get_client(cls):
        with cls._client_lock:
            socket_path = os.environ.get("ADP_MYSCALE_SOCKET")
            # 子进程可能继承已经过期的通道路径和数据库配置；只要通道
            # 管理器可用，就向它确认当前 provider 并刷新环境变量。
            if os.environ.get("C2C_CHANNEL_CONTROL_SOCKET"):
                try:
                    socket_path = request_local_channel("ADPMyScale")
                except (ConnectionError, OSError) as error:
                    if cls._local_proxy is not None:
                        cls._local_proxy.close()
                        cls._local_proxy = None
                    raise RuntimeError(f"ADPMyScale 通道不可用: {error}") from error
            if not local_endpoint_available(socket_path):
                try:
                    socket_path = request_local_channel("ADPMyScale")
                except (ConnectionError, OSError) as error:
                    if cls._local_proxy is not None:
                        cls._local_proxy.close()
                        cls._local_proxy = None
                    raise RuntimeError(f"ADPMyScale 通道不可用: {error}") from error
            if not local_endpoint_available(socket_path):
                raise RuntimeError(f"ADPMyScale 通道路径不存在: {socket_path}")
            if (
                cls._local_proxy is None
                or cls._local_proxy.socket_path != socket_path
            ):
                if cls._local_proxy is not None:
                    cls._local_proxy.close()
                cls._local_proxy = _MyScaleLocalProxy(socket_path)
            return _MyScaleSession({
                "host": cls._local_proxy.host,
                "port": cls._local_proxy.port,
                "user": os.getenv("MYSCALE_USER"),
                "password": os.getenv("MYSCALE_PASSWORD"),
                "database": os.getenv("MYSCALE_DATABASE"),
                "connect_timeout": 60,
                "send_receive_timeout": 30,
            })

    def bind_client(self, client) -> None:
        self._start_thread = client.start_thread
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind(("0.0.0.0", self.proxy_port))
        self.server.listen()
        self.server.settimeout(1)
        client.start_thread(target=self._serve, args=(client.stop_event,))
        client.start_thread(
            target=self._close_on_stop,
            args=(client.stop_event,),
        )

    def _close_on_stop(self, stop_event) -> None:
        stop_event.wait()
        self.server.close()

    def _serve(self, stop_event) -> None:
        while not stop_event.is_set():
            try:
                client, _ = self.server.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            try:
                upstream = socket.create_connection(
                    (self.myscale_host, self.myscale_port), timeout=5
                )
                upstream.settimeout(None)
            except OSError:
                client.close()
                continue
            self._start_thread(
                target=relay_sockets,
                args=(client, upstream),
            )

    def run(self, storage: Any = None) -> None:
        del storage
