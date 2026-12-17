"""Ollama native API implementation of `CompletionProvider`.

The adapter maps provider-neutral requests to `/api/chat` payloads and maps its
NDJSON response back to the shared completion stream.

Uses Ollama's native API (not the OpenAI-compatible shim) because the
latter silently drops tool_calls in streaming mode.
"""

import json
from collections.abc import AsyncIterator, Mapping
from contextvars import ContextVar
from typing import Annotated, Any, ClassVar, Literal, Self

import httpx
from pydantic import Field, StringConstraints

from ...http_pool import HttpRequestClient, HttpTransportPool
from ...logging import get_logger
from ...model import RuntimeModel
from ..model_facts import ModelFactSettings
from ..models import (
    CompletionAssistantMessage,
    CompletionImageContentPart,
    CompletionMessage,
    CompletionRequest,
    CompletionRequestDescription,
    CompletionSamplingParams,
    CompletionStreamItem,
    CompletionToolMessage,
    UnsupportedCompletionRequestError,
)
from ..profile import (
    TEXT_AND_IMAGE,
    AdapterCapabilities,
    ReasoningSetting,
    ReasoningSupport,
    WireFormat,
    wire_reasoning,
)
from ..profile import finish_reason as map_finish_reason
from ..provider import DescribedCompletionProvider
from ..retry import RetryConfig
from . import utils
from .stream_normalization import (
    ProviderCompletionChunk,
    ProviderEvent,
    ProviderToolCallDelta,
    provider_events_to_completion_stream,
    response_identity_chunk,
)

logger = get_logger(__name__)
_DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434"


class OllamaCompletionConfig(RuntimeModel, ModelFactSettings):
    """Serializable Ollama construction parameters."""

    # Sends images in a message's `images` field and reads the eval counts. `done_reason` maps
    # stop and length, and a missing one reads "other"; a cut-off is still not relied on, so
    # reports_cutoff is off.
    adapter_capabilities: ClassVar[AdapterCapabilities] = AdapterCapabilities(
        wire=WireFormat.OLLAMA,
        input_modalities=TEXT_AND_IMAGE,
        reports_cutoff=False,
        reports_usage=True,
        structured_output=True,
        max_tokens_required=False,
    )

    type: Literal["ollama"] = "ollama"
    model: str
    base_url: Annotated[str, StringConstraints(strip_whitespace=True)] = _DEFAULT_OLLAMA_BASE_URL
    timeout: Annotated[float, Field(gt=0)] = 120.0
    temperature: Annotated[float | None, Field(ge=0, le=2)] = None
    # A boolean or a standard setting (off, low, medium, high, xhigh, max).
    think: bool | str | None = None
    response_format: dict[str, object] | None = None
    retry: RetryConfig = Field(default_factory=RetryConfig)

    def configured_reasoning(self) -> str | None:
        if isinstance(self.think, bool):
            return str(self.think).lower()
        return self.think

    def with_reasoning(self, setting: str) -> Self:
        """Copy with standard reasoning `setting` written; inverse of `configured_reasoning`."""
        return self.model_copy(deep=True, update={"think": setting})


class OllamaAPIError(utils.StreamHTTPError):
    """HTTP error returned by the Ollama API."""

    def __init__(
        self, status_code: int, body: str, *, headers: Mapping[str, str] | None = None
    ) -> None:
        super().__init__(
            f"Ollama API error {status_code}: {body}",
            status_code=status_code,
            body=body,
            headers=headers,
        )


def _parse_tool_call_deltas(
    raw_tool_calls: list[Any], *, index_offset: int = 0
) -> list[ProviderToolCallDelta] | None:
    """Parse Ollama tool calls into provider-neutral stream deltas.

    ``index_offset`` ensures indices are unique across chunks when Ollama
    streams each parallel tool call as a separate NDJSON line.
    """
    deltas: list[ProviderToolCallDelta] = []
    for i, raw_tool_call in enumerate(raw_tool_calls):
        if not isinstance(raw_tool_call, dict):
            continue
        function = raw_tool_call.get("function") or {}
        function_name = function.get("name") if isinstance(function, dict) else None
        arguments = function.get("arguments") if isinstance(function, dict) else None
        arguments_delta = json.dumps(arguments) if arguments is not None else None
        idx = index_offset + i
        # Ollama gets no ID back (a result names its tool), so its IDs are not kept.
        deltas.append(
            ProviderToolCallDelta(
                index=idx,
                function_name=function_name,
                arguments_delta=arguments_delta,
            )
        )
    return deltas or None


