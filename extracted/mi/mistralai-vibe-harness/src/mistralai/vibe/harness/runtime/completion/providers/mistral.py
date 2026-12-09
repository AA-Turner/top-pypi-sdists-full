"""Mistral Chat Completions implementation of `CompletionProvider`.

The adapter maps provider-neutral requests to Mistral SDK values and maps the
streamed response back to the shared completion stream.
"""

import asyncio
import inspect
import json
import math
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from functools import partial
from typing import TYPE_CHECKING, Annotated, Any, ClassVar, Literal, Self

from mistralai.client.errors import MistralError, ResponseValidationError
from pydantic import BaseModel, Field, JsonValue, StringConstraints, TypeAdapter, ValidationError

from ....core import protocol as core_protocol
from ...http_pool import UNUSED_SYNC_HTTP_CLIENT, HttpTransportPool
from ...logging import get_logger
from ...model import RuntimeModel
from .._httpx import client_http
from ..credentials import (
    DEFAULT_CREDENTIAL_WAIT_S,
    CredentialWaitObserver,
    ProviderAuthRequired,
    ProviderCredentialProvider,
    ProviderCredentialSnapshot,
    resolve_credential,
)
from ..first_output import active_stream_guard
from ..model_facts import ModelFactSettings
from ..models import (
    PROVIDER_STATUS_KINDS,
    CompletionAssistantMessage,
    CompletionAssistantToolCallPart,
    CompletionAudioContentPart,
    CompletionEmbeddedResourceContentPart,
    CompletionError,
    CompletionFailure,
    CompletionImageContentPart,
    CompletionMessage,
    CompletionReasoningPart,
    CompletionRequest,
    CompletionRequestDescription,
    CompletionResourceLinkContentPart,
    CompletionSamplingParams,
    CompletionStreamItem,
    CompletionTextContentPart,
    CompletionToolMessage,
    UnsupportedCompletionRequestError,
)
from ..profile import (
    TEXT_AND_IMAGE,
    AdapterCapabilities,
    ReasoningSetting,
    ReasoningSupport,
    RequestReasoning,
    WireFormat,
    takes_reasoning_input,
    wire_reasoning,
)
from ..profile import finish_reason as map_finish_reason
from ..provider import DescribedCompletionProvider
from ..retry import RetryConfig, provider_error_detail, provider_failure_message
from . import utils
from .stream_normalization import (
    MISTRAL_CALL_ID_META_KEY,
    ProviderCompletionChunk,
    ProviderEvent,
    ProviderToolCallDelta,
    provider_events_to_completion_stream,
    response_identity_chunk,
)

if TYPE_CHECKING:
    from mistralai.client import Mistral

logger = get_logger(__name__)

# The SDK has no `stream_options` argument. Without `stream_tool_calls`, the API sends a tool
# call as one chunk once its arguments are complete, so a long call, such as a big file write,
# shows nothing until the model has written all of it.
_STREAM_OPTIONS = {"include_usage": True, "stream_tool_calls": True}
_CHAT_COMPLETIONS_PATH = "/v1/chat/completions"
# How long the host may take to hear that its credential was refused. The stream guard is
# held meanwhile, so without this limit a host that never answers would hold the call.
_REJECT_S = 5.0


class StreamToolCallsClient(client_http.AsyncClient):
    """Ask the API to stream tool calls on each streaming chat completion request.

    Built on the SDK's own HTTP library (httpx on mistralai 2.x, httpx2 on 3.x): the SDK's
    tracing wraps each response in one of its own, whose close refuses another library's
    stream. It rewrites the request in `send`, not in a custom transport: the client reads
    `HTTP(S)_PROXY` and `NO_PROXY` only when it builds its own transports.
    """

    async def send(self, request: client_http.Request, **kwargs: Any) -> client_http.Response:
        return await super().send(with_streamed_tool_calls(request), **kwargs)


def with_streamed_tool_calls(request: client_http.Request) -> client_http.Request:
    """`request` with `stream_options` set when it is a streaming chat completion POST."""

    if request.method != "POST" or not request.url.path.endswith(_CHAT_COMPLETIONS_PATH):
        return request
    try:
        body = json.loads(request.content)
    except (client_http.RequestNotRead, ValueError):
        # The option only shows tool calls sooner: a body it cannot read is sent as built.
        return request
    if not isinstance(body, dict) or body.get("stream") is not True:
        return request
    body["stream_options"] = _STREAM_OPTIONS
    headers = {
        name: value for name, value in request.headers.items() if name.lower() != "content-length"
    }
    return client_http.Request(
        request.method,
        request.url,
        headers=headers,
        content=json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode(),
        extensions=request.extensions,
    )


