"""Materialize provider-neutral completion requests from Core model-input updates."""

import base64
import binascii
import hashlib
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
from ...session_values import CONTEXT_BLOCK_END, CONTEXT_BLOCK_START, escape_context_end_tag
from ..content import embedded_file_label, says_nothing, web_image_link
from ..image_sources import image_source_uri
from ..logging import get_logger
from .connector_references import MountedConnector, show_connector_references
from .history_metrics import ReconcileOutcome, record_reconcile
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
from .state import (
    CompletionHistoryHead,
    CompletionHistoryPrefix,
    CompletionHistoryRef,
    CompletionHistoryRequest,
    CompletionToolCatalogAction,
    ModelInputCache,
)

logger = get_logger(__name__)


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

    tool_update = update.tool_catalog
    if isinstance(tool_update, ModelToolCatalogReplace):
        cache.tools = list(tool_update.tools)
        cache.tool_revision = tool_update.revision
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


def advance_completion_history_digest(base_digest: str | None, messages: Sequence[Message]) -> str:
    """Return the rolling SHA-256 hex digest after appending `messages` to `base_digest`."""
    digest = base_digest or ""
    for message in messages:
        digest = hashlib.sha256(
            f"{digest}\n".encode() + message.model_dump_json(by_alias=True).encode()
        ).hexdigest()
    return digest


def completion_tool_catalog_digest(tools: Sequence[CompletionToolDefinition]) -> str:
    """Return the SHA-256 hex digest of a rendered completion tool catalog."""
    hasher = hashlib.sha256()
    for tool in tools:
        hasher.update(tool.model_dump_json(by_alias=True).encode())
        hasher.update(b"\n")
    return hasher.hexdigest()


def completion_history_head_after(
    plan: CompletionHistoryRequest,
    ref: CompletionHistoryRef,
    *,
    tools: Sequence[CompletionToolDefinition],
) -> CompletionHistoryHead:
    """Build the next `CompletionHistoryHead` after appending `plan` to produce `ref`."""
    if plan.base is None:
        prefix: CompletionHistoryPrefix | None = CompletionHistoryPrefix(
            message_count=len(plan.messages),
            sha256=advance_completion_history_digest(None, plan.messages),
        )
    elif plan.base.prefix is not None:
        prefix = CompletionHistoryPrefix(
            message_count=plan.base.prefix.message_count + len(plan.messages),
            sha256=advance_completion_history_digest(plan.base.prefix.sha256, plan.messages),
        )
    else:
        prefix = None
    if plan.tool_catalog == "store" and tools:
        tool_catalog_sha256: str | None = completion_tool_catalog_digest(tools)
    elif plan.tool_catalog == "read" and plan.base is not None:
        tool_catalog_sha256 = plan.base.tool_catalog_sha256
    else:
        tool_catalog_sha256 = None
    return CompletionHistoryHead(
        ref=ref,
        revision=plan.revision,
        prefix=prefix,
        tool_catalog_sha256=tool_catalog_sha256,
    )


def _prefix_matches(prefix: CompletionHistoryPrefix, messages: Sequence[Message]) -> bool:
    if prefix.message_count > len(messages):
        outcome: ReconcileOutcome = "count_exceeded"
    elif advance_completion_history_digest(None, messages[: prefix.message_count]) == prefix.sha256:
        outcome = "matched"
    else:
        outcome = "digest_mismatch"
    record_reconcile(outcome)
    if outcome == "matched":
        logger.info(
            "Completion history head reconciled",
            outcome=outcome,
            head_message_count=prefix.message_count,
            delta_message_count=len(messages) - prefix.message_count,
        )
        return True
    logger.warning(
        "Completion history head reconcile missed",
        outcome=outcome,
        head_message_count=prefix.message_count,
        cache_message_count=len(messages),
    )
    return False


