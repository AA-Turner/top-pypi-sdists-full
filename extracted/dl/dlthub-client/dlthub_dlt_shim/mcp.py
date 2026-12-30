"""The MCP features that a plugin contributes, and the required access of each tool.

dlt does not serve a tool whose required access exceeds the granted access. dlt
treats a tool that declares nothing as one that requires all access. The declaration
must be the class of dlt, which dlt 1.28-1.30 does not have. Such a dlt reads no
declaration and serves every tool, so `_RequiresAccess` has no effect there.
"""

# Python internals
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, cast

# Other libraries
from dlt._workspace._plugins import McpFeatures


@dataclass(frozen=True)
class _RequiresAccess:
    """The access declaration for dlt 1.28-1.30, with the field names of dlt.

    Attributes:
        local: Verbs the tool needs on the developer's own machine.
        data: Verbs it needs on the data of the workspace.
        context: Verbs it needs on the context graph: job runs, jobs, telemetry.
    """

    local: Sequence[str] = ()
    data: Sequence[str] = ()
    context: Sequence[str] = ()


def _get_requires_access() -> type[Any]:
    try:
        # Other libraries
        from dlt._workspace.access import (  # type: ignore[import-not-found,unused-ignore]
            RequiresAccess,
        )
    except ImportError:
        return _RequiresAccess
    return cast(type[Any], RequiresAccess)


RequiresAccess = _get_requires_access()

__all__ = ["McpFeatures", "RequiresAccess"]
