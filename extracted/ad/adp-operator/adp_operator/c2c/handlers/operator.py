import socket
from typing import Any, Callable, Optional

from adp_operator.c2c.operator_executor import OperatorExecutor
from adp_operator.c2c.protocol import EventSender, make_run_event, send_json


OPERATOR_REQUEST_TYPES = {"run", "call", "close_session"}


def collect_info(
    node_id: str,
    executor: Optional[OperatorExecutor],
) -> dict[str, Any]:
    response: dict[str, Any] = {
        "type": "info_ack",
        "node_id": node_id,
        "status": "ok" if executor is not None else "error",
    }
    if executor is None:
        response["error"] = "当前节点未绑定算子类"
    else:
        response["running_tasks"] = executor.running_tasks
        try:
            response["operator"] = executor.get_extra_info()
            supervisor = getattr(executor, "business_supervisor", None)
            if supervisor is not None:
                response["business"] = supervisor.business_state()
        except Exception as error:
            response["status"] = "error"
            response["error"] = str(error)
    return response


def handle_info(
    connection: socket.socket,
    node_id: str,
    executor: Optional[OperatorExecutor],
) -> None:
    send_json(connection, collect_info(node_id, executor))


def handle_run(
    connection: Optional[socket.socket],
    message: dict[str, Any],
    node_id: str,
    executor: Optional[OperatorExecutor],
    publish_event=None,
    send_response: Optional[Callable[[dict[str, Any]], None]] = None,
    operator_name: Optional[str] = None,
) -> bool:
    sender = EventSender(
        connection,
        node_id,
        message.get("pipeline_id"),
        publish_event,
        send_response,
        operator_name,
    )
    if executor is None:
        sender.send(
            {
                "type": "run_error",
                "node_id": node_id,
                "error": "当前节点未绑定算子类",
            }
        )
        return False
    failed = False

    def send_event(event):
        nonlocal failed
        if event.get("type") == "run_error":
            failed = True
        sender.send(event)

    completed = executor.run(message, send_event, connection=connection)
    if not completed and not failed:
        failed = True
        sender.publish(make_run_event(
            message,
            "run_error",
            "error",
            error="C2C 上游连接已断开",
        ))
    return completed and not failed


def handle_call(
    connection: Optional[socket.socket],
    message: dict[str, Any],
    node_id: str,
    executor: Optional[OperatorExecutor],
    publish_event=None,
    send_response: Optional[Callable[[dict[str, Any]], None]] = None,
    operator_name: Optional[str] = None,
) -> None:
    sender = EventSender(
        connection,
        node_id,
        message.get("pipeline_id"),
        publish_event,
        send_response,
        operator_name,
    )
    if executor is None:
        sender.send({"type": "call_error", "status": "error", "error": "当前节点未绑定算子类"})
        return
    request_id = message.get("request_id")
    executor.call(
        message,
        lambda event: sender.send({
            **event,
            **({"request_id": request_id} if request_id else {}),
        }),
        connection=connection,
    )


def handle_operator_request(
    message: dict[str, Any],
    node_id: str,
    executor: Optional[OperatorExecutor],
    publish_event,
    send_response: Callable[[dict[str, Any]], None],
    connection: Optional[socket.socket] = None,
) -> None:
    """统一执行本地与网络到达目标算子后的业务指令。"""
    message_type = message.get("type")
    operator_name = executor.operator_name if executor is not None else None
    if message_type == "run":
        completed = handle_run(
            connection,
            message,
            node_id,
            executor,
            publish_event,
            send_response,
            operator_name,
        )
        if completed:
            event = EventSender(
                connection=None,
                node_id=node_id,
                pipeline_id=message.get("pipeline_id"),
                publish_event=publish_event,
                send_response=send_response,
                operator_name=operator_name,
            )
            event.send(make_run_event(message, "run_end", "completed"))
        return
    if message_type == "call":
        handle_call(
            connection,
            message,
            node_id,
            executor,
            publish_event,
            send_response,
            operator_name,
        )
        send_response({
            "type": "call_end",
            "node_id": node_id,
            "request_id": message.get("request_id"),
        })
        return
    if message_type == "close_session":
        response = {"type": "close_session_ack", "node_id": node_id}
        try:
            close_workspace = getattr(executor, "close_workspace", None)
            if callable(close_workspace):
                close_workspace(message["session_id"])
            response["status"] = "ok"
        except Exception as error:
            response.update(status="error", error=str(error))
        send_response(response)
        return
    raise ValueError(f"不支持的算子指令: {message_type}")

