from __future__ import annotations

import asyncio
import functools
import logging
from abc import abstractmethod
from typing import Any, AsyncGenerator, Dict, List, NoReturn, Optional, Union, cast

import structlog
from litellm import (
    acompletion,
    completion,
    get_llm_provider,
    get_supported_openai_params,
    validate_environment,
)

from rasa.core.constants import DEFAULT_REQUEST_TIMEOUT
from rasa.shared.constants import (
    _VALIDATE_ENVIRONMENT_MISSING_KEYS_KEY,
    API_BASE_CONFIG_KEY,
    API_KEY,
    ROLE_USER,
)
from rasa.shared.exceptions import (
    LLMEmptyStreamError,
    ProviderClientAPIException,
    ProviderClientValidationError,
)
from rasa.shared.providers._litellm_config import configure_litellm_for_rasa
from rasa.shared.providers._ssl_verification_utils import (
    ensure_ssl_certificates_for_litellm_non_openai_based_clients,
    ensure_ssl_certificates_for_litellm_openai_based_clients,
)
from rasa.shared.providers.llm.llm_response import (
    LLMResponse,
    LLMToolCall,
    LLMUsage,
    coerce_token_count,
)
from rasa.shared.utils.io import resolve_environment_variables, suppress_logs

structlogger = structlog.get_logger()

configure_litellm_for_rasa()


