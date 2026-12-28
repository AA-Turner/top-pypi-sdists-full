"""OpenAI Responses API implementation of `CompletionProvider`."""

import json
import os
from collections.abc import AsyncIterator, Mapping
from typing import Annotated, Any, ClassVar, Literal, Self

import httpx
from pydantic import Field, StringConstraints

from ....core import protocol as core_protocol
from ....session_values import PositiveFiniteSeconds
from ...content import RUNTIME_META_KEY_PREFIX
from ...http_pool import HttpRequestClient, HttpTransportPool
from ...logging import get_logger
from ...model import RuntimeModel
from ..credentials import ProviderCredentialProvider
from ..model_facts import ModelFactSettings
from ..models import (
    CompletionAssistantMessage,
    CompletionAssistantToolCallPart,
    CompletionImageContentPart,
    CompletionRequest,
    CompletionRequestDescription,
    CompletionSamplingParams,
    CompletionUsage,
)
from ..profile import (
    TEXT_AND_IMAGE,
    AdapterCapabilities,
    ReasoningSetting,
    ReasoningSupport,
    WireFormat,
    takes_reasoning_input,
    wire_reasoning,
)
from ..profile import finish_reason as map_finish_reason
from ..retry import RetryConfig
from . import utils
from .host_credential import HostCredential
from .http_stream import HttpStreamProvider
from .stream_normalization import (
    OPENAI_RESPONSES_CALL_ID_META_KEY,
    ProviderCompletionChunk,
    ProviderEvent,
    ProviderToolCallDelta,
    response_identity_chunk,
)

logger = get_logger(__name__)
_DEFAULT_OPENAI_BASE_URL = "https://api.openai.com/v1"
REASONING_ITEM_META_KEY = f"{RUNTIME_META_KEY_PREFIX}openai-responses-reasoning"


def _input_content(
    content: str | list[utils.TextOrImagePart] | None,
) -> str | list[dict[str, Any]]:
    """Map user or tool-output content to Responses input_text and input_image items."""
    if not isinstance(content, list):
        return content or ""
    return [
        {"type": "input_image", "image_url": part.image_url.url}
        if isinstance(part, CompletionImageContentPart)
        else {"type": "input_text", "text": part.text}
        for part in content
    ]


class OpenAIResponsesCompletionConfig(RuntimeModel, ModelFactSettings):
    """Serializable OpenAI Responses construction parameters."""

    # Sends input_image items, maps `response.incomplete` to a cut-off, reads the response usage.
    adapter_capabilities: ClassVar[AdapterCapabilities] = AdapterCapabilities(
        wire=WireFormat.OPENAI_RESPONSES,
        input_modalities=TEXT_AND_IMAGE,
        reports_cutoff=True,
        reports_usage=True,
        structured_output=True,
        max_tokens_required=False,
    )

    type: Literal["openai_responses"] = "openai_responses"
    model: str = "gpt-4.1"
    api_key_env_var: str = "OPENAI_API_KEY"
    base_url: Annotated[str, StringConstraints(strip_whitespace=True)] | None = None
    prompt_cache_key: str | None = None
    # A standard setting (off, low, medium, high, xhigh, max) or the provider's own name.
    reasoning_effort: str | None = None
    reasoning_summary: str | None = "auto"
    # Sent as each request's `max_output_tokens`; None sends none. Core drops a reply cut off at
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

    def configured_reasoning(self) -> str | None:
        return self.reasoning_effort

    def with_reasoning(self, setting: str) -> Self:
        """Copy with standard reasoning `setting` written; inverse of `configured_reasoning`."""
        return self.model_copy(deep=True, update={"reasoning_effort": setting})

    def pinned_max_tokens(self) -> int | None:
        return self.max_tokens


class OpenAIResponsesAPIError(utils.StreamHTTPError):
    """HTTP error returned by the OpenAI Responses API."""

    def __init__(
        self, status_code: int, body: str, *, headers: Mapping[str, str] | None = None
    ) -> None:
        super().__init__(
            f"OpenAI Responses API error {status_code}: {body}",
            status_code=status_code,
            body=body,
            headers=headers,
        )


