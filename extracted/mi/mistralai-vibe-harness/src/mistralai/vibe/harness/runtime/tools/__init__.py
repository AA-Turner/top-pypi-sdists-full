"""Runtime built-in tool contracts, policy, and shared result mapping."""

from typing import TYPE_CHECKING

from .._lazy_exports import submodules_on_first_access as _submodules_on_first_access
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

# A module `__getattr__` makes type checkers accept any imported name, so they do not see it.
if not TYPE_CHECKING:
    __getattr__ = _submodules_on_first_access(__name__)
    del TYPE_CHECKING, _submodules_on_first_access
