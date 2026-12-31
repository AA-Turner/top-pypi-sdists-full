"""Shared HTTP/SSE/retry helpers for streaming completion adapters.

Provider-agnostic plumbing reused by the adapters and for the retry
machinery.
"""

import asyncio
import socket
import ssl
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import cache
from http import HTTPStatus
from typing import Any, Literal, NoReturn, cast

import httpx
from pydantic import JsonValue, ValidationError
from tenacity import (
    AsyncRetrying,
    RetryCallState,
    retry_if_exception,
    wait_exponential,
    wait_random,
)

from ....core.protocol import ReasoningRedactedContent
from ....session_values import POSITIVE_FINITE_SECONDS_ADAPTER, bounded_wait_seconds
from ...content import embedded_file_label
from ...errors import exception_chain
from ...http import parse_retry_after
from ...logging import get_logger
from .._httpx import httpx2
from ..first_output import active_stream_guard
from ..image_refusal import ImageRefusal, classify_image_refusal
from ..models import (
    ABORTED_REPLY_REASON,
    PROVIDER_STATUS_KINDS,
    CompletionAssistantMessage,
    CompletionAssistantToolCallPart,
    CompletionAudioContentPart,
    CompletionEmbeddedResourceContentPart,
    CompletionError,
    CompletionFailure,
    CompletionFailureKind,
    CompletionImageContentPart,
    CompletionMessage,
    CompletionMessageContent,
    CompletionMessageContentPart,
    CompletionReasoningPart,
    CompletionResourceLinkContentPart,
    CompletionTextContentPart,
    CompletionUsage,
    UnsupportedCompletionRequestError,
)
from ..profile import MissingUsageError, WireFormat, is_context_overflow, read_usage
from ..profile.stream_guard import StreamStalledError, read_timeout_seconds
from ..profile.types import MAXIMUM_IMAGE_LIMIT
from ..retry import (
    RETRY_STOPPED_BY,
    RetryConfig,
    RetryStopReason,
    StreamOpenRetryExhaustedError,
    provider_error_detail,
    provider_failure_message,
)
from ..retry_notices import active_retry_notices, retry_notice
from ..sleep import SleepEpoch, active_sleep_epoch, retry_backoff_seconds
from ..structured_output import response_format_output_type
from .stream_normalization import PROVIDER_CALL_META_KEYS

logger = get_logger(__name__)


def output_type(response_format: Mapping[str, object] | None) -> str | None:
    """Name the output format a request's response_format asks for."""
    return response_format_output_type(response_format)


# Twin: mistralai_vibe_local_harness.vibe.adapters._provider_failure._RETRYABLE_STATUSES
# holds the same statuses; a parity test keeps both equal. 409 and 425 ask for another
# attempt, 500 is often a transient upstream fault, 520 is an edge proxy that could not
# relay the origin's answer, and 529 is Anthropic's overload.
RETRYABLE_STATUS_CODES = frozenset({408, 409, 425, 429, 500, 502, 503, 504, 520, 529})
# The names of a temporary failure in an error event inside a stream. Servers that speak the
# OpenAI wire name a rate limit `rate_limited` or by its HTTP status, as a number or a string.
RETRYABLE_PROVIDER_ERROR_CODES = frozenset(
    {
        "overloaded",
        "overloaded_error",
        "rate_limit_error",
        "rate_limit_exceeded",
        "rate_limited",
        "server_error",
        "429",
    }
)


# Timeouts (connect, read, write, pool), network errors (connect, read, write,
# close), protocol errors and TLS faults, as in the Vibe local Runtime. A TLS
# fault while the body streams arrives as a bare ``ssl.SSLError``.
_RETRYABLE_TRANSPORT_ERRORS: tuple[type[BaseException], ...] = (
    *(
        error
        for http in (httpx, httpx2)
        for error in (http.TimeoutException, http.NetworkError, http.RemoteProtocolError)
    ),
    ssl.SSLError,
)

# The HTTP read timeouts that end an open stream as a stall.
READ_TIMEOUT_ERRORS = (httpx.ReadTimeout, httpx2.ReadTimeout)

_RETRY_AFTER_MIN_SECONDS = 0.5
# Reasoning metadata key that marks an Anthropic `redacted_thinking` block: opaque data
# that only Anthropic can read. Anthropic sends it back unchanged; other providers leave
# the part out, since it has nothing they could show the model.
ANTHROPIC_REDACTED_THINKING_META_KEY = "anthropic_redacted_thinking"


