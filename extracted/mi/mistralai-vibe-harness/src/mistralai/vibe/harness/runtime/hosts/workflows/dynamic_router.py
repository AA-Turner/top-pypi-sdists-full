"""Workflow activity wrapper for Runtime-owned dynamic capability routing."""

import json
import time
from collections.abc import Awaitable, Callable
from datetime import timedelta

import mistralai.workflows as workflows
from pydantic import JsonValue

from ....core import protocol as core_protocol
from ...capabilities.models import McpToolCallFailed, McpToolCallResult
from ...capabilities.plugins.dynamic import (
    DynamicCapabilityExecutionRequest,
    DynamicCapabilityExecutor,
    DynamicCapabilityRequest,
    DynamicCapabilityResult,
    validate_dynamic_capability_request,
)
from ...logging import bound_log_ids
from ..mcp_results import ReplacedContentKind, log_replaced_content, unreadable_content_note

DYNAMIC_CAPABILITY_ACTIVITY_NAME = "harness_dynamic_capability"
DYNAMIC_CAPABILITY_ACTIVITY_TIMEOUT = timedelta(minutes=10)
# Under Temporal's 2 MB payload limit, with room for the activity's envelope.
TOOL_CALL_RESULT_MAX_BYTES = 1024 * 1024

type DynamicCapabilityActivityCallable = Callable[..., Awaitable[DynamicCapabilityResult]]


async def execute_dynamic_capability(
    executor: DynamicCapabilityExecutor,
    request: DynamicCapabilityRequest,
) -> DynamicCapabilityResult:
    """Validate a dynamic route before the product executor performs I/O."""

    execution_request = validate_dynamic_capability_request(request)
    if not isinstance(execution_request, DynamicCapabilityExecutionRequest):
        return DynamicCapabilityResult(result=execution_request)
    invocation = execution_request.invocation
    with bound_log_ids(
        turn_id=invocation.turn_id,
        action_id=invocation.action_id,
        tool=invocation.tool.qualified_name,
    ):
        started_at = time.monotonic()
        result = await executor.invoke_dynamic_capability(execution_request)
        duration_ms = round((time.monotonic() - started_at) * 1000)
        return DynamicCapabilityResult(
            result=cap_tool_call_result(without_binary_content(result)), duration_ms=duration_ms
        )


def without_binary_content(result: McpToolCallResult) -> McpToolCallResult:
    """Replace each image and binary resource with a short note the model reads, and log it.

    Each later model call carries the whole conversation in its activity input, so images
    a Session gathers would soon pass Temporal's 2 MB payload limit and fail every retry of
    the Workflow task. Text, resource links and text resources are kept.
    """

    kinds = [_binary_kind(block) for block in result.content]
    if not any(kinds):
        return result
    log_replaced_content("image", kinds.count("image"))
    log_replaced_content("binary_resource", kinds.count("binary_resource"))
    content = [
        block if kind is None else _binary_note(block)
        for block, kind in zip(result.content, kinds, strict=True)
    ]
    return result.model_copy(update={"content": content})


def cap_tool_call_result(
    result: McpToolCallResult, max_bytes: int = TOOL_CALL_RESULT_MAX_BYTES
) -> McpToolCallResult:
    """Cut a result whose JSON exceeds `max_bytes`, and tell the model it was cut.

    Temporal refuses an activity result over 2 MB, which would fail the call with an error the
    model cannot act on. Structured content that only repeats the text (a server that sends
    its JSON as text too) is dropped first, without a note: Core parses the text again, so
    code still gets the JSON value. Only when the result is still over the limit is the text
    kept up to it, and structured content and non-text blocks dropped, since a part of them
    would be invalid. A cut success keeps its metadata, annotations and `mocked` mark.
    """
    size = len(result.model_dump_json().encode())
    if size <= max_bytes:
        return result
    text = "\n".join(
        block.text for block in result.content if isinstance(block, core_protocol.TextContentBlock)
    )
    if "structured_content" in result.model_fields_set and _parses_to(
        text, result.structured_content
    ):
        result = _without_structured_content(result)
        size = len(result.model_dump_json().encode())
        if size <= max_bytes:
            return result
    note = _truncation_note(size, max_bytes)
    if isinstance(result, McpToolCallFailed):
        text = text or result.message
    budget = max_bytes
    while True:
        kept = _utf8_prefix(text, budget)
        capped = _with_text(result, kept + note)
        overflow = len(capped.model_dump_json().encode()) - max_bytes
        if overflow <= 0 or not kept:
            return capped
        # JSON escapes make the serialized text longer than its UTF-8 bytes, and the rest of
        # the result takes room too: cut by what is still over.
        budget = len(kept.encode()) - overflow


