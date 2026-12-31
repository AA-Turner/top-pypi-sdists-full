"""Normalize provider-specific streaming chunks into Harness completion values."""

import hashlib
import string
from collections.abc import AsyncIterator, Collection, Sequence
from typing import Annotated, Self

from pydantic import Field, model_validator

from ....core import protocol as core_protocol
from ...content import RUNTIME_META_KEY_PREFIX
from ...model import RuntimeModel
from ..models import (
    CompletionAssistantMessage,
    CompletionAssistantToolCallPart,
    CompletionFinishReason,
    CompletionMessage,
    CompletionStreamItem,
    CompletionToolMessage,
    CompletionUsage,
    ModelAssistantContentDelta,
    ModelCallProgress,
    ModelCompletionFinished,
    ModelReasoningRedactedDelta,
    ModelReasoningTextDelta,
    ModelResponseIdentified,
    ModelToolCallArgumentsDelta,
    ModelToolCallStartedDelta,
    ModelUsageReported,
)


class ProviderToolCallDelta(RuntimeModel):
    index: Annotated[int, Field(ge=0)]
    id: str | None = None
    function_name: str | None = None
    arguments_delta: str | None = None
    # Metadata the provider wants back with the call, kept in the call's `_meta`.
    meta: core_protocol.JsonObject | None = None


class ProviderCompletionChunk(RuntimeModel):
    content_delta: str | None = None
    thinking_delta: str | None = None
    # A whole reasoning block the provider sent only as opaque data.
    redacted_thinking: str | None = None
    # Metadata of the thinking text or redacted block in this chunk.
    thinking_meta: core_protocol.JsonObject | None = None
    tool_call_deltas: list[ProviderToolCallDelta] | None = None
    # Mapped through the format's finish table by the adapter.
    finish_reason: CompletionFinishReason | None = None
    usage: CompletionUsage | None = None
    response_id: str | None = None
    response_model: str | None = None

    @model_validator(mode="after")
    def validate_text_delta_order(self) -> Self:
        if self.content_delta is not None and self.thinking_delta is not None:
            raise ValueError("provider chunk cannot contain both content and thinking deltas")
        if self.redacted_thinking is not None and (
            self.content_delta is not None or self.thinking_delta is not None
        ):
            raise ValueError("provider chunk cannot contain redacted thinking with other text")
        if self.redacted_thinking == "":
            raise ValueError("provider chunk cannot contain empty redacted thinking")
        if (
            self.thinking_meta is not None
            and self.thinking_delta is None
            and self.redacted_thinking is None
        ):
            raise ValueError(
                "provider chunk cannot contain thinking metadata without thinking text"
            )
        return self


def response_identity_chunk(
    response_id: object, response_model: object
) -> ProviderCompletionChunk | None:
    """Name the streamed response from raw provider fields, ignoring absent or empty ones."""

    named_id, named_model = _name(response_id), _name(response_model)
    if named_id is None and named_model is None:
        return None
    return ProviderCompletionChunk(response_id=named_id, response_model=named_model)


def _name(value: object) -> str | None:
    return value if isinstance(value, str) and value else None


_TOOL_CALL_ID_ALPHABET = string.digits + string.ascii_letters
_TOOL_CALL_ID_LENGTH = 9


# The `_meta` key that keeps the ID a provider gave a tool call, one key per wire format, under
# the Runtime's own key prefix, so it cannot clash with another `_meta` key.
ANTHROPIC_CALL_ID_META_KEY = f"{RUNTIME_META_KEY_PREFIX}anthropic-call-id"
MISTRAL_CALL_ID_META_KEY = f"{RUNTIME_META_KEY_PREFIX}mistral-call-id"
OPENAI_CALL_ID_META_KEY = f"{RUNTIME_META_KEY_PREFIX}openai-call-id"
OPENAI_RESPONSES_CALL_ID_META_KEY = f"{RUNTIME_META_KEY_PREFIX}openai-responses-call-id"
GEMINI_CALL_ID_META_KEY = f"{RUNTIME_META_KEY_PREFIX}gemini-call-id"
# The thought signature Gemini gave a call, which Gemini needs back with the call.
GEMINI_THOUGHT_SIGNATURE_META_KEY = f"{RUNTIME_META_KEY_PREFIX}gemini-thought-signature"
# The `_meta` keys a provider keeps on a tool call for itself; another provider leaves them out.
PROVIDER_CALL_META_KEYS = frozenset(
    {
        ANTHROPIC_CALL_ID_META_KEY,
        MISTRAL_CALL_ID_META_KEY,
        OPENAI_CALL_ID_META_KEY,
        OPENAI_RESPONSES_CALL_ID_META_KEY,
        GEMINI_CALL_ID_META_KEY,
        GEMINI_THOUGHT_SIGNATURE_META_KEY,
    }
)


