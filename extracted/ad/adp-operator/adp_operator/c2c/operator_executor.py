import inspect
import logging
import queue
import socket
import threading
import time
from typing import Any, Optional

import psutil

from adp_operator.c2c.log_stream import (
    attach_socket_log_handler,
    detach_socket_log_handler,
)
from adp_operator.c2c.operator_metadata import extract_operator_info
from adp_operator.c2c.operator import C2COperatorBase
from adp_operator.c2c.run_queue import RunMessage
from adp_operator.c2c.protocol import connection_closed, make_run_event
from adp_operator.c2c.socket_channel import open_tcp_channel


def prepare_init_args(operator_class: type, init_args: dict[str, Any]) -> dict[str, Any]:
    prepared = dict(init_args)
    if "llm_serving" not in prepared:
        return prepared

    parameters = inspect.signature(operator_class).parameters.values()
    accepts_llm_serving = any(
        parameter.name == "llm_serving"
        or parameter.kind == inspect.Parameter.VAR_KEYWORD
        for parameter in parameters
    )
    if not accepts_llm_serving:
        prepared.pop("llm_serving")
    return prepared


def prepare_run_args(operator_class: type, run_args: dict[str, Any]) -> dict[str, Any]:
    parameters = inspect.signature(operator_class.run).parameters.values()
    if any(parameter.kind == inspect.Parameter.VAR_KEYWORD for parameter in parameters):
        return dict(run_args)

    supported = {
        parameter.name
        for parameter in parameters
        if parameter.name not in {"self", "storage"}
        and parameter.kind
        in (inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY)
    }
    return {name: value for name, value in run_args.items() if name in supported}


