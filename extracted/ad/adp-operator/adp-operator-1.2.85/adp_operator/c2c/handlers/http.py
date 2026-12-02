"""通过 C2C 二进制流执行算子声明的 HTTP 处理方法。"""

import base64
import json
import socket
import tempfile
from typing import Any

from adp_operator.c2c.protocol import send_json


def _receive_body(connection: socket.socket, size: int) -> bytes:
    if not isinstance(size, int) or size < 0:
        raise ValueError("HTTP body_size 必须是非负整数")
    with tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024) as body:
        remaining = size
        while remaining:
            chunk = connection.recv(min(1024 * 1024, remaining))
            if not chunk:
                raise ConnectionError("HTTP 请求体传输提前关闭")
            body.write(chunk)
            remaining -= len(chunk)
        body.seek(0)
        return body.read()


def _call_http_handler(executor, method: str, request: dict[str, Any], connection):
    missing = object()
    result = missing
    error = None

    def receive(event):
        nonlocal result, error
        if event.get("type") == "call_result":
            result = event.get("result")
        elif event.get("type") == "call_error":
            error = event.get("error", "HTTP 处理方法执行失败")

    executor.call(
        {
            "type": "call",
            "session_id": "__http__",
            "operator_name": executor.operator_name,
            "method": method,
            "args": [request],
            "kwargs": {},
        },
        receive,
        connection=connection,
    )
    if error is not None:
        raise RuntimeError(error)
    if result is missing:
        raise RuntimeError("HTTP 处理方法未返回结果")
    return result


def _response(result: Any) -> tuple[int, dict[str, str], bytes]:
    if not isinstance(result, dict):
        body = json.dumps(result, ensure_ascii=False, default=str).encode("utf-8")
        return 200, {"content-type": "application/json"}, body

    status = result.get("status", 200)
    headers = result.get("headers") or {}
    if not isinstance(status, int) or not 100 <= status <= 599:
        raise ValueError("HTTP 响应 status 必须是 100~599 的整数")
    if not isinstance(headers, dict):
        raise ValueError("HTTP 响应 headers 必须是对象")
    headers = {str(name): str(value) for name, value in headers.items()}
    if "body_base64" in result:
        body = base64.b64decode(result["body_base64"], validate=True)
    else:
        body_value = result.get("body")
        if isinstance(body_value, bytes):
            body = body_value
        elif isinstance(body_value, str):
            body = body_value.encode("utf-8")
        elif isinstance(body_value, (dict, list)) or body_value is None:
            body = json.dumps(
                body_value, ensure_ascii=False, default=str
            ).encode("utf-8")
            if not any(name.lower() == "content-type" for name in headers):
                headers["content-type"] = "application/json"
        else:
            raise ValueError("HTTP 响应 body 类型无效")
    return status, headers, body


def handle_http_stream(connection, message, node_id, executor) -> None:
    ready = False
    try:
        if executor is None:
            raise ValueError("当前节点没有绑定算子类")
        method = message.get("handler")
        if not isinstance(method, str) or not method or method.startswith("_"):
            raise ValueError("HTTP handler 必须是公开方法名")
        request = message.get("request")
        if not isinstance(request, dict):
            raise ValueError("HTTP request 元数据必须是对象")
        send_json(connection, {
            "type": "stream_ready",
            "status": "ok",
            "node_id": node_id,
        })
        ready = True
        body = _receive_body(connection, message.get("body_size"))
        request = dict(request)
        request["body"] = base64.b64encode(body).decode("ascii")
        request["body_bytes"] = body
        request["text"] = body.decode("utf-8", errors="replace")
        try:
            request["json"] = json.loads(body) if body else None
        except (UnicodeDecodeError, json.JSONDecodeError):
            request["json"] = None
        status, headers, response_body = _response(
            _call_http_handler(executor, method, request, connection)
        )
        send_json(connection, {
            "type": "http_stream_response",
            "status": status,
            "headers": headers,
            "body_size": len(response_body),
        })
        connection.sendall(response_body)
    except Exception as error:
        if not ready:
            try:
                send_json(connection, {
                    "type": "stream_ready",
                    "status": "error",
                    "node_id": node_id,
                    "error": str(error),
                })
            except OSError:
                pass
            return
        body = json.dumps({"error": str(error)}, ensure_ascii=False).encode("utf-8")
        try:
            send_json(connection, {
                "type": "http_stream_response",
                "status": 500,
                "headers": {"content-type": "application/json"},
                "body_size": len(body),
            })
            connection.sendall(body)
        except OSError:
            pass