def _parse_arguments(raw: str) -> dict[str, Any]:
    """Parse a JSON-encoded arguments string, falling back to ``{}``."""
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _completion_messages_to_ollama_messages(
    messages: list[CompletionMessage],
) -> list[dict[str, Any]]:
    """Convert provider-neutral messages to Ollama's native format.

    Tool-result messages need ``tool_name`` (Ollama's native binding field)
    instead of ``tool_call_id``.  The name is resolved from the preceding
    assistant message's tool_calls list.
    """
    tool_id_to_name: dict[str, str] = {}
    converted: list[dict[str, Any]] = []
    for message in messages:
        assistant_content = None
        assistant_tool_calls = []
        if isinstance(message, CompletionAssistantMessage):
            assistant_content, assistant_tool_calls = (
                utils.split_assistant_message_without_reasoning("Ollama", message)
            )
            for tc in assistant_tool_calls:
                tool_id_to_name[tc.id] = tc.function.name

        msg: dict[str, Any] = {"role": message.role}
        if isinstance(message, CompletionAssistantMessage):
            content = utils.require_text_content(
                "Ollama", utils.resource_link_text_fallback(assistant_content)
            )
        else:
            content = utils.require_text_or_image_content("Ollama", message.content)
        if isinstance(content, list):
            # Ollama takes a message's images in `images`, apart from its text, as base64
            # data without the data URI prefix; where each image sat in the text is lost.
            images: list[str] = []
            for part in content:
                if not isinstance(part, CompletionImageContentPart):
                    continue
                inline = utils.split_base64_data_uri(part.image_url.url)
                if inline is None:
                    raise UnsupportedCompletionRequestError(
                        "Ollama takes images as base64 data URIs only"
                    )
                images.append(inline[1])
            msg["images"] = images
            content = "\n".join(
                part.text for part in content if not isinstance(part, CompletionImageContentPart)
            )
        if content is not None:
            msg["content"] = content
        if assistant_tool_calls:
            msg["tool_calls"] = [
                {
                    "function": {
                        "name": tc.function.name,
                        "arguments": _parse_arguments(tc.function.arguments),
                    },
                }
                for tc in assistant_tool_calls
            ]
        if isinstance(message, CompletionToolMessage) and message.tool_call_id:
            name = tool_id_to_name.get(message.tool_call_id)
            if name:
                msg["tool_name"] = name
        converted.append(msg)
    return converted


_ACTIVE_POOLED_CLIENT: ContextVar[HttpRequestClient | None] = ContextVar(
    "_ollama_active_pooled_client", default=None
)