class OperatorExecutor:
    def __init__(
        self,
        operator_class: type,
        node_id: str,
    ):
        self.operator_class = operator_class
        self.business_controller = None
        self._missing_dependencies = lambda: []
        self.node_id = node_id
        self._operator_info: Optional[dict[str, Any]] = None
        self._operator_info_lock = threading.Lock()
        self._task_queue: queue.Queue[Optional[RunMessage]] = queue.Queue()
        self._stop_event = threading.Event()
        self._queue_lock = threading.Lock()
        self._tasks: dict[int, RunMessage] = {}
        self._active_task: Optional[RunMessage] = None
        self._run_started_at: Optional[float] = None
        self._run_finished_at: Optional[float] = None
        self.business_execution_lock = threading.Lock()
        self.run_handler = None
        self._probe_handler = None
        self._worker = threading.Thread(
            target=self._run_worker,
            name=f"c2c-{node_id}-business",
            daemon=True,
        )
        self._worker.start()

    @property
    def running_tasks(self) -> int:
        with self._queue_lock:
            return int(self._active_task is not None)

    @property
    def operator_name(self) -> str:
        return self.operator_class.__name__

    @property
    def current_operator_class(self):
        return self.operator_class

    @property
    def missing_dependencies(self):
        resolver = getattr(self, "resolve_missing_dependencies", None)
        if callable(resolver):
            dependencies = tuple(
                getattr(self.current_operator_class, "dependent", ())
            )
            return lambda: resolver(dependencies)
        return self._missing_dependencies

    @missing_dependencies.setter
    def missing_dependencies(self, value):
        self._missing_dependencies = value

    @property
    def probe_handler(self):
        return self._probe_handler

    @probe_handler.setter
    def probe_handler(self, value):
        self._probe_handler = value

    def get_extra_info(self) -> dict[str, Any]:
        with self._operator_info_lock:
            if self._operator_info is None:
                self._operator_info = extract_operator_info(self.operator_class)
            info = dict(self._operator_info)
        info.update(self.get_runtime_info())
        working_directory = getattr(
            self,
            "frontend_directory",
            getattr(self, "working_directory", None),
        )
        info["frontend_app"] = bool(
            working_directory
            and (working_directory / "frontend" / "index.html").is_file()
        )
        return info

    def get_runtime_info(self) -> dict[str, Any]:
        missing = self.missing_dependencies()
        with self._queue_lock:
            running_tasks = int(self._active_task is not None)
            run_started_at = self._run_started_at
            run_finished_at = self._run_finished_at
        info = {
            **self.operator_class.get_extra_info(),
            "weight": getattr(self.current_operator_class, "weight", "medium"),
            "dependent": list(getattr(self.current_operator_class, "dependent", ())),
            "missing_dependencies": missing,
            "dependency_ready": not missing,
            "tcp_neighbors": getattr(self, "tcp_neighbors", lambda: [])(),
            "bridge_neighbors": getattr(self, "bridge_neighbors", lambda: [])(),
            "bridge_observed_at": time.time(),
            "c2c_capabilities": list(
                getattr(self.current_operator_class, "c2c_capabilities", ())
            ),
            "running_tasks": running_tasks,
            "run_started_at": run_started_at,
            "run_finished_at": run_finished_at,
        }
        remote_services = getattr(self, "remote_services", None)
        if callable(remote_services):
            info["remote_services"] = remote_services()
        remote_directory_revision = getattr(
            self, "remote_directory_revision", None
        )
        if callable(remote_directory_revision):
            info["remote_directory_revision"] = (
                remote_directory_revision()
            )
        return info

    def scan(self) -> list[dict[str, Any]]:
        return self.current_operator_class.scan(self.operator_config)

    def _mark_active(self) -> None:
        method = getattr(self.current_operator_class, "mark_active", None)
        if callable(method):
            method()

    def _mark_idle(self) -> None:
        method = getattr(self.current_operator_class, "mark_idle", None)
        if callable(method):
            method()

    def run(self, message: dict[str, Any], send_event, connection: Optional[socket.socket] = None) -> bool:
        return self._enqueue(message, send_event, connection)

    def call(self, message: dict[str, Any], send_event, connection: Optional[socket.socket] = None) -> bool:
        if self._stop_event.is_set():
            send_event({
                "type": "call_error",
                "status": "error",
                "request_id": message.get("request_id"),
                "error": "服务已停止",
            })
            return False
        send_event({
            "type": "call_accepted",
            "status": "accepted",
            "request_id": message.get("request_id"),
            "method": message.get("method"),
        })

        def cancelled() -> bool:
            return self._stop_event.is_set() or (
                connection is not None and connection_closed(connection)
            )

        self._execute(message, send_event, cancelled=cancelled)
        return not cancelled()

    def _enqueue(self, message, send_event, connection) -> bool:
        task = RunMessage(
            message=message,
            send_event=send_event,
            connection=connection,
            run_handler=self.run_handler,
        )
        return self._enqueue_task(task)

    def _enqueue_task(self, task: RunMessage) -> bool:
        with self._queue_lock:
            if self._stop_event.is_set():
                self._send_error(task, "服务已停止")
                return False
            self._tasks[id(task)] = task
            self._mark_active()
            self._task_queue.put(task)
            if task.message.get("type") == "run":
                task.send_event(make_run_event(
                    task.message, "run_ack", "received"
                ))
            elif task.message.get("type") == "call":
                task.send_event({
                    "type": "call_accepted",
                    "status": "accepted",
                    "request_id": task.message.get("request_id"),
                    "method": task.message.get("method"),
                })
        while not task.done.wait(0.1):
            if (
                task.connection is not None
                and connection_closed(task.connection)
            ):
                task.cancelled.set()
                return False
        return not task.cancelled.is_set()

    def stop(self, timeout: Optional[float] = None) -> None:
        with self._queue_lock:
            if self._stop_event.is_set():
                return
            self._stop_event.set()
            while True:
                try:
                    task = self._task_queue.get_nowait()
                except queue.Empty:
                    break
                try:
                    self._send_error(task, "服务已停止")
                except Exception:
                    pass
                finally:
                    task.cancelled.set()
                    task.done.set()
                    self._tasks.pop(id(task), None)
                    self._task_queue.task_done()
            self._task_queue.put(None)
        if self._worker is not threading.current_thread():
            self._worker.join(timeout)

    def _run_worker(self) -> None:
        while True:
            task = self._task_queue.get()
            if task is None:
                self._task_queue.task_done()
                return
            with self._queue_lock:
                self._active_task = task
                self._run_started_at = time.time()
            waiting_for_resources = False
            while (
                task.message.get("type") == "run"
                and not task.cancelled.is_set()
                and not self._stop_event.is_set()
            ):
                try:
                    resource_usage = psutil.cpu_percent(interval=0.2)
                except Exception as error:
                    logging.warning("[资源] 使用率检测失败，任务继续执行: %s", error)
                    break
                if resource_usage <= 80:
                    if waiting_for_resources:
                        logging.info(
                            "[资源] CPU 使用率已恢复至 %.1f%%，开始执行任务",
                            resource_usage,
                        )
                    break
                logging.info(
                    "[资源] CPU 使用率 %.1f%% 超过 80%%，任务继续等待",
                    resource_usage,
                )
                waiting_for_resources = True
                for _ in range(10):
                    if self._stop_event.wait(1) or task.cancelled.is_set():
                        break
            handler, loggers = attach_socket_log_handler(task.send_event)
            try:
                if task.cancelled.is_set():
                    continue
                if self._stop_event.is_set():
                    self._send_error(task, "服务已停止")
                else:
                    with self.business_execution_lock:
                        if task.message.get("type") == "run":
                            task.send_event(make_run_event(
                                task.message, "run_start", "started"
                            ))
                        if task.message.get("type") == "channel":
                            open_tcp_channel(
                                task.connection,
                                task.message,
                                task.message["_channel_port"],
                            )
                        elif (
                            task.message.get("type") == "run"
                            and task.run_handler is not None
                        ):
                            task.send_event(make_run_event(
                                task.message, "run_running", "running"
                            ))
                            result = task.run_handler(
                                task.message, task.connection
                            )
                            if (
                                task.connection is not None
                                and connection_closed(task.connection)
                            ):
                                task.cancelled.set()
                            if not task.cancelled.is_set():
                                task.send_event(make_run_event(
                                    task.message,
                                    "run_result",
                                    "ok",
                                    result=result,
                                ))
                        else:
                            self._run_task(task)
            except ConnectionAbortedError:
                task.cancelled.set()
                logging.info(
                    "[运行] C2C 上游连接已断开: %s",
                    self.node_id,
                )
            except Exception as error:
                logging.exception("[运行] 算子 %s 的消息处理失败", self.node_id)
                if task.connection is not None and connection_closed(task.connection):
                    task.cancelled.set()
                if not task.cancelled.is_set():
                    self._send_error(task, str(error))
            finally:
                detach_socket_log_handler(handler, loggers)
                task.done.set()
                with self._queue_lock:
                    self._active_task = None
                    self._run_finished_at = time.time()
                    self._tasks.pop(id(task), None)
                    if not self._tasks:
                        self._mark_idle()
                self._task_queue.task_done()
                task = None

    def _run_task(self, task: RunMessage) -> None:
        operator_class = task.operator_class or self.operator_class
        self._execute(
            task.message,
            task.send_event,
            cancelled=task.cancelled.is_set,
            operator_class=operator_class,
        )

    @staticmethod
    def _send_error(task: RunMessage, error: str) -> None:
        if task.message.get("type") == "channel":
            task.send_event({
                "type": "channel_ack",
                "channel": task.message.get("channel"),
                "status": "error",
                "error": error,
            })
            return
        if task.message.get("type") == "call":
            task.send_event({
                "type": "call_error",
                "status": "error",
                "request_id": task.message.get("request_id"),
                "error": error,
            })
            return
        task.send_event(make_run_event(
            task.message, "run_error", "error", error=error
        ))

    def _execute(
        self,
        message: dict[str, Any],
        send_event,
        cancelled=lambda: False,
        operator_class=None,
    ) -> None:
        operator_class = operator_class or self.operator_class
        handler = None
        loggers: list[logging.Logger] = []
        try:
            if self.missing_dependencies():
                return
            handler, loggers = attach_socket_log_handler(send_event)
            if message.get("operator_name", self.operator_name) != self.operator_name:
                raise ValueError(f"目标算子不匹配，当前节点为 {self.operator_name}")

            if not issubclass(operator_class, C2COperatorBase):
                raise TypeError("run 仅支持 C2COperatorBase 子类")

            if message.get("type") == "call":
                self._execute_call(
                    message,
                    send_event,
                    operator_class=operator_class,
                    cancelled=cancelled,
                )
                return

            config = message.get("config", {})
            if not isinstance(config, dict):
                raise ValueError("config 必须是对象")
            init_args = config.get("init", {})
            run_args = config.get("run", {})
            storage_args = message.get("storage")
            if not isinstance(init_args, dict) or not isinstance(run_args, dict):
                raise ValueError("config.init 和 config.run 必须是对象")
            if storage_args is not None and not isinstance(storage_args, dict):
                raise ValueError("storage 必须是对象")
            if "storage" in run_args:
                raise ValueError("storage 由顶层 storage 参数构造")

            logging.info(
                "[算子接收] operator=%s pipeline_id=%s has_storage=%s "
                "init_keys=%s use_llm=%s use_vlm=%s",
                self.operator_name,
                message.get("pipeline_id"),
                storage_args is not None,
                sorted(init_args),
                bool(init_args.get("use_llm")),
                bool(init_args.get("use_vlm")),
            )

            send_event(make_run_event(message, "run_running", "running"))

            logging.info("[运行] 开始执行算子 %s", self.node_id)
            prepared_init = dict(init_args)
            prepared_run = dict(run_args)
            storage = None
            if storage_args is not None:
                from adp_operator.core.run_and_load_node_info import (
                    run_and_load_node_info,
                )

                node = {"config": {"init": prepared_init, "run": prepared_run}}
                run_and_load_node_info(
                    storage_args.get("parent_pipeline_id"),
                    storage_args.get("pipeline_id"),
                    node,
                    storage_config=dict(storage_args),
                )
                prepared_init = node["config"]["init"]
                prepared_run = node["config"]["run"]
                storage = prepared_run.pop("storage")
            operator = operator_class(
                **prepare_init_args(operator_class, prepared_init)
            )
            c2c_connection = getattr(self, "c2c_connection", None)
            c2c_context = getattr(self, "c2c_context", None)
            if c2c_context is not None:
                operator.bind_c2c(c2c_context)
                with c2c_context.execution(
                    message["session_id"],
                    cancelled=cancelled,
                ):
                    result = operator.run(
                        storage=storage,
                        **prepare_run_args(operator_class, prepared_run),
                    )
            else:
                if c2c_connection is not None:
                    operator.c2c = c2c_connection
                result = operator.run(
                    storage=storage,
                    **prepare_run_args(operator_class, prepared_run),
                )
            logging.info("[运行] 算子 %s 执行完成", self.node_id)

            detach_socket_log_handler(handler, loggers)
            handler = None
            loggers = []
            send_event(make_run_event(
                message, "run_result", "ok", result=result
            ))
        except Exception as error:
            logging.exception("[运行] 算子 %s 执行失败", self.node_id)
            if message.get("type") == "call":
                send_event({
                    "type": "call_error",
                    "status": "error",
                    "request_id": message.get("request_id"),
                    "error": str(error),
                })
            else:
                send_event(make_run_event(
                    message, "run_error", "error", error=str(error)
                ))
        finally:
            if handler is not None:
                detach_socket_log_handler(handler, loggers)

    def _execute_call(
        self,
        message: dict[str, Any],
        send_event,
        *,
        operator_class=None,
        cancelled=lambda: False,
    ) -> None:
        operator_class = operator_class or self.operator_class
        method_name = message.get("method")
        args = message.get("args", [])
        kwargs = message.get("kwargs", {})
        if not isinstance(method_name, str) or not method_name or method_name.startswith("_"):
            raise ValueError("method 必须是公开方法名")
        if not isinstance(args, list) or not isinstance(kwargs, dict):
            raise ValueError("args 必须是数组，kwargs 必须是对象")
        method_definition = vars(operator_class).get(method_name)
        if not inspect.isfunction(method_definition):
            raise ValueError(f"不支持调用方法: {method_name}")
        operator = operator_class()
        c2c_connection = getattr(self, "c2c_connection", None)
        c2c_context = getattr(self, "c2c_context", None)
        if c2c_context is not None:
            operator.bind_c2c(c2c_context)
        elif c2c_connection is not None:
            operator.c2c = c2c_connection
        request_id = message.get("request_id")
        correlation = {"request_id": request_id} if request_id else {}
        send_event({
            "type": "call_ack",
            "status": "running",
            "method": method_name,
            **correlation,
        })
        if c2c_context is not None:
            with c2c_context.execution(
                message["session_id"], cancelled=cancelled
            ):
                result = getattr(operator, method_name)(*args, **kwargs)
        else:
            result = getattr(operator, method_name)(*args, **kwargs)
        send_event({
            "type": "call_result",
            "status": "ok",
            "method": method_name,
            "result": result,
            **correlation,
        })

