"""通过 C2C socket 通道暴露真实 PostgreSQL 服务的常驻算子。"""

import os
import socket
import threading
from pathlib import Path
from typing import Any

from adp_operator.c2c.operator import PermanentOperator
from adp_operator.c2c.socket_channel import (
    connect_local_endpoint,
    local_endpoint_available,
    relay_sockets,
    request_local_channel,
)


class _PostgresLocalProxy:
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


class ADPPostgres(PermanentOperator):
    proxy_port = int(os.getenv("ADP_POSTGRES_PORT", "49997"))
    _client_lock = threading.Lock()
    _local_proxy = None

    @staticmethod
    def get_desc(lang: str = "zh") -> str:
        if lang == "en":
            return "Expose PostgreSQL to C2C nodes through a discoverable local socket channel."
        return "通过可发现的本地 Socket 通道，为 C2C 节点提供 PostgreSQL 数据库访问能力。"

    def __init__(self) -> None:
        self.postgres_host = os.getenv("PG_HOST", "localhost")
        self.postgres_port = int(os.getenv("PG_PORT", "5432"))
        self.server = None

    @classmethod
    def get_extra_info(cls) -> dict[str, Any]:
        return {
            "channels": {
                "postgres": {
                    "port": cls.proxy_port,
                    "socket_env": "ADP_POSTGRES_SOCKET",
                    "config": {
                        "PG_DATABASE": os.getenv("PG_DATABASE", ""),
                        "PG_USER": os.getenv("PG_USER", ""),
                        "PG_PASSWORD": os.getenv("PG_PASSWORD", ""),
                    },
                }
            }
        }

    @classmethod
    def get_client(cls):
        with cls._client_lock:
            socket_path = os.environ.get("ADP_POSTGRES_SOCKET")
            # 自动发现的入口可能只指向父层。通过管理器绑定提供 postgres
            # 的 Generation 和关闭回调，后续申请复用已缓存的代理。
            if (
                os.environ.get("C2C_CHANNEL_CONTROL_SOCKET")
                or not local_endpoint_available(socket_path)
            ):
                try:
                    socket_path = request_local_channel("ADPPostgres")
                except (ConnectionError, OSError):
                    if cls._local_proxy is not None:
                        cls._local_proxy.close()
                        cls._local_proxy = None
                    raise RuntimeError("ADPPostgres 节点丢失")
            if not local_endpoint_available(socket_path):
                raise RuntimeError("ADPPostgres 节点丢失")
            if (
                cls._local_proxy is None
                or cls._local_proxy.socket_path != socket_path
            ):
                if cls._local_proxy is not None:
                    cls._local_proxy.close()
                cls._local_proxy = _PostgresLocalProxy(socket_path)

            import psycopg2

            return psycopg2.connect(
                host=cls._local_proxy.host,
                port=cls._local_proxy.port,
                database=os.getenv("PG_DATABASE"),
                user=os.getenv("PG_USER"),
                password=os.getenv("PG_PASSWORD"),
                # The local proxy can accept immediately while its C2C
                # upstream is still reconnecting. Bound libpq's startup wait
                # so a missing channel cannot pin the caller forever.
                connect_timeout=5,
            )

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
                    (self.postgres_host, self.postgres_port), timeout=5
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
