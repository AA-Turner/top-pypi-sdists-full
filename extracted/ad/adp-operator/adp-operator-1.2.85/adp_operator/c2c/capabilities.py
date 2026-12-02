"""算子向通用 C2C 底层声明的网络能力。"""


def class_capabilities(operator_class) -> set[str]:
    return set(getattr(operator_class, "c2c_capabilities", ()) or ())


def executor_has_capability(executor, capability: str) -> bool:
    if executor is None:
        return False
    find = getattr(executor, "find_capability", None)
    if callable(find):
        return find(capability) is not None
    operator_class = getattr(executor, "current_operator_class", None)
    if operator_class is None:
        operator_class = getattr(executor, "operator_class", None)
    return capability in class_capabilities(operator_class)


def capability_executor(executor, capability: str):
    if executor is None:
        return None
    find = getattr(executor, "find_capability", None)
    if callable(find):
        return find(capability)
    return executor if executor_has_capability(executor, capability) else None


def peer_has_capability(peer: dict | None, capability: str) -> bool:
    return capability in set((peer or {}).get("c2c_capabilities") or ())
