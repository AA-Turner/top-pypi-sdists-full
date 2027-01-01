"""Allowlist for dropping successful built-in tool turns from LLM history.

The prompt rebuild reads ``ToolExecuted.is_error`` and ``ToolExecuted.is_hint``
only. Both are stamped at dispatch time; this module does not inspect result
text.
"""

from __future__ import annotations

from typing import Final, Optional

# String names, not the schema module: that import cycle runs back through
# settable writes into history helpers.
HISTORY_COMPACT_TOOL_NAMES: Final[frozenset[str]] = frozenset(
    {
        "set_memory",
        "activate",
        "enter",
        "complete",
        "cancel",
    }
)


def omit_successful_builtin_from_history(
    tool_name: str,
    is_error: bool,
    is_hint: Optional[bool],
) -> bool:
    """Return whether a prior-turn tool call should be dropped from LLM history.

    Only an explicit clean success qualifies. An unclassified event (``is_hint``
    is ``None``) stays in history.
    """
    return tool_name in HISTORY_COMPACT_TOOL_NAMES and not is_error and is_hint is False
