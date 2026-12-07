"""Materialize provider-neutral completion requests from Core model-input updates."""

import base64
import binascii
import re
from collections.abc import Mapping, Sequence
from urllib.parse import quote, unquote
from uuid import UUID

from ...core.protocol import (
    AgentLLMCallAction,
    AssistantMessage,
    AssistantPart,
    AudioContentBlock,
    AutomaticCompactionLLMCallAction,
    BlobResourceContents,
    ContentBlock,
    EmbeddedResourceContentBlock,
    ImageContentBlock,
    LLMCallActionVariant,
    ManualCompactionLLMCallAction,
    Message,
    ModelInputUpdate,
    ModelMessageAppend,
    ModelMessageReplace,
    ModelMessageUpdate,
    ModelToolCallPart,
    ModelToolCatalogKeep,
    ModelToolCatalogReplace,
    ReasoningPart,
    ResourceLinkContentBlock,
    SystemMessage,
    TextContentBlock,
    TextResourceContents,
    ToolDefinition,
    ToolMessage,
    UserMessage,
    tool_call_wire_arguments,
)
from ..content import says_nothing
from .connector_references import MountedConnector, show_connector_references
from .models import (
    AgentCompletionRequest,
    AutomaticCompactionCompletionRequest,
    CompletionAssistantMessage,
    CompletionAssistantMessagePart,
    CompletionAssistantToolCallPart,
    CompletionAudioContentPart,
    CompletionAudioURL,
    CompletionEmbeddedResourceContentPart,
    CompletionFunctionCall,
    CompletionFunctionSpec,
    CompletionImageContentPart,
    CompletionImageURL,
    CompletionMessage,
    CompletionMessageContent,
    CompletionMessageContentPart,
    CompletionReasoningPart,
    CompletionRequestVariant,
    CompletionResourceLinkContentPart,
    CompletionResourceLinkMetadata,
    CompletionSystemMessage,
    CompletionTextContentPart,
    CompletionToolDefinition,
    CompletionToolMessage,
    CompletionUserMessage,
    ManualCompactionCompletionRequest,
    UnsupportedCompletionRequestError,
)
from .state import CompletionHistoryHead, CompletionHistoryRequest, ModelInputCache


def materialize_completion_request(
    cache: ModelInputCache,
    update: ModelInputUpdate,
    action: LLMCallActionVariant,
    *,
    connectors: Mapping[UUID, MountedConnector],
) -> CompletionRequestVariant:
    """Apply one revisioned Core update and return the complete provider request.

    ``connectors`` are the Mistral connectors the request's capability revision mounts, which
    connector links in user messages name.
    """
    message_update = update.messages
    message_key = message_update.model_dump_json(exclude_none=False)
    if isinstance(message_update, ModelMessageReplace):
        cache.messages = list(message_update.messages)
        cache.message_revision = message_update.revision
    elif isinstance(message_update, ModelMessageAppend):
        if cache.message_revision != message_update.base_revision:
            raise RuntimeError("Harness model-message cache requires resynchronization")
        cache.messages.extend(message_update.messages)
        cache.message_revision = message_update.revision
    else:
        raise AssertionError(f"unsupported model-message update: {message_update!r}")
    cache.message_update_key = message_key

    tool_update = update.tool_catalog
    if isinstance(tool_update, ModelToolCatalogReplace):
        cache.tools = list(tool_update.tools)
        cache.tool_revision = tool_update.revision
        cache.tool_update_key = tool_update.model_dump_json(exclude_none=False)
    elif isinstance(tool_update, ModelToolCatalogKeep):
        if cache.tool_revision != tool_update.revision:
            raise RuntimeError("Harness model-tool cache requires resynchronization")
    else:
        raise AssertionError(f"unsupported model-tool update: {tool_update!r}")

    request_fields = {
        "action_id": action.action_id,
        "iteration": action.iteration,
        "max_iterations": action.max_iterations,
        "messages": render_completion_messages(cache.messages, connectors),
        "tools": [_build_completion_tool(tool) for tool in cache.tools],
    }
    if isinstance(action, AgentLLMCallAction):
        return AgentCompletionRequest(turn_id=action.turn_id, **request_fields)
    if isinstance(action, AutomaticCompactionLLMCallAction):
        return AutomaticCompactionCompletionRequest(
            turn_id=action.turn_id, compaction_request=action.request, **request_fields
        )
    if isinstance(action, ManualCompactionLLMCallAction):
        return ManualCompactionCompletionRequest(
            turn_id=None, compaction_request=action.request, **request_fields
        )
    raise AssertionError(f"unsupported model-call Action: {action!r}")


def _says_nothing(message: Message) -> bool:
    """Whether a message is an agent reply that ended its turn with no text and no tool call.

    The model is not shown it: it carries nothing the model needs, and providers reject an
    assistant message with no content, or one whose last block is thinking (Anthropic).
    """
    return isinstance(message, AssistantMessage) and says_nothing(message.content)


