"""Outbound interface for one Runtime built-in tool implementation."""

from typing import Protocol

from ...core import protocol as core_protocol
from .models import ToolExecutionResult


class BuiltinToolHandler(Protocol):
    """Execute one Core built-in using trusted context owned by its host adapter."""

    async def execute(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
    ) -> ToolExecutionResult: ...


class FilesystemHandler(Protocol):
    """Execute one private Core-requested workspace filesystem Action."""

    async def execute(self, action: core_protocol.FilesystemAction) -> str: ...


__all__ = ["BuiltinToolHandler", "FilesystemHandler"]
