"""Bundled default skills.

These skills are merged into every project at bootstrap time via the
skill catalog (defaults first; project skills take precedence on duplicate IDs).
"""

from enum import StrEnum

from rasa.mantle.memory.manager import DECLINE_TYPE_ENTRY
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
from rasa.mantle.skills.catalog import load_builtin_skill_catalog
from rasa.mantle.skills.engine_managed import (
    COMMAND_STARTABLE_ENGINE_MANAGED_SKILL_IDS,
    ENGINE_MANAGED_SKILL_IDS,
    is_command_startable_engine_managed,
    is_engine_managed,
)

# Built-in skill ids and their compiled entry target ids.
BUILTIN_BUTTON_SKIPPED_TARGET_ID = f"{BUILTIN_BUTTON_SKIPPED}__main"

BUILTIN_COMPLETED_TARGET_ID = f"{BUILTIN_COMPLETED}__main"

BUILTIN_CUSTOMER_SATISFACTION_TARGET_ID = f"{BUILTIN_CUSTOMER_SATISFACTION}__main"

BUILTIN_CONTINUE_INTERRUPTED_TARGET_ID = f"{BUILTIN_CONTINUE_INTERRUPTED}__main"
# Public memory entry collected by ``builtin_continue_interrupted`` and read
# by the executor after that skill completes (resume vs dismiss).
WANTS_TO_RESUME_ENTRY = "wants_to_resume"
# Generic label used when the paused task has no display label to show.
INTERRUPTED_SKILL_NAME_FALLBACK = "your previous request"

BUILTIN_UNSUPPORTED_REQUEST_HANDLER_TARGET_ID = (
    f"{BUILTIN_UNSUPPORTED_REQUEST_HANDLER}__main"
)

# The ``cannot_help`` dispatch writes ``DECLINE_TYPE_ENTRY`` as a system item so the
# decline skill's gate step can pick the matching decline. Its two valid values
# are both out-of-scope requests: whether the request is in the agent's domain or
# outside it.
DECLINE_TYPE_IN_DOMAIN_OUT_OF_SCOPE = "in_domain_out_of_scope"
DECLINE_TYPE_OUT_OF_DOMAIN_OUT_OF_SCOPE = "out_of_domain_out_of_scope"

BUILTIN_INTERNAL_ERROR_TARGET_ID = f"{BUILTIN_INTERNAL_ERROR}__main"


class InternalErrorReason(StrEnum):
    """Why the engine answered with the internal error skill or its reply.

    The first six can happen inside a turn and each has a branch in the skill.
    The rest happen outside a turn, where one reply is spoken and the reason is
    only recorded.
    """

    ITERATION_LIMIT = "iteration_limit"
    MODEL_CALL_FAILED = "model_call_failed"
    MODEL_REQUEST_HOOK_FAILED = "model_request_hook_failed"
    TOOL_CALL_HOOK_FAILED = "tool_call_hook_failed"
    COULD_NOT_FINISH = "could_not_finish"
    INTERNAL_ERROR = "internal_error"
    SESSION_START_FAILED = "session_start_failed"
    TRACKER_FAILED = "tracker_failed"
    REST_MESSAGE_FAILED = "rest_message_failed"
    VOICE_TURN_FAILED = "voice_turn_failed"


class ErrorHandledBy(StrEnum):
    """Who spoke for the engine when it answered an error."""

    BUILTIN_INTERNAL_ERROR_SKILL = "builtin_internal_error_skill"
    BUILTIN_REPLY = "builtin_reply"
    FIXED_FALLBACK = "fixed_fallback"


