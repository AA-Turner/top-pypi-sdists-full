"""通过 C2C 通道保存和恢复节点文件快照。"""

from __future__ import annotations

import hashlib
from importlib.metadata import PackageNotFoundError, version
import json
import os
from pathlib import Path
import re
import socket
import threading
import time
from typing import Any
import uuid
import platform

from adp_operator.c2c.operator import PermanentOperator
from adp_operator.c2c.socket_channel import (
    connect_local_endpoint,
    request_local_channel,
)


_IDENTIFIER = re.compile(r"[A-Za-z0-9_.-]{1,128}")
_HEADER_LIMIT = 1024 * 1024
_COPY_SIZE = 1024 * 1024


def _read_header(connection: socket.socket) -> dict[str, Any]:
    data = bytearray()
    while len(data) <= _HEADER_LIMIT:
        chunk = connection.recv(1)
        if not chunk:
            raise ConnectionError("快照请求头尚未完成，连接已关闭")
        if chunk == b"\n":
            header = json.loads(data)
            if not isinstance(header, dict):
                raise ValueError("快照请求头必须是 JSON 对象")
            return header
        data.extend(chunk)
    raise ValueError("快照请求头不能超过 1MB")


def _send_header(connection: socket.socket, header: dict[str, Any]) -> None:
    connection.sendall(
        json.dumps(header, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        + b"\n"
    )


def _identifier(value: Any, name: str) -> str:
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise ValueError(f"{name} 只能包含字母、数字、点、下划线和连字符")
    return value


def _runtime_info(extra: dict[str, Any] | None) -> dict[str, Any]:
    try:
        adp_version = version("adp-operator")
    except PackageNotFoundError:
        adp_version = "source"
    return {
        "adp_operator_version": adp_version,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        **(extra or {}),
    }


class SnapshotStorageClient:
    """供 C2C 节点上传和恢复完整快照块的客户端。"""

    def __init__(self, identifier: str = "SnapshotStorageNode") -> None:
        self.identifier = identifier

    def _connect(self) -> socket.socket:
        endpoint = request_local_channel(self.identifier)
        return connect_local_endpoint(endpoint, timeout=5)

    def create_snapshot(
        self,
        node_id: str,
        payload: bytes,
        runtime_info: dict[str, Any] | None = None,
        archive_format: str = "binary",
    ) -> dict[str, Any]:
        if not isinstance(payload, bytes):
            raise TypeError("快照数据必须是 bytes")
        digest = hashlib.sha256(payload).hexdigest()
        with self._connect() as connection:
            _send_header(connection, {
                "action": "create",
                "node_id": node_id,
                "size": len(payload),
                "sha256": digest,
                "runtime_info": _runtime_info(runtime_info),
                "archive_format": archive_format,
            })
            connection.sendall(payload)
            response = _read_header(connection)
        if response.get("status") != "ok":
            raise RuntimeError(response.get("error", "快照创建失败"))
        return response["snapshot"]

    def create_snapshot_from_file(
        self,
        node_id: str,
        archive_path: str | Path,
        runtime_info: dict[str, Any] | None = None,
        archive_format: str = "zip",
    ) -> dict[str, Any]:
        path = Path(archive_path)
        size = path.stat().st_size
        digest = hashlib.sha256()
        with path.open("rb") as source:
            for chunk in iter(lambda: source.read(_COPY_SIZE), b""):
                digest.update(chunk)
        with self._connect() as connection:
            _send_header(connection, {
                "action": "create",
                "node_id": node_id,
                "size": size,
                "sha256": digest.hexdigest(),
                "runtime_info": _runtime_info(runtime_info),
                "archive_format": archive_format,
            })
            with path.open("rb") as source:
                for chunk in iter(lambda: source.read(_COPY_SIZE), b""):
                    connection.sendall(chunk)
            response = _read_header(connection)
        if response.get("status") != "ok":
            raise RuntimeError(response.get("error", "快照创建失败"))
        return response["snapshot"]

    def restore_snapshot(self, node_id: str, snapshot_id: str) -> tuple[dict, bytes]:
        with self._connect() as connection:
            _send_header(connection, {
                "action": "restore",
                "node_id": node_id,
                "snapshot_id": snapshot_id,
            })
            response = _read_header(connection)
            if response.get("status") != "ok":
                raise RuntimeError(response.get("error", "快照恢复失败"))
            snapshot = response["snapshot"]
            remaining = snapshot["size"]
            payload = bytearray()
            while remaining:
                chunk = connection.recv(min(_COPY_SIZE, remaining))
                if not chunk:
                    raise ConnectionError("快照数据尚未接收完整，连接已关闭")
                payload.extend(chunk)
                remaining -= len(chunk)
        if hashlib.sha256(payload).hexdigest() != snapshot["sha256"]:
            raise ValueError("恢复的快照校验失败")
        return snapshot, bytes(payload)

    def restore_snapshot_to_file(
        self,
        node_id: str,
        snapshot_id: str,
        destination: str | Path,
    ) -> dict[str, Any]:
        destination = Path(destination)
        temporary = destination.with_name(
            f".{destination.name}.{uuid.uuid4().hex}.tmp"
        )
        try:
            with self._connect() as connection:
                _send_header(connection, {
                    "action": "restore",
                    "node_id": node_id,
                    "snapshot_id": snapshot_id,
                })
                response = _read_header(connection)
                if response.get("status") != "ok":
                    raise RuntimeError(response.get("error", "快照恢复失败"))
                snapshot = response["snapshot"]
                remaining = snapshot["size"]
                digest = hashlib.sha256()
                destination.parent.mkdir(parents=True, exist_ok=True)
                with temporary.open("xb") as target:
                    while remaining:
                        chunk = connection.recv(min(_COPY_SIZE, remaining))
                        if not chunk:
                            raise ConnectionError("快照数据尚未接收完整，连接已关闭")
                        target.write(chunk)
                        digest.update(chunk)
                        remaining -= len(chunk)
                    target.flush()
                    os.fsync(target.fileno())
            if digest.hexdigest() != snapshot["sha256"]:
                raise ValueError("恢复的快照校验失败")
            os.replace(temporary, destination)
            return snapshot
        finally:
            temporary.unlink(missing_ok=True)

    def list_snapshots(self, node_id: str) -> list[dict[str, Any]]:
        with self._connect() as connection:
            _send_header(connection, {"action": "list", "node_id": node_id})
            response = _read_header(connection)
        if response.get("status") != "ok":
            raise RuntimeError(response.get("error", "快照列表读取失败"))
        return response["snapshots"]

    def snapshot_info(self, node_id: str, snapshot_id: str) -> dict[str, Any]:
        with self._connect() as connection:
            _send_header(connection, {
                "action": "info",
                "node_id": node_id,
                "snapshot_id": snapshot_id,
            })
            response = _read_header(connection)
        if response.get("status") != "ok":
            raise RuntimeError(response.get("error", "快照信息读取失败"))
        return response["snapshot"]


class SnapshotStorageNode(PermanentOperator):
    """保存节点代码、静态文件和运行元数据组成的完整快照块。"""

    root_path = Path(".adp-snapshots")
    channel_port = int(os.getenv("ADP_SNAPSHOT_PORT", "49995"))
    channel_name = "snapshot-storage"

    def __init__(self) -> None:
        self.root = Path(type(self).root_path).expanduser().resolve()
        self.nodes_root = self.root / "nodes"
        self.nodes_root.mkdir(parents=True, exist_ok=True)
        self.server: socket.socket | None = None
        self._node_locks: dict[str, threading.Lock] = {}
        self._locks_lock = threading.Lock()

    @staticmethod
    def get_desc(lang: str = "zh") -> str:
        if lang == "en":
            return "Store and restore complete file snapshots for C2C nodes."
        return "为 C2C 节点保存和恢复包含代码、静态文件及运行信息的完整快照。"

    @classmethod
    def get_extra_info(cls) -> dict[str, Any]:
        return {
            "channels": {
                cls.channel_name: {
                    "port": cls.channel_port,
                    "socket_env": "ADP_SNAPSHOT_SOCKET",
                }
            }
        }

    def bind_client(self, client) -> None:
        self._start_thread = client.start_thread
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind(("0.0.0.0", self.channel_port))
        self.server.listen()
        self.server.settimeout(1)
        client.start_thread(
            target=self._serve,
            args=(client.stop_event,),
            name="snapshot-storage",
        )
        client.start_thread(
            target=self._close_on_stop,
            args=(client.stop_event,),
        )

    def _close_on_stop(self, stop_event) -> None:
        stop_event.wait()
        if self.server is not None:
            self.server.close()

    def _serve(self, stop_event) -> None:
        while not stop_event.is_set():
            try:
                connection, _ = self.server.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            self._start_thread(
                target=self._handle_connection,
                args=(connection,),
            )

    def _handle_connection(self, connection: socket.socket) -> None:
        with connection:
            try:
                header = _read_header(connection)
                action = header.get("action")
                if action == "create":
                    snapshot = self._receive_snapshot(connection, header)
                    _send_header(connection, {"status": "ok", "snapshot": snapshot})
                elif action == "restore":
                    self._send_snapshot(connection, header)
                elif action == "list":
                    _send_header(connection, {
                        "status": "ok",
                        "snapshots": self._list_snapshots(header.get("node_id")),
                    })
                elif action == "info":
                    metadata, _ = self._load_metadata(
                        header.get("node_id"), header.get("snapshot_id")
                    )
                    _send_header(connection, {"status": "ok", "snapshot": metadata})
                else:
                    raise ValueError("不支持的快照操作")
            except Exception as error:
                try:
                    _send_header(connection, {"status": "error", "error": str(error)})
                except OSError:
                    pass

    def _node_directory(self, node_id: Any) -> Path:
        return self.nodes_root / _identifier(node_id, "节点 ID")

    def _node_lock(self, node_id: str) -> threading.Lock:
        with self._locks_lock:
            return self._node_locks.setdefault(node_id, threading.Lock())

    def _receive_snapshot(self, connection: socket.socket, header: dict) -> dict:
        node_id = _identifier(header.get("node_id"), "节点 ID")
        size = header.get("size")
        sha256 = header.get("sha256")
        runtime_info = header.get("runtime_info", {})
        archive_format = header.get("archive_format", "binary")
        if not isinstance(size, int) or size < 0:
            raise ValueError("快照大小无效")
        if not isinstance(sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", sha256):
            raise ValueError("快照 SHA-256 无效")
        if not isinstance(runtime_info, dict):
            raise ValueError("运行信息必须是 JSON 对象")
        if not isinstance(archive_format, str) or not _IDENTIFIER.fullmatch(archive_format):
            raise ValueError("快照归档格式无效")

        created_at = time.time()
        snapshot_id = (
            f"{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime(created_at))}"
            f"-{time.time_ns()}-{sha256[:12]}"
        )
        directory = self._node_directory(node_id) / "snapshots"
        directory.mkdir(parents=True, exist_ok=True)
        data_path = directory / f"{snapshot_id}.snapshot"
        metadata_path = directory / f"{snapshot_id}.json"
        temporary = directory / f".{snapshot_id}.{uuid.uuid4().hex}.tmp"
        digest = hashlib.sha256()
        remaining = size
        try:
            with temporary.open("xb") as target:
                while remaining:
                    chunk = connection.recv(min(_COPY_SIZE, remaining))
                    if not chunk:
                        raise ConnectionError("快照数据尚未接收完整，连接已关闭")
                    target.write(chunk)
                    digest.update(chunk)
                    remaining -= len(chunk)
                target.flush()
                os.fsync(target.fileno())
            if digest.hexdigest() != sha256:
                raise ValueError("快照 SHA-256 校验失败")
            metadata = {
                "snapshot_id": snapshot_id,
                "node_id": node_id,
                "created_at": created_at,
                "size": size,
                "sha256": sha256,
                "runtime_info": runtime_info,
                "archive_format": archive_format,
            }
            with self._node_lock(node_id):
                if data_path.exists():
                    temporary.unlink()
                else:
                    os.replace(temporary, data_path)
                metadata_temporary = metadata_path.with_suffix(".json.tmp")
                metadata_temporary.write_text(
                    json.dumps(metadata, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                os.replace(metadata_temporary, metadata_path)
            return metadata
        finally:
            temporary.unlink(missing_ok=True)

    def _load_metadata(self, node_id: Any, snapshot_id: Any) -> tuple[dict, Path]:
        node_id = _identifier(node_id, "节点 ID")
        snapshot_id = _identifier(snapshot_id, "快照 ID")
        directory = self._node_directory(node_id) / "snapshots"
        metadata_path = directory / f"{snapshot_id}.json"
        data_path = directory / f"{snapshot_id}.snapshot"
        if not metadata_path.is_file() or not data_path.is_file():
            raise FileNotFoundError("找不到指定快照")
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if data_path.stat().st_size != metadata.get("size"):
            raise ValueError("快照文件大小与元数据不一致")
        return metadata, data_path

    def _send_snapshot(self, connection: socket.socket, header: dict) -> None:
        metadata, data_path = self._load_metadata(
            header.get("node_id"), header.get("snapshot_id")
        )
        _send_header(connection, {"status": "ok", "snapshot": metadata})
        with data_path.open("rb") as source:
            for chunk in iter(lambda: source.read(_COPY_SIZE), b""):
                connection.sendall(chunk)

    def run(self, storage: Any = None) -> dict[str, Any]:
        del storage
        return {
            "root_path": str(self.root),
            "node_count": sum(path.is_dir() for path in self.nodes_root.iterdir()),
        }

    def _list_snapshots(self, node_id: str) -> list[dict[str, Any]]:
        directory = self._node_directory(node_id) / "snapshots"
        if not directory.exists():
            return []
        snapshots = []
        for path in directory.glob("*.json"):
            try:
                metadata = json.loads(path.read_text(encoding="utf-8"))
                if (directory / f"{metadata['snapshot_id']}.snapshot").is_file():
                    snapshots.append(metadata)
            except (KeyError, OSError, ValueError, json.JSONDecodeError):
                continue
        return sorted(snapshots, key=lambda item: item["created_at"], reverse=True)

if __name__ == "__main__":
    import sys

    from adp_operator import serve

    serve(SnapshotStorageNode, sys.argv[1:], weight="high")
