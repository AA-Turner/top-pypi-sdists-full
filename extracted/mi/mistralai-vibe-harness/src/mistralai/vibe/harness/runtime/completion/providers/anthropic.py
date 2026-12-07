"""Anthropic Messages API implementation of `CompletionProvider`.

The adapter maps provider-neutral requests to Anthropic payloads and maps its
streamed response, SSE or NDJSON, back to the shared completion stream.
"""

import json
import os
import re
from collections.abc import AsyncIterator, Mapping, Sequence
from contextvars import ContextVar
from typing import Annotated, Any, ClassVar, Literal

import httpx
from pydantic import Field, StringConstraints

from ....core import protocol as core_protocol
from ...http_pool import HttpRequestClient, HttpTransportPool
from ...logging import get_logger
from ...model import RuntimeModel
from ..model_facts import ModelFactSettings
from ..models import (
    CompletionAssistantMessage,
    CompletionImageContentPart,
    CompletionMessage,
    CompletionReasoningPart,
    CompletionRequest,
    CompletionRequestDescription,
    CompletionSamplingParams,
    CompletionStreamItem,
    CompletionSystemMessage,
    CompletionToolDefinition,
    CompletionToolMessage,
    CompletionUserMessage,
    UnsupportedCompletionRequestError,
)
from ..profile import (
    REQUIRED_MAX_TOKENS_FALLBACK,
    TEXT_AND_IMAGE,
    AdapterCapabilities,
    ReasoningSetting,
    ReasoningSupport,
    RequestReasoning,
    WireFormat,
    anthropic_thinking_fields,
    binds_thinking_blocks,
    request_reasoning,
)
from ..profile import finish_reason as map_finish_reason
from ..provider import DescribedCompletionProvider
from ..retry import RetryConfig
from . import utils
from .stream_normalization import (
    ANTHROPIC_CALL_ID_META_KEY,
    ProviderCompletionChunk,
    ProviderEvent,
    ProviderToolCallDelta,
    provider_events_to_completion_stream,
    response_identity_chunk,
)

logger = get_logger(__name__)

_DEFAULT_ANTHROPIC_BASE_URL = "https://api.anthropic.com"
_ANTHROPIC_API_VERSION = "2023-06-01"
_BETA_FEATURES = (
    "interleaved-thinking-2025-05-14,"
    "fine-grained-tool-streaming-2025-05-14,"
    "prompt-caching-2024-07-31,"
    "context-1m-2025-08-07"
)
_CACHEABLE_BLOCK_TYPES = frozenset({"text", "image", "tool_result"})
# How long Anthropic keeps a cached prompt prefix after its last use. "5m" is the API's default
# and sends no `ttl`; "1h" writes cost more (2x the input price instead of 1.25x), but a request
# after a pause of 5 to 60 minutes reads the prefix instead of writing all of it again.
_CacheTTL = Literal["5m", "1h"]
# With thinking on, and only on a model that takes it (binds_thinking_blocks), a
# replayed thinking block whose earlier context changed is dropped instead of
# failing the request. The field needs this beta.
_THINKING_BINDING_BETA = "thinking-binding-controls-2026-08-01"
_THINKING_BLOCK_BINDING: dict[str, Any] = {"prefix_mismatch_behavior": "drop_block"}
# Reasoning metadata key for the signature of the thinking block a part ends.
# It is Anthropic's own key so another provider's signature is never sent here.
SIGNATURE_META_KEY = "anthropic_signature"


