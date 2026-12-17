"""Build OTel GenAI message and tool-definition values from harness models.

Each translation dispatches over a closed model union with ``assert_never`` so a
new variant fails type checking here instead of silently emitting a raw dump.
Binary payloads (image/audio bytes) are described by modality and mime type and
marked ``stripped_reason`` but never inlined into span attributes.
"""

import json
import re
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Literal, NotRequired, TypedDict, assert_never, cast

from pydantic import JsonValue

from ..core import protocol as core_protocol
from .completion.models import (
    CompletionAssistantMessage,
    CompletionAssistantToolCallPart,
    CompletionAudioContentPart,
    CompletionEmbeddedResourceContentPart,
    CompletionImageContentPart,
    CompletionMessage,
    CompletionMessageContentPart,
    CompletionReasoningPart,
    CompletionResourceLinkContentPart,
    CompletionSystemMessage,
    CompletionTextContentPart,
    CompletionToolDefinition,
    CompletionToolMessage,
    CompletionUserMessage,
)

if TYPE_CHECKING:
    from mistralai.observability.otel.hooks import OperationDataValue
    from mistralai.observability.otel.models import GenAiMessage as OtelGenAiMessage


# Leading `data:` mediatype, terminated by `;` (parameters) or `,` (payload).
# The length is capped so a malformed URL with no separator fails fast instead
# of scanning the whole inline payload. A MIME type/subtype is at most 255 chars
# (RFC 6838: 127 per token).
_DATA_URL_MIME = re.compile(r"^data:(?P<mime>[^;,]{0,255})[;,]")


class TextPart(TypedDict):
    type: Literal["text"]
    content: str


class ReasoningPart(TypedDict):
    type: Literal["reasoning"]
    content: str


class ToolCallPart(TypedDict):
    type: Literal["tool_call"]
    id: str
    name: str
    arguments: JsonValue


class ToolCallResponsePart(TypedDict):
    type: Literal["tool_call_response"]
    id: str
    response: JsonValue


class BlobPart(TypedDict):
    type: Literal["blob"]
    modality: str
    mime_type: NotRequired[str]
    # Forward-looking: today the convention's BlobPart requires the base64 payload
    # in `content`. A proposal is under review to not require it (see
    # https://github.com/open-telemetry/semantic-conventions-genai/pull/144).
    stripped_reason: str


class UriPart(TypedDict):
    type: Literal["uri"]
    modality: str
    uri: str


class ResourceLinkPart(TypedDict):
    type: Literal["resource_link"]
    uri: str
    name: str


class ResourcePart(TypedDict):
    type: Literal["resource"]
    uri: str
    content: NotRequired[str]
    mime_type: NotRequired[str]


type MessagePart = (
    TextPart
    | ReasoningPart
    | ToolCallPart
    | ToolCallResponsePart
    | BlobPart
    | UriPart
    | ResourceLinkPart
    | ResourcePart
)


class _Message(TypedDict):
    role: str
    parts: list[MessagePart]
    finish_reason: NotRequired[str]


class ToolDefinition(TypedDict):
    type: Literal["function"]
    name: str
    description: str
    parameters: dict[str, JsonValue]


def completion_input_messages(
    messages: Sequence[CompletionMessage],
) -> "list[OtelGenAiMessage]":
    """Build input messages from completion request wire messages."""
    return _as_otel([_completion_message(message) for message in messages])


def split_completion_input_messages(
    messages: Sequence[CompletionMessage],
) -> "tuple[list[OperationDataValue] | None, list[OtelGenAiMessage]]":
    instructions: list[TextPart] = [
        _text_part(m.content)
        for m in messages
        if isinstance(m, CompletionSystemMessage) and m.content
    ]
    return (
        cast("list[OperationDataValue]", instructions) if instructions else None,
        completion_input_messages(
            [m for m in messages if not isinstance(m, CompletionSystemMessage)]
        ),
    )


def completion_output_messages(
    response: core_protocol.CompletionResult,
) -> "list[OtelGenAiMessage]":
    """Build a single assistant output message from a completion result."""
    message: _Message = {
        "role": "assistant",
        "parts": _assistant_parts(response.parts, _completion_result_part),
        "finish_reason": response.finish_reason,
    }
    return _as_otel([message])


def agent_output_messages(
    output: Sequence[core_protocol.ContentBlock],
    stop_reason: core_protocol.TurnStopReason | None,
) -> "list[OtelGenAiMessage]":
    message: _Message = {
        "role": "assistant",
        "parts": [_content_block_part(b) for b in output],
        "finish_reason": stop_reason or "stop",
    }
    return _as_otel([message])


