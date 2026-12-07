"""算子会话工作目录的文件接收与节点间同步。"""

import base64
import hashlib
import logging
import os
import stat
import time
import uuid
from pathlib import Path

from adp_operator.c2c.file_stream import (
    FILE_STREAM_CHUNK_SIZE,
    FILE_STREAM_IDLE_TIMEOUT,
    file_sha256,
    send_file_contents,
)
from adp_operator.c2c.protocol import read_json_response, send_json
from adp_operator.c2c.routing import RequestTracker, discover_route


def _workspace(executor, session_id):
    del session_id
    if executor is None or not hasattr(executor, "working_directory"):
        raise ValueError("当前节点没有算子工作目录")
    config = executor.operator_config
    return Path(executor.working_directory).resolve(), config


def _file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _manifest(executor, session_id) -> tuple[Path, dict[str, dict]]:
    directory, config = _workspace(executor, session_id)
    module_file = Path(config["module_file"]).resolve()
    files = {}
    for path in directory.rglob("*"):
        relative_parts = path.relative_to(directory).parts
        if (
            not path.is_file()
            or path.is_symlink()
            or path.resolve() == module_file
            or "__pycache__" in path.parts
            or path.suffix == ".pyc"
            or relative_parts[:1] == ("frontend",)
        ):
            continue
        relative_path = path.relative_to(directory).as_posix()
        files[relative_path] = {
            "size": path.stat().st_size,
            "sha256": _file_hash(path),
        }
    return directory, files


def handle_receive_file(connection, message, node_id, executor):
    response = {"type": "receive_file_ack", "node_id": node_id}
    try:
        directory, _ = _workspace(executor, message["session_id"])
        path = (directory / message["filename"]).resolve()
        if not path.is_relative_to(directory) or path == directory:
            raise ValueError("文件路径必须位于算子工作目录内")
        content = base64.b64decode(message["content"], validate=True)
        offset = message.get("offset", 0)
        if not isinstance(offset, int) or offset < 0:
            raise ValueError("offset 必须是非负整数")
        if offset and (not path.is_file() or path.stat().st_size != offset):
            raise ValueError("文件分块偏移与已接收大小不一致")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb" if offset == 0 else "ab") as output:
            output.write(content)
        response.update(status="ok", path=message["filename"], size=offset + len(content))
    except Exception as error:
        response.update(status="error", error=str(error))
    send_json(connection, response)


def handle_file_stream(connection, message, node_id, executor):
    if message.get("direction") == "pull":
        _handle_file_pull(connection, message, node_id, executor)
        return

    temporary = None
    ready = False
    try:
        directory, _ = _workspace(executor, message["session_id"])
        relative_path = message["filename"]
        path = (directory / relative_path).resolve()
        if not path.is_relative_to(directory) or path == directory:
            raise ValueError("文件路径必须位于算子工作目录内")
        size = message["size"]
        expected_hash = message["sha256"]
        if not isinstance(size, int) or size < 0:
            raise ValueError("文件大小必须是非负整数")
        if (
            not isinstance(expected_hash, str)
            or len(expected_hash) != 64
            or any(character not in "0123456789abcdef" for character in expected_hash)
        ):
            raise ValueError("文件 SHA-256 无效")
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.part")
        send_json(connection, {
            "type": "stream_ready",
            "status": "ok",
            "node_id": node_id,
        })
        ready = True
        digest = hashlib.sha256()
        received = 0
        with temporary.open("xb") as output:
            while received < size:
                chunk = connection.recv(min(1024 * 1024, size - received))
                if not chunk:
                    raise ConnectionError("文件二进制流提前关闭")
                output.write(chunk)
                digest.update(chunk)
                received += len(chunk)
        actual_hash = digest.hexdigest()
        if actual_hash != expected_hash:
            raise ValueError("文件 SHA-256 校验失败")
        temporary.replace(path)
        temporary = None
        send_json(connection, {
            "type": "stream_complete",
            "status": "ok",
            "node_id": node_id,
            "path": relative_path,
            "size": received,
            "sha256": actual_hash,
        })
    except Exception as error:
        try:
            send_json(connection, {
                "type": "stream_complete" if ready else "stream_ready",
                "status": "error",
                "node_id": node_id,
                "error": str(error),
            })
        except OSError:
            pass
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _file_version(info):
    return f"{info.st_dev}:{info.st_ino}:{info.st_size}:{info.st_mtime_ns}:{info.st_ctime_ns}"


