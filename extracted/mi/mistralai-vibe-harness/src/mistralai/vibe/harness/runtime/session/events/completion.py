"""Produce canonical reasoning and message events for one model completion."""

from collections.abc import Container

from ....app_server.session import (
    HistoryEntryAddedEvent,
    HistoryEntryPatchedEvent,
    JsonPatchAddOperation,
    JsonPatchAppendOperation,
    MessageHistoryEntry,
    ReasoningHistoryEntry,
    SessionEvent,
    TextContentBlock,
    ToolCallArgumentsAppendedEvent,
    ToolCallHistoryEntry,
)
from ....core import protocol as core_protocol
from ....core.protocol import AssistantMessageCommittedObservation, ReasoningPart
from ...completion.models import (
    ModelAssistantContentDelta,
    ModelCompletionDelta,
    ModelReasoningSummaryDelta,
    ModelReasoningTextDelta,
    ModelToolCallArgumentsDelta,
    ModelToolCallStartedDelta,
)
from .state import (
    CompletionEventState,
    CompletionHistoryEntry,
    CompletionMessageEntry,
    CompletionReasoningEntry,
    CompletionToolCallEntry,
    SessionEventBatch,
)

# Further calls of the same reply show only once dispatched, so the reservation stays bounded.
MAX_LIVE_TOOL_CALL_ENTRIES = 8
# A streamed completion can lazily add one reasoning entry, one assistant entry and a few
# tool call entries.
MAX_COMPLETION_HISTORY_ENTRIES = 2 + MAX_LIVE_TOOL_CALL_ENTRIES
# Marks the batch ID of a streaming delta: clients show it live, but the Runtime does not
# retain it, and the completed history entry carries the final text.
TRANSIENT_BATCH_MARKER = ":transient:"


def build_completion_delta_batch(
    completion: CompletionEventState,
    delta: ModelCompletionDelta,
    emitted_at: int,
    sequence: int,
) -> SessionEventBatch | None:
    """Apply one provider delta and build its canonical transient Session event."""

    event: SessionEvent | None
    if isinstance(delta, ModelReasoningTextDelta):
        event = _apply_reasoning_delta(
            completion,
            text=delta.text,
            summary=None,
            emitted_at=emitted_at,
        )
    elif isinstance(delta, ModelReasoningSummaryDelta):
        event = _apply_reasoning_delta(
            completion,
            text=None,
            summary=delta.summary,
            emitted_at=emitted_at,
        )
    elif isinstance(delta, ModelAssistantContentDelta):
        text = "".join(
            block.text
            for block in delta.content
            if isinstance(block, core_protocol.TextContentBlock)
        )
        event = _apply_message_delta(completion, text=text, emitted_at=emitted_at)
    elif isinstance(delta, ModelToolCallStartedDelta):
        event = _open_tool_call_entry(completion, delta, emitted_at=emitted_at)
    elif isinstance(delta, ModelToolCallArgumentsDelta):
        event = _apply_tool_call_arguments_delta(completion, delta)
    else:
        return None
    if event is None:
        return None
    return SessionEventBatch(
        batch_id=f"{completion.action_id}{TRANSIENT_BATCH_MARKER}{sequence}",
        emitted_at=emitted_at,
        events=[event],
    )


