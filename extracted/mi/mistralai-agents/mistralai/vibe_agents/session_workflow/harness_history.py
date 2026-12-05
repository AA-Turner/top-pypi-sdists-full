"""Turn a restarted Session's saved conversation into the Harness model history it resumes from."""

import hashlib
import re
from collections.abc import Iterable

import pydantic

from mistralai.vibe.harness.app_server.session import models as harness_session_models
from mistralai.vibe.harness.core import protocol as harness_protocol
from mistralai.vibe.harness.runtime import content as harness_content
from mistralai.vibe_agents.session_workflow import harness_tool_history, history_replay, task_protocol

_PROVIDER_TOOL_NAME_CHARACTERS = re.compile(r"[^A-Za-z0-9_-]")
# Mistral accepts only 9-character alphanumeric tool call ids. A programmatic call's saved id
# (`typescript:...`) is not one, so such ids are replaced by a stable digest.
_PROVIDER_TOOL_CALL_ID = re.compile(r"[A-Za-z0-9]{9}")
_TOOL_CALL_ID_LENGTH = 9
_SESSION_CONTENT_ADAPTER: pydantic.TypeAdapter[list[harness_session_models.ContentBlock]] = pydantic.TypeAdapter(
    list[harness_session_models.ContentBlock]
)


def harness_history(entries: Iterable[task_protocol.HistoryEntry]) -> list[harness_protocol.Message]:
    """The model messages of a saved conversation, in the order the model received them.

    Messages, tool calls, tool results and mid-round user messages keep the order
    ``model_conversation`` gives them. An assistant turn becomes one message carrying its
    reasoning, then its text, then its tool calls, as the Harness records a completion.
    """

    messages: list[harness_protocol.Message] = []
    assistant_parts: list[harness_protocol.AssistantPart] = []

    def flush_assistant() -> None:
        if assistant_parts:
            messages.append(harness_protocol.AssistantMessage(content=list(assistant_parts)))
            assistant_parts.clear()

    for entry in history_replay.model_conversation(entries):
        if isinstance(entry, task_protocol.TaskCallHistoryEntry):
            # model_conversation keeps only model tool calls; callback calls never reach here.
            if isinstance(entry.payload, task_protocol.TaskCallHistoryEntryPayload):
                assistant_parts.append(_tool_call(entry.payload))
            continue
        if isinstance(entry, task_protocol.TaskResultHistoryEntry):
            flush_assistant()
            messages.append(_tool_result(entry.payload))
            continue
        payload = entry.payload
        if payload.role == "assistant":
            if any(isinstance(part, harness_protocol.ModelToolCallPart) for part in assistant_parts):
                flush_assistant()
            assistant_parts.extend(_assistant_parts(payload))
            continue
        flush_assistant()
        content = _content(payload.content)
        if not content:
            continue
        if payload.role == "user":
            messages.append(harness_protocol.UserMessage(content=content))
        else:
            messages.append(harness_protocol.SystemMessage(content=[_as_text(block) for block in content]))
    flush_assistant()
    return messages


def _assistant_parts(payload: task_protocol.MessageHistoryEntryPayload) -> list[harness_protocol.AssistantPart]:
    text = "".join(_as_text(block).text for block in _content(payload.content))
    if not text:
        return []
    if payload.channel == "thinking":
        return [harness_protocol.ReasoningPart(content=[harness_protocol.ReasoningTextContent(text=text)])]
    return [harness_protocol.TextContentBlock(text=text)]


def _tool_call(payload: task_protocol.TaskCallHistoryEntryPayload) -> harness_protocol.ModelToolCallPart:
    name = _model_tool_name(payload.name)
    # A history that does not mark a call that never ran as cancelled keeps it without arguments, which Core refuses.
    saved_input = {} if payload.input is None else payload.input
    arguments = harness_tool_history.model_tool_input(payload.name, saved_input)
    return harness_protocol.ModelToolCallPart(
        id=_provider_tool_call_id(payload.id),
        name=name,
        arguments=harness_protocol.JsonToolArguments(
            raw=harness_content.to_model_json_text(arguments),
            value=arguments,
        ),
    )