class StreamHTTPError(RuntimeError):
    """Base error for a non-success HTTP response from a streaming LLM API."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        body: str,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self.body = body
        self.headers = httpx.Headers(headers)
        super().__init__(message)


class ProviderStreamError(RuntimeError):
    """A protocol-level error record returned inside a successful provider stream."""

    def __init__(
        self,
        message: str,
        *,
        retryable: bool = False,
        usage: CompletionUsage | None = None,
        reason: str | None = None,
    ) -> None:
        self.retryable = retryable
        self.usage = usage
        self.reason = reason
        super().__init__(message)


# The finish reason with which the Mistral API, and OpenAI-compatible servers, say they
# stopped a generation part way, as when the model keeps repeating itself: the reply is not
# one the model finished, and a tool call in it can be cut off.
ABORTED_FINISH_REASON = "error"


def aborted_reply_error(stream: str, usage: CompletionUsage | None) -> ProviderStreamError:
    """The error of a reply that ended with `ABORTED_FINISH_REASON`. The request was accepted,
    so a resampled reply can succeed; the tokens the aborted reply consumed still count."""
    return ProviderStreamError(
        f"{stream} stream error (aborted): the API stopped the reply part way",
        retryable=True,
        usage=usage,
        reason=ABORTED_REPLY_REASON,
    )


# What the adapters map through `completion_error_from_provider_error`. A TLS fault while
# the body streams arrives as a bare ``ssl.SSLError``, outside httpx's hierarchy. The
# Mistral adapter catches only the transport ones, since its SDK raises its own HTTP
# errors. Each tuple type names every class so that `except` narrows to the exact union.
type ProviderError = (
    StreamHTTPError
    | ProviderStreamError
    | httpx.TransportError
    | httpx2.TransportError
    | ssl.SSLError
)
TRANSPORT_ERRORS: tuple[
    type[httpx.TransportError], type[httpx2.TransportError], type[ssl.SSLError]
] = (
    httpx.TransportError,
    httpx2.TransportError,
    ssl.SSLError,
)
PROVIDER_ERRORS: tuple[
    type[StreamHTTPError],
    type[ProviderStreamError],
    type[httpx.TransportError],
    type[httpx2.TransportError],
    type[ssl.SSLError],
] = (
    StreamHTTPError,
    ProviderStreamError,
    *TRANSPORT_ERRORS,
)


def require_text_content(provider: str, content: object) -> str | None:
    """Return text content or reject multimodal input unsupported by a provider."""

    if isinstance(content, list):
        raise UnsupportedCompletionRequestError(
            f"{provider} does not support multimodal message content"
        )
    if content is None or isinstance(content, str):
        return content
    raise TypeError(f"invalid provider-neutral message content: {content!r}")


# TODO: a model may call the tool again for an image it reads
# as a bare `[Image]`; the MCP hosts' `unreadable_content_note` tells it a new call cannot help.
IMAGE_TEXT_PLACEHOLDER = "[Image]"


def text_only_tool_result_content(content: CompletionMessageContent | None) -> str | None:
    """Return a tool result as text, read as a model without image input reads it.

    For wires whose tool results take text only: an image becomes `[Image]`, an embedded image
    `[Image]` and its link text, and other resources and links their text placeholders, so
    the Turn goes on rather than failing on one tool result.
    """
    if not isinstance(content, list):
        return content
    text_parts = [
        CompletionTextContentPart(text=IMAGE_TEXT_PLACEHOLDER)
        if isinstance(part, CompletionImageContentPart)
        else _embedded_image_blob_as_text(part)
        for part in content
    ]
    text = resource_link_text_fallback(text_parts)
    if isinstance(text, list):
        return _join_fallback_text(
            [part.text for part in text if isinstance(part, CompletionTextContentPart)]
        )
    return text


def _embedded_image_blob_as_text(
    part: CompletionMessageContentPart,
) -> CompletionMessageContentPart:
    """`[Image]` and its link text for an embedded image Core did not turn into an image."""
    if (
        isinstance(part, CompletionEmbeddedResourceContentPart)
        and part.blob is not None
        and (part.mime_type or "").startswith("image/")
    ):
        return CompletionTextContentPart(text=f"{IMAGE_TEXT_PLACEHOLDER} [resource: {part.uri}]")
    return part


type TextOrImagePart = CompletionTextContentPart | CompletionImageContentPart


def tool_result_content(
    provider: str, content: CompletionMessageContent | None, *, images: bool
) -> str | list[TextOrImagePart] | None:
    """Return a tool result for a wire whose tool message takes text, and images when `images`.

    A result without an image stays a plain string. With `images` off, it reads as
    `text_only_tool_result_content` gives it. Other parts read the same either way.
    """
    if not images or not isinstance(content, list):
        return text_only_tool_result_content(content)
    if not any(isinstance(part, CompletionImageContentPart) for part in content):
        return text_only_tool_result_content(content)
    return require_text_or_image_content(
        provider, [_embedded_image_blob_as_text(part) for part in content]
    )


def require_text_or_image_content(
    provider: str, content: CompletionMessageContent | None
) -> str | list[TextOrImagePart] | None:
    """Return text, or text and image parts, for a provider that takes images.

    Resource links become their text placeholders; audio and any other part
    the provider cannot take is rejected rather than dropped.
    """
    content = resource_link_text_fallback(content)
    if not isinstance(content, list):
        return content
    parts: list[TextOrImagePart] = []
    for part in content:
        if not isinstance(part, CompletionTextContentPart | CompletionImageContentPart):
            raise UnsupportedCompletionRequestError(
                f"{provider} does not support {part.type} message content"
            )
        parts.append(part)
    return parts


def split_base64_data_uri(url: str) -> tuple[str, str] | None:
    """Return ``(media_type, data)`` for a base64 data URI, or ``None`` for any other URL."""
    if not url.startswith("data:"):
        return None
    prefix, separator, data = url.partition(";base64,")
    if not separator:
        return None
    return prefix.removeprefix("data:"), data


def resource_link_text_fallback(
    content: CompletionMessageContent | None,
) -> CompletionMessageContent | None:
    """Keep links as markers and deliver explicitly embedded text."""
    if not isinstance(content, list):
        return content
    if any(isinstance(part, CompletionAudioContentPart) for part in content):
        raise UnsupportedCompletionRequestError("provider does not support audio message content")
    if not any(
        isinstance(part, CompletionResourceLinkContentPart | CompletionEmbeddedResourceContentPart)
        for part in content
    ):
        return content

    existing_markers = resource_link_markers_present_in_text(content)
    fallback: list[CompletionMessageContentPart] = []
    for part in content:
        if isinstance(part, CompletionResourceLinkContentPart):
            if resource_link_text_marker(part) not in existing_markers:
                fallback.append(CompletionTextContentPart(text=resource_link_text(part)))
            continue
        if isinstance(part, CompletionEmbeddedResourceContentPart):
            if part.text is not None:
                fallback.append(
                    CompletionTextContentPart(
                        text=f"File: {embedded_file_label(part.uri)}\n--- BEGIN FILE CONTENT ---\n"
                        f"{part.text}\n--- END FILE CONTENT ---"
                    )
                )
            else:
                # Core already projects supported embedded image blobs into native images
                # before budgeting and delivery; remaining blobs stay references.
                fallback.append(CompletionTextContentPart(text=f"[resource: {part.uri}]"))
            continue
        fallback.append(part)
    if all(isinstance(part, CompletionTextContentPart) for part in fallback):
        return _join_fallback_text(
            [part.text for part in fallback if isinstance(part, CompletionTextContentPart)]
        )
    return fallback


def _join_fallback_text(parts: Sequence[str]) -> str:
    """Join fallback text without inserting a second newline at an existing boundary."""
    if not parts:
        return ""
    joined = parts[0]
    for part in parts[1:]:
        if not joined.endswith("\n") and not part.startswith("\n"):
            joined += "\n"
        joined += part
    return joined


def resource_link_text(part: CompletionResourceLinkContentPart) -> str:
    """Return the text a model reads for one resource link: its marker, then what the link says
    about the resource, since a model may have no way to open the URI."""
    metadata = part.metadata
    details = [
        f"{label}: {value}"
        for label, value in (
            ("name", None if metadata.name == part.uri else metadata.name),
            ("title", metadata.title),
            ("description", metadata.description),
            ("media type", metadata.mime_type),
            ("size", None if metadata.size is None else f"{metadata.size} bytes"),
        )
        if value
    ]
    marker = resource_link_text_marker(part)
    return f"{marker} ({'; '.join(details)})" if details else marker


def resource_link_text_marker(part: CompletionResourceLinkContentPart) -> str:
    """Return the marker that names one resource link in text, as a prompt may already hold it."""
    return f"[resource: {part.uri}]"


def resource_link_markers_present_in_text(parts: Sequence[object]) -> set[str]:
    """Return resource markers already present in text parts."""
    resource_markers = {
        resource_link_text_marker(part)
        for part in parts
        if isinstance(part, CompletionResourceLinkContentPart)
    }
    return {
        marker
        for marker in resource_markers
        if any(
            isinstance(part, CompletionTextContentPart) and marker in part.text for part in parts
        )
    }


def is_redacted_reasoning(part: CompletionReasoningPart) -> bool:
    """Whether the part holds redacted reasoning data and nothing else."""
    return all(isinstance(item, ReasoningRedactedContent) for item in part.content)


def is_anthropic_redacted_reasoning(part: CompletionReasoningPart) -> bool:
    """Whether the part holds Anthropic `redacted_thinking` data and nothing else."""
    return (
        part.meta is not None
        and part.meta.get(ANTHROPIC_REDACTED_THINKING_META_KEY) is True
        and is_redacted_reasoning(part)
    )


def provider_call_ids(messages: Sequence[CompletionMessage], key: str) -> dict[str, str]:
    """The ID a provider gave each tool call of `messages`, by the call's Session ID.

    `key` names the provider's wire format (see `provider_events_to_completion_stream`). A call
    from another provider, or a call that reached the provider without an ID, is not listed: it
    goes to the provider with its Session ID.
    """

    ids: dict[str, str] = {}
    for message in messages:
        if not isinstance(message, CompletionAssistantMessage):
            continue
        for part in message.content:
            if isinstance(part, CompletionAssistantToolCallPart) and part.meta is not None:
                provider_id = part.meta.get(key)
                if isinstance(provider_id, str):
                    ids[part.id] = provider_id
    return ids


def wire_tool_call_id(call_id: str, ids: Mapping[str, str]) -> str:
    """The ID to send a provider for the call `call_id`: its own, else the Session's."""

    return ids.get(call_id, call_id)