def render_completion_messages(
    messages: Sequence[Message],
    connectors: Mapping[UUID, MountedConnector],
) -> list[CompletionMessage]:
    """Render Core messages into provider-neutral completion messages.

    An agent reply that ended its turn with no text and no tool call is left out
    (see `_says_nothing`).
    """
    return [
        _build_completion_message(message)
        for message in _show_context(show_connector_references(messages, connectors))
        if not _says_nothing(message)
    ]


def plan_completion_history(
    head: CompletionHistoryHead | None,
    update: ModelMessageUpdate,
    cache: ModelInputCache,
    *,
    connectors: Mapping[UUID, MountedConnector],
    sequence_key: str,
    append: bool,
) -> CompletionHistoryRequest:
    """Build the completion history plan for a materialized model call."""
    if cache.message_revision is None:
        raise RuntimeError("Harness model-message cache has no revision")
    if (
        isinstance(update, ModelMessageAppend)
        and head is not None
        and update.base_revision == head.revision
    ):
        base: CompletionHistoryHead | None = head
        messages = list(update.messages)
    else:
        base = None
        messages = list(cache.messages)
    return CompletionHistoryRequest(
        base=base,
        messages=messages,
        revision=cache.message_revision,
        connectors=dict(connectors),
        sequence_key=sequence_key,
        append=append,
    )


def _show_context(messages: Sequence[Message]) -> list[Message]:
    """Show each context message to the model inside the user message it came with.

    Core keeps a context message as its own message. The model reads it as a
    `<Context>` block at the start of the next user message, or alone when no user
    message follows it.
    """
    shown: list[Message] = []
    pending: list[UserMessage] = []
    for message in messages:
        if isinstance(message, UserMessage) and message.context:
            pending.append(message)
            continue
        if pending and isinstance(message, UserMessage):
            shown.append(UserMessage(content=[*_wrap_context(pending), *message.content]))
        else:
            if pending:
                shown.append(UserMessage(content=_wrap_context(pending)))
            shown.append(message)
        pending = []
    if pending:
        shown.append(UserMessage(content=_wrap_context(pending)))
    return shown


def _wrap_context(contexts: Sequence[UserMessage]) -> list[ContentBlock]:
    content: list[ContentBlock] = []
    for context in contexts:
        content.append(TextContentBlock(text="<Context>\n"))
        content.extend(_escape_context_end_tag(block) for block in context.content)
        content.append(TextContentBlock(text="\n</Context>"))
    return content


# The start of the tag that closes a `<Context>` block, in any case.
_CONTEXT_END_TAG = re.compile(r"</(?=context)", re.IGNORECASE)


def _escape_context_end_tag(block: ContentBlock) -> ContentBlock:
    r"""Write each `</Context` in a context's text, a file's text or URI, or what a link says about
    its resource, as `<\/Context`.

    Text that writes the end tag would close its `<Context>` block early, and the model would
    read what follows as the user's words. Text escaped this way already stays as it is.
    """
    if isinstance(block, TextContentBlock):
        return block.model_copy(update={"text": _CONTEXT_END_TAG.sub(r"<\/", block.text)})
    if isinstance(block, ResourceLinkContentBlock):
        details = {
            field: _CONTEXT_END_TAG.sub(r"<\/", value)
            for field in ("name", "title", "description", "mime_type")
            if (value := getattr(block, field)) is not None
        }
        return block.model_copy(update={"uri": _escaped_uri(block.uri), **details})
    if isinstance(block, EmbeddedResourceContentBlock):
        update: dict[str, str] = {"uri": _escaped_uri(block.resource.uri)}
        if isinstance(block.resource, TextResourceContents):
            update["text"] = _CONTEXT_END_TAG.sub(r"<\/", block.resource.text)
        return block.model_copy(update={"resource": block.resource.model_copy(update=update)})
    return block


def _escaped_uri(uri: str) -> str:
    """Escape the end tag in a URI as written, and in its last segment once decoded.

    The text shown for a file names it by its last segment, percent-decoded, so
    `x%3C%2FContext%3E.txt` would show as `x</Context>.txt`.
    """
    uri = _CONTEXT_END_TAG.sub(r"<\/", uri)
    head, separator, name = uri.rpartition("/")
    decoded = unquote(name)
    if not _CONTEXT_END_TAG.search(decoded):
        return uri
    return head + separator + quote(_CONTEXT_END_TAG.sub(r"<\/", decoded), safe="")


def _build_completion_message(message: Message) -> CompletionMessage:
    if isinstance(message, SystemMessage):
        return CompletionSystemMessage(content=_join_text_content(message.content))
    if isinstance(message, UserMessage):
        return CompletionUserMessage(content=_build_completion_content(message.content))
    if isinstance(message, ToolMessage):
        return CompletionToolMessage(
            content=_build_completion_content(message.content),
            tool_call_id=message.tool_call_id,
        )
    if not isinstance(message, AssistantMessage):
        raise TypeError(f"unsupported Core message: {message!r}")
    return CompletionAssistantMessage(
        content=[_build_completion_assistant_part(part) for part in message.content],
    )


