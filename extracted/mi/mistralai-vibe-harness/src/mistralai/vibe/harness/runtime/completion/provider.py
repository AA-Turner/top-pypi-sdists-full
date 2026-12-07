"""Stateless completion provider contract and callable implementation."""

from collections.abc import AsyncIterator, Callable
from typing import Protocol, runtime_checkable

from .models import (
    CompletionRequest,
    CompletionRequestDescription,
    CompletionStreamItem,
)

type CompletionHandler = Callable[[CompletionRequest], AsyncIterator[CompletionStreamItem]]


@runtime_checkable
class CompletionProvider(Protocol):
    """Stream provider-neutral values for one committed completion request."""

    def complete(self, request: CompletionRequest) -> AsyncIterator[CompletionStreamItem]: ...


@runtime_checkable
class DescribedCompletionProvider(CompletionProvider, Protocol):
    """A provider that describes the request it sends for a completion, for GenAI telemetry.

    Each built-in provider derives it from the same fields its request builder reads.
    """

    def describe_request(self, request: CompletionRequest) -> CompletionRequestDescription:
        """What the provider's request for this completion carries."""
        ...


def describe_completion_request(
    provider: CompletionProvider, request: CompletionRequest
) -> CompletionRequestDescription:
    """Return the request a provider describes; an empty description for one that describes none."""
    if not isinstance(provider, DescribedCompletionProvider):
        return CompletionRequestDescription()
    return provider.describe_request(request)


class CallableCompletionProvider(CompletionProvider):
    """Expose a typed async completion function as a provider."""

    def __init__(self, handler: CompletionHandler) -> None:
        self._handler = handler

    def complete(self, request: CompletionRequest) -> AsyncIterator[CompletionStreamItem]:
        return self._handler(request)


__all__ = [
    "CallableCompletionProvider",
    "CompletionHandler",
    "CompletionProvider",
    "DescribedCompletionProvider",
    "describe_completion_request",
]