def build_authoritative_completion_entries(
    completion: CompletionEventState,
    observation: AssistantMessageCommittedObservation,
    emitted_at: int,
) -> list[ReasoningHistoryEntry | MessageHistoryEntry]:
    """Build terminal entries from the Core-accepted completion candidate."""

    reasoning_summary: list[str] = []
    reasoning_text: list[str] = []
    assistant_content: list[TextContentBlock] = []
    output_order: list[str] = []
    for part in observation.candidate.message.content:
        if isinstance(part, ReasoningPart):
            for reasoning in part.content:
                if isinstance(reasoning, core_protocol.ReasoningTextContent):
                    reasoning_text.append(reasoning.text)
                elif isinstance(reasoning, core_protocol.ReasoningSummaryContent):
                    reasoning_summary.append(reasoning.text)
            if (reasoning_text or reasoning_summary) and "reasoning" not in output_order:
                output_order.append("reasoning")
        elif isinstance(part, core_protocol.TextContentBlock) and part.text:
            assistant_content.append(TextContentBlock(text=part.text))
            if "message" not in output_order:
                output_order.append("message")

    entries: list[ReasoningHistoryEntry | MessageHistoryEntry] = []
    for kind in output_order:
        entry_index = _entry_index(
            completion,
            f"history:{completion.action_id}:reasoning"
            if kind == "reasoning"
            else f"history:{completion.action_id}",
            {entry.index for entry in entries}
            | {
                entry.entry_index
                for entry in completion.entries
                if isinstance(entry, CompletionToolCallEntry)
            },
        )
        if kind == "reasoning":
            opened = next(
                (
                    entry
                    for entry in completion.entries
                    if isinstance(entry, CompletionReasoningEntry)
                ),
                None,
            )
            if opened is not None and opened.entry_index != entry_index:
                raise RuntimeError("Harness reasoning history order changed after live publication")
            entry_id = (
                opened.entry_id
                if opened is not None
                else f"history:{completion.action_id}:reasoning"
            )
            entries.append(
                ReasoningHistoryEntry(
                    id=entry_id,
                    index=entry_index,
                    turn_id=completion.turn_id,
                    generation_status="complete",
                    created_at=_entry_created_at(completion, entry_id, opened),
                    updated_at=emitted_at,
                    summary=reasoning_summary,
                    text="".join(reasoning_text),
                )
            )
            continue
        opened = next(
            (entry for entry in completion.entries if isinstance(entry, CompletionMessageEntry)),
            None,
        )
        if opened is not None and opened.entry_index != entry_index:
            raise RuntimeError("Harness assistant history order changed after live publication")
        entry_id = opened.entry_id if opened is not None else f"history:{completion.action_id}"
        entries.append(
            MessageHistoryEntry(
                id=entry_id,
                index=entry_index,
                turn_id=completion.turn_id,
                generation_status="complete",
                created_at=_entry_created_at(completion, entry_id, opened),
                updated_at=emitted_at,
                role="assistant",
                content=assistant_content,
            )
        )
    if output_order == ["reasoning", "message"] and entries[0].index > entries[1].index:
        # A retry can reason where the failed attempt showed only a message. That message
        # keeps the index it was shown at, so the reasoning could only follow the answer.
        del entries[0]
    return entries


def live_tool_call_entry_id(completion_action_id: str, call_id: str) -> str:
    """The ID of the tool call entry that the model call `completion_action_id` opens live.

    Every built-in provider adapter gives a call the same ID in its stream and in the
    committed reply, so the live entry and the dispatched call share this ID.
    """

    return f"history:{completion_action_id}:tool:{call_id}:call"


def build_discarded_completion_entries(
    completion: CompletionEventState,
    emitted_at: int,
) -> list[ReasoningHistoryEntry | MessageHistoryEntry | ToolCallHistoryEntry]:
    """Stop entries already shown live when Core discards their completion.

    Each entry keeps the text it was shown with. After a retry from the start only the
    failed attempt was shown live, so its entries close as shown and the retry's output,
    never shown, is dropped.
    """

    entries: list[ReasoningHistoryEntry | MessageHistoryEntry | ToolCallHistoryEntry] = []
    for opened in completion.abandoned_entries or completion.entries:
        if isinstance(opened, CompletionToolCallEntry):
            entries.append(_closed_tool_call_entry(completion, opened, emitted_at))
            continue
        if isinstance(opened, CompletionReasoningEntry):
            entries.append(
                ReasoningHistoryEntry(
                    id=opened.entry_id,
                    index=opened.entry_index,
                    turn_id=completion.turn_id,
                    generation_status="complete",
                    created_at=opened.created_at,
                    updated_at=emitted_at,
                    summary=list(opened.summary),
                    text=opened.text,
                )
            )
            continue
        entries.append(
            MessageHistoryEntry(
                id=opened.entry_id,
                index=opened.entry_index,
                turn_id=completion.turn_id,
                generation_status="complete",
                created_at=opened.created_at,
                updated_at=emitted_at,
                role="assistant",
                content=[TextContentBlock(text=opened.text)],
            )
        )
    return entries


def restart_completion_events(
    reserved: CompletionEventState,
    failed: CompletionEventState,
    shown_entry_ids: Container[str],
) -> CompletionEventState:
    """Return the state that a call retried from the start builds on.

    The entries of the first attempt that showed some live stay shown: they become the
    `abandoned_entries` that the terminal events replace or close empty. While that list is
    set, a host does not show the retry live, as both attempts use the same entry ids.
    """

    fresh = reserved.model_copy(deep=True)
    fresh.abandoned_entries = [
        entry.model_copy(deep=True)
        for entry in failed.abandoned_entries
        or [entry for entry in failed.entries if entry.entry_id in shown_entry_ids]
    ]
    return fresh


def build_dropped_tool_call_entries(
    completion: CompletionEventState,
    kept_entry_ids: set[str],
    emitted_at: int,
) -> list[ToolCallHistoryEntry]:
    """Close, empty, the tool call entries this attempt showed live that the commit does not keep.

    Core can record a reply without a call the model started, such as a `run_typescript`
    it does not run; nothing would dispatch that call, so its entry closes here. A failed
    attempt's entries close in `build_abandoned_completion_entries` instead.
    """

    if completion.abandoned_entries:
        return []
    return [
        _closed_tool_call_entry(completion, opened, emitted_at)
        for opened in completion.entries
        if isinstance(opened, CompletionToolCallEntry) and opened.entry_id not in kept_entry_ids
    ]


