"""Pure-FASM compiled `email` package (RFC 5322, RFC 2045/2047 MIME)."""

from __future__ import annotations

from .message import EmailMessage, message_from_bytes, message_from_string

__all__ = [
    "EmailMessage",
    "message_from_bytes",
    "message_from_string",
]