def _handle_file_pull(connection, message, node_id, executor):
    connection.settimeout(FILE_STREAM_IDLE_TIMEOUT)
    send_json(connection, {"type": "stream_ready", "status": "ok", "node_id": node_id})
    remaining = None
    try:
        open_source = getattr(getattr(executor, "current_operator_class", None), "_open_file_stream", None)
        if not callable(open_source):
            raise ValueError("目标算子未开放文件拉取")
        offset = message.get("offset", 0)
        version = message.get("version")
        if type(offset) is not int or offset < 0 or (offset and not version):
            raise ValueError("文件续传偏移无效")
        with open_source(message["filename"]) as source:
            info = os.fstat(source.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise ValueError("文件流只支持普通文件")
            current_version = _file_version(info)
            if offset > info.st_size or (version is not None and version != current_version):
                raise ValueError("远端文件已变化，无法续传")
            range_start = 0
            length = info.st_size
            range_fields = {}
            if "length" in message or "range_start" in message:
                range_start = message.get("range_start")
                length = message.get("length")
                if (
                    type(range_start) is not int or type(length) is not int
                    or not 0 <= range_start <= offset <= range_start + length <= info.st_size
                    or (length and version is None)
                ):
                    raise ValueError("文件分片范围或版本无效")
                range_fields = {"range_start": range_start, "length": length}

            digest = hashlib.sha256()
            remaining = range_start + length - offset
            send_json(connection, {
                "type": "file_metadata",
                "status": "ok",
                "size": info.st_size,
                "mtime_ns": info.st_mtime_ns,
                "offset": offset,
                "version": current_version,
                **range_fields,
            })
            if offset != range_start:
                logging.info(
                    "[文件流] 续传 session_id=%s offset=%d size=%d",
                    message.get("session_id"), offset, info.st_size,
                )
            source.seek(offset)
            while remaining:
                chunk = source.read(min(FILE_STREAM_CHUNK_SIZE, remaining))
                if not chunk:
                    raise OSError("远端文件提前结束")
                connection.sendall(chunk)
                remaining -= len(chunk)
                if offset == range_start:
                    digest.update(chunk)

            if offset != range_start:
                # 续传后校验整个分片，已写入的前缀只参与校验。
                source.seek(range_start)
                to_verify = length
                heartbeat = time.monotonic() + 1
                while to_verify:
                    chunk = source.read(min(FILE_STREAM_CHUNK_SIZE, to_verify))
                    if not chunk:
                        raise OSError("远端文件在校验时提前结束")
                    digest.update(chunk)
                    to_verify -= len(chunk)
                    if time.monotonic() >= heartbeat:
                        send_json(connection, {"type": "stream_verifying"})
                        heartbeat = time.monotonic() + 1
            if _file_version(os.fstat(source.fileno())) != current_version:
                raise ValueError("远端文件在传输过程中发生变化")
            send_json(connection, {
                "type": "stream_complete", "status": "ok",
                "size": length, "sha256": digest.hexdigest(),
            })
    except (OSError, KeyError, TypeError, ValueError) as error:
        # 二进制内容未发完时只能断开，避免把 JSON 错误写进接收文件。
        if remaining not in (None, 0):
            return
        try:
            send_json(connection, {
                "type": "file_metadata" if remaining is None else "stream_complete",
                "status": "error", "error": str(error),
            })
        except OSError:
            pass


def handle_file_manifest(connection, message, node_id, executor):
    response = {"type": "file_manifest_ack", "node_id": node_id}
    try:
        _, files = _manifest(executor, message["session_id"])
        response.update(status="ok", files=files)
    except Exception as error:
        response.update(status="error", error=str(error))
    send_json(connection, response)


def _request_on_route(registry, route, message):
    with registry.open_connection(route[1], timeout=5) as target:
        target.settimeout(None)
        send_json(target, {
            **message,
            "identifier": route[-1],
            "route": route[1:],
        })
        response = read_json_response(target, limit=1024 * 1024)
    if response.get("status") != "ok":
        raise RuntimeError(response.get("error", "文件同步请求失败"))
    return response


def _send_file(registry, route, session_id, relative_path, path):
    message = {
        "type": "file_stream",
        "identifier": route[-1],
        "route": route[1:],
        "session_id": session_id,
        "filename": relative_path,
        "size": path.stat().st_size,
        "sha256": file_sha256(path),
    }
    with registry.open_stream(route[1], message) as target:
        send_file_contents(target, path)


def handle_sync_files(
    connection,
    message,
    node_id,
    instance_id,
    executor,
    registry,
    request_tracker: RequestTracker,
    source_instance_id=None,
):
    response = {"type": "sync_files_ack", "node_id": node_id}
    try:
        targets = message.get("targets")
        if not isinstance(targets, list) or any(
            not isinstance(target, str) or not target for target in targets
        ):
            raise ValueError("targets 必须是节点名称数组")
        directory, source_files = _manifest(executor, message["session_id"])
        synchronized = {}
        for identifier in dict.fromkeys(targets):
            route = discover_route(
                node_id,
                instance_id,
                identifier,
                registry,
                request_tracker,
            )
            if route is None:
                raise ConnectionError(f"探测不到节点 {identifier}")
            if source_instance_id not in (None, instance_id):
                route = [source_instance_id, *route]
            logging.info(
                "[文件] 同步路径 %s: %s",
                identifier,
                " -> ".join(route),
            )
            network_route = (
                route[1:]
                if route[:2] == [source_instance_id, instance_id]
                else route
            )
            manifest = _request_on_route(registry, network_route, {
                "type": "file_manifest",
                "session_id": message["session_id"],
            })
            target_files = manifest.get("files", {})
            changed = [
                relative_path
                for relative_path, metadata in source_files.items()
                if target_files.get(relative_path) != metadata
            ]
            for relative_path in changed:
                _send_file(
                    registry,
                    network_route,
                    message["session_id"],
                    relative_path,
                    directory / relative_path,
                )
            synchronized[identifier] = len(changed)
            logging.info(
                "[文件] 会话 %s 同步 %s -> %s，共 %s 个文件",
                message["session_id"],
                node_id,
                identifier,
                len(changed),
            )
        response.update(status="ok", synchronized=synchronized)
    except Exception as error:
        response.update(status="error", error=str(error))
    send_json(connection, response)
