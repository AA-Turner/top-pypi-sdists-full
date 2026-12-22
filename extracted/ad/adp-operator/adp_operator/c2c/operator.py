import math
import logging
import inspect
import json
import os
from pathlib import Path
import threading
import time
import uuid
import zipfile
from typing import Any
from abc import ABC, abstractmethod
from adp_operator.logger import get_logger


from adp_operator.c2c.dependent import C2CDependent


OPERATOR_WEIGHTS = frozenset({"low", "medium", "high"})


def normalize_operator_weight(value: str) -> str:
    if value not in OPERATOR_WEIGHTS:
        raise ValueError("算子权重必须是 low、medium 或 high")
    return value


class C2COperatorBase(C2CDependent):
    listen_udp = True
    listen_tcp = True
    background = None
    http_routes = ()
    subscription_routes = ()
    weight = "medium"
    c2c_capabilities = ()
    generation_startup_timeout = 30.0
    generation_auto_start = True
    generation_config_fields = ()
    generation_isolated_workspace = True
    observer_exempt = False

    def bind_c2c(self, c2c) -> None:
        self.c2c = c2c
        self.stop_event = c2c.client.stop_event

    @classmethod
    def get_extra_info(cls) -> dict[str, Any]:
        return {}

    @classmethod
    def scan(cls, operator_config: dict[str, Any]) -> list[dict[str, Any]]:
        return []

    def create_snapshot(self) -> Path:
        """把 Generation 工作目录中的代码、依赖和私有数据导出为快照。"""
        operator_class = type(self)
        source = Path(inspect.getfile(operator_class)).resolve()
        if not source.is_file():
            raise FileNotFoundError(f"找不到算子源码: {source}")
        workspace = Path.cwd().resolve()
        try:
            source_relative = source.relative_to(workspace)
        except ValueError as error:
            raise ValueError("算子源码不在当前 Generation 工作目录中") from error
        snapshot = workspace / f"{operator_class.__name__}.snapshot.zip"
        excluded_directories = {".git", ".adp-snapshots", "__pycache__"}
        files = []
        for path in workspace.rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(workspace)
            if (
                path == snapshot
                or any(part in excluded_directories for part in relative.parts)
                or path.suffix in {".pyc", ".pyo"}
                or path.name.startswith(f".{snapshot.name}.")
            ):
                continue
            files.append((path, relative))
        manifest = {
            "snapshot_format": "c2c-operator-v1",
            "operator_name": operator_class.__name__,
            "module": operator_class.__module__,
            "created_at": time.time(),
            "source": source_relative.as_posix(),
            "files": [relative.as_posix() for _, relative in files],
        }
        temporary = snapshot.with_name(f".{snapshot.name}.{uuid.uuid4().hex}.tmp")
        try:
            with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr(
                    "manifest.json",
                    json.dumps(manifest, ensure_ascii=False, indent=2),
                )
                for path, relative in files:
                    archive.write(path, f"workspace/{relative.as_posix()}")
            os.replace(temporary, snapshot)
            return snapshot
        finally:
            temporary.unlink(missing_ok=True)


class OperatorABC(C2COperatorBase, ABC):
    def __init__(self):
        self.logger = get_logger()
        self.ALLOWED_PROMPTS = tuple()

    @abstractmethod
    def run(self) -> None:
        """
        Main function to run the operator.
        """
        pass


class PermanentOperator(C2COperatorBase, ABC):
    """常驻 C2C 服务，不参与空闲回收。"""

    @abstractmethod
    def run(self, *args, **kwargs) -> Any:
        raise NotImplementedError


class ActiveOperator(PermanentOperator, ABC):
    """由主动型 C2C 节点按固定最小间隔循环调用的常驻逻辑。"""

    interval = 1
    listen_udp = True
    listen_tcp = True
    def bind_c2c(self, c2c) -> None:
        super().bind_c2c(c2c)
        self.online_event = c2c.client.active_operator_online_event
        self.offline_event = c2c.client.active_operator_offline_event

    def background(self) -> None:
        interval = float(self.interval)
        if interval < 0.01:
            raise ValueError("主动算子循环间隔不能小于 0.01 秒")
        while not self.stop_event.is_set():
            while not self.online_event.wait(0.5):
                if self.stop_event.is_set():
                    return
            if not self.wait_dependencies():
                return
            if not self.online_event.is_set():
                continue
            try:
                execution_lock = (
                    self.c2c.client.executor.business_execution_lock
                )
                with execution_lock:
                    with self.c2c.execution(
                        uuid.uuid4().hex,
                        cancelled=lambda: (
                            self.offline_event.is_set()
                            or self.stop_event.is_set()
                        ),
                    ):
                        self.run()
            except ConnectionAbortedError:
                if not self.offline_event.is_set() and not self.stop_event.is_set():
                    logging.exception(
                        "[主动算子] %s run 被异常中断", type(self).__name__
                    )
            except Exception:
                logging.exception("[主动算子] %s run 执行失败", type(self).__name__)
            deadline = time.monotonic() + interval
            while (
                not self.stop_event.is_set()
                and not self.offline_event.is_set()
                and time.monotonic() < deadline
            ):
                self.offline_event.wait(min(0.1, deadline - time.monotonic()))

    @abstractmethod
    def run(self) -> Any:
        raise NotImplementedError


class ADPOperator(OperatorABC):
    """按需启动并允许根据最后活动时间回收的普通算子。"""

    listen_udp = True
    last_active_at = time.time()
    _activity_lock = threading.Lock()

    @classmethod
    def mark_active(cls) -> None:
        with cls._activity_lock:
            cls.last_active_at = math.inf

    @classmethod
    def mark_idle(cls) -> None:
        with cls._activity_lock:
            cls.last_active_at = time.time()

    @classmethod
    def get_extra_info(cls) -> dict[str, Any]:
        with cls._activity_lock:
            return {
                "last_active_at": (
                    None if math.isinf(cls.last_active_at) else cls.last_active_at
                )
            }

    @classmethod
    def scan(cls, operator_config: dict[str, Any]) -> list[dict[str, Any]]:
        return [dict(operator_config)]
