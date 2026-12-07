"""Failures exposed by portable Session Runtime application services."""

from collections.abc import Iterator

from ..core import protocol as core_protocol


def exception_chain(error: BaseException) -> Iterator[BaseException]:
    """`error`, then its `__cause__`, or its `__context__` when it has no cause, and so on."""

    seen: set[int] = set()
    current: BaseException | None = error
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        yield current
        current = current.__cause__ or current.__context__


class HarnessInterruptedError(RuntimeError):
    pass


class HarnessCompletionFailedError(RuntimeError):
    def __init__(self, error: core_protocol.ProtocolError) -> None:
        super().__init__(error.message)
        self.error = error


class HarnessCommandRejectedError(RuntimeError):
    def __init__(
        self,
        rejected: core_protocol.RejectedApplyResult | core_protocol.CommandRejection,
    ) -> None:
        rejection = (
            rejected.rejection
            if isinstance(rejected, core_protocol.RejectedApplyResult)
            else rejected
        )
        message = f"Harness command rejected: {rejection.code}"
        if isinstance(rejection, core_protocol.InvalidCommandRejection):
            message = f"{message}: {rejection.error.message}"
        super().__init__(message)
        self.rejection = rejection


class RuntimeCommitError(RuntimeError):
    """The candidate Runtime state was not accepted by its journal."""


class AgentConfigurationError(ValueError):
    """The agent configuration or Session inputs a caller sent cannot open a Session."""


class ToolNameCollisionError(ValueError):
    """Two capability sources give their tools the same namespace or direct tool name.

    Raised while a Session prepares its capabilities, once the sources have listed their tools,
    so a caller can tell a configuration it must fix from other preparation failures.
    """


class UnboundCapabilityRouteError(ValueError):
    """A capability route has no handler.

    A Session saved by another build, or with tools this process does not provide, can route a
    tool that has no handler here: its restore refuses it (``saved=True``) and changes nothing.
    A prepare refuses a route whose handler the Host did not register.
    """

    def __init__(self, binding_id: str, *, saved: bool = False) -> None:
        if saved:
            message = f"Saved capability route {binding_id!r} has no handler in this build"
        else:
            message = f"Capability route {binding_id!r} has no registered handler"
        super().__init__(message)
        self.binding_id = binding_id
        """The route's binding ID."""


__all__ = [
    "AgentConfigurationError",
    "HarnessCommandRejectedError",
    "HarnessCompletionFailedError",
    "HarnessInterruptedError",
    "RuntimeCommitError",
    "ToolNameCollisionError",
    "UnboundCapabilityRouteError",
    "exception_chain",
]