def tool_definitions(tools: Sequence[CompletionToolDefinition]) -> "list[OperationDataValue]":
    """Flatten completion tool definitions to the GenAI tool-definition shape."""
    definitions: list[ToolDefinition] = [
        {
            "type": tool.type,
            "name": tool.function.name,
            "description": tool.function.description,
            "parameters": tool.function.parameters,
        }
        for tool in tools
    ]
    # The SDK attribute is loosely typed; the TypedDict is the real contract.
    return cast("list[OperationDataValue]", definitions)


def tool_result(
    result: core_protocol.ToolSuccessResult | core_protocol.ToolFailureResult,
) -> "OperationDataValue":
    """Build the convention's free-form `gen_ai.tool.call.result` object.

    The GenAI convention expects an object with no prescribed envelope. Prefer
    the tool's own structured result when present; otherwise wrap the sanitized
    content blocks in an object. Binary payloads (image/audio bytes, blob
    resources) are described by modality/mime, never inlined (see module
    docstring); `_meta`/`annotations` are dropped. A failure's error is not part
    of it: its code and message go to `error.type` and the span status.
    """
    if result.structured_content is not None:
        return cast("OperationDataValue", result.structured_content)
    parts = [_content_block_part(block) for block in result.content]
    return cast("OperationDataValue", {"content": parts})


def hook_reason(reason: Sequence[core_protocol.ContentBlock]) -> "OperationDataValue":
    """Build the object a Hook span records for the content its Hook gave as a reason."""
    return cast("OperationDataValue", {"content": [_content_block_part(block) for block in reason]})


def _as_otel(messages: list[_Message]) -> "list[OtelGenAiMessage]":
    # The SDK message alias is `Mapping[str, EventAttributeValue]`; a TypedDict
    # is not statically assignable to it, so adapt once at the boundary.
    return cast("list[OtelGenAiMessage]", messages)


def _completion_message(message: CompletionMessage) -> _Message:
    match message:
        case CompletionSystemMessage():
            return {"role": "system", "parts": [_text_part(message.content)]}
        case CompletionUserMessage():
            return {"role": "user", "parts": _user_content_parts(message.content)}
        case CompletionAssistantMessage():
            return {
                "role": "assistant",
                "parts": _assistant_parts(message.content, _completion_assistant_part),
            }
        case CompletionToolMessage():
            return {
                "role": "tool",
                "parts": [
                    _tool_call_response_part(message.tool_call_id, _tool_response(message.content))
                ],
            }
        case _:
            assert_never(message)


def _assistant_parts[PartT](
    parts: Sequence[core_protocol.ReasoningPart | CompletionReasoningPart | PartT],
    message_part: Callable[[PartT], MessagePart],
) -> list[MessagePart]:
    """Map assistant parts in order, pooling the content of consecutive reasoning parts.

    Core keeps reasoning split wherever the provider's continuation metadata changed
    between stream deltas (Mistral flips `closed` every few tokens). That metadata
    never reaches a span, so the split carries no meaning there and is pooled here.
    Reasoning is handled only here; `message_part` never receives it.
    """
    mapped: list[MessagePart] = []
    reasoning: list[core_protocol.ReasoningContent] = []
    for part in parts:
        if isinstance(part, core_protocol.ReasoningPart | CompletionReasoningPart):
            reasoning.extend(part.content)
            continue
        mapped.extend(_reasoning_parts(reasoning))
        reasoning.clear()
        mapped.append(message_part(part))
    mapped.extend(_reasoning_parts(reasoning))
    return mapped


def _user_content_parts(
    content: str | list[CompletionMessageContentPart],
) -> list[MessagePart]:
    if isinstance(content, str):
        return [_text_part(content)]
    return [_completion_content_part(part) for part in content]


def _completion_assistant_part(
    part: CompletionMessageContentPart | CompletionAssistantToolCallPart,
) -> MessagePart:
    match part:
        case CompletionAssistantToolCallPart():
            return _tool_call_part(
                part.id, part.function.name, _loads_json(part.function.arguments)
            )
        case (
            CompletionTextContentPart()
            | CompletionImageContentPart()
            | CompletionAudioContentPart()
            | CompletionResourceLinkContentPart()
            | CompletionEmbeddedResourceContentPart()
        ):
            return _completion_content_part(part)
        case _:
            assert_never(part)


def _completion_content_part(part: CompletionMessageContentPart) -> MessagePart:
    match part:
        case CompletionTextContentPart():
            return _text_part(part.text)
        case CompletionImageContentPart():
            return _media_part("image", part.image_url.url)
        case CompletionAudioContentPart():
            return _media_part("audio", part.audio_url.url)
        case CompletionResourceLinkContentPart():
            return _resource_link_part(part.uri, part.metadata.name)
        case CompletionEmbeddedResourceContentPart():
            return _completion_resource_part(part)
        case _:
            assert_never(part)


