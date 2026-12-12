"""Read a text file held in memory the way the sandbox's ``read_file`` reads one from disk.

The in-memory Bashkit sandbox reads its files with these rules, and the Agents SDK's
``read_resource`` reads uploaded files with them, so both page text as ``read_file`` does in a
sandbox (``sandbox_helpers._read_file``): by line, from a zero-indexed ``offset``, up to ``limit``
lines and ``MAX_TEXT_PAGE_BYTES`` bytes. ``was_truncated`` is true when text remains after the page.
"""

import io
import locale
from dataclasses import dataclass

MAX_TEXT_PAGE_BYTES = 64_000


@dataclass(frozen=True, slots=True)
class TextPage:
    """One page of a text file, with ``read_file``'s counts."""

    content: str
    returned_bytes: int
    lines_read: int
    was_truncated: bool
    has_more_lines: bool = False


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
            )
        encoded = line.encode("utf-8")
        if returned_bytes + len(encoded) <= max_bytes:
            parts.append(line)
            returned_bytes += len(encoded)
            lines_read += 1
            continue
        prefix = encoded[: max_bytes - returned_bytes].decode("utf-8", errors="ignore")
        if prefix:
            parts.append(prefix)
            returned_bytes += len(prefix.encode("utf-8"))
            lines_read += 1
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
        )
    return TextPage(
        "".join(parts),
        returned_bytes,
        lines_read,
        was_truncated=False,
        has_more_lines=False,
    )


def decode_text(raw: bytes) -> str:
    """``raw`` decoded with the first encoding that reads it, as a sandbox's in-memory read does.

    The encodings are a byte-order mark's, UTF-8, the locale's, cp1252, then latin-1.
    """

    for encoding in text_encodings(raw):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("the file is not text in a supported encoding")


def text_encodings(raw: bytes) -> list[str]:
    """The encodings to try for ``raw``, in order, without repeats."""

    bom_encoding = (
        "utf-8-sig"
        if raw.startswith(b"\xef\xbb\xbf")
        else "utf-32"
        if raw.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff"))
        else "utf-16"
        if raw.startswith((b"\xff\xfe", b"\xfe\xff"))
        else None
    )
    return list(
        dict.fromkeys(
            encoding
            for encoding in (
                bom_encoding,
                "utf-8",
                locale.getpreferredencoding(False),
                "cp1252",
                "latin-1",
            )
            if encoding
        )
    )


__all__ = ["MAX_TEXT_PAGE_BYTES", "TextPage", "decode_text", "page_text", "text_encodings"]
