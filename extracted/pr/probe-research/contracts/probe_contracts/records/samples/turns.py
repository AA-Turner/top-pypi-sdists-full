"""Turns: a multi-turn attempt's messages (each with its source, trainable flag, tool calls and reasoning) and each
model call's tokens, the tools the model was offered, plus its lifecycle events."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, FiniteFloat, SerializerFunctionWrapHandler, model_serializer

from ...compat import StrEnum
from ...units import BYTES_PER_KIB

#: An event's `detail` and a tool call's `error`: one short line each.
MAX_DETAIL_CHARS = 1024
#: Tools one sample names, and the bytes their definitions hold together (JSON); past either the SDK cuts them.
MAX_TOOLS = 128
MAX_TOOLS_BYTES = 32 * BYTES_PER_KIB
#: A tool's name; its description is cut to `MAX_TOOL_DESCRIPTION_CHARS`.
MAX_TOOL_NAME_CHARS = 256
MAX_TOOL_DESCRIPTION_CHARS = 4096


class MessageSource(StrEnum):
    """Who wrote a message. Gym observations arrive as role=user, so `role` alone cannot tell (DESIGN.md)."""

    MODEL = "model"
    ENVIRONMENT = "environment"
    TOOL = "tool"
    USER = "user"
    SYSTEM = "system"


class TurnsSource(StrEnum):
    """Where a sample's turns came from, so a reader can tell the messages as sent from text Probe rebuilt."""

    AS_SENT = "as_sent"  # the messages the agent loop or framework built
    DECODED = "decoded"  # Probe rebuilt them from token ids (no structured messages were held)


SourceValueType = Literal["string", "object", "array", "null", "boolean", "number", "missing"]


class MessageToolCall(BaseModel):
    """One tool call an assistant message asked for, as the framework handed it to the tool. Its run's stats are
    the `TurnToolCall` with the same `id`."""

    # Not `ToolCall`: that name collided in OpenAPI (#4640).

    #: As the framework named it; `probe-<turn>-<i>` when Probe numbered it (the plan declares `tool_call_ids`).
    id: str | None = Field(default=None, max_length=256)
    #: The sender's ID if it differs from the unique occurrence used to join a result.
    provider_id: str | None = Field(default=None, max_length=256)
    name: str = Field(max_length=256)
    #: The arguments as the framework handed them to the tool (JSON text), credentials scrubbed by value; the model's
    #: exact bytes stay in the token bundle.
    arguments: str = ""
    arguments_type: SourceValueType | None = None


class Message(BaseModel):
    #: The chat role as the framework sent it (user, assistant, tool, system).
    role: str = Field(max_length=64)
    source: MessageSource
    #: In the loss: the model's own tokens the trainer learns from.
    is_trainable: bool = False
    content: str = ""
    name: str | None = Field(default=None, max_length=256)
    tool_call_id: str | None = Field(default=None, max_length=256)
    provider_tool_call_id: str | None = Field(default=None, max_length=256)
    #: The model's reasoning, apart from `content`, only where the model or engine gives it (None, never "").
    reasoning: str | None = None
    tool_calls: list[MessageToolCall] = Field(default_factory=list)
    #: A tool result's or observation's own tokens, from the template marker that opens it to the next message's,
    #: where the token ids fix them exactly (decoded turns); None: unknown, never a guess.
    result_tokens: int | None = Field(default=None, ge=0)
    #: Set only by a read that cut this message's text (`?text=N`): its whole length in characters (content, reasoning
    #: and tool-call arguments together). Omitted when uncut, so an uncut read keeps its bytes.
    text_chars: int | None = Field(default=None, ge=0)

    @model_serializer(mode="wrap")
    def _omit_uncut(self, handler: SerializerFunctionWrapHandler):
        body = handler(self)
        if self.text_chars is None:
            body.pop("text_chars", None)
        return body


class TurnToolCall(BaseModel):
    """One tool call's stats: what ran, whether it worked, how long it took."""

    #: The `MessageToolCall` this run executed.
    id: str | None = Field(default=None, max_length=256)
    name: str = Field(max_length=256)
    is_ok: bool | None = None
    duration_s: float | None = Field(default=None, ge=0)
    error: str | None = Field(default=None, max_length=MAX_DETAIL_CHARS)