class MistralCompletionConfig(RuntimeModel, ModelFactSettings):
    """Serializable Mistral provider construction parameters."""

    # Sends image parts, maps `length` and `model_length` to a cut-off, reads usage chunks.
    adapter_capabilities: ClassVar[AdapterCapabilities] = AdapterCapabilities(
        wire=WireFormat.MISTRAL,
        input_modalities=TEXT_AND_IMAGE,
        reports_cutoff=True,
        reports_usage=True,
        structured_output=True,
        max_tokens_required=False,
    )

    type: Literal["mistral"] = "mistral"
    model: str = "mistral-small-latest"
    # None reads `MISTRAL_CLIENT_API_KEY`. It stays None on the wire so that a gateway can tell an
    # unset key from one the caller set, also after a JSON round trip. When the variable is unset
    # and `base_url` is Mistral's API, `MISTRAL_API_KEY` is read instead; another `base_url` never
    # receives it unless this field names it (`config.mistral_api_key_env_vars`).
    api_key_env_var: str | None = None
    base_url: Annotated[str, StringConstraints(strip_whitespace=True)] | None = None
    prompt_cache_key: str | None = None
    affinity_id: str | None = None
    # Asks the API to skip the enforced guardrails that the caller's organization may bypass.
    # The API decides: the header has no effect for an organization without that permission.
    # Omitted when off, so a worker on a harness that predates the field still accepts the config.
    bypass_guardrails: bool = Field(default=False, exclude_if=lambda value: value is False)
    # A standard setting (off, low, medium, high, xhigh, max) or the provider's own name.
    reasoning_effort: str | None = None
    api_timeout: Annotated[float | None, Field(gt=0)] = None
    # Core drops a reply cut off at max_tokens and asks again for a shorter one, up to the turn
    # policy's output_limit_retries (6 by default). Then a cut-off answer ends the turn with stop
    # reason "output_limit".
    max_tokens: Annotated[int | None, Field(gt=0)] = None
    temperature: Annotated[float | None, Field(ge=0, le=2)] = None
    top_p: Annotated[float | None, Field(ge=0, le=1)] = None
    response_format: dict[str, object] | None = None
    retry: RetryConfig = Field(default_factory=RetryConfig)

    def configured_reasoning(self) -> str | None:
        return self.reasoning_effort

    def pinned_max_tokens(self) -> int | None:
        return self.max_tokens

    @property
    def resolved_api_key_env_var(self) -> str:
        """The environment variable that holds the API key for this config."""

        return self.api_key_env_var or "MISTRAL_CLIENT_API_KEY"

    def with_gateway(self, *, base_url: str, api_key_env_var: str) -> Self:
        """Return a copy that sends completions to the gateway when this config names no endpoint.

        A config with its own `base_url` is returned unchanged, so the gateway credential never
        reaches another endpoint. An `api_key_env_var` that this config sets takes precedence
        over the gateway credential. The rule reads field values only, so a config restored
        from JSON gives the same result as the config that produced it.
        """

        if self.base_url is not None:
            return self
        return self.model_copy(
            update={
                "base_url": base_url,
                "api_key_env_var": self.api_key_env_var or api_key_env_var,
            }
        )


def _completion_messages_to_mistral_messages(
    messages: list[CompletionMessage],
    *,
    replay_reasoning: bool = True,
) -> list[dict[str, Any]]:
    dumped: list[dict[str, Any]] = []
    call_ids = utils.provider_call_ids(messages, MISTRAL_CALL_ID_META_KEY)
    for source in messages:
        if isinstance(source, CompletionAssistantMessage):
            dumped.append(
                _completion_assistant_message_to_mistral_message(
                    source, call_ids, replay_reasoning=replay_reasoning
                )
            )
        else:
            content = utils.resource_link_text_fallback(source.content)
            update: dict[str, Any] = {"content": content}
            if isinstance(source, CompletionToolMessage):
                update["tool_call_id"] = utils.wire_tool_call_id(source.tool_call_id, call_ids)
            dumped.append(source.model_copy(update=update).model_dump(exclude_none=True))
    for message in dumped:
        content = message.get("content")
        if not isinstance(content, list):
            continue
        for part in content:
            if not isinstance(part, dict) or part.get("type") != "image_url":
                continue
            image_url = part.get("image_url")
            if isinstance(image_url, dict) and isinstance(image_url.get("url"), str):
                part["image_url"] = image_url["url"]
    return dumped


def _completion_assistant_message_to_mistral_message(
    message: CompletionAssistantMessage,
    call_ids: dict[str, str],
    *,
    replay_reasoning: bool = True,
) -> dict[str, Any]:
    content: list[dict[str, Any]] = []
    tool_calls: list[dict[str, Any]] = []
    adjacent_reasoning: list[CompletionReasoningPart] = []
    existing_resource_markers = utils.resource_link_markers_present_in_text(message.content)

    def flush_reasoning() -> None:
        if adjacent_reasoning:
            if (chunk := _build_mistral_think_chunk(adjacent_reasoning)) is not None:
                content.append(chunk)
            adjacent_reasoning.clear()

    for part in message.content:
        if isinstance(part, CompletionReasoningPart):
            # Redacted reasoning is opaque data that only the model which wrote it can read.
            if replay_reasoning and not utils.is_redacted_reasoning(part):
                adjacent_reasoning.append(part)
            continue
        if isinstance(part, CompletionAssistantToolCallPart):
            # Tool calls go in their own field, which has no position in `content`: content
            # streamed after a tool call stays in `content`, in its order. The call still ends
            # the current reasoning group: the thinking blocks around it stay separate.
            utils.require_no_tool_call_continuation("Mistral", part)
            flush_reasoning()
            tool_calls.append(
                {
                    "id": utils.wire_tool_call_id(part.id, call_ids),
                    "type": "function",
                    "function": part.function.model_dump(),
                }
            )
            continue

        flush_reasoning()
        if isinstance(part, CompletionTextContentPart):
            content.append(part.model_dump())
        elif isinstance(part, CompletionImageContentPart):
            content.append(
                {
                    "type": "image_url",
                    "image_url": part.image_url.url,
                }
            )
        elif isinstance(part, CompletionAudioContentPart):
            raise UnsupportedCompletionRequestError(
                "Mistral Chat Completions does not support audio message content"
            )
        elif isinstance(part, CompletionEmbeddedResourceContentPart):
            raise UnsupportedCompletionRequestError(
                "Mistral Chat Completions does not support embedded resource message content"
            )
        elif isinstance(part, CompletionResourceLinkContentPart):
            if utils.resource_link_text_marker(part) not in existing_resource_markers:
                content.append({"type": "text", "text": utils.resource_link_text(part)})
        else:
            raise AssertionError(f"unsupported assistant completion part: {part!r}")
    flush_reasoning()

    converted: dict[str, Any] = {"role": "assistant"}
    if content:
        converted["content"] = (
            "\n".join(chunk["text"] for chunk in content)
            if all(chunk.get("type") == "text" for chunk in content)
            else content
        )
    if tool_calls:
        converted["tool_calls"] = tool_calls
    return converted


