"""Provider-neutral model completion contract and Core-result aggregation.

Provider adapters consume `CompletionRequest` and yield `CompletionStreamItem`
values. `CompletionUsage` normalizes provider counters without exposing
provider objects to Runtime state.
"""

from typing import Annotated, Literal, Self

from pydantic import ConfigDict, Field, JsonValue, model_validator

from ...core import protocol as core_protocol
from ...session_values import EXPERIMENTAL
from ..model import RuntimeModel
from .image_refusal import ImageRefusal
from .profile import RequestReasoning
from .profile.bounds import MAXIMUM_IMAGE_LIMIT

type CompletionPurpose = Literal["agent", "compaction"]
type CompletionFinishReason = Literal["stop", "tool_call", "length", "content_filter", "other"]
# How Core asked for a compaction request to be shaped (see `LLMCallAction.request`).
type CompactionRequestKind = Literal["in_context", "standalone"]


class CompletionFunctionCall(RuntimeModel):
    name: str
    arguments: str


class CompletionTextContentPart(RuntimeModel):
    type: Literal["text"] = "text"
    text: str


class CompletionImageURL(RuntimeModel):
    url: str


class CompletionImageContentPart(RuntimeModel):
    type: Literal["image_url"] = "image_url"
    image_url: CompletionImageURL
    source: str | None = Field(
        default=None, exclude_if=lambda source: source is None, json_schema_extra=EXPERIMENTAL
    )
    """The URI of a source image, whose bytes the platform holds: its ``image_url`` holds no data
    until ``image_source_resolution`` puts them in and drops this field. A provider never gets
    a part that still has one."""


class CompletionAudioURL(RuntimeModel):
    url: str


class CompletionAudioContentPart(RuntimeModel):
    type: Literal["audio_url"] = "audio_url"
    audio_url: CompletionAudioURL


class CompletionResourceLinkMetadata(RuntimeModel):
    name: str
    title: str | None = None
    description: str | None = None
    mime_type: str | None = None
    size: int | None = None


class CompletionResourceLinkContentPart(RuntimeModel):
    type: Literal["resource_link"] = "resource_link"
    uri: str
    metadata: CompletionResourceLinkMetadata


class CompletionEmbeddedResourceContentPart(RuntimeModel):
    type: Literal["resource"] = "resource"
    uri: str
    mime_type: str | None = None
    text: str | None = None
    blob: str | None = None

    @model_validator(mode="after")
    def validate_content(self) -> Self:
        if (self.text is None) == (self.blob is None):
            raise ValueError("embedded completion resources require exactly one of text or blob")
        return self


type CompletionMessageContentPart = (
    CompletionTextContentPart
    | CompletionImageContentPart
    | CompletionAudioContentPart
    | CompletionResourceLinkContentPart
    | CompletionEmbeddedResourceContentPart
)
type CompletionMessageContent = str | list[CompletionMessageContentPart]


class _CompletionSerializedByAliasModel(RuntimeModel):
    model_config = ConfigDict(serialize_by_alias=True)


class _CompletionAliasedModel(_CompletionSerializedByAliasModel):
    model_config = ConfigDict(
        validate_by_alias=True,
        validate_by_name=True,
    )


class CompletionReasoningPart(_CompletionAliasedModel):
    type: Literal["reasoning"] = "reasoning"
    content: Annotated[list[core_protocol.ReasoningContent], Field(min_length=1)]
    meta: dict[str, JsonValue] | None = Field(default=None, alias="_meta")


class CompletionAssistantToolCallPart(_CompletionAliasedModel):
    type: Literal["tool_call"] = "tool_call"
    id: str
    function: CompletionFunctionCall
    meta: dict[str, JsonValue] | None = Field(default=None, alias="_meta")


type CompletionAssistantMessagePart = Annotated[
    CompletionTextContentPart
    | CompletionImageContentPart
    | CompletionAudioContentPart
    | CompletionResourceLinkContentPart
    | CompletionEmbeddedResourceContentPart
    | CompletionReasoningPart
    | CompletionAssistantToolCallPart,
    Field(discriminator="type"),
]


class CompletionSystemMessage(RuntimeModel):
    role: Literal["system"] = "system"
    content: str


class CompletionUserMessage(RuntimeModel):
    role: Literal["user"] = "user"
    content: CompletionMessageContent


class CompletionAssistantMessage(RuntimeModel):
    role: Literal["assistant"] = "assistant"
    content: Annotated[list[CompletionAssistantMessagePart], Field(min_length=1)]


class CompletionToolMessage(RuntimeModel):
    role: Literal["tool"] = "tool"
    # A tool result can carry images (for example from an MCP tool); providers
    # without multimodal tool results reject the list form.
    content: CompletionMessageContent
    tool_call_id: str


