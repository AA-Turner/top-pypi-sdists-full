"""One LLM call with a fixed model, for callers such as Studio AI tagging.

The call returns a fixed success or error payload and never raises for provider
or configuration errors. Messages and logs never carry the prompt, the answer,
a key or a URL.
"""

from __future__ import annotations

import asyncio
import time
from enum import Enum
from typing import Any, Callable, Dict, NamedTuple, Optional, Union

import openai
import structlog
from litellm.exceptions import (
    APIConnectionError,
    ContextWindowExceededError,
    Timeout,
)
from pydantic import BaseModel, ConfigDict

from rasa.builder import config
from rasa.builder.provider_key import openai_client_for_current_key, provider_key
from rasa.shared.constants import (
    OPENAI_PROVIDER,
    PROVIDER_CONFIG_KEY,
)
from rasa.shared.exceptions import (
    ProviderClientAPIException,
    ProviderClientValidationError,
)
from rasa.shared.providers.llm.llm_response import LLMResponse
from rasa.shared.utils.llm import llm_factory

structlogger = structlog.get_logger()

LLM_CALL_TIMEOUT_SECONDS_MAX = 100
LLM_CALL_TIMEOUT_SECONDS_MIN = 1
LLM_CALL_TIMEOUT_MARGIN_SECONDS = 10
DEFAULT_SCHEMA_NAME = "response"
INSUFFICIENT_QUOTA_MARKER = "insufficient_quota"
FINISH_REASON_LENGTH = "length"
FINISH_REASON_CONTENT_FILTER = "content_filter"
# Studio waits 5 seconds for the status, so the key check must answer sooner.
STATUS_CHECK_TIMEOUT_SECONDS = 3
# Studio asks for the status on every availability check, including once per
# project on every live sweep, so one answer serves them all for a while.
STATUS_CACHE_SECONDS = 60
# A timeout, an unreachable provider or a 5xx may pass quickly, so it is reused
# for less time than an answer from the provider.
STATUS_CACHE_SECONDS_TRANSIENT = 5


class LLMCallErrorCode(str, Enum):
    """Error codes shared with Studio's tagging error codes."""

    NOT_CONFIGURED = "NOT_CONFIGURED"
    AUTH_FAILED = "AUTH_FAILED"
    RATE_LIMITED = "RATE_LIMITED"
    CONTEXT_TOO_LARGE = "CONTEXT_TOO_LARGE"
    UPSTREAM_TIMEOUT = "UPSTREAM_TIMEOUT"
    UNAVAILABLE = "UNAVAILABLE"
    UPSTREAM_ERROR = "UPSTREAM_ERROR"
    INVALID_REQUEST = "INVALID_REQUEST"


ERROR_MESSAGES: Dict[LLMCallErrorCode, str] = {
    LLMCallErrorCode.NOT_CONFIGURED: (
        "The LLM provider is not configured, or the model is not available."
    ),
    LLMCallErrorCode.AUTH_FAILED: "The LLM provider rejected the credentials.",
    LLMCallErrorCode.RATE_LIMITED: "The LLM provider rate limit was reached.",
    LLMCallErrorCode.CONTEXT_TOO_LARGE: (
        "The prompt or the answer is too large for the model."
    ),
    LLMCallErrorCode.UPSTREAM_TIMEOUT: "The LLM provider did not answer in time.",
    LLMCallErrorCode.UNAVAILABLE: "The LLM provider is unavailable.",
    LLMCallErrorCode.UPSTREAM_ERROR: "The LLM provider returned an error.",
    LLMCallErrorCode.INVALID_REQUEST: (
        "The LLM provider rejected the request or returned no answer."
    ),
}


class LLMCallStatus(BaseModel):
    """Whether the LLM call is configured, with which model, and a failed key check."""

    model_config = ConfigDict(frozen=True)

    configured: bool
    model: str
    error: Optional[LLMCallError] = None


class LLMCallUsage(BaseModel):
    """Token counts for one LLM call."""

    model_config = ConfigDict(frozen=True)

    input_tokens: int
    output_tokens: int