def require_only_provider_call_meta(provider: str, part: CompletionAssistantToolCallPart) -> None:
    """Reject tool-call metadata other than what providers keep on the call for themselves."""

    if part.meta is not None and not part.meta.keys() <= PROVIDER_CALL_META_KEYS:
        raise UnsupportedCompletionRequestError(
            f"{provider} cannot replay tool-call continuation metadata"
        )


type VisibleRun = list[CompletionMessageContentPart]
"""Visible parts the model wrote one after the other, with no reasoning or tool call between."""

type AssistantSegment = CompletionReasoningPart | CompletionAssistantToolCallPart | VisibleRun


def split_assistant_message_without_reasoning(
    provider: str,
    message: CompletionAssistantMessage,
) -> tuple[CompletionMessageContent | None, list[CompletionAssistantToolCallPart]]:
    """Separate visible content and tool calls, for a wire that keeps no order between them.

    Visible parts keep their order, also when a tool call sits between them: a wire
    with a content field and a tool-call field has no order between the two, and a
    provider on such a wire can stream text after a tool call. Earlier reasoning is
    left out: these wires take no reasoning input, and the reasoning may come from
    another model the Session ran on before. An ordered wire (Anthropic content blocks,
    OpenAI Responses items) walks `assistant_message_segments` instead.
    """

    segments = assistant_message_segments(provider, message)
    tool_calls = [
        segment for segment in segments if isinstance(segment, CompletionAssistantToolCallPart)
    ]
    return segments_content(segments), tool_calls


def assistant_message_segments(
    provider: str,
    message: CompletionAssistantMessage,
) -> list[AssistantSegment]:
    """Reasoning parts, tool calls and runs of visible parts, in message order.

    A run ends at a reasoning part or a tool call, so an ordered wire can send each
    part where the model wrote it. A run is never empty.
    """

    segments: list[AssistantSegment] = []
    for part in message.content:
        if isinstance(part, CompletionReasoningPart):
            segments.append(part)
            continue
        if isinstance(part, CompletionAssistantToolCallPart):
            require_only_provider_call_meta(provider, part)
            segments.append(part)
            continue
        if isinstance(part, CompletionAudioContentPart):
            raise UnsupportedCompletionRequestError(
                f"{provider} does not support audio message content"
            )
        if isinstance(part, CompletionEmbeddedResourceContentPart):
            raise UnsupportedCompletionRequestError(
                f"{provider} does not support embedded resource message content"
            )
        if segments and isinstance(segments[-1], list):
            segments[-1].append(part)
        else:
            segments.append([part])
    return segments


def segments_content(segments: Sequence[AssistantSegment]) -> CompletionMessageContent | None:
    """The message content of the visible runs among `segments`, joined in order.

    Reasoning parts and tool calls are left out.
    """

    return _visible_content(
        [part for segment in segments if isinstance(segment, list) for part in segment]
    )