type CompletionMessage = Annotated[
    CompletionSystemMessage
    | CompletionUserMessage
    | CompletionAssistantMessage
    | CompletionToolMessage,
    Field(discriminator="role"),
]


class CompletionFunctionSpec(RuntimeModel):
    name: str
    description: str
    parameters: dict[str, JsonValue] = Field(default_factory=dict)


class CompletionToolDefinition(RuntimeModel):
    type: Literal["function"] = "function"
    function: CompletionFunctionSpec


class CompletionRequest(RuntimeModel):
    """Provider-neutral values shared by every Core-requested completion."""

    action_id: str
    turn_id: str | None
    purpose: CompletionPurpose
    iteration: Annotated[int, Field(ge=0)]
    max_iterations: Annotated[int, Field(gt=0)] | None
    messages: list[CompletionMessage]
    tools: list[CompletionToolDefinition] = Field(default_factory=list)
    metadata: dict[str, JsonValue] | None = None
    # Provider-specific payload, for example `{"type": "json_object"}`. Omitted when unset.
    response_format: dict[str, JsonValue] | None = Field(
        default=None, exclude_if=lambda response_format: response_format is None
    )
    # The compaction request kind Core asked for; `shape_completion_request`
    # applies it just before the provider call. Omitted for agent requests and
    # for the in-context compaction request, so those serialize as before.
    compaction_request: CompactionRequestKind | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    # This request's own reasoning setting, such as the lowest for a summary; None
    # keeps the route's. It is fit to the model's levels like the route's.
    reasoning: RequestReasoning | None = None

    @model_validator(mode="after")
    def validate_turn_id(self) -> Self:
        if self.purpose == "agent" and self.turn_id is None:
            raise ValueError("agent completion requests require a turn_id")
        if self.purpose == "agent" and self.compaction_request is not None:
            raise ValueError("agent completion requests have no compaction request kind")
        return self


class AgentCompletionRequest(CompletionRequest):
    turn_id: str  # pyright: ignore[reportIncompatibleVariableOverride]
    purpose: Literal["agent"] = "agent"  # pyright: ignore[reportIncompatibleVariableOverride]


class AutomaticCompactionCompletionRequest(CompletionRequest):
    turn_id: str  # pyright: ignore[reportIncompatibleVariableOverride]
    purpose: Literal["compaction"] = "compaction"  # pyright: ignore[reportIncompatibleVariableOverride]


class ManualCompactionCompletionRequest(CompletionRequest):
    turn_id: None  # pyright: ignore[reportIncompatibleVariableOverride]
    purpose: Literal["compaction"] = "compaction"  # pyright: ignore[reportIncompatibleVariableOverride]


type CompletionRequestVariant = (
    AgentCompletionRequest
    | AutomaticCompactionCompletionRequest
    | ManualCompactionCompletionRequest
)


class CompletionUsage(RuntimeModel):
    input_tokens: Annotated[int, Field(ge=0)] = 0
    output_tokens: Annotated[int, Field(ge=0)] = 0
    cache_read_tokens: Annotated[int, Field(ge=0)] = 0
    cache_write_tokens: Annotated[int, Field(ge=0)] = 0
    reasoning_tokens: Annotated[int, Field(ge=0)] = 0
    total_tokens: Annotated[int | None, Field(ge=0)] = None


class ModelCompletionFinished(RuntimeModel):
    type: Literal["finished"] = "finished"
    finish_reason: CompletionFinishReason
    usage: CompletionUsage | None = None


class CompletionSamplingParams(RuntimeModel):
    """Sampling parameters a provider sends with each request, when known.

    It reports what was sent rather than validating it: the completion configs validate these
    ranges where they come in.
    """

    max_tokens: int | None = None
    temperature: float | None = None
    top_p: float | None = None
    reasoning_level: str | None = None


class CompletionRequestDescription(RuntimeModel):
    """What a provider's request for one completion carries, for GenAI telemetry."""

    sampling: CompletionSamplingParams = CompletionSamplingParams()
    output_type: str | None = None
    request_stream: bool | None = None


class ModelAssistantContentDelta(RuntimeModel):
    type: Literal["assistant_content"] = "assistant_content"
    content: Annotated[list[core_protocol.ContentBlock], Field(min_length=1)]


class ModelReasoningTextDelta(_CompletionAliasedModel):
    type: Literal["reasoning_text"] = "reasoning_text"
    text: Annotated[str, Field(min_length=1)]
    meta: dict[str, JsonValue] | None = Field(default=None, alias="_meta")


class ModelReasoningSummaryDelta(RuntimeModel):
    type: Literal["reasoning_summary"] = "reasoning_summary"
    summary: Annotated[str, Field(min_length=1)]