class _BaseLiteLLMClient:
    """An abstract base class for LiteLLM clients.

    This class defines the interface and common functionality for all clients
    based on LiteLLM.

    The class is made private to prevent it from being part of the
    public-facing interface, as it serves as an internal base class
    for specific implementations of clients that are currently based on
    LiteLLM.

    By keeping it private, we ensure that only the derived, concrete
    implementations are exposed to users, maintaining a cleaner and
    more controlled API surface.
    """

    def __init__(self):  # type: ignore
        self._ensure_certificates()

    @classmethod
    @abstractmethod
    def from_config(cls, config: Dict[str, Any]) -> _BaseLiteLLMClient:
        pass

    @property
    @abstractmethod
    def config(self) -> dict:
        """Returns the configuration for that the llm client in dictionary form."""
        pass

    @property
    @abstractmethod
    def _litellm_model_name(self) -> str:
        """Returns the value of LiteLLM's model parameter.

        To be used in completion/acompletion in LiteLLM format:
        <provider>/<model or deployment name>
        """
        pass

    @property
    def _litellm_extra_parameters(self) -> Dict[str, Any]:
        """Returns a dictionary of extra parameters.

        Includes model parameters as well as LiteLLM specific input parameters.
        By default, this returns an empty dictionary (no extra parameters).
        """
        return {}

    @property
    def _completion_fn_args(self) -> dict:
        return {
            # Since all providers covered by LiteLLM use the OpenAI format, but
            # not all support every OpenAI parameter, raise an exception if
            # provider/model uses unsupported parameter
            "drop_params": False,
            # All other parameters set through config, can override drop_params
            **self._litellm_extra_parameters,
            # Model name is constructed in the LiteLLM format from the provided config
            # Non-overridable to ensure consistency
            "model": self._litellm_model_name,
        }

    def validate_client_setup(self) -> None:
        """Perform client validation.

        By default only environment variables are validated.

        Raises:
            ProviderClientValidationError if validation fails.
        """
        self._validate_environment_variables()

    def _validate_environment_variables(self) -> None:
        """Validate that the required environment variables are set."""
        validation_info = validate_environment(
            self._litellm_model_name,
            api_key=self._litellm_extra_parameters.get(API_KEY),
            api_base=self._litellm_extra_parameters.get(API_BASE_CONFIG_KEY),
        )
        if missing_environment_variables := validation_info.get(
            _VALIDATE_ENVIRONMENT_MISSING_KEYS_KEY
        ):
            event_info = (
                f"Environment variables: {missing_environment_variables} "
                f"not set. Required for API calls."
            )
            structlogger.error(
                "base_litellm_client.validate_environment_variables",
                event_info=event_info,
                missing_environment_variables=missing_environment_variables,
            )
            raise ProviderClientValidationError(event_info)

    @suppress_logs(log_level=logging.WARNING)
    def completion(
        self, messages: Union[List[dict], List[str], str], **kwargs: Any
    ) -> LLMResponse:
        """Synchronously generate completions for given list of messages.

        Args:
            messages: The message can be,
                - a list of preformatted messages. Each message should be a dictionary
                    with the following keys:
                    - content: The message content.
                    - role: The role of the message (e.g. user or system).
                - a list of messages. Each message is a string and will be formatted
                    as a user message.
                - a single message as a string which will be formatted as user message.
            **kwargs: Additional parameters to pass to the completion call.

        Returns:
            List of message completions.

        Raises:
            ProviderClientAPIException: If the API request fails.
        """
        try:
            formatted_messages = self._get_formatted_messages(messages)
            arguments = cast(
                Dict[str, Any], resolve_environment_variables(self._completion_fn_args)
            )
            merged_kwargs = {**arguments, **kwargs}
            response = completion(messages=formatted_messages, **merged_kwargs)
            formatted_response = self._format_response(response)
            self._maybe_record_engine_token_usage(
                formatted_response.usage,
                merged_kwargs,
                model=formatted_response.model,
                response=response,
            )
            return formatted_response
        except Exception as e:
            raise ProviderClientAPIException(e) from e

    @suppress_logs(log_level=logging.WARNING)
    async def acompletion(
        self, messages: Union[List[dict], List[str], str], **kwargs: Any
    ) -> LLMResponse:
        """Asynchronously generate completions for given list of messages.

        Args:
            messages: The message can be,
                - a list of preformatted messages. Each message should be a dictionary
                    with the following keys:
                    - content: The message content.
                    - role: The role of the message (e.g. user or system).
                - a list of messages. Each message is a string and will be formatted
                    as a user message.
                - a single message as a string which will be formatted as user message.
            **kwargs: Additional parameters to pass to the completion call.

        Returns:
            List of message completions.

        Raises:
            ProviderClientAPIException: If the API request fails.
        """
        try:
            formatted_messages = self._get_formatted_messages(messages)
            arguments = cast(
                Dict[str, Any], resolve_environment_variables(self._completion_fn_args)
            )

            timeout = self._litellm_extra_parameters.get(
                "timeout", DEFAULT_REQUEST_TIMEOUT
            )
            merged_kwargs = {**arguments, **kwargs}
            response = await asyncio.wait_for(
                acompletion(messages=formatted_messages, **merged_kwargs),
                timeout=timeout,
            )
            formatted_response = self._format_response(response)
            self._maybe_record_engine_token_usage(
                formatted_response.usage,
                merged_kwargs,
                model=formatted_response.model,
                response=response,
            )
            return formatted_response
        except asyncio.TimeoutError:
            self._handle_timeout_error()
        except Exception as e:
            message = ""
            from rasa.shared.providers.llm.self_hosted_llm_client import (
                SelfHostedLLMClient,
            )

            if isinstance(self, SelfHostedLLMClient):
                message = (
                    "If you are using 'provider=self-hosted' to call a hosted vllm "
                    "server make sure your config is correctly setup. You should have "
                    "the following mandatory keys in your config: "
                    "provider=self-hosted; "
                    "model='<your-vllm-model-name>'; "
                    "api_base='your-hosted-vllm-serv'."
                    "In case you are getting OpenAI connection errors, such as missing "
                    "API key, your configuration is incorrect."
                )
            raise ProviderClientAPIException(e, message) from e

    @suppress_logs(log_level=logging.WARNING)
    async def acompletion_stream(
        self, messages: Union[List[dict], List[str], str], **kwargs: Any
    ) -> AsyncGenerator[LLMResponse, None]:
        """Asynchronously generate streaming completions for given list of messages.

        Usage is recorded in a ``finally`` block, not after the loop body, so a
        caller that stops consuming early (timeout, cancellation, or a plain
        ``break``) still records whatever usage chunk arrived before that
        point instead of silently dropping it.

        Raises:
            ProviderClientAPIException: If the request fails, or if the
                provider stream ends without sending any chunk (wrapping
                ``LLMEmptyStreamError``).
        """
        response: Any = None
        merged_kwargs: Dict[str, Any] = {}
        stream_usage: Optional[LLMUsage] = None
        stream_model: Optional[str] = None
        stream_usage_chunk: Any = None
        try:
            formatted_messages = self._get_formatted_messages(messages)
            arguments = cast(
                Dict[str, Any], resolve_environment_variables(self._completion_fn_args)
            )
            timeout = self._litellm_extra_parameters.get(
                "timeout", DEFAULT_REQUEST_TIMEOUT
            )
            merged_kwargs = {**arguments, **kwargs}
            merged_kwargs = self._maybe_add_stream_usage_option(merged_kwargs)
            response = await asyncio.wait_for(
                acompletion(
                    messages=formatted_messages,
                    stream=True,
                    **merged_kwargs,
                ),
                timeout=timeout,
            )
            async for chunk in response:
                formatted_chunk = self._format_response_stream(chunk)
                chunk_usage = formatted_chunk.usage
                if chunk_usage is not None and chunk_usage.has_tokens():
                    stream_usage = chunk_usage
                    stream_model = formatted_chunk.model
                    stream_usage_chunk = chunk
                yield formatted_chunk
        except asyncio.TimeoutError:
            self._handle_timeout_error()
        except Exception as e:
            message = ""
            from rasa.shared.providers.llm.self_hosted_llm_client import (
                SelfHostedLLMClient,
            )

            if isinstance(self, SelfHostedLLMClient):
                message = (
                    "If you are using 'provider=self-hosted' to call a hosted vllm "
                    "server make sure your config is correctly setup. You should have "
                    "the following mandatory keys in your config: "
                    "provider=self-hosted; "
                    "model='<your-vllm-model-name>'; "
                    "api_base='your-hosted-vllm-serv'."
                    "In case you are getting OpenAI connection errors, such as missing "
                    "API key, your configuration is incorrect."
                )
            raise ProviderClientAPIException(e, message) from e
        finally:
            if stream_usage is not None:
                self._maybe_record_engine_token_usage(
                    stream_usage,
                    merged_kwargs,
                    model=stream_model,
                    response=stream_usage_chunk,
                )

        # Raised outside the try so the `except Exception` above doesn't wrap it
        # a second time.
        if _provider_sent_no_chunks(response):
            structlogger.debug(
                f"{self.__class__.__name__.lower()}.acompletion_stream.no_chunks",
                model=self._litellm_model_name,
            )
            raise ProviderClientAPIException(
                LLMEmptyStreamError(
                    "The provider stream ended without sending any chunk."
                ),
                message="The LLM provider returned an empty stream.",
            )

    def _handle_timeout_error(self) -> NoReturn:
        """Handle asyncio.TimeoutError and raise ProviderClientAPIException.

        Raises:
            ProviderClientAPIException: Always raised with formatted timeout error.
        """
        timeout = self._litellm_extra_parameters.get("timeout", DEFAULT_REQUEST_TIMEOUT)
        error_message = (
            f"APITimeoutError - Request timed out. Error_str: "
            f"Request timed out. - timeout value={timeout:.6f}, "
            f"time taken={timeout:.6f} seconds"
        )
        # nosemgrep: semgrep.rules.pii-positional-arguments-in-logging
        # Error message contains only numeric timeout values, not PII
        structlogger.error(
            f"{self.__class__.__name__.lower()}.llm.timeout", error=error_message
        )
        raise ProviderClientAPIException(asyncio.TimeoutError(error_message)) from None

    def _get_formatted_messages(
        self, messages: Union[List[dict], List[str], str]
    ) -> List[Dict[str, str]]:
        """Returns a list of formatted messages."""
        if (
            isinstance(messages, list)
            and len(messages) > 0
            and isinstance(messages[0], dict)
        ):
            # Check if the messages are already formatted. If so, return them as is.
            return cast(List[Dict[str, str]], messages)
        return self._format_messages(messages)

    def _format_messages(self, messages: Union[List[str], str]) -> List[Dict[str, str]]:
        """Formats messages (or a single message) to OpenAI format."""
        if isinstance(messages, str):
            messages = [messages]
        return [{"content": message, "role": ROLE_USER} for message in messages]

    def _maybe_record_engine_token_usage(
        self,
        usage: Optional[LLMUsage],
        litellm_kwargs: Dict[str, Any],
        *,
        model: Optional[str] = None,
        response: Any = None,
    ) -> None:
        from rasa.tracing.engine_token_usage import (
            price_litellm_response,
            record_engine_token_usage,
        )

        record_engine_token_usage(
            usage,
            model=model or self._litellm_model_name,
            litellm_kwargs=litellm_kwargs,
            cost=price_litellm_response(response),
        )

    def _maybe_add_stream_usage_option(
        self, litellm_kwargs: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Request provider usage on the final stream chunk when anyone needs it.

        Usage is requested while sim/eval token collection is on, or when the
        caller opted in via
        :func:`~rasa.shared.providers.llm.stream_usage.request_stream_usage`
        and the provider accepts ``stream_options``. Requests are sent with
        ``drop_params: False``, so an option the provider does not support
        would fail the call.
        """
        from rasa.shared.providers.llm.stream_usage import is_stream_usage_requested
        from rasa.tracing.engine_token_usage import is_collection_enabled

        if not is_collection_enabled() and not (
            is_stream_usage_requested() and self._supports_stream_options()
        ):
            return litellm_kwargs
        stream_options = dict(litellm_kwargs.get("stream_options") or {})
        stream_options.setdefault("include_usage", True)
        return {**litellm_kwargs, "stream_options": stream_options}

    def _supports_stream_options(self) -> bool:
        """Return whether LiteLLM lists ``stream_options`` for this model.

        The answer depends only on the model name, so it is probed once per
        model (see :func:`_model_supports_stream_options`).
        """
        return _model_supports_stream_options(self._litellm_model_name)

    def _read_token_count(self, payload: Any, key: str) -> int:
        """Return a numeric token field from a LiteLLM object or a dict."""
        if payload is None:
            return 0
        raw = getattr(payload, key, None)
        if raw is None and isinstance(payload, dict):
            raw = payload.get(key)
        return coerce_token_count(raw)

    def _usage_from_litellm_payload(self, usage: Any) -> LLMUsage:
        details = getattr(usage, "prompt_tokens_details", None)
        if details is None and isinstance(usage, dict):
            details = usage.get("prompt_tokens_details")
        return LLMUsage(
            prompt_tokens=self._read_token_count(usage, "prompt_tokens"),
            completion_tokens=self._read_token_count(usage, "completion_tokens"),
            cached_tokens=self._read_token_count(details, "cached_tokens"),
            cache_write_tokens=self._read_token_count(details, "cache_write_tokens"),
        )

    def _format_response(self, response: Any) -> LLMResponse:
        """Parses the LiteLLM response to Rasa format."""
        formatted_response = LLMResponse(
            id=response.id,
            created=response.created,
            choices=[choice.message.content for choice in response.choices],
            model=response.model,
        )
        formatted_response.usage = LLMUsage(0, 0)
        usage = getattr(response, "usage", None)
        if usage is None and response.model_extra:
            usage = response.model_extra.get("usage")
        if usage is not None:
            formatted_response.usage = self._usage_from_litellm_payload(usage)

        # Extract tool calls from all choices
        formatted_response.tool_calls = self._extract_tool_calls(response)
        formatted_response.finish_reason = self._first_finish_reason(response)

        structlogger.debug(
            "base_litellm_client.formatted_response",
            formatted_response=formatted_response.to_dict(),
        )
        return formatted_response

    def _format_response_stream(self, response: Any) -> LLMResponse:
        """Parses the LiteLLM streaming response chunk to Rasa format.

        Content deltas go into `choices`.  Tool-call deltas are stored in
        `additional_info["stream_tool_call_deltas"]` so callers can
        accumulate and merge them into complete LLMToolCall objects.
        """
        tool_call_deltas = self._extract_stream_tool_call_deltas(response)
        additional_info = (
            {"stream_tool_call_deltas": tool_call_deltas} if tool_call_deltas else None
        )
        usage = LLMUsage(0, 0)
        raw_usage = getattr(response, "usage", None)
        if raw_usage is None and getattr(response, "model_extra", None):
            raw_usage = response.model_extra.get("usage")
        if raw_usage is not None:
            usage = self._usage_from_litellm_payload(raw_usage)
        return LLMResponse(
            id=response.id,
            created=response.created,
            choices=[choice.delta.content or "" for choice in response.choices],
            model=response.model,
            usage=usage,
            additional_info=additional_info,
        )

    def _extract_stream_tool_call_deltas(self, response: Any) -> List[Dict[str, Any]]:
        """Extract tool-call deltas from a streaming chunk (choice.delta.tool_calls).

        Args:
            response: A raw LiteLLM streaming chunk.

        Returns:
            List of dicts, one per tool-call delta:
            ``[{"index": int, "id": str|None,
            "function": {"name": str|None, "arguments": str}}]``
        """

        def _get(obj: Any, key: str, default: Any = None) -> Any:
            """Retrieve ``key`` from ``obj`` whether it is an object or a mapping.

            Tries ``getattr`` first (for LiteLLM model objects), then falls back
            to ``obj.get()`` (for plain dicts). Returns ``default`` if ``obj``
            is ``None`` or the key is absent on both paths.
            """
            if obj is None:
                return default
            v = getattr(obj, key, None)
            if v is not None:
                return v
            try:
                return obj.get(key, default)
            except (AttributeError, TypeError):
                return default

        deltas = []
        for choice in response.choices:
            delta = _get(choice, "delta")
            if delta is None:
                continue
            raw_tool_calls = _get(delta, "tool_calls")
            if not raw_tool_calls:
                continue
            for tc in raw_tool_calls:
                index = _get(tc, "index")
                if index is None:
                    continue
                func = _get(tc, "function")
                deltas.append(
                    {
                        "index": index,
                        "id": _get(tc, "id"),
                        "function": {
                            "name": _get(func, "name"),
                            "arguments": _get(func, "arguments") or "",
                        },
                    }
                )
        return deltas

    def _extract_tool_calls(self, response: Any) -> List[LLMToolCall]:
        """Extract tool calls from response choices.

        Args:
            response: List of response choices from LiteLLM

        Returns:
            List of LLMToolCall objects, empty if no tool calls found
        """
        return [
            LLMToolCall.from_litellm(tool_call)
            for choice in response.choices
            if choice.message.tool_calls
            for tool_call in choice.message.tool_calls
        ]

    @staticmethod
    def _first_finish_reason(response: Any) -> Optional[str]:
        """Return the first choice's ``finish_reason``, or None when absent."""
        if not response.choices:
            return None
        return getattr(response.choices[0], "finish_reason", None)

    def _format_text_completion_response(self, response: Any) -> LLMResponse:
        """Parses the LiteLLM text completion response to Rasa format."""
        formatted_response = LLMResponse(
            id=response.id,
            created=response.created,
            choices=[choice.text for choice in response.choices],
            model=response.model,
            finish_reason=self._first_finish_reason(response),
        )
        if (usage := response.usage) is not None:
            formatted_response.usage = self._usage_from_litellm_payload(usage)
        structlogger.debug(
            "base_litellm_client.formatted_response",
            formatted_response=formatted_response.to_dict(),
        )
        return formatted_response

    @staticmethod
    def _ensure_certificates() -> None:
        """Configures SSL certificates for LiteLLM.

        This method is invoked during client initialization.

        LiteLLM may utilize `openai` clients or other providers that require
        SSL verification settings through the `SSL_VERIFY` / `SSL_CERTIFICATE`
        environment variables or the `litellm.ssl_verify` /
        `litellm.ssl_certificate` global settings.

        This method ensures proper SSL configuration for both cases.
        """
        ensure_ssl_certificates_for_litellm_non_openai_based_clients()
        ensure_ssl_certificates_for_litellm_openai_based_clients()


@functools.lru_cache(maxsize=256)
def _model_supports_stream_options(model_name: str) -> bool:
    """Return whether LiteLLM lists ``stream_options`` for *model_name*.

    A capability probe: any failure inside LiteLLM's model introspection
    means "unknown", and the stream is requested without usage rather than
    failing the completion. Cached per model, so the introspection runs once
    rather than on every streamed completion.
    """
    try:
        model, provider, _, _ = get_llm_provider(model_name)
        supported_params = get_supported_openai_params(
            model=model, custom_llm_provider=provider
        )
    except Exception as error:
        structlogger.debug(
            "litellm_client.stream_options_probe_failed",
            model=model_name,
            error_type=type(error).__name__,
            event_info=(
                "Could not determine whether the provider supports "
                "stream_options; streaming without usage."
            ),
        )
        return False
    return "stream_options" in (supported_params or [])


def _provider_sent_no_chunks(stream: Any) -> bool:
    """Return whether a finished LiteLLM stream got no chunk from the provider.

    LiteLLM's stream wrapper always yields a closing chunk, even when the
    provider sent nothing, so callers never see an empty stream. Its ``chunks``
    list holds only what came from the provider, and an empty answer still
    leaves its finish chunk there. Any other stream type counts as non-empty.

    LiteLLM does not record every provider frame in ``chunks``, so the stream
    also counts as non-empty when the wrapper saw a finish reason or kept back
    any text. A stream is only reported empty when every one of these records
    is empty.
    """
    provider_chunks = getattr(stream, "chunks", None)
    if not isinstance(provider_chunks, list) or provider_chunks:
        return False
    return (
        getattr(stream, "received_finish_reason", None) is None
        and not getattr(stream, "holding_chunk", "")
        and not getattr(stream, "response_uptil_now", "")
    )