def _parses_to(text: str, structured_content: JsonValue) -> bool:
    """Whether Core, parsing `text` as it does without structured content, gets the same value."""

    if not text:
        return False
    try:
        return json.loads(text) == structured_content
    except json.JSONDecodeError:
        return text == structured_content


def _without_structured_content(result: McpToolCallResult) -> McpToolCallResult:
    slim = result.model_copy(update={"structured_content": None})
    slim.model_fields_set.discard("structured_content")
    return slim


def _binary_kind(block: core_protocol.ContentBlock) -> ReplacedContentKind | None:
    if isinstance(block, core_protocol.ImageContentBlock):
        return "image"
    if isinstance(block, core_protocol.EmbeddedResourceContentBlock) and isinstance(
        block.resource, core_protocol.BlobResourceContents
    ):
        return "binary_resource"
    return None


def _binary_note(block: core_protocol.ContentBlock) -> core_protocol.TextContentBlock:
    if isinstance(block, core_protocol.EmbeddedResourceContentBlock):
        what = f"the binary resource {block.resource.uri}"
    else:
        what = "an image"
    return core_protocol.TextContentBlock(
        text=unreadable_content_note(what, "this agent host does not pass to the model yet")
    )


def _with_text(result: McpToolCallResult, text: str) -> McpToolCallResult:
    content: list[core_protocol.ContentBlock] = [core_protocol.TextContentBlock(text=text)]
    if isinstance(result, McpToolCallFailed):
        return McpToolCallFailed(message=_utf8_prefix(result.message, 4_096), content=content)
    return _without_structured_content(result.model_copy(update={"content": content}))


def _truncation_note(size: int, max_bytes: int) -> str:
    return (
        f"\n\n[The tool result was {size} bytes, over the limit of {max_bytes} bytes, so it was "
        "cut here. Ask the tool for less, such as one page or a filtered list.]"
    )


def _utf8_prefix(text: str, max_bytes: int) -> str:
    return text.encode()[: max(max_bytes, 0)].decode(errors="ignore")


def create_dynamic_capability_activity(
    executor: DynamicCapabilityExecutor,
    *,
    register: bool = False,
) -> DynamicCapabilityActivityCallable:
    """Create the stable router activity for explicit worker registration."""

    @workflows.activity(
        name=DYNAMIC_CAPABILITY_ACTIVITY_NAME,
        start_to_close_timeout=DYNAMIC_CAPABILITY_ACTIVITY_TIMEOUT,
        _skip_registering=not register,
    )
    async def harness_dynamic_capability(
        request: DynamicCapabilityRequest,
    ) -> DynamicCapabilityResult:
        return await execute_dynamic_capability(executor, request)

    return harness_dynamic_capability


__all__ = [
    "DYNAMIC_CAPABILITY_ACTIVITY_NAME",
    "DYNAMIC_CAPABILITY_ACTIVITY_TIMEOUT",
    "TOOL_CALL_RESULT_MAX_BYTES",
    "DynamicCapabilityActivityCallable",
    "cap_tool_call_result",
    "create_dynamic_capability_activity",
    "execute_dynamic_capability",
    "without_binary_content",
]