class AnthropicCompletionConfig(RuntimeModel, ModelFactSettings):
    """Serializable Anthropic Messages construction parameters."""

    # Sends image blocks, maps `max_tokens` to a cut-off, reads usage; the API needs `max_tokens`.
    adapter_capabilities: ClassVar[AdapterCapabilities] = AdapterCapabilities(
        wire=WireFormat.ANTHROPIC,
        input_modalities=TEXT_AND_IMAGE,
        reports_cutoff=True,
        reports_usage=True,
        structured_output=True,
        max_tokens_required=True,
    )

    type: Literal["anthropic"] = "anthropic"
    model: str = "claude-sonnet-4-5"
    api_key_env_var: str = "ANTHROPIC_API_KEY"
    base_url: Annotated[str, StringConstraints(strip_whitespace=True)] | None = None
    # Sent as each request's `max_tokens`; None sends the model's max output.
    # Core drops a reply cut off at max_tokens and asks again for a shorter one, up to the turn
    # policy's output_limit_retries (6 by default). Then a cut-off answer ends the turn with stop
    # reason "output_limit".
    max_tokens: Annotated[int | None, Field(gt=0)] = None
    # A standard setting (off, low, medium, high, xhigh, max) or "disabled".
    thinking: str | None = None
    # The lifetime of the prompt cache's breakpoints: on the system prompt and the last user
    # message of each request. Omitted when "5m", so a worker on a harness that predates the field
    # still accepts the config.
    cache_ttl: Literal["5m", "1h"] = Field(default="5m", exclude_if=lambda value: value == "5m")
    response_format: dict[str, object] | None = None
    retry: RetryConfig = Field(default_factory=RetryConfig)

    def configured_reasoning(self) -> str | None:
        return self.thinking

    def pinned_max_tokens(self) -> int | None:
        return self.max_tokens


class AnthropicAPIError(utils.StreamHTTPError):
    """HTTP error returned by the Anthropic Messages API."""

    def __init__(
        self, status_code: int, body: str, *, headers: Mapping[str, str] | None = None
    ) -> None:
        super().__init__(
            f"Anthropic Messages API error {status_code}: {body}",
            status_code=status_code,
            body=body,
            headers=headers,
        )


def _sanitize_tool_call_id(tool_id: str | None) -> str:
    """Anthropic tool ids must match ``[a-zA-Z0-9_-]+``."""
    return re.sub(r"[^a-zA-Z0-9_-]", "_", tool_id or "")


def _content_blocks(
    content: str | list[utils.TextOrImagePart] | None,
) -> str | list[dict[str, Any]]:
    """Map user or tool-result content to Anthropic text and image blocks.

    Text stays a plain string. With images, each text part becomes a text block;
    blank text is left out because the API rejects empty text blocks.
    """
    if not isinstance(content, list):
        return content or ""
    return [
        _image_block(part)
        if isinstance(part, CompletionImageContentPart)
        else {"type": "text", "text": part.text}
        for part in content
        if isinstance(part, CompletionImageContentPart) or part.text.strip()
    ]


def _image_block(part: CompletionImageContentPart) -> dict[str, Any]:
    url = part.image_url.url
    if inline := utils.split_base64_data_uri(url):
        media_type, data = inline
        return {
            "type": "image",
            "source": {"type": "base64", "media_type": media_type, "data": data},
        }
    if url.startswith(("https://", "http://")):
        return {"type": "image", "source": {"type": "url", "url": url}}
    raise UnsupportedCompletionRequestError(
        "Anthropic takes images as base64 data URIs or HTTP(S) URLs"
    )


