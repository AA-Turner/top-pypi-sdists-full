"""Public Session API contract and ergonomic client."""

from importlib import import_module
from typing import Any

from . import models, procedures
from .client import SessionClient, SessionEventSequenceError, SessionNotAttachedError
from .client_callbacks import CallbackHandler
from .transport import (
    CHILD_SESSION_COMMAND_REFUSED,
    CHILD_SESSION_PUBLIC_ACCESS,
    BackgroundProcessErrorCode,
    ChildSessionProcedureRefusedError,
    SessionBackgroundProcessError,
    SessionBusyError,
    SessionCallbackRejectedError,
    SessionCallbackSettledError,
    SessionCompactionFailedError,
    SessionConfigRejectedCode,
    SessionConfigRejectedError,
    SessionEncryptionMismatchError,
    SessionEventStreamLostError,
    SessionForkRejectedCode,
    SessionForkRejectedError,
    SessionIdempotencyConflictError,
    SessionInstructionsRejectedError,
    SessionMessageRejectedError,
    SessionMessageRejection,
    SessionRewindPendingError,
    SessionRewindRejectedCode,
    SessionRewindRejectedError,
    SessionTerminatedError,
    SessionToolCallRejectedCode,
    SessionToolCallRejectedError,
    SessionTransport,
    SessionTurnActiveError,
    SessionTurnConflictError,
    UnsupportedSessionProcedureError,
)

__all__ = [
    *models.__all__,
    *procedures.__all__,
    "CHILD_SESSION_COMMAND_REFUSED",
    "CHILD_SESSION_PUBLIC_ACCESS",
    "CallbackHandler",
    "BackgroundProcessErrorCode",
    "ChildSessionProcedureRefusedError",
    "SessionBackgroundProcessError",
    "SessionBusyError",
    "SessionCallbackRejectedError",
    "SessionCallbackSettledError",
    "SessionClient",
    "SessionCompactionFailedError",
    "SessionConfigRejectedCode",
    "SessionConfigRejectedError",
    "SessionEventSequenceError",
    "SessionEventStreamLostError",
    "SessionForkRejectedCode",
    "SessionForkRejectedError",
    "SessionIdempotencyConflictError",
    "SessionEncryptionMismatchError",
    "SessionInstructionsRejectedError",
    "SessionMessageRejectedError",
    "SessionMessageRejection",
    "SessionNotAttachedError",
    "SessionRewindPendingError",
    "SessionRewindRejectedCode",
    "SessionRewindRejectedError",
    "SessionTerminatedError",
    "SessionToolCallRejectedCode",
    "SessionToolCallRejectedError",
    "SessionTurnActiveError",
    "SessionTurnConflictError",
    "SessionTransport",
    "UnsupportedSessionProcedureError",
]  # pyright: ignore[reportUnsupportedDunderAll]

_MODEL_EXPORTS = frozenset(models.__all__)
_PROCEDURE_EXPORTS = frozenset(procedures.__all__)


def __getattr__(name: str) -> Any:
    if name in _MODEL_EXPORTS:
        value = getattr(import_module("mistralai.vibe.harness.app_server.session.models"), name)
    elif name in _PROCEDURE_EXPORTS:
        value = getattr(import_module("mistralai.vibe.harness.app_server.session.procedures"), name)
    else:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    globals()[name] = value
    return value