def _completion_result_part(
    part: core_protocol.ContentBlock | core_protocol.CompletionResultToolCallPart,
) -> MessagePart:
    match part:
        case core_protocol.CompletionResultToolCallPart():
            return _tool_call_part(part.id, part.name, _loads_json(part.arguments_json))
        case (
            core_protocol.TextContentBlock()
            | core_protocol.ImageContentBlock()
            | core_protocol.AudioContentBlock()
            | core_protocol.ResourceLinkContentBlock()
            | core_protocol.EmbeddedResourceContentBlock()
        ):
            return _content_block_part(part)
        case _:
            assert_never(part)


def _content_block_part(block: core_protocol.ContentBlock) -> MessagePart:
    match block:
        case core_protocol.TextContentBlock():
            return _text_part(block.text)
        case core_protocol.ImageContentBlock():
            return _blob_part("image", block.mime_type)
        case core_protocol.AudioContentBlock():
            return _blob_part("audio", block.mime_type)
        case core_protocol.ResourceLinkContentBlock():
            return _resource_link_part(block.uri, block.name)
        case core_protocol.EmbeddedResourceContentBlock():
            return _resource_contents_part(block.resource)
        case _:
            assert_never(block)


def _completion_resource_part(part: CompletionEmbeddedResourceContentPart) -> ResourcePart:
    resource: ResourcePart = {"type": "resource", "uri": part.uri}
    if part.text is not None:
        resource["content"] = part.text
    if part.mime_type is not None:
        resource["mime_type"] = part.mime_type
    return resource


def _resource_contents_part(resource: core_protocol.ResourceContents) -> ResourcePart:
    part: ResourcePart = {"type": "resource", "uri": resource.uri}
    match resource:
        case core_protocol.TextResourceContents():
            part["content"] = resource.text
        case core_protocol.BlobResourceContents():
            pass
        case _:
            assert_never(resource)
    if resource.mime_type is not None:
        part["mime_type"] = resource.mime_type
    return part


def _text_part(content: str) -> TextPart:
    return {"type": "text", "content": content}


def _reasoning_parts(content: Sequence[core_protocol.ReasoningContent]) -> list[MessagePart]:
    # Raw text reaches Core cut at arbitrary stream-delta boundaries, so contiguous
    # text is joined into one part. Summary and redacted items are kept as they
    # are: no provider in this Runtime emits them (OpenAI Responses streams its
    # summaries as raw text), so there is no observed fragmentation to undo.
    parts: list[MessagePart] = []
    text = ""
    for item in content:
        if isinstance(item, core_protocol.ReasoningTextContent):
            text += item.text
            continue
        if text:
            parts.append(_reasoning_part(text))
            text = ""
        match item:
            case core_protocol.ReasoningSummaryContent():
                parts.append(_reasoning_part(item.text))
            case core_protocol.ReasoningRedactedContent():
                parts.append(_reasoning_part("[redacted]"))
            case _:
                assert_never(item)
    if text:
        parts.append(_reasoning_part(text))
    return parts


def _reasoning_part(content: str) -> ReasoningPart:
    return {"type": "reasoning", "content": content}


def _tool_call_part(call_id: str, name: str, arguments: JsonValue) -> ToolCallPart:
    return {"type": "tool_call", "id": call_id, "name": name, "arguments": arguments}


def _tool_response(content: str | list[CompletionMessageContentPart]) -> JsonValue:
    # Multimodal tool results go through the same part conversion as user
    # content, so image payloads are described rather than copied into spans.
    if isinstance(content, str):
        return content
    return cast(JsonValue, [_completion_content_part(part) for part in content])


def _tool_call_response_part(call_id: str, response: JsonValue) -> ToolCallResponsePart:
    return {"type": "tool_call_response", "id": call_id, "response": response}


def _blob_part(modality: str, mime_type: str | None) -> BlobPart:
    part: BlobPart = {
        "type": "blob",
        "modality": modality,
        # See module docstring + BlobPart definition comment.
        "stripped_reason": "payload_not_captured",
    }
    if mime_type is not None:
        part["mime_type"] = mime_type
    return part


def _media_part(modality: str, url: str) -> BlobPart | UriPart:
    # `data:` URLs carry the payload inline; describe them by modality/mime
    # instead of copying the bytes into a span attribute (see module docstring).
    # Genuine http(s) references are safe to keep as a uri.
    if url.startswith("data:"):
        return _blob_part(modality, _data_url_mime(url))
    return _uri_part(modality, url)


def _data_url_mime(url: str) -> str | None:
    # data:[<mediatype>][;base64],<data> - the mediatype may be absent.
    match = _DATA_URL_MIME.match(url)
    if match is None:
        return None
    return match.group("mime").strip() or None


def _uri_part(modality: str, uri: str) -> UriPart:
    return {"type": "uri", "modality": modality, "uri": uri}


def _resource_link_part(uri: str, name: str) -> ResourceLinkPart:
    return {"type": "resource_link", "uri": uri, "name": name}


def _loads_json(raw: str) -> JsonValue:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw
