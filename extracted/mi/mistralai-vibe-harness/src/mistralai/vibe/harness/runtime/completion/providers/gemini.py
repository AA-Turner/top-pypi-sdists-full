"""Google's Gemini API implementation of `CompletionProvider`.

The adapter maps provider-neutral requests to `streamGenerateContent` payloads and maps the
streamed reply back to the shared completion stream. Gemini's thought summaries stream as
reasoning. Each function call keeps the thought signature Gemini gave it and goes back with it,
since Gemini refuses a request whose earlier function call lost its signature.
"""

import json
from collections.abc import AsyncIterator, Mapping, Sequence
from typing import Annotated, Any, ClassVar, Literal, Self

import httpx
from pydantic import ConfigDict, Field, StringConstraints

from ....session_values import EXPERIMENTAL, PositiveFiniteSeconds
from ...http_pool import HttpRequestClient, HttpTransportPool
from ...logging import get_logger
from ...model import RuntimeModel
from ..credentials import ProviderCredentialProvider
from ..model_facts import ModelFactSettings
from ..models import (
    CompletionAssistantMessage,
    CompletionAssistantToolCallPart,
    CompletionImageContentPart,
    CompletionMessage,
    CompletionRequest,
    CompletionRequestDescription,
    CompletionSamplingParams,
    CompletionSystemMessage,
    CompletionToolMessage,
    CompletionUserMessage,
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
from ..retry import RetryConfig
from . import utils
from .host_credential import HostCredential, stream_http_status
from .http_stream import HttpStreamProvider
from .stream_normalization import (
    GEMINI_CALL_ID_META_KEY,
    GEMINI_THOUGHT_SIGNATURE_META_KEY,
    ProviderCompletionChunk,
    ProviderEvent,
    ProviderToolCallDelta,
    response_identity_chunk,
)

logger = get_logger(__name__)
_DEFAULT_GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
# The signature Google documents for a function call Gemini did not make, such as one from
# another provider the Session ran on before: Gemini then skips checking it
# (https://ai.google.dev/gemini-api/docs/thought-signatures).
_FOREIGN_CALL_SIGNATURE = "skip_thought_signature_validator"


def _api_key_header(key: str) -> dict[str, str]:
    return {"x-goog-api-key": key}


class GeminiCompletionConfig(RuntimeModel, ModelFactSettings):
    """Serializable parameters of Google's Gemini API (`generativelanguage.googleapis.com`).

    Authorized by a Gemini API key read from `api_key_env_var`. A host's credential for the
    provider, when the host gives one, is sent as the key in its place. `base_url` replaces
    `https://generativelanguage.googleapis.com/v1beta`, such as a proxy that serves the same API.
    This model is experimental: a minor release can change it without a compatibility path.
    """

    # Sends the image parts of user messages (a tool result's images go as `[Image]`), maps
    # `MAX_TOKENS` to a cut-off, reads usage; `max_tokens` is optional.
    adapter_capabilities: ClassVar[AdapterCapabilities] = AdapterCapabilities(
        wire=WireFormat.GEMINI,
        input_modalities=TEXT_AND_IMAGE,
        reports_cutoff=True,
        reports_usage=True,
        structured_output=True,
        max_tokens_required=False,
    )
    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    type: Literal["gemini"] = "gemini"
    # A Gemini model ID, such as `gemini-3.5-flash`. It names the request's path, so it takes
    # only the characters Google's model IDs use.
    model: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$")]
    api_key_env_var: str = "GEMINI_API_KEY"
    base_url: Annotated[str, StringConstraints(strip_whitespace=True)] | None = None
    # A standard setting (off, low, medium, high, xhigh, max) or Gemini's own `thinkingLevel`.
    reasoning_effort: str | None = None
    # Sent as each request's `maxOutputTokens`; None sends none.
    max_tokens: Annotated[int | None, Field(gt=0)] = None
    temperature: Annotated[float | None, Field(ge=0, le=2)] = None
    top_p: Annotated[float | None, Field(ge=0, le=1)] = None
    # Merged into each request's `generationConfig`, such as `responseMimeType` and
    # `responseJsonSchema`.
    response_format: dict[str, object] | None = None
    timeout: PositiveFiniteSeconds = 60.0
    retry: RetryConfig = Field(default_factory=RetryConfig)

    def configured_reasoning(self) -> str | None:
        return self.reasoning_effort

    def with_reasoning(self, setting: str) -> Self:
        """Copy with standard reasoning `setting` written; inverse of `configured_reasoning`."""
        return self.model_copy(deep=True, update={"reasoning_effort": setting})

    def pinned_max_tokens(self) -> int | None:
        return self.max_tokens


class GeminiAPIError(utils.StreamHTTPError):
    """HTTP error returned by the Gemini API."""

    def __init__(
        self, status_code: int, body: str, *, headers: Mapping[str, str] | None = None
    ) -> None:
        super().__init__(
            f"Gemini API error {status_code}: {body}",
            status_code=status_code,
            body=body,
            headers=headers,
        )


def _credential_status(error: BaseException) -> int | None:
    """The status a stream open failed with, a refused key read as the 401 it means.

    Google refuses an invalid or expired key with HTTP 400 and the reason `API_KEY_INVALID`,
    so the host's credential gets the same replay as on the other providers' 401.
    """
    status = stream_http_status(error)
    if status == 400 and isinstance(error, GeminiAPIError) and _API_KEY_INVALID in _reasons(error):
        return 401
    return status


_API_KEY_INVALID = "API_KEY_INVALID"


def _reasons(error: GeminiAPIError) -> set[str]:
    """The `reason` of each `google.rpc.ErrorInfo` in a Gemini error body."""
    try:
        details = json.loads(error.body)["error"]["details"]
    except (ValueError, KeyError, TypeError):
        return set()
    if not isinstance(details, list):
        return set()
    return {
        detail["reason"]
        for detail in details
        if isinstance(detail, dict) and isinstance(detail.get("reason"), str)
    }


def _content_parts(content: str | list[utils.TextOrImagePart] | None) -> list[dict[str, Any]]:
    """Map user or tool-result content to Gemini text and inline image parts.

    Blank text is left out, as a part needs content.
    """
    if not isinstance(content, list):
        return [{"text": content}] if content else []
    return [
        _image_part(part) if isinstance(part, CompletionImageContentPart) else {"text": part.text}
        for part in content
        if isinstance(part, CompletionImageContentPart) or part.text.strip()
    ]


def _image_part(part: CompletionImageContentPart) -> dict[str, Any]:
    if inline := utils.split_base64_data_uri(part.image_url.url):
        media_type, data = inline
        return {"inlineData": {"mimeType": media_type, "data": data}}
    raise UnsupportedCompletionRequestError("Gemini takes images as base64 data URIs")


def _call_args(arguments: str) -> dict[str, Any]:
    """A call's arguments as the object Gemini takes; other JSON is kept under `arguments`."""
    try:
        # A call without parameters can store empty arguments, as OpenAI streams them.
        parsed = json.loads(arguments or "{}")
    except json.JSONDecodeError:
        return {"arguments": arguments}
    return parsed if isinstance(parsed, dict) else {"arguments": parsed}


def _function_call_part(
    call: CompletionAssistantToolCallPart, call_ids: Mapping[str, str], *, first_unsigned: bool
) -> dict[str, Any]:
    """A call as a `functionCall` part, with the thought signature Gemini gave it.

    Gemini signs the first call of each reply it makes and refuses a request whose earlier
    reply lost that signature. The first call of a reply Gemini did not sign, such as one from
    another provider, gets the signature Google documents for calls Gemini did not make.
    """
    part: dict[str, Any] = {
        "functionCall": {
            "id": utils.wire_tool_call_id(call.id, call_ids),
            "name": call.function.name,
            "args": _call_args(call.function.arguments),
        }
    }
    signature = (call.meta or {}).get(GEMINI_THOUGHT_SIGNATURE_META_KEY)
    if isinstance(signature, str):
        part["thoughtSignature"] = signature
    elif first_unsigned:
        part["thoughtSignature"] = _FOREIGN_CALL_SIGNATURE
    return part


def _assistant_parts(
    message: CompletionAssistantMessage, call_ids: Mapping[str, str]
) -> list[dict[str, Any]]:
    """The visible text and the calls of an assistant message, in order; reasoning is left out.

    Gemini takes no thought summary back, and the reasoning may come from another model.
    """
    segments = utils.assistant_message_segments("Gemini", message)
    calls = [
        segment for segment in segments if isinstance(segment, CompletionAssistantToolCallPart)
    ]
    parts: list[dict[str, Any]] = []
    for segment in segments:
        if isinstance(segment, CompletionAssistantToolCallPart):
            parts.append(_function_call_part(segment, call_ids, first_unsigned=segment is calls[0]))
        elif isinstance(segment, list):
            text = utils.require_text_content("Gemini", utils.segments_content([segment]))
            if text:
                parts.append({"text": text})
    return parts


def _call_name(call_names: Mapping[str, str], call_id: str) -> str:
    """The function a result answers: Gemini names it on the result, from its call."""
    name = call_names.get(call_id)
    if name is None:
        raise UnsupportedCompletionRequestError(
            f"Gemini needs the call of each tool result; none precedes the result of {call_id}"
        )
    return name


def _gemini_contents(
    messages: Sequence[CompletionMessage],
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Return `(system_instruction, contents)`.

    Gemini carries the system prompt out of band (`systemInstruction`). Tool results are
    `functionResponse` parts of a `user` turn; adjacent turns of one role are merged into one,
    so the results of one reply's calls go back together.
    """
    system_parts: list[str] = []
    contents: list[dict[str, Any]] = []
    call_ids = utils.provider_call_ids(messages, GEMINI_CALL_ID_META_KEY)
    # The name of each call so far, by ID: a later call may reuse an earlier call's ID.
    call_names: dict[str, str] = {}

    def append(role: str, parts: list[dict[str, Any]]) -> None:
        if not parts:
            return
        if contents and contents[-1]["role"] == role:
            contents[-1]["parts"].extend(parts)
        else:
            contents.append({"role": role, "parts": parts})

    for message in messages:
        if isinstance(message, CompletionSystemMessage):
            if message.content:
                system_parts.append(message.content)
        elif isinstance(message, CompletionUserMessage):
            append(
                "user",
                _content_parts(utils.require_text_or_image_content("Gemini", message.content)),
            )
        elif isinstance(message, CompletionAssistantMessage):
            call_names.update(
                (part.id, part.function.name)
                for part in message.content
                if isinstance(part, CompletionAssistantToolCallPart)
            )
            append("model", _assistant_parts(message, call_ids))
        elif isinstance(message, CompletionToolMessage):
            result = utils.tool_result_content("Gemini", message.content, images=False)
            append(
                "user",
                [
                    {
                        "functionResponse": {
                            "id": utils.wire_tool_call_id(message.tool_call_id, call_ids),
                            "name": _call_name(call_names, message.tool_call_id),
                            "response": {"result": result or ""},
                        }
                    }
                ],
            )

    system = {"parts": [{"text": "\n\n".join(system_parts)}]} if system_parts else None
    return system, contents


class GeminiCompletionProvider(HttpStreamProvider):
    """Stream completions from Google's Gemini API."""

    _LOG_NAME: ClassVar[str] = "gemini"
    _CALL_ID_META_KEY: ClassVar[str | None] = GEMINI_CALL_ID_META_KEY

    def __init__(
        self,
        api_key: str,
        model: str,
        *,
        base_url: str | None = None,
        timeout: float = 60.0,
        temperature: float | None = None,
        top_p: float | None = None,
        max_tokens: int | None = None,
        client: httpx.AsyncClient | None = None,
        reasoning: ReasoningSetting | None = None,
        reasoning_support: ReasoningSupport | None = None,
        retry: RetryConfig | None = None,
        http_transport_pool: HttpTransportPool | None = None,
        credentials: ProviderCredentialProvider | None = None,
    ) -> None:
        self._api_key = api_key
        self._base_url = (base_url or _DEFAULT_GEMINI_BASE_URL).rstrip("/")
        self._timeout = utils.bounded_wait_from_timeout(timeout, name="timeout")
        self._temperature = temperature
        self._top_p = top_p
        self._max_tokens = max_tokens
        self._client = client
        self._owns_client = client is None
        self._http_transport_pool = http_transport_pool
        self._model = model
        self._reasoning: ReasoningSetting | None = reasoning
        self._reasoning_support = reasoning_support
        self._retry = retry or RetryConfig()
        # The host's credential replaces the key, and sends none when it holds none.
        self._credentials = (
            None if credentials is None else HostCredential(credentials, provider="gemini")
        )

    def _key_header(self) -> dict[str, str]:
        return {} if self._credentials is not None else _api_key_header(self._api_key)

    def _host_token_header(self, token: str) -> dict[str, str]:
        return _api_key_header(token)

    def _stream_path(self) -> str:
        return f"/models/{self.model}:streamGenerateContent?alt=sse"

    def _api_error(self, status_code: int, body: str, headers: Mapping[str, str]) -> GeminiAPIError:
        return GeminiAPIError(status_code, body, headers=headers)

    def _status_of(self, error: BaseException) -> int | None:
        return _credential_status(error)

    def describe_request(self, request: CompletionRequest) -> CompletionRequestDescription:
        effort = wire_reasoning(
            WireFormat.GEMINI, self._reasoning, self._reasoning_support, request.reasoning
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

    def _payload(self, request: CompletionRequest) -> dict[str, Any]:
        system, contents = _gemini_contents(request.messages)
        generation: dict[str, Any] = {"thinkingConfig": {"includeThoughts": True}}
        effort = wire_reasoning(
            WireFormat.GEMINI, self._reasoning, self._reasoning_support, request.reasoning
        )
        if effort is not None:
            generation["thinkingConfig"]["thinkingLevel"] = effort
        if self._max_tokens is not None:
            generation["maxOutputTokens"] = self._max_tokens
        if self._temperature is not None:
            generation["temperature"] = self._temperature
        if self._top_p is not None:
            generation["topP"] = self._top_p
        if request.response_format is not None:
            generation.update(request.response_format)
        payload: dict[str, Any] = {"contents": contents, "generationConfig": generation}
        if system is not None:
            payload["systemInstruction"] = system
        if request.tools:
            payload["tools"] = [
                {
                    "functionDeclarations": [
                        {
                            "name": tool.function.name,
                            "description": tool.function.description,
                            **(
                                {"parametersJsonSchema": tool.function.parameters}
                                if tool.function.parameters
                                else {}
                            ),
                        }
                        for tool in request.tools
                    ]
                }
            ]
        return payload

    async def _provider_events(
        self,
        request: CompletionRequest,
        *,
        http_client: HttpRequestClient | None = None,
    ) -> AsyncIterator[ProviderEvent]:
        """Stream the completion from the Gemini API."""
        payload = self._payload(request)
        logger.debug("gemini_stream_start", model=self.model, n_contents=len(payload["contents"]))

        response = await self._open_stream_on(payload, http_client)
        calls = 0
        saw_finish_reason = False
        last_usage: Mapping[str, object] | None = None
        active_error: BaseException | None = None
        close_record = utils.record_response_close_error(response)

        try:
            async for data in utils.iter_stream_data(response):
                try:
                    event = json.loads(data)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid Gemini stream payload: {data}") from exc
                if not isinstance(event, dict):
                    raise ValueError(f"Invalid Gemini stream payload: {data}")

                error = event.get("error")
                if error is not None:
                    status = (
                        error.get("status", "UNKNOWN") if isinstance(error, dict) else "UNKNOWN"
                    )
                    message = error.get("message", str(error)) if isinstance(error, dict) else error
                    raise utils.ProviderStreamError(
                        f"Gemini stream error ({status}): {message}",
                        retryable=status
                        in ("UNAVAILABLE", "RESOURCE_EXHAUSTED", "INTERNAL", "DEADLINE_EXCEEDED"),
                    )

                if identity := response_identity_chunk(
                    event.get("responseId"), event.get("modelVersion")
                ):
                    yield ProviderEvent(identity)
                if isinstance(usage := event.get("usageMetadata"), dict):
                    last_usage = usage

                chunks, calls = self._chunks_from_event(event, calls)
                finish = next(
                    (chunk.finish_reason for chunk in chunks if chunk.finish_reason is not None),
                    None,
                )
                if finish is not None:
                    saw_finish_reason = True
                    usage = utils.reply_usage(WireFormat.GEMINI, last_usage)
                    chunks.append(ProviderCompletionChunk(usage=usage))
                if chunks:
                    yield ProviderEvent(*chunks)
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
            logger.debug("gemini_stream_end", tool_calls=calls)

    @staticmethod
    def _chunks_from_event(
        event: Mapping[str, Any], calls: int
    ) -> tuple[list[ProviderCompletionChunk], int]:
        """The chunks of one streamed event, and the count of calls the reply made so far."""
        chunks: list[ProviderCompletionChunk] = []
        candidates = event.get("candidates")
        candidate = candidates[0] if isinstance(candidates, list) and candidates else None
        if not isinstance(candidate, dict):
            # A refused prompt has no candidate, only the reason it was blocked.
            feedback = event.get("promptFeedback")
            if isinstance(feedback, dict) and feedback.get("blockReason"):
                chunks.append(ProviderCompletionChunk(finish_reason="content_filter"))
            return chunks, calls
        content = candidate.get("content")
        parts = content.get("parts") if isinstance(content, dict) else None
        for part in parts if isinstance(parts, list) else []:
            if not isinstance(part, dict):
                continue
            call = part.get("functionCall")
            if isinstance(call, dict) and isinstance(call.get("name"), str):
                signature = part.get("thoughtSignature")
                chunks.append(
                    ProviderCompletionChunk(
                        tool_call_deltas=[
                            ProviderToolCallDelta(
                                index=calls,
                                id=call["id"] if isinstance(call.get("id"), str) else None,
                                function_name=call["name"],
                                arguments_delta=json.dumps(call.get("args") or {}),
                                meta=(
                                    {GEMINI_THOUGHT_SIGNATURE_META_KEY: signature}
                                    if isinstance(signature, str) and signature
                                    else None
                                ),
                            )
                        ]
                    )
                )
                calls += 1
                continue
            text = part.get("text")
            if not isinstance(text, str) or not text:
                continue
            if part.get("thought") is True:
                chunks.append(ProviderCompletionChunk(thinking_delta=text))
            else:
                chunks.append(ProviderCompletionChunk(content_delta=text))
        raw_finish = candidate.get("finishReason")
        if isinstance(raw_finish, str):
            chunks.append(
                ProviderCompletionChunk(
                    finish_reason=map_finish_reason(WireFormat.GEMINI, raw_finish)
                )
            )
        return chunks, calls


__all__ = ["GeminiAPIError", "GeminiCompletionConfig", "GeminiCompletionProvider"]