def _build_mistral_think_chunk(
    parts: list[CompletionReasoningPart],
) -> dict[str, Any] | None:
    """One `thinking` chunk for adjacent reasoning, or `None` when no text is left.

    Mistral models write neither summaries nor redacted reasoning, so those come
    from another model the Session ran on before and are left out.

    A signature arrives on the last part of its block and a chunk takes one
    signature, so of adjacent blocks signed differently only the last replays.
    """
    signatures = [(part.meta or {}).get("signature") for part in parts]
    last_signature = next((signature for signature in reversed(signatures) if signature), None)
    block_start = max(
        (
            index + 1
            for index, signature in enumerate(signatures)
            if signature and signature != last_signature
        ),
        default=0,
    )
    thinking: list[dict[str, str]] = []
    metadata: dict[str, Any] = {}
    for part in parts[block_start:]:
        for item in part.content:
            if isinstance(item, core_protocol.ReasoningTextContent):
                thinking.append({"type": "text", "text": item.text})
            elif not isinstance(
                item,
                core_protocol.ReasoningSummaryContent | core_protocol.ReasoningRedactedContent,
            ):
                raise AssertionError(f"unsupported reasoning content: {item!r}")
        for name, value in (part.meta or {}).items():
            if name == "anthropic_signature":
                # Another provider's signature: the text replays without it.
                continue
            if name not in {"signature", "closed"}:
                raise UnsupportedCompletionRequestError(
                    f"Mistral reasoning metadata contains unsupported field {name!r}"
                )
            if name == "signature" and value is not None and not isinstance(value, str):
                raise UnsupportedCompletionRequestError(
                    "Mistral reasoning metadata field 'signature' must be a string or null"
                )
            if name == "closed" and not isinstance(value, bool):
                raise UnsupportedCompletionRequestError(
                    "Mistral reasoning metadata field 'closed' must be a boolean"
                )
            if name in metadata and metadata[name] != value:
                raise UnsupportedCompletionRequestError(
                    f"adjacent Mistral reasoning has conflicting {name!r} metadata"
                )
            metadata[name] = value
    if not thinking and not metadata:
        return None
    return {
        "type": "thinking",
        "thinking": thinking,
        **metadata,
    }


class _GatewayErrorBody(BaseModel):
    """The Mistral API gateway's error body; `type` names the error."""

    type: str | None = None
    # A string, or an object for a request validation error.
    message: JsonValue = None


def _gateway_error_details(error: MistralError) -> JsonValue:
    """Carry the gateway's name for the error as the failure's `reason`.

    A billing refusal (HTTP 402) also carries the gateway's `message`, which Billing writes
    for the user, for example when a spending limit resets, so a client can show it.
    """
    try:
        body = _GatewayErrorBody.model_validate_json(error.body)
    except ValidationError:
        return None
    if body.type is None:
        return None
    if error.status_code == 402 and isinstance(body.message, str):
        return {"reason": body.type, "message": body.message}
    return {"reason": body.type}


def _retried_error_details(exc: BaseException) -> JsonValue:
    """Keep the gateway's reason when stream-open retries run out, so a 429 stays attributable."""
    if not isinstance(exc, MistralError):
        return None
    return _gateway_error_details(exc)


def _hold_stream_guard() -> None:
    """Lift the stream guard's limits while the call waits on the host, not the model.

    The next attempt starts the first-output wait again.
    """
    guard = active_stream_guard.get()
    if guard is not None:
        guard.hold()


def _no_api_key() -> str | None:
    return None


def _get_mistral_status_code(exc: BaseException) -> int | None:
    """Return the HTTP status code for a Mistral SDK error, if present."""
    if not isinstance(exc, MistralError):
        return None

    return exc.status_code


def _is_retryable_mistral_exception(exc: BaseException) -> bool:
    """Return whether an LLM call failure looks transient and safe to retry."""
    if utils.is_retryable_stream_error(exc):
        return True

    if _is_unexpected_reply(exc):
        return True
    status_code = _get_mistral_status_code(exc)
    return status_code is not None and status_code in utils.RETRYABLE_STATUS_CODES


def _is_unexpected_reply(exc: BaseException) -> bool:
    """Whether the SDK refused an HTTP 2xx reply that is not a completion stream.

    A gateway answers HTTP 200 with an HTML page, for example, and the SDK raises "Unexpected
    response received". A body that fails to decode is a `ResponseValidationError` instead,
    which goes to the host unconverted.
    """
    return (
        isinstance(exc, MistralError)
        and not isinstance(exc, ResponseValidationError)
        and 200 <= exc.status_code < 300
    )


