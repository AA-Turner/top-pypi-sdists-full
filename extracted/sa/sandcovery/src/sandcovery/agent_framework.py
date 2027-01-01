from __future__ import annotations

import shlex
from typing import Any

from agent_framework import (
    AgentSession,
    ContextProvider,
    SessionContext,
    SupportsAgentRun,
    tool,
)

from ._client import AsyncSandcovery, named
from ._models import ExecResult


class SandcoveryCodeActProvider(ContextProvider):
    def __init__(
        self,
        sandcovery: AsyncSandcovery,
        sandbox_id: str,
        source_id: str = "sandcovery_codeact",
    ) -> None:
        super().__init__(source_id)
        sandboxes = named(sandcovery, "agent-framework").sandboxes

        async def execute_code(code: str) -> ExecResult:
            return await sandboxes.exec(
                sandbox_id, f"exec python3 -c {shlex.quote(code)} </dev/null"
            )

        self._tool = tool(
            execute_code,
            description=(
                "Run a Python 3 program in a Sandcovery sandbox and get back its exit_code, stdout, stderr and duration_ms. "
                "Print every value you need, because the value of the last expression is not returned. "
                "Each call runs Python as a new process, so variables do not carry over between calls. "
                "Files you write stay for later calls while the same sandbox keeps running without interruption. Retention after a pause and resume is not promised."
            ),
        )

    async def before_run(
        self,
        *,
        agent: SupportsAgentRun,
        session: AgentSession,
        context: SessionContext,
        state: dict[str, Any],
    ) -> None:
        context.extend_tools(self.source_id, [self._tool])
