"""Interface implemented by each qualified agent runtime backend."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Protocol

from agntspace.agent_execution.models import (
    ExecutionEvent,
    ExecutionRequest,
    ExecutionResult,
    RuntimeCapabilities,
)


class AgentExecutionBackend(Protocol):
    @property
    def backend_id(self) -> str: ...

    async def capabilities(self) -> RuntimeCapabilities: ...

    async def start(self, request: ExecutionRequest) -> str: ...

    def events(self, attempt_id: str, *, after_sequence: int = 0) -> AsyncIterator[ExecutionEvent]: ...

    async def approve(self, attempt_id: str, approval_id: str, *, approved: bool) -> bool:
        """Deliver an idempotent decision; True also means already delivered."""
        ...

    async def interrupt(self, attempt_id: str) -> bool: ...

    async def resume(self, request: ExecutionRequest, checkpoint_ref: str) -> bool: ...

    async def result(self, attempt_id: str) -> ExecutionResult | None: ...

