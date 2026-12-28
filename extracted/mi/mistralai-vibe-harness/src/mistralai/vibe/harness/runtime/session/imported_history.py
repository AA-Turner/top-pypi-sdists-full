"""Imported history: the entries a caller gives a new Session to start from.

Both Hosts seed a new Session the same way: the model sees the imported conversation, and
the public history starts with a complete entry ``history:import:<i>`` for each imported
entry ``i``, plus ``history:import:<i>:interrupted`` for each call ``i`` with no result,
after that call's run of consecutive calls, indexed in that order. The in-process Host keeps
those entries in its own record; the Workflow Host has the Runtime publish them in the
commit that creates the Session (``SessionTransaction.open``).

``build_imported_history`` first runs ``validate_imported_history``, which checks how the
history's tool calls and results pair up; a caller can run it alone to refuse a bad history
before it stores it. Every refusal names its entry as ``history[<i>]``. A call with no result
is not refused: the Session adds an interrupted result for it, which the model and the
public history both get. The Workflow Host also refuses a history that is too long
(``validate_imported_history_length``).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

from pydantic import TypeAdapter

from ...app_server.session.models.common import ProtocolError
from ...app_server.session.models.content import (
    ContentBlock,
    EmbeddedResourceContentBlock,
    TextContentBlock,
)
from ...app_server.session.models.history import (
    CheckpointHistoryEntry,
    HistoryEntry,
    HistoryImportEntry,
    HistoryImportMessage,
    HistoryImportReasoning,
    HistoryImportSnapshot,
    HistoryImportToolCall,
    HistoryImportToolResult,
    MessageHistoryEntry,
    ReasoningHistoryEntry,
    ToolCallHistoryEntry,
    ToolResultHistoryEntry,
)
from ...core import protocol as core_protocol
from ..content import (
    content_refusal_text,
    to_core_content,
    to_model_json_text,
    web_images_as_links,
)
from .actions.interrupted import interrupted_tool_call_error

# A refusal quotes at most this many characters of a call ID: the ID is caller input of any
# length.
_SHOWN_ID_LENGTH = 128
# The most entries a Workflow-hosted Session's history may hold: it opens the history in one step
# that must yield within 2 s, and 16,000 entries took longer.
MAX_IMPORTED_HISTORY_ENTRIES = 5_000
_ASSISTANT_PARTS = TypeAdapter(list[core_protocol.AssistantPart])


class HistoryImportError(ValueError):
    """An imported entry holds content a Session cannot replay to its model."""


def validate_imported_history(entries: Sequence[HistoryImportEntry]) -> None:
    """Refuse a history whose tool calls and tool results do not pair up.

    Every ``tool_call`` and ``tool_result`` has a ``tool_call_id`` that is not blank. Every
    ``tool_result`` answers one earlier call that has no result yet, with no user or system
    message between them, and no call reuses the ID of a call that is still open. A call may
    reuse the ID of an earlier call once that call has its result, or once a user or system
    message has closed it. A call with no result is accepted: ``build_imported_history``
    closes it as interrupted. Raises ``HistoryImportError`` naming the first bad entry as
    ``history[<i>]``.
    """

    _answered_call_indexes(entries)


def validate_imported_history_length(entries: Sequence[HistoryImportEntry]) -> None:
    """Refuse a history of more than ``MAX_IMPORTED_HISTORY_ENTRIES`` entries.

    Only a Workflow-hosted Session applies this limit; an in-process Session takes a history of
    any length. Experimental: a minor release may change the limit.
    """

    if len(entries) > MAX_IMPORTED_HISTORY_ENTRIES:
        raise HistoryImportError(
            f"history has {len(entries)} entries, more than {MAX_IMPORTED_HISTORY_ENTRIES}: "
            "summarize the earliest turns into one message and send the rest"
        )


def _answered_call_indexes(entries: Sequence[HistoryImportEntry]) -> set[int]:
    """Return the indexes of the calls that have a result, after the checks of
    ``validate_imported_history``."""

    answered: set[int] = set()
    open_calls: dict[str, int] = {}
    answered_calls: dict[str, int] = {}
    # Calls a user or system message closed: call ID to the indexes of the call and message.
    closed_calls: dict[str, tuple[int, int]] = {}
    for index, entry in enumerate(entries):
        if (
            isinstance(entry, HistoryImportToolCall | HistoryImportToolResult)
            and not entry.tool_call_id.strip()
        ):
            raise HistoryImportError(f"history[{index}]: {entry.type} has a blank tool_call_id")
        if isinstance(entry, HistoryImportMessage) and entry.role != "assistant":
            closed_calls.update(
                {call_id: (call_index, index) for call_id, call_index in open_calls.items()}
            )
            open_calls.clear()
            continue
        if isinstance(entry, HistoryImportToolCall):
            call_id = entry.tool_call_id
            earlier = open_calls.get(call_id)
            if earlier is not None:
                raise HistoryImportError(
                    f"history[{index}]: tool_call {_shown_id(call_id)} reuses the ID of "
                    f"history[{earlier}], which has no tool_result yet"
                )
            open_calls[call_id] = index
            closed_calls.pop(call_id, None)
            continue
        if not isinstance(entry, HistoryImportToolResult):
            continue
        call_id = entry.tool_call_id
        call_index = open_calls.pop(call_id, None)
        if call_index is not None:
            answered_calls[call_id] = call_index
            answered.add(call_index)
            continue
        if call_id in closed_calls:
            call_index, message_index = closed_calls[call_id]
            message = cast(HistoryImportMessage, entries[message_index])
            raise HistoryImportError(
                f"history[{index}]: tool_result {_shown_id(call_id)} comes after the "
                f"{message.role} message history[{message_index}], which follows its tool_call "
                f"history[{call_index}]"
            )
        if call_id in answered_calls:
            raise HistoryImportError(
                f"history[{index}]: tool_result {_shown_id(call_id)} answers history"
                f"[{answered_calls[call_id]}], which already has a tool_result"
            )
        raise HistoryImportError(
            f"history[{index}]: tool_result {_shown_id(call_id)} has no earlier tool_call"
        )
    return answered


def _shown_id(call_id: str) -> str:
    """The call ID as a refusal quotes it: its first ``_SHOWN_ID_LENGTH`` characters."""

    if len(call_id) <= _SHOWN_ID_LENGTH:
        return repr(call_id)
    return f"{call_id[:_SHOWN_ID_LENGTH]!r}..."


@dataclass(frozen=True, slots=True)
class ImportedHistory:
    """The model's messages and the public history entries of one imported history."""

    messages: list[core_protocol.Message]
    entries: list[HistoryEntry]


