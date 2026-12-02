"""目录型算子 member 调度器。

该类运行在业务 Generation 中，通过内部控制指令让所属 C2C 底层
动态挂载算子 member；每个 member 的实际业务仍运行在独立 Generation。
"""

from __future__ import annotations

import hashlib
import json
import logging
import tempfile
import threading
import time
from email.parser import BytesParser
from email.policy import default as email_policy
from pathlib import Path
from typing import Any, Iterable

from adp_operator.c2c.operator import PermanentOperator, normalize_operator_weight
from adp_operator.operators.operator_directory_watch import (
    OperatorDirectoryWatchMixin,
)
from adp_operator.operators.adp_operator_installer import OperatorInstallerMixin


logger = logging.getLogger(__name__)


class AdpOperatorDispatch(
    OperatorDirectoryWatchMixin,
    OperatorInstallerMixin,
    PermanentOperator,
):
    """从指定目录安装、挂载并回收算子 member。"""

    c2c_capabilities = ("operator_dispatch",)
    operator_directory: list[Path] | Path
    enable_operator_upload = False
    generation_isolated_workspace = False

    PIPELINE_LEASE_TIMEOUT_SECONDS = 7200
    operator_weight = "medium"
    def __init__(self, operator_directory: str | Path | list[str | Path] | None = None) -> None:
        import adp_operator

        self.root = Path(adp_operator.__file__).resolve().parent.parent
        directories = self.operator_directory if operator_directory is None else operator_directory
        if isinstance(directories, (str, Path)):
            directories = [directories]
        if not isinstance(directories, (list, tuple)) or not directories:
            raise ValueError("operator_directory 必须是目录或非空目录列表")
        self.operator_directory = list(dict.fromkeys(
            Path(directory).expanduser().resolve() for directory in directories
        ))
        for directory in self.operator_directory:
            directory.mkdir(parents=True, exist_ok=True)
            if not directory.is_dir():
                raise NotADirectoryError(f"算子目录无效: {directory}")
        self.operator_config_path = self.operator_directory[0] / "operator.json"
        self._client = None
        self._operator_start_locks: dict[str, threading.Lock] = {}
        self._operator_start_locks_lock = threading.Lock()
        self._lease_lock = threading.Lock()
        self._pipeline_generations: dict[str, dict[str, str]] = {}
        self._install_lock = threading.Lock()
        if not self.operator_config_path.is_file():
            self._write_operator_config()

    def bind_client(self, client) -> None:
        """绑定常驻 C2CClient，监听节点状态并管理一次性闲置定时器。"""
        self._client = client
        client.executor.run_handler = self._run_bound
        client.executor.call = self._handle_call
        client.executor.probe_handler = self.probe
        client.executor.scan = self.scan
        self._start_operator_directory_watch(
            client.stop_event, client.start_thread
        )

    @classmethod
    def get_extra_info(cls) -> dict[str, Any]:
        http_routes = [{
            "method": "GET",
            "path": f"/{cls.__name__}/operators/",
            "handler": "http_operators",
        }]
        if cls.enable_operator_upload:
            http_routes.append({
                "method": "POST",
                "path": f"/{cls.__name__}/upload",
                "handler": "upload_operator",
            })
        return {"http_routes": http_routes}

    def http_operators(self, request: dict[str, Any]) -> dict[str, Any]:
        del request
        return {"status": 200, "body": self.scan()}

    def upload_operator(self, request: dict[str, Any]) -> dict[str, Any]:
        try:
            filename, content = self._read_uploaded_operator(request)
            with tempfile.TemporaryDirectory(
                prefix="adp-operator-upload-"
            ) as directory:
                path = Path(directory) / filename
                path.write_bytes(content)
                with self._install_lock:
                    result = self.install(path.parent, path.name)
                    self.schedule_operator_reload()
        except (OSError, RuntimeError, ValueError) as error:
            return {"status": 400, "body": {"error": str(error)}}
        return {"status": 200, "body": result}

    @staticmethod
    def _read_uploaded_operator(
        request: dict[str, Any],
    ) -> tuple[str, bytes]:
        headers = request.get("headers") or {}
        content_type = next(
            (
                value
                for name, value in headers.items()
                if name.lower() == "content-type"
            ),
            "",
        )
        if not content_type.lower().startswith("multipart/form-data"):
            raise ValueError("Content-Type 必须是 multipart/form-data")
        body = request.get("body_bytes")
        if not isinstance(body, bytes):
            raise ValueError("上传请求缺少文件内容")

        message = BytesParser(policy=email_policy).parsebytes(
            b"Content-Type: "
            + content_type.encode("latin-1")
            + b"\r\nMIME-Version: 1.0\r\n\r\n"
            + body
        )
        for part in message.iter_parts():
            if part.get_param("name", header="content-disposition") != "file":
                continue
            filename = Path(part.get_filename() or "").name
            if not filename.lower().endswith(".zip"):
                raise ValueError("只支持上传 zip 文件")
            content = part.get_payload(decode=True)
            if not content:
                raise ValueError("上传文件为空")
            return filename, content
        raise ValueError("multipart 请求缺少 file 字段")

    def probe(self, payload: dict[str, Any]) -> bool:
        if payload.get("type") != "operator_dispatch":
            return False
        required_operators = payload.get("required_operators")
        if not isinstance(required_operators, list) or not required_operators:
            return False
        configs = self._load_operator_configs()
        return all(
            isinstance(name, str) and name in configs
            for name in required_operators
        )

    def _run_bound(self, message: dict[str, Any], connection=None) -> dict[str, Any]:
        del connection
        run = message.get("config", {}).get("run", {})
        if not isinstance(run, dict):
            raise ValueError("config.run 必须是对象")
        return self.run(
            run.get("required_operators"),
            run.get("pipeline_id", message.get("pipeline_id")),
        )

    def _handle_call(self, message: dict[str, Any], send_event, connection=None) -> None:
        del connection
        method = message.get("method")
        args = message.get("args", [])
        kwargs = message.get("kwargs", {})
        if method == "install":
            self._handle_install(message, send_event)
            return
        if method not in {
            "release",
            "stop_operator",
            "terminate_generation",
            "upload_operator",
            "http_operators",
            "operator_sources",
        }:
            send_event({
                "type": "call_error",
                "status": "error",
                "error": f"不支持调用方法: {method}",
            })
            return
        if not isinstance(args, list) or not isinstance(kwargs, dict):
            send_event({
                "type": "call_error",
                "status": "error",
                "error": "args 必须是数组，kwargs 必须是对象",
            })
            return
        send_event({"type": "call_ack", "status": "running", "method": method})
        try:
            result = getattr(self, method)(*args, **kwargs)
        except Exception as error:
            logger.exception("[调度] 方法 %s 执行失败", method)
            send_event({"type": "call_error", "status": "error", "error": str(error)})
            return
        send_event({
            "type": "call_result",
            "status": "ok",
            "method": method,
            "result": result,
        })

    def operator_sources(self, operator_names: list[str]) -> dict[str, str]:
        if not isinstance(operator_names, list):
            raise TypeError("operator_names 必须是数组")
        configs = self._load_operator_configs()
        sources = {}
        for operator_name in operator_names:
            if not isinstance(operator_name, str) or operator_name not in configs:
                continue
            module_file = configs[operator_name].get("module_file")
            if not isinstance(module_file, str):
                continue
            try:
                sources[operator_name] = Path(module_file).read_text(
                    encoding="utf-8"
                )
            except OSError:
                logger.warning(
                    "[调度] 无法读取算子源码 %s: %s",
                    operator_name,
                    module_file,
                )
        return sources

    def _acquire_generation_lease(
        self,
        operator_name: str,
        generation_instance_id: str,
        pipeline_id: str,
    ) -> dict[str, Any]:
        response = self._request_parent({
            "type": "business_lease_acquire",
            "operator_name": operator_name,
            "generation_instance_id": generation_instance_id,
            "pipeline_id": pipeline_id,
            "ttl": self.PIPELINE_LEASE_TIMEOUT_SECONDS,
        })
        if (
            response.get("type") != "business_lease_acquire_ack"
            or response.get("status") != "ok"
        ):
            raise RuntimeError(response.get("error", "设置 Generation 租约失败"))
        with self._lease_lock:
            self._pipeline_generations.setdefault(pipeline_id, {})[
                operator_name
            ] = generation_instance_id
        logger.info(
            "[租约] Pipeline %s 锁定 Generation %s/%s，最长 %s 秒",
            pipeline_id,
            operator_name,
            generation_instance_id,
            self.PIPELINE_LEASE_TIMEOUT_SECONDS,
        )
        return response.get("business") or {}

    def _release_lease(self, pipeline_id: str, reason: str) -> bool:
        with self._lease_lock:
            generations = self._pipeline_generations.pop(pipeline_id, None)
        if not generations:
            generations = {
                operator_name: generation_instance_id
                for operator_name in self._load_operator_configs()
                if (
                    generation_instance_id := self._find_pipeline_generation(
                        operator_name, pipeline_id,
                    )
                ) is not None
            }
        if not generations:
            return False
        failed = {}
        for operator_name, generation_instance_id in generations.items():
            try:
                response = self._request_parent({
                    "type": "business_lease_release",
                    "operator_name": operator_name,
                    "generation_instance_id": generation_instance_id,
                    "pipeline_id": pipeline_id,
                })
                if (
                    response.get("type") != "business_lease_release_ack"
                    or response.get("status") != "ok"
                ):
                    raise RuntimeError(response.get(
                        "error", "释放 Generation 租约失败"
                    ))
            except Exception as error:
                failed[operator_name] = generation_instance_id
                logger.warning(
                    "[租约] 释放 Generation 租约失败: "
                    "pipeline=%s operator=%s instance_id=%s error=%s",
                    pipeline_id,
                    operator_name,
                    generation_instance_id,
                    error,
                )
        if failed:
            with self._lease_lock:
                self._pipeline_generations.setdefault(
                    pipeline_id, {}
                ).update(failed)
        logger.info(
            "[租约] Pipeline %s %s，释放 Generation %s",
            pipeline_id,
            reason,
            sorted(set(generations.values()) - set(failed.values())),
        )
        return len(failed) != len(generations)

    def _request_node(self, peer_id: str, message: dict[str, Any]) -> dict[str, Any]:
        from adp_operator.c2c.protocol import read_json_response, send_json

        if self._client is None:
            raise RuntimeError("调度器尚未绑定 C2CClient")
        with self._client.registry.open_connection(peer_id, timeout=2) as connection:
            connection.settimeout(2)
            send_json(connection, {**message, "identifier": peer_id})
            return read_json_response(connection, limit=1024 * 1024)

    def _request_parent(self, message: dict[str, Any]) -> dict[str, Any]:
        from adp_operator.c2c.protocol import read_json_response, send_json

        if self._client is None:
            raise RuntimeError("调度器尚未绑定 C2CClient")
        parent_instance_id = self._client.state.parent_instance_id
        if not isinstance(parent_instance_id, str) or not parent_instance_id:
            raise RuntimeError("AdpOperatorDispatch 不在业务 Generation 中")
        with self._client.registry.open_connection(
            parent_instance_id, timeout=2,
        ) as connection:
            connection.settimeout(2)
            send_json(connection, {
                **message,
                "identifier": parent_instance_id,
            })
            return read_json_response(connection, limit=1024 * 1024)

    @staticmethod
    def get_desc(lang: str = "zh") -> str:
        if lang == "en":
            return "Create and lease on-demand operator Generations from a directory."
        return "从指定目录按需创建算子 Generation，并通过租约管理其生命周期。"

    def run(
        self,
        operator_names: list[str] | str,
        pipeline_id: str,
        storage: Any = None,
    ) -> dict[str, Any]:
        """确保指定算子正在运行，并为 Pipeline 锁定这些算子。

        ``storage`` 是普通 OperatorABC 的统一参数，调度器不读写其中的数据。
        """
        del storage

        names = self._normalize_names(operator_names)
        pipeline_id = self._validate_pipeline_id(pipeline_id)
        configs = self._load_operator_configs()
        unknown = [name for name in names if name not in configs]
        if unknown:
            raise ValueError(f"算子不存在: {', '.join(unknown)}")

        try:
            operators = {
                name: self._ensure_operator_running(name, pipeline_id)
                for name in names
            }
        except BaseException:
            self._release_lease(pipeline_id, "startup_failed")
            raise

        return {
            "operators": operators,
        }

    def _ensure_operator_running(
        self, operator_name: str, pipeline_id: str,
    ) -> dict[str, Any]:
        try:
            import fcntl
        except ImportError:  # Windows 依靠进程内锁和 C2C 二次确认。
            fcntl = None

        with self._operator_start_locks_lock:
            start_lock = self._operator_start_locks.setdefault(
                operator_name, threading.Lock()
            )
        with start_lock:
            with self._lease_lock:
                existing_instance_id = self._pipeline_generations.get(
                    pipeline_id, {}
                ).get(operator_name)
            if existing_instance_id is None:
                existing_instance_id = self._find_pipeline_generation(
                    operator_name, pipeline_id,
                )
            if existing_instance_id is not None:
                business = self._acquire_generation_lease(
                    operator_name, existing_instance_id, pipeline_id,
                )
                return {
                    "status": "running",
                    "operator_name": operator_name,
                    "business": business,
                }
            lock_directory = (
                Path(tempfile.gettempdir()) / "adp-operator-start-locks"
            )
            lock_directory.mkdir(mode=0o700, exist_ok=True)
            lock_name = hashlib.sha256(operator_name.encode()).hexdigest()
            with (lock_directory / lock_name).open("w") as process_lock:
                contended = False
                if fcntl is not None:
                    try:
                        fcntl.flock(
                            process_lock,
                            fcntl.LOCK_EX | fcntl.LOCK_NB,
                        )
                    except BlockingIOError:
                        contended = True
                        fcntl.flock(process_lock, fcntl.LOCK_EX)
                if contended:
                    from adp_operator.c2c.config import BROADCAST_INTERVAL

                    deadline = time.monotonic() + BROADCAST_INTERVAL + 1
                    while (
                        self._client.registry.find_operator(operator_name) is None
                        and time.monotonic() < deadline
                    ):
                        time.sleep(0.1)
                result = self._start_operator(operator_name)
                current = result.get("generation") or {}
                generation_instance_id = current.get("instance_id")
                if not isinstance(generation_instance_id, str):
                    raise RuntimeError("创建算子后未返回 Generation instance_id")
                try:
                    result["business"] = self._acquire_generation_lease(
                        operator_name, generation_instance_id, pipeline_id,
                    )
                except BaseException:
                    try:
                        self.terminate_generation(
                            operator_name, generation_instance_id,
                        )
                    except Exception:
                        logger.exception(
                            "[调度] 租约设置失败后清理 Generation 失败: %s/%s",
                            operator_name,
                            generation_instance_id,
                        )
                    raise
                return result

    def _find_pipeline_generation(
        self, operator_name: str, pipeline_id: str,
    ) -> str | None:
        if self._client is None:
            return None
        try:
            response = self._request_parent({
                "type": "business_state",
                "operator_name": operator_name,
            })
        except (ConnectionError, OSError, RuntimeError, ValueError):
            return None
        if response.get("status") != "ok":
            return None
        owner_instance_id = self._client.state.instance_id
        for generation in (response.get("business") or {}).get(
            "generations", ()
        ):
            for lease in (generation.get("lease") or {}).get("entries", ()):
                if (
                    lease.get("owner_instance_id") == owner_instance_id
                    and lease.get("pipeline_id") == pipeline_id
                ):
                    return generation.get("instance_id")
        return None

    def release(self, pipeline_id: str) -> bool:
        pipeline_id = self._validate_pipeline_id(pipeline_id)
        return self._release_lease(pipeline_id, "released")

    @staticmethod
    def _validate_pipeline_id(pipeline_id: Any) -> str:
        if not isinstance(pipeline_id, str) or not pipeline_id.strip():
            raise ValueError("pipeline_id 必须是非空字符串")
        return pipeline_id.strip()

    def stop_operator(self, operator_name: str) -> bool:
        """从所属 C2C 底层注销目标算子 member。"""
        configs = self._load_operator_configs()
        if operator_name not in configs:
            raise ValueError(f"算子不存在: {operator_name}")
        response = self._request_parent({
            "type": "operator_member_terminate",
            "operator_name": operator_name,
        })
        if (
            response.get("type") != "operator_member_terminate_ack"
            or response.get("status") != "ok"
        ):
            raise RuntimeError(response.get("error", "注销算子 member 失败"))
        result = response.get("result") or {}
        if result.get("status") == "not_found":
            return False
        logger.info("[调度] 已停止算子 %s", operator_name)
        return True

    def terminate_generation(
        self, operator_name: str, generation_instance_id: str,
    ) -> bool:
        """只注销指定 Generation，不影响同 member 的其他实例。"""
        if not isinstance(generation_instance_id, str) or not generation_instance_id:
            raise ValueError("generation_instance_id 必须是非空字符串")
        response = self._request_parent({
            "type": "business_terminate",
            "operator_name": operator_name,
            "generation_instance_id": generation_instance_id,
        })
        if (
            response.get("type") != "business_terminate_ack"
            or response.get("status") != "ok"
        ):
            raise RuntimeError(response.get("error", "注销 Generation 失败"))
        logger.info(
            "[调度] 已注销 Generation %s/%s",
            operator_name,
            generation_instance_id,
        )
        return True

    @staticmethod
    def _normalize_names(operator_names: list[str] | str) -> list[str]:
        if isinstance(operator_names, str):
            values: Iterable[Any] = [operator_names]
        elif isinstance(operator_names, list):
            values = operator_names
        else:
            raise ValueError("operator_names 必须是算子名称或算子名称数组")

        names: list[str] = []
        for value in values:
            if not isinstance(value, str) or not value.strip():
                raise ValueError("算子名称必须是非空字符串")
            name = value.strip()
            if name not in names:
                names.append(name)
        if not names:
            raise ValueError("operator_names 不能为空")
        return names

    def _load_operator_configs(self) -> dict[str, dict[str, Any]]:
        with self._install_lock:
            if not self.operator_config_path.is_file():
                self._write_operator_config()
            operators = json.loads(self.operator_config_path.read_text(encoding="utf-8"))
        # 同名配置使用 operator.json 中第一条。
        configs: dict[str, dict[str, Any]] = {}
        for operator in operators:
            configs.setdefault(operator["name"], operator)
        return configs

    def _start_operator(self, operator_name: str) -> dict[str, Any]:
        if self._client is None:
            raise RuntimeError("调度器尚未绑定 C2CClient")
        operator_weight = normalize_operator_weight(self.operator_weight)
        config = self._load_operator_configs()[operator_name]
        response = self._request_parent({
            "type": "operator_member_create",
            "operator_config": config,
            "weight": operator_weight,
        })
        if (
            response.get("type") != "operator_member_create_ack"
            or response.get("status") != "ok"
        ):
            raise RuntimeError(response.get("error", "创建算子 member 失败"))
        member = response.get("result")
        if not isinstance(member, dict):
            raise RuntimeError("创建算子 member 响应无效")
        response = self._request_parent({
            "type": "business_create",
            "operator_name": operator_name,
        })
        if (
            response.get("type") != "business_create_ack"
            or response.get("status") != "ok"
        ):
            raise RuntimeError(response.get("error", "创建 Generation 失败"))
        business = response.get("business")
        current = business.get("created") if isinstance(business, dict) else None
        if not isinstance(current, dict) or not isinstance(
            current.get("instance_id"), str
        ):
            raise RuntimeError("创建 Generation 后未返回 instance_id")
        generation_instance_id = current["instance_id"]
        deadline = time.monotonic() + float(config.get(
            "generation_startup_timeout", 30.0,
        ))
        while current.get("status") != "online":
            if current.get("status") == "offline":
                raise RuntimeError(
                    f"算子 Generation 启动失败: {operator_name}"
                )
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"算子 Generation 启动超时: {operator_name}"
                )
            time.sleep(0.05)
            state_response = self._request_parent({
                "type": "business_state",
                "operator_name": operator_name,
            })
            generations = (
                (state_response.get("business") or {}).get("generations", ())
                if state_response.get("status") == "ok" else ()
            )
            current = next((
                generation for generation in generations
                if generation.get("instance_id") == generation_instance_id
            ), current)
        logger.info(
            "[调度] 算子 member 已创建并派生 Generation %s "
            "instance_id=%s pid=%s",
            operator_name,
            current.get("instance_id"),
            current.get("pid"),
        )
        return {
            "status": "started",
            "operator_name": operator_name,
            "member": member,
            "generation": current,
            "business": business,
        }
