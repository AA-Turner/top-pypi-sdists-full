"""事件驱动的 C2C 依赖状态，供算子和节点运行时共享。"""

import logging
import threading
from adp_operator.c2c.capabilities import peer_has_capability


class C2CDependent:
    dependent = ()

    def _init_dependencies(self, dependencies) -> None:
        if not isinstance(dependencies, (list, tuple)) or any(
            not isinstance(name, str) or not name.strip() for name in dependencies
        ):
            raise ValueError("dependent 必须是算子名称列表")
        self.dependent = tuple(dict.fromkeys(dependencies))
        self._dependency_condition = threading.Condition()
        self._missing_dependencies = list(self.dependent)
        self.registry.add_listener(self._dependency_peer_changed)

    def _dependency_peer_changed(
        self, peer_id, peer, previous, reason=None
    ) -> None:
        names = {peer.get("operator_name"), (previous or {}).get("operator_name")}
        if (
            not names.intersection(self.dependent)
            and not peer_has_capability(peer, "bridge")
            and not peer_has_capability(previous, "bridge")
        ):
            return
        if not peer and reason not in {
            "authoritative_offline",
            "graceful_leave",
        }:
            return
        with self._dependency_condition:
            known_unready = {
                info.get("operator_name")
                for key, info in self.registry.services().items()
                if not key.startswith("__")
                and (
                    not info.get("dependency_ready", True)
                    or info.get("business_status") not in {None, "online"}
                )
            }
            available = {
                info.get("operator_name")
                for key, info in self.registry.services().items()
                if not key.startswith("__")
                and info.get("dependency_ready", True)
                and info.get("business_status") in {None, "online"}
            }
            missing = [
                name for name in self.dependent
                if name not in available and (
                    name in known_unready
                    or not self._dependency_reachable(name)
                )
            ]
            if missing != self._missing_dependencies:
                self._missing_dependencies = missing
                logging.info("[依赖] %s state=%s missing=%s", self.node_id,
                             "frozen" if missing else "ready", missing)
                state = getattr(self, "state", None)
                if state is not None:
                    state.identity_changed.set()
                self._dependency_condition.notify_all()

    def _dependency_reachable(self, operator_name: str) -> bool:
        from adp_operator.c2c.routing import discover_route

        state = getattr(self, "state", None)
        request_tracker = getattr(self, "request_tracker", None)
        if state is None or request_tracker is None:
            return False
        node_id, instance_id = state.identity()
        return discover_route(
            node_id,
            instance_id,
            operator_name,
            self.registry,
            request_tracker,
            force_probe=True,
        ) is not None

    def missing_dependencies(self) -> list[str]:
        if not hasattr(self, "_dependency_condition"):
            return self.c2c.client.missing_dependencies()
        with self._dependency_condition:
            return list(self._missing_dependencies)

    def dependencies_ready(self) -> bool:
        return not self.missing_dependencies()

    def wait_dependencies(self) -> bool:
        if not hasattr(self, "_dependency_condition"):
            return self.c2c.client.wait_dependencies()
        with self._dependency_condition:
            self._dependency_condition.wait_for(
                lambda: not self._missing_dependencies or self.stop_event.is_set()
            )
            return not self.stop_event.is_set()

    def _wake_dependencies_on_stop(self) -> None:
        self.stop_event.wait()
        with self._dependency_condition:
            self._dependency_condition.notify_all()

