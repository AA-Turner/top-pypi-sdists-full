"""Scoped memory key rules for builder tool code."""

from __future__ import annotations

_INVALID_TOOL_MEMORY_KEY_PREFIXES = frozenset({"memory", "session"})


def tool_memory_key_scoping_message(entry_name: str) -> str | None:
    """Return an error message when *entry_name* is not scoped, else ``None``.

    Tool ``context.memory.get`` / ``set`` keys must use ``<scope>.<entry>`` (for example
    ``project.customer_id`` or ``my_skill.amount``), not author DSL prefixes like
    ``memory.`` or legacy ``session.``.
    """
    stripped = entry_name.strip()
    if "." not in stripped:
        return (
            "Memory keys in tools must be scoped as '<scope>.<entry>' "
            "(for example 'project.customer_id' or '<skill_id>.field'), "
            f"not bare {entry_name!r}."
        )
    namespace, separator, remainder = stripped.partition(".")
    if not separator or not namespace or not remainder:
        return (
            "Memory keys in tools must be scoped as '<scope>.<entry>' "
            f"(for example 'project.customer_id' or '<skill_id>.field'), "
            f"not {entry_name!r}."
        )
    if namespace in _INVALID_TOOL_MEMORY_KEY_PREFIXES:
        return (
            f"Memory key {entry_name!r} uses a DSL prefix {namespace!r}; "
            "in tool code pass 'scope.entry' only (for example 'project.customer_id'), "
            "not 'memory.' or 'session.'."
        )
    return None