class OllamaCompletionProvider(DescribedCompletionProvider):
    """Ollama native API adapter implementing CompletionProvider."""

    def __init__(
        self,
        model: str,
        *,
        base_url: str = _DEFAULT_OLLAMA_BASE_URL,
        timeout: float = 120.0,
        temperature: float | None = None,
        reasoning: ReasoningSetting | None = None,
        reasoning_support: ReasoningSupport | None = None,
        client: httpx.AsyncClient | None = None,
        retry: RetryConfig | None = None,
        http_transport_pool: HttpTransportPool | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._temperature = temperature
        self._reasoning: ReasoningSetting | None = reasoning
        self._reasoning_support = reasoning_support
        self._client = client
        self._owns_client = client is None
        self._http_transport_pool = http_transport_pool
        self._model = model
        self._retry = retry or RetryConfig()

    @property
    def model(self) -> str:
        return self._model

    def describe_request(self, request: CompletionRequest) -> CompletionRequestDescription:
        think = wire_reasoning(
            WireFormat.OLLAMA, self._reasoning, self._reasoning_support, request.reasoning
        )
        return CompletionRequestDescription(
            sampling=CompletionSamplingParams(
                temperature=self._temperature,
                # `think: true` enables thinking without naming a level.
                reasoning_level=think if isinstance(think, str) else None,
            ),
            output_type=utils.output_type(request.response_format),
            request_stream=True,
        )

    @property
    def client(self) -> httpx.AsyncClient:
        """Lazy-initialize the HTTP client on first access."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                timeout=httpx.Timeout(self._timeout),
                headers={"Content-Type": "application/json"},
            )
        return self._client

    async def _open_stream(self, payload: dict[str, Any]) -> httpx.Response:
        """Open the Ollama streaming response with bounded retry."""
        active_client = _ACTIVE_POOLED_CLIENT.get() or self.client
        async for attempt in utils.build_stream_open_retrying(
            config=self._retry, log_event="ollama_stream_retry", model=self.model
        ):
            with attempt:
                request = active_client.build_request(
                    "POST",
                    "/api/chat",
                    json=payload,
                    timeout=utils.stream_http_timeout(self._timeout),
                )
                response = await active_client.send(request, stream=True)
                if response.is_success:
                    return response

                body = (await response.aread()).decode("utf-8", errors="replace")
                headers = dict(response.headers)
                await response.aclose()
                raise OllamaAPIError(response.status_code, body, headers=headers)

        msg = "stream retry loop exited without returning or raising"
        raise RuntimeError(msg)

    def _build_payload(self, request: CompletionRequest) -> dict[str, Any]:
        """Assemble the Ollama /api/chat request payload."""
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": _completion_messages_to_ollama_messages(request.messages),
            "stream": True,
        }
        if request.tools:
            payload["tools"] = [tool.model_dump() for tool in request.tools]
        think = wire_reasoning(
            WireFormat.OLLAMA, self._reasoning, self._reasoning_support, request.reasoning
        )
        if think is not None:
            payload["think"] = think
        if self._temperature is not None:
            payload["options"] = {"temperature": self._temperature}
        if request.response_format is not None:
            payload["format"] = request.response_format
        return payload

    def complete(self, request: CompletionRequest) -> AsyncIterator[CompletionStreamItem]:
        return self._complete_and_close(request)

    async def _complete_and_close(
        self, request: CompletionRequest
    ) -> AsyncIterator[CompletionStreamItem]:
        if self._client is None and self._http_transport_pool is not None:
            async with (
                self._http_transport_pool.borrow_client(
                    pool_class="completion",
                    base_url=self._base_url,
                    timeout=httpx.Timeout(self._timeout),
                    headers={"Content-Type": "application/json"},
                ) as pooled_client,
                utils.aclosing_iter(
                    self._stream_items(request, http_client=pooled_client)
                ) as items,
            ):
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
                await client.aclose()

    async def _stream_items(
        self,
        request: CompletionRequest,
        *,
        http_client: HttpRequestClient | None = None,
    ) -> AsyncIterator[CompletionStreamItem]:
        try:
            async with (
                utils.aclosing_iter(
                    self._provider_events(request, http_client=http_client)
                ) as events,
                utils.aclosing_iter(
                    provider_events_to_completion_stream(
                        events,
                        action_id=request.action_id,
                        history=request.messages,
                        provider_call_id_key=None,
                    )
                ) as stream_items,
            ):
                async for item in stream_items:
                    yield item
        except utils.PROVIDER_ERRORS as error:
            raise utils.completion_error_from_provider_error(error, model=self.model) from error

    async def _provider_events(
        self,
        request: CompletionRequest,
        *,
        http_client: HttpRequestClient | None = None,
    ) -> AsyncIterator[ProviderEvent]:
        """Stream the completion using Ollama's native /api/chat endpoint."""
        payload = self._build_payload(request)

        logger.debug(
            "ollama_stream_start",
            model=self.model,
            n_messages=len(payload["messages"]),
        )

        token = _ACTIVE_POOLED_CLIENT.set(http_client) if http_client is not None else None
        try:
            response = await self._open_stream(payload)
        finally:
            if token is not None:
                _ACTIVE_POOLED_CLIENT.reset(token)
        chunk_count = 0
        saw_tool_calls = False
        tool_call_count = 0
        completed = False
        active_error: BaseException | None = None
        close_record = utils.record_response_close_error(response)

        try:
            async for line in utils.iter_ndjson_data(response):
                try:
                    data = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid Ollama NDJSON payload: {line}") from exc

                if "error" in data:
                    raise utils.ProviderStreamError(f"Ollama stream error: {data['error']}")

                # Ollama names the model on every line but has no response id.
                if identity := response_identity_chunk(None, data.get("model")):
                    yield ProviderEvent(identity)

                message = data.get("message") or {}
                done = data.get("done", False)

                content_delta = message.get("content")
                if not isinstance(content_delta, str) or not content_delta:
                    content_delta = None

                thinking_delta = message.get("thinking")
                if not isinstance(thinking_delta, str) or not thinking_delta:
                    thinking_delta = None

                tool_call_deltas: list[ProviderToolCallDelta] | None = None
                raw_tool_calls = message.get("tool_calls")
                if isinstance(raw_tool_calls, list) and raw_tool_calls:
                    saw_tool_calls = True
                    tool_call_deltas = _parse_tool_call_deltas(
                        raw_tool_calls, index_offset=tool_call_count
                    )
                    tool_call_count += len(raw_tool_calls)

                if (
                    content_delta is not None
                    or thinking_delta is not None
                    or tool_call_deltas is not None
                ):
                    event_chunks: list[ProviderCompletionChunk] = []
                    if content_delta is not None and thinking_delta is not None:
                        event_chunks.append(ProviderCompletionChunk(thinking_delta=thinking_delta))
                        thinking_delta = None
                    event_chunks.append(
                        ProviderCompletionChunk(
                            content_delta=content_delta,
                            thinking_delta=thinking_delta,
                            tool_call_deltas=tool_call_deltas,
                        )
                    )
                    chunk_count += len(event_chunks)
                    yield ProviderEvent(*event_chunks)

                if done:
                    usage = utils.reply_usage(WireFormat.OLLAMA, data)
                    done_reason = data.get("done_reason")
                    finish_reason = map_finish_reason(
                        WireFormat.OLLAMA, done_reason if isinstance(done_reason, str) else None
                    )
                    if saw_tool_calls and finish_reason == "stop":
                        finish_reason = "tool_call"
                    chunk_count += 1
                    completed = True
                    yield ProviderEvent(
                        ProviderCompletionChunk(finish_reason=finish_reason, usage=usage)
                    )
                    break
        except BaseException as error:
            active_error = error
            raise
        finally:
            await utils.close_response_after_stream(
                response,
                recorded=close_record,
                completed=completed,
                active_error=active_error,
            )
            logger.debug("ollama_stream_end", total_chunks=chunk_count)
