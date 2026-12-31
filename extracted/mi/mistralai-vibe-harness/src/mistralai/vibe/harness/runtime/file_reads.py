"""Read a text file held in memory the way the sandbox's ``read_file`` reads one from disk.

The in-memory Bashkit sandbox reads its files with these rules, and the Agents SDK's
``read_resource`` reads uploaded files with them, so both page text as ``read_file`` does in a
sandbox (``sandbox_helpers._read_file``): by line, from a zero-indexed ``offset``, up to ``limit``
lines and ``MAX_TEXT_PAGE_BYTES`` bytes. ``was_truncated`` is true when text remains after the page.
"""

import io
from dataclasses import dataclass

from ..sandbox_helpers import filesystem, images, line_endings
from ..sandbox_helpers import text_encodings as encoding_helpers

MAX_TEXT_PAGE_BYTES = 64_000


@dataclass(frozen=True, slots=True)
class TextPage:
    """One page of a text file, with ``read_file``'s counts."""

    content: str
    returned_bytes: int
    lines_read: int
    was_truncated: bool
    has_more_lines: bool = False
    escaped_bytes: int = 0


def page_text(
    text: str, *, offset: int, limit: int | None, max_bytes: int = MAX_TEXT_PAGE_BYTES
) -> TextPage:
    """The lines of ``text`` from ``offset``, up to ``limit`` lines and ``max_bytes`` bytes.

    A line that does not fit in the bytes left is cut at a character boundary and ends the page.
    ``has_more_lines`` is true when another line starts at ``offset + lines_read``.
    """

    parts: list[str] = []
    returned_bytes = 0
    lines_read = 0
    escaped_bytes = 0
    # newline="" splits lines as reading the file does, and keeps each line ending unchanged.
    lines = io.StringIO(text, newline="")
    for index, line in enumerate(lines):
        if index < offset:
            continue
        if limit is not None and lines_read >= limit:
            return TextPage(
                "".join(parts),
                returned_bytes,
                lines_read,
                was_truncated=True,
                has_more_lines=True,
                escaped_bytes=escaped_bytes,
            )
        shown_line, line_escaped = encoding_helpers.shown_with_count(line)
        encoded = shown_line.encode("utf-8")
        if returned_bytes + len(encoded) <= max_bytes:
            parts.append(shown_line)
            returned_bytes += len(encoded)
            lines_read += 1
            escaped_bytes += line_escaped
            continue
        prefix = encoded[: max_bytes - returned_bytes].decode("utf-8", errors="ignore")
        if prefix:
            parts.append(prefix)
            returned_bytes += len(prefix.encode("utf-8"))
            lines_read += 1
            if line_escaped:
                escaped_bytes += encoding_helpers.count_escaped(line[: len(prefix)])
            # Peek one character from the open stream in O(1): newline="" does no translation,
            # so any unread character guarantees a line at offset + lines_read.
            has_more_lines = bool(lines.read(1))
        else:
            has_more_lines = True
        return TextPage(
            "".join(parts),
            returned_bytes,
            lines_read,
            was_truncated=True,
            has_more_lines=has_more_lines,
            escaped_bytes=escaped_bytes,
        )
    return TextPage(
        "".join(parts),
        returned_bytes,
        lines_read,
        was_truncated=False,
        has_more_lines=False,
        escaped_bytes=escaped_bytes,
    )


def decode_text_with_encoding(
    raw: bytes, *, path: str | None = None
) -> tuple[str, encoding_helpers.TextEncoding]:
    sniff_limit = line_endings.MAX_NEWLINE_SNIFF_BYTES
    sample = raw[:sniff_limit]
    lookahead = raw[sniff_limit : sniff_limit + 3]
    prefix = raw[: filesystem.SNIFF_BYTES]
    for encoding in encoding_helpers.candidate_encodings(sample, lookahead=lookahead):
        if b"\x00" in prefix and not encoding.codec.startswith(("utf-16", "utf-32")):
            if path is not None:
                raise images.binary_file(path)
            raise ValueError("the file is binary, not text")
        try:
            return raw.decode(encoding.codec, errors=encoding.errors), encoding
        except UnicodeDecodeError:
            continue
    raise ValueError("the file is not text in a supported encoding")


def decode_text(raw: bytes) -> str:
    """``raw`` decoded with the encoding chosen for it, as a sandbox's in-memory read does."""

    text, _ = decode_text_with_encoding(raw)
    return encoding_helpers.shown(text)


def text_encodings(raw: bytes) -> list[str]:
    """The encodings to try for ``raw``, in order, without repeats."""

    sniff_limit = line_endings.MAX_NEWLINE_SNIFF_BYTES
    return [
        encoding.codec
        for encoding in encoding_helpers.candidate_encodings(
            raw[:sniff_limit], lookahead=raw[sniff_limit : sniff_limit + 3]
        )
    ]


__all__ = [
    "MAX_TEXT_PAGE_BYTES",
    "TextPage",
    "decode_text",
    "decode_text_with_encoding",
    "page_text",
    "text_encodings",
]
