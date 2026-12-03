"""C2C 文件二进制流的发送端公共实现。"""

import hashlib
import json
import socket
from pathlib import Path

from adp_operator.c2c.socket_channel import read_json_response_line


def read_json_line(connection: socket.socket, limit: int = 1024 * 1024) -> dict:
    data = bytearray()
    while len(data) <= limit:
        chunk = connection.recv(1)
        if not chunk:
            raise ConnectionError("二进制流在响应头完成前关闭")
        if chunk == b"\n":
            response = json.loads(data)
            if not isinstance(response, dict):
                raise ValueError("二进制流响应头必须是 JSON 对象")
            return response
        data.extend(chunk)
    raise ValueError("二进制流响应头不能超过 1MB")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def send_file_contents(connection: socket.socket, path: Path) -> dict:
    size = 0
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            connection.sendall(chunk)
            size += len(chunk)
    response = read_json_response_line(connection)
    if response.get("type") != "stream_complete" or response.get("status") != "ok":
        raise RuntimeError(response.get("error", "文件二进制流传输失败"))
    if response.get("size") != size:
        raise RuntimeError("文件二进制流接收大小不一致")
    return response