class _AnthropicRequestMapper:
    """Convert provider-neutral messages and tools to Anthropic payload values."""

    def prepare_messages(
        self, messages: Sequence[CompletionMessage]
    ) -> tuple[str | None, list[dict[str, Any]]]:
        """Return ``(system_prompt, converted_messages)``.

        Anthropic carries the system prompt out-of-band (top-level ``system``),
        and tool results are ``user`` messages containing ``tool_result``
        blocks, merged into the preceding user turn when adjacent.
        """
        system_parts: list[str] = []
        converted: list[dict[str, Any]] = []
        call_ids = utils.provider_call_ids(messages, ANTHROPIC_CALL_ID_META_KEY)

        for msg in messages:
            if isinstance(msg, CompletionSystemMessage):
                if msg.content:
                    system_parts.append(msg.content)
            elif isinstance(msg, CompletionUserMessage):
                converted.append(
                    {
                        "role": "user",
                        "content": _content_blocks(
                            utils.require_text_or_image_content("Anthropic", msg.content)
                        ),
                    }
                )
            elif isinstance(msg, CompletionAssistantMessage):
                converted.append(self._convert_assistant_message(msg, call_ids))
            elif isinstance(msg, CompletionToolMessage):
                self._append_tool_result(converted, msg, call_ids)

        system_prompt = "\n\n".join(system_parts) if system_parts else None
        return system_prompt, converted

    def _convert_assistant_message(
        self, msg: CompletionAssistantMessage, call_ids: dict[str, str]
    ) -> dict[str, Any]:
        # Signed and redacted thinking go back unchanged, first and in the order the API
        # returned them.
        utils.require_terminal_assistant_tool_calls("Anthropic", msg)
        content: list[dict[str, Any]] = _thinking_blocks(msg.content)
        visible_content, tool_calls = utils.split_assistant_message_without_reasoning(
            "Anthropic", msg
        )
        text_content = utils.require_text_content("Anthropic", visible_content)
        if text_content:
            content.append({"type": "text", "text": text_content})
        for tc in tool_calls:
            try:
                tool_input = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                tool_input = {}
            content.append(
                {
                    "type": "tool_use",
                    "id": _sanitize_tool_call_id(utils.wire_tool_call_id(tc.id, call_ids)),
                    "name": tc.function.name,
                    "input": tool_input,
                }
            )
        return {"role": "assistant", "content": content if content else ""}

    def _append_tool_result(
        self,
        converted: list[dict[str, Any]],
        msg: CompletionToolMessage,
        call_ids: dict[str, str],
    ) -> None:
        tool_result = {
            "type": "tool_result",
            "tool_use_id": _sanitize_tool_call_id(
                utils.wire_tool_call_id(msg.tool_call_id, call_ids)
            ),
            "content": _content_blocks(
                utils.require_text_or_image_content("Anthropic", msg.content)
            ),
        }

        if not converted or converted[-1]["role"] != "user":
            converted.append({"role": "user", "content": [tool_result]})
            return

        existing_content = converted[-1]["content"]
        if isinstance(existing_content, str):
            converted[-1]["content"] = (
                [{"type": "text", "text": existing_content}, tool_result]
                if existing_content
                else [tool_result]
            )
        else:
            existing_content.append(tool_result)

    def prepare_tools(
        self, tools: list[CompletionToolDefinition] | None
    ) -> list[dict[str, Any]] | None:
        if not tools:
            return None
        return [
            {
                "name": tool.function.name,
                "description": tool.function.description,
                "input_schema": tool.function.parameters,
            }
            for tool in tools
        ]


def _thinking_blocks(parts: Sequence[object]) -> list[dict[str, Any]]:
    """Rebuild the signed and redacted thinking blocks of an assistant message, in order.

    A thinking block streams as a run of reasoning parts whose last part holds
    the block's signature. A redacted block is one part marked as Anthropic's and
    goes back as received. Runs without a signature (another provider's
    reasoning, or a cut-off block) and redacted reasoning without the marker
    (another provider's opaque reasoning) are left out: the API rejects them.
    """
    blocks: list[dict[str, Any]] = []
    run: list[str] | None = []
    for part in parts:
        if not isinstance(part, CompletionReasoningPart):
            run = []
            continue
        if any(isinstance(item, core_protocol.ReasoningRedactedContent) for item in part.content):
            if utils.is_anthropic_redacted_reasoning(part):
                blocks.extend(_redacted_thinking_blocks(part))
            run = []
            continue
        texts = [
            item.text
            for item in part.content
            if isinstance(item, core_protocol.ReasoningTextContent)
        ]
        if run is not None and len(texts) == len(part.content):
            run.extend(texts)
        else:
            run = None
        if part.meta is None or SIGNATURE_META_KEY not in part.meta:
            continue
        signature = part.meta[SIGNATURE_META_KEY]
        if run is not None and isinstance(signature, str) and signature:
            blocks.append({"type": "thinking", "thinking": "".join(run), "signature": signature})
        run = []
    return blocks


def _redacted_thinking_blocks(part: CompletionReasoningPart) -> list[dict[str, Any]]:
    """The `redacted_thinking` blocks of a part marked as Anthropic's."""
    return [
        {"type": "redacted_thinking", "data": item.data}
        for item in part.content
        if isinstance(item, core_protocol.ReasoningRedactedContent)
    ]


def _refusal_detail(stop_details: object) -> str:
    """Describe a refusal with the category and explanation Anthropic gave, if any."""
    details = stop_details if isinstance(stop_details, dict) else {}
    detail = "the model declined to respond to this request"
    if category := details.get("category"):
        detail += f" (category: {category})"
    if explanation := details.get("explanation"):
        detail += f": {explanation}"
    return detail


