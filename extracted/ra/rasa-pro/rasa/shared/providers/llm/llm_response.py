import functools
import json
import time
from dataclasses import asdict, dataclass, field
from typing import (
    Any,
    Awaitable,
    Callable,
    Dict,
    List,
    Optional,
    ParamSpec,
    Text,
    TypeVar,
    Union,
)

import structlog
from litellm.utils import ChatCompletionMessageToolCall
from pydantic import BaseModel, ValidationError

from rasa.shared.constants import KEY_TOOL_CALLS
from rasa.shared.exceptions import LLMToolResponseDecodeError
from rasa.shared.utils.dict_access import require_keys

structlogger = structlog.get_logger()

P = ParamSpec("P")
LLMResponseT = TypeVar("LLMResponseT", bound=Optional["LLMResponse"])


def coerce_token_count(value: Any) -> int:
    """Return a provider token count as an int, or 0 when it is absent."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0
    return int(value)


@dataclass
class LLMUsage:
    prompt_tokens: int
    """Number of prompt tokens used to generate completion."""

    completion_tokens: int
    """Number of generated tokens."""

    total_tokens: int = field(init=False)
    """Total number of used tokens. Prompt plus completion.

    Cached tokens and cache writes are already inside prompt tokens.
    """

    cached_tokens: int = 0
    """Prompt tokens served from an existing cache. A subset of prompt tokens."""

    cache_write_tokens: int = 0
    """Prompt tokens written into the cache on this call. A subset of prompt tokens."""

    def __post_init__(self) -> None:
        self.total_tokens = self.prompt_tokens + self.completion_tokens

    def has_tokens(self) -> bool:
        """Return whether the provider reported any tokens.

        Streamed content chunks carry a zero placeholder; only a chunk with
        real counts reports usage.
        """
        return self.prompt_tokens > 0 or self.completion_tokens > 0

    @classmethod
    def from_dict(cls, data: Dict[Text, Any]) -> "LLMUsage":
        """Create an LLMUsage object from a dictionary.

        Missing cache counts are 0 so payloads stored before those fields
        existed still load. Prompt and completion keep their previous lookup.

        Args:
            data: Usage mapping from a stored model response.

        Returns:
            The usage object. ``total_tokens`` is prompt plus completion.
        """
        return cls(
            prompt_tokens=data.get("prompt_tokens"),
            completion_tokens=data.get("completion_tokens"),
            cached_tokens=coerce_token_count(data.get("cached_tokens")),
            cache_write_tokens=coerce_token_count(data.get("cache_write_tokens")),
        )

    def to_dict(self) -> dict:
        """Converts the LLMUsage dataclass instance into a dictionary."""
        return asdict(self)


class LLMToolCall(BaseModel):
    """A class representing a response from an LLM tool call."""

    id: str
    """The ID of the tool call."""

    tool_name: str
    """The name of the tool that was called."""

    tool_args: Dict[str, Any]
    """The arguments passed to the tool call."""

    type: str = "function"
    """The type of the tool call."""

    @classmethod
    def from_dict(cls, data: Dict[Text, Any]) -> "LLMToolCall":
        """Creates an LLMToolResponse from a dictionary."""
        return cls(**data)

    @classmethod
    def from_litellm(cls, data: ChatCompletionMessageToolCall) -> "LLMToolCall":
        """Creates an LLMToolResponse from a dictionary."""
        try:
            tool_args = json.loads(data.function.arguments)
        except json.JSONDecodeError as e:
            structlogger.error(
                "llm_response.litellm_tool_call.invalid_arguments",
                tool_name=data.function.name,
                tool_call=data.function.arguments,
            )
            raise LLMToolResponseDecodeError(
                original_exception=e,
                message=(
                    f"Invalid arguments for tool call - `{data.function.name}`: "
                    f"`{data.function.arguments}`"
                ),
            ) from e

        return cls(
            id=data.id,
            tool_name=data.function.name,
            tool_args=tool_args,
            type=data.type,
        )


@dataclass
class LLMResponse:
    id: str
    """A unique identifier for the completion."""

    choices: List[str]
    """The list of completion choices the model generated for the input prompt."""

    created: int
    """The Unix timestamp (in seconds) of when the completion was created."""

    model: Optional[str] = None
    """The model used for completion."""

    usage: Optional[LLMUsage] = None
    """An optional details about the token usage for the API call."""

    additional_info: Optional[Dict] = None
    """Optional dictionary for storing additional information related to the
    completion that may not be covered by other fields."""

    latency_ms: Optional[float] = None
    """Total latency of the LLM API call, in milliseconds."""

    llm_time_to_first_token_ms: Optional[float] = None
    """Time from the start of the LLM call to the first non-empty content delta,
    in milliseconds. Only populated for streaming responses; None for non-streaming."""

    tool_calls: Optional[List[LLMToolCall]] = None
    """The list of tool calls the model generated for the input prompt."""

    finish_reason: Optional[str] = None
    """Why the model stopped generating the first choice (for example ``stop``,
    ``length`` or ``content_filter``). None when the provider does not say."""

    def response_text(self) -> Optional[str]:
        """Return the assistant's plain text, if any.

        Some providers may return text alongside tool calls — and ``None``
        content for tool-call-only responses. Callers can decide whether to
        emit such text or treat the response as tool-call-only.
        """
        if not self.choices:
            return None
        first_choice = self.choices[0]
        if first_choice is None:
            return None
        text = first_choice.strip()
        return text or None

    @classmethod
    def from_dict(cls, data: Dict[Text, Any]) -> "LLMResponse":
        """Creates an LLMResponse from a dictionary."""
        usage_data = data.get("usage", {})
        usage_obj = LLMUsage.from_dict(usage_data) if usage_data else None

        tool_calls_data = data.get(KEY_TOOL_CALLS, [])
        tool_calls_obj = None
        if tool_calls_data:
            parsed_tool_calls: List[LLMToolCall] = []
            for tool in tool_calls_data:
                try:
                    parsed_tool_calls.append(LLMToolCall.from_dict(tool))
                except (KeyError, TypeError, ValueError, ValidationError) as error:
                    structlogger.warning(
                        "llm_response.tool_call.parse_error",
                        error_type=type(error).__name__,
                        tool_call_id=tool.get("id") if isinstance(tool, dict) else None,
                    )
            tool_calls_obj = parsed_tool_calls or None

        require_keys(data, "id", "choices", "created", context="LLM response")
        return cls(
            id=data["id"],
            choices=data["choices"],
            created=data["created"],
            model=data.get("model"),
            usage=usage_obj,
            additional_info=data.get("additional_info"),
            latency_ms=data.get("latency_ms"),
            llm_time_to_first_token_ms=data.get("llm_time_to_first_token_ms"),
            tool_calls=tool_calls_obj,
            finish_reason=data.get("finish_reason"),
        )

    @classmethod
    def ensure_llm_response(cls, response: Union[str, "LLMResponse"]) -> "LLMResponse":
        if isinstance(response, LLMResponse):
            return response

        structlogger.warn("llm_response.deprecated_response_type", response=response)
        data = {"id": None, "choices": [response], "created": None}
        return LLMResponse.from_dict(data)

    def to_dict(self) -> dict:
        """Converts the LLMResponse dataclass instance into a dictionary."""
        result = asdict(self)
        if self.usage:
            result["usage"] = self.usage.to_dict()
        if self.tool_calls:
            result[KEY_TOOL_CALLS] = [tool.model_dump() for tool in self.tool_calls]
        return result


def measure_llm_latency(
    func: Callable[P, Awaitable[LLMResponseT]],
) -> Callable[P, Awaitable[LLMResponseT]]:
    @functools.wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> LLMResponseT:
        start = time.perf_counter()
        result = await func(*args, **kwargs)
        if isinstance(result, LLMResponse):
            result.latency_ms = (time.perf_counter() - start) * 1000
        return result

    return wrapper
