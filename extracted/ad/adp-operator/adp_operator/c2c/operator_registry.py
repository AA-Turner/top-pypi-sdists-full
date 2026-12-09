"""一个 C2C 节点底层挂载的算子目录。"""

from __future__ import annotations

import logging
import threading


class OperatorRegistry:
    def __init__(self, executors=()) -> None:
        self._lock = threading.RLock()
        self._by_name = {}
        self._by_instance = {}
        self._primary = None
        for executor in executors:
            self.register(executor, primary=self._primary is None)

    def register(self, executor, *, primary: bool = False) -> None:
        name = executor.operator_name
        with self._lock:
            # Generation 生命周期回调可能并发进入 register。必须在注册表
            # 临界区内读取当前实例集合，否则较早回调取得的旧快照可能在
            # 较晚回调之后写回，重新登记已经注销的 Generation。
            instance_ids = set(getattr(
                executor, "generation_instance_ids", (),
            ))
            instance_id = getattr(executor, "instance_id", None)
            if instance_id:
                instance_ids.add(instance_id)
            current = self._by_name.get(name)
            if current is not None and current is not executor:
                raise ValueError(f"算子已经注册: {name}")
            self._by_name[name] = executor
            self._by_instance = {
                current_instance_id: current_executor
                for current_instance_id, current_executor
                in self._by_instance.items()
                if current_executor is not executor
            }
            for current_instance_id in instance_ids:
                self._by_instance[current_instance_id] = executor
            if self._primary is None or primary:
                self._primary = executor

    def unregister(self, executor) -> None:
        with self._lock:
            self._by_name = {
                name: current for name, current in self._by_name.items()
                if current is not executor
            }
            self._by_instance = {
                instance_id: current
                for instance_id, current in self._by_instance.items()
                if current is not executor
            }
            if self._primary is executor:
                self._primary = next(iter(self._by_name.values()), None)

    def resolve_executor(self, identifier):
        with self._lock:
            if identifier is None:
                return self._primary
            by_name = self._by_name.get(identifier)
            if by_name is not None:
                return by_name
            executor = self._by_instance.get(identifier)
            if executor is None:
                return None
            if getattr(executor, "remote_endpoint", False):
                instance_ids = set(getattr(
                    executor, "generation_instance_ids", (),
                ))
                instance_id = getattr(executor, "instance_id", None)
                if instance_id:
                    instance_ids.add(instance_id)
                if identifier not in instance_ids:
                    self._by_instance.pop(identifier, None)
                    return None
            return executor

    def executors(self):
        with self._lock:
            return tuple(dict.fromkeys(self._by_name.values()))

    @property
    def executors_by_name(self):
        with self._lock:
            return dict(self._by_name)

    def resolve_channel(self, channel_name):
        matches = [
            executor for executor in self.executors()
            if channel_name in executor.get_runtime_info().get("channels", {})
        ]
        return matches[0] if len(matches) == 1 else None

    def find_capability(self, capability):
        from adp_operator.c2c.capabilities import executor_has_capability
        return next((
            executor for executor in self.executors()
            if executor_has_capability(executor, capability)
        ), None)

    @property
    def operator_name(self):
        primary = self.resolve_executor(None)
        return primary.operator_name if primary is not None else None

    @property
    def operator_class(self):
        primary = self.resolve_executor(None)
        return primary.operator_class if primary is not None else None

    def get_extra_info(self):
        primary = self.resolve_executor(None)
        if primary is None:
            return {}
        info = primary.get_extra_info()
        executors = self.executors()
        members = [
            {
                "node_id": executor.node_id,
                "instance_id": getattr(executor, "instance_id", None),
                "operator_name": executor.operator_name,
                "operator": executor.get_extra_info(),
                "running_tasks": executor.running_tasks,
                "business": (
                    executor.business_state()
                    if getattr(executor, "business_supervisor", None)
                    is not None else None
                ),
                "business_status": executor.get_runtime_info().get(
                    "business_status", "online"
                ),
                "dependency_ready": not executor.missing_dependencies(),
                "missing_dependencies": executor.missing_dependencies(),
            }
            for executor in executors
        ]
        info = {**info, "members": members}
        if len(executors) > 1:
            info["node_type"] = "multi_operator"
        return info

    def get_runtime_info(self):
        primary = self.resolve_executor(None)
        if primary is None:
            return {}
        info = primary.get_runtime_info()
        executors = self.executors()
        info = {
            **info,
            "collect_members": [
                executor.operator_name for executor in executors
            ],
            "operators": [
                {
                    "node_id": executor.node_id,
                    "instance_id": getattr(executor, "instance_id", None),
                    "operator_name": executor.operator_name,
                    "runtime": executor.get_runtime_info(),
                }
                for executor in executors
            ],
        }
        if len(executors) > 1:
            missing = self.missing_dependencies()
            channels = {}
            for executor in executors:
                channels.update(
                    executor.get_runtime_info().get("channels", {})
                )
            info = {
                **info,
                "weight": "medium",
                "dependent": [],
                "missing_dependencies": missing,
                "dependency_ready": not missing,
                "channels": channels,
                "c2c_capabilities": sorted({
                    capability
                    for executor in executors
                    for capability in executor.get_runtime_info().get(
                        "c2c_capabilities", ()
                    )
                }),
            }
        return info

    def get_discovery_info(self):
        executors = self.executors()
        info = {
            "name": self.operator_name,
            "operator_name": self.operator_name,
            "members": [
                {
                    "node_id": executor.node_id,
                    "instance_id": getattr(executor, "instance_id", None),
                    "operator_name": executor.operator_name,
                    "business": (
                        executor.business_state()
                        if callable(getattr(executor, "business_state", None))
                        else None
                    ),
                    "business_status": executor.get_runtime_info().get(
                        "business_status", "online"
                    ),
                }
                for executor in executors
            ],
        }
        if len(executors) > 1:
            info["node_type"] = "multi_operator"
        return info

    def missing_dependencies(self):
        missing = []
        for executor in self.executors():
            missing.extend(executor.missing_dependencies())
        return list(dict.fromkeys(missing))

    def stop(self, timeout=None):
        for executor in self.executors():
            executor.stop(timeout)

    def set_online(self, online: bool) -> None:
        for executor in self.executors():
            setter = getattr(executor, "set_online", None)
            if callable(setter):
                try:
                    setter(bool(online))
                except (OSError, ConnectionError, RuntimeError):
                    logging.warning(
                        "[业务] Generation 状态同步失败: %s online=%s",
                        executor.operator_name,
                        bool(online),
                        exc_info=True,
                    )

    def __getattr__(self, name):
        primary = self.resolve_executor(None)
        if primary is None:
            raise AttributeError(name)
        return getattr(primary, name)
