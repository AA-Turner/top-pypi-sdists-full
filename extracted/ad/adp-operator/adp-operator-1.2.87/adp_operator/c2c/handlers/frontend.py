import socket
from pathlib import Path, PurePosixPath

from adp_operator.c2c.protocol import send_json


def handle_frontend_stream(connection: socket.socket, message: dict, node_id: str, executor) -> None:
    try:
        if executor is None or not (
            hasattr(executor, "frontend_directory")
            or hasattr(executor, "working_directory")
        ):
            raise ValueError("当前节点没有算子运行目录")
        asset = message.get("asset")
        if not isinstance(asset, str) or not asset or "\\" in asset:
            raise ValueError("节点前端资源路径无效")
        relative = PurePosixPath(asset)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("节点前端资源路径无效")
        base_directory = getattr(executor, "frontend_directory", None)
        if base_directory is None:
            base_directory = executor.working_directory
        directory = (Path(base_directory) / "frontend").resolve()
        path = (directory / asset).resolve()
        if not path.is_relative_to(directory) or not path.is_file():
            raise FileNotFoundError(f"节点前端资源不存在: {asset}")
        send_json(connection, {
            "type": "stream_ready",
            "status": "ok",
            "node_id": node_id,
        })
        send_json(connection, {
            "type": "frontend_stream_response",
            "status": "ok",
            "size": path.stat().st_size,
        })
        with path.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                connection.sendall(chunk)
    except Exception as error:
        try:
            send_json(connection, {
                "type": "stream_ready",
                "status": "error",
                "node_id": node_id,
                "error": str(error),
            })
        except OSError:
            pass