class TurnUsage(BaseModel):
    """The tokens of the turn's own model call, as the framework counted them; a count it did not give is None."""

    #: What the model read for this call (the conversation so far), cache hits included.
    prompt_tokens: int | None = Field(default=None, ge=0)
    #: What the model wrote in this call.
    response_tokens: int | None = Field(default=None, ge=0)


class TurnFailureKind(StrEnum):
    """How a turn itself failed, as its producer recorded it (never read from message text)."""

    #: The agent refused the model's reply (mini-swe-agent's `FormatError`) and asked again.
    REPLY_REJECTED = "reply_rejected"
    #: The agent quit the rollout on its own error at this turn (mini-swe-agent's `exit_status`).
    AGENT_STOPPED = "agent_stopped"
    #: The producer flagged the turn failed for another reason (ATIF `steps[].extra.is_error`).
    TURN_ERROR = "turn_error"


class TurnFailure(BaseModel):
    """Why a turn failed, apart from its tool calls; the timeline shows `detail` as the turn's "Why"."""

    kind: TurnFailureKind
    detail: str | None = Field(default=None, max_length=MAX_DETAIL_CHARS)


class Turn(BaseModel):
    messages: list[Message] = Field(default_factory=list)
    #: A process or step-wise reward for this turn alone.
    reward: FiniteFloat | None = None
    tool_calls: list[TurnToolCall] = Field(default_factory=list)
    #: Its model call's tokens, where the integration recorded them (None: unknown, never a guess).
    usage: TurnUsage | None = None
    #: Set only when the producer recorded the turn itself failing; omitted when None, so old turns keep their bytes.
    failure: TurnFailure | None = None

    @model_serializer(mode="wrap")
    def _omit_no_failure(self, handler: SerializerFunctionWrapHandler):
        body = handler(self)
        if self.failure is None:
            body.pop("failure", None)
        return body


class ToolDefinition(BaseModel):
    """One tool the model was offered (OpenAI's function shape, flattened): its name, what it does, and its
    arguments' JSON schema."""

    name: str = Field(max_length=MAX_TOOL_NAME_CHARS)
    description: str | None = Field(default=None, max_length=MAX_TOOL_DESCRIPTION_CHARS)
    parameters: dict[str, Any] | None = None


def _measure_tool(tool: ToolDefinition) -> int:
    return len(json.dumps(tool.model_dump(exclude_none=True), default=str))  # ASCII (`ensure_ascii`): chars = bytes


def check_tools(tools: list[ToolDefinition]) -> list[ToolDefinition]:
    """Cut, never refused (D20), as the SDK cuts them: the first `MAX_TOOLS`, then past `MAX_TOOLS_BYTES` the last
    tools' parameters dropped, then the last tools. Each tool is measured once (a list's JSON is its items' plus `[]`
    and a `, ` between each)."""
    tools = tools[:MAX_TOOLS]
    sizes = [_measure_tool(tool) for tool in tools]
    total = sum(sizes) + 2 * len(tools)
    if total <= MAX_TOOLS_BYTES:
        return tools
    tools = [tool.model_copy() for tool in tools]
    for index in range(len(tools) - 1, -1, -1):
        if total <= MAX_TOOLS_BYTES:
            break
        if tools[index].parameters is not None:
            tools[index].parameters = None
            total -= sizes[index]
            sizes[index] = _measure_tool(tools[index])
            total += sizes[index]
    while tools and total > MAX_TOOLS_BYTES:
        tools.pop()
        total -= sizes.pop() + 2
    return tools


class SampleEventKind(StrEnum):
    """Miles' trajectory events, for every framework."""

    ATTEMPT_START = "attempt_start"
    ATTEMPT_END = "attempt_end"
    GENERATION_START = "generation_start"
    GENERATION_END = "generation_end"
    TOOL_START = "tool_start"
    TOOL_END = "tool_end"


class SampleEvent(BaseModel):
    kind: SampleEventKind
    at: datetime
    turn: int | None = Field(default=None, ge=0)
    weight_version: int | None = Field(default=None, ge=0)
    detail: str | None = Field(default=None, max_length=MAX_DETAIL_CHARS)