class OpenAIResponsesCompletionProvider(HttpStreamProvider):
    """OpenAI Responses API adapter implementing CompletionProvider."""

    _LOG_NAME: ClassVar[str] = "openai_responses"
    _CALL_ID_META_KEY: ClassVar[str | None] = OPENAI_RESPONSES_CALL_ID_META_KEY
    _KEEP_EMPTY_TEXT: ClassVar[bool] = True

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
        reasoning_summary: str | None = "auto",
        retry: RetryConfig | None = None,
        http_transport_pool: HttpTransportPool | None = None,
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
        self.reasoning_summary = reasoning_summary
        self._retry = retry or RetryConfig()
        # The host's credential replaces the key, and sends none when it holds none.
        self._credentials = (
            None
            if credentials is None
            else HostCredential(credentials, provider="openai_responses")
        )

    def describe_request(self, request: CompletionRequest) -> CompletionRequestDescription:
        effort = wire_reasoning(
            WireFormat.OPENAI_RESPONSES, self._reasoning, self._reasoning_support, request.reasoning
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
    def from_env(cls, model: str = "gpt-4.1") -> "OpenAIResponsesCompletionProvider":
        """Construct from OPENAI_API_KEY."""
        return cls(api_key=os.environ["OPENAI_API_KEY"], model=model)

    def _key_header(self) -> dict[str, str]:
        """The key's header on every request; none when the host's credential replaces it."""
        return {} if self._credentials is not None else {"Authorization": f"Bearer {self._api_key}"}

    def _stream_path(self) -> str:
        return "/responses"

    def _api_error(
        self, status_code: int, body: str, headers: Mapping[str, str]
    ) -> OpenAIResponsesAPIError:
        return OpenAIResponsesAPIError(status_code, body, headers=headers)

    @staticmethod
    def _event_usage(event: dict[str, Any]) -> CompletionUsage:
        response = event.get("response")
        return utils.reply_usage(
            WireFormat.OPENAI_RESPONSES,
            response.get("usage") if isinstance(response, dict) else None,
        )

    def _chunk_from_event(self, event: dict[str, Any]) -> ProviderCompletionChunk | None:
        event_type = event.get("type")
        match event_type:
            case "response.output_text.delta" | "response.refusal.delta":
                delta = event.get("delta")
                return (
                    ProviderCompletionChunk(content_delta=delta)
                    if isinstance(delta, str) and delta
                    else None
                )
            case "response.output_text.done" if event.get("text") == "":
                return ProviderCompletionChunk(content_delta="")
            case "response.reasoning_text.delta" | "response.reasoning_summary_text.delta":
                delta = event.get("delta")
                return (
                    ProviderCompletionChunk(thinking_delta=delta)
                    if isinstance(delta, str)
                    else None
                )
            case "response.output_item.added":
                item = event.get("item")
                if not isinstance(item, dict) or item.get("type") != "function_call":
                    return None
                output_index = event.get("output_index", 0)
                call_id = item.get("call_id")
                name = item.get("name")
                index = output_index if isinstance(output_index, int) else 0
                call_id = call_id if isinstance(call_id, str) else None
                name = name if isinstance(name, str) else None
                return ProviderCompletionChunk(
                    tool_call_deltas=[
                        ProviderToolCallDelta(
                            index=index,
                            id=call_id,
                            function_name=name,
                        )
                    ]
                )
            case "response.function_call_arguments.delta":
                delta = event.get("delta")
                if not isinstance(delta, str):
                    return None
                output_index = event.get("output_index", 0)
                index = output_index if isinstance(output_index, int) else 0
                return ProviderCompletionChunk(
                    tool_call_deltas=[
                        ProviderToolCallDelta(
                            index=index,
                            arguments_delta=delta,
                        )
                    ]
                )
            case "response.output_item.done":
                item = event.get("item")
                if not isinstance(item, dict) or item.get("type") != "reasoning":
                    return None

                item_id = item.get("id")
                summary = item.get("summary")
                encrypted = item.get("encrypted_content")
                if not (
                    isinstance(item_id, str)
                    and isinstance(summary, list)
                    and isinstance(encrypted, str)
                    and encrypted
                ):
                    return None

                return ProviderCompletionChunk(
                    redacted_thinking=encrypted,
                    thinking_meta={
                        REASONING_ITEM_META_KEY: {
                            "id": item_id,
                            "summary": summary,
                            "model": self.model,
                            "base_url": self._base_url,
                        }
                    },
                )
            case "response.completed":
                response = event.get("response")
                output = response.get("output") if isinstance(response, dict) else None
                has_tool_calls = isinstance(output, list) and any(
                    isinstance(item, dict) and item.get("type") == "function_call"
                    for item in output
                )
                return ProviderCompletionChunk(
                    finish_reason=(
                        "tool_call"
                        if has_tool_calls
                        else map_finish_reason(WireFormat.OPENAI_RESPONSES, "completed")
                    ),
                    usage=self._event_usage(event),
                )
            case "response.incomplete":
                response = event.get("response")
                details = response.get("incomplete_details") if isinstance(response, dict) else None
                reason = details.get("reason") if isinstance(details, dict) else None
                return ProviderCompletionChunk(
                    finish_reason=map_finish_reason(
                        WireFormat.OPENAI_RESPONSES, reason if isinstance(reason, str) else None
                    ),
                    usage=self._event_usage(event),
                )
            case "response.failed" | "error":
                response = event.get("response")
                # A failed response carries its error; an error event nests it, or
                # older servers put it at the top level.
                error = response.get("error") if isinstance(response, dict) else None
                error = error or event.get("error") or event
                error_code = error.get("code") or error.get("type") or "unknown_error"
                error_message = error.get("message") or "Unknown streaming error"
                raise utils.ProviderStreamError(
                    f"OpenAI Responses stream error ({error_code}): {error_message}",
                    retryable=utils.is_retryable_provider_error_code(error_code),
                )
            case _:
                return None

    def _build_payload(self, request: CompletionRequest) -> dict[str, Any]:
        input_items: list[dict[str, Any]] = []
        call_ids = utils.provider_call_ids(request.messages, OPENAI_RESPONSES_CALL_ID_META_KEY)
        replay_reasoning = takes_reasoning_input(
            WireFormat.OPENAI_RESPONSES,
            self._reasoning,
            self._reasoning_support,
            request.reasoning,
        )
        for message in request.messages:
            if message.role == "tool":
                input_items.append(
                    {
                        "type": "function_call_output",
                        "call_id": utils.wire_tool_call_id(message.tool_call_id, call_ids),
                        "output": _input_content(
                            utils.require_text_or_image_content("OpenAI Responses", message.content)
                        ),
                    }
                )
            elif message.role == "user":
                input_items.append(
                    {
                        "type": "message",
                        "role": "user",
                        "content": _input_content(
                            utils.require_text_or_image_content("OpenAI Responses", message.content)
                        ),
                    }
                )
            elif isinstance(message, CompletionAssistantMessage):
                input_items.extend(
                    self._assistant_items(message, call_ids, replay_reasoning=replay_reasoning)
                )
            else:
                text_content = utils.require_text_content(
                    "OpenAI Responses",
                    utils.resource_link_text_fallback(message.content),
                )
                input_items.append(
                    {"type": "message", "role": message.role, "content": text_content or ""}
                )

        payload: dict[str, Any] = {
            "model": self.model,
            "input": input_items,
            "stream": True,
        }
        if request.tools:
            payload["tools"] = [
                {
                    "type": "function",
                    "name": tool.function.name,
                    "description": tool.function.description,
                    "parameters": tool.function.parameters,
                    "strict": False,
                }
                for tool in request.tools
            ]
        effort = wire_reasoning(
            WireFormat.OPENAI_RESPONSES,
            self._reasoning,
            self._reasoning_support,
            request.reasoning,
        )
        if effort is not None:
            payload["reasoning"] = {"effort": effort}
            if self.reasoning_summary is not None and effort != "none":
                payload["reasoning"]["summary"] = self.reasoning_summary
        if replay_reasoning and effort != "none":
            payload["include"] = ["reasoning.encrypted_content"]
        if self._max_tokens is not None:
            payload["max_output_tokens"] = self._max_tokens
        if self._temperature is not None:
            payload["temperature"] = self._temperature
        if self._top_p is not None:
            payload["top_p"] = self._top_p
        if request.response_format is not None:
            payload["text"] = {"format": request.response_format}
        if self._prompt_cache_key is not None:
            payload["prompt_cache_key"] = self._prompt_cache_key
        return payload

    def _assistant_items(
        self,
        message: CompletionAssistantMessage,
        call_ids: dict[str, str],
        *,
        replay_reasoning: bool,
    ) -> list[dict[str, Any]]:
        """The input items of a stored reply, in the order the model wrote its parts.

        A reasoning item goes just before the item that followed it; a reasoning item
        that no item follows is left out, because the API rejects it.
        """
        reply_items: list[dict[str, Any]] = []
        held_reasoning: list[dict[str, Any]] = []
        for segment in utils.assistant_message_segments("OpenAI Responses", message):
            if isinstance(segment, CompletionAssistantToolCallPart):
                reply_items += [
                    *held_reasoning,
                    {
                        "type": "function_call",
                        "call_id": utils.wire_tool_call_id(segment.id, call_ids),
                        "name": segment.function.name,
                        "arguments": segment.function.arguments,
                    },
                ]
                held_reasoning = []
                continue
            if isinstance(segment, list):
                text_content = utils.require_text_content(
                    "OpenAI Responses", utils.segments_content([segment])
                )
                if text_content is None:
                    continue
                if not held_reasoning and reply_items and reply_items[-1]["type"] == "message":
                    reply_items[-1]["content"] += "\n" + text_content
                    continue
                reply_items += [
                    *held_reasoning,
                    {"type": "message", "role": "assistant", "content": text_content},
                ]
                held_reasoning = []
                continue
            if not replay_reasoning:
                continue
            match (segment.meta or {}).get(REASONING_ITEM_META_KEY), segment.content:
                case (
                    {
                        "id": str() as item_id,
                        "summary": list() as summary,
                        "model": self.model,
                        "base_url": self._base_url,
                    },
                    [core_protocol.ReasoningRedactedContent(data=encrypted)],
                ):
                    held_reasoning.append(
                        {
                            "type": "reasoning",
                            "id": item_id,
                            "summary": summary,
                            "encrypted_content": encrypted,
                        }
                    )
        return reply_items or [{"type": "message", "role": "assistant", "content": ""}]

    async def _provider_events(
        self,
        request: CompletionRequest,
        *,
        http_client: HttpRequestClient | None = None,
    ) -> AsyncIterator[ProviderEvent]:
        """Stream the completion using the OpenAI Responses API."""
        payload = self._build_payload(request)

        logger.debug(
            "openai_responses_stream_start",
            model=self.model,
            n_input_items=len(payload["input"]),
        )

        response = await self._open_stream_on(payload, http_client)
        chunk_count = 0
        saw_finish_reason = False
        active_error: BaseException | None = None
        close_record = utils.record_response_close_error(response)

        try:
            async for data in utils.iter_stream_data(response):
                if data == "[DONE]":
                    break

                try:
                    event = json.loads(data)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid OpenAI Responses stream payload: {data}") from exc

                # Lifecycle events (`response.created`, `response.completed`, ...) carry it.
                event_response = event.get("response")
                if isinstance(event_response, dict) and (
                    identity := response_identity_chunk(
                        event_response.get("id"), event_response.get("model")
                    )
                ):
                    yield ProviderEvent(identity)

                chunk = self._chunk_from_event(event)
                if chunk is not None:
                    if chunk.finish_reason is not None:
                        saw_finish_reason = True
                    chunk_count += 1
                    yield ProviderEvent(chunk)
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
            logger.debug("openai_responses_stream_end", total_chunks=chunk_count)