def _visible_content(
    parts: Sequence[CompletionMessageContentPart],
) -> CompletionMessageContent | None:
    """The message content of visible parts: one string when all of them are text."""

    if not parts:
        return None
    if all(isinstance(part, CompletionTextContentPart) for part in parts):
        return "\n".join(part.text for part in parts if isinstance(part, CompletionTextContentPart))
    return resource_link_text_fallback(list(parts))


def is_retryable_httpx_error(exc: BaseException) -> bool:
    """Return whether a transport-level httpx or httpx2 failure is safe to retry.

    A rejected certificate fails every attempt the same way, so it is not
    retried, even when HTTPX wraps it in a ``ConnectError``. Any other TLS
    fault is.
    """
    if _rejected_certificate(exc):
        return False
    return isinstance(exc, _RETRYABLE_TRANSPORT_ERRORS)


def _rejected_certificate(exc: BaseException) -> bool:
    return any(isinstance(cause, ssl.SSLCertVerificationError) for cause in exception_chain(exc))


def is_retryable_provider_error_code(code: object) -> bool:
    """Return whether a provider stream error code identifies a transient failure.

    A code is a name or an HTTP status, as a string or a number.
    """
    return code is not None and str(code) in RETRYABLE_PROVIDER_ERROR_CODES


def provider_stream_error(stream: str, error: object) -> ProviderStreamError:
    """The error of an error event inside a provider's stream, read from its body.

    The body names the failure by its `code`, else its `type`. The failure is retryable when
    `is_retryable_provider_error_code` accepts that name: a rate limit's 429 status is one, other
    statuses are not. A body that is not an object names none.
    """
    body: Mapping[str, object] = (
        cast(Mapping[str, object], error) if isinstance(error, Mapping) else {"message": error}
    )
    name = body.get("code") or body.get("type") or "unknown_error"
    message = body.get("message") or "Unknown streaming error"
    return ProviderStreamError(
        f"{stream} stream error ({name}): {message}",
        retryable=is_retryable_provider_error_code(name),
    )


def is_retryable_stream_error(exc: BaseException) -> bool:
    """Return whether an LLM call failure looks transient and safe to retry."""
    if is_retryable_httpx_error(exc):
        return True
    if isinstance(exc, ProviderStreamError):
        return exc.retryable
    return isinstance(exc, StreamHTTPError) and exc.status_code in RETRYABLE_STATUS_CODES


def failure_kind_for_status(status_code: int | None) -> CompletionFailureKind:
    """Classify an HTTP provider failure; 402 means billing refused the request."""
    if status_code == HTTPStatus.PAYMENT_REQUIRED:
        return "billing_denied"
    return "provider"


# The wordings of a provider that refuses the structured-output format of a request, in lower
# case: Anthropic names its field, OpenAI names its field or gives its error code, Mistral says so.
OUTPUT_FORMAT_REFUSAL_MARKERS: tuple[str, ...] = (
    "output_config.format",
    "invalid schema for response_format",
    "invalid_json_schema",
    "invalid structured output",
)

_OUTPUT_FORMAT_REFUSAL_STATUSES = frozenset({400, 422})


def is_output_format_refusal(status_code: int | None, body: str | None) -> bool:
    """Say whether a failed reply means the provider refused the request's output format.

    Anthropic refuses a recursive schema, for example: "output_config.format.schema: Invalid
    schema: Circular reference detected in schema definitions". ``status_code`` is None for an
    error event inside a stream.
    """
    if body is None or (
        status_code is not None and status_code not in _OUTPUT_FORMAT_REFUSAL_STATUSES
    ):
        return False
    text = body.lower()
    return any(marker in text for marker in OUTPUT_FORMAT_REFUSAL_MARKERS)


def failure_kind(status_code: int | None, body: str | None) -> CompletionFailureKind:
    """Classify a provider failure.

    It recognises a prompt over the context window and a refused output format. ``status_code``
    is None for an error event inside a stream.
    """
    if is_context_overflow(status_code, body):
        return "context_overflow"
    if is_output_format_refusal(status_code, body):
        return "output_type_unsupported"
    return failure_kind_for_status(status_code)


def is_retryable_kind(kind: CompletionFailureKind) -> bool:
    """Whether a failure of this kind may be retried: the same request would fail the same way
    when the prompt overflows or the output format is refused."""
    return kind not in ("context_overflow", "output_type_unsupported")


def reply_usage(wire: WireFormat, raw_usage: object) -> CompletionUsage:
    """Read a reply's token usage through its format's table.

    A reply without its input or output count fails as a provider error; the
    optional counts (cache reads, cache writes, reasoning) are 0 when the reply
    leaves them out.
    """
    usage = _usage_mapping(raw_usage)
    try:
        counts = read_usage(wire, usage)
    except MissingUsageError as error:
        raise CompletionError(CompletionFailure(kind="provider", message=str(error))) from error
    return CompletionUsage(
        input_tokens=counts.input_tokens,
        output_tokens=counts.output_tokens,
        cache_read_tokens=counts.cached_input_tokens,
        cache_write_tokens=counts.cache_write_tokens,
        reasoning_tokens=counts.reasoning_tokens,
        total_tokens=_reported_total(usage),
    )


def early_usage(wire: WireFormat, raw_usage: object) -> CompletionUsage | None:
    """Read the usage a reply reports before it ends; None until it holds both counts.

    Unlike the final usage, an early report without its input or output count is not a
    provider error: the reply's end may still bring it. The output count and any reported
    total are left unset: before the reply ends the output count is a placeholder, so a
    provider total that included it would disagree with the kept counts.
    """
    try:
        usage = reply_usage(wire, raw_usage)
    except CompletionError as error:
        if isinstance(error.__cause__, MissingUsageError):
            return None
        raise
    return CompletionUsage(
        input_tokens=usage.input_tokens,
        cache_read_tokens=usage.cache_read_tokens,
        cache_write_tokens=usage.cache_write_tokens,
        reasoning_tokens=usage.reasoning_tokens,
    )