def _error_detail(exc: BaseException) -> str | None:
    """The provider's explanation of a failed call, for the failure message."""
    if not isinstance(exc, MistralError):
        return None
    if _is_unexpected_reply(exc):
        content_type = exc.headers.get("content-type") or "none"
        return f"the reply was not a completion stream (Content-Type {content_type})"
    return provider_error_detail(exc.body)


@dataclass(frozen=True, slots=True)
class _SignatureOnlyThinking:
    """A thinking chunk that carries a signature and no text.

    `ProviderCompletionChunk` refuses thinking metadata without thinking text, so the
    signature reaches `_ThinkingBlockStream` on its own, which puts it on the open block.
    """

    signature: str
    closed: bool | None


def _extract_ordered_deltas(
    content: object,
) -> list[ProviderCompletionChunk | _SignatureOnlyThinking]:
    """Extract visible text and thinking text in Mistral subchunk order.

    The Mistral SDK's DeltaMessage.content can be:
    - str: plain text delta (common in streaming)
    - list[ContentChunk]: list of typed chunks (TextChunk, ThinkChunk, etc.)

    Each typed chunk becomes a separate provider-neutral chunk so reasoning
    stays private without moving across visible assistant content. A thinking
    chunk with a signature and no text becomes a `_SignatureOnlyThinking`.
    """
    if isinstance(content, str):
        return [ProviderCompletionChunk(content_delta=content)]
    if isinstance(content, list):
        deltas: list[ProviderCompletionChunk | _SignatureOnlyThinking] = []
        for chunk in content:
            chunk_type = getattr(chunk, "type", None)
            if chunk_type == "thinking" or hasattr(chunk, "thinking"):
                thinking_content = getattr(chunk, "thinking", None)
                thinking_meta: dict[str, JsonValue] = {}
                signature = getattr(chunk, "signature", None)
                fields_set = getattr(chunk, "model_fields_set", frozenset())
                if isinstance(signature, str) or (signature is None and "signature" in fields_set):
                    thinking_meta["signature"] = signature
                closed = getattr(chunk, "closed", None)
                if isinstance(closed, bool):
                    thinking_meta["closed"] = closed
                thinking_parts: list[str] = []
                for inner in thinking_content or ():
                    if isinstance(inner, str):
                        thinking_parts.append(inner)
                    elif hasattr(inner, "text") and isinstance(inner.text, str):
                        thinking_parts.append(inner.text)
                thinking_text = "".join(thinking_parts)
                if thinking_text:
                    deltas.append(
                        ProviderCompletionChunk(
                            thinking_delta=thinking_text,
                            thinking_meta=thinking_meta or None,
                        )
                    )
                elif isinstance(signature, str) and signature:
                    # Without its signature, the API drops the block's replayed text.
                    deltas.append(
                        _SignatureOnlyThinking(
                            signature=signature,
                            closed=closed if isinstance(closed, bool) else None,
                        )
                    )
            elif hasattr(chunk, "text") and isinstance(chunk.text, str):
                deltas.append(ProviderCompletionChunk(content_delta=chunk.text))
        return deltas
    return []


class _ThinkingBlockStream:
    """Put each thinking block's metadata on its last delta only.

    Mistral sets `closed` on some deltas of a block and not others, so deltas
    keeping their own metadata would split one block into a reasoning part per
    delta. The latest text is held back until the block ends, then carries the
    metadata of all the block's deltas. A signature ends its block.

    A signature can also arrive in a thinking chunk of its own, with no text. It
    then signs the open block. With no block open there is no text for it to
    sign, so it is dropped, as the Anthropic adapter drops a signed block with no
    text.
    """

    def __init__(self, model: str) -> None:
        self._model = model
        self._held: str | None = None
        self._meta: dict[str, JsonValue] = {}

    def feed(
        self, chunks: Sequence[ProviderCompletionChunk | _SignatureOnlyThinking]
    ) -> list[ProviderEvent]:
        """Return one wire event's chunks, as one event or two when it ends a block."""
        events: list[ProviderEvent] = []
        current: list[ProviderCompletionChunk] = []
        reasons = False
        for chunk in chunks:
            if isinstance(chunk, _SignatureOnlyThinking):
                if self._held is None:
                    self._drop(chunk)
                    continue
                self._meta["signature"] = chunk.signature
                if chunk.closed is not None:
                    self._meta["closed"] = chunk.closed
                if reasons:
                    current.extend(self.finish())
                else:
                    # The block's text came in earlier events, as below.
                    events.append(ProviderEvent(*current, *self.finish()))
                    current = []
                continue
            if chunk.thinking_delta is None:
                if self._held is not None and (
                    chunk.content_delta or chunk.tool_call_deltas or chunk.finish_reason
                ):
                    if reasons:
                        current.extend(self.finish())
                    else:
                        # Text from earlier events must not mark this event as answering.
                        events.append(ProviderEvent(*current, *self.finish()))
                        current = []
                current.append(chunk)
                continue
            reasons = True
            if self._held is not None:
                current.append(ProviderCompletionChunk(thinking_delta=self._held))
            self._held = chunk.thinking_delta
            # Last wins: a block flagging `closed` both ways keeps its last flag.
            self._meta.update(chunk.thinking_meta or {})
            if isinstance(self._meta.get("signature"), str):
                current.extend(self.finish())
        events.append(ProviderEvent(*current))
        return events

    def finish(self) -> list[ProviderCompletionChunk]:
        """End the open block."""
        if self._held is None:
            return []
        chunk = ProviderCompletionChunk(thinking_delta=self._held, thinking_meta=self._meta or None)
        self._held, self._meta = None, {}
        return [chunk]

    def _drop(self, chunk: _SignatureOnlyThinking) -> None:
        # The signature is opaque and replayable: log its length only.
        logger.warning(
            "mistral_reasoning_signature_dropped",
            model=self._model,
            signature_length=len(chunk.signature),
        )