UTTER_INTERNAL_ERROR = "utter_internal_error"
UTTER_OUTSIDE_TURN_ERROR = "utter_outside_turn_error"
"""Packaged reply for a failure outside an engine turn.

No skill can run there, so it is not part of ``builtin_internal_error``. Builders
reword it in ``responses.yml`` apart from ``utter_internal_error``.
"""
UTTER_MODEL_CALL_ERROR = "utter_model_call_error"
"""Packaged recovery for an unexpected model failure or a failed skill search.

``metadata.rephrase`` is ignored: the model is what failed. The raw error stays
in logs.
"""
UTTER_MODEL_REQUEST_HOOK_ERROR = "utter_model_request_hook_error"
"""Packaged response when ``modify_model_request`` crashes or times out."""
UTTER_TOOL_CALL_HOOK_ERROR = "utter_tool_call_hook_error"
"""Packaged response when ``modify_tool_call`` crashes or times out."""
UTTER_COULD_NOT_FINISH = "utter_could_not_finish"
"""Spoken when a repeated tool request is stopped before the iteration cap.

Not a model failure. Builders override it in ``responses.yml``. Rephrase is
ignored: the model is the thing that was looping.
"""
UTTER_ITERATION_LIMIT = "utter_iteration_limit"
"""Packaged recovery when a turn reaches the iteration cap.

The only turn-error reply that honours ``metadata.rephrase``: the model was
working, it just did not converge. The packaged default does not set it.
"""
NON_REPHRASEABLE_ERROR_REPLIES = frozenset(
    {
        UTTER_INTERNAL_ERROR,
        UTTER_MODEL_CALL_ERROR,
        UTTER_MODEL_REQUEST_HOOK_ERROR,
        UTTER_TOOL_CALL_HOOK_ERROR,
        UTTER_COULD_NOT_FINISH,
        UTTER_OUTSIDE_TURN_ERROR,
    }
)
"""Error replies spoken as written.

The model may be what failed, so these never ask it to reword them. The outside-turn
reply is never reworded either: it is spoken where no model call can run. The
iteration limit reply is the exception: its model was working.
"""

BUILTIN_SESSION_START_TARGET_ID = f"{BUILTIN_SESSION_START}__main"

BUILTIN_SILENCE_TIMEOUT_TARGET_ID = f"{BUILTIN_SILENCE_TIMEOUT}__main"

__all__ = [
    "BUILTIN_BUTTON_SKIPPED",
    "BUILTIN_BUTTON_SKIPPED_TARGET_ID",
    "BUILTIN_INTERNAL_ERROR",
    "BUILTIN_INTERNAL_ERROR_TARGET_ID",
    "NON_REPHRASEABLE_ERROR_REPLIES",
    "UTTER_COULD_NOT_FINISH",
    "UTTER_INTERNAL_ERROR",
    "UTTER_ITERATION_LIMIT",
    "UTTER_MODEL_CALL_ERROR",
    "UTTER_MODEL_REQUEST_HOOK_ERROR",
    "UTTER_OUTSIDE_TURN_ERROR",
    "UTTER_TOOL_CALL_HOOK_ERROR",
    "ErrorHandledBy",
    "InternalErrorReason",
    "DECLINE_TYPE_ENTRY",
    "DECLINE_TYPE_IN_DOMAIN_OUT_OF_SCOPE",
    "DECLINE_TYPE_OUT_OF_DOMAIN_OUT_OF_SCOPE",
    "BUILTIN_COMPLETED",
    "BUILTIN_COMPLETED_TARGET_ID",
    "BUILTIN_CONTINUE_INTERRUPTED",
    "BUILTIN_CONTINUE_INTERRUPTED_TARGET_ID",
    "WANTS_TO_RESUME_ENTRY",
    "INTERRUPTED_SKILL_NAME_FALLBACK",
    "BUILTIN_CUSTOMER_SATISFACTION",
    "BUILTIN_CUSTOMER_SATISFACTION_TARGET_ID",
    "BUILTIN_SESSION_START",
    "BUILTIN_SESSION_START_TARGET_ID",
    "BUILTIN_SILENCE_TIMEOUT",
    "BUILTIN_SILENCE_TIMEOUT_TARGET_ID",
    "BUILTIN_UNSUPPORTED_REQUEST_HANDLER",
    "BUILTIN_UNSUPPORTED_REQUEST_HANDLER_TARGET_ID",
    "COMMAND_STARTABLE_ENGINE_MANAGED_SKILL_IDS",
    "ENGINE_MANAGED_SKILL_IDS",
    "is_command_startable_engine_managed",
    "is_engine_managed",
    "load_builtin_skill_catalog",
]
