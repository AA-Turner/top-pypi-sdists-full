"""Live handler interfaces and revision-local capability bindings."""

from collections.abc import Mapping
from typing import Protocol, runtime_checkable

from .models import (
    CapabilityAbandonment,
    CapabilityBindingReference,
    CapabilityInvocation,
    CapabilityInvocationResult,
)


class BoundCapabilityHandler(Protocol):
    """Invoke one prepared capability without exposing Host execution mechanics."""

    async def invoke(
        self,
        invocation: CapabilityInvocation,
    ) -> CapabilityInvocationResult: ...


@runtime_checkable
class CapabilityAbandonmentHandler(Protocol):
    """Close Host state after Core semantically abandons an Action."""

    async def abandon(self, abandonment: CapabilityAbandonment) -> None: ...


@runtime_checkable
class ResumableCapabilityHandler(Protocol):
    """A handler whose call a restored Session invokes again, because invoking it resumes
    the same call instead of repeating its effect.

    Other Provided Tools that an earlier process may have run get an outcome-unknown result.
    """

    @property
    def resumes_restored_calls(self) -> bool: ...


class LiveCapabilityBindings:
    """Disposable Host objects matched to one serializable materialization."""

    def __init__(
        self,
        handlers: Mapping[str, BoundCapabilityHandler],
        *,
        unavailable: frozenset[str] = frozenset(),
    ) -> None:
        self._handlers = dict(handlers)
        self.unavailable = unavailable
        """The binding IDs with no handler in this build, bound to a stand-in that fails a
        Tool's calls and lets a Hook pass. Only a kept Session restores with any."""

    def resolve(self, reference: CapabilityBindingReference) -> BoundCapabilityHandler | None:
        """Return the handler bound to a serializable capability reference."""

        return self._handlers.get(reference.id)

    async def close(self) -> None:
        """Release live bindings when a revision is no longer retained."""


__all__ = [
    "BoundCapabilityHandler",
    "CapabilityAbandonmentHandler",
    "LiveCapabilityBindings",
]
