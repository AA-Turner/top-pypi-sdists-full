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


class HarnessTurnFailedError(RuntimeError):
    """Raised by a built-in tool, a filesystem write or sandbox provisioning to fail its Turn with
    `error`."""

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


class ApplicationFailure(Exception):  # noqa: N818 - Temporal's name for the failure it maps to
    """A failure named by its class, and whether another attempt can succeed.

    Host-neutral code raises it where it would raise Temporal's ``ApplicationError``: the
    ``activity_errors`` helpers read its ``type`` and ``retryable`` as they read that error's.
    ``runtime.application_errors`` maps it where Temporal would read it, reading ``temporalio``
    and ``mistralai.workflows`` only from ``sys.modules``; the Workflows host's
    ``application_errors`` re-exports that module. In Workflow code it is a plain error, which
    fails the Workflow task: catch it there.
    ``retryable`` has no default: ``ApplicationError`` is retried unless told otherwise,
    so code moving from one to the other says which it means.
    """

    def __init__(self, message: str, *, retryable: bool) -> None:
        super().__init__(message)
        self.message = message
        self.retryable = retryable

    @property
    def type(self) -> str:
        return type(self).__name__

    def __str__(self) -> str:
        # As Temporal's ``ApplicationError`` reads, so a message built from either is the same.
        return f"{self.type}: {self.message}"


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
    "ApplicationFailure",
    "HarnessCommandRejectedError",
    "HarnessCompletionFailedError",
    "HarnessInterruptedError",
    "HarnessTurnFailedError",
    "RuntimeCommitError",
    "ToolNameCollisionError",
    "UnboundCapabilityRouteError",
    "exception_chain",
]
