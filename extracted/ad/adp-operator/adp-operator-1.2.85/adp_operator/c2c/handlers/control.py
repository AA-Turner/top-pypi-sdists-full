import logging
import socket
import time

from adp_operator.c2c.protocol import read_json_response, send_json


def handle_kill(message, node_id, executor, registry, send_response) -> None:
    pipeline_id = message["pipeline_id"]
    tasks = []
    if executor is not None:
        candidates = getattr(
            executor, "executors_by_name", {None: executor}
        ).values()
        for candidate in candidates:
            with candidate._queue_lock:
                tasks.extend(
                    task for task in candidate._tasks.values()
                    if task.message.get("pipeline_id") == pipeline_id
                )
        for task in tasks:
            task.cancelled.set()
            if task.connection is not None:
                try:
                    task.connection.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
        deadline = time.monotonic() + 5
        for task in tasks:
            task.done.wait(max(0, deadline - time.monotonic()))

    killed = len(tasks)
    pending = sum(not task.done.is_set() for task in tasks)
    errors = []
    if not message.get("local_only"):
        for peer_id in registry.snapshot_for(None):
            if peer_id == node_id:
                continue
            try:
                with registry.open_connection(peer_id, timeout=5) as remote:
                    remote.settimeout(None)
                    send_json(remote, {
                        "type": "kill",
                        "pipeline_id": pipeline_id,
                        "identifier": peer_id,
                        "local_only": True,
                    })
                    result = read_json_response(remote)
                if (
                    result.get("type") != "kill_ack"
                    or result.get("status") != "ok"
                ):
                    raise RuntimeError(result.get("error", "终止确认失败"))
                killed += result["killed_tasks"]
            except Exception as error:
                errors.append(f"{peer_id}: {error}")

    response = {
        "type": "kill_ack",
        "pipeline_id": pipeline_id,
        "status": "error" if errors else "ok",
        "killed_tasks": killed,
        "pending_tasks": pending,
    }
    if errors:
        response["error"] = "; ".join(errors)
    if killed > 1:
        logging.info(
            "[终止] 处理完成 pipeline_id=%s status=%s killed_tasks=%s",
            pipeline_id,
            response["status"],
            killed,
        )
    if pending:
        logging.warning(
            "[终止] 取消等待超时，任务将在后台退出: "
            "pipeline_id=%s pending_tasks=%s",
            pipeline_id,
            pending,
        )
    send_response(response)
