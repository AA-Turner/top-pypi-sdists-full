"""Build and parse tool dispatch payloads for error detection."""

from __future__ import annotations

import ast
import json
from typing import Any, Optional

from rasa.mantle.tools.argument_validation import (
    INVALID_ARGUMENTS_ERROR_CODE,
    RETRYABLE_KEY,
    format_retryable_error_as_json,
)

__all__ = (
    "ENGINE_REFUSAL_ERROR_CODE",
    "INVALID_ARGUMENTS_ERROR_CODE",
    "error_from_tool_payload",
    "format_engine_refusal_as_json",
    "format_error_as_json",
    "format_not_routable_activate_refusal_as_json",
    "format_retryable_error_as_json",
    "is_engine_refusal",
    "is_invalid_arguments_error",
    "is_repeat_stopping_error",
    "is_retryable_tool_error",
)

# Checked in priority order when both keys are present.
_ERROR_RESULT_KEYS: tuple[str, ...] = ("error", "errors")
ENGINE_REFUSAL_ERROR_CODE = "engine_refusal"


def format_error_as_json(message: str) -> str:
    """Serialise a dispatch failure for the LLM and tracker error detection."""
    return json.dumps({"error": message})


def format_engine_refusal_as_json(message: str) -> str:
    """Serialise a refusal from before the tool was allowed to do its work.

    The ``error`` text is what the model sees. ``code`` lets the turn loop
    tell this apart from a tool that ran and failed, without parsing the
    sentence. Identical retries of this payload are not useful.
    """
    return json.dumps({"error": message, "code": ENGINE_REFUSAL_ERROR_CODE})


def format_not_routable_activate_refusal_as_json(target_id: str) -> str:
    """Serialise the refusal when ``activate`` names a target that cannot start.

    Tells the model not to act out the skill itself, then points it at another
    skill or at telling the user it cannot help.
    """
    return format_engine_refusal_as_json(
        f"Cannot activate '{target_id}': the skill cannot be started right now. "
        "Do not act out its steps yourself. Start a different skill if one fits "
        "the request. If none does, tell the user you are not able to handle "
        "this task right now."
    )


def is_retryable_tool_error(payload: Any) -> bool:
    """Test whether a tool payload explicitly marks an error as retryable."""
    parsed = _parse_tool_payload(payload)
    is_error, _ = _error_from_parsed_payload(parsed)
    return is_error and isinstance(parsed, dict) and parsed.get(RETRYABLE_KEY) is True


def is_engine_refusal(payload: Any) -> bool:
    """Test whether a payload is an engine refusal from before the tool ran."""
    parsed = _parse_tool_payload(payload)
    is_error, _ = _error_from_parsed_payload(parsed)
    return (
        is_error
        and isinstance(parsed, dict)
        and parsed.get("code") == ENGINE_REFUSAL_ERROR_CODE
    )


def is_invalid_arguments_error(payload: Any) -> bool:
    """Test whether a payload is the engine's schema-validation reject."""
    parsed = _parse_tool_payload(payload)
    is_error, _ = _error_from_parsed_payload(parsed)
    return (
        is_error
        and isinstance(parsed, dict)
        and parsed.get(RETRYABLE_KEY) is True
        and parsed.get("code") == INVALID_ARGUMENTS_ERROR_CODE
    )


def is_repeat_stopping_error(payload: Any) -> bool:
    """Test whether an identical retry of this payload should end the turn.

    An engine refusal and a schema reject fail the same way when the request
    is unchanged. A timeout or a tool-function error does not: those can
    succeed on another try.
    """
    return is_engine_refusal(payload) or is_invalid_arguments_error(payload)


def _parse_tool_payload_string(payload_text: str) -> Any | None:
    """Parse a non-empty tool payload string as JSON or a Python literal."""
    for parser in (json.loads, ast.literal_eval):
        try:
            return parser(payload_text)
        except (SyntaxError, ValueError):
            continue
    return None


def _parse_tool_payload(payload: Any) -> Any:
    """Parse a tool payload when it is represented as text."""
    if not isinstance(payload, str):
        return payload
    payload_text = payload.strip()
    if not payload_text:
        return None
    return _parse_tool_payload_string(payload_text)


def _format_tool_error_value(value: Any) -> str:
    """Format an ``error`` or ``errors`` field from a parsed tool payload."""
    if isinstance(value, (list, dict)):
        return json.dumps(value, default=str)
    return str(value)


def _error_from_parsed_payload(parsed: Any) -> tuple[bool, Optional[str]]:
    """Return error state from a parsed tool dispatch payload."""
    if not isinstance(parsed, dict):
        return False, None
    for key in _ERROR_RESULT_KEYS:
        value = parsed.get(key)
        if value:
            return True, _format_tool_error_value(value)
    return False, None


def error_from_tool_payload(payload: Any) -> tuple[bool, Optional[str]]:
    """Return ``(is_error, error_message)`` parsed from a dispatch payload."""
    if payload is None:
        return False, None

    parsed = _parse_tool_payload(payload)
    return _error_from_parsed_payload(parsed)
