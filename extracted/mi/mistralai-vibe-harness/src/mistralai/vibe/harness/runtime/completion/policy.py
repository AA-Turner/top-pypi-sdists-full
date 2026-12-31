"""Shape each completion request as Core asked, just before the provider call.

Core names the compaction request it wants on `LLMCallAction.request`, and the
shared completion execution applies it for every provider, on direct hosts and
Workflow activities alike:

- the standalone compaction request, which also carries a retry after a
  cut-off summary, is sent without tools and with the least reasoning the
  model takes, so it shares nothing with the in-context request that failed;
- the in-context compaction request keeps the provider config's reasoning, so
  it shares the agent request's prefix, and is stopped once it reasons past
  `CompletionRequestPolicy.compaction_reasoning_limit_tokens`: the execution
  reports the reply as cut off, and Core asks again with the standalone
  request (see `execute_completion`);
- an agent request that asks for a JSON response format gets
  `CompletionRequestPolicy.structured_output_instruction` at the end of its
  system prompt.

A stream that breaks after the model started answering, one that ends after its
first item without its finished item, and a compaction reply with no part, are retried from the
start a bounded number of times (`CompletionRequestPolicy.stream_retries`), on
every host.

A sleep of the machine gives a call its retries back (see `sleep`), until the call is
`max_time_with_sleep_seconds` old, asleep time included, and a call whose stream cannot be
opened or keeps breaking goes on for `retry_seconds_after_sleep` awake seconds after such a sleep.
A Host waits `temporary_failure_retry_delay_seconds`, then twice as long each time, at most 100 s,
before it runs a call again after a temporary failure (see `retry.runs_again`).

The policy also bounds how long a stream may stay silent after its first output:
`stream_idle_timeout_seconds` applies when the agent sets no limit, and an agent
limit above `max_stream_idle_timeout_seconds` fails Session start
(`resolve_stream_idle_seconds`). `image_source_timeout_seconds` bounds how
long the source images of a request may take to read (retries and backoffs included),
`image_source_retries` how many times a transiently unreadable source image is retried
within that time limit, `image_source_retry_delay_seconds` the initial backoff in
seconds before retrying one, `max_resolved_image_bytes` how many bytes of images it
shows the model (each image part counted each time it appears), and
`max_concurrent_image_resolutions` how many source images it reads at once (see
`image_source_resolution`).

The persisted request never carries these overrides, so they do not change
recorded Session state.
"""

from typing import Annotated, Literal, Self

from pydantic import ConfigDict, Field, model_validator

from ..errors import AgentConfigurationError
from ..model import RuntimeModel
from .models import (
    CompletionAssistantMessage,
    CompletionImageContentPart,
    CompletionMessage,
    CompletionRequest,
    CompletionSystemMessage,
    CompletionToolMessage,
    CompletionUserMessage,
)
from .profile import CATALOGUE_TIMEOUT_SECONDS, REASONING_LOWEST, STREAM_IDLE_SECONDS
from .sleep import MAX_TIME_WITH_SLEEP_SECONDS, RETRY_SECONDS_AFTER_SLEEP
from .structured_output import response_format_output_type

MAX_STREAM_IDLE_TIMEOUT_SECONDS = 86_400.0
"""The default ceiling on an agent's stream idle limit: one day."""

IMAGE_SOURCE_TIMEOUT_SECONDS = 60.0
"""The default time the source images of one completion have to be read."""

IMAGE_SOURCE_RETRIES = 2
"""The default retries for a source image that cannot be read right now."""

IMAGE_SOURCE_RETRY_DELAY_SECONDS = 1.0
"""Initial backoff in seconds before retrying a transiently unreadable source image."""

TEMPORARY_FAILURE_RETRY_DELAY_SECONDS = 1.0
"""The default first wait before a Host runs a model call again after a temporary failure: the
first wait of the Workflow host's default activity retry policy."""

MAX_CONCURRENT_IMAGE_RESOLUTIONS = 4
"""The default number of source images of one completion read at the same time."""

MAX_RESOLVED_IMAGE_BYTES = 16 * 1024 * 1024
"""The default base64 bytes the images of one completion may hold together.

A source image shown twice counts twice, since the provider receives its bytes twice.

Each image is already at most 5 MiB once normalized, under Mistral's 10 MB per image. The total
stays under the smallest whole-request limits (Bedrock and Vertex, which carry Anthropic models
with a lower total than its own API's 128 MB) with room left for the conversation, and bounds
the memory one completion takes on a worker."""

