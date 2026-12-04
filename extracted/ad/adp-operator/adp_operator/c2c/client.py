import logging
import threading
import time
from pathlib import Path
from typing import Optional

from adp_operator.c2c.operator import normalize_operator_weight
from adp_operator.c2c.process_supervisor import ProcessBusinessSupervisor
from adp_operator.c2c.runtime import C2CNodeRuntime
from adp_operator.c2c.config import BROADCAST_INTERVAL


class C2CClient(C2CNodeRuntime):
    """稳定 C2C 底层；业务代码只在长期独立进程中加载。"""

    @property
    def operator_name(self) -> str:
        return self.operator_registry.operator_name

    @property
    def runtime_info(self) -> dict:
        return self.operator_registry.get_runtime_info()

    @property
    def operator_info(self) -> dict:
        return self.operator_registry.get_extra_info()

    def __init__(
        self,
        operator_config: dict,
        *operator_configs: dict,
        node_id: Optional[str] = None,
        network: Optional[str] = None,
        weight: Optional[str] = None,
        observer_exempt: Optional[bool] = None,
    ):
        configs = (operator_config, *operator_configs)
        if any(not isinstance(config, dict) for config in configs):
            raise TypeError("业务 Generation 必须使用算子配置")
        normalized_configs = tuple({
            **config,
            "module_file": str(
                Path(config["module_file"]).expanduser().resolve()
            ),
        } for config in configs)
        names = [config.get("name") for config in normalized_configs]
        if any(not isinstance(name, str) or not name for name in names):
            raise ValueError("每个算子配置都必须包含 name")
        if len(names) != len(set(names)):
            raise ValueError("同一个 C2C 底层不能挂载同名业务 Generation")
        self.operator_configs = normalized_configs
        self.operator_config = normalized_configs[0]
        resolved_observer_exempt = (
            bool(observer_exempt)
            if observer_exempt is not None
            else bool(operator_config.get("observer_exempt", False))
        )
        resolved_node_id = node_id or operator_config["name"]
        resolved_weight = (
            normalize_operator_weight(weight)
            if weight is not None else None
        )
        self._business_generations_lock = threading.RLock()
        self.business_generations = list(
            ProcessBusinessSupervisor(
                config, resolved_node_id, resolved_weight,
            )
            for config in normalized_configs
        )
        self._dependency_suspended = set()
        self._dependency_ready = set()
        self._dependency_checks = set()
        self._dependency_states = {}
        self._dependency_suspend_reasons = {}
        self._dependency_lock = threading.Lock()
        self.business_supervisor = self.business_generations[0]
        self.operator_class = self.business_supervisor.operator_class
        super().__init__(
            resolved_node_id,
            network,
            self.business_supervisor,
            observer_exempt=resolved_observer_exempt,
        )
        self.operator_registry.create_member = self.create_operator_member
        self.operator_registry.terminate_member = self.terminate_operator_member
        self.event_bus.add_listener(self._handle_dependency_event)
        for generation in self.business_generations[1:]:
            self.register_operator(generation)
        for generation in self._generation_snapshot():
            generation.on_change = (
                lambda current=generation: self._generation_changed(current)
            )
            generation.on_empty = self._generation_empty

    def _generation_snapshot(self):
        with self._business_generations_lock:
            return tuple(self.business_generations)

    def create_operator_member(self, config, weight=None):
        if not isinstance(config, dict):
            raise TypeError("算子 member 配置必须是对象")
        operator_name = config.get("name")
        if not isinstance(operator_name, str) or not operator_name:
            raise ValueError("算子 member 配置缺少 name")
        module_file = config.get("module_file")
        if not isinstance(module_file, str) or not module_file:
            raise ValueError("算子 member 配置缺少 module_file")
        normalized_config = {
            **config,
            "module_file": str(Path(module_file).expanduser().resolve()),
        }
        created = False
        with self._business_generations_lock:
            generation = self.operator_registry.resolve_executor(operator_name)
            if generation is None:
                created = True
                generation = ProcessBusinessSupervisor(
                    normalized_config,
                    self.node_id,
                    normalize_operator_weight(weight) if weight is not None else None,
                )
                generation.parent_runtime = self
                generation.on_change = (
                    lambda current=generation: self._generation_changed(current)
                )
                generation.on_empty = self._generation_empty
                self.business_generations.append(generation)
                self.register_operator(generation)
        self.state.identity_changed.set()
        return {
            "status": "created" if created else "existing",
            "operator_name": operator_name,
            "business": generation.business_state(),
        }

    def terminate_operator_member(self, operator_name):
        if not isinstance(operator_name, str) or not operator_name:
            raise ValueError("operator_name 必须是非空字符串")
        with self._business_generations_lock:
            generation = self.operator_registry.resolve_executor(operator_name)
            if generation is None:
                return {"status": "not_found", "operator_name": operator_name}
            was_primary = generation is self.business_supervisor
            generation.on_change = None
            generation.on_empty = None
            self.unregister_operator(generation)
            if generation in self.business_generations:
                self.business_generations.remove(generation)
            no_members = not self.business_generations
            if was_primary:
                self.business_supervisor = (
                    self.business_generations[0]
                    if self.business_generations else None
                )
                if self.business_supervisor is not None:
                    self.operator_class = self.business_supervisor.operator_class
                    self.state.operator_class = self.operator_class
        generation.stop(force=True)
        with self._dependency_lock:
            self._dependency_suspended.discard(operator_name)
            self._dependency_ready.discard(operator_name)
            self._dependency_checks.discard(operator_name)
            self._dependency_suspend_reasons.pop(operator_name, None)
        self.state.identity_changed.set()
        self.event_bus.publish({
            "type": "generation_state",
            "parent_node_id": self.node_id,
            "parent_instance_id": self.instance_id,
            "operator_name": operator_name,
            "business": {"current": None, "generations": [], "draining": []},
            "business_status": "terminated",
            "member_removed": True,
            "observed_at": time.time(),
        })
        logging.info("[业务] Member 已注销: %s", operator_name)
        if no_members:
            logging.info("[业务] 节点已无 member，关闭 C2C 底层: %s", self.node_id)
            timer = threading.Timer(0.1, self.stop)
            timer.daemon = True
            timer.start()
        return {"status": "terminated", "operator_name": operator_name}

    def _generation_empty(self, generation):
        if generation not in self._generation_snapshot():
            return
        self.state.identity_changed.set()
        self.event_bus.publish({
            "type": "generation_state",
            "parent_node_id": self.node_id,
            "parent_instance_id": self.instance_id,
            "operator_name": generation.operator_name,
            "business": {"current": None, "generations": [], "draining": []},
            "business_status": "offline",
            "member_removed": False,
            "empty_member": True,
            "observed_at": time.time(),
        })
        logging.info(
            "[业务] 最后一个 Generation 已终止，member 进入空闲状态: %s",
            generation.operator_name,
        )

    def _generation_changed(self, generation) -> None:
        self.operator_registry.register(generation)
        if generation is self.business_supervisor:
            self.operator_class = generation.operator_class
            self.state.operator_class = generation.operator_class
        self.state.identity_changed.set()
        self._publish_generation_state(generation)
        business = generation.business_state()
        current = business.get("current")
        logging.info(
            "[Generation事件] 发布 %s 状态: %s",
            generation.operator_name,
            current.get("status") if current is not None else "offline",
        )
        self._enforce_generation_dependencies(generation)

    def _enforce_generation_dependencies(
        self, generation, *, startup_settled=False, authoritative_event=False,
    ) -> None:
        dependencies = generation.dependencies()
        with self._dependency_lock:
            event_missing = [
                name for name in dependencies
                if self._dependency_states.get(name) not in {None, "online"}
            ]
        missing = list(dict.fromkeys([
            *event_missing,
            *generation.missing_dependencies(),
        ]))
        operator_name = generation.operator_name
        current = generation.business_state().get("current")
        current_status = current.get("status") if current is not None else None
        if missing:
            with self._dependency_lock:
                previous_reason = self._dependency_suspend_reasons.get(
                    operator_name
                )
                self._dependency_suspend_reasons[operator_name] = tuple(missing)
            if not generation.business_online:
                if previous_reason != tuple(missing):
                    self._publish_generation_state(generation)
                return
            with self._dependency_lock:
                dependency_was_ready = operator_name in self._dependency_ready
                check_scheduled = operator_name in self._dependency_checks
                if (
                    not authoritative_event
                    and not startup_settled
                    and not dependency_was_ready
                    and not check_scheduled
                ):
                    self._dependency_checks.add(operator_name)
            if (
                not authoritative_event
                and not startup_settled
                and not dependency_was_ready
            ):
                if not check_scheduled:
                    timer = threading.Timer(
                        BROADCAST_INTERVAL + 1.0,
                        self._settle_generation_dependencies,
                        args=(generation,),
                    )
                    timer.daemon = True
                    timer.start()
                return
            self._dependency_suspended.add(operator_name)
            logging.info(
                "[依赖] %s state=frozen missing=%s，安全停止 Generation",
                operator_name,
                missing,
            )
            generation.offline()
            return
        with self._dependency_lock:
            self._dependency_ready.add(operator_name)
            self._dependency_suspend_reasons.pop(operator_name, None)
        if operator_name not in self._dependency_suspended:
            return
        if current_status in {"starting", "online"}:
            self._dependency_suspended.discard(operator_name)
            return
        if current is not None:
            return
        self._dependency_suspended.discard(operator_name)
        logging.info(
            "[依赖] %s state=ready，重新启动因依赖暂停的 Generation",
            operator_name,
        )
        generation.start(self)

    def _settle_generation_dependencies(self, generation) -> None:
        with self._dependency_lock:
            self._dependency_checks.discard(generation.operator_name)
        if self.stop_event.is_set():
            return
        self._enforce_generation_dependencies(
            generation, startup_settled=True,
        )

    def _publish_generation_state(self, generation) -> None:
        business = generation.business_state()
        current = business.get("current")
        with self._dependency_lock:
            missing_dependencies = list(
                self._dependency_suspend_reasons.get(
                    generation.operator_name, ()
                )
            )
        self.event_bus.publish({
            "type": "generation_state",
            "parent_node_id": self.node_id,
            "parent_instance_id": self.instance_id,
            "operator_name": generation.operator_name,
            "business": business,
            "business_status": (
                current.get("status") if current is not None else "offline"
            ),
            "suspension": (
                {
                    "type": "missing_dependencies",
                    "missing_dependencies": missing_dependencies,
                }
                if missing_dependencies else None
            ),
            "observed_at": time.time(),
        })

    def _handle_peer_change(self, peer_id, peer, previous, reason=None) -> None:
        for generation in self._generation_snapshot():
            self._enforce_generation_dependencies(generation)

    def _handle_dependency_event(self, envelope) -> None:
        event = envelope.get("event") or {}
        if event.get("type") != "generation_state":
            return
        operator_name = event.get("operator_name")
        business_status = event.get("business_status")
        if not isinstance(operator_name, str) or not operator_name:
            return
        if not isinstance(business_status, str) or not business_status:
            return
        affected = [
            generation for generation in self._generation_snapshot()
            if operator_name in generation.dependencies()
        ]
        if not affected:
            return
        with self._dependency_lock:
            previous_status = self._dependency_states.get(operator_name)
            self._dependency_states[operator_name] = business_status
        if previous_status != business_status:
            logging.info(
                "[依赖事件] 收到 %s Generation 状态: %s",
                operator_name,
                business_status,
            )
        for generation in affected:
            self._enforce_generation_dependencies(
                generation,
                authoritative_event=True,
            )

    def create_business(self, operator_name=None):
        generation = self.operator_registry.resolve_executor(operator_name)
        if generation is None:
            raise ValueError(f"未挂载业务 Generation: {operator_name}")
        return generation.create_business()

    def start(self, blocking: bool = True) -> None:
        try:
            super().start(blocking=False)
            for generation in self._generation_snapshot():
                if generation.config.get("generation_auto_start", True):
                    generation.start(self)
                else:
                    generation.parent_runtime = self
                    logging.info(
                        "[业务] Member 已注册，等待主动启动 Generation: %s",
                        generation.operator_name,
                    )
            self.operator_class = self.business_supervisor.operator_class
            self.state.operator_class = self.operator_class
            self.state.identity_changed.set()
            if blocking:
                try:
                    self.stop_event.wait()
                except KeyboardInterrupt:
                    pass
                finally:
                    self.stop()
        except BaseException:
            generations = self._generation_snapshot()
            for generation in generations:
                generation.on_change = None
            for generation in generations:
                generation.stop(force=True)
            if not self._stopped:
                super().stop()
            raise

    def stop(self) -> None:
        generations = self._generation_snapshot()
        for generation in generations:
            generation.on_change = None
        # 先让已排队事件在所有 Generation 连接仍在线时发送完，再关闭业务层。
        self.event_bus.stop()
        for generation in generations:
            generation.stop(force=True)
        super().stop()

    def get_extra_info(self):
        return self.operator_registry.get_extra_info()