@asynccontextmanager
async def _managed_event_stream(stream: Any) -> AsyncIterator[Any]:
    try:
        yield stream
    finally:
        close_stream = getattr(stream, "close", None)
        if callable(close_stream):
            closed = close_stream()
            if inspect.isawaitable(closed):
                await closed
        elif (aexit := getattr(stream, "__aexit__", None)) is not None and callable(aexit):
            closed = aexit(None, None, None)
            if inspect.isawaitable(closed):
                await closed
        elif (response := getattr(stream, "response", None)) is not None:
            aclose = getattr(response, "aclose", None)
            if callable(aclose):
                closed = aclose()
                if inspect.isawaitable(closed):
                    await closed


async def _stream_events(stream: AsyncIterator[Any]) -> AsyncIterator[Any]:
    """Yield the SDK's stream events, raising an error event the API sent mid-stream.

    The API can end an accepted stream with `data: {"error": {...}}`. The SDK decodes every
    event as a completion chunk, so it raises a pydantic error for that one (wrapped in a
    `ResponseValidationError` from mistralai 3.x), which no retry or failure mapping
    recognises: it is raised as a `ProviderStreamError` instead.
    """
    events = aiter(stream)
    while True:
        try:
            event = await anext(events)
        except StopAsyncIteration:
            return
        except (ValidationError, ResponseValidationError) as error:
            cause = error.__cause__ if isinstance(error, ResponseValidationError) else error
            if not isinstance(cause, ValidationError):
                raise
            if (stream_error := _stream_error_event(cause)) is None:
                raise
            raise stream_error from error
        yield event


def _stream_error_event(error: ValidationError) -> utils.ProviderStreamError | None:
    for detail in error.errors():
        payload = detail.get("input")
        if not isinstance(payload, dict) or "error" not in payload:
            continue
        body = payload["error"]
        if not isinstance(body, dict):
            body = {"message": str(body)}
        code = body.get("code") or body.get("type") or "unknown_error"
        message = body.get("message") or "Unknown streaming error"
        # The request was accepted, so a resampled reply can succeed.
        return utils.ProviderStreamError(
            f"Mistral stream error ({code}): {message}", retryable=True
        )
    return None


