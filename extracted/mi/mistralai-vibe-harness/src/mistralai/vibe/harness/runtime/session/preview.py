"""A Session's preview: the text of its first user message that holds any."""

from collections.abc import Iterable, Sequence

from ...app_server.session.models.content import ContentBlock, TextContentBlock
from ...app_server.session.models.history import HistoryEntry, MessageHistoryEntry

PREVIEW_MAX_CHARS = 200


def _content_preview(content: Sequence[ContentBlock]) -> str:
    """The text of `content` on one line, cut to `PREVIEW_MAX_CHARS` with an ellipsis."""
    text = "\n".join(block.text for block in content if isinstance(block, TextContentBlock))
    text = text.strip().replace("\n", " ")
    if len(text) > PREVIEW_MAX_CHARS:
        return text[:PREVIEW_MAX_CHARS].rstrip() + "…"
    return text


def first_prompt_preview(entries: Iterable[HistoryEntry]) -> str:
    """The preview of the first user message in `entries` that holds text, else empty."""
    for entry in entries:
        if not (isinstance(entry, MessageHistoryEntry) and entry.role == "user"):
            continue
        if preview := _content_preview(entry.content):
            return preview
    return ""


__all__ = ["PREVIEW_MAX_CHARS", "first_prompt_preview"]