def plan_completion_history(
    head: CompletionHistoryHead | None,
    update: ModelMessageUpdate,
    cache: ModelInputCache,
    *,
    connectors: Mapping[UUID, MountedConnector],
    sequence_key: str,
    append: bool,
    reconcile_head: bool = False,
    tools: Sequence[CompletionToolDefinition] | None = None,
) -> CompletionHistoryRequest:
    """Build the completion history plan for a materialized model call."""
    if cache.message_revision is None:
        raise RuntimeError("Harness model-message cache has no revision")
    if (
        not reconcile_head
        and isinstance(update, ModelMessageAppend)
        and head is not None
        and update.base_revision == head.revision
    ):
        base: CompletionHistoryHead | None = head
        messages = list(update.messages)
    elif (
        reconcile_head
        and append
        and head is not None
        and head.prefix is not None
        and _prefix_matches(head.prefix, cache.messages)
    ):
        base = head
        messages = list(cache.messages[head.prefix.message_count :])
    else:
        base = None
        messages = list(cache.messages)
    tool_catalog: CompletionToolCatalogAction | None = None
    if tools:
        if (
            base is not None
            and base.tool_catalog_sha256 is not None
            and completion_tool_catalog_digest(tools) == base.tool_catalog_sha256
        ):
            tool_catalog = "read"
        elif append:
            tool_catalog = "store"
    return CompletionHistoryRequest(
        base=base,
        messages=messages,
        revision=cache.message_revision,
        connectors=dict(connectors),
        sequence_key=sequence_key,
        append=append,
        tool_catalog=tool_catalog,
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
        content.append(TextContentBlock(text=CONTEXT_BLOCK_START))
        content.extend(_escape_block(block) for block in _join_adjacent_text(context.content))
        content.append(TextContentBlock(text=CONTEXT_BLOCK_END))
    return content


def _join_adjacent_text(content: Sequence[ContentBlock]) -> list[ContentBlock]:
    """Join adjacent text blocks with a newline, as a message of text alone is joined.

    An end tag split across two text blocks is then escaped too, even when the context
    also holds an image and its text blocks reach the model as separate parts.
    """
    joined: list[ContentBlock] = []
    for block in content:
        previous = joined[-1] if joined else None
        if isinstance(block, TextContentBlock) and isinstance(previous, TextContentBlock):
            joined[-1] = previous.model_copy(update={"text": f"{previous.text}\n{block.text}"})
        else:
            joined.append(block)
    return joined


def _escape_block(block: ContentBlock) -> ContentBlock:
    r"""Write each `</Context` in a context's text, a file's text or URI, or what a link says about
    its resource, as `<\/Context`.

    Text that writes the end tag would close its `<Context>` block early, and the model would
    read what follows as the user's words. Text escaped this way already stays as it is. A web
    image reaches the model as its link, so it is escaped as that link, alt text included.
    """
    if isinstance(block, ImageContentBlock) and (link := web_image_link(block)) is not None:
        return _escape_block(link)
    if isinstance(block, TextContentBlock):
        return block.model_copy(update={"text": escape_context_end_tag(block.text)})
    if isinstance(block, ResourceLinkContentBlock):
        details = {
            field: escape_context_end_tag(value)
            for field in ("name", "title", "description", "mime_type")
            if (value := getattr(block, field)) is not None
        }
        return block.model_copy(update={"uri": escape_context_end_tag(block.uri), **details})
    if isinstance(block, EmbeddedResourceContentBlock):
        resource = block.resource
        update = (
            {"uri": _escape_file_uri(resource.uri), "text": escape_context_end_tag(resource.text)}
            if isinstance(resource, TextResourceContents)
            else {"uri": escape_context_end_tag(resource.uri)}
        )
        return block.model_copy(update={"resource": resource.model_copy(update=update)})
    return block


def _escape_file_uri(uri: str) -> str:
    """Escape the end tag in an embedded text file's URI as written and in the name it shows.

    The model reads the file under its `embedded_file_label`, which may decode the URI, so
    `x%3C%2FContext%3E.txt` would show as `x</Context>.txt`. A link or a blob shows its URI
    as written.
    """
    uri = escape_context_end_tag(uri)
    label = embedded_file_label(uri)
    if escape_context_end_tag(label) == label:
        return uri
    head, separator, name = uri.rpartition("/")
    return head + separator + quote(escape_context_end_tag(unquote(name)), safe="")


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


def _build_completion_image_part(
    block: ImageContentBlock,
) -> CompletionImageContentPart | CompletionResourceLinkContentPart:
    link = web_image_link(block)
    if link is not None:
        # No resolver reads a web image: a model that reads images reads its link (ADR 0045).
        return _build_completion_resource_link_part(link)
    source = image_source_uri(block)
    if source is not None:
        # Its bytes are put in before the provider call (`image_source_resolution`).
        return CompletionImageContentPart(
            image_url=CompletionImageURL(url=f"data:{block.mime_type};base64,"), source=source
        )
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
    "advance_completion_history_digest",
    "completion_history_head_after",
    "completion_tool_catalog_digest",
    "materialize_completion_request",
    "plan_completion_history",
    "render_completion_messages",
]