def model_tool_call_id(action_id: str, index: int, taken: Collection[str] = ()) -> str:
    """The ID of the tool call at `index` in the reply to the model call `action_id`.

    A tool call ID must be unique in its Session: Core names a call's approval or client tool
    callback from it. A provider can omit an ID or repeat one (Ollama's adapter numbered its
    calls from 0 in each reply), so every built-in adapter gives each call this ID instead.
    Core gives each model call of a Session its own Action ID, so the pair gives each call its
    own ID, and the same model call always gets the same IDs, on a retry or a replay. `taken`
    holds the IDs the request's history and the reply's earlier calls already have: an ID in it
    is skipped for the next one derived from the same pair, so a call never gets an ID its
    request's history holds, even in a Session rebuilt from a saved history, whose compaction
    count starts again (a call that history no longer holds is not seen). The form, 9 letters
    and digits, is the one Mistral models accept in history.
    """

    attempt = 0
    while True:
        seed = f"{action_id}\0{index}" if attempt == 0 else f"{action_id}\0{index}\0{attempt}"
        candidate = _tool_call_id_from_seed(seed)
        if candidate not in taken:
            return candidate
        attempt += 1


def _tool_call_id_from_seed(seed: str) -> str:
    value = int.from_bytes(hashlib.sha256(seed.encode()).digest(), "big")
    characters = []
    for _ in range(_TOOL_CALL_ID_LENGTH):
        value, digit = divmod(value, len(_TOOL_CALL_ID_ALPHABET))
        characters.append(_TOOL_CALL_ID_ALPHABET[digit])
    return "".join(characters)


def history_tool_call_ids(messages: Sequence[CompletionMessage]) -> set[str]:
    """Every tool call ID `messages` holds, on a call or on a tool result."""

    ids: set[str] = set()
    for message in messages:
        if isinstance(message, CompletionToolMessage):
            ids.add(message.tool_call_id)
        elif isinstance(message, CompletionAssistantMessage):
            ids.update(
                part.id
                for part in message.content
                if isinstance(part, CompletionAssistantToolCallPart)
            )
    return ids


class _ToolCallState:
    def __init__(self, call_id: str) -> None:
        self.call_id = call_id
        self.provider_call_id: str | None = None
        self.meta: core_protocol.JsonObject = {}
        self.name: str | None = None
        self.started = False
        self.pending_arguments: list[str] = []


class ProviderEvent:
    """One provider wire event, as the ordered chunks an adapter read from it.

    An event can carry reasoning and also start the answer. Its chunks put the reasoning
    first, so only the event boundary shows that the answer started with it.
    """

    __slots__ = ("chunks",)

    def __init__(self, *chunks: ProviderCompletionChunk) -> None:
        self.chunks = chunks

    @property
    def starts_answer_with_reasoning(self) -> bool:
        reasons = any(chunk.thinking_delta for chunk in self.chunks)
        answers = any(chunk.content_delta or chunk.tool_call_deltas for chunk in self.chunks)
        return reasons and answers


