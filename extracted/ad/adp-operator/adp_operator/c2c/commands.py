"""与网络入口无关的 C2C 指令实现。"""
from __future__ import annotations


import logging
import threading
import time
import uuid
from pathlib import Path

from adp_operator.c2c.file_stream import pull_file_contents


def output_event(event, prefix=""):
    text = event.get("message", event)
    result = repr(event.get("result"))
    if event.get("type") == "run_result" and len(result) > 200:
        text = {**event, "result": f"{result[:197]}..."}
    lines = str(text).splitlines() or [""]
    if event.get("type") == "log":
        logger = logging.getLogger(event.get("logger") or __name__)
        level = getattr(logging, str(event.get("level", "INFO")).upper(), logging.INFO)
        if not isinstance(level, int):
            level = logging.INFO
        logger.disabled = False
        if logger.getEffectiveLevel() > level:
            logger.setLevel(level)
        if not logger.hasHandlers():
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
            logger.addHandler(handler)
            logger.propagate = False
        logger.log(level, "\n".join(f"{prefix}{line}" for line in lines))
        return
    print("\n".join(f"{prefix}{line}" for line in lines), flush=True)


class C2CCommands:
    """统一实现 C2C 的运行、调用和文件指令。"""

    def __init__(self, transport, session_id: str | None = None) -> None:
        self.transport = transport
        self.session_id = session_id or uuid.uuid4().hex
        self._operators: set[str] = set()
        self._operator_routes: dict[str, list[str]] = {}
        self._closed = False

    def can_reach(self, operator_name: str) -> bool:
        return self.transport.can_reach(operator_name, self.session_id)

    def probe(
        self,
        payload: dict,
        timeout: float = 10,
        multiple: bool = False,
    ):
        return self.transport.probe(
            payload, self.session_id, timeout, multiple=multiple
        )

    def route_probe_group(self, operator_name: str, timeout: float = 10):
        return self.transport.route_probe_group(
            operator_name, self.session_id, timeout
        )

    def create_operator_environment(self, operator_name: str, *, route=None) -> dict:
        return self._single(operator_name, {
            "type": "operator_environment_create",
            "operator_name": operator_name,
            **self._target(route),
        }, "operator_environment_create_ack")

    def install_operator_package(
        self, operator_name: str, package: str, version: str, *, route=None,
    ) -> dict:
        return self._single(operator_name, {
            "type": "operator_environment_install",
            "operator_name": operator_name,
            "package": package,
            "version": version,
            **self._target(route),
        }, "operator_environment_install_ack")

    def check_operator_package(
        self, operator_name: str, package: str, version: str | None = None,
        *, route=None,
    ) -> dict:
        return self._single(operator_name, {
            "type": "operator_environment_check",
            "operator_name": operator_name,
            "package": package,
            "version": version,
            **self._target(route),
        }, "operator_environment_check_ack")

    def create_generation_environment(
        self, operator_name: str, generation_instance_id: str, *, route=None,
    ) -> dict:
        return self._single(operator_name, {
            "type": "generation_environment_create",
            "operator_name": operator_name,
            "generation_instance_id": generation_instance_id,
            **self._target(route),
        }, "generation_environment_create_ack")

    def install_generation_package(
        self,
        operator_name: str,
        generation_instance_id: str,
        package: str,
        version: str,
        *,
        route=None,
    ) -> dict:
        return self._single(operator_name, {
            "type": "generation_environment_install",
            "operator_name": operator_name,
            "generation_instance_id": generation_instance_id,
            "package": package,
            "version": version,
            **self._target(route),
        }, "generation_environment_install_ack")

    def check_generation_package(
        self,
        operator_name: str,
        generation_instance_id: str,
        package: str,
        version: str | None = None,
        *,
        route=None,
    ) -> dict:
        return self._single(operator_name, {
            "type": "generation_environment_check",
            "operator_name": operator_name,
            "generation_instance_id": generation_instance_id,
            "package": package,
            "version": version,
            **self._target(route),
        }, "generation_environment_check_ack")

    def restart_generation(
        self, operator_name: str, generation_instance_id: str, *, route=None,
    ) -> dict:
        return self._single(operator_name, {
            "type": "generation_restart",
            "operator_name": operator_name,
            "generation_instance_id": generation_instance_id,
            **self._target(route),
        }, "generation_restart_ack")

    def call(
        self,
        operator_name: str,
        method: str,
        *args,
        c2c_route: list[str] | None = None,
        **kwargs,
    ):
        if c2c_route is None and not self.can_reach(operator_name):
            return None
        result = None
        result_received = False
        for event in self._request(operator_name, {
            "type": "call",
            "operator_name": operator_name,
            "method": method,
            "args": list(args),
            "kwargs": kwargs,
            **self._target(c2c_route),
        }, {"call_end", "call_error"}):
            if event.get("type") == "log":
                output_event(event)
                continue
            if event.get("type") == "call_error":
                raise RuntimeError(event.get("error", "C2C 方法调用失败"))
            if event.get("type") == "call_result":
                result = event.get("result")
                result_received = True
            if event.get("type") == "call_end":
                if not result_received:
                    raise RuntimeError(f"方法 {operator_name}.{method} 未返回结果")
                return result
        raise RuntimeError(f"方法 {operator_name}.{method} 的事件流异常结束")

    def run(self, message: dict, on_event=None):
        operator_name = message["operator_name"]
        message = {**message, "type": "run"}
        result = None
        for event in self._request(
            operator_name, message, {"run_end", "run_error"}
        ):
            event_type = event.get("type")
            if event_type == "run_end" and result is None:
                event = {
                    "type": "run_error",
                    "status": "error",
                    "operator_name": operator_name,
                    "pipeline_id": message.get("pipeline_id"),
                    "error": f"算子 {operator_name} 运行失败，未返回结果",
                }
                event_type = "run_error"
            if event_type in ("run_result", "run_error"):
                result = event
            if on_event is None:
                output_event(event)
            else:
                on_event(event)
            if event_type == "run_error":
                return result
            if event_type == "run_end":
                return result
        raise RuntimeError(f"算子 {operator_name} 的事件流异常结束")

    def kill_pipeline(
        self,
        operator_name: str,
        pipeline_id: str,
        *,
        route: list[str] | None = None,
    ) -> dict:
        if not isinstance(pipeline_id, str) or not pipeline_id:
            raise ValueError("pipeline_id 必须是非空字符串")
        response = None
        for event in self._request(operator_name, {
            "type": "kill",
            "operator_name": operator_name,
            "pipeline_id": pipeline_id,
            **self._target(route),
        }, {"kill_ack"}):
            response = event
        if response is None or response.get("type") != "kill_ack":
            raise RuntimeError("Pipeline 终止响应无效")
        return response

    def business(
        self,
        operator_name: str,
        action: str = "state",
        *,
        instance_id: str | None = None,
        route: list[str] | None = None,
        on_event=None,
    ) -> dict:
        if action not in {"state", "create", "start", "stop", "terminate"}:
            raise ValueError("业务层操作必须是 state、create、start、stop 或 terminate")
        if action in {"stop", "terminate"} and (
            not isinstance(instance_id, str) or not instance_id
        ):
            raise ValueError(f"{action} 必须提供 Generation instance_id")
        if action == "start" and instance_id is not None and (
            not isinstance(instance_id, str) or not instance_id
        ):
            raise ValueError("Generation instance_id 无效")
        message_type = f"business_{action}"
        message = {
            "type": message_type,
            "operator_name": operator_name,
            **self._target(route),
        }
        if instance_id is not None:
            message["generation_instance_id"] = instance_id
        response = None
        for event in self._request(
            operator_name, message, {f"{message_type}_ack"}
        ):
            if callable(on_event):
                on_event(event)
            response = event
        if response is None or response.get("type") != f"{message_type}_ack":
            raise RuntimeError(f"{message_type} 最终响应无效")
        if response.get("status") == "error":
            raise RuntimeError(response.get("error", "C2C 请求失败"))
        return response

    def transfer_file(
        self,
        operator_name: str,
        path,
        filename: str,
        *,
        route: list[str] | None = None,
    ) -> str:
        target = self._target(route)
        self._operators.add(route[-1] if route is not None else operator_name)
        return self.transport.transfer_file(
            operator_name,
            self.session_id,
            Path(path),
            filename,
            route=target.get("route"),
        )

    def pull_file(
        self, operator_name: str, filename: str, output, *,
        cancelled=lambda: False, on_progress=None, on_retry=None, on_connection=None,
        parallelism: int = 1,
    ) -> dict:
        """通过 file_stream 拉取远端开放的文件，写入空的二进制输出。"""
        return pull_file_contents(
            self.transport.open_file_pull,
            {
                "type": "file_stream",
                "direction": "pull",
                "operator_name": operator_name,
                "session_id": self.session_id,
                "filename": filename,
            },
            output,
            cancelled=cancelled,
            on_progress=on_progress,
            on_retry=on_retry,
            on_connection=on_connection,
            parallelism=parallelism,
        )

    def sync_files(
        self,
        operator_name: str,
        targets: list[str],
        *,
        route: list[str] | None = None,
    ) -> dict:
        targets = list(dict.fromkeys(targets))
        if not targets:
            return {}
        self._operators.update(targets)
        response = self._single(operator_name, {
            "type": "sync_files",
            "operator_name": operator_name,
            "targets": targets,
            **self._target(route),
        }, "sync_files_ack")
        return response["synchronized"]

    def close(self) -> None:
        if self._closed:
            return
        error = None
        try:
            for operator_name in self._operators:
                try:
                    self._single(operator_name, {
                        "type": "close_session",
                        "operator_name": operator_name,
                        **self._target(self._operator_routes.get(operator_name)),
                    }, "close_session_ack")
                except Exception as exc:
                    error = error or exc
        finally:
            self._closed = True
            self.transport.close()
        if error is not None:
            raise error

    def close_best_effort(self, budget: float = 2.0) -> None:
        """Release the execution scope now; attempt session cleanup in the background."""
        if self._closed:
            return
        self._closed = True
        operators = tuple(self._operators)
        routes = dict(self._operator_routes)
        transport = self.transport
        session_id = self.session_id
        if not operators:
            transport.close()
            return

        def cleanup() -> None:
            deadline = time.monotonic() + budget
            def close_operator(operator_name: str, route: list[str]) -> None:
                try:
                    message = {
                        "type": "close_session",
                        "operator_name": operator_name,
                        "route": route,
                        "_cleanup_deadline": deadline,
                        "request_id": uuid.uuid4().hex,
                    }
                    for response in transport.request(
                        operator_name, message, session_id,
                        {"close_session_ack"},
                    ):
                        if response.get("type") == "close_session_ack":
                            break
                except Exception as error:
                    logging.debug(
                        "[会话] 尽力清理失败: operator=%s session_id=%s error=%s",
                        operator_name, session_id, error,
                    )

            try:
                workers = [
                    threading.Thread(
                        target=close_operator,
                        args=(operator_name, routes[operator_name]),
                        name="c2c-close-session",
                        daemon=True,
                    )
                    for operator_name in operators if operator_name in routes
                ]
                for worker in workers:
                    worker.start()
                for worker in workers:
                    worker.join(max(0.0, deadline - time.monotonic()))
            finally:
                transport.close()

        try:
            threading.Thread(
                target=cleanup,
                name="c2c-session-cleanup",
                daemon=True,
            ).start()
        except RuntimeError:
            transport.close()

    def _single(self, operator_name: str, message: dict, response_type: str) -> dict:
        response = None
        for event in self._request(operator_name, message, {response_type}):
            response = event
        if response is None:
            raise RuntimeError(f"{message['type']} 未收到响应")
        if response.get("type") != response_type:
            if response.get("status") == "error":
                raise RuntimeError(
                    f"{message['type']} 在节点 "
                    f"{response.get('node_id') or '未知'} 失败: "
                    f"{response.get('error') or '未提供原因'} "
                    f"(响应类型={response.get('type') or '未知'})"
                )
            raise RuntimeError(
                f"{message['type']} 响应类型无效: "
                f"期望={response_type} 实际={response.get('type') or '未知'}"
            )
        if response.get("status") == "error":
            raise RuntimeError(response.get("error", "C2C 请求失败"))
        return response

    def _request(
        self,
        operator_name: str,
        message: dict,
        terminal_types: set[str],
    ):
        target = self._target(message.get("route"))
        route = target.get("route")
        self._operators.add(
            route[-1] if route is not None else operator_name
        )
        if route is not None:
            self._operator_routes[route[-1]] = list(route)
        yield from self.transport.request(
            operator_name,
            {
                **message,
                **target,
                "request_id": message.get("request_id") or uuid.uuid4().hex,
            },
            self.session_id,
            terminal_types,
        )

    @staticmethod
    def _target(
        route: list[str] | None,
    ) -> dict:
        if route is None:
            return {}
        if (
            not isinstance(route, list)
            or not route
            or not all(isinstance(item, str) and item for item in route)
        ):
            raise ValueError("明确目标路由必须提供非空 instance_id 路径")
        if len(route) != len(set(route)):
            raise ValueError("明确目标路由不能包含重复节点")
        return {
            "route": list(route),
        }

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
