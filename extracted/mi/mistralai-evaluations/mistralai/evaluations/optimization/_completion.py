"""Shared helper for reading the text of a chat completion."""

from typing import Any

from mistralai.client.models import TextChunk


def answer_text(content: Any) -> str:
    """The answer text of a completion message.

    ``content`` is a plain string, or a list of chunks (reasoning models return a thinking chunk
    beside the text). Only text chunks are kept, in order: thinking and other chunk types are
    dropped. ``None`` and unset content give ``""``."""
    if isinstance(content, str):
        return content
    if not content:
        return ""
    return "".join(chunk.text for chunk in content if isinstance(chunk, TextChunk))
