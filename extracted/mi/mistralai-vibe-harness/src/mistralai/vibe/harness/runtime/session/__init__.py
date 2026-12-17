"""Durable Session command handling, state, transactions, scheduling, and events."""

from typing import TYPE_CHECKING

from .._lazy_exports import lazy_exports as _lazy_exports

if TYPE_CHECKING:
    from .active_turn import (
        ActiveTurnCommandAdmission,
        ActiveTurnCommandCandidate,
        ActiveTurnCommandSource,
        ActiveTurnSessionCommand,
    )
    from .commands import (
        AgentMessageAccepted,
        AgentMessageCommand,
        InterruptTurnCommand,
        NotificationCommand,
        SendMessageCommand,
        SessionCommand,
        SessionCommandAccepted,
        SessionCommandBusy,
        SessionCommandHandler,
        SessionCommandRejected,
        SessionCommandResult,
        StartTurnCommand,
        SteerTurnCommand,
    )
    from .manual_compaction import (
        ContextCompacted,
        ContextCompactionFailed,
        ContextCompactionResult,
    )
    from .runtime import SessionRuntime
    from .state import RuntimeSessionState

_EXPORTS: dict[str, tuple[str, ...]] = {
    ".active_turn": (
        "ActiveTurnCommandAdmission",
        "ActiveTurnCommandCandidate",
        "ActiveTurnCommandSource",
        "ActiveTurnSessionCommand",
    ),
    ".commands": (
        "AgentMessageAccepted",
        "AgentMessageCommand",
        "InterruptTurnCommand",
        "NotificationCommand",
        "SendMessageCommand",
        "SessionCommand",
        "SessionCommandAccepted",
        "SessionCommandBusy",
        "SessionCommandHandler",
        "SessionCommandRejected",
        "SessionCommandResult",
        "StartTurnCommand",
        "SteerTurnCommand",
    ),
    ".manual_compaction": (
        "ContextCompacted",
        "ContextCompactionFailed",
        "ContextCompactionResult",
    ),
    ".runtime": ("SessionRuntime",),
    ".state": ("RuntimeSessionState",),
}

__all__ = [
    "AgentMessageAccepted",
    "AgentMessageCommand",
    "ActiveTurnCommandAdmission",
    "ActiveTurnCommandCandidate",
    "ActiveTurnCommandSource",
    "ActiveTurnSessionCommand",
    "ContextCompacted",
    "ContextCompactionFailed",
    "ContextCompactionResult",
    "InterruptTurnCommand",
    "NotificationCommand",
    "RuntimeSessionState",
    "SendMessageCommand",
    "SessionCommand",
    "SessionCommandAccepted",
    "SessionCommandBusy",
    "SessionCommandHandler",
    "SessionCommandRejected",
    "SessionCommandResult",
    "SessionRuntime",
    "StartTurnCommand",
    "SteerTurnCommand",
]

# A module `__getattr__` makes type checkers accept any imported name, so they do not see it.
if not TYPE_CHECKING:
    __getattr__, __dir__ = _lazy_exports(__name__, _EXPORTS, globals())
    del TYPE_CHECKING, _lazy_exports
