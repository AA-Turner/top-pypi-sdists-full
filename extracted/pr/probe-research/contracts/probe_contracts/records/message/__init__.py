"""The Message record."""

from .message import Message
from .vocabulary import (
    MAX_MESSAGE_CHARS,
    MessageDecision,
    MessageRefusal,
    MessageState,
    SenderKind,
)

__all__ = [
    "MAX_MESSAGE_CHARS",
    "Message",
    "MessageDecision",
    "MessageRefusal",
    "MessageState",
    "SenderKind",
]
