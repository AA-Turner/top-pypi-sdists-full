"""The required access of each tool, which the MCP server of dlt checks.

Declared in the return annotation, never through a decorator that rewrites
``__annotations__``: a rewritten one is not carried through ``functools.wraps``
on 3.14.
"""

from __future__ import annotations

# Current package
from dlthub_dlt_shim.mcp import RequiresAccess

#: Reads the context graph (telemetry, job runs and job definitions) and nothing
#: else. The verbs are tuples, because an ``Annotated`` alias with a list is
#: unhashable.
CONTEXT_READ = RequiresAccess(context=("read",))
#: Reads the context graph for the destination, then the pipeline state there.
RESTORE_ACCESS = RequiresAccess(context=("read",), data=("read",))

__all__ = ["CONTEXT_READ", "RESTORE_ACCESS", "RequiresAccess"]
