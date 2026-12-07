"""Recognize Temporal's activity failures by type name: host-neutral sandbox code never imports
Temporal.

In-process, a sandbox call raises its own error. Behind Temporal, it arrives as an ``ActivityError``
whose cause is an ``ApplicationError`` that keeps the original error's class name as its type.
"""

import asyncio

_CANCELLATION_CARRIERS = frozenset({"ActivityError", "ChildWorkflowError", "NexusOperationError"})


def is_activity_error(error: BaseException | None) -> bool:
    """Whether ``error`` is Temporal's ``ActivityError``: an activity that failed in a Workflow."""

    return _is_named(error, "ActivityError")


def application_error_type(error: BaseException | None) -> str | None:
    """The type an ``ApplicationError`` carries, or None for any other error."""

    if not _is_named(error, "ApplicationError"):
        return None
    error_type = getattr(error, "type", None)
    return error_type if isinstance(error_type, str) else None


def is_non_retryable(error: BaseException | None) -> bool:
    """Whether ``error`` is an ``ApplicationError`` its raiser marked non-retryable."""

    return _is_named(error, "ApplicationError") and getattr(error, "non_retryable", False) is True


def is_cancelled_exception(error: BaseException) -> bool:
    """Temporal's ``is_cancelled_exception``: a cancellation, or a failure a cancellation caused."""

    if isinstance(error, asyncio.CancelledError) or _is_named(error, "CancelledError"):
        return True
    return any(_is_named(error, carrier) for carrier in _CANCELLATION_CARRIERS) and _is_named(
        error.__cause__, "CancelledError"
    )


def _is_named(error: BaseException | None, name: str) -> bool:
    return error is not None and any(cls.__name__ == name for cls in type(error).__mro__)


__all__ = [
    "application_error_type",
    "is_activity_error",
    "is_cancelled_exception",
    "is_non_retryable",
]