def _build_completion_assistant_part(part: AssistantPart) -> CompletionAssistantMessagePart:
    if isinstance(part, TextContentBlock):
        return CompletionTextContentPart(text=part.text)
    if isinstance(part, ImageContentBlock):
        return _build_completion_image_part(part)
    if isinstance(part, AudioContentBlock):
        return _build_completion_audio_part(part)
    if isinstance(part, ResourceLinkContentBlock):
        return _build_completion_resource_link_part(part)
    if isinstance(part, EmbeddedResourceContentBlock):
        return _build_completion_embedded_resource_part(part)
    if isinstance(part, ReasoningPart):
        return CompletionReasoningPart.model_validate(
            {
                "content": part.content,
                **({} if part.meta is None else {"_meta": part.meta}),
            }
        )
    if isinstance(part, ModelToolCallPart):
        return CompletionAssistantToolCallPart.model_validate(
            {
                "id": part.id,
                "function": CompletionFunctionCall(
                    name=part.name,
                    arguments=tool_call_wire_arguments(part.arguments),
                ),
                **({} if part.meta is None else {"_meta": part.meta}),
            }
        )
    raise UnsupportedCompletionRequestError(
        f"completion assistant message contains unsupported content: {part!r}"
    )


def _build_completion_tool(tool: ToolDefinition) -> CompletionToolDefinition:
    if not isinstance(tool.parameters, dict):
        raise UnsupportedCompletionRequestError(
            f"completion tool {tool.name!r} requires an object schema"
        )
    return CompletionToolDefinition(
        function=CompletionFunctionSpec(
            name=tool.name,
            description=tool.description,
            parameters=tool.parameters,
        )
    )


def _join_text_content(content: Sequence[object]) -> str:
    unsupported = [block for block in content if not isinstance(block, TextContentBlock)]
    if unsupported:
        raise UnsupportedCompletionRequestError(
            f"completion message contains unsupported content: {unsupported!r}"
        )
    return "\n".join(block.text for block in content if isinstance(block, TextContentBlock))


def _build_completion_content(content: Sequence[object]) -> CompletionMessageContent:
    if all(isinstance(block, TextContentBlock) for block in content):
        return _join_text_content(content)

    parts: list[CompletionMessageContentPart] = []
    for block in content:
        if isinstance(block, TextContentBlock):
            parts.append(CompletionTextContentPart(text=block.text))
        elif isinstance(block, ImageContentBlock):
            parts.append(_build_completion_image_part(block))
        elif isinstance(block, AudioContentBlock):
            parts.append(_build_completion_audio_part(block))
        elif isinstance(block, ResourceLinkContentBlock):
            parts.append(_build_completion_resource_link_part(block))
        elif isinstance(block, EmbeddedResourceContentBlock):
            parts.append(_build_completion_embedded_resource_part(block))
        else:
            raise UnsupportedCompletionRequestError(
                f"completion message contains unsupported content: {block!r}"
            )
    return parts


def _build_completion_image_part(block: ImageContentBlock) -> CompletionImageContentPart:
    try:
        base64.b64decode(block.data, validate=True)
    except (ValueError, binascii.Error) as error:
        raise UnsupportedCompletionRequestError("Image content must be valid base64") from error
    return CompletionImageContentPart(
        image_url=CompletionImageURL(
            url=f"data:{block.mime_type};base64,{block.data}",
        )
    )


def _build_completion_audio_part(block: AudioContentBlock) -> CompletionAudioContentPart:
    return CompletionAudioContentPart(
        audio_url=CompletionAudioURL(
            url=f"data:{block.mime_type};base64,{block.data}",
        )
    )


def _build_completion_resource_link_part(
    block: ResourceLinkContentBlock,
) -> CompletionResourceLinkContentPart:
    return CompletionResourceLinkContentPart(
        uri=block.uri,
        metadata=CompletionResourceLinkMetadata(
            name=block.name,
            title=block.title,
            description=block.description,
            mime_type=block.mime_type,
            size=block.size,
        ),
    )


def _build_completion_embedded_resource_part(
    block: EmbeddedResourceContentBlock,
) -> CompletionEmbeddedResourceContentPart:
    resource = block.resource
    if isinstance(resource, TextResourceContents):
        return CompletionEmbeddedResourceContentPart(
            uri=resource.uri,
            mime_type=resource.mime_type,
            text=resource.text,
        )
    if isinstance(resource, BlobResourceContents):
        return CompletionEmbeddedResourceContentPart(
            uri=resource.uri,
            mime_type=resource.mime_type,
            blob=resource.blob,
        )
    raise AssertionError(f"unsupported embedded resource: {resource!r}")


__all__ = [
    "materialize_completion_request",
    "plan_completion_history",
    "render_completion_messages",
]
