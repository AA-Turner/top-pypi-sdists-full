"""Shared data contracts for the Model Proxy package."""

from importlib import import_module
from typing import TYPE_CHECKING

from model_proxy.types.protocol import LLMCallProtocol

if TYPE_CHECKING:
    from model_proxy.types.llmcall import (
        LLMCallContext,
        OpenAIChatCompletionsRequest,
        OpenAIChatCompletionsResponse,
    )

_LLM_CALL_EXPORTS = (
    "LLMCallContext",
    "OpenAIChatCompletionsRequest",
    "OpenAIChatCompletionsResponse",
)
__all__ = (
    "LLMCallContext",
    "LLMCallProtocol",
    "OpenAIChatCompletionsRequest",
    "OpenAIChatCompletionsResponse",
)


def __getattr__(name: str):
    # Import SDK types only when a caller asks for an LLM call contract.
    if name not in _LLM_CALL_EXPORTS:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module("model_proxy.types.llmcall"), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()).union(__all__))
