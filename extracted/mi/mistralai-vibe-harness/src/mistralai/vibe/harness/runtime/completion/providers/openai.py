"""OpenAI Chat Completions API implementation of `CompletionProvider`.

The adapter maps provider-neutral requests to `/chat/completions` payloads and
maps its streamed response, SSE or NDJSON, back to the shared completion stream.
"""

import json
import os
from collections.abc import AsyncIterator, Mapping
from typing import Annotated, Any, ClassVar, Literal, Self

import httpx
from pydantic import Field, StringConstraints, field_validator

from ....core import protocol as core_protocol
from ....session_values import EXPERIMENTAL, PositiveFiniteSeconds
from ...http_pool import HttpRequestClient, HttpTransportPool
from ...logging import get_logger
from ...model import RuntimeModel
from ..credentials import ProviderCredentialProvider
from ..model_facts import ModelFactSettings
from ..models import (
    CompletionAssistantMessage,
    CompletionReasoningPart,
    CompletionRequest,
    CompletionRequestDescription,
    CompletionSamplingParams,
    CompletionToolMessage,
    CompletionUsage,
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
from ..retry import RetryConfig
from . import utils
from .host_credential import HostCredential
from .http_stream import HttpStreamProvider
from .stream_normalization import (
    OPENAI_CALL_ID_META_KEY,
    ProviderCompletionChunk,
    ProviderEvent,
    ProviderToolCallDelta,
    response_identity_chunk,
)

logger = get_logger(__name__)
_DEFAULT_OPENAI_BASE_URL = "https://api.openai.com/v1"
# The fields a Chat Completions message already has, which cannot carry its reasoning.
_MESSAGE_FIELDS = frozenset(
    {"role", "content", "name", "tool_calls", "tool_call_id", "function_call", "refusal", "audio"}
)


class OpenAICompletionConfig(RuntimeModel, ModelFactSettings):
    """Serializable OpenAI Chat Completions construction parameters."""

    # Sends image parts, maps `length` to a cut-off, asks for usage with `include_usage`.
    adapter_capabilities: ClassVar[AdapterCapabilities] = AdapterCapabilities(
        wire=WireFormat.OPENAI_CHAT,
        input_modalities=TEXT_AND_IMAGE,
        reports_cutoff=True,
        reports_usage=True,
        structured_output=True,
        max_tokens_required=False,
    )

    type: Literal["openai"] = "openai"
    model: str = "gpt-4.1"
    api_key_env_var: str = "OPENAI_API_KEY"
    base_url: Annotated[str, StringConstraints(strip_whitespace=True)] | None = None
    prompt_cache_key: str | None = None
    # A standard setting (off, low, medium, high, xhigh, max) or the provider's own name.
    reasoning_effort: str | None = None
    # Sent as each request's `max_completion_tokens`; None sends none. Core drops a reply cut off at
    # the cap and asks again for a shorter one, up to the turn policy's output_limit_retries.
    # Omitted when unset so Workflow workers that predate the field still accept the config.
    max_tokens: Annotated[int | None, Field(gt=0)] = Field(
        default=None, exclude_if=lambda value: value is None
    )
    timeout: PositiveFiniteSeconds = 60.0
    temperature: Annotated[float | None, Field(ge=0, le=2)] = None
    top_p: Annotated[float | None, Field(ge=0, le=1)] = Field(
        default=None, exclude_if=lambda value: value is None
    )
    response_format: dict[str, object] | None = None
    retry: RetryConfig = Field(default_factory=RetryConfig)
    # Whether the endpoint takes images in a tool message. The Chat Completions spec allows only
    # text there, so this is off: a tool result sends `[Image]` in place of each image. An endpoint
    # that takes them sets it to True.
    tool_result_images: bool = False
    # The field of a streamed delta and of an assistant message that carries the model's
    # reasoning, such as `reasoning_content` or `reasoning`. When set, the reasoning is read from
    # it and an earlier reply's reasoning text is sent back in it. Unset, reasoning is read from
    # `reasoning_content` and never sent back. Omitted when unset so Workflow workers that predate
    # the field still accept the config.
    # Experimental.
    reasoning_field: Annotated[str, StringConstraints(pattern=r"^\w+$")] | None = Field(
        default=None, exclude_if=lambda value: value is None, json_schema_extra=EXPERIMENTAL
    )

    @field_validator("reasoning_field")
    @classmethod
    def _not_a_message_field(cls, value: str | None) -> str | None:
        if value in _MESSAGE_FIELDS:
            raise ValueError(f"reasoning_field cannot be the message field {value!r}")
        return value

    def configured_reasoning(self) -> str | None:
        return self.reasoning_effort

    def with_reasoning(self, setting: str) -> Self:
        """Copy with standard reasoning `setting` written; inverse of `configured_reasoning`."""
        return self.model_copy(deep=True, update={"reasoning_effort": setting})

    def pinned_max_tokens(self) -> int | None:
        return self.max_tokens


class OpenAIAPIError(utils.StreamHTTPError):
    """HTTP error returned by an OpenAI Completion-like API."""

    def __init__(
        self, status_code: int, body: str, *, headers: Mapping[str, str] | None = None
    ) -> None:
        super().__init__(
            f"OpenAI Completion-like API error {status_code}: {body}",
            status_code=status_code,
            body=body,
            headers=headers,
        )


def _completion_messages_to_openai_messages(
    request: CompletionRequest, *, tool_result_images: bool, reasoning_field: str | None = None
) -> list[dict[str, Any]]:
    converted: list[dict[str, Any]] = []
    call_ids = utils.provider_call_ids(request.messages, OPENAI_CALL_ID_META_KEY)
    for message in request.messages:
        if not isinstance(message, CompletionAssistantMessage):
            update: dict[str, Any]
            if isinstance(message, CompletionToolMessage):
                # A tool result's images stay in the tool message, never in a user message:
                # content a tool returns must not reach the model with the user's authority.
                update = {
                    "content": utils.tool_result_content(
                        "OpenAI Chat Completions", message.content, images=tool_result_images
                    ),
                    "tool_call_id": utils.wire_tool_call_id(message.tool_call_id, call_ids),
                }
            else:
                update = {"content": utils.resource_link_text_fallback(message.content)}
            converted.append(message.model_copy(update=update).model_dump(exclude_none=True))
            continue
        content, tool_calls = utils.split_assistant_message_without_reasoning(
            "OpenAI Chat Completions",
            message,
        )
        assistant: dict[str, Any] = {"role": "assistant"}
        if reasoning_field is not None and (reasoning := _reasoning_text(message)):
            assistant[reasoning_field] = reasoning
        if content is not None:
            assistant["content"] = (
                [part.model_dump() for part in content] if isinstance(content, list) else content
            )
        if tool_calls:
            assistant["tool_calls"] = [
                {
                    "id": utils.wire_tool_call_id(tool_call.id, call_ids),
                    "type": "function",
                    "function": tool_call.function.model_dump(),
                }
                for tool_call in tool_calls
            ]
        converted.append(assistant)
    return converted


def _reasoning_text(message: CompletionAssistantMessage) -> str:
    """The reasoning text of an assistant message, its parts joined in order."""
    return "".join(
        item.text
        for part in message.content
        if isinstance(part, CompletionReasoningPart)
        for item in part.content
        if isinstance(item, core_protocol.ReasoningTextContent)
    )


class OpenAICompletionProvider(HttpStreamProvider):
    """Stream completions from an OpenAI-compatible Chat Completions API."""

    _LOG_NAME: ClassVar[str] = "openai"
    _CALL_ID_META_KEY: ClassVar[str | None] = OPENAI_CALL_ID_META_KEY

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4.1",
        *,
        base_url: str = _DEFAULT_OPENAI_BASE_URL,
        timeout: float = 60.0,
        temperature: float | None = None,
        top_p: float | None = None,
        max_tokens: int | None = None,
        client: httpx.AsyncClient | None = None,
        prompt_cache_key: str | None = None,
        reasoning: ReasoningSetting | None = None,
        reasoning_support: ReasoningSupport | None = None,
        retry: RetryConfig | None = None,
        tool_result_images: bool = False,
        http_transport_pool: HttpTransportPool | None = None,
        reasoning_field: str | None = None,
        credentials: ProviderCredentialProvider | None = None,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._timeout = utils.bounded_wait_from_timeout(timeout, name="timeout")
        self._temperature = temperature
        self._top_p = top_p
        self._max_tokens = max_tokens
        self._client = client
        self._owns_client = client is None
        self._http_transport_pool = http_transport_pool
        self._model = model
        self._prompt_cache_key = prompt_cache_key
        self._reasoning: ReasoningSetting | None = reasoning
        self._reasoning_support = reasoning_support
        self._retry = retry or RetryConfig()
        # The host's credential replaces the key, and sends none when it holds none.
        self._credentials = (
            None if credentials is None else HostCredential(credentials, provider="openai")
        )
        self._tool_result_images = tool_result_images
        self._reasoning_field = reasoning_field

    def describe_request(self, request: CompletionRequest) -> CompletionRequestDescription:
        effort = wire_reasoning(
            WireFormat.OPENAI_CHAT, self._reasoning, self._reasoning_support, request.reasoning
        )
        return CompletionRequestDescription(
            sampling=CompletionSamplingParams(
                max_tokens=self._max_tokens,
                temperature=self._temperature,
                top_p=self._top_p,
                reasoning_level=effort if isinstance(effort, str) else None,
            ),
            output_type=utils.output_type(request.response_format),
            request_stream=True,
        )

    @classmethod
    def from_env(cls, model: str = "gpt-4.1") -> "OpenAICompletionProvider":
        """Construct from OPENAI_API_KEY."""
        return cls(api_key=os.environ["OPENAI_API_KEY"], model=model)

    def _key_header(self) -> dict[str, str]:
        """The key's header on every request; none when the host's credential replaces it."""
        return {} if self._credentials is not None else {"Authorization": f"Bearer {self._api_key}"}

    def _stream_path(self) -> str:
        return "/chat/completions"

    def _api_error(self, status_code: int, body: str, headers: Mapping[str, str]) -> OpenAIAPIError:
        return OpenAIAPIError(status_code, body, headers=headers)

    def _chunks_from_choice(self, choice: dict[str, Any]) -> list[ProviderCompletionChunk]:
        delta = choice.get("delta") or {}
        content_delta = delta.get("content")
        if not isinstance(content_delta, str):
            content_delta = None

        thinking_delta = delta.get(self._reasoning_field or "reasoning_content")
        if not isinstance(thinking_delta, str):
            thinking_delta = None

        tool_call_deltas: list[ProviderToolCallDelta] | None = None
        raw_tool_calls = delta.get("tool_calls")
        if isinstance(raw_tool_calls, list) and raw_tool_calls:
            tool_call_deltas = []
            for raw_tool_call in raw_tool_calls:
                if not isinstance(raw_tool_call, dict):
                    continue
                function = raw_tool_call.get("function")
                function_name = None
                arguments_delta = None
                if isinstance(function, dict):
                    if isinstance(function.get("name"), str):
                        function_name = function["name"]
                    if isinstance(function.get("arguments"), str):
                        arguments_delta = function["arguments"]

                index = raw_tool_call.get("index", 0)
                if not isinstance(index, int):
                    index = 0

                tool_call_deltas.append(
                    ProviderToolCallDelta(
                        index=index,
                        id=raw_tool_call.get("id")
                        if isinstance(raw_tool_call.get("id"), str)
                        else None,
                        function_name=function_name,
                        arguments_delta=arguments_delta,
                    )
                )
            if not tool_call_deltas:
                tool_call_deltas = None

        raw_finish = choice.get("finish_reason")
        finish_reason = (
            map_finish_reason(WireFormat.OPENAI_CHAT, raw_finish)
            if isinstance(raw_finish, str)
            else None
        )

        if (
            content_delta is None
            and thinking_delta is None
            and tool_call_deltas is None
            and finish_reason is None
        ):
            return []

        if content_delta is not None and thinking_delta is not None:
            return [
                ProviderCompletionChunk(thinking_delta=thinking_delta),
                ProviderCompletionChunk(
                    content_delta=content_delta,
                    tool_call_deltas=tool_call_deltas,
                    finish_reason=finish_reason,
                ),
            ]

        return [
            ProviderCompletionChunk(
                content_delta=content_delta,
                thinking_delta=thinking_delta,
                tool_call_deltas=tool_call_deltas,
                finish_reason=finish_reason,
            )
        ]

    async def _provider_events(
        self,
        request: CompletionRequest,
        *,
        http_client: HttpRequestClient | None = None,
    ) -> AsyncIterator[ProviderEvent]:
        """Stream the completion using an OpenAI Completion-like API."""
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": _completion_messages_to_openai_messages(
                request,
                tool_result_images=self._tool_result_images,
                reasoning_field=self._reasoning_field,
            ),
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if request.tools:
            payload["tools"] = [tool.model_dump() for tool in request.tools]
        effort = wire_reasoning(
            WireFormat.OPENAI_CHAT, self._reasoning, self._reasoning_support, request.reasoning
        )
        if effort is not None:
            payload["reasoning_effort"] = effort
        if self._max_tokens is not None:
            payload["max_completion_tokens"] = self._max_tokens
        if self._temperature is not None:
            payload["temperature"] = self._temperature
        if self._top_p is not None:
            payload["top_p"] = self._top_p
        if request.response_format is not None:
            payload["response_format"] = request.response_format
        if self._prompt_cache_key is not None:
            payload["prompt_cache_key"] = self._prompt_cache_key

        logger.debug(
            "openai_stream_start",
            model=self.model,
            n_messages=len(payload["messages"]),
        )

        response = await self._open_stream_on(payload, http_client)
        chunk_count = 0
        saw_finish_reason = False
        # An aborted reply is failed once the stream ends: its usage comes in a later chunk.
        aborted = False
        last_usage: CompletionUsage | None = None
        active_error: BaseException | None = None
        close_record = utils.record_response_close_error(response)

        try:
            async for data in utils.iter_stream_data(response):
                if data == "[DONE]":
                    break

                try:
                    chunk_data = json.loads(data)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid OpenAI stream payload: {data}") from exc

                if identity := response_identity_chunk(
                    chunk_data.get("id"), chunk_data.get("model")
                ):
                    yield ProviderEvent(identity)

                error = chunk_data.get("error")
                if error is not None:
                    if isinstance(error, dict):
                        error_code = error.get("code", "unknown_error")
                        error_message = error.get("message", "Unknown streaming error")
                    else:
                        error_code = "unknown_error"
                        error_message = str(error)
                    raise utils.ProviderStreamError(
                        f"OpenAI Chat stream error ({error_code}): {error_message}",
                        retryable=utils.is_retryable_provider_error_code(error_code),
                    )

                raw_usage = chunk_data.get("usage")
                usage = (
                    None
                    if raw_usage is None
                    else utils.reply_usage(WireFormat.OPENAI_CHAT, raw_usage)
                )
                last_usage = usage or last_usage

                chunks: list[ProviderCompletionChunk] = []
                choices = chunk_data.get("choices")
                if isinstance(choices, list) and choices:
                    choice = choices[0]
                    if isinstance(choice, dict):
                        if choice.get("finish_reason") == utils.ABORTED_FINISH_REASON:
                            aborted = True
                            choice = {**choice, "finish_reason": None}
                        chunks = self._chunks_from_choice(choice)

                if chunks:
                    if any(chunk.finish_reason is not None for chunk in chunks):
                        saw_finish_reason = True
                    if usage is not None:
                        chunks[-1] = chunks[-1].model_copy(update={"usage": usage})
                    chunk_count += len(chunks)
                    yield ProviderEvent(*chunks)
                elif usage is not None:
                    yield ProviderEvent(ProviderCompletionChunk(usage=usage))
            if aborted:
                raise utils.aborted_reply_error("OpenAI Chat", last_usage)
        except BaseException as error:
            active_error = error
            raise
        finally:
            await utils.close_response_after_stream(
                response,
                recorded=close_record,
                completed=saw_finish_reason and active_error is None,
                active_error=active_error,
            )
            logger.debug("openai_stream_end", total_chunks=chunk_count)
