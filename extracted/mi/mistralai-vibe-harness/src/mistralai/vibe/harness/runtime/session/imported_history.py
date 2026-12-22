"""Imported history: the entries a caller gives a new Session to start from.

Both Hosts seed a new Session the same way: the model sees the imported conversation, and
the public history starts with one complete entry per imported entry, ``history:import:0``
to ``history:import:<n-1>``. The in-process Host keeps those entries in its own record; the
Workflow Host has the Runtime publish them in the commit that creates the Session
(``SessionTransaction.open``).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

from pydantic import TypeAdapter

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


class HistoryImportError(ValueError):
    """An imported entry holds content a Session cannot replay to its model."""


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

    Entry ``i`` becomes the complete public entry ``history:import:<i>`` at index ``i``,
    stamped ``created_at``. Raises ``HistoryImportError`` for content a Session cannot
    replay to its model.
    """

    core_messages: list[core_protocol.Message] = []
    public_entries: list[HistoryEntry] = []
    for index, imported in enumerate(imports):
        entry_id = f"history:import:{index}"
        if isinstance(imported, HistoryImportMessage):
            if imported.role == "system" and any(
                not isinstance(block, TextContentBlock) for block in imported.content
            ):
                raise HistoryImportError("Imported system messages support text content only")
            # Completion providers refuse embedded resources in assistant history, and the
            # imported message is replayed on every model call.
            if imported.role == "assistant" and any(
                isinstance(block, EmbeddedResourceContentBlock) for block in imported.content
            ):
                raise HistoryImportError(
                    "Imported assistant messages do not support embedded resources"
                )

            core_content = _to_core_content(imported.content)
            if imported.role == "system":
                core_messages.append(
                    core_protocol.SystemMessage(
                        content=cast(list[core_protocol.TextContentBlock], core_content)
                    )
                )
            elif imported.role == "user":
                core_messages.append(core_protocol.UserMessage(content=core_content))
            else:
                assistant_content = TypeAdapter(list[core_protocol.AssistantPart]).validate_python(
                    web_images_as_links(core_content)
                )
                core_messages.append(core_protocol.AssistantMessage(content=assistant_content))
            public_entries.append(
                MessageHistoryEntry(
                    id=entry_id,
                    index=index,
                    generation_status="complete",
                    created_at=created_at,
                    updated_at=created_at,
                    role=imported.role,
                    content=imported.content,
                )
            )
            continue
        if isinstance(imported, HistoryImportReasoning):
            core_messages.append(
                core_protocol.AssistantMessage(
                    content=[
                        core_protocol.ReasoningPart(
                            content=[core_protocol.ReasoningTextContent(text=imported.text)]
                        )
                    ]
                )
            )
            public_entries.append(
                ReasoningHistoryEntry(
                    id=entry_id,
                    index=index,
                    generation_status="complete",
                    created_at=created_at,
                    updated_at=created_at,
                    text=imported.text,
                )
            )
            continue
        if isinstance(imported, HistoryImportToolCall):
            raw_arguments = to_model_json_text(imported.arguments)
            core_messages.append(
                core_protocol.AssistantMessage(
                    content=[
                        core_protocol.ModelToolCallPart(
                            id=imported.tool_call_id,
                            name=imported.name,
                            arguments=core_protocol.JsonToolArguments(
                                raw=raw_arguments,
                                value=imported.arguments,
                            ),
                        )
                    ]
                )
            )
            public_entries.append(
                ToolCallHistoryEntry(
                    id=entry_id,
                    index=index,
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
            core_messages.append(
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
                    index=index,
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
                    index=index,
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
    return ImportedHistory(messages=core_messages, entries=public_entries)


def _json_content(value: object) -> list[core_protocol.ContentBlock]:
    if value is None:
        return []
    text = value if isinstance(value, str) else to_model_json_text(value)
    return [core_protocol.TextContentBlock(text=text)]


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
    "HistoryImportError",
    "ImportedHistory",
    "build_imported_history",
]
