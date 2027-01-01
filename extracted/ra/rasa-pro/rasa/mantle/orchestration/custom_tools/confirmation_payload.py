"""JSON tool-result payloads for ``requires_confirmation`` pause and decline."""

from __future__ import annotations

import json
from typing import Optional

from rasa.mantle.llm.tool_names import TOOL_CANCEL
from rasa.mantle.orchestration.custom_tools.payload import (
    format_engine_refusal_as_json,
)


def awaiting_confirmation_tool_result(
    tool_name: str, confirmation_ask: Optional[str]
) -> str:
    """Build the JSON tool-result written when a call is paused for confirmation."""
    message = confirmation_ask or (
        f"Ask the user to confirm before running tool '{tool_name}'."
    )
    return json.dumps(
        {
            "status": "awaiting_confirmation",
            "message": message,
        }
    )


def declined_confirmation_tool_result(tool_name: str) -> str:
    """Build the JSON tool-result when confirmation is declined.

    Expected gate outcome (not a dispatch failure), so uses ``status`` like the
    pause payload rather than ``error``.
    """
    if tool_name == TOOL_CANCEL:
        # "the call was cancelled" would tell the model the skill was dropped.
        message = (
            f"User declined confirmation for tool '{tool_name}'; "
            "the skill is still active and cancel did not run."
        )
    else:
        message = (
            f"User declined confirmation for tool '{tool_name}'; "
            "the call was cancelled."
        )
    return json.dumps({"status": "declined", "message": message})


def superseded_confirmation_tool_result(tool_name: str) -> str:
    """Build the JSON tool-result when a newer confirmation replaces this pause.

    Distinct from :func:`declined_confirmation_tool_result` so prompt replay can
    tell an explicit user denial from a newest-wins topic switch.
    """
    if tool_name == TOOL_CANCEL:
        message = (
            f"Confirmation for tool '{tool_name}' was superseded by a newer "
            "confirmation request; cancel did not run and the skill is still "
            "active."
        )
    else:
        message = (
            f"Confirmation for tool '{tool_name}' was superseded by a newer "
            "confirmation request; the call was not run."
        )
    return json.dumps({"status": "superseded", "message": message})


def pending_tool_must_use_resolve_error(tool_name: str) -> str:
    """Build the JSON error when a gated tool is re-called while confirmation waits."""
    return format_engine_refusal_as_json(
        f"Tool '{tool_name}' is awaiting confirmation; call "
        "resolve_tool_confirmation with confirmed=true or confirmed=false."
    )


def resolved_tool_must_not_be_recalled_error(tool_name: str) -> str:
    """Build the JSON error when a resolved tool is re-called in the same turn."""
    return format_engine_refusal_as_json(
        f"Confirmation for tool '{tool_name}' was already resolved this turn; "
        "do not re-call the tool or ask for confirmation again."
    )
