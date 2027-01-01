"""Internal result of one engine tool dispatch.

Builder tools still return :class:`~rasa.mantle.tools.result.ToolResult`. That
value is adapted into a :class:`DispatchResult` before it leaves
``dispatch_tool_call``. Built-in handlers set ``status`` at the decision site
so history compaction does not parse receipt text.
"""

from __future__ import annotations

from typing import Final, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from rasa.mantle.orchestration.custom_tools.payload import (
    INVALID_ARGUMENTS_ERROR_CODE,
    error_from_tool_payload,
    format_engine_refusal_as_json,
    format_error_as_json,
    format_retryable_error_as_json,
    is_engine_refusal,
    is_invalid_arguments_error,
)
from rasa.mantle.orchestration.hooks.tool_result import ToolResultHookOutcome


def join_field_notes(*notes: str | None) -> str | None:
    """Join field or tool notes, keeping a structured error payload intact.

    A same-skill ``activate`` can record fields and then refuse with JSON.
    Concatenating those as prose hides ``error`` / ``code`` from the parsers.
    """
    parts = [note for note in notes if note]
    if not parts:
        return None
    if len(parts) == 1:
        return parts[0]
    prose: list[str] = []
    error_messages: list[str] = []
    saw_error = False
    saw_engine_refusal = False
    saw_invalid_arguments = False
    for part in parts:
        is_error, message = error_from_tool_payload(part)
        if not is_error:
            prose.append(part)
            continue
        saw_error = True
        if is_engine_refusal(part):
            saw_engine_refusal = True
        if is_invalid_arguments_error(part):
            saw_invalid_arguments = True
        error_messages.append(message or part)
    if not saw_error:
        return "; ".join(parts)
    combined = "; ".join([*prose, *error_messages])
    if saw_engine_refusal:
        return format_engine_refusal_as_json(combined)
    if saw_invalid_arguments:
        return format_retryable_error_as_json(
            combined, code=INVALID_ARGUMENTS_ERROR_CODE
        )
    return format_error_as_json(combined)


DispatchStatus = Literal["success", "error", "hint"]

STATUS_SUCCESS: Final[DispatchStatus] = "success"
STATUS_ERROR: Final[DispatchStatus] = "error"
STATUS_HINT: Final[DispatchStatus] = "hint"

_STATUS_RANK: Final[dict[DispatchStatus, int]] = {
    STATUS_SUCCESS: 0,
    STATUS_HINT: 1,
    STATUS_ERROR: 2,
}


class DispatchResult(BaseModel):
    """LLM-facing content plus an explicit dispatch status."""

    model_config = ConfigDict(frozen=True)

    content: Optional[str] = None
    status: DispatchStatus = Field(default=STATUS_SUCCESS)
    # True when the call paused for requires_confirmation. ``content`` is then the
    # pause payload, not a tool result, so result hooks do not run on it.
    awaiting_confirmation: bool = False
    # Set when this call confirmed a paused ordered-block step: the confirmed
    # tool's hooks already ran on its result, so the call reports that result
    # and the orchestrator does not hook it again.
    hooked_result: Optional[ToolResultHookOutcome] = None

    @property
    def is_error(self) -> bool:
        """Return whether this dispatch is a hard failure."""
        return self.status == STATUS_ERROR


def dispatch_success(content: Optional[str] = None) -> DispatchResult:
    """Build a successful dispatch result."""
    return DispatchResult(content=content, status=STATUS_SUCCESS)


def dispatch_error(content: str) -> DispatchResult:
    """Build a hard-failure dispatch result."""
    return DispatchResult(content=content, status=STATUS_ERROR)


def dispatch_hint(content: str) -> DispatchResult:
    """Build a guidance / partial / continuation dispatch result."""
    return DispatchResult(content=content, status=STATUS_HINT)


def merge_dispatch_results(*parts: Optional[DispatchResult]) -> DispatchResult:
    """Join content and take the strongest status (error > hint > success)."""
    present = [part for part in parts if part is not None]
    if not present:
        return dispatch_success(None)
    content = join_field_notes(*(part.content for part in present))
    status = max(
        (part.status for part in present),
        key=lambda item: _STATUS_RANK[item],
    )
    if content is not None and status == STATUS_SUCCESS:
        is_error, _ = error_from_tool_payload(content)
        if is_error:
            status = STATUS_ERROR
    return DispatchResult(content=content, status=status)


def coerce_dispatch_result(value: object) -> DispatchResult:
    """Accept a dispatch result, or a string or ``None`` payload.

    Test doubles still return the tool text. Any other type is a programming
    error: treating it as a success would drop the payload and could hide a
    failed built-in from history.
    """
    if isinstance(value, DispatchResult):
        return value
    if isinstance(value, str) or value is None:
        return dispatch_result_from_payload(value)
    raise TypeError(
        "dispatch_tool_call must return DispatchResult, str, or None, "
        f"got {type(value).__name__}"
    )


def dispatch_result_from_payload(content: Optional[str]) -> DispatchResult:
    """Adapt a serialized tool payload using structured ``error`` / ``errors`` only."""
    if content is None:
        return dispatch_success(None)
    is_error, _ = error_from_tool_payload(content)
    if is_error:
        return dispatch_error(content)
    return dispatch_success(content)
