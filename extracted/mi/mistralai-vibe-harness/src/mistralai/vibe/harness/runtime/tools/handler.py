"""Outbound interface for one Runtime built-in tool implementation."""

from typing import Protocol, runtime_checkable

from ...core import protocol as core_protocol
from .models import ToolExecutionResult


class BuiltinToolHandler(Protocol):
    """Execute one Core built-in using trusted context owned by its host adapter."""

    async def execute(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
    ) -> ToolExecutionResult: ...


@runtime_checkable
class AbandonableBuiltinToolHandler(BuiltinToolHandler, Protocol):
    """A built-in whose effect may outlive its call: `abandon` ends it once nothing will read the
    call's result, as when a restored Session answers the call as interrupted."""

    async def abandon(self, action: core_protocol.RuntimeBuiltinToolCallAction) -> None: ...


class FilesystemHandler(Protocol):
    """Execute one private Core-requested workspace filesystem Action."""

    async def execute(self, action: core_protocol.FilesystemAction) -> str: ...


__all__ = ["AbandonableBuiltinToolHandler", "BuiltinToolHandler", "FilesystemHandler"]