def build_abandoned_completion_entries(
    completion: CompletionEventState,
    final_entries: list[ReasoningHistoryEntry | MessageHistoryEntry],
    emitted_at: int,
) -> list[ReasoningHistoryEntry | MessageHistoryEntry | ToolCallHistoryEntry]:
    """Close, empty, the entries a failed attempt showed live that the final entries do not reuse.

    A host retries a call from the start without showing the retry live (see
    `restart_completion_events`), so the failed attempt's entries stay open in clients until
    the completion ends. An entry the final entries reuse (the same id) is replaced by it.
    Each other one closes empty at the index it was shown at; the final entries take the
    other reserved indexes, as both attempts use the same two entry ids.
    """

    reused = {entry.id for entry in final_entries}
    entries: list[ReasoningHistoryEntry | MessageHistoryEntry | ToolCallHistoryEntry] = []
    for opened in completion.abandoned_entries:
        if opened.entry_id in reused:
            continue
        if isinstance(opened, CompletionToolCallEntry):
            entries.append(_closed_tool_call_entry(completion, opened, emitted_at))
            continue
        if isinstance(opened, CompletionReasoningEntry):
            entries.append(
                ReasoningHistoryEntry(
                    id=opened.entry_id,
                    index=opened.entry_index,
                    turn_id=completion.turn_id,
                    generation_status="complete",
                    created_at=opened.created_at,
                    updated_at=emitted_at,
                    summary=[],
                    text="",
                )
            )
        else:
            entries.append(
                MessageHistoryEntry(
                    id=opened.entry_id,
                    index=opened.entry_index,
                    turn_id=completion.turn_id,
                    generation_status="complete",
                    created_at=opened.created_at,
                    updated_at=emitted_at,
                    role="assistant",
                    content=[],
                )
            )
    return entries


def _entry_index(completion: CompletionEventState, entry_id: str, taken: set[int]) -> int:
    """Where a failed attempt showed this entry live, else the first free reserved index.

    An entry keeps the index it was first published at, so a retry never moves it.
    """

    if (shown := _shown_entry(completion, entry_id)) is not None:
        return shown.entry_index
    taken = taken | {shown.entry_index for shown in completion.abandoned_entries}
    index = completion.base_index
    while index in taken:
        index += 1
    return index


def _entry_created_at(
    completion: CompletionEventState,
    entry_id: str,
    opened: CompletionReasoningEntry | CompletionMessageEntry | None,
) -> int:
    """When clients first saw this entry: as a failed attempt showed it, else as it opened.

    An entry keeps the date it was first published with, as it keeps its index.
    """

    if (shown := _shown_entry(completion, entry_id)) is not None:
        return shown.created_at
    if opened is not None:
        return opened.created_at
    return completion.created_at


def _shown_entry(completion: CompletionEventState, entry_id: str) -> CompletionHistoryEntry | None:
    """The entry `entry_id` as a failed attempt showed it, if one did."""

    return next(
        (shown for shown in completion.abandoned_entries if shown.entry_id == entry_id), None
    )


def _open_tool_call_entry(
    completion: CompletionEventState,
    delta: ModelToolCallStartedDelta,
    *,
    emitted_at: int,
) -> SessionEvent | None:
    if delta.name in completion.core_tool_names:
        return None
    opened_calls = [
        entry for entry in completion.entries if isinstance(entry, CompletionToolCallEntry)
    ]
    if len(opened_calls) >= MAX_LIVE_TOOL_CALL_ENTRIES:
        return None
    entry_id = live_tool_call_entry_id(completion.action_id, delta.call_id)
    if any(entry.entry_id == entry_id for entry in opened_calls):
        return None
    # A name the call does not offer is one Core rejects; history keeps it as sent.
    public = completion.public_tool_names.get(delta.name)
    opened = CompletionToolCallEntry(
        entry_id=entry_id,
        entry_index=_entry_index(
            completion, entry_id, {entry.entry_index for entry in completion.entries}
        ),
        created_at=emitted_at,
        call_id=delta.call_id,
        name=delta.name if public is None else public.name,
        tool_kind="builtin" if public is None else public.kind,
    )
    completion.entries.append(opened)
    return HistoryEntryAddedEvent(
        entry=ToolCallHistoryEntry(
            id=opened.entry_id,
            index=opened.entry_index,
            turn_id=completion.turn_id,
            generation_status="generating",
            created_at=opened.created_at,
            updated_at=emitted_at,
            tool_call_id=opened.call_id,
            tool_kind=opened.tool_kind,
            name=opened.name,
            arguments=None,
        )
    )