def _usage_mapping(raw_usage: object) -> Mapping[str, object] | None:
    if raw_usage is None or isinstance(raw_usage, Mapping):
        return raw_usage  # pyright: ignore[reportUnknownVariableType]
    dump = getattr(raw_usage, "model_dump", None)
    if callable(dump):
        dumped = dump()
        if isinstance(dumped, Mapping):
            return dumped  # pyright: ignore[reportUnknownVariableType]
    raise TypeError(f"unreadable provider usage: {type(raw_usage).__name__}")


def _reported_total(usage: Mapping[str, object] | None) -> int | None:
    """The provider's own total, or ``None`` when it sent none."""
    total = None if usage is None else usage.get("total_tokens")
    if isinstance(total, bool) or not isinstance(total, int) or total < 0:
        return None
    return total


_MISTRAL_INVALID_ARGS_TYPE = "invalid_request_invalid_args"


def refused_image_limit(refusal: ImageRefusal | None) -> int | None:
    """The image limit the Mistral API names when it refuses too many images, else `None`.

    Only the Mistral API's own count refusal gives it: an HTTP 400 with the type
    `invalid_request_invalid_args` and the sentence "Total number of images exceeds the maximum
    allowed of {limit}.", which `classify_image_refusal` reads as a `count` refusal. A count
    refusal from another provider, or from the Mistral API behind a LiteLLM proxy, lowers
    nothing, and neither does a `count_unparsed` one.
    """
    # shortcut: the limit is parsed from the English message; the API has no typed field for it.
    # A reworded message parses to nothing and lowers no limit.
    if (
        refusal is None
        or refusal.kind != "count"
        or refusal.http_status != 400
        or refusal.upstream is not None
        or refusal.provider_error_type != _MISTRAL_INVALID_ARGS_TYPE
        or refusal.limit is None
    ):
        return None
    # Core reads the limit as a u32, and a limit of 0 would refuse every image.
    return refusal.limit if 0 < refusal.limit <= MAXIMUM_IMAGE_LIMIT else None


def completion_error_from_provider_error(
    error: ProviderError,
    *,
    model: str,
    route_origin: str | None = None,
) -> CompletionError | StreamStalledError:
    """Convert one expected provider failure to the Runtime completion error contract.

    A read timeout in an open stream is a stall, which the host retries once. An HTTP 400, 413
    or 422 also carries what it says about the request's images, for the logs; `route_origin`
    is the scheme, host and port the request went to.
    """
    if isinstance(error, READ_TIMEOUT_ERRORS):
        return read_timeout_stall()
    status_code = error.status_code if isinstance(error, StreamHTTPError) else None
    body: str | None = None
    if isinstance(error, StreamHTTPError):
        body = error.body
    elif isinstance(error, ProviderStreamError):
        body = str(error)
    kind = failure_kind(status_code, body)
    detail = transport_error_detail(error) if body is None else provider_error_detail(body)
    refusal = classify_image_refusal(status_code, body, route_origin=route_origin)
    return CompletionError(
        CompletionFailure(
            kind=kind,
            message=provider_failure_message(model, status_code, detail),
            retryable=is_retryable_kind(kind) and is_retryable_stream_error(error),
            status_code=status_code if kind in PROVIDER_STATUS_KINDS else None,
            details=(
                {"reason": error.reason}
                if isinstance(error, ProviderStreamError) and error.reason is not None
                else None
            ),
            image_limit=refused_image_limit(refusal),
            image_refusal=refusal,
        ),
        usage=error.usage if isinstance(error, ProviderStreamError) else None,
    )


def stream_read_timeout_seconds() -> float:
    """Return the HTTP read timeout, above the limits of the active stream guard, and at most
    10^9 seconds (`bounded_wait_seconds`)."""
    guard = active_stream_guard.get()
    return bounded_wait_seconds(
        read_timeout_seconds() if guard is None else guard.read_timeout_seconds
    )


def stream_http_timeout(timeout: float) -> httpx.Timeout:
    """Return a stream request's HTTP timeouts: `timeout`, with the read above the guard."""
    return httpx.Timeout(timeout, read=stream_read_timeout_seconds())


def bounded_wait_from_timeout(value: float, *, name: str) -> float:
    """The wait a provider's timeout ``value`` asks for, bounded with `bounded_wait_seconds`."""
    try:
        return bounded_wait_seconds(POSITIVE_FINITE_SECONDS_ADAPTER.validate_python(value))
    except ValidationError as error:
        raise ValueError(f"{name} must be a finite number greater than 0") from error


def read_timeout_stall() -> StreamStalledError:
    """Return the stall for an HTTP read timeout, under the active stream guard."""
    guard = active_stream_guard.get()
    if guard is None:
        return StreamStalledError("read_timeout", read_timeout_seconds())
    return guard.read_timeout_stall()


def body_error_detail(exc: BaseException) -> str | None:
    """The provider's explanation in the error's response body, if it has a body."""
    body = getattr(exc, "body", None)
    return provider_error_detail(body) if isinstance(body, str) else None


def transport_error_detail(error: BaseException) -> str | None:
    """Name a connection, timeout or TLS fault for the failure message; `None` for any other.

    It gives the class name, as the retry notice does, and the cause of a connection error
    when it is a known one, in fixed wording: the error's text can quote the request, such as
    a refused header value.
    """
    if not isinstance(error, TRANSPORT_ERRORS):
        return None
    category, error_type = retry_notice(error)
    if category == "timed_out":
        return f"timed out ({error_type})"
    return f"{_connection_cause(error) or 'connection error'} ({error_type})"


# The causes of a connection error that tell a stopped server from a wrong host or endpoint.
_CONNECTION_CAUSES: tuple[tuple[type[BaseException], str], ...] = (
    (ConnectionRefusedError, "connection refused"),
    (socket.gaierror, "host name not resolved"),
)


def _connection_cause(error: BaseException) -> str | None:
    """The known cause in `error`'s chain, or `None`.

    A host with several addresses, such as localhost, fails with a group of one error per
    address. The addresses with a known cause must agree; the others, such as an IPv6
    address on a machine without IPv6, say nothing about the server.
    """
    for cause in exception_chain(error):
        if isinstance(cause, BaseExceptionGroup):
            causes = {name for inner in cause.exceptions if (name := _known_cause(inner))}
            return causes.pop() if len(causes) == 1 else None
        if name := _known_cause(cause):
            return name
    return None