class ModelReasoningRedactedDelta(_CompletionAliasedModel):
    """Reasoning the provider returned only as opaque data, to send back unchanged."""

    type: Literal["reasoning_redacted"] = "reasoning_redacted"
    data: Annotated[str, Field(min_length=1)]
    meta: dict[str, JsonValue] | None = Field(default=None, alias="_meta")


class ModelToolCallStartedDelta(_CompletionAliasedModel):
    type: Literal["tool_call_started"] = "tool_call_started"
    call_id: Annotated[str, Field(min_length=1)]
    name: Annotated[str, Field(min_length=1)]
    meta: dict[str, JsonValue] | None = Field(default=None, alias="_meta")


class ModelToolCallArgumentsDelta(_CompletionSerializedByAliasModel):
    type: Literal["tool_call_arguments_appended"] = "tool_call_arguments_appended"
    call_id: Annotated[str, Field(min_length=1)]
    json_fragment: str = Field(alias="json", min_length=1)


type ModelCompletionDelta = Annotated[
    ModelAssistantContentDelta
    | ModelReasoningTextDelta
    | ModelReasoningSummaryDelta
    | ModelReasoningRedactedDelta
    | ModelToolCallStartedDelta
    | ModelToolCallArgumentsDelta,
    Field(discriminator="type"),
]


class ModelCallProgress(RuntimeModel):
    """Stream control from a provider about the model call it is streaming.

    It carries no output and is never aggregated or published. `"output_held"`: the model call
    produced output that the provider holds back, so the call is not silent. `"call_started"`: the
    provider started a new model call, which gets its own first-output deadline and stall limits.
    `"answer_started"`: one provider event carries reasoning and also starts the answer, with
    answer text or a tool call. It comes before that event's items, which keep their order, so
    the compaction reasoning watch does not count the event's reasoning.
    """

    type: Literal["model_call_progress"] = "model_call_progress"
    event: Literal["output_held", "call_started", "answer_started"]


class ModelResponseIdentified(RuntimeModel):
    """The provider named the response it is streaming, with every field known so far.

    A later one replaces it rather than merging, since a provider may start a new response.
    One that names neither field is ignored, so it cannot clear the identity before it.

    It carries no output and is never aggregated or published, so it does not meet the
    first-output deadline. Hosts record it for tracing, including on a failed call.
    """

    type: Literal["response_identified"] = "response_identified"
    response_id: str | None = None
    response_model: str | None = None


