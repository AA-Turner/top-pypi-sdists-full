"""Resolve Mantle MCP ``meta_map.from_memory`` at send time.

Configured memory fields are read when the tool is called and merged into MCP
``_meta``. The values are not shown to the LLM.

Whether those field names are declared is an authoring check in
:mod:`rasa.mantle.tools.validation`. Field names must be scoped as
``<skill_id>.<entry>`` or ``project.<entry>`` at train time.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from rasa.core.config.available_endpoints import MCPMetaMapConfig
from rasa.mantle.memory.manager import MemoryAccessError

if TYPE_CHECKING:
    from rasa.mantle.memory.memory_slice import MemorySlice


def mcp_meta_runtime_values(
    meta_map: Optional[MCPMetaMapConfig],
    memory: "MemorySlice",
) -> dict[str, Any]:
    """Read ``from_memory`` fields for one MCP call.

    Each configured field must be a scoped slot name
    (``<skill_id>.<entry>`` or ``project.<entry>``). An unset, unreadable, or
    unscoped field is ``None``.

    Args:
        meta_map: Server ``meta_map``, or ``None`` when the server has none.
        memory: Skill- and target-scoped memory view for this call.

    Returns:
        Configured field name to current value. Empty when ``from_memory`` is unset.
    """
    if meta_map is None or not meta_map.from_memory:
        return {}

    result: dict[str, Any] = {}
    for entry in meta_map.from_memory:
        try:
            result[entry.field] = memory.get_declared(entry.field.strip())
        except MemoryAccessError:
            result[entry.field] = None
    return result