def _tool_result(payload: task_protocol.TaskResultHistoryEntryPayload) -> harness_protocol.ToolMessage:
    output = payload.state.output if payload.state is not None else None
    tool_call_id = _provider_tool_call_id(payload.id)
    name = _model_tool_name(payload.name)
    if isinstance(output, task_protocol.TaskOutputPayload) and output.status == "completed":
        return harness_protocol.ToolMessage(
            tool_call_id=tool_call_id,
            name=name,
            outcome="success",
            content=_tool_output_content(output.value),
        )
    return harness_protocol.ToolMessage(
        tool_call_id=tool_call_id,
        name=name,
        outcome="failure",
        content=[harness_protocol.TextContentBlock(text=_failure_text(output))],
    )


def _failure_text(output: task_protocol.TaskOutputPayload | task_protocol.JsonObject | None) -> str:
    if not isinstance(output, task_protocol.TaskOutputPayload):
        return "The tool call did not finish."
    if output.error:
        return output.error
    if output.status == "canceled":
        return "The tool call was canceled."
    return "The tool call did not finish."


def _tool_output_content(value: pydantic.JsonValue) -> list[harness_protocol.ContentBlock]:
    if value is None:
        return []
    if isinstance(value, str):
        return [harness_protocol.TextContentBlock(text=value)]
    try:
        return harness_content.to_core_content(_SESSION_CONTENT_ADAPTER.validate_python(value))
    except (pydantic.ValidationError, ValueError):
        return [harness_protocol.TextContentBlock(text=harness_content.to_model_json_text(value))]


def _content(blocks: Iterable[task_protocol.MessageContentBlock]) -> list[harness_protocol.ContentBlock]:
    content: list[harness_protocol.ContentBlock] = []
    for block in blocks:
        if isinstance(block, task_protocol.MessageTextContentBlock):
            if block.text:
                content.append(harness_protocol.TextContentBlock(text=block.text))
        elif isinstance(block, task_protocol.MessageImageContentBlock):
            content.append(_image(block.image_url))
        elif isinstance(block, task_protocol.MessageResourceLinkContentBlock):
            content.append(
                harness_protocol.ResourceLinkContentBlock(
                    uri=block.uri,
                    name=block.name or block.uri,
                    mime_type=block.mime_type,
                )
            )
        else:
            content.append(harness_protocol.TextContentBlock(text=harness_content.to_model_json_text(block)))
    return content


def _image(image_url: str) -> harness_protocol.ImageContentBlock | harness_protocol.ResourceLinkContentBlock:
    try:
        return harness_content.to_core_image_content(image_url)
    except ValueError:
        return harness_protocol.ResourceLinkContentBlock(uri=image_url, name=image_url)


def _as_text(block: harness_protocol.ContentBlock) -> harness_protocol.TextContentBlock:
    if isinstance(block, harness_protocol.TextContentBlock):
        return block
    if isinstance(block, harness_protocol.ResourceLinkContentBlock):
        return harness_protocol.TextContentBlock(text=f"[{block.name}]({block.uri})")
    return harness_protocol.TextContentBlock(text=f"[{block.type}]")


def _model_tool_name(saved_name: str) -> str:
    name = harness_tool_history.model_tool_name(saved_name)
    return _PROVIDER_TOOL_NAME_CHARACTERS.sub("_", name) or "tool"


def _provider_tool_call_id(saved_id: str) -> str:
    if _PROVIDER_TOOL_CALL_ID.fullmatch(saved_id):
        return saved_id
    return hashlib.sha256(saved_id.encode()).hexdigest()[:_TOOL_CALL_ID_LENGTH]
