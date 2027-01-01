"""agno ``MCPTools`` whose failed connect skips the server instead of cancelling the run.

When a server fails the handshake, the MCP client's task group cancels the task that opened it. agno 2.9.0 lets that
``CancelledError`` out of ``connect()``, and agno's own pre-run connect catches only ``Exception``, so one unreachable
server ended the whole run. This subclass unwinds the half-open session, which lifts that cancel, and answers like any
other failed connect: the toolkit stays unconnected and the run goes on without it. A real cancellation of the task
is still raised.
"""

import asyncio
from functools import lru_cache

from loguru import logger


def _cancel_pending() -> bool:
    """True while the current task still has an outside cancel request (Python 3.11+; earlier Pythons cannot tell)."""
    task = asyncio.current_task()
    cancelling = getattr(task, "cancelling", None)
    return bool(cancelling()) if callable(cancelling) else False


@lru_cache(maxsize=4)
def isolated_mcp_tools_cls(base):
    """A subclass of ``base`` (agno's ``MCPTools``) that answers a transport-cancelled connect like a failed one."""

    class IsolatedMCPTools(base):
        async def connect(self, *args, **kwargs):
            try:
                await super().connect(*args, **kwargs)
            except asyncio.CancelledError:
                await self._safe_cleanup()
                if _cancel_pending():
                    raise
                logger.warning(f"MCP server {self.name} dropped the session while connecting; its tools are unavailable")

    return IsolatedMCPTools