def _apply_tool_call_arguments_delta(
    completion: CompletionEventState,
    delta: ModelToolCallArgumentsDelta,
) -> SessionEvent | None:
    """Show the arguments the model just wrote on its call's live entry, if the call has one.

    A call with no live entry, such as one Core runs itself or one past the cap, shows its
    arguments once dispatched, as before.
    """

    opened = next(
        (
            entry
            for entry in completion.entries
            if isinstance(entry, CompletionToolCallEntry) and entry.call_id == delta.call_id
        ),
        None,
    )
    if opened is None:
        return None
    return ToolCallArgumentsAppendedEvent(
        entry_id=opened.entry_id,
        entry_index=opened.entry_index,
        json_fragment=delta.json_fragment,
    )


def _closed_tool_call_entry(
    completion: CompletionEventState,
    opened: CompletionToolCallEntry,
    emitted_at: int,
) -> ToolCallHistoryEntry:
    return ToolCallHistoryEntry(
        id=opened.entry_id,
        index=opened.entry_index,
        turn_id=completion.turn_id,
        generation_status="complete",
        created_at=opened.created_at,
        updated_at=emitted_at,
        tool_call_id=opened.call_id,
        tool_kind=opened.tool_kind,
        name=opened.name,
        arguments=None,
    )


def _apply_reasoning_delta(
    completion: CompletionEventState,
    *,
    text: str | None,
    summary: str | None,
    emitted_at: int,
) -> SessionEvent | None:
    if not text and not summary:
        return None
    opened = next(
        (entry for entry in completion.entries if isinstance(entry, CompletionReasoningEntry)),
        None,
    )
    if opened is None:
        opened = CompletionReasoningEntry(
            entry_id=f"history:{completion.action_id}:reasoning",
            entry_index=_entry_index(
                completion,
                f"history:{completion.action_id}:reasoning",
                {entry.entry_index for entry in completion.entries},
            ),
            created_at=emitted_at,
            summary=[] if summary is None else [summary],
            text=text or "",
        )
        completion.entries.append(opened)
        return HistoryEntryAddedEvent(
            entry=ReasoningHistoryEntry(
                id=opened.entry_id,
                index=opened.entry_index,
                turn_id=completion.turn_id,
                generation_status="generating",
                created_at=opened.created_at,
                updated_at=emitted_at,
                summary=list(opened.summary),
                text=opened.text,
            )
        )
    if text:
        opened.text += text
        patch = JsonPatchAppendOperation(path="/text", value=text)
    elif opened.summary:
        assert summary is not None
        opened.summary[0] += summary
        patch = JsonPatchAppendOperation(path="/summary/0", value=summary)
    else:
        assert summary is not None
        opened.summary.append(summary)
        patch = JsonPatchAddOperation(path="/summary/-", value=summary)
    return HistoryEntryPatchedEvent(
        entry_id=opened.entry_id,
        entry_index=opened.entry_index,
        patches=[patch],
    )


def _apply_message_delta(
    completion: CompletionEventState,
    *,
    text: str,
    emitted_at: int,
) -> SessionEvent | None:
    if not text:
        return None
    opened = next(
        (entry for entry in completion.entries if isinstance(entry, CompletionMessageEntry)),
        None,
    )
    if opened is None:
        opened = CompletionMessageEntry(
            entry_id=f"history:{completion.action_id}",
            entry_index=_entry_index(
                completion,
                f"history:{completion.action_id}",
                {entry.entry_index for entry in completion.entries},
            ),
            created_at=emitted_at,
            text=text,
        )
        completion.entries.append(opened)
        return HistoryEntryAddedEvent(
            entry=MessageHistoryEntry(
                id=opened.entry_id,
                index=opened.entry_index,
                turn_id=completion.turn_id,
                generation_status="generating",
                created_at=opened.created_at,
                updated_at=emitted_at,
                role="assistant",
                content=[TextContentBlock(text=text)],
            )
        )
    opened.text += text
    return HistoryEntryPatchedEvent(
        entry_id=opened.entry_id,
        entry_index=opened.entry_index,
        patches=[JsonPatchAppendOperation(path="/content/0/text", value=text)],
    )


__all__ = [
    "MAX_COMPLETION_HISTORY_ENTRIES",
    "MAX_LIVE_TOOL_CALL_ENTRIES",
    "TRANSIENT_BATCH_MARKER",
    "build_abandoned_completion_entries",
    "build_authoritative_completion_entries",
    "build_completion_delta_batch",
    "build_discarded_completion_entries",
    "build_dropped_tool_call_entries",
    "live_tool_call_entry_id",
    "restart_completion_events",
]