class MistralCompletionProvider(DescribedCompletionProvider):
    """Stream completions through the Mistral SDK."""

    def __init__(
        self,
        api_key: str | None,
        model: str = "mistral-small-latest",
        http_headers: Mapping[str, str] | None = None,
        prompt_cache_key: str | None = None,
        server_url: str | None = None,
        *,
        reasoning: ReasoningSetting | None = None,
        reasoning_support: ReasoningSupport | None = None,
        api_timeout: float | None = None,
        max_tokens: int | None = None,
        temperature: float | None = None,
        top_p: float | None = None,
        client: "Mistral | None" = None,
        retry: RetryConfig | None = None,
        authorization: Callable[[], Awaitable[str]] | None = None,
        credentials: ProviderCredentialProvider | None = None,
        credential_wait_s: float = DEFAULT_CREDENTIAL_WAIT_S,
        credential_notices: CredentialWaitObserver | None = None,
        http_transport_pool: HttpTransportPool | None = None,
    ) -> None:
        if authorization is not None and credentials is not None:
            msg = "pass either authorization or credentials, not both"
            raise ValueError(msg)
        # A non-finite budget never runs out, and a negative one is already spent.
        if not math.isfinite(credential_wait_s) or credential_wait_s < 0:
            msg = f"credential_wait_s must be finite and non-negative, got {credential_wait_s!r}"
            raise ValueError(msg)
        self._api_key = api_key
        # A host-owned credential, resolved once per completion before its first request;
        # while the host cannot check it, the call waits up to `credential_wait_s`.
        self._credentials = credentials
        self._credential_wait_s = credential_wait_s
        self._credential_notices = credential_notices
        self._http_headers = dict(http_headers or {})
        # Awaited for each request, so a credential that expires during the retries of one
        # completion is renewed instead of being sent again.
        self._authorization = authorization
        self._prompt_cache_key = prompt_cache_key
        self._server_url = server_url
        self._client: Mistral | None = client
        self._owns_client = client is None
        self._http_client: client_http.AsyncClient | None = None
        self._http_transport_pool = http_transport_pool
        self._model = model
        self._reasoning: ReasoningSetting | None = reasoning
        self._reasoning_support = reasoning_support
        self._api_timeout = api_timeout
        self._max_tokens = max_tokens
        self._temperature = temperature
        self._top_p = top_p
        self._retry = retry or RetryConfig()

    @property
    def model(self) -> str:
        return self._model

    def describe_request(self, request: CompletionRequest) -> CompletionRequestDescription:
        effort = wire_reasoning(
            WireFormat.MISTRAL, self._reasoning, self._reasoning_support, request.reasoning
        )
        return CompletionRequestDescription(
            sampling=CompletionSamplingParams(
                max_tokens=self._max_tokens,
                temperature=self._temperature,
                top_p=self._top_p,
                reasoning_level=effort if isinstance(effort, str) else None,
            ),
            output_type=utils.output_type(request.response_format),
        )

    def _build_mistral_sdk(self, async_client: Any, *, sync_client: Any = None) -> "Mistral":
        from mistralai.client import Mistral
        from mistralai.client.utils import BackoffStrategy
        from mistralai.client.utils import RetryConfig as MistralRetryConfig

        api_key: str | Callable[[], str | None] = _no_api_key
        if self._credentials is None and self._api_key is not None:
            api_key = self._api_key
        sdk_kwargs: dict[str, Any] = {
            "api_key": api_key,
            "server_url": self._server_url,
            "async_client": async_client,
            "retry_config": MistralRetryConfig(
                "none", BackoffStrategy(0, 0, 0, 0), retry_connection_errors=False
            ),
        }
        if sync_client is not None:
            sdk_kwargs["client"] = sync_client
        return Mistral(**sdk_kwargs)

    @property
    def client(self) -> "Mistral":
        """Lazy-initialize the Mistral client on first access."""
        if self._client is None:
            # `_open_stream` owns the retries. The SDK retries nothing by default;
            # saying so keeps a later SDK default from stacking a second layer.
            self._http_client = StreamToolCallsClient(follow_redirects=True)
            self._client = self._build_mistral_sdk(self._http_client)
        return self._client

    async def _open_stream(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None,
        metadata: dict[str, Any] | None,
        response_format: dict[str, Any] | None,
        reasoning: RequestReasoning | None = None,
        *,
        sdk_client: "Mistral | None" = None,
    ) -> Any:
        """Open the Mistral streaming response, replaying once a refused credential its
        host replaced.

        A credential can expire while its request waits, for example across a sleep. A 401
        is told to the host, and the request is sent once more only when the host answers
        with a credential of another revision: an unchanged one, such as a static key, a
        403, another reason or a second 401 fail the call as before.
        """
        credential = await self._resolve_credential()
        attempt = partial(
            self._open_stream_attempts,
            messages,
            tools,
            metadata,
            response_format,
            reasoning,
            sdk_client=sdk_client,
        )
        try:
            return await attempt(credential)
        except MistralError as error:
            if credential is None or error.status_code not in (401, 403):
                raise
            if error.status_code == 403:
                await self._reject_credential(credential, error.status_code)
                raise
            # The host is told of the 401 either way; without a new revision it fails.
            replacement = await self._replace_refused_credential(credential)
            if replacement is None:
                raise
        try:
            return await attempt(replacement)
        except MistralError as error:
            if error.status_code in (401, 403):
                await self._reject_credential(replacement, error.status_code)
            raise

    async def _open_stream_attempts(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None,
        metadata: dict[str, Any] | None,
        response_format: dict[str, Any] | None,
        reasoning: RequestReasoning | None,
        credential: ProviderCredentialSnapshot | None,
        *,
        sdk_client: "Mistral | None" = None,
    ) -> Any:
        """Open the Mistral streaming response with bounded retry."""
        from mistralai.client import models as mistral_models

        sdk_messages = TypeAdapter(
            list[mistral_models.ChatCompletionStreamRequestMessage],
        ).validate_python(messages)
        sdk_tools = (
            TypeAdapter(list[mistral_models.ChatCompletionStreamRequestTool]).validate_python(tools)
            if tools
            else None
        )
        # Only the initial request that opens the stream is retried; once bytes
        # are flowing, retrying would risk duplicating already emitted chunks.
        async for attempt in utils.build_stream_open_retrying(
            config=self._retry,
            retry=_is_retryable_mistral_exception,
            log_event="mistral_stream_retry",
            status_of=_get_mistral_status_code,
            details_of=_retried_error_details,
            detail_of=_error_detail,
            model=self.model,
        ):
            with attempt:
                kwargs: dict[str, Any] = {
                    "model": self.model,
                    "messages": sdk_messages,
                    "tools": sdk_tools if sdk_tools else None,
                    "parallel_tool_calls": True if tools else None,
                    "prompt_cache_key": self._prompt_cache_key,
                    "http_headers": await self._request_headers(credential),
                    "metadata": metadata,
                }
                effort = wire_reasoning(
                    WireFormat.MISTRAL, self._reasoning, self._reasoning_support, reasoning
                )
                if effort is not None:
                    kwargs["reasoning_effort"] = effort
                if self._max_tokens is not None:
                    kwargs["max_tokens"] = self._max_tokens
                if self._temperature is not None:
                    kwargs["temperature"] = self._temperature
                if self._top_p is not None:
                    kwargs["top_p"] = self._top_p
                if response_format is not None:
                    kwargs["response_format"] = response_format
                # The read timeout stays above the stream guard, so the guard ends a silence.
                timeout = utils.stream_read_timeout_seconds()
                if self._api_timeout is not None:
                    timeout = max(timeout, self._api_timeout)
                kwargs["timeout_ms"] = max(1, int(timeout * 1000))
                active_client = sdk_client if sdk_client is not None else self.client
                return await active_client.chat.stream_async(**kwargs)

        msg = "stream retry loop exited without returning or raising"
        raise RuntimeError(msg)

    async def _resolve_credential(self) -> ProviderCredentialSnapshot | None:
        """Take the host's credential for this model call, waiting while it is unavailable.

        Before the provider's retries, so the wait does not spend their budget, and with the
        stream guard held, so the wait is not taken for a silent model: the first attempt
        starts the first-output wait again. None without a host credential.
        """
        if self._credentials is None:
            return None
        _hold_stream_guard()
        try:
            credential = await resolve_credential(
                self._credentials,
                wait_s=self._credential_wait_s,
                notices=self._credential_notices,
            )
        except Exception as error:
            # A host's credential owner may not fail the Turn with an untyped error, nor
            # put its error, which can carry secrets, in the Turn's public failure or the log.
            logger.warning("mistral_credential_resolution_failed", error_type=type(error).__name__)
            raise CompletionError(
                CompletionFailure(
                    kind="provider",
                    message="The model provider credential could not be resolved.",
                    retryable=False,
                )
            ) from error
        if isinstance(credential, ProviderAuthRequired):
            if credential.reason == "unavailable":
                raise CompletionError(
                    CompletionFailure(
                        kind="credential_unavailable",
                        message=credential.message,
                        retryable=True,
                    )
                )
            raise CompletionError(
                CompletionFailure(
                    kind="provider",
                    message=credential.message,
                    retryable=False,
                    status_code=401,
                )
            )
        return credential

    async def _replace_refused_credential(
        self, refused: ProviderCredentialSnapshot
    ) -> ProviderCredentialSnapshot | None:
        """Tell the host its credential got a 401 and take a replacement of another revision.

        None when the host has none; a replacement still unavailable after the wait fails
        the call as retryable.
        """
        # The host may refresh the credential when told: that is not the model's silence.
        _hold_stream_guard()
        await self._reject_credential(refused, 401)
        try:
            replacement = await self._resolve_credential()
        except CompletionError as error:
            if error.failure.kind == "credential_unavailable":
                raise
            return None
        if replacement is None or replacement.revision == refused.revision:
            return None
        # Revisions are host-chosen strings that may derive from the secret: never logged.
        logger.info("mistral_credential_replay")
        return replacement

    async def _reject_credential(
        self, credential: ProviderCredentialSnapshot, status_code: int
    ) -> None:
        """Tell the host the provider refused the credential, so it is not sent again.

        A host that fails to hear it, or takes longer than `_REJECT_S`, cannot replace the
        call's typed refusal with an untyped error or hold the call: the failure is logged
        and the caller goes on as if it had heard.
        """
        assert self._credentials is not None
        scope = asyncio.timeout(_REJECT_S)
        try:
            async with scope:
                await self._credentials.reject(
                    observed_revision=credential.revision,
                    reason="http_unauthorized" if status_code == 401 else "http_forbidden",
                )
        except Exception as error:
            if scope.expired():
                logger.warning("mistral_credential_rejection_timed_out", status_code=status_code)
                return
            # Host code: its error can carry a secret, so only its type is logged.
            logger.warning(
                "mistral_credential_rejection_failed",
                status_code=status_code,
                error_type=type(error).__name__,
            )

    async def _request_headers(
        self, credential: ProviderCredentialSnapshot | None
    ) -> dict[str, str]:
        if credential is not None:
            # The host's credential is the only one sent: a static `Authorization` and any
            # static header the credential also sets (in any case) give way to it.
            replaced = {name.lower() for name in credential.headers} | {"authorization"}
            headers = {
                name: value
                for name, value in self._http_headers.items()
                if name.lower() not in replaced
            }
            headers.update(credential.headers)
            # A token without an `Authorization` header is the API key, as the SDK sends one.
            if credential.token is not None and not any(
                name.lower() == "authorization" for name in credential.headers
            ):
                headers["Authorization"] = f"Bearer {credential.token}"
            return headers
        if self._authorization is None:
            return self._http_headers
        return {**self._http_headers, "Authorization": await self._authorization()}

    def complete(self, request: CompletionRequest) -> AsyncIterator[CompletionStreamItem]:
        return self._complete_and_close(request)

    async def _complete_and_close(
        self, request: CompletionRequest
    ) -> AsyncIterator[CompletionStreamItem]:
        if self._client is None and self._http_transport_pool is not None:
            async with self._http_transport_pool.borrow_client(
                pool_class="completion",
                http_module=client_http,
                follow_redirects=True,
                transform_request=with_streamed_tool_calls,
            ) as pooled_client:
                sdk_client = self._build_mistral_sdk(
                    pooled_client, sync_client=UNUSED_SYNC_HTTP_CLIENT
                )
                async with utils.aclosing_iter(
                    self._stream_items(request, sdk_client=sdk_client)
                ) as items:
                    async for item in items:
                        yield item
            return
        try:
            async with utils.aclosing_iter(self._stream_items(request)) as items:
                async for item in items:
                    yield item
        finally:
            if self._owns_client and self._client is not None:
                client = self._client
                self._client = None
                http_client, self._http_client = self._http_client, None
                try:
                    await client.__aexit__(None, None, None)
                finally:
                    # The SDK's async context closes only its async transport, and never one
                    # it was given.
                    client.__exit__(None, None, None)
                    if http_client is not None:
                        await http_client.aclose()

    async def _stream_items(
        self,
        request: CompletionRequest,
        *,
        sdk_client: "Mistral | None" = None,
    ) -> AsyncIterator[CompletionStreamItem]:
        try:
            async with (
                utils.aclosing_iter(
                    self._provider_events(request, sdk_client=sdk_client)
                ) as events,
                utils.aclosing_iter(
                    provider_events_to_completion_stream(
                        events,
                        action_id=request.action_id,
                        history=request.messages,
                        provider_call_id_key=MISTRAL_CALL_ID_META_KEY,
                    )
                ) as stream_items,
            ):
                async for item in stream_items:
                    yield item
        except (*utils.TRANSPORT_ERRORS, utils.ProviderStreamError) as error:
            # The SDK raises transport (httpx on mistralai 2.x, httpx2 on 3.x) and TLS
            # faults unwrapped, at open or while the body streams; they map as in the
            # other adapters, a read timeout to a stall, and so does an error event.
            raise utils.completion_error_from_provider_error(error, model=self.model) from error
        except MistralError as error:
            if error.status_code < 400 and not _is_unexpected_reply(error):
                raise
            status_code = _get_mistral_status_code(error)
            kind = utils.failure_kind(status_code, error.body)
            raise CompletionError(
                CompletionFailure(
                    kind=kind,
                    message=provider_failure_message(self.model, status_code, _error_detail(error)),
                    retryable=utils.is_retryable_kind(kind)
                    and _is_retryable_mistral_exception(error),
                    details=_gateway_error_details(error),
                    status_code=status_code if kind in PROVIDER_STATUS_KINDS else None,
                )
            ) from error

    async def _provider_events(
        self,
        request: CompletionRequest,
        *,
        sdk_client: "Mistral | None" = None,
    ) -> AsyncIterator[ProviderEvent]:
        """Stream the completion using Mistral API."""
        messages = _completion_messages_to_mistral_messages(
            request.messages,
            replay_reasoning=takes_reasoning_input(
                WireFormat.MISTRAL, self._reasoning, self._reasoning_support, request.reasoning
            ),
        )
        tools = [tool.model_dump() for tool in request.tools] if request.tools else None

        logger.debug("mistral_stream_start", model=self.model, n_messages=len(messages))

        stream = await self._open_stream(
            messages=messages,
            tools=tools,
            metadata=request.metadata,
            response_format=request.response_format,
            reasoning=request.reasoning,
            sdk_client=sdk_client,
        )

        chunk_count = 0
        content_chunk_count = 0
        thinking_chunk_count = 0
        tool_chunk_count = 0
        thinking = _ThinkingBlockStream(self.model)

        async with _managed_event_stream(stream) as managed_stream:
            async for event in _stream_events(managed_stream):
                chunk_data = event.data
                if identity := response_identity_chunk(
                    getattr(chunk_data, "id", None), getattr(chunk_data, "model", None)
                ):
                    yield ProviderEvent(identity)
                raw_usage = getattr(chunk_data, "usage", None)
                usage = (
                    None if raw_usage is None else utils.reply_usage(WireFormat.MISTRAL, raw_usage)
                )
                if not chunk_data.choices:
                    if usage is not None:
                        yield ProviderEvent(ProviderCompletionChunk(usage=usage))
                    continue
                choice = chunk_data.choices[0]
                delta = choice.delta
                content = getattr(delta, "content", None)
                tool_calls = getattr(delta, "tool_calls", None)
                chunk_count += 1

                ordered_subchunk_deltas: list[ProviderCompletionChunk | _SignatureOnlyThinking] = []
                tool_call_deltas = None

                if content:
                    ordered_subchunk_deltas = _extract_ordered_deltas(content)
                    text_deltas = [
                        item
                        for item in ordered_subchunk_deltas
                        if isinstance(item, ProviderCompletionChunk)
                    ]
                    content_delta_len = sum(len(item.content_delta or "") for item in text_deltas)
                    thinking_delta_len = sum(len(item.thinking_delta or "") for item in text_deltas)
                    if content_delta_len:
                        content_chunk_count += 1
                    if thinking_delta_len:
                        thinking_chunk_count += 1
                    logger.debug(
                        "mistral_content_delta",
                        chunk_n=chunk_count,
                        content_type=type(content).__name__,
                        delta_len=content_delta_len,
                        thinking_delta_len=thinking_delta_len,
                    )

                if tool_calls:
                    tool_chunk_count += 1
                    tool_call_deltas = []
                    for tc in tool_calls:
                        tool_call_deltas.append(
                            ProviderToolCallDelta(
                                index=tc.index or 0,
                                id=tc.id if tc.id and tc.id != "null" else None,
                                function_name=(
                                    tc.function.name if tc.function and tc.function.name else None
                                ),
                                arguments_delta=(
                                    tc.function.arguments
                                    if tc.function
                                    and tc.function.arguments
                                    and isinstance(tc.function.arguments, str)
                                    else None
                                ),
                            )
                        )

                for provider_event in thinking.feed(
                    [
                        *ordered_subchunk_deltas,
                        ProviderCompletionChunk(
                            tool_call_deltas=tool_call_deltas,
                            finish_reason=(
                                None
                                if (raw_finish := getattr(choice, "finish_reason", None)) is None
                                else map_finish_reason(WireFormat.MISTRAL, raw_finish)
                            ),
                            usage=usage,
                        ),
                    ]
                ):
                    yield provider_event
            if held := thinking.finish():
                yield ProviderEvent(*held)

        logger.debug(
            "mistral_stream_end",
            total_chunks=chunk_count,
            content_chunks=content_chunk_count,
            thinking_chunks=thinking_chunk_count,
            tool_chunks=tool_chunk_count,
        )