def _known_cause(error: BaseException) -> str | None:
    for cause_type, name in _CONNECTION_CAUSES:
        if isinstance(error, cause_type):
            return name
    return None


def build_stream_open_retrying(
    *,
    config: RetryConfig,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    retry: Callable[[BaseException], bool] = is_retryable_stream_error,
    log_event: str = "stream_retry",
    status_of: Callable[[BaseException], int | None] = lambda exc: getattr(
        exc, "status_code", None
    ),
    details_of: Callable[[BaseException], JsonValue] = lambda _exc: None,
    detail_of: Callable[[BaseException], str | None] = body_error_detail,
    model: str | None = None,
) -> AsyncRetrying:
    """Build the retry policy for initial stream acquisition.

    This only wraps the initial request that opens the streaming response.
    Once bytes have started flowing, retrying would risk duplicating already
    emitted downstream chunks. Each attempt restarts the active stream guard's
    first-output wait, and each retry sleep holds the guard and is announced to
    the active retry notices. `details_of` reads the failure details of the last
    attempt, which the exhausted error keeps, and `detail_of` the provider's
    explanation of it for the message.
    """

    sleeps = active_sleep_epoch() or SleepEpoch()
    seen_sleeps = sleeps.observe()
    first_attempt = 1
    stop_reason: RetryStopReason | None = None
    backoff_wait = wait_exponential(
        multiplier=config.base_backoff_seconds, max=config.max_backoff_seconds
    )
    jitter_wait = wait_random(0, config.max_jitter_seconds)

    def wait(retry_state: RetryCallState) -> float:
        # Tenacity runs `wait` before `stop`: a sleep this failure shows must open the window now.
        sleeps.observe()
        retry_after = _retry_after_seconds(retry_state, config, now=now)
        if retry_after is not None:
            delay = retry_after
        elif sleeps.wake_window_seconds_left() > 0:
            # After a sleep the backoff is the local runtime's, which keeps a provider in
            # trouble from being asked every few seconds by every laptop that just woke.
            delay = retry_backoff_seconds(sleeps.count_retry_in_window())
        else:
            delay = backoff_wait(retry_state)
        return delay + jitter_wait(retry_state)

    def start_attempt(retry_state: RetryCallState) -> None:
        guard = active_stream_guard.get()
        if guard is not None:
            guard.expect_first_output()

    async def before_sleep(retry_state: RetryCallState) -> None:
        guard = active_stream_guard.get()
        if guard is not None:
            guard.hold(retry_after_seconds=_retry_after_seconds(retry_state, config, now=now))
        if retry_state.outcome is None:
            return
        exc = retry_state.outcome.exception()
        if exc is None:
            return
        backoff_seconds = retry_state.upcoming_sleep
        notices = active_retry_notices()
        if notices is not None:
            category, detail = retry_notice(exc, status_of(exc))
            # Tenacity sleeps `upcoming_sleep` once this returns: the time spent reporting
            # comes off it, so the retry starts at the time the notice shows.
            retry_state.upcoming_sleep = await notices.announce(
                category=category, detail=detail, delay_seconds=retry_state.upcoming_sleep
            )
        logger.warning(
            log_event,
            attempt=retry_state.attempt_number,
            # The planned backoff; the sleep left after the notice is `remaining_sleep_seconds`.
            sleep_seconds=backoff_seconds,
            remaining_sleep_seconds=retry_state.upcoming_sleep,
            # Tenacity has already added this sleep to `idle_for`.
            total_wait_seconds=retry_state.idle_for,
            retry_after_seconds=_retry_after_seconds(retry_state, config, now=now),
            error_type=type(exc).__name__,
            status_code=status_of(exc),
            retryable=retry(exc),
        )

    def raise_exhausted(retry_state: RetryCallState) -> NoReturn:
        exc = retry_state.outcome.exception() if retry_state.outcome else None
        if exc is None:
            raise RuntimeError("retry loop exhausted without an exception")
        logger.warning(
            "stream_open_retry_exhausted",
            provider_event=log_event,
            attempt=retry_state.attempt_number,
            waited_seconds=retry_state.idle_for,
            stop_reason=stop_reason,
            error_type=type(exc).__name__,
            status_code=status_of(exc),
        )
        details = details_of(exc)
        retry_after = _retry_after_seconds(retry_state, config, now=now)
        if retry_after is not None:
            details = _with_detail(details, "retry_after_seconds", retry_after)
        if stop_reason is RetryStopReason.MAX_TOTAL_WAIT:
            details = _with_detail(details, RETRY_STOPPED_BY, stop_reason)
        raise StreamOpenRetryExhaustedError(
            model=model,
            # Since the last sleep: the attempts that ran before it were given back.
            attempts=retry_state.attempt_number - first_attempt + 1,
            last_status_code=status_of(exc),
            last_wait_seconds=retry_state.upcoming_sleep,
            detail=detail_of(exc) or transport_error_detail(exc),
            details=details,
        ) from exc

    def find_stop_reason(retry_state: RetryCallState) -> RetryStopReason | None:
        # A sleep of the machine gives the attempts back: they count from the one it cut. A
        # wake that finds no network keeps retrying through the window that follows it, as the
        # local runtime does within its budget: a retry whose wait, jitter included, would end
        # after the window is not made.
        nonlocal seen_sleeps, first_attempt
        if (now_sleeps := sleeps.observe()) != seen_sleeps:
            seen_sleeps, first_attempt = now_sleeps, retry_state.attempt_number + 1
        if config.max_attempts <= 1:
            # A provider allowed one attempt keeps it: a sleep gives retries back to a call that
            # has some.
            return RetryStopReason.MAX_ATTEMPTS
        attempts_spent = retry_state.attempt_number - first_attempt + 1 >= config.max_attempts
        window_seconds = sleeps.wake_window_seconds_left()
        # `upcoming_sleep` is the wait this retry would make, jitter included. A sleep gives the
        # attempts back, not the total wait. With the attempts spent and no wake window, that
        # wait is never taken, so it can't be what stopped the retries.
        if (
            config.max_total_wait_seconds is not None
            and (not attempts_spent or window_seconds > 0)
            and retry_state.idle_for + retry_state.upcoming_sleep > config.max_total_wait_seconds
        ):
            return RetryStopReason.MAX_TOTAL_WAIT
        if sleeps.wake_window_spent():
            return RetryStopReason.WAKE_WINDOW
        if window_seconds > 0:
            return (
                RetryStopReason.WAKE_WINDOW if retry_state.upcoming_sleep > window_seconds else None
            )
        if attempts_spent:
            return RetryStopReason.MAX_ATTEMPTS
        return None

    def stop(retry_state: RetryCallState) -> bool:
        nonlocal stop_reason
        stop_reason = find_stop_reason(retry_state)
        return stop_reason is not None

    return AsyncRetrying(
        stop=stop,
        wait=wait,
        retry=retry_if_exception(retry),
        before=start_attempt,
        before_sleep=before_sleep,
        retry_error_callback=raise_exhausted,
    )


