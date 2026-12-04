"""算子目录变化监听。"""

import json
import logging
import threading
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer


logger = logging.getLogger(__name__)


class _OperatorDirectoryEventHandler(FileSystemEventHandler):
    def __init__(self, operator_dispatch) -> None:
        self.operator_dispatch = operator_dispatch

    def on_any_event(self, event: FileSystemEvent) -> None:
        if event.event_type not in {"created", "modified", "deleted", "moved"}:
            return
        paths = [Path(event.src_path)]
        destination = getattr(event, "dest_path", None)
        if destination:
            paths.append(Path(destination))
        ignored = {
            *self.operator_dispatch.operator_directory,
            self.operator_dispatch.operator_config_path,
            self.operator_dispatch.operator_config_path.with_suffix(".json.tmp"),
        }
        config_deleted = (
            event.event_type == "deleted"
            and self.operator_dispatch.operator_config_path in paths
            and not self.operator_dispatch.operator_config_path.is_file()
        )
        if config_deleted:
            logger.info(
                "[算子目录] 检测到配置删除，准备重建: %s",
                self.operator_dispatch.operator_config_path,
            )
            self.operator_dispatch.schedule_operator_reload()
            return

        meaningful_paths = []
        for path in paths:
            if path in ignored:
                continue
            directory = next((root for root in self.operator_dispatch.operator_directory
                              if path.is_relative_to(root)), None)
            if directory is None:
                continue
            relative = path.relative_to(directory)
            if any(
                part == "__pycache__" or part.startswith(".")
                for part in relative.parts
            ):
                continue
            if path.suffix.lower() in {
                ".pyc", ".pyo", ".tmp", ".swp", ".swx",
            } or path.name.endswith("~"):
                continue
            meaningful_paths.append(path)
        if not meaningful_paths:
            return
        logger.info(
            "[算子目录] 检测到文件变化: event=%s paths=%s",
            event.event_type,
            [str(path) for path in meaningful_paths],
        )
        self.operator_dispatch.schedule_operator_reload()


class OperatorDirectoryWatchMixin:
    """将密集的目录事件合并为一次算子配置重新加载。"""

    OPERATOR_RELOAD_DELAY_SECONDS = 1

    def _start_operator_directory_watch(
        self, stop_event: threading.Event, start_thread=None,
    ) -> None:
        operators = json.loads(
            self.operator_config_path.read_text(encoding="utf-8")
        )
        self._known_operator_names = {
            operator["name"]
            for operator in operators
            if isinstance(operator, dict)
            and isinstance(operator.get("name"), str)
        }
        self._known_operators = {
            self._operator_identity(operator): operator
            for operator in operators
            if isinstance(operator, dict)
        }
        self._operator_reload_timer = None
        self._operator_reload_generation = 0
        self._operator_reload_lock = threading.Lock()
        self._operator_observer = Observer()
        for directory in self.operator_directory:
            self._operator_observer.schedule(
                _OperatorDirectoryEventHandler(self), str(directory), recursive=True,
            )
        self._operator_observer.start()
        logger.info(
            "[算子目录] Watchdog 已启动: directories=%s recursive=true",
            [str(directory) for directory in self.operator_directory],
        )
        start_thread = start_thread or (
            lambda target, **kwargs: threading.Thread(
                target=target, **kwargs
            ).start()
        )
        start_thread(
            target=self._stop_operator_directory_watch,
            args=(stop_event,),
            name=f"{type(self).__name__}-directory-watch-stop",
        )

    def schedule_operator_reload(self) -> None:
        with self._operator_reload_lock:
            self._operator_reload_generation += 1
            generation = self._operator_reload_generation
            if self._operator_reload_timer is not None:
                self._operator_reload_timer.cancel()
            timer = threading.Timer(
                self.OPERATOR_RELOAD_DELAY_SECONDS,
                self._reload_operator_directory,
                args=(generation,),
            )
            timer.daemon = True
            self._operator_reload_timer = timer
            timer.start()

    def _reload_operator_directory(self, generation: int) -> None:
        with self._operator_reload_lock:
            if generation != self._operator_reload_generation:
                return
            self._operator_reload_timer = None
        try:
            with self._install_lock:
                with self._operator_reload_lock:
                    if generation != self._operator_reload_generation:
                        return
                self._write_operator_config()
                operators = json.loads(
                    self.operator_config_path.read_text(encoding="utf-8")
                )
                operator_names = {
                    operator["name"]
                    for operator in operators
                    if isinstance(operator, dict)
                    and isinstance(operator.get("name"), str)
                }
                current_operators = {
                    self._operator_identity(operator): operator
                    for operator in operators
                    if isinstance(operator, dict)
                }
                changed_operators = [
                    operator
                    for identity, operator in current_operators.items()
                    if self._known_operators.get(identity) != operator
                ]
                removed_operator_names = sorted(
                    self._known_operator_names - operator_names
                )
                self._known_operator_names = operator_names
                self._known_operators = current_operators
            self._client.event_bus.publish({
                "type": "operators_reloaded",
                "status": "completed",
                "operator_count": len(operators),
                "operators": changed_operators,
            })
            if removed_operator_names:
                self._client.event_bus.publish({
                    "type": "operators_removed",
                    "operator_names": removed_operator_names,
                })
            logger.info(
                "[算子目录] 已更新目录索引 %s，共 %s 个算子，变化 %s 个",
                self.operator_directory,
                len(operators),
                len(changed_operators),
            )
        except Exception:
            logger.exception("[算子目录] 重新加载失败: %s", self.operator_directory)

    @staticmethod
    def _operator_identity(operator: dict) -> tuple:
        return (
            operator.get("name"),
            operator.get("module_name"),
            operator.get("module_file"),
        )

    def _stop_operator_directory_watch(self, stop_event: threading.Event) -> None:
        stop_event.wait()
        with self._operator_reload_lock:
            if self._operator_reload_timer is not None:
                self._operator_reload_timer.cancel()
                self._operator_reload_timer = None
        self._operator_observer.stop()
        self._operator_observer.join()