class _ThinkingBlockStream:
    """Stream thinking text live and attach each block's signature to its end.

    The signature arrives after the block's text, so the latest text delta of a
    block is held back until the block ends and then carries the signature in
    its metadata. Every block ends with a part holding the key, so text of two
    blocks never merges into one part.
    """

    def __init__(self) -> None:
        self._held: dict[int, str] = {}
        self._signatures: dict[int, str] = {}
        self._open: set[int] = set()

    def feed(self, data: dict[str, Any]) -> list[ProviderCompletionChunk] | None:
        """Return the chunks for a thinking event, or None for any other event."""
        index = data.get("index", 0)
        match data.get("type"):
            case "content_block_start" if data.get("content_block", {}).get("type") == "thinking":
                self._open.add(index)
                return self._text(index, data["content_block"].get("thinking", ""))
            case "content_block_start" if (
                data.get("content_block", {}).get("type") == "redacted_thinking"
            ):
                return [_redacted_thinking_chunk(data["content_block"])]
            case "content_block_delta":
                delta = data.get("delta", {})
                match delta.get("type"):
                    case "thinking_delta":
                        self._open.add(index)
                        return self._text(index, delta.get("thinking", ""))
                    case "signature_delta":
                        self._open.add(index)
                        signature = self._signatures.get(index, "") + delta.get("signature", "")
                        self._signatures[index] = signature
                        return []
                    case _:
                        return None
            case "content_block_stop" if index in self._open:
                self._open.discard(index)
                return self._end(index)
            case _:
                return None

    def finish(self) -> list[ProviderCompletionChunk]:
        """End blocks the stream left open."""
        return [chunk for index in sorted(self._open) for chunk in self._end(index)]

    def _text(self, index: int, text: str) -> list[ProviderCompletionChunk]:
        if not text:
            return []
        held = self._held.get(index)
        self._held[index] = text
        return [] if held is None else [ProviderCompletionChunk(thinking_delta=held)]

    def _end(self, index: int) -> list[ProviderCompletionChunk]:
        self._open.discard(index)
        held = self._held.pop(index, None)
        signature = self._signatures.pop(index, None) or None
        if held is None:
            # A signed block with no text has nothing to carry its signature.
            return []
        return [
            ProviderCompletionChunk(
                thinking_delta=held, thinking_meta={SIGNATURE_META_KEY: signature}
            )
        ]


def _redacted_thinking_chunk(block: dict[str, Any]) -> ProviderCompletionChunk:
    """Carry a `redacted_thinking` block's opaque data, which arrives whole in its start event."""
    data = block.get("data")
    if not isinstance(data, str) or not data:
        raise utils.ProviderStreamError("Anthropic sent a redacted_thinking block without data")
    return ProviderCompletionChunk(
        redacted_thinking=data,
        thinking_meta={utils.ANTHROPIC_REDACTED_THINKING_META_KEY: True},
    )


class _ToolUseStartInputs:
    """Carry a tool_use block's start input when the stream sends no input deltas.

    Anthropic opens a tool_use block with its `input` (always `{}` when streaming) and
    then streams the real input as `input_json_delta` fragments. A call to a tool that
    takes no arguments streams no non-empty fragment, so the block's input is the
    start input and its arguments are `{}`, not an empty string.
    """

    def __init__(self) -> None:
        self._pending: dict[int, str] = {}

    def observe(self, data: dict[str, Any]) -> ProviderCompletionChunk | None:
        index = data.get("index", 0)
        match data.get("type"):
            case "content_block_start":
                block = data.get("content_block", {})
                if block.get("type") == "tool_use":
                    self._pending[index] = json.dumps(block.get("input") or {})
            case "content_block_delta":
                delta = data.get("delta", {})
                if delta.get("type") == "input_json_delta" and delta.get("partial_json"):
                    self._pending.pop(index, None)
            case "content_block_stop":
                if (start_input := self._pending.pop(index, None)) is not None:
                    return ProviderCompletionChunk(
                        tool_call_deltas=[
                            ProviderToolCallDelta(index=index, arguments_delta=start_input)
                        ]
                    )
            case _:
                pass
        return None


_ACTIVE_POOLED_CLIENT: ContextVar[HttpRequestClient | None] = ContextVar(
    "_anthropic_active_pooled_client", default=None
)


