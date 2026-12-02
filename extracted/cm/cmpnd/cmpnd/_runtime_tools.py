"""Private provenance for tools that a program's author did not write.

CMPND adds marked tools while a program runs, and `dspy.ReAct` adds its own final-output
tool. Neither belongs in a program's packaged source, its identity or its tool spans.
"""

from __future__ import annotations

from typing import Any, TypeVar

_RUNTIME_TOOL_MARKER = "_cmpnd_runtime_tool"


class _RuntimeToolProvenance:
    """An in-process token that keeps its identity through DSPy module copies."""

    def __copy__(self) -> _RuntimeToolProvenance:
        return self

    def __deepcopy__(self, memo: dict[int, Any]) -> _RuntimeToolProvenance:
        del memo
        return self


_RUNTIME_TOOL_PROVENANCE = _RuntimeToolProvenance()
_T = TypeVar("_T")


def mark_runtime_tool(tool: _T) -> _T:
    """Mark a platform-created tool without trusting a caller-chosen boolean."""
    setattr(tool, _RUNTIME_TOOL_MARKER, _RUNTIME_TOOL_PROVENANCE)
    function = getattr(tool, "func", None)
    if function is not None:
        setattr(function, _RUNTIME_TOOL_MARKER, _RUNTIME_TOOL_PROVENANCE)
    return tool


def is_react_final_tool(name: str, tool: object) -> bool:
    """Return whether this is the tool `dspy.ReAct` adds to end a run.

    DSPy 3.4 and earlier name it `finish`. DSPy 3.5 names it `submit` and refuses a user
    tool of that name in ReAct, but another module may carry a user tool called `submit`,
    so the check reads where the callable came from.
    """
    if name == "finish":
        return True
    function = getattr(tool, "func", None)
    return name == "submit" and getattr(function, "__qualname__", "").endswith("._make_submit_tool.<locals>.submit")


def is_runtime_tool(tool: object) -> bool:
    """Return whether this process marked the tool or its wrapped callable."""
    if getattr(tool, _RUNTIME_TOOL_MARKER, None) is _RUNTIME_TOOL_PROVENANCE:
        return True
    function = getattr(tool, "func", None)
    return getattr(function, _RUNTIME_TOOL_MARKER, None) is _RUNTIME_TOOL_PROVENANCE
