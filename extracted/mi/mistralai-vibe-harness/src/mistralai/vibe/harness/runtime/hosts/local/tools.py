"""Local execution adapters for path-contained Harness file operations."""

import asyncio
from pathlib import Path
from typing import ClassVar, cast

from pydantic import JsonValue

from .... import sandbox_helpers
from ....core import protocol as core_protocol
from ....sandbox_helpers.running_calls import StopOutcome
from ...tools.handler import BuiltinToolHandler
from ...tools.models import (
    ToolExecutionResult,
    ToolExecutionResultAdapter,
)
from ...tools.sandbox import (
    SandboxFilesystemHandler,
    SandboxToolExecutor,
    SandboxToolRequest,
    build_workspace_file_handlers,
)

MAX_FILE_BYTES = sandbox_helpers.MAX_FILE_BYTES


class LocalSandboxToolExecutor(SandboxToolExecutor):
    """Execute validated built-ins inside one trusted local workspace."""

    supports_outside_default_scope: ClassVar[bool] = True

    def __init__(self, workspace: Path) -> None:
        self._workspace = workspace.resolve(strict=True)
        if not self._workspace.is_dir():
            raise ValueError(f"workspace is not a directory: {self._workspace}")

    def resolve_outside_default_scope_path(self, requested: str) -> Path:
        """Resolve one explicitly approved local file call against this workspace."""
        return sandbox_helpers.path_policy.resolve_outside_default_scope_path(
            self._workspace, requested
        ).path

    def is_outside_default_scope_path(self, requested: str, resolved: Path) -> bool:
        """Whether plain default-scope resolution would not reach ``resolved``."""
        try:
            default_resolved = sandbox_helpers.path_policy.resolve_file_tool_path(
                self._workspace, requested
            ).path
            default_canonical = sandbox_helpers.path_policy.resolve_outside_default_scope_path(
                self._workspace, str(default_resolved)
            ).path
        except (sandbox_helpers.SandboxToolError, OSError, ValueError):
            return True
        return default_canonical != resolved

    async def execute(self, request: SandboxToolRequest) -> ToolExecutionResult:
        if request.operation == "bash":
            raise ValueError("local workspace tools do not execute host commands")

        payload: dict[str, JsonValue] = {
            **request.arguments,
            "workspace": str(self._workspace),
            **(
                {
                    "allow_outside_default_scope": True,
                    **(
                        {"authorized_path": request.authorized_path}
                        if request.authorized_path is not None
                        else {}
                    ),
                }
                if request.allow_outside_default_scope
                else {}
            ),
        }
        payload.pop("extra_roots", None)
        response = await asyncio.to_thread(
            sandbox_helpers.execute,
            request.operation,
            cast(sandbox_helpers.SandboxToolRequest, payload),
        )
        return ToolExecutionResultAdapter.validate_python(response)

    async def stop_call(self, call_key: str) -> StopOutcome:
        """These tools run no bash calls, so none runs on."""

        del call_key
        return "not_running"


class LocalWorkspaceTools:
    """Build path-contained file operations for one trusted local workspace."""

    def __init__(self, workspace: Path) -> None:
        executor = LocalSandboxToolExecutor(workspace)
        self._handlers = build_workspace_file_handlers(executor)
        self._filesystem = SandboxFilesystemHandler(executor)

    @property
    def handlers(
        self,
    ) -> dict[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler]:
        return dict(self._handlers)

    async def execute(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
    ) -> ToolExecutionResult:
        return await self._handlers[action.call.name].execute(action)

    @property
    def filesystem(self) -> SandboxFilesystemHandler:
        return self._filesystem


__all__ = [
    "LocalSandboxToolExecutor",
    "LocalWorkspaceTools",
    "MAX_FILE_BYTES",
]
