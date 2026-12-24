"""节点业务订阅长连接。"""

from __future__ import annotations

import socket
import threading
import time

from adp_operator.c2c.protocol import connection_closed, send_json


def handle_subscription_stream(connection, message, node_id, executor) -> None:
    cleanup = None
    ready = False
    closed = threading.Event()
    send_lock = threading.Lock()
    try:
        if executor is None:
            raise ValueError("当前节点未绑定算子")
        topic = message.get("topic")
        params = message.get("params", {})
        if not isinstance(topic, str) or not topic:
            raise ValueError("订阅必须提供 topic")
        if not isinstance(params, dict):
            raise ValueError("订阅 params 必须是对象")
        operator_class = executor.current_operator_class
        route = next((
            item for item in getattr(operator_class, "subscription_routes", ())
            if isinstance(item, dict) and item.get("topic") == topic
        ), None)
        if route is None:
            raise ValueError(f"不支持订阅主题: {topic}")
        handler_name = route.get("handler")
        operator = getattr(executor, "business_controller", None)
        if operator is None:
            operator = operator_class()
            c2c_context = getattr(executor, "c2c_context", None)
            if c2c_context is not None:
                operator.bind_c2c(c2c_context)
        handler = getattr(operator, handler_name, None)
        if not callable(handler):
            raise ValueError(f"订阅处理方法无效: {handler_name}")

        def emit(data) -> bool:
            if closed.is_set() or connection_closed(connection):
                closed.set()
                return False
            try:
                with send_lock:
                    send_json(connection, {
                        "type": "subscription_event",
                        "topic": topic,
                        "replay_latest": route.get("replay_latest") is True,
                        "data": data,
                    })
                return True
            except OSError:
                closed.set()
                return False

        with send_lock:
            send_json(connection, {
                "type": "stream_ready",
                "status": "ok",
                "node_id": node_id,
                "topic": topic,
            })
            ready = True
        connection.settimeout(None)
        cleanup = handler(params, emit)
        if cleanup is not None and not callable(cleanup):
            raise TypeError("订阅处理方法必须返回清理函数或 None")
        while not closed.is_set() and not connection_closed(connection):
            time.sleep(0.1)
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
        else:
            try:
                send_json(connection, {
                    "type": "subscription_error",
                    "status": "error",
                    "error": str(error),
                })
            except OSError:
                pass
    finally:
        closed.set()
        if callable(cleanup):
            try:
                cleanup()
            except Exception:
                pass