class LLMCallSuccess(BaseModel):
    """The answer of a successful LLM call."""

    model_config = ConfigDict(frozen=True)

    text: str
    model: Optional[str]
    finish_reason: Optional[str]
    usage: LLMCallUsage
    request_id: Optional[str]


class LLMCallError(BaseModel):
    """A failed LLM call, with a fixed message per code."""

    model_config = ConfigDict(frozen=True, use_enum_values=True)

    code: LLMCallErrorCode
    message: str
    retry_after_seconds: Optional[int] = None


class LLMCallFailure(BaseModel):
    """The payload of a failed LLM call."""

    model_config = ConfigDict(frozen=True)

    error: LLMCallError


LLMCallResult = Union[LLMCallSuccess, LLMCallFailure]

# Key check errors that may pass quickly.
_TRANSIENT_STATUS_CODES = frozenset(
    {LLMCallErrorCode.UPSTREAM_TIMEOUT, LLMCallErrorCode.UNAVAILABLE}
)

LLMCallStatus.model_rebuild()


class _StatusEntry(NamedTuple):
    """One key check: the key and base URL it checked, when it expires, its error."""

    key: str
    base_url: str
    expires_at: float
    error: Optional[LLMCallError]


class _KeyCheck:
    """Checks the current key and reuses the answer while it is fresh.

    The client is kept so the next check reuses its connections while the key
    and the base URL stay the same; ``openai_client_for_current_key`` swaps it
    when either changes. The lock lets concurrent status requests share one
    check.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = asyncio.Lock()
        self._client: Optional[openai.AsyncOpenAI] = None
        self._entry: Optional[_StatusEntry] = None

    async def error(self) -> Optional[LLMCallError]:
        async with self._lock:
            client = self._client = openai_client_for_current_key(self._client)
            key, base_url = client.api_key, str(client.base_url)
            entry = self._entry
            if (
                entry is not None
                and entry.key == key
                and entry.base_url == base_url
                and self._clock() < entry.expires_at
            ):
                return entry.error

            error = await _check_key(client)
            expires_at = self._clock() + _cache_seconds(error)
            self._entry = _StatusEntry(key, base_url, expires_at, error)
            return error


_key_check = _KeyCheck()


async def llm_call_status() -> LLMCallStatus:
    """Return whether the LLM call is configured, and the model it uses.

    A non-blank ``OPENAI_API_KEY`` counts as configured. This includes the AI
    gateway, where the Studio CLI sets the license as the key. A configured key
    is then checked by listing the provider's models, which costs no tokens.
    The answer is reused while the key and the base URL stay the same: for
    STATUS_CACHE_SECONDS, or STATUS_CACHE_SECONDS_TRANSIENT when the check
    timed out or the provider was unavailable.

    Returns:
        The status with the configured flag, the model name, and the error of
        the key check, if it failed.
    """
    if not _is_configured():
        return LLMCallStatus(configured=False, model=config.LLM_CALL_MODEL)
    return LLMCallStatus(
        configured=True, model=config.LLM_CALL_MODEL, error=await _key_check.error()
    )


def _cache_seconds(error: Optional[LLMCallError]) -> float:
    if error is not None and error.code in _TRANSIENT_STATUS_CODES:
        return STATUS_CACHE_SECONDS_TRANSIENT
    return STATUS_CACHE_SECONDS


async def _check_key(client: openai.AsyncOpenAI) -> Optional[LLMCallError]:
    """List the provider's models to see whether it takes the key.

    Only a 401 counts as a rejected key. A 403 means the key works but may not
    list models, as with an OpenAI restricted key, and a gateway may not serve
    the list at all, so any other client error passes too. The model itself is
    not checked: a gateway may list it under another name. Anything else that
    goes wrong, such as a proxy answering 200 with a page that is not a model
    list, counts as the provider being unavailable, so the status never fails.
    """
    code: Optional[LLMCallErrorCode] = None
    try:
        await client.with_options(
            timeout=STATUS_CHECK_TIMEOUT_SECONDS, max_retries=0
        ).models.list()
    except openai.AuthenticationError:
        code = LLMCallErrorCode.AUTH_FAILED
    except openai.APITimeoutError:
        code = LLMCallErrorCode.UPSTREAM_TIMEOUT
    except openai.APIConnectionError:
        code = LLMCallErrorCode.UNAVAILABLE
    except openai.APIStatusError as exc:
        if exc.status_code >= 500:
            code = LLMCallErrorCode.UNAVAILABLE
    except Exception as exc:
        # The exception's message may quote the response, so only its type is
        # logged.
        structlogger.warning(
            "builder.llm_call.status_check_unexpected_error",
            error_type=type(exc).__name__,
        )
        code = LLMCallErrorCode.UNAVAILABLE

    if code is None:
        return None
    structlogger.warning("builder.llm_call.status_check_failed", code=code.value)
    return LLMCallError(code=code, message=ERROR_MESSAGES[code])


def llm_call_timeout_seconds(response_timeout: float) -> float:
    """Return the provider timeout that fits inside the server's response timeout.

    The call gets ``response_timeout`` minus LLM_CALL_TIMEOUT_MARGIN_SECONDS, so
    the server can still answer before its own response timeout. ``run_llm_call``
    caps the result at LLM_CALL_TIMEOUT_SECONDS_MAX.

    Args:
        response_timeout: The server's response timeout, in seconds.

    Returns:
        The provider timeout, never below LLM_CALL_TIMEOUT_SECONDS_MIN. Falling
        back to the minimum logs a warning, because the call will likely time out.
    """
    timeout_seconds = response_timeout - LLM_CALL_TIMEOUT_MARGIN_SECONDS
    if timeout_seconds >= LLM_CALL_TIMEOUT_SECONDS_MIN:
        return timeout_seconds
    structlogger.warning(
        "builder.llm_call.response_timeout_too_short",
        response_timeout=response_timeout,
        timeout_seconds=LLM_CALL_TIMEOUT_SECONDS_MIN,
    )
    return LLM_CALL_TIMEOUT_SECONDS_MIN


async def run_llm_call(
    prompt: str,
    response_schema: Optional[Dict[str, Any]],
    schema_name: str = DEFAULT_SCHEMA_NAME,
    timeout_seconds: float = LLM_CALL_TIMEOUT_SECONDS_MAX,
) -> LLMCallResult:
    """Send one prompt to the fixed model and return a fixed payload.

    Args:
        prompt: The prompt, sent as a single user message.
        response_schema: A JSON schema the answer must follow (strict mode), or
            None for a plain-text answer.
        schema_name: The schema name sent to the provider.
        timeout_seconds: How long to wait for the provider, capped at
            LLM_CALL_TIMEOUT_SECONDS_MAX.

    Returns:
        The answer, or a failure with an error code. Provider and configuration
        errors never raise.
    """
    if not _is_configured():
        return _failure(LLMCallErrorCode.NOT_CONFIGURED, original_type=None)

    started = time.perf_counter()
    try:
        client = llm_factory(
            {
                PROVIDER_CONFIG_KEY: OPENAI_PROVIDER,
                "model": config.LLM_CALL_MODEL,
                "timeout": min(timeout_seconds, LLM_CALL_TIMEOUT_SECONDS_MAX),
            },
            {PROVIDER_CONFIG_KEY: OPENAI_PROVIDER},
        )
        response = await client.acompletion(
            prompt, **_completion_kwargs(response_schema, schema_name)
        )
    except ProviderClientValidationError as exc:
        return _failure(
            LLMCallErrorCode.NOT_CONFIGURED,
            type(exc).__name__,
            latency_ms=_elapsed_ms(started),
        )
    except ProviderClientAPIException as exc:
        return _failure_from_exception(
            exc.original_exception, latency_ms=_elapsed_ms(started)
        )

    return _result_from_response(response, latency_ms=_elapsed_ms(started))


def _is_configured() -> bool:
    return provider_key(OPENAI_PROVIDER).is_set


def _completion_kwargs(
    response_schema: Optional[Dict[str, Any]], schema_name: str
) -> Dict[str, Any]:
    if response_schema is None:
        return {}
    return {
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": schema_name,
                "schema": response_schema,
                "strict": True,
            },
        }
    }


def _result_from_response(response: LLMResponse, latency_ms: float) -> LLMCallResult:
    finish_reason = response.finish_reason
    if finish_reason == FINISH_REASON_LENGTH:
        return _failure(
            LLMCallErrorCode.CONTEXT_TOO_LARGE,
            None,
            finish_reason=finish_reason,
            latency_ms=latency_ms,
        )
    if finish_reason == FINISH_REASON_CONTENT_FILTER or not response.response_text():
        return _failure(
            LLMCallErrorCode.INVALID_REQUEST,
            None,
            finish_reason=finish_reason,
            latency_ms=latency_ms,
        )

    usage = LLMCallUsage(
        input_tokens=response.usage.prompt_tokens if response.usage else 0,
        output_tokens=response.usage.completion_tokens if response.usage else 0,
    )
    structlogger.info(
        "builder.llm_call.done",
        model=response.model,
        finish_reason=response.finish_reason,
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        latency_ms=latency_ms,
    )
    return LLMCallSuccess(
        text=response.choices[0],
        model=response.model,
        finish_reason=response.finish_reason,
        usage=usage,
        request_id=response.id,
    )


def _failure_from_exception(
    original: Optional[BaseException], latency_ms: float
) -> LLMCallFailure:
    """Map the provider's original exception to an error code.

    The type is checked before the status, because litellm's ``Timeout`` and
    ``APIConnectionError`` both carry a status code that would map wrongly.
    """
    original_type = type(original).__name__
    if isinstance(original, (asyncio.TimeoutError, Timeout)):
        return _failure(
            LLMCallErrorCode.UPSTREAM_TIMEOUT, original_type, latency_ms=latency_ms
        )
    if isinstance(original, APIConnectionError):
        return _failure(
            LLMCallErrorCode.UNAVAILABLE, original_type, latency_ms=latency_ms
        )
    if isinstance(original, ContextWindowExceededError):
        return _failure(
            LLMCallErrorCode.CONTEXT_TOO_LARGE, original_type, latency_ms=latency_ms
        )

    status = getattr(original, "status_code", None)
    if status == 429:
        if INSUFFICIENT_QUOTA_MARKER in str(original):
            return _failure(
                LLMCallErrorCode.NOT_CONFIGURED, original_type, latency_ms=latency_ms
            )
        return _failure(
            LLMCallErrorCode.RATE_LIMITED,
            original_type,
            retry_after_seconds=_retry_after_seconds(original),
            latency_ms=latency_ms,
        )
    return _failure(_code_for_status(status), original_type, latency_ms=latency_ms)


def _code_for_status(status: Optional[int]) -> LLMCallErrorCode:
    if status in (401, 403):
        return LLMCallErrorCode.AUTH_FAILED
    if status == 404:
        return LLMCallErrorCode.NOT_CONFIGURED
    if status in (408, 504):
        return LLMCallErrorCode.UPSTREAM_TIMEOUT
    if status == 503:
        return LLMCallErrorCode.UNAVAILABLE
    if status == 409 or (isinstance(status, int) and status >= 500):
        return LLMCallErrorCode.UPSTREAM_ERROR
    if isinstance(status, int) and 400 <= status < 500:
        return LLMCallErrorCode.INVALID_REQUEST
    return LLMCallErrorCode.UPSTREAM_ERROR


def _retry_after_seconds(original: Optional[BaseException]) -> Optional[int]:
    response = getattr(original, "response", None)
    headers = getattr(response, "headers", None)
    if headers is None:
        return None
    try:
        return int(headers.get("retry-after"))
    except (TypeError, ValueError):
        return None


def _failure(
    code: LLMCallErrorCode,
    original_type: Optional[str],
    retry_after_seconds: Optional[int] = None,
    finish_reason: Optional[str] = None,
    latency_ms: Optional[float] = None,
) -> LLMCallFailure:
    structlogger.warning(
        "builder.llm_call.failed",
        code=code.value,
        original_type=original_type,
        finish_reason=finish_reason,
        latency_ms=latency_ms,
    )
    return LLMCallFailure(
        error=LLMCallError(
            code=code,
            message=ERROR_MESSAGES[code],
            retry_after_seconds=retry_after_seconds,
        )
    )


def _elapsed_ms(started: float) -> float:
    return (time.perf_counter() - started) * 1000
