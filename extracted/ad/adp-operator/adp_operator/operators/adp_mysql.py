"""通过 C2C socket 通道暴露真实 MySQL 服务的常驻算子。"""

import os
import re
import socket
import sys
import threading
from pathlib import Path
from typing import Any, Optional

from adp_operator.c2c.operator import PermanentOperator
from adp_operator.c2c.socket_channel import (
    connect_local_endpoint,
    local_endpoint_available,
    relay_sockets,
    request_local_channel,
)


def _mysql_name() -> str:
    name = os.getenv("MYSQL_NAME", "").strip()
    if name and not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise ValueError("MYSQL_NAME 只能包含字母、数字、下划线和连字符")
    return name


class _MysqlLocalProxy:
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


class ADPMysql(PermanentOperator):
    proxy_port = int(os.getenv("ADP_MYSQL_PORT", "49996"))
    _client_lock = threading.Lock()
    _local_proxies = {}

    @classmethod
    def node_id(cls, name: Optional[str] = None) -> str:
        resolved = _mysql_name() if name is None else str(name).strip()
        return f"ADPMysql_{resolved}" if resolved else "ADPMysql"

    @classmethod
    def channel_name(cls, name: Optional[str] = None) -> str:
        resolved = _mysql_name() if name is None else str(name).strip()
        return f"mysql_{resolved}" if resolved else "mysql"

    @staticmethod
    def get_desc(lang: str = "zh") -> str:
        if lang == "en":
            return "Expose MySQL to C2C nodes through a discoverable local socket channel."
        return "通过可发现的本地 Socket 通道，为 C2C 节点提供 MySQL 数据库访问能力。"

    def __init__(self) -> None:
        self.mysql_host = os.getenv("MYSQL_HOST", "localhost")
        self.mysql_port = int(os.getenv("MYSQL_PORT", "3306"))
        self.server = None

    @classmethod
    def get_extra_info(cls) -> dict[str, Any]:
        name = _mysql_name()
        channel = cls.channel_name(name)
        socket_env = f"ADP_{channel.upper()}_SOCKET"
        return {
            "channels": {
                channel: {
                    "port": cls.proxy_port,
                    "socket_env": socket_env,
                    "config": {
                        "MYSQL_NAME": name,
                        "MYSQL_DATABASE": os.getenv("MYSQL_DATABASE", ""),
                        "MYSQL_USER": os.getenv("MYSQL_USER", ""),
                        "MYSQL_PASSWORD": os.getenv("MYSQL_PASSWORD", ""),
                    },
                }
            }
        }

    @classmethod
    def get_client(cls, name: Optional[str] = None, **kwargs):
        identifier = cls.node_id(name)
        with cls._client_lock:
            socket_path = request_local_channel(identifier)
            proxy = cls._local_proxies.get(identifier)
            if proxy is None or proxy.socket_path != socket_path or not local_endpoint_available(socket_path):
                if proxy is not None:
                    proxy.close()
                if not local_endpoint_available(socket_path):
                    raise RuntimeError(f"{identifier} 节点丢失")
                proxy = _MysqlLocalProxy(socket_path)
                cls._local_proxies[identifier] = proxy

            try:
                import pymysql
            except ImportError as exc:
                raise RuntimeError("使用 ADPMysql.get_client() 需要安装 pymysql") from exc

            options = {
                "host": proxy.host,
                "port": proxy.port,
                "database": os.getenv("MYSQL_DATABASE"),
                "user": os.getenv("MYSQL_USER"),
                "password": os.getenv("MYSQL_PASSWORD"),
            }
            options.update(kwargs)
            return pymysql.connect(**options)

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
                    (self.mysql_host, self.mysql_port), timeout=5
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


if __name__ == "__main__":
    from adp_operator import serve

    argv = sys.argv[1:]
    if "--node-id" not in argv and "--node_id" not in argv:
        argv = [*argv, "--node-id", ADPMysql.node_id()]
    serve(ADPMysql, argv, weight="high")
