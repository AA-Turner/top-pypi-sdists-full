"""Recognize Temporal's activity failures by type name: host-neutral sandbox code never imports
Temporal.

In-process, a sandbox call raises its own error. Behind Temporal, it arrives as an ``ActivityError``
whose cause is an ``ApplicationError`` that keeps the original error's class name as its type. An
``ApplicationFailure`` reads as that ``ApplicationError`` would.
"""

import asyncio
import sys
from typing import TypeGuard

from ..errors import ApplicationFailure

_CANCELLATION_CARRIERS = frozenset({"ActivityError", "ChildWorkflowError", "NexusOperationError"})


def is_activity_error(error: BaseException | None) -> bool:
    """Whether ``error`` is Temporal's ``ActivityError``: an activity that failed in a Workflow."""

    return _is_named(error, "ActivityError")


def application_error_type(error: BaseException | None) -> str | None:
    """The type an ``ApplicationError`` or an ``ApplicationFailure`` carries, or None for any other
    error."""

    if isinstance(error, ApplicationFailure):
        return error.type
    if not _is_named(error, "ApplicationError"):
        return None
    error_type = getattr(error, "type", None)
    return error_type if isinstance(error_type, str) else None


def application_error_message(error: BaseException | None) -> str | None:
    """The message an ``ApplicationError`` or an ``ApplicationFailure`` carries, or None for any
    other error or an empty message."""

    if application_error_type(error) is None:
        return None
    message = getattr(error, "message", None)
    return message if isinstance(message, str) and message else None


def is_non_retryable(error: BaseException | None) -> bool:
    """Whether ``error`` is an ``ApplicationError`` its raiser marked non-retryable, or an
    ``ApplicationFailure`` it did not mark retryable."""

    if isinstance(error, ApplicationFailure):
        return not error.retryable
    return _is_named(error, "ApplicationError") and getattr(error, "non_retryable", False) is True


def is_retryable(error: BaseException) -> bool:
    """Whether another attempt can succeed: false only when ``error`` or an error that caused it
    is non-retryable."""

    current: BaseException | None = error
    while current is not None:
        if is_non_retryable(current):
            return False
        current = current.__cause__
    return True


def is_cancelled_exception(error: BaseException) -> bool:
    """Temporal's ``is_cancelled_exception``, by names only: a cancellation, or a failure a
    cancellation caused.

    An error that only shares a Temporal name, such as ``concurrent.futures.CancelledError``, is one
    too; ``is_temporal_cancellation`` tells them apart.
    """

    if isinstance(error, asyncio.CancelledError) or _is_named(error, "CancelledError"):
        return True
    return any(_is_named(error, carrier) for carrier in _CANCELLATION_CARRIERS) and _is_named(
        error.__cause__, "CancelledError"
    )


def is_temporal_error(error: BaseException | None, name: str) -> TypeGuard[BaseException]:
    """Whether ``error`` is an instance of Temporal's class ``name``, as ``isinstance`` would say.

    By name and ``temporalio`` module: an error that only shares the name, such as
    ``concurrent.futures.CancelledError`` or a user's own ``NondeterminismError``, is not
    Temporal's.
    """

    return error is not None and any(
        cls.__name__ == name and cls.__module__.startswith("temporalio.")
        for cls in type(error).__mro__
    )


def is_temporal_cancellation(error: BaseException) -> bool:
    """Like ``temporalio.exceptions.is_cancelled_exception``, without importing Temporal.

    Unlike ``is_cancelled_exception``, an error that only shares a Temporal name is not a
    cancellation.
    """

    # A Temporal error can only exist once its module is loaded.
    exceptions = sys.modules.get("temporalio.exceptions")
    if exceptions is None:
        return isinstance(error, asyncio.CancelledError)
    return bool(exceptions.is_cancelled_exception(error))


def _is_named(error: BaseException | None, name: str) -> bool:
    return error is not None and any(cls.__name__ == name for cls in type(error).__mro__)


__all__ = [
    "application_error_message",
    "application_error_type",
    "is_activity_error",
    "is_cancelled_exception",
    "is_non_retryable",
    "is_retryable",
    "is_temporal_cancellation",
    "is_temporal_error",
]