def build_imported_history(
    imports: Sequence[HistoryImportEntry],
    *,
    created_at: int,
) -> ImportedHistory:
    """Translate imported entries into the model's messages and the public history entries.

    Entry ``i`` becomes the complete public entry ``history:import:<i>``, stamped
    ``created_at``. Consecutive ``tool_call`` entries reach the model as one assistant message,
    as a live Turn records them. Right after them, each call with no result gets an
    interrupted ``tool_result``, ``history:import:<i>:interrupted`` for call ``i``, that says
    the tool may have run: the model reads it, and the public history keeps it, so every
    reader of the Session sees the call closed. Entries are indexed in that order. The model
    reads every result right after the assistant message of its call, before any later
    assistant message or call, as providers require; the public history keeps the entries'
    order. Raises
    ``HistoryImportError`` for content a Session cannot replay to its model, after
    ``validate_imported_history`` checks the tool calls; its message names the entry as
    ``history[<i>]``.
    """

    answered = _answered_call_indexes(imports)
    # The model's messages, in groups: a run of calls is one assistant message followed by its
    # results, wherever they come in the imported history.
    groups: list[list[core_protocol.Message]] = []
    public_entries: list[HistoryEntry] = []
    # The group of the current run of tool_call entries, and its assistant message.
    call_run: list[core_protocol.Message] | None = None
    call_message: core_protocol.AssistantMessage | None = None
    # The group of each call that has no result yet, by call ID.
    open_call_groups: dict[str, list[core_protocol.Message]] = {}
    for position, (entry_id, index, imported) in enumerate(
        _with_interrupted_results(imports, answered)
    ):
        if not isinstance(imported, HistoryImportToolCall):
            call_run = None
            call_message = None
        if isinstance(imported, HistoryImportMessage):
            try:
                core_content = _message_content(imported)
            except HistoryImportError as error:
                raise HistoryImportError(f"history[{index}]: {error}") from error
            if imported.role == "system":
                groups.append(
                    [
                        core_protocol.SystemMessage(
                            content=cast(list[core_protocol.TextContentBlock], core_content)
                        )
                    ]
                )
            elif imported.role == "user":
                groups.append([core_protocol.UserMessage(content=core_content)])
            else:
                assistant_content = _ASSISTANT_PARTS.validate_python(
                    web_images_as_links(core_content)
                )
                groups.append([core_protocol.AssistantMessage(content=assistant_content)])
            public_entries.append(
                MessageHistoryEntry(
                    id=entry_id,
                    index=position,
                    generation_status="complete",
                    created_at=created_at,
                    updated_at=created_at,
                    role=imported.role,
                    content=imported.content,
                )
            )
            continue
        if isinstance(imported, HistoryImportReasoning):
            groups.append(
                [
                    core_protocol.AssistantMessage(
                        content=[
                            core_protocol.ReasoningPart(
                                content=[core_protocol.ReasoningTextContent(text=imported.text)]
                            )
                        ]
                    )
                ]
            )
            public_entries.append(
                ReasoningHistoryEntry(
                    id=entry_id,
                    index=position,
                    generation_status="complete",
                    created_at=created_at,
                    updated_at=created_at,
                    text=imported.text,
                )
            )
            continue
        if isinstance(imported, HistoryImportToolCall):
            model_arguments = {} if imported.arguments is None else imported.arguments
            call = core_protocol.ModelToolCallPart(
                id=imported.tool_call_id,
                name=imported.name,
                # A call imported with no arguments reaches the model as one with an empty
                # object: Core needs a value.
                arguments=core_protocol.JsonToolArguments(
                    raw=to_model_json_text(model_arguments),
                    value=model_arguments,
                ),
            )
            if call_run is None or call_message is None:
                call_message = core_protocol.AssistantMessage(content=[call])
                call_run = [call_message]
                groups.append(call_run)
            else:
                call_message.content.append(call)
            open_call_groups[imported.tool_call_id] = call_run
            public_entries.append(
                ToolCallHistoryEntry(
                    id=entry_id,
                    index=position,
                    generation_status="complete",
                    created_at=created_at,
                    updated_at=created_at,
                    tool_call_id=imported.tool_call_id,
                    tool_kind=imported.tool_kind,
                    name=imported.name,
                    arguments=imported.arguments,
                )
            )
            continue
        if isinstance(imported, HistoryImportToolResult):
            tool_content = _json_content(imported.result)
            if imported.error is not None:
                tool_content = [core_protocol.TextContentBlock(text=imported.error.message)]
            open_call_groups.pop(imported.tool_call_id).append(
                core_protocol.ToolMessage.model_validate(
                    {
                        "tool_call_id": imported.tool_call_id,
                        "name": imported.name or "tool",
                        "outcome": "failure" if imported.error is not None else "success",
                        "content": tool_content,
                        **({"_meta": imported.annotations} if imported.annotations else {}),
                    }
                )
            )
            public_entries.append(
                ToolResultHistoryEntry(
                    id=entry_id,
                    index=position,
                    generation_status="complete",
                    created_at=created_at,
                    updated_at=created_at,
                    annotations=imported.annotations,
                    tool_call_id=imported.tool_call_id,
                    name=imported.name,
                    result=imported.result,
                    error=imported.error,
                )
            )
            continue
        if isinstance(imported, HistoryImportSnapshot):
            public_entries.append(
                CheckpointHistoryEntry(
                    id=entry_id,
                    index=position,
                    generation_status="complete",
                    created_at=created_at,
                    updated_at=created_at,
                    checkpoint_kind="custom",
                    message=f"{imported.task_name}:{imported.snapshot_type}",
                    details=imported.value,
                )
            )
            continue
        raise TypeError(f"Unsupported imported history entry: {type(imported).__name__}")
    return ImportedHistory(
        messages=[message for group in groups for message in group], entries=public_entries
    )


