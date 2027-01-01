"""Public payload types for Mantle hook insertion points."""

from __future__ import annotations

from typing import Annotated, Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, WithJsonSchema

from rasa.mantle.memory.memory_slice import MemorySlice


class CallInfo(BaseModel):
    """Telephony / session identity, when present."""

    model_config = ConfigDict(frozen=True)

    phone_number: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChannelInfo(BaseModel):
    """Channel identity and front-end metadata."""

    model_config = ConfigDict(frozen=True)

    name: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class HookPayload(BaseModel):
    """Identity carried by every payload. Engine-owned fields are read-only."""

    model_config = ConfigDict(frozen=True)

    sender_id: str
    call: CallInfo = Field(default_factory=CallInfo)
    channel: ChannelInfo = Field(default_factory=ChannelInfo)


class TurnStartedPayload(HookPayload):
    turn_id: Optional[str] = None
    is_voice: bool = False


class TurnFinishedPayload(HookPayload):
    turn_id: Optional[str] = None
    status: Literal["completed", "cancelled", "error"]


class IncomingMessagePayload(HookPayload):
    text: str
    message_id: Optional[str] = None


class ModelRequestPayload(HookPayload):
    messages: list[dict[str, Any]]
    model_settings: dict[str, Any] = Field(default_factory=dict)
    tool_names: list[str] = Field(default_factory=list)
    iteration: int = 0


class ModelResponsePayload(HookPayload):
    text: Optional[str] = None
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    latency_ms: Optional[float] = None


class ToolCallPayload(HookPayload):
    """One LLM tool call presented to tool-call hooks.

    ``metadata`` is optional data for that call's MCP ``_meta`` only. Observers
    run on the pre-modify payload, which does not carry it. Preflight keeps it
    beside the rewritten call (deep-copied), not on ``arguments``. On
    ``requires_confirmation`` for an MCP tool, it is stored on
    ``system.pending_tool_confirmation`` and replayed on resume. That memory
    write stays in tracker history after the memory field is cleared, so it is
    not a place for secrets. A local tool pause does not store it. It is not
    written to ``ToolExecuted`` or model history.
    """

    tool_name: str
    arguments: dict[str, Any]
    headers: dict[str, str] = Field(default_factory=dict)
    metadata: Optional[dict[str, Any]] = None


class ToolResultPayload(HookPayload):
    """One dispatched tool result, as seen by result hooks.

    ``memory`` is the scoped memory view for the skill active when the call
    started. Only the modify lane receives it; observers get ``None``, and so
    does a hook that runs when no skill was active (it has no writer to scope to).
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    tool_name: str
    arguments: dict[str, Any]
    value: Any
    is_error: bool = False
    memory: Optional[
        Annotated[
            MemorySlice,
            WithJsonSchema(
                {
                    "type": "object",
                    "description": (
                        "Memory the active skill can read and write, for a "
                        "modify_tool_result hook. Absent (null) for "
                        "on_tool_result observers and when no skill is "
                        "active. Not serialized."
                    ),
                }
            ),
        ]
    ] = Field(default=None, exclude=True, repr=False)


class KnowledgeQueryPayload(HookPayload):
    query: str


class KnowledgeResultsPayload(HookPayload):
    query: str
    passages: list[dict[str, Any]]


class OutgoingMessagePayload(HookPayload):
    text: str
    is_voice: bool = False
