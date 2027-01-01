import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, TypeVar

from mistralai.client import Mistral
from mistralai.client.models import (
    AssistantMessage,
    ContentChunk,
    ImageURLChunk,
    ReasoningEffort,
    SystemMessage,
    TextChunk,
    UserMessage,
)
from mistralai.extra.utils.response_format import pydantic_model_from_json, response_format_from_pydantic_model
from pydantic import BaseModel, ValidationError
from structlog import get_logger

from mistralai.search.toolkit.clients.mistral import build_mistral_client
from mistralai.search.toolkit.context import IngestContext, RetrievalContext, resolve_mistral_http_headers
from mistralai.search.toolkit.llm.base import ChatLLMProvider, LLMConfig
from mistralai.search.toolkit.llm.chat import (
    ChatMessage,
    ChatParseResult,
    ImageURLPart,
    TextPart,
)
from mistralai.search.toolkit.llm.errors import LLMException

logger = get_logger(__name__)

TParsed = TypeVar("TParsed", bound=BaseModel)


class MistralLLMException(LLMException):
    """LLMException raised by the Mistral provider.

    Adds ``is_retryable`` based on the HTTP status code of the underlying
    SDK exception preserved in ``__cause__``.
    """

    @property
    def is_retryable(self) -> bool:
        sc = getattr(self.__cause__, "status_code", None)
        if not isinstance(sc, int):
            return False
        return sc == 429 or sc >= 500


class TruncatedLLMResponseError(MistralLLMException):
    """The LLM returned truncated or malformed JSON.

    This typically happens when the model hits its token limit mid-output
    or the connection is interrupted.  The failure is transient and should
    be retried.
    """

    @property
    def is_retryable(self) -> bool:
        return True


@dataclass(frozen=True)
class PromptedStructuredOutput:
    """Structured output for a model whose serving does not show it ``response_format``'s schema (GLM): the
    schema also goes in the system prompt, while ``response_format`` still guides decoding."""

    reasoning_effort: ReasoningEffort | None = "low"
    min_max_tokens: int = 8_192


# Models reached through the Mistral API that need the schema in their prompt, by name prefix.
PROMPTED_MODELS: Mapping[str, PromptedStructuredOutput] = {"zai-glm": PromptedStructuredOutput()}

SCHEMA_INSTRUCTION = "Reply with one JSON object matching this JSON schema:\n{schema}"


def _answer_text(content: Any) -> str:
    """The text of a reply, without the reasoning a thinking model puts beside it."""
    if isinstance(content, str):
        return content
    return "".join(chunk.text for chunk in content or () if isinstance(chunk, TextChunk))