def _with_interrupted_results(
    imports: Sequence[HistoryImportEntry], answered: set[int]
) -> list[tuple[str, int, HistoryImportEntry]]:
    """Return each entry with its public ID and imported index, and after each run of calls,
    an interrupted result for each of its calls with no result."""

    entries: list[tuple[str, int, HistoryImportEntry]] = []
    interrupted: list[tuple[str, int, HistoryImportEntry]] = []
    for index, imported in enumerate(imports):
        if not isinstance(imported, HistoryImportToolCall):
            entries.extend(interrupted)
            interrupted.clear()
        entries.append((f"history:import:{index}", index, imported))
        if isinstance(imported, HistoryImportToolCall) and index not in answered:
            interrupted.append(
                (f"history:import:{index}:interrupted", index, _interrupted_result(imported))
            )
    entries.extend(interrupted)
    return entries


def _interrupted_result(call: HistoryImportToolCall) -> HistoryImportToolResult:
    """The result of an imported call that has none: its outcome is unknown, as for a live
    call whose execution was lost."""

    error = interrupted_tool_call_error(call.name, cause="imported_without_result")
    return HistoryImportToolResult(
        tool_call_id=call.tool_call_id,
        name=call.name,
        error=ProtocolError(
            code=error.code,
            message=error.message,
            retryable=error.retryable,
            details=error.details,
        ),
    )


def _json_content(value: object) -> list[core_protocol.ContentBlock]:
    if value is None:
        return []
    text = value if isinstance(value, str) else to_model_json_text(value)
    return [core_protocol.TextContentBlock(text=text)]


def _message_content(imported: HistoryImportMessage) -> list[core_protocol.ContentBlock]:
    if imported.role == "system" and any(
        not isinstance(block, TextContentBlock) for block in imported.content
    ):
        raise HistoryImportError("Imported system messages support text content only")
    # Completion providers refuse embedded resources in assistant history, and the imported
    # message is replayed on every model call.
    if imported.role == "assistant" and any(
        isinstance(block, EmbeddedResourceContentBlock) for block in imported.content
    ):
        raise HistoryImportError("Imported assistant messages do not support embedded resources")
    return _to_core_content(imported.content)


def _to_core_content(blocks: list[ContentBlock]) -> list[core_protocol.ContentBlock]:
    if not blocks:
        raise HistoryImportError("Imported messages must contain at least one content block")
    try:
        return to_core_content(blocks)
    except ValueError as error:
        raise HistoryImportError(
            f"Imported content rejected: {content_refusal_text(error)}"
        ) from error


__all__ = [
    "MAX_IMPORTED_HISTORY_ENTRIES",
    "HistoryImportError",
    "ImportedHistory",
    "build_imported_history",
    "validate_imported_history",
    "validate_imported_history_length",
]