def _with_detail(details: JsonValue, key: str, value: JsonValue) -> JsonValue:
    if details is None:
        return {key: value}
    if isinstance(details, dict):
        return {**details, key: value}
    return details


def _retry_after_seconds(
    retry_state: RetryCallState,
    config: RetryConfig,
    *,
    now: Callable[[], datetime],
) -> float | None:
    """Return the failed attempt's Retry-After delay, clamped to the configured bounds."""
    exc = retry_state.outcome.exception() if retry_state.outcome else None
    # `StreamHTTPError` and Mistral SDK errors both expose case-insensitive response
    # headers here.
    headers = getattr(exc, "headers", None)
    if not isinstance(headers, Mapping):
        return None
    delay = parse_retry_after(headers.get("retry-after"), now=now)
    if delay is None:
        return None
    return min(max(delay, _RETRY_AFTER_MIN_SECONDS), config.retry_after_max_wait_seconds)


async def iter_sse_data(response: httpx.Response) -> AsyncIterator[str]:
    """Yield parsed SSE ``data:`` payloads from an HTTP streaming response.

    Comment lines (``:``) and any non-``data:`` lines (such as Anthropic's
    ``event:`` lines) are ignored; multi-line ``data:`` payloads are joined and
    flushed on each blank-line event separator.
    """
    data_lines: list[str] = []

    async for line in response.aiter_lines():
        if not line:
            if data_lines:
                yield "\n".join(data_lines)
                data_lines = []
            continue
        if line.startswith(":"):
            continue
        if not line.startswith("data:"):
            continue

        data_lines.append(line[5:].lstrip())

    if data_lines:
        yield "\n".join(data_lines)


async def iter_ndjson_data(response: httpx.Response) -> AsyncIterator[str]:
    """Yield each record of a newline-delimited JSON streaming response.

    Each non-blank line is one record; blank lines between records are ignored.
    """
    async for line in response.aiter_lines():
        if line.strip():
            yield line


_NDJSON_MEDIA_TYPES = frozenset(
    {"application/x-ndjson", "application/ndjson", "application/jsonl", "application/x-jsonl"}
)


async def iter_stream_data(response: httpx.Response) -> AsyncIterator[str]:
    """Yield each record payload of a streamed response, SSE or newline-delimited JSON.

    The framing is independent of the provider's API: some gateways stream the
    same JSON records as NDJSON, one object per line with no ``data:`` prefix and
    no ``[DONE]`` record, even when asked for ``text/event-stream``. The
    response's ``Content-Type`` picks the framing; any other type is read as SSE.
    """
    media_type = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    records = iter_ndjson_data if media_type in _NDJSON_MEDIA_TYPES else iter_sse_data
    async for data in records(response):
        yield data


def _cancelling_count() -> int:
    task = asyncio.current_task()
    return 0 if task is None else task.cancelling()


@dataclass(slots=True)
class RecordedResponseClose:
    """Close error recorded while reading an HTTP response stream."""

    error: BaseException | None = None
    cancelling_before: int = field(default_factory=_cancelling_count)


async def _await_close(
    close: Callable[[], Awaitable[None]], recorded: RecordedResponseClose
) -> None:
    cancelling_before = min(recorded.cancelling_before, _cancelling_count())
    try:
        await close()
    except asyncio.CancelledError as error:
        if _cancelling_count() > cancelling_before:
            raise
        recorded.error = recorded.error or error
    except Exception as error:
        if _cancelling_count() > cancelling_before:
            raise asyncio.CancelledError from None
        recorded.error = recorded.error or error
    else:
        if _cancelling_count() > cancelling_before:
            raise asyncio.CancelledError from None


@cache
def _httpcore_exception_map(*, is_httpx2: bool) -> Mapping[type[Exception], type[Exception]]:
    try:
        if is_httpx2:
            import httpcore2 as core  # noqa: PLC0415

            http: Any = httpx2
        else:
            import httpcore as core  # noqa: PLC0415

            http = httpx
    except ImportError:
        return {}
    return {
        core.TimeoutException: http.TimeoutException,
        core.ConnectTimeout: http.ConnectTimeout,
        core.ReadTimeout: http.ReadTimeout,
        core.WriteTimeout: http.WriteTimeout,
        core.PoolTimeout: http.PoolTimeout,
        core.NetworkError: http.NetworkError,
        core.ConnectError: http.ConnectError,
        core.ReadError: http.ReadError,
        core.WriteError: http.WriteError,
        core.ProxyError: http.ProxyError,
        core.UnsupportedProtocol: http.UnsupportedProtocol,
        core.ProtocolError: http.ProtocolError,
        core.LocalProtocolError: http.LocalProtocolError,
        core.RemoteProtocolError: http.RemoteProtocolError,
    }


