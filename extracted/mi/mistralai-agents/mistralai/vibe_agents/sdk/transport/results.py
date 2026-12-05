"""Read a Harness Turn's text, tool calls and parsed output from its history and termination."""

from collections.abc import Sequence
from dataclasses import dataclass

from pydantic import BaseModel, JsonValue, ValidationError

from mistralai.vibe.harness.app_server.session import (
    CancelledTermination,
    CompletedTermination,
    ContentBlockAdapter,
    HistoryEntry,
    MessageHistoryEntry,
    TextContentBlock,
    ToolCallHistoryEntry,
    ToolResultHistoryEntry,
)

# The code of the result a session adds for a tool call it showed while the model wrote it, when the
# call never ran: the model call that started it failed or was retried, or the turn ended first.
TOOL_CALL_CANCELLED_CODE = "tool_call_cancelled"


@dataclass(frozen=True, slots=True)
class ToolCall:
    """One tool call the model made during the turn.

    ``name`` is the tool's full ID, such as ``client.get_weather``, not the name the model calls.
    A call to a tool that does not exist keeps the model's name.
    In the ``tool_calls`` of a ``post_llm_call`` or ``post_agent_turn`` hook, the call is not
    resolved yet, so ``name`` is the name the model called, such as ``get_weather``.
    A call that did not run is listed too: a permission rule denied it, a user rejected it at
    approval, its approval timed out, a hook skipped it or failed on it, the agent refused it
    (``invalid_tool_call``: arguments that are not valid JSON or that the schema rejects, an unknown
    tool, ``wait`` beside other calls), or, inside ``run_typescript``, its arguments did not match the
    tool's input schema or the program's time budget stopped it before it started.
    A call shown while the model wrote it that never ran is not listed: a session that shows tool calls
    while the model writes them adds one, then gives it a ``ToolResultEntry`` with ``is_error`` ``True``
    when the model call fails or is retried, or the turn ends, first.
    ``arguments`` is the call's arguments: in ``Completed.tool_calls``, the ones a ``pre_tool_call`` hook
    set, else the model's; in a hook's ``tool_calls``, the model's. Arguments that are not valid JSON are
    the raw string, and a session of a deployed agent may report any JSON value.
    """

    name: str
    """The tool's full ID, such as ``client.get_weather``, not the name the model calls. A call to a
    tool that does not exist keeps the model's name."""
    arguments: JsonValue
    """The call's arguments: in ``Completed.tool_calls``, the ones a ``pre_tool_call`` hook set, else the
    model's; in a hook's ``tool_calls``, the model's. Arguments that are not valid JSON are the raw
    string, and a session of a deployed agent may report any JSON value."""


def turn_text(
    termination: CompletedTermination | CancelledTermination | None, entries: Sequence[HistoryEntry]
) -> str | None:
    """A turn's text: the text of its output, else its latest assistant text, else ``None``.

    ``entries`` are the turn's own history entries, oldest first. A cancelled turn's output is
    its latest assistant message. A turn that a hook skipped, or whose reply a hook rejected, never
    reads an assistant message, which is an earlier model call's text or the rejected reply: its
    text is the hook's reason from its output, or ``None`` when that reason is empty. A turn whose
    last reply was cut off at the output limit has that reply as its output; when the cut came
    before any text, its text is ``None``, never an earlier model call's text. A completed turn's
    text is its last reply's only: a turn that ended with an empty reply, after a tool call or
    after text of an earlier model call, has ``None``.
    """
    if termination is not None and isinstance(termination.output, list):
        try:
            content = [ContentBlockAdapter.validate_python(block) for block in termination.output]
        except ValidationError:
            content = []
        text = "".join(block.text for block in content if isinstance(block, TextContentBlock))
        if text:
            return text
    if isinstance(termination, CompletedTermination) and termination.stop_reason in (
        "skipped",
        "rejected",
        "output_limit",
    ):
        return None
    completed = isinstance(termination, CompletedTermination)
    for entry in reversed(entries):
        if completed and isinstance(entry, ToolCallHistoryEntry | ToolResultHistoryEntry):
            return None  # The last reply came after this tool step and had no text.
        if isinstance(entry, MessageHistoryEntry) and entry.role == "assistant":
            text = "".join(block.text for block in entry.content if isinstance(block, TextContentBlock))
            if text or completed:
                return text or None
    return None


def turn_tool_calls(entries: Sequence[HistoryEntry]) -> tuple[ToolCall, ...]:
    """A turn's own tool calls, in history order, without the calls the model never finished."""
    # A provider may reuse a call ID, so a cancelled result drops only the call entry it names.
    cancelled = {
        entry.error.details["call_entry_id"]
        for entry in entries
        if isinstance(entry, ToolResultHistoryEntry)
        and entry.error is not None
        and entry.error.code == TOOL_CALL_CANCELLED_CODE
        and isinstance(entry.error.details, dict)
        and isinstance(entry.error.details.get("call_entry_id"), str)
    }
    return tuple(
        ToolCall(name=entry.name, arguments=entry.arguments)
        for entry in entries
        if isinstance(entry, ToolCallHistoryEntry) and entry.id not in cancelled
    )


def parsed_output[ModelT: BaseModel](output_type: type[ModelT], stop_reason: str | None, text: str) -> ModelT | None:
    """A turn's text parsed into ``output_type``, or ``None`` when the turn did not end ``"completed"``.

    A turn that reached its iteration limit, that a hook skipped, whose reply a hook rejected, or
    whose last reply stopped at the output token limit, has no final answer to parse.
    ``stop_reason`` ``None`` is ``"completed"``.

    Raises:
        ValidationError: The text does not validate against ``output_type``.
    """
    if (stop_reason or "completed") != "completed":
        return None
    return output_type.model_validate_json(text)


__all__ = ["ToolCall", "parsed_output", "turn_text", "turn_tool_calls"]
