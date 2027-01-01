"""The Message record."""

from .message import Message
from .vocabulary import (
    MAX_MESSAGE_CHARS,
    MessageRefusal,
    MessageState,
    SenderKind,
)

__all__ = [
    "MAX_MESSAGE_CHARS",
    "Message",
    "MessageRefusal",
    "MessageState",
    "SenderKind",
]
