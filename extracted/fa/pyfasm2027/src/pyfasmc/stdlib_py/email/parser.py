"""Pure-FASM `email.parser` facade (`Parser`, `BytesParser`)."""

from __future__ import annotations

from .message import EmailMessage, message_from_bytes, message_from_string


class Parser:
    """RFC 5322 text parser wrapper."""

    def parsestr(self, text: str) -> EmailMessage:
        return message_from_string(text)


class BytesParser:
    """RFC 5322 bytes parser wrapper."""

    def parsebytes(self, data: bytes) -> EmailMessage:
        return message_from_bytes(data)
