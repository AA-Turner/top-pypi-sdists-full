"""Messages a hook hands its agent: which fit (`room`), and what became of them (`message_handover`). Both copied beside the hooks."""

from . import message_handover, room

__all__ = ["message_handover", "room"]
