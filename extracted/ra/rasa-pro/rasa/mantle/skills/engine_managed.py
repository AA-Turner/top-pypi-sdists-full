"""Code-owned set of engine-managed skill ids.

Engine-only lifecycle skills are identified by this frozen set, not by an
authorable ``routing.engine_managed`` flag. Project overrides of these ids stay
engine-owned and are never LLM-routable.
"""

from __future__ import annotations

from rasa.mantle.skills.builtin_skill_ids import (
    BUILTIN_BUTTON_SKIPPED,
    BUILTIN_COMPLETED,
    BUILTIN_CONTINUE_INTERRUPTED,
    BUILTIN_CUSTOMER_SATISFACTION,
    BUILTIN_INTERNAL_ERROR,
    BUILTIN_SESSION_START,
    BUILTIN_SILENCE_TIMEOUT,
    BUILTIN_UNSUPPORTED_REQUEST_HANDLER,
)

ENGINE_MANAGED_SKILL_IDS: frozenset[str] = frozenset(
    {
        BUILTIN_BUTTON_SKIPPED,
        BUILTIN_COMPLETED,
        BUILTIN_CONTINUE_INTERRUPTED,
        BUILTIN_CUSTOMER_SATISFACTION,
        BUILTIN_INTERNAL_ERROR,
        BUILTIN_SESSION_START,
        BUILTIN_SILENCE_TIMEOUT,
        BUILTIN_UNSUPPORTED_REQUEST_HANDLER,
    }
)

# Engine-managed ids that a ``/<skill_id>`` command may start. All other
# engine-managed ids stay orchestrator-only (LLM routing never starts any of
# them). Channels that send ``/session_start`` still use the reserved lifecycle
# message; this allowlist is for the skill-folder command shape.
COMMAND_STARTABLE_ENGINE_MANAGED_SKILL_IDS: frozenset[str] = frozenset(
    {
        BUILTIN_SESSION_START,
    }
)


def is_engine_managed(skill_id: str) -> bool:
    """Return whether *skill_id* is an engine-owned lifecycle skill."""
    return skill_id in ENGINE_MANAGED_SKILL_IDS


def is_command_startable_engine_managed(skill_id: str) -> bool:
    """Return whether an engine-managed *skill_id* may start from a skill command."""
    return skill_id in COMMAND_STARTABLE_ENGINE_MANAGED_SKILL_IDS