async def provider_events_to_completion_stream(
    events: AsyncIterator[ProviderEvent],
    *,
    action_id: str,
    history: Sequence[CompletionMessage],
    provider_call_id_key: str | None,
    keep_empty_text: bool = False,
) -> AsyncIterator[CompletionStreamItem]:
    """Preserve provider order and emit one terminal item with complete usage.

    `action_id` is the model call's Action ID: each tool call gets the ID
    `model_tool_call_id(action_id, index, taken)`, where `taken` holds the IDs of `history` (the
    request's messages) and of the reply's earlier calls. The ID the provider gave the call, if
    any, is kept in the call's `_meta` under `provider_call_id_key`, so the adapter sends it back
    to that provider (see `provider_call_ids`). `None` keeps no provider ID. The call's `_meta`
    also keeps the `meta` of its deltas until the call starts.

    An event that carries reasoning and starts the answer is preceded by an
    `"answer_started"` progress item, so its reasoning is not counted against a
    compaction reasoning limit.

    Usage that arrives before the provider said how the reply ends is also yielded at once,
    merged with the usage before it, as `ModelUsageReported`: a call cut off before its
    finished item still consumed it.
    """

    calls: dict[int, _ToolCallState] = {}
    taken = history_tool_call_ids(history)
    finish_reason: CompletionFinishReason | None = None
    usage: CompletionUsage | None = None
    identity: tuple[str | None, str | None] = (None, None)
    has_text = False
    async for chunk in _chunks_after_answer_marks(events):
        if isinstance(chunk, ModelCallProgress):
            yield chunk
            continue
        # Providers repeat the id and model, sometimes in separate events.
        named = (chunk.response_id or identity[0], chunk.response_model or identity[1])
        if named != identity:
            identity = named
            yield ModelResponseIdentified(response_id=named[0], response_model=named[1])
        if chunk.finish_reason is not None:
            finish_reason = chunk.finish_reason
        if chunk.usage is not None:
            usage = _merge_usage(usage, chunk.usage)
            if finish_reason is None:
                # Before the chunk's output, so a cancel while publishing that output
                # still counts the usage the provider already reported.
                yield ModelUsageReported(usage=usage)
        if chunk.content_delta or (keep_empty_text and chunk.content_delta == ""):
            has_text = has_text or bool(chunk.content_delta and chunk.content_delta.strip())
            yield ModelAssistantContentDelta(
                content=[core_protocol.TextContentBlock(text=chunk.content_delta)]
            )
        if chunk.thinking_delta:
            yield ModelReasoningTextDelta.model_validate(
                {
                    "text": chunk.thinking_delta,
                    **({} if chunk.thinking_meta is None else {"_meta": chunk.thinking_meta}),
                }
            )
        if chunk.redacted_thinking:
            yield ModelReasoningRedactedDelta.model_validate(
                {
                    "data": chunk.redacted_thinking,
                    **({} if chunk.thinking_meta is None else {"_meta": chunk.thinking_meta}),
                }
            )
        for delta in chunk.tool_call_deltas or []:
            state = calls.get(delta.index)
            if state is None:
                state = calls[delta.index] = _ToolCallState(
                    model_tool_call_id(action_id, delta.index, taken)
                )
                taken.add(state.call_id)
            if delta.id:
                state.provider_call_id = delta.id
            if delta.meta:
                state.meta.update(delta.meta)
            if delta.function_name:
                state.name = delta.function_name
            if delta.arguments_delta:
                state.pending_arguments.append(delta.arguments_delta)
            if not state.started and state.name:
                state.started = True
                meta = dict(state.meta)
                if provider_call_id_key is not None and state.provider_call_id is not None:
                    meta[provider_call_id_key] = state.provider_call_id
                yield ModelToolCallStartedDelta.model_validate(
                    {
                        "call_id": state.call_id,
                        "name": state.name,
                        **({"_meta": meta} if meta else {}),
                    }
                )
                for fragment in state.pending_arguments:
                    yield ModelToolCallArgumentsDelta(call_id=state.call_id, json=fragment)
                state.pending_arguments.clear()
            elif state.started:
                for fragment in state.pending_arguments:
                    yield ModelToolCallArgumentsDelta(call_id=state.call_id, json=fragment)
                state.pending_arguments.clear()

    incomplete_calls = [index for index, state in calls.items() if not state.started]
    if incomplete_calls:
        raise RuntimeError(f"provider stream omitted tool names for indexes {incomplete_calls}")
    if finish_reason is not None:
        yield ModelCompletionFinished(
            finish_reason=_agreeing_finish_reason(
                finish_reason, has_tool_call=bool(calls), has_text=has_text
            ),
            usage=usage,
        )


def _agreeing_finish_reason(
    finish_reason: CompletionFinishReason, *, has_tool_call: bool, has_text: bool
) -> CompletionFinishReason:
    """The finish Core accepts for the reply, when the provider swapped `stop` and `tool_call`.
    Some OpenAI-compatible servers report `stop` with tool calls, and Core refuses it; the
    parts are what the model did, so they win. A `tool_call` finish with no call and no
    visible text is `other`: the call was lost (a server's tool parser missed it), so the
    reply is retried, not taken as an empty end of turn. Any other finish stays as reported: a
    reply cut at an output limit or stopped by a content filter must not run its tool calls."""

    if finish_reason == "stop" and has_tool_call:
        return "tool_call"
    if finish_reason == "tool_call" and not has_tool_call:
        return "stop" if has_text else "other"
    return finish_reason


async def _chunks_after_answer_marks(
    events: AsyncIterator[ProviderEvent],
) -> AsyncIterator[ProviderCompletionChunk | ModelCallProgress]:
    async for event in events:
        if not isinstance(event, ProviderEvent):
            raise TypeError("a provider stream must yield ProviderEvent values")
        if event.starts_answer_with_reasoning:
            yield ModelCallProgress(event="answer_started")
        for chunk in event.chunks:
            yield chunk


def _merge_usage(
    current: CompletionUsage | None,
    update: CompletionUsage,
) -> CompletionUsage:
    if current is None:
        return update
    return CompletionUsage(
        input_tokens=max(current.input_tokens, update.input_tokens),
        output_tokens=max(current.output_tokens, update.output_tokens),
        cache_read_tokens=max(current.cache_read_tokens, update.cache_read_tokens),
        cache_write_tokens=max(current.cache_write_tokens, update.cache_write_tokens),
        reasoning_tokens=max(current.reasoning_tokens, update.reasoning_tokens),
        total_tokens=(current.total_tokens if update.total_tokens is None else update.total_tokens),
    )


__all__ = [
    "ProviderCompletionChunk",
    "ProviderEvent",
    "ProviderToolCallDelta",
    "ANTHROPIC_CALL_ID_META_KEY",
    "GEMINI_CALL_ID_META_KEY",
    "GEMINI_THOUGHT_SIGNATURE_META_KEY",
    "MISTRAL_CALL_ID_META_KEY",
    "OPENAI_CALL_ID_META_KEY",
    "OPENAI_RESPONSES_CALL_ID_META_KEY",
    "PROVIDER_CALL_META_KEYS",
    "history_tool_call_ids",
    "model_tool_call_id",
    "provider_events_to_completion_stream",
    "response_identity_chunk",
]