def _map_httpcore_exception(exc: Exception, *, is_httpx2: bool) -> BaseException | None:
    mapped_type: type[Exception] | None = None
    for from_exc, to_exc in _httpcore_exception_map(is_httpx2=is_httpx2).items():
        if isinstance(exc, from_exc) and (mapped_type is None or issubclass(to_exc, mapped_type)):
            mapped_type = to_exc
    if mapped_type is None or not issubclass(mapped_type, TRANSPORT_ERRORS):
        return None
    mapped = mapped_type(str(exc))
    mapped.__cause__ = exc
    return mapped


def _masked_stream_error(error: BaseException, *, is_httpx2: bool) -> BaseException | None:
    """Recover a primary stream error replaced by a close error during httpcore iteration."""
    seen: set[int] = {id(error)}
    cursor: BaseException | None = error.__cause__ if error.__cause__ is not None else error
    while cursor is not None:
        seen.add(id(cursor))
        context = cursor.__context__
        if (
            context is None
            or context is cursor.__cause__
            or (len(cursor.args) == 1 and cursor.args[0] is context)
            or id(context) in seen
        ):
            return None
        if isinstance(context, TRANSPORT_ERRORS) or (
            isinstance(context, asyncio.CancelledError) and _cancelling_count() > 0
        ):
            return context
        if (
            isinstance(context, Exception)
            and (mapped := _map_httpcore_exception(context, is_httpx2=is_httpx2)) is not None
        ):
            return mapped
        cursor = context
    return None


@cache
def _recording_close_stream_cls(base_stream: type[Any]) -> type[Any]:
    is_httpx2 = base_stream is not httpx.AsyncByteStream

    class _RecordingCloseStream(base_stream):  # type: ignore[valid-type, misc]
        def __init__(self, stream: Any, recorded: RecordedResponseClose) -> None:
            self._stream = stream
            self._recorded = recorded

        def __getattr__(self, name: str) -> Any:
            return getattr(self._stream, name)

        async def __aiter__(self) -> AsyncIterator[bytes]:
            cancelling_before = min(self._recorded.cancelling_before, _cancelling_count())
            try:
                async for chunk in self._stream:
                    yield chunk
            except (Exception, asyncio.CancelledError) as error:
                primary = _masked_stream_error(error, is_httpx2=is_httpx2)
                if primary is not None and not (
                    isinstance(error, asyncio.CancelledError)
                    and not isinstance(primary, asyncio.CancelledError)
                    and _cancelling_count() > cancelling_before
                ):
                    self._recorded.error = self._recorded.error or error
                    if isinstance(primary, asyncio.CancelledError):
                        self._recorded.cancelling_before = max(
                            self._recorded.cancelling_before, _cancelling_count()
                        )
                    raise primary from primary.__cause__
                if isinstance(error, asyncio.CancelledError):
                    self._recorded.cancelling_before = max(
                        self._recorded.cancelling_before, _cancelling_count()
                    )
                raise

        async def aclose(self) -> None:
            await _await_close(self._stream.aclose, self._recorded)

    return _RecordingCloseStream


def record_response_close_error(response: object) -> RecordedResponseClose:
    """Wrap ``response.stream`` so EOF or sentinel close errors record instead of masking data."""
    recorded = RecordedResponseClose()
    if not isinstance(response, httpx.Response | httpx2.Response) or response.is_closed:
        return recorded
    for http in (httpx, httpx2):
        if isinstance(response.stream, http.AsyncByteStream):
            response.stream = _recording_close_stream_cls(http.AsyncByteStream)(
                response.stream, recorded
            )
            break
    return recorded


type CloseFailureScope = Literal["provider_response", "model_stream"]

_CLOSE_FAILURE_MESSAGES: dict[tuple[CloseFailureScope, bool], str] = {
    ("provider_response", True): (
        "Provider response failed to close after the stream ended with an error"
    ),
    ("provider_response", False): (
        "Provider response failed to close after a completed stream; keeping the result"
    ),
    ("model_stream", True): (
        "Harness model stream failed to close after the attempt ended with an error"
    ),
    ("model_stream", False): (
        "Harness model stream failed to close after a completed call; the call keeps its result"
    ),
}

# Close failures (scope, whether an active error was kept, error type) already logged as a warning
# for the whole process, as for sinks: a provider whose close always fails would otherwise warn on
# every call.
_warned_close_failures: set[tuple[CloseFailureScope, bool, str]] = set()


def _log_close_failure(
    error: BaseException,
    *,
    scope: CloseFailureScope,
    keep_active_error: bool,
    deduplicate: bool,
    target_logger: Any = logger,
) -> None:
    error_type = type(error).__name__
    log = target_logger.warning
    if deduplicate:
        failure = (scope, keep_active_error, error_type)
        log = target_logger.debug if failure in _warned_close_failures else target_logger.warning
        _warned_close_failures.add(failure)
    # Leave out error text and traceback: transport and provider errors can quote content.
    log(_CLOSE_FAILURE_MESSAGES[(scope, keep_active_error)], error_type=error_type)


async def close_response_after_stream(
    target: httpx.Response | Callable[[], Awaitable[None]],
    *,
    recorded: RecordedResponseClose | None = None,
    completed: bool,
    active_error: BaseException | None = None,
) -> None:
    """Close ``target`` in a provider's ``finally`` block and handle any close error."""
    close_target = target if callable(target) else target.aclose
    state = recorded if recorded is not None else RecordedResponseClose()
    try:
        await _await_close(close_target, state)
    except asyncio.CancelledError:
        if isinstance(active_error, asyncio.CancelledError):
            return
        raise
    if state.error is None:
        return
    has_active_error = active_error is not None and not isinstance(active_error, GeneratorExit)
    if not completed and not has_active_error:
        raise state.error
    _log_close_failure(
        state.error,
        scope="provider_response",
        keep_active_error=has_active_error,
        deduplicate=True,
    )


@asynccontextmanager
async def aclosing_iter[T](it: AsyncIterator[T]) -> AsyncIterator[AsyncIterator[T]]:
    """Close ``it`` deterministically on exit when it defines ``aclose``."""
    try:
        yield it
    finally:
        aclose: Any = getattr(it, "aclose", None)
        if aclose is not None:
            await aclose()