class MistralChat(ChatLLMProvider):
    """Mistral chat completion implementation using the Private API."""

    def __init__(
        self,
        client: Mistral | None = None,
        config: LLMConfig | None = None,
        prompted: Mapping[str, PromptedStructuredOutput] | None = None,
    ):
        """
        Initialize the Mistral chat provider.

        Args:
            client: Pre-configured Mistral client.
            config: LLM configuration to use as defaults for calls.
            prompted: Model name prefixes whose structured output is prompted rather than native;
                defaults to ``PROMPTED_MODELS``.
        """
        super().__init__(config=config)
        self._client = client or build_mistral_client()
        self._prompted = dict(PROMPTED_MODELS if prompted is None else prompted)

    def _prompted_for(self, model: str) -> PromptedStructuredOutput | None:
        return next((settings for prefix, settings in self._prompted.items() if model.startswith(prefix)), None)

    def _create_client(self) -> Mistral:
        raise RuntimeError("MistralChat requires a pre-configured Mistral client")

    async def call_llm(
        self,
        model: str,
        system_prompt: str,
        user_prompt: str,
        response_format: type | dict = {"type": "text"},
        temperature: float = 0.5,
        max_tokens: int = 1024,
        context: IngestContext | RetrievalContext = RetrievalContext(),
        **kwargs: Any,
    ) -> Any:
        """
        Call the Mistral LLM with the given parameters.

        Args:
            model: Model name to use
            system_prompt: System prompt content
            user_prompt: User prompt content
            response_format: Either a Pydantic model class or dict format
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            context: Call context; its Mistral client headers go with the request, over
                any ``http_headers`` in ``kwargs``
            **kwargs: Additional Mistral-specific parameters

        Returns:
            Mistral LLM response

        Raises:
            LLMException: If the LLM call fails
        """
        logger.debug(
            "Calling Mistral LLM",
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format=response_format,
        )

        # Outside the try: a failure resolving the context's headers, such as a token exchange that
        # cannot succeed, propagates unchanged rather than as a failed LLM call.
        http_headers = await resolve_mistral_http_headers(dict(kwargs.pop("http_headers", None) or {}), context)
        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]

            response = await self.client.chat.complete_async(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format=response_format,
                http_headers=http_headers or None,
                **kwargs,
            )

            logger.debug("Mistral LLM call completed successfully", model=model)
            return response

        except Exception as exc:
            raise MistralLLMException("Mistral LLM call failed") from exc

    async def parse_chat(
        self,
        *,
        model: str,
        messages: list[ChatMessage],
        response_format: type[TParsed],
        temperature: float | None = 0.5,
        max_tokens: int = 1024,
        headers: dict[str, str] | None = None,
        context: IngestContext | RetrievalContext = RetrievalContext(),
        **kwargs: Any,
    ) -> ChatParseResult[TParsed]:
        def _to_system_content(content: str | Any) -> str:
            if isinstance(content, str):
                return content
            texts: list[str] = []
            for part in content:
                if isinstance(part, TextPart):
                    texts.append(part.text)
                elif isinstance(part, ImageURLPart):
                    raise TypeError("System messages do not support image parts")
                else:
                    raise TypeError(f"Unsupported content part: {type(part)!r}")
            return "".join(texts)

        def _to_user_content(content: str | Any) -> str | list[ContentChunk]:
            if isinstance(content, str):
                return content
            chunks: list[ContentChunk] = []
            for part in content:
                if isinstance(part, TextPart):
                    chunks.append(TextChunk(text=part.text))
                elif isinstance(part, ImageURLPart):
                    chunks.append(ImageURLChunk(image_url=part.url))
                else:
                    raise TypeError(f"Unsupported content part: {type(part)!r}")
            return chunks

        sdk_messages: list[SystemMessage | UserMessage | AssistantMessage] = []
        for message in messages:
            role = message.role
            if role == "system":
                sdk_messages.append(SystemMessage(content=_to_system_content(message.content)))
            elif role == "user":
                sdk_messages.append(UserMessage(content=_to_user_content(message.content)))
            elif role == "assistant":
                sdk_messages.append(AssistantMessage(content=_to_user_content(message.content)))
            else:
                raise ValueError(f"Unsupported role: {role!r}")

        if (prompted := self._prompted_for(model)) is not None:
            instruction = SCHEMA_INSTRUCTION.format(schema=json.dumps(response_format.model_json_schema()))
            if sdk_messages and isinstance(sdk_messages[0], SystemMessage):
                sdk_messages[0] = SystemMessage(content=f"{sdk_messages[0].content}\n\n{instruction}")
            else:
                sdk_messages.insert(0, SystemMessage(content=instruction))
            if prompted.reasoning_effort is not None:
                kwargs.setdefault("reasoning_effort", prompted.reasoning_effort)
            max_tokens = max(max_tokens, prompted.min_max_tokens)

        # Outside the try, as in `call_llm`.
        http_headers = await resolve_mistral_http_headers(headers or {}, context)
        # The SDK's `parse` without its last step: it reads `content` as a string, and a thinking model's is a
        # list of chunks, the answer in the text ones.
        try:
            response = await self.client.chat.complete_async(
                model=model,
                messages=sdk_messages,
                max_tokens=max_tokens,
                stream=False,
                http_headers=http_headers or None,
                response_format=response_format_from_pydantic_model(response_format),
                temperature=temperature,
                **kwargs,
            )
        except Exception as exc:
            # The cause in the message too: a rate limit, a timeout and a schema mismatch otherwise read alike.
            raise MistralLLMException(f"Mistral chat response parsing failed: {type(exc).__name__}: {exc}") from exc

        if not (response and response.choices and len(response.choices) > 0):
            raise MistralLLMException("Mistral chat response parsing failed: empty response")

        message = response.choices[0].message
        if message is None:
            raise MistralLLMException("Mistral chat response parsing failed: missing message")
        try:
            parsed = pydantic_model_from_json(json.loads(_answer_text(message.content)), response_format)
        except json.JSONDecodeError as exc:
            raise TruncatedLLMResponseError("Mistral LLM returned truncated/malformed JSON") from exc
        except ValidationError as exc:
            raise MistralLLMException(f"Mistral chat response parsing failed: {exc}") from exc

        try:
            tokens = response.usage.total_tokens or 0
        except AttributeError as exc:
            raise MistralLLMException("Mistral chat response parsing failed: missing usage metadata") from exc

        return ChatParseResult(parsed=parsed, total_tokens=tokens)