STRUCTURED_OUTPUT_INSTRUCTION = (
    "When you give your final answer, output only the raw JSON that matches the requested "
    "format: no markdown code fences, no text before or after it."
)


class CompletionRequestPolicy(RuntimeModel):
    """Operator-owned bounds on model requests, fixed for one Runtime instance."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    # Estimated reasoning tokens after which an in-context compaction request is
    # stopped and reported as cut off. A summary needs little reasoning; a
    # request that reasons for tens of thousands of tokens spends its output on
    # the conversation instead of summarizing it. ``None`` lets it reason up to
    # its output limit.
    compaction_reasoning_limit_tokens: Annotated[int, Field(gt=0)] | None = 32_000
    # Whole-call retries for a stream that breaks after the model started
    # answering, or ends after its first item without its finished item, or for a
    # compaction reply with no part. An agent reply with no text is not retried: it
    # ends the Turn with no text, and neither is a reply the provider's content filter
    # stopped: it fails the call. A stall is not one of them: the host retries a stall
    # itself (see `should_retry_stall`).
    stream_retries: Annotated[int, Field(ge=0)] = 2
    # Appended to the system prompt of an agent request that asks for a JSON response
    # format. A model that opens its answer with a code fence or prose, while tools are
    # also offered, can lead a grammar-constrained provider to keep generating until the
    # output limit instead of returning the answer. ``None`` leaves the prompt unchanged.
    structured_output_instruction: Annotated[str, Field(min_length=1)] | None = (
        STRUCTURED_OUTPUT_INSTRUCTION
    )
    # Seconds a model stream may stay silent after its first output when the agent sets
    # no limit of its own. Left out of the wire at its default, so a Workflow worker that
    # predates the field accepts the completion activity request.
    stream_idle_timeout_seconds: Annotated[float, Field(gt=0, allow_inf_nan=False)] = Field(
        default=STREAM_IDLE_SECONDS,
        exclude_if=lambda value: value == STREAM_IDLE_SECONDS,
    )
    # The longest stream idle limit an agent may choose. A longer one fails Session start,
    # and subagent spawn, instead of being lowered. A day keeps the timeouts derived from
    # the limit, such as the provider's millisecond read timeout, inside their range.
    max_stream_idle_timeout_seconds: Annotated[float, Field(gt=0, allow_inf_nan=False)] = Field(
        default=MAX_STREAM_IDLE_TIMEOUT_SECONDS,
        exclude_if=lambda value: value == MAX_STREAM_IDLE_TIMEOUT_SECONDS,
    )

    # How old a model call may get, asleep time included, before a sleep of the machine stops
    # giving its retries back: a call survives a night with the lid closed, not a week. Left out
    # of the wire at its default, as above.
    # ``0`` gives no retries back. Read by the local Host only: a Workflow host ignores it.
    max_time_with_sleep_seconds: Annotated[float, Field(ge=0, allow_inf_nan=False)] = Field(
        default=MAX_TIME_WITH_SLEEP_SECONDS,
        exclude_if=lambda value: value == MAX_TIME_WITH_SLEEP_SECONDS,
    )
    # Awake seconds after a sleep that gave retries back, during which a call whose stream cannot
    # be opened or keeps breaking goes on retrying after its attempts are spent, as a machine that
    # wakes before its network is back needs. Left out of the wire at its default, as above, and
    # read by the local Host only.
    retry_seconds_after_sleep: Annotated[float, Field(ge=0, allow_inf_nan=False)] = Field(
        default=RETRY_SECONDS_AFTER_SLEEP,
        exclude_if=lambda value: value == RETRY_SECONDS_AFTER_SLEEP,
    )
    # First wait in seconds before a Host runs a model call again after a temporary failure
    # (`completion.retry.runs_again`), doubled for each later attempt, every wait at most 100 s.
    # Both Hosts wait so: the Workflow host asks its activity retry for each wait, which takes
    # no zero wait (it would wait its own 1 s instead), so the first wait is at least 1 ms. Left
    # out of the wire at its default, as above.
    temporary_failure_retry_delay_seconds: Annotated[
        float, Field(ge=0.001, allow_inf_nan=False)
    ] = Field(
        default=TEMPORARY_FAILURE_RETRY_DELAY_SECONDS,
        exclude_if=lambda value: value == TEMPORARY_FAILURE_RETRY_DELAY_SECONDS,
    )
    # Seconds a Session credential lookup for the model catalogue may take before the
    # catalogue lookup is skipped. Left out of the wire at its default, as above, and
    # read by the local Host only.
    catalogue_credential_timeout_seconds: Annotated[float, Field(gt=0, allow_inf_nan=False)] = (
        Field(
            default=CATALOGUE_TIMEOUT_SECONDS,
            exclude_if=lambda value: value == CATALOGUE_TIMEOUT_SECONDS,
        )
    )

    # Seconds the source images of one completion have to be read (retries and backoffs
    # included), before its provider call. An image still unread when the time limit expires
    # becomes unavailable text. The call deadline of a host that sets one covers this time
    # too. Left out of the wire at its default, so a Workflow worker that predates the field
    # accepts the completion activity request.
    image_source_timeout_seconds: Annotated[float, Field(gt=0, allow_inf_nan=False)] = Field(
        default=IMAGE_SOURCE_TIMEOUT_SECONDS,
        exclude_if=lambda value: value == IMAGE_SOURCE_TIMEOUT_SECONDS,
    )
    # Retries inside image source resolution for an image that cannot be read right now,
    # bounded across all attempts and backoffs by `image_source_timeout_seconds`. Left out
    # of the wire at its default, as above.
    image_source_retries: Annotated[int, Field(ge=0)] = Field(
        default=IMAGE_SOURCE_RETRIES,
        exclude_if=lambda value: value == IMAGE_SOURCE_RETRIES,
    )
    # Initial backoff in seconds before retrying a transiently unreadable source image
    # (doubled on each retry, bounded by `image_source_timeout_seconds`). Left out of the
    # wire at its default, as above.
    image_source_retry_delay_seconds: Annotated[float, Field(ge=0, allow_inf_nan=False)] = Field(
        default=IMAGE_SOURCE_RETRY_DELAY_SECONDS,
        exclude_if=lambda value: value == IMAGE_SOURCE_RETRY_DELAY_SECONDS,
    )
    # The most base64 bytes the images of one completion may hold together, each image part
    # counted each time it appears. The most recent images are shown; past the limit the older
    # ones reach the model as text saying why they are not shown. Image count limits belong in
    # Core per model, not here. Left out of the wire at its default, as above.
    max_resolved_image_bytes: Annotated[int, Field(ge=0)] = Field(
        default=MAX_RESOLVED_IMAGE_BYTES,
        exclude_if=lambda value: value == MAX_RESOLVED_IMAGE_BYTES,
    )
    # The most source images of one completion read at the same time, so one request with
    # many images does not open as many downloads at once. Left out of the wire at its
    # default, as above.
    max_concurrent_image_resolutions: Annotated[int, Field(gt=0)] = Field(
        default=MAX_CONCURRENT_IMAGE_RESOLUTIONS,
        exclude_if=lambda value: value == MAX_CONCURRENT_IMAGE_RESOLUTIONS,
    )

    @model_validator(mode="after")
    def _default_within_ceiling(self) -> Self:
        if self.stream_idle_timeout_seconds > self.max_stream_idle_timeout_seconds:
            raise ValueError(
                f"The default stream idle limit ({self.stream_idle_timeout_seconds:g}s) "
                f"exceeds the ceiling ({self.max_stream_idle_timeout_seconds:g}s)"
            )
        return self

    def resolve_stream_idle_seconds(self, authored: float | None) -> float:
        """Return the silence a model stream may keep after its first output.

        ``None``, a limit the agent left out or set to null, takes the policy's default;
        a limit up to the ceiling applies as is. A limit above the ceiling raises
        ``AgentConfigurationError``: it fails Session start, or the spawn of the subagent
        that sets it, as the caller's error, instead of being lowered.
        """

        if authored is None:
            return self.stream_idle_timeout_seconds
        if authored > self.max_stream_idle_timeout_seconds:
            raise AgentConfigurationError(
                f"stream_idle_timeout_seconds {authored:g} exceeds the maximum of "
                f"{self.max_stream_idle_timeout_seconds:g} seconds this Runtime allows"
            )
        return authored


DEFAULT_COMPLETION_REQUEST_POLICY = CompletionRequestPolicy()


def is_standalone_compaction(request: CompletionRequest) -> bool:
    """Whether ``request`` is a standalone compaction request (drops tools, lowers reasoning)."""

    return request.purpose == "compaction" and request.compaction_request == "standalone"


def compaction_reasoning(request: CompletionRequest) -> Literal["lowest"] | None:
    """Return the reasoning Core asks ``request`` to run with.

    ``"lowest"`` for the standalone compaction request: the least reasoning the
    model takes, off where it can be turned off. None keeps the provider
    config's level.
    """

    if is_standalone_compaction(request):
        return REASONING_LOWEST
    return None


def shape_completion_request[RequestT: CompletionRequest](
    request: RequestT, policy: CompletionRequestPolicy = DEFAULT_COMPLETION_REQUEST_POLICY
) -> RequestT:
    """Return ``request`` as the provider receives it.

    The standalone compaction request drops the tool catalog and asks for the
    least reasoning, which each provider fits to what the model supports. An agent
    request that asks for a JSON response format ends its system prompt with the
    policy's structured-output instruction. Shaping is idempotent, so a request
    shaped twice is the same request.
    """

    reasoning = compaction_reasoning(request)
    if reasoning is not None:
        request = request.model_copy(update={"tools": [], "reasoning": reasoning})
    instruction = policy.structured_output_instruction
    if (
        instruction is not None
        and request.purpose == "agent"
        and response_format_output_type(request.response_format) == "json"
    ):
        request = request.model_copy(
            update={"messages": _with_system_instruction(request.messages, instruction)}
        )
    return request


def _with_system_instruction(
    messages: list[CompletionMessage], instruction: str
) -> list[CompletionMessage]:
    if not messages or not isinstance(messages[0], CompletionSystemMessage):
        return [CompletionSystemMessage(content=instruction), *messages]
    system = messages[0]
    if system.content.endswith(instruction):
        return messages
    content = f"{system.content}\n\n{instruction}" if system.content else instruction
    return [system.model_copy(update={"content": content}), *messages[1:]]


def compaction_reasoning_limit_tokens(
    request: CompletionRequest, policy: CompletionRequestPolicy
) -> int | None:
    """Return the reasoning limit that applies to ``request``, if any.

    Only the in-context compaction request is watched: the standalone request
    runs with the least reasoning, and agent requests are never cut short.
    """

    if request.purpose != "compaction" or is_standalone_compaction(request):
        return None
    return policy.compaction_reasoning_limit_tokens


_APPROX_BYTES_PER_TOKEN = 4
# Images are sent as base64 but billed by size, not by encoded length. A fixed
# estimate keeps one screenshot from looking like hundreds of thousands of
# tokens; it is in the range providers charge for a large image.
_IMAGE_TOKEN_ESTIMATE = 1_600


def estimate_input_tokens(request: CompletionRequest) -> int:
    """Estimate a request's input tokens at about four serialized bytes per token.

    Each image counts as a fixed estimate instead of its encoded data.
    """

    serialized_bytes = 0
    images = 0
    for message in request.messages:
        serialized_bytes += len(message.model_dump_json(exclude_none=True).encode())
        # A source image is not resolved yet: it costs an image all the same.
        for url in _image_urls(message):
            images += 1
            serialized_bytes -= len(url.encode())
    for tool in request.tools:
        serialized_bytes += len(tool.model_dump_json(exclude_none=True).encode())
    return approximate_tokens(serialized_bytes) + images * _IMAGE_TOKEN_ESTIMATE


def _image_urls(message: CompletionMessage) -> list[str]:
    if not isinstance(
        message, CompletionUserMessage | CompletionAssistantMessage | CompletionToolMessage
    ):
        return []
    content = message.content
    if isinstance(content, str):
        return []
    return [part.image_url.url for part in content if isinstance(part, CompletionImageContentPart)]


def approximate_tokens(byte_count: int) -> int:
    """Estimate the tokens in ``byte_count`` bytes of text, rounding up."""

    return -(-max(byte_count, 0) // _APPROX_BYTES_PER_TOKEN)


__all__ = [
    "DEFAULT_COMPLETION_REQUEST_POLICY",
    "IMAGE_SOURCE_RETRIES",
    "IMAGE_SOURCE_RETRY_DELAY_SECONDS",
    "IMAGE_SOURCE_TIMEOUT_SECONDS",
    "MAX_CONCURRENT_IMAGE_RESOLUTIONS",
    "MAX_RESOLVED_IMAGE_BYTES",
    "MAX_STREAM_IDLE_TIMEOUT_SECONDS",
    "STRUCTURED_OUTPUT_INSTRUCTION",
    "CompletionRequestPolicy",
    "approximate_tokens",
    "compaction_reasoning",
    "compaction_reasoning_limit_tokens",
    "estimate_input_tokens",
    "is_standalone_compaction",
    "shape_completion_request",
]