class AnthropicCompletionProvider(DescribedCompletionProvider):
    """Anthropic Messages API adapter implementing CompletionProvider."""

    def __init__(
        self,
        api_key: str,
        model: str = "claude-sonnet-4-5",
        *,
        base_url: str = _DEFAULT_ANTHROPIC_BASE_URL,
        timeout: float = 60.0,
        max_tokens: int = REQUIRED_MAX_TOKENS_FALLBACK,
        reasoning: ReasoningSetting | None = None,
        reasoning_support: ReasoningSupport | None = None,
        client: httpx.AsyncClient | None = None,
        retry: RetryConfig | None = None,
        cache_ttl: _CacheTTL = "5m",
        http_transport_pool: HttpTransportPool | None = None,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._client = client
        self._owns_client = client is None
        self._http_transport_pool = http_transport_pool
        self._mapper = _AnthropicRequestMapper()
        self._model = model
        self.max_tokens = max_tokens
        self._reasoning: ReasoningSetting | None = reasoning
        self._reasoning_support = reasoning_support
        self._retry = retry or RetryConfig()
        self._cache_ttl: _CacheTTL = cache_ttl
        self._warned_cache_ttl_dropped = False

    @property
    def model(self) -> str:
        return self._model

    def describe_request(self, request: CompletionRequest) -> CompletionRequestDescription:
        effort = self._thinking_fields(request.reasoning).get("output_config", {}).get("effort")
        return CompletionRequestDescription(
            sampling=CompletionSamplingParams(
                max_tokens=self.max_tokens,
                reasoning_level=effort if isinstance(effort, str) else None,
            ),
            output_type=utils.output_type(request.response_format),
        )

    @property
    def client(self) -> httpx.AsyncClient:
        """Lazy-initialize the HTTP client on first access."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                timeout=httpx.Timeout(self._timeout),
                headers={
                    "x-api-key": self._api_key,
                    "anthropic-version": _ANTHROPIC_API_VERSION,
                    "anthropic-beta": _BETA_FEATURES,
                    "Content-Type": "application/json",
                },
            )
        return self._client

    @classmethod
    def from_env(cls, model: str = "claude-sonnet-4-5") -> "AnthropicCompletionProvider":
        """Construct from ANTHROPIC_API_KEY."""
        return cls(api_key=os.environ["ANTHROPIC_API_KEY"], model=model)

    def _apply_thinking_config(
        self, payload: dict[str, Any], requested: RequestReasoning | None
    ) -> None:
        """Set `max_tokens`, and thinking when this request reasons."""
        payload["max_tokens"] = self.max_tokens
        payload.update(self._thinking_fields(requested))

    def _thinking_fields(self, requested: RequestReasoning | None) -> dict[str, dict[str, object]]:
        """The thinking fields this request sends."""
        setting = request_reasoning(
            WireFormat.ANTHROPIC, self._reasoning, self._reasoning_support, requested
        )
        return anthropic_thinking_fields(setting, self._reasoning_support, self.max_tokens)

    def _cache_control(self) -> dict[str, str]:
        """A cache breakpoint, with its `ttl` only when it is not the API's 5-minute default."""
        if self._cache_ttl == "5m":
            return {"type": "ephemeral"}
        return {"type": "ephemeral", "ttl": self._cache_ttl}

    def _build_system_blocks(self, system_prompt: str | None) -> list[dict[str, Any]]:
        if not system_prompt:
            return []
        return [
            {
                "type": "text",
                "text": system_prompt,
                "cache_control": self._cache_control(),
            }
        ]

    def _add_cache_control_to_last_user_message(self, messages: list[dict[str, Any]]) -> None:
        if not messages:
            return
        last_message = messages[-1]
        if last_message.get("role") != "user":
            return
        content = last_message.get("content")
        if isinstance(content, str) and content.strip():
            # A breakpoint sits on a block: plain text becomes one text block to carry it.
            last_message["content"] = [
                {"type": "text", "text": content, "cache_control": self._cache_control()}
            ]
            return
        if not isinstance(content, list) or not content:
            return
        last_block = content[-1]
        if last_block.get("type") in _CACHEABLE_BLOCK_TYPES:
            last_block["cache_control"] = self._cache_control()

    def _build_payload(
        self,
        *,
        system_prompt: str | None,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None,
        response_format: dict[str, Any] | None = None,
        reasoning: RequestReasoning | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": True,
        }
        self._apply_thinking_config(payload, reasoning)
        thinking = payload.get("thinking")
        if (
            isinstance(thinking, dict)
            and thinking.get("type") != "disabled"
            and binds_thinking_blocks(self.model)
        ):
            thinking["block_binding"] = dict(_THINKING_BLOCK_BINDING)
        if response_format is not None:
            output_config = payload.setdefault("output_config", {})
            output_config["format"] = response_format
        if system_blocks := self._build_system_blocks(system_prompt):
            payload["system"] = system_blocks
        if tools:
            payload["tools"] = tools
        self._add_cache_control_to_last_user_message(messages)
        return payload

    async def _open_stream(self, payload: dict[str, Any]) -> httpx.Response:
        """Open the Anthropic streaming response with bounded retry."""
        active_client = _ACTIVE_POOLED_CLIENT.get() or self.client
        async for attempt in utils.build_stream_open_retrying(
            config=self._retry, log_event="anthropic_stream_retry", model=self.model
        ):
            with attempt:
                request = active_client.build_request(
                    "POST",
                    "/v1/messages",
                    json=payload,
                    headers=self._request_headers(payload),
                    timeout=utils.stream_http_timeout(self._timeout),
                )
                response = await active_client.send(request, stream=True)
                if response.is_success:
                    return response

                body = (await response.aread()).decode("utf-8", errors="replace")
                headers = dict(response.headers)
                await response.aclose()
                raise AnthropicAPIError(response.status_code, body, headers=headers)

        msg = "stream retry loop exited without returning or raising"
        raise RuntimeError(msg)

    @staticmethod
    def _request_headers(payload: dict[str, Any]) -> dict[str, str]:
        """Per-request headers: the thinking binding field needs its beta."""
        thinking = payload.get("thinking")
        if not isinstance(thinking, dict) or "block_binding" not in thinking:
            return {}
        return {"anthropic-beta": f"{_BETA_FEATURES},{_THINKING_BINDING_BETA}"}

    def _chunk_from_event(
        self, data: dict[str, Any], start_usage: dict[str, Any]
    ) -> ProviderCompletionChunk | None:
        """Map a single Anthropic stream event to a ProviderCompletionChunk.

        ``start_usage`` is the usage of the stream's ``message_start``; the final
        ``message_delta`` completes it.
        """
        event_type = data.get("type")
        match event_type:
            case "message_start":
                return None
            case "content_block_start":
                return self._chunk_from_block_start(data)
            case "content_block_delta":
                return self._chunk_from_block_delta(data)
            case "message_delta":
                return self._chunk_from_message_delta(data, start_usage)
            case "error":
                error = data.get("error", {})
                error_type = error.get("type", "unknown_error")
                error_message = error.get("message", "Unknown streaming error")
                raise utils.ProviderStreamError(
                    f"Anthropic stream error ({error_type}): {error_message}",
                    retryable=utils.is_retryable_provider_error_code(error_type),
                )
            case _:
                # content_block_stop / message_stop / ping → nothing to emit.
                return None

    @staticmethod
    def _chunk_from_block_start(data: dict[str, Any]) -> ProviderCompletionChunk | None:
        block = data.get("content_block", {})
        index = data.get("index", 0)
        match block.get("type"):
            case "tool_use":
                return ProviderCompletionChunk(
                    tool_call_deltas=[
                        ProviderToolCallDelta(
                            index=index,
                            id=block.get("id"),
                            function_name=block.get("name"),
                        )
                    ]
                )
            case _:
                # Thinking blocks go through _ThinkingBlockStream.
                return None

    @staticmethod
    def _chunk_from_block_delta(data: dict[str, Any]) -> ProviderCompletionChunk | None:
        delta = data.get("delta", {})
        index = data.get("index", 0)
        match delta.get("type"):
            case "text_delta":
                return ProviderCompletionChunk(content_delta=delta.get("text", ""))
            case "input_json_delta":
                return ProviderCompletionChunk(
                    tool_call_deltas=[
                        ProviderToolCallDelta(
                            index=index,
                            arguments_delta=delta.get("partial_json", ""),
                        )
                    ]
                )
            case _:
                # Thinking and signature deltas go through _ThinkingBlockStream.
                return None

    def _chunk_from_message_delta(
        self, data: dict[str, Any], start_usage: dict[str, Any]
    ) -> ProviderCompletionChunk:
        delta = data.get("delta", {})
        raw_finish = delta.get("stop_reason")
        if raw_finish == "refusal":
            # Another attempt is declined again, and text before it is not an answer.
            raise utils.ProviderStreamError(_refusal_detail(delta.get("stop_details")))
        # The final counts win; the start holds the input counts a delta may leave out.
        final_usage = {
            key: value for key, value in (data.get("usage") or {}).items() if value is not None
        }
        self._warn_if_cache_ttl_dropped({**start_usage, **final_usage})
        return ProviderCompletionChunk(
            finish_reason=(
                None if raw_finish is None else map_finish_reason(WireFormat.ANTHROPIC, raw_finish)
            ),
            usage=utils.reply_usage(WireFormat.ANTHROPIC, {**start_usage, **final_usage}),
        )

    def _warn_if_cache_ttl_dropped(self, usage: dict[str, Any]) -> None:
        """Warn once when a 1-hour cache was asked for but the reply wrote none.

        Both breakpoints carry the same TTL, so every cache write of the request is a
        1-hour one. A write with no `ephemeral_1h_input_tokens` means something between
        the Harness and the API, such as a proxy, dropped the `ttl` key: the cache then
        lives 5 minutes, and the usage counts alone would not show it.
        """
        if self._cache_ttl != "1h" or self._warned_cache_ttl_dropped:
            return
        written = usage.get("cache_creation_input_tokens")
        if not isinstance(written, int) or written <= 0:
            return
        split = usage.get("cache_creation")
        one_hour = split.get("ephemeral_1h_input_tokens") if isinstance(split, dict) else None
        if isinstance(one_hour, int) and one_hour > 0:
            return
        self._warned_cache_ttl_dropped = True
        logger.warning(
            "anthropic_cache_ttl_not_applied",
            requested_ttl=self._cache_ttl,
            cache_write_tokens=written,
            reply_has_ttl_split=isinstance(split, dict),
        )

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
                    headers={
                        "x-api-key": self._api_key,
                        "anthropic-version": _ANTHROPIC_API_VERSION,
                        "anthropic-beta": _BETA_FEATURES,
                        "Content-Type": "application/json",
                    },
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
                        provider_call_id_key=ANTHROPIC_CALL_ID_META_KEY,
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
        """Stream the completion using the Anthropic Messages API."""
        system_prompt, messages = self._mapper.prepare_messages(request.messages)
        tools = self._mapper.prepare_tools(request.tools)
        payload = self._build_payload(
            system_prompt=system_prompt,
            messages=messages,
            tools=tools,
            response_format=request.response_format,
            reasoning=request.reasoning,
        )

        logger.debug(
            "anthropic_stream_start",
            model=self.model,
            n_messages=len(messages),
        )

        token = _ACTIVE_POOLED_CLIENT.set(http_client) if http_client is not None else None
        try:
            response = await self._open_stream(payload)
        finally:
            if token is not None:
                _ACTIVE_POOLED_CLIENT.reset(token)
        chunk_count = 0
        start_usage: dict[str, Any] = {}
        thinking = _ThinkingBlockStream()
        start_inputs = _ToolUseStartInputs()

        try:
            async for raw in utils.iter_stream_data(response):
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid Anthropic stream payload: {raw}") from exc

                message = data.get("message") if data.get("type") == "message_start" else None
                if isinstance(message, dict):
                    if isinstance(usage := message.get("usage"), dict):
                        start_usage = usage
                    if identity := response_identity_chunk(message.get("id"), message.get("model")):
                        yield ProviderEvent(identity)

                chunks = thinking.feed(data)
                if chunks is None:
                    chunk = self._chunk_from_event(data, start_usage)
                    chunks = [] if chunk is None else [chunk]
                if (start_input := start_inputs.observe(data)) is not None:
                    chunks = [*chunks, start_input]
                chunk_count += len(chunks)
                yield ProviderEvent(*chunks)
            chunks = thinking.finish()
            chunk_count += len(chunks)
            yield ProviderEvent(*chunks)
        finally:
            await response.aclose()
            logger.debug("anthropic_stream_end", total_chunks=chunk_count)
