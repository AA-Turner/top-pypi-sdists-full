from abc import ABC, abstractmethod
from typing import Any, TypeVar

from pydantic import BaseModel

from mistralai.search.toolkit.context import IngestContext, RetrievalContext
from mistralai.search.toolkit.llm.chat import ChatMessage, ChatParseResult

TParsed = TypeVar("TParsed", bound=BaseModel)


class LLMConfig(BaseModel):
    """Configuration for LLM calls."""

    model: str
    temperature: float = 0.5
    max_tokens: int = 1024
    response_format: type | dict = {"type": "text"}


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    def __init__(
        self,
        api_key: str | None = None,
        server_url: str | None = None,
        config: LLMConfig | None = None,
    ):
        """
        Initialize the LLM provider.

        Args:
            api_key: API key for the provider. If None, will try to get from environment.
            server_url: Optional server url override for the provider.
            config: LLM configuration to use as defaults for calls.
        """
        self.api_key = api_key
        self.server_url = server_url
        self.config = config
        self._client: Any | None = None

    @abstractmethod
    def _create_client(self) -> Any:
        """Create and return the provider-specific client."""
        pass

    @property
    def client(self) -> Any:
        """Get the client instance, creating it if necessary."""
        if self._client is None:
            self._client = self._create_client()
        return self._client

    @abstractmethod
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
        Call the LLM with the given parameters.

        Args:
            model: Model name to use
            system_prompt: System prompt content
            user_prompt: User prompt content
            response_format: Either a Pydantic model class or dict format
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            context: Call context. A provider applies the options meant for its own client, such as
                a Mistral provider sending the context's Mistral client headers.
            **kwargs: Additional provider-specific parameters

        Returns:
            LLM response in the specified format

        Raises:
            LLMException: If the LLM call fails
        """
        pass

    def _get_api_key(self, env_var_name: str) -> str:
        """Get API key from parameter or environment variable."""
        if self.api_key is None:
            import os

            self.api_key = os.getenv(env_var_name)

        if not self.api_key:
            raise ValueError(
                f"{env_var_name} is not set. Provide api_key parameter or set {env_var_name} environment variable."
            )

        return self.api_key

    async def call_llm_with_config(
        self,
        system_prompt: str,
        user_prompt: str,
        context: IngestContext | RetrievalContext = RetrievalContext(),
        **kwargs: Any,
    ) -> Any:
        """
        Call the LLM using the stored configuration as defaults.

        Args:
            system_prompt: System prompt content
            user_prompt: User prompt content
            context: Call context, passed to ``call_llm``
            **kwargs: Additional parameters that override config defaults

        Returns:
            LLM response in the specified format

        Raises:
            LLMException: If the LLM call fails
            ValueError: If no config is stored
        """
        if self.config is None:
            raise ValueError("No LLM config provided. Use call_llm() directly or provide config during initialization.")

        call_params = self.config.model_dump()
        call_params.update(kwargs)

        return await self.call_llm(
            model=call_params["model"],
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_format=call_params["response_format"],
            temperature=call_params["temperature"],
            max_tokens=call_params["max_tokens"],
            context=context,
            **{
                k: v
                for k, v in call_params.items()
                if k not in ["model", "response_format", "temperature", "max_tokens"]
            },
        )


class ChatLLMProvider(LLMProvider, ABC):
    """LLM provider that supports structured chat messages and typed parsing."""

    @abstractmethod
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
        """
        Parse a chat completion into a typed response.

        ``context`` is applied as in ``call_llm``.

        Raises:
            LLMException: If the provider call or response parsing fails
        """
        pass
