"""Runtime built-in tool contracts, policy, and shared result mapping."""

from .handler import BuiltinToolHandler
from .models import (
    ToolExecutionFailed,
    ToolExecutionResult,
    ToolExecutionSucceeded,
    ToolFailure,
    build_tool_execution_failure,
)
from .policy import (
    BUILTIN_FILESYSTEM_TOOLS,
    BuiltinToolPolicy,
    apply_builtin_tool_policy,
    resolve_builtin_tool_policy,
)
from .processes import (
    BUILTIN_PROCESS_TOOLS,
    BackgroundProcessToolHandler,
    build_background_process_tool_handlers,
)

__all__ = [
    "BUILTIN_FILESYSTEM_TOOLS",
    "BUILTIN_PROCESS_TOOLS",
    "BackgroundProcessToolHandler",
    "BuiltinToolHandler",
    "BuiltinToolPolicy",
    "ToolExecutionResult",
    "ToolExecutionFailed",
    "ToolExecutionSucceeded",
    "ToolFailure",
    "apply_builtin_tool_policy",
    "resolve_builtin_tool_policy",
    "build_background_process_tool_handlers",
    "build_tool_execution_failure",
]
