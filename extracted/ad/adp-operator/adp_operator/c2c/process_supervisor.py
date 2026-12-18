"""Manage the independently addressable business Generations of one node."""

from __future__ import annotations

import logging
import os
from multiprocessing.connection import wait as wait_for_process
import importlib.metadata
import re
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

from adp_operator.c2c.business_process import BusinessProcessEndpoint
from adp_operator.c2c.errors import BusinessGenerationUnavailable

WATCHDOG_MIN_START_INTERVAL = 60  # Test interval; raise to 300 after validation.


class ProcessBusinessSupervisor:
    remote_endpoint = True

    def __init__(self, config, node_id, weight=None, on_change=None):
        self.config = dict(config)
        package_root = (
            Path(self.config["module_file"]).expanduser().resolve().parent
            / ".c2c-env"
            / self.config["name"]
            / "site-packages"
        )
        self.config["generation_package_path"] = str(package_root)
        self.node_id = node_id
        self.weight = weight
        self.on_change = on_change
        self.on_empty = None
        self._lock = threading.RLock()
        self._records = {}
        self._stopping = set()
        self._reclaiming = set()
        self._execution_timer = None
        self._execution_timer_generation = 0
        self._watchdog_enabled = False
        self._watchdog_timer = None
        self._watchdog_watched = set()
        self._watchdog_last_start = 0.0
        self.instance_id = None
        self.operator_name = config["name"]
        self.operator_class = _GenerationOperatorClass(config["name"], weight)
        self.parent_runtime = None
        self._operator_info = {
            "name": config["name"],
            "operator_name": config["name"],
            "weight": weight or "medium",
        }

    @property
    def business_supervisor(self):
        return self

    @property
    def generation_instance_ids(self):
        with self._lock:
            return tuple(self._records)

    @property
    def business_online(self):
        with self._lock:
            return any(
                record["endpoint"] is not None
                and record["endpoint"].is_online()
                for record in self._records.values()
            )

    @property
    def running_tasks(self):
        with self._lock:
            return sum(
                int(record["endpoint"].get_runtime_info().get(
                    "running_tasks", 0
                ))
                for record in self._records.values()
                if record["endpoint"] is not None
            )

    def _require_parent(self, parent_runtime=None):
        if parent_runtime is not None:
            self.parent_runtime = parent_runtime
        parent_runtime = self.parent_runtime
        if parent_runtime is None or parent_runtime.state.service_port is None:
            raise RuntimeError("C2C 底层尚未监听")
        return parent_runtime

    def _start_record(self, record, parent_runtime):
        endpoint = record["endpoint"]
        if endpoint is not None and endpoint.process.is_alive():
            if endpoint.port is not None:
                endpoint.connect()
            return endpoint
        if endpoint is not None:
            endpoint.terminate()
        endpoint = BusinessProcessEndpoint(
            self.config,
            self.node_id,
            self.weight,
            parent_runtime,
            instance_id=record["instance_id"],
        )
        record["endpoint"] = endpoint
        endpoint.monitor_startup(self._endpoint_changed)
        return endpoint

    def start(self, parent_runtime=None, instance_id=None):
        parent_runtime = self._require_parent(parent_runtime)
        with self._lock:
            if not self._records:
                instance_id = instance_id or uuid.uuid4().hex
                self._records[instance_id] = {
                    "instance_id": instance_id,
                    "endpoint": None,
                }
                self.instance_id = instance_id
            target_id = instance_id or self.instance_id
            record = self._records.get(target_id)
            if record is None:
                raise ValueError(f"未登记 Generation: {target_id}")
            self._start_record(record, parent_runtime)
        self._changed()
        return self.generation_state(instance_id or self.instance_id)

    def create(self):
        parent_runtime = self._require_parent()
        with self._lock:
            if self._records and not self.config.get(
                "multiple_generations", False
            ):
                raise ValueError(
                    f"{self.operator_name} 只允许一个 Generation"
                )
            instance_id = uuid.uuid4().hex
            record = {
                "instance_id": instance_id,
                "endpoint": None,
            }
            self._records[instance_id] = record
            if self.instance_id not in self._records:
                self.instance_id = instance_id
            self._start_record(record, parent_runtime)
        self._changed()
        return self.generation_state(instance_id)

    def endpoint_for(self, message):
        with self._lock:
            requested_id = (
                message.get("_generation_instance_id")
                or message.get("generation_instance_id")
            )
            target_id = requested_id or self._current_instance_id_locked()
            record = self._records.get(target_id)
            endpoint = record["endpoint"] if record is not None else None
            if endpoint is None or not endpoint.is_online():
                return None
            return endpoint

    def forward(self, connection, message):
        endpoint = self.endpoint_for(message)
        if endpoint is None:
            raise BusinessGenerationUnavailable(self.node_id, "offline")
        endpoint.forward(connection, message)

    def offline(self, instance_id=None):
        instance_id = instance_id or self.instance_id
        with self._lock:
            record = self._records.get(instance_id)
            if record is None:
                raise ValueError(f"未登记 Generation: {instance_id}")
            endpoint = record["endpoint"]
            if endpoint is None or not endpoint.process.is_alive():
                return self.generation_state(instance_id)
            if instance_id in self._stopping:
                return self.generation_state(instance_id)
            self._stopping.add(instance_id)
            try:
                endpoint.request_shutdown()
            except Exception:
                self._stopping.discard(instance_id)
                raise
            threading.Thread(
                target=self._wait_offline,
                args=(instance_id, endpoint),
                name=f"c2c-business-stop-{endpoint.instance_id[:8]}",
                daemon=True,
            ).start()
        self._changed()
        return self.generation_state(instance_id)

    def _wait_offline(self, instance_id, endpoint):
        shutdown_timeout = float(self.config.get(
            "generation_shutdown_timeout", 10.0,
        ))
        try:
            endpoint.process.join(max(0.0, shutdown_timeout))
            process_alive = endpoint.process.is_alive()
        except ValueError:
            # 另一条 terminate 路径已经完成并关闭 Process 对象。
            return
        if process_alive:
            logging.warning(
                "[业务] Generation 安全清理超过 %.1fs，强制收口残留进程: "
                "node_id=%s instance_id=%s pid=%s",
                shutdown_timeout,
                endpoint.node_id,
                endpoint.instance_id,
                endpoint.process.pid,
            )
        became_empty = False
        with self._lock:
            record = self._records.get(instance_id)
            if record is None or record["endpoint"] is not endpoint:
                return
            self._records.pop(instance_id, None)
            if self.instance_id == instance_id:
                self.instance_id = next(iter(self._records), None)
            self._stopping.discard(instance_id)
            became_empty = not self._records
            self._schedule_execution_timer_locked()
        # 先摘除记录，避免广播、依赖检查和路由线程再次读取即将关闭的
        # multiprocessing.Process；terminate 本身仍负责幂等收口进程。
        self._changed()
        endpoint.terminate()
        if became_empty and self.on_empty is not None:
            self.on_empty(self)

    def terminate_generation(self, instance_id):
        became_empty = False
        with self._lock:
            record = self._records.pop(instance_id, None)
            if record is None:
                raise ValueError(f"未登记 Generation: {instance_id}")
            endpoint = record["endpoint"]
            self._stopping.discard(instance_id)
            if self.instance_id == instance_id:
                self.instance_id = next(iter(self._records), None)
            became_empty = not self._records
            self._schedule_execution_timer_locked()
        # 先让 OperatorRegistry 移除这个 Generation，再等待子进程退出。
        # endpoint.terminate() 可能阻塞；若延后发布状态，期间 route_probe
        # 仍能从旧索引解析该 instance_id，但 Supervisor 已经没有对应记录。
        self._changed()
        if endpoint is not None:
            endpoint.terminate()
        if became_empty and self.on_empty is not None:
            self.on_empty(self)
        return self.state()

    def stop(self, timeout=None, force=False):
        with self._lock:
            self._watchdog_enabled = False
            if self._watchdog_timer is not None:
                self._watchdog_timer.cancel()
                self._watchdog_timer = None
            endpoints = [
                record["endpoint"] for record in self._records.values()
                if record["endpoint"] is not None
            ]
            self._records = {}
            self._stopping = set()
            self.instance_id = None
            self._cancel_execution_timer_locked()
        # records 清空后立即撤销 Generation 路由，不能等所有进程停止完毕。
        self._changed()
        for endpoint in endpoints:
            endpoint.stop(timeout, force=force)

    def terminate(self):
        self.stop(force=True)

    def set_online(self, online):
        if online:
            self.start(self.parent_runtime)
            return
        for instance_id in self.generation_instance_ids:
            self.offline(instance_id)

    def generation_state(self, instance_id):
        with self._lock:
            record = self._records.get(instance_id)
            if record is None:
                return None
            endpoint = record["endpoint"]
            runtime_info = (
                endpoint.get_runtime_info() if endpoint is not None else {}
            )
            state = {
                "instance_id": instance_id,
                "pid": endpoint.process.pid if endpoint is not None else None,
                "status": endpoint.status() if endpoint is not None else "offline",
                "connection_count": (
                    endpoint.connection_count if endpoint is not None else 0
                ),
                "running_tasks": int(runtime_info.get("running_tasks") or 0),
                "run_started_at": runtime_info.get("run_started_at"),
                "run_finished_at": runtime_info.get("run_finished_at"),
            }
            return state

    def _cancel_execution_timer_locked(self):
        if self._execution_timer is not None:
            self._execution_timer.cancel()
            self._execution_timer = None
        self._execution_timer_generation += 1

    def _schedule_execution_timer_locked(self):
        self._cancel_execution_timer_locked()
        timeout = float(self.config.get(
            "generation_execution_timeout", 7200,
        ))
        deadlines = []
        for record in self._records.values():
            endpoint = record.get("endpoint")
            if endpoint is None:
                continue
            runtime = endpoint.get_runtime_info()
            started_at = runtime.get("run_started_at")
            if (
                int(runtime.get("running_tasks") or 0) > 0
                and isinstance(started_at, (int, float))
            ):
                deadlines.append(float(started_at) + timeout)
        if not deadlines:
            return
        generation = self._execution_timer_generation
        timer = threading.Timer(
            max(1.0, min(deadlines) - time.time()),
            self._execution_timer_fired,
            args=(generation,),
        )
        timer.daemon = True
        self._execution_timer = timer
        timer.start()

    def _execution_timer_fired(self, generation):
        stuck = []
        timeout = float(self.config.get(
            "generation_execution_timeout", 7200,
        ))
        with self._lock:
            if generation != self._execution_timer_generation:
                return
            self._execution_timer = None
            now = time.time()
            for instance_id, record in self._records.items():
                endpoint = record.get("endpoint")
                if endpoint is None:
                    continue
                runtime = endpoint.get_runtime_info()
                started_at = runtime.get("run_started_at")
                if (
                    int(runtime.get("running_tasks") or 0) > 0
                    and isinstance(started_at, (int, float))
                    and now - float(started_at) >= timeout
                ):
                    stuck.append((instance_id, float(started_at)))
        for instance_id, started_at in stuck:
            logging.error(
                "[执行] Generation 连续运行超过 %.0f 秒，强制终止: "
                "operator=%s instance_id=%s run_started_at=%s",
                timeout,
                self.operator_name,
                instance_id,
                started_at,
            )
            try:
                self.terminate_generation(instance_id)
            except ValueError:
                pass
        with self._lock:
            self._schedule_execution_timer_locked()

    def route_candidates(self):
        with self._lock:
            return [
                {
                    "node_id": self.node_id,
                    "operator_name": self.operator_name,
                    "weight": self.weight or "medium",
                    "instance_id": instance_id,
                    "connection_count": record["endpoint"].connection_count,
                    "running_tasks": int(
                        record["endpoint"].get_runtime_info().get(
                            "running_tasks", 0
                        ) or 0
                    ),
                    "run_started_at": record[
                        "endpoint"
                    ].get_runtime_info().get("run_started_at"),
                }
                for instance_id, record in self._records.items()
                if record["endpoint"] is not None
                and record["endpoint"].is_online()
            ]

    def state(self):
        with self._lock:
            generations = [
                self.generation_state(instance_id)
                for instance_id in self._records
            ]
            current_id = self._current_instance_id_locked()
            current = self.generation_state(current_id)
        return {
            "current": current,
            "generations": generations,
            "draining": [],
            "watchdog_enabled": self._watchdog_enabled,
            "watchdog_interval_seconds": WATCHDOG_MIN_START_INTERVAL,
        }

    def set_watchdog(self, enabled):
        if not isinstance(enabled, bool):
            raise ValueError("守护开关必须是布尔值")
        self._require_parent()
        with self._lock:
            was_enabled = self._watchdog_enabled
            self._watchdog_enabled = enabled
            if not enabled and self._watchdog_timer is not None:
                self._watchdog_timer.cancel()
                self._watchdog_timer = None
            if enabled:
                self._sync_watchdog_locked()
                if not was_enabled and not self._records:
                    if self._watchdog_timer is not None:
                        self._watchdog_timer.cancel()
                        self._watchdog_timer = None
                    self._watchdog_start()
        self._changed()
        return self.state()

    def _sync_watchdog_locked(self):
        if not self._watchdog_enabled:
            return
        endpoints = [
            record["endpoint"] for record in self._records.values()
            if record["endpoint"] is not None
        ]
        for endpoint in endpoints:
            if endpoint in self._watchdog_watched or self._pid_missing(endpoint):
                continue
            sentinel = os.dup(endpoint.process.sentinel)
            self._watchdog_watched.add(endpoint)
            threading.Thread(
                target=self._watch_pid_exit,
                args=(endpoint, sentinel),
                name=f"c2c-business-watch-{endpoint.instance_id[:8]}",
                daemon=True,
            ).start()

    def _watch_pid_exit(self, endpoint, sentinel):
        try:
            wait_for_process([sentinel])
            try:
                endpoint.process.join(0)
            except ValueError:
                pass
        finally:
            os.close(sentinel)
            with self._lock:
                self._watchdog_watched.discard(endpoint)
                if self._watchdog_enabled:
                    self._schedule_watchdog_locked()

    def _schedule_watchdog_locked(self):
        if not self._watchdog_enabled or self._watchdog_timer is not None:
            return
        if any(
            not self._pid_missing(record["endpoint"])
            for record in self._records.values()
            if record["endpoint"] is not None
        ):
            return
        delay = max(0, self._watchdog_last_start + WATCHDOG_MIN_START_INTERVAL - time.monotonic())
        if delay == 0:
            self._watchdog_start()
            return
        self._watchdog_timer = threading.Timer(delay, self._watchdog_start)
        self._watchdog_timer.daemon = True
        self._watchdog_timer.start()

    def _watchdog_start(self):
        with self._lock:
            self._watchdog_timer = None
            if not self._watchdog_enabled:
                return
            endpoints = [
                record["endpoint"] for record in self._records.values()
                if record["endpoint"] is not None
            ]
            if any(not self._pid_missing(endpoint) for endpoint in endpoints):
                return
            self._watchdog_last_start = time.monotonic()
            instance_id = next(iter(self._records), None)
            if instance_id is not None:
                self._stopping.discard(instance_id)
            try:
                self.start(instance_id=instance_id)
                logging.info("[业务守护] PID 已消失，启动 Generation: operator=%s", self.operator_name)
            except Exception:
                logging.exception("[业务守护] Generation 启动失败: operator=%s", self.operator_name)
                self._schedule_watchdog_locked()

    @staticmethod
    def _pid_missing(endpoint):
        try:
            endpoint.process.join(0)
        except ValueError:
            pass
        pid = endpoint.process.pid
        if pid is None:
            return True
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        except PermissionError:
            return False
        return False

    def _current_instance_id_locked(self):
        record = self._records.get(self.instance_id)
        if record is not None:
            return self.instance_id
        current_id = next((
            instance_id
            for instance_id, current in self._records.items()
            if current.get("endpoint") is not None
            and current["endpoint"].is_online()
        ), next(iter(self._records), None))
        self.instance_id = current_id
        return current_id

    def get_extra_info(self):
        with self._lock:
            for record in self._records.values():
                endpoint = record["endpoint"]
                if endpoint is not None:
                    self._operator_info = endpoint.get_extra_info()
                    break
            return dict(self._operator_info)

    def get_runtime_info(self):
        with self._lock:
            endpoints = [
                record["endpoint"] for record in self._records.values()
                if record["endpoint"] is not None
            ]
            representative = next((
                endpoint for endpoint in endpoints if endpoint.is_online()
            ), endpoints[0] if endpoints else None)
            if representative is None:
                return {
                    **self._operator_info,
                    "business_alive": False,
                    "business_online": False,
                    "business_status": "offline",
                    "connection_count": 0,
                }
            runtime = representative.get_runtime_info()
            self._operator_info = representative.get_extra_info()
            online = any(endpoint.is_online() for endpoint in endpoints)
            return {
                **runtime,
                "business_alive": any(
                    endpoint.process.is_alive() for endpoint in endpoints
                ),
                "business_online": online,
                "business_status": "online" if online else runtime[
                    "business_status"
                ],
                "connection_count": sum(
                    endpoint.connection_count for endpoint in endpoints
                ),
            }

    def get_discovery_info(self):
        return self.get_extra_info()

    def missing_dependencies(self):
        resolver = getattr(self, "resolve_missing_dependencies", None)
        if not callable(resolver):
            return []
        return resolver(self.dependencies())

    def dependencies(self):
        return tuple(self._operator_info.get(
            "dependent", getattr(self.operator_class, "dependent", ()),
        ))

    def find_capability(self, capability):
        return self if capability in getattr(
            self.operator_class, "c2c_capabilities", ()
        ) else None

    def business_state(self):
        return self.state()

    def create_business(self):
        created = self.create()
        return {**self.state(), "created": created}

    def start_business(self, instance_id):
        self.start(instance_id=instance_id)
        return self.state()

    def stop_business(self, instance_id):
        self.offline(instance_id)
        return self.state()

    def terminate_business(self, instance_id):
        return self.terminate_generation(instance_id)

    def create_generation_environment(self, instance_id):
        self._require_generation(instance_id)
        return {"instance_id": instance_id, **self.create_operator_environment()}

    def create_operator_environment(self):
        package_path = Path(self.config["generation_package_path"])
        package_path.mkdir(parents=True, exist_ok=True)
        return {
            "operator_name": self.operator_name,
            "package_path": str(package_path),
        }

    def install_generation_package(self, instance_id, package, version):
        self._require_generation(instance_id)
        return {"instance_id": instance_id, **self.install_operator_package(package, version)}

    def install_operator_package(self, package, version):
        if not isinstance(package, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9._-]*", package
        ):
            raise ValueError("package 必须是合法的 Python 包名")
        if not isinstance(version, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9.!+_-]*", version
        ):
            raise ValueError("version 必须是明确的 Python 包版本")
        environment = self.create_operator_environment()
        requirement = f"{package}=={version}"
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "--target",
                environment["package_path"],
                requirement,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=600,
        )
        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout).strip()
            raise RuntimeError(
                f"安装 {requirement} 失败: {detail[-2000:]}"
            )
        return {
            **environment,
            "package": package,
            "version": version,
        }

    def check_generation_package(
        self, instance_id, package, version=None,
    ):
        self._require_generation(instance_id)
        return {"instance_id": instance_id, **self.check_operator_package(package, version)}

    def check_operator_package(self, package, version=None):
        if not isinstance(package, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9._-]*", package
        ):
            raise ValueError("package 必须是合法的 Python 包名")
        if version is not None and (
            not isinstance(version, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.!+_-]*", version)
        ):
            raise ValueError("version 必须是明确的 Python 包版本")
        package_path = Path(self.config["generation_package_path"])
        normalized = re.sub(r"[-_.]+", "-", package).lower()
        distribution = next((
            current
            for current in importlib.metadata.distributions(
                path=[str(package_path)]
            )
            if re.sub(
                r"[-_.]+", "-", current.metadata.get("Name", "")
            ).lower() == normalized
        ), None)
        installed_version = (
            distribution.version if distribution is not None else None
        )
        return {
            "operator_name": self.operator_name,
            "package_path": str(package_path),
            "package": package,
            "requested_version": version,
            "installed": distribution is not None,
            "installed_version": installed_version,
            "version_matches": (
                distribution is not None
                and (version is None or installed_version == version)
            ),
        }

    def restart_generation(self, instance_id):
        parent_runtime = self._require_parent()
        with self._lock:
            record = self._records.get(instance_id)
            if record is None:
                raise ValueError(f"未登记 Generation: {instance_id}")
            endpoint = record.get("endpoint")
            record["endpoint"] = None
            self._stopping.discard(instance_id)
        self._changed()
        if endpoint is not None:
            endpoint.terminate()
        with self._lock:
            record = self._records.get(instance_id)
            if record is None:
                raise ValueError(f"Generation 已注销: {instance_id}")
            self._start_record(record, parent_runtime)
        self._changed()
        return self.generation_state(instance_id)

    def reclaim_disconnected_generation(self, instance_id, endpoint):
        with self._lock:
            if instance_id in self._reclaiming:
                return
            record = self._records.get(instance_id)
            if record is None or record.get("endpoint") is not endpoint:
                return
            self._reclaiming.add(instance_id)
        threading.Thread(
            target=self._reclaim_after_disconnect,
            args=(instance_id, endpoint),
            name=f"c2c-business-reclaim-{instance_id[:8]}",
            daemon=True,
        ).start()

    def _reclaim_after_disconnect(self, instance_id, endpoint):
        try:
            time.sleep(0.2)
            with self._lock:
                record = self._records.get(instance_id)
                if record is None or record.get("endpoint") is not endpoint:
                    return
                runtime = endpoint.get_runtime_info()
                if endpoint.connection_count or not int(runtime.get("running_tasks") or 0):
                    return
            logging.warning(
                "[运行] 任务连接已断开但 Generation 仍忙碌，重启: "
                "operator=%s instance_id=%s",
                self.operator_name, instance_id,
            )
            self.restart_generation(instance_id)
        except Exception:
            logging.exception(
                "[运行] Generation 自动回收失败: operator=%s instance_id=%s",
                self.operator_name, instance_id,
            )
        finally:
            with self._lock:
                self._reclaiming.discard(instance_id)

    def _require_generation(self, instance_id):
        if not isinstance(instance_id, str) or not instance_id:
            raise ValueError("generation_instance_id 必须是非空字符串")
        with self._lock:
            if instance_id not in self._records:
                raise ValueError(f"未登记 Generation: {instance_id}")

    def _changed(self):
        with self._lock:
            self._sync_watchdog_locked()
        if self.on_change is not None:
            self.on_change()

    def _endpoint_changed(self, endpoint):
        discard = False
        with self._lock:
            record = self._records.get(endpoint.instance_id)
            if record is not None and record["endpoint"] is endpoint:
                self.operator_name = endpoint.operator_name
                self.operator_class = endpoint.operator_class
                self._operator_info = endpoint.get_extra_info()
                discard = (
                    endpoint.status() == "offline"
                    and endpoint.instance_id not in self._stopping
                )
                self._schedule_execution_timer_locked()
        self._changed()
        if discard:
            threading.Thread(
                target=self._discard_offline_generation,
                args=(endpoint.instance_id, endpoint),
                name=f"c2c-business-discard-{endpoint.instance_id[:8]}",
                daemon=True,
            ).start()

    def _discard_offline_generation(self, instance_id, endpoint):
        became_empty = False
        with self._lock:
            record = self._records.get(instance_id)
            if record is None or record.get("endpoint") is not endpoint:
                return
            self._records.pop(instance_id, None)
            if self.instance_id == instance_id:
                self.instance_id = next(iter(self._records), None)
            became_empty = not self._records
            self._schedule_execution_timer_locked()
        self._changed()
        endpoint.terminate()
        if became_empty and self.on_empty is not None:
            self.on_empty(self)


class _GenerationOperatorClass:
    def __init__(self, name, weight):
        self.__name__ = name
        self.weight = weight or "medium"
        self.dependent = ()
        self.c2c_capabilities = ()
        self.__bases__ = ()