class ModelUsageReported(RuntimeModel):
    """The usage the provider reported for the model call before saying how its reply ends.

    `usage` holds every count reported so far, so a later one replaces it. The usage of the
    finished item replaces it too: a call that finishes counts only that. A call cut off
    before its finished item (cancelled, failed or stalled) consumed this usage; a compaction
    stopped at its reasoning limit is the one exception and keeps its own estimated usage. Its
    output count stays unset while the provider reports only a placeholder for it; a count set
    here is charged like the input.

    It carries no output and is never aggregated or published, so it does not meet the
    first-output deadline.
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    type: Literal["usage_reported"] = "usage_reported"
    usage: CompletionUsage


type CompletionStreamItem = (
    ModelCompletionDelta
    | ModelCompletionFinished
    | ModelCallProgress
    | ModelResponseIdentified
    | ModelUsageReported
)


def is_model_output(item: CompletionStreamItem) -> bool:
    """Whether a streamed item is model output, the one rule for the first-output wait and timing.

    Every item counts except stream control that carries none: held output, a started answer and
    the finished item (the first one of an empty reply) count; a new model call, naming the
    response and reporting usage do not (Anthropic names the response and reports its input
    usage before thinking).
    """
    if isinstance(item, ModelResponseIdentified | ModelUsageReported):
        return False
    return not (isinstance(item, ModelCallProgress) and item.event == "call_started")


# `context_overflow`: the provider rejected the prompt as over the context window, or the Host
# refused to send a request too large for it to carry.
# `output_type_unsupported`: the model cannot answer in the request's output type, because it takes
# no structured outputs or because its provider refused the type's schema.
type CompletionFailureKind = Literal[
    "provider",
    "incomplete",
    "timeout",
    "billing_denied",
    "context_overflow",
    "output_type_unsupported",
    # The host could not check the provider credential within the wait; worth trying again.
    "credential_unavailable",
]

# The failure kinds that carry the provider's HTTP status.
PROVIDER_STATUS_KINDS: frozenset[CompletionFailureKind] = frozenset(
    {"provider", "billing_denied", "output_type_unsupported"}
)


# The `details` reason of an empty reply's failure. A stream cut off upstream also fails as
# a retryable `incomplete` failure, so readers tell the two apart by this marker.
EMPTY_REPLY_REASON = "empty_reply"
# The `details` reason of a reply the provider's content filter stopped.
CONTENT_FILTER_REASON = "content_filter"
# The `details` reason of a reply the model API stopped part way, as when the model keeps
# repeating itself. It is retried as a broken stream.
ABORTED_REPLY_REASON = "aborted_reply"


class CompletionFailure(RuntimeModel):
    kind: CompletionFailureKind
    message: str
    retryable: bool = False
    details: JsonValue = None
    status_code: int | None = None
    """The HTTP status the model provider answered with, when it answered with one."""
    # Omitted when unset, so a result without it reads as before.
    image_limit: int | None = Field(
        default=None, gt=0, le=MAXIMUM_IMAGE_LIMIT, exclude_if=lambda value: value is None
    )
    """The route's image limit, when the provider refused the request for holding more
    images: the Session lowers its own limit to it, so its next requests fit."""
    # In-process only: never serialized, so no activity result or Workflow history carries it.
    image_refusal: ImageRefusal | None = Field(default=None, exclude=True)
    """What the provider's 400, 413 or 422 says about the request's images, for the logs
    (`image_refusal_telemetry`). The Mistral provider sets `image_limit` from it."""

    @model_validator(mode="after")
    def validate_status_code(self) -> Self:
        if self.kind not in PROVIDER_STATUS_KINDS and self.status_code is not None:
            raise ValueError(
                "only a provider, billing or output type failure has a provider HTTP status"
            )
        return self


class CompletionError(RuntimeError):
    """A completion adapter failure with a stable Runtime-owned classification.

    `usage` is what the failed provider call reported it consumed, when it did.
    """

    def __init__(self, failure: CompletionFailure, *, usage: CompletionUsage | None = None) -> None:
        super().__init__(failure.message)
        self.failure = failure
        self.usage = usage


class UnsupportedCompletionRequestError(CompletionError):
    """A provider cannot represent a valid provider-neutral completion request."""

    def __init__(self, message: str) -> None:
        super().__init__(CompletionFailure(kind="provider", message=message))


class CompletionExecutionSucceeded(RuntimeModel):
    outcome: Literal["succeeded"] = "succeeded"
    result: core_protocol.CompletionResult
    usage: CompletionUsage | None = None


class CompletionExecutionFailed(RuntimeModel):
    outcome: Literal["failed"] = "failed"
    failure: CompletionFailure


type CompletionExecutionResult = Annotated[
    CompletionExecutionSucceeded | CompletionExecutionFailed,
    Field(discriminator="outcome"),
]


__all__ = [
    "ABORTED_REPLY_REASON",
    "CONTENT_FILTER_REASON",
    "EMPTY_REPLY_REASON",
    "AgentCompletionRequest",
    "AutomaticCompactionCompletionRequest",
    "CompactionRequestKind",
    "CompletionError",
    "CompletionExecutionFailed",
    "CompletionExecutionResult",
    "CompletionExecutionSucceeded",
    "CompletionFailure",
    "CompletionFinishReason",
    "CompletionFunctionCall",
    "CompletionFunctionSpec",
    "CompletionImageContentPart",
    "CompletionImageURL",
    "CompletionAssistantMessagePart",
    "CompletionAssistantToolCallPart",
    "CompletionAssistantMessage",
    "CompletionAudioContentPart",
    "CompletionAudioURL",
    "CompletionEmbeddedResourceContentPart",
    "CompletionMessage",
    "CompletionMessageContent",
    "CompletionMessageContentPart",
    "CompletionPurpose",
    "CompletionResourceLinkContentPart",
    "CompletionResourceLinkMetadata",
    "CompletionRequest",
    "CompletionReasoningPart",
    "CompletionRequestDescription",
    "CompletionRequestVariant",
    "CompletionSamplingParams",
    "CompletionStreamItem",
    "CompletionSystemMessage",
    "CompletionTextContentPart",
    "CompletionToolMessage",
    "CompletionToolDefinition",
    "CompletionUsage",
    "CompletionUserMessage",
    "ManualCompactionCompletionRequest",
    "ModelAssistantContentDelta",
    "ModelCallProgress",
    "ModelCompletionDelta",
    "ModelCompletionFinished",
    "ModelReasoningRedactedDelta",
    "ModelReasoningSummaryDelta",
    "ModelReasoningTextDelta",
    "ModelResponseIdentified",
    "ModelToolCallArgumentsDelta",
    "ModelToolCallStartedDelta",
    "ModelUsageReported",
    "PROVIDER_STATUS_KINDS",
    "UnsupportedCompletionRequestError",
    "is_model_output",
]
