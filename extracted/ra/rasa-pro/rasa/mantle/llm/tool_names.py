"""Canonical names for engine-owned tools.

Kept in a dependency-free leaf module so orchestration, skills, tools, and
prompts can reference tool names without pulling in schema builders.
"""

from __future__ import annotations

TOOL_ACTIVATE = "activate"
TOOL_ENTER = "enter"
TOOL_COMPLETE = "complete"
TOOL_CANCEL = "cancel"

TOOL_SET_MEMORY = "set_memory"
"""Batch tool for collect field values."""

TOOL_CORRECT = "correct"

TOOL_RESOLVE_TOOL_CONFIRMATION = "resolve_tool_confirmation"
"""Interpret the user's reply to a pending ``requires_confirmation`` gate."""

TOOL_SEARCH_KNOWLEDGE = "search_knowledge"
"""On-demand knowledge retrieval."""

TOOL_CANNOT_HELP = "cannot_help"
"""Decline an unsupported request."""

TOOL_LISTEN = "listen"
"""End the turn silently and wait for the next user utterance."""

TOOL_HANGUP = "hangup"
"""End the conversation. Runs only as an ordered-block ``execute_tool`` step."""

# Argument that carries values the user already stated for the skill being
# started. ``enter`` records the same object when the model sends one.
ACTIVATE_MEMORY_ITEMS = "memory_items"

# These ``execute_tool`` names end the turn instead of looking up a tool.
# ``listen`` is also a model-callable tool; ``hangup`` is not offered to the model.
TURN_CONTROL_EXECUTE_TOOL_NAMES: frozenset[str] = frozenset({TOOL_LISTEN, TOOL_HANGUP})

# Engine-owned tool names. Builder ``@tool`` functions must not reuse these.
FRAMEWORK_TOOL_NAMES: frozenset[str] = frozenset(
    {
        TOOL_ACTIVATE,
        TOOL_ENTER,
        TOOL_COMPLETE,
        TOOL_CANCEL,
        TOOL_SET_MEMORY,
        TOOL_CORRECT,
        TOOL_RESOLVE_TOOL_CONFIRMATION,
        TOOL_SEARCH_KNOWLEDGE,
        TOOL_CANNOT_HELP,
        TOOL_LISTEN,
        TOOL_HANGUP,
    }
)

# Tool names retired by a rename. Stored ``ToolExecuted`` events keep the name
# they were written under, so readers of persisted events map it through here.
LEGACY_TOOL_NAMES: dict[str, str] = {"set_fields": TOOL_SET_MEMORY}

# Local ``@tool`` functions must not reuse these. Includes retired names so a
# custom builder tool cannot collide with the alias used for pre-rename
# tracker events. MCP imports stay gated on ``FRAMEWORK_TOOL_NAMES`` only —
# an external tool may still be named like a retired engine tool.
RESERVED_LOCAL_TOOL_NAMES: frozenset[str] = FRAMEWORK_TOOL_NAMES | frozenset(
    LEGACY_TOOL_NAMES
)


def canonical_tool_name(tool_name: str) -> str:
    """Return the current name of *tool_name*, mapping a retired name forward."""
    return LEGACY_TOOL_NAMES.get(tool_name, tool_name)
