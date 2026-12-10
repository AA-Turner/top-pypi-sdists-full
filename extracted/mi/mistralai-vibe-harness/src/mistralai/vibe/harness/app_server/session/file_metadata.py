"""Filename and MIME metadata rules shared by every file-upload host.

Hosts infer a declared type from the filename or a content sample, accept only the types
below within the size and name limits, and hold the content of a text type to UTF-8 text,
since no binary signature identifies text.
"""

import codecs
import mimetypes
import re
from collections.abc import AsyncIterator
from pathlib import Path

FILE_MIME_SAMPLE_BYTES = 8 * 1024

DOCUMENT_UPLOAD_MIME_TYPES = frozenset(
    {
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.ms-outlook",
    }
)
"""Document MIME types accepted for uploads."""

# Accepted types whose content is binary, so storage can check it for their signature.
_BINARY_UPLOAD_MIME_TYPES = (
    frozenset(
        {
            "image/png",
            "image/gif",
            "image/jpeg",
            "image/jpg",
            "image/webp",
            "image/heic",
            "image/heif",
            "audio/mpeg",
            "audio/mp3",
            "audio/wav",
            "audio/wave",
            "audio/x-wav",
            "audio/mp4",
            "audio/x-m4a",
            "audio/mp4a-latm",
            "audio/ogg",
            "audio/flac",
            "audio/x-flac",
        }
    )
    | DOCUMENT_UPLOAD_MIME_TYPES
)
# Accepted types besides ``text/*`` whose content is text: no signature identifies it.
_TEXT_UPLOAD_MIME_TYPES = frozenset(
    {
        "message/rfc822",
        "application/csv",
        "application/x-perl",
        "application/toml",
        "application/x-ruby",
        "application/xml",
        "image/svg+xml",
        "application/javascript",
        "application/x-httpd-php",
        "application/dart",
        "application/vnd.dart",
        "application/sql",
        "application/x-sql",
        "application/yaml",
        "application/json",
        "application/jsonlines",
        "application/x-tex",
        "application/typescript",
        "application/x-sh",
    }
)
ACCEPTED_UPLOAD_MIME_TYPES = _BINARY_UPLOAD_MIME_TYPES | _TEXT_UPLOAD_MIME_TYPES
"""The types uploads accept besides any ``text/<subtype>``."""
MAX_UPLOAD_BYTES = 100 * 1024 * 1024
"""The most bytes one upload may hold, 100 MiB."""
MAX_UPLOAD_NAME_LENGTH = 255
"""The longest file name, in characters, an upload may declare."""
# A text type must name a subtype, rather than a wildcard or malformed MIME value.
_TEXT_SUBTYPE = re.compile(r"text/[a-z0-9!#$%&'+.^_`|~-]+")
_NOT_TEXT = "Text uploads must be valid UTF-8 without NUL bytes"
# Platform MIME tables map these code extensions to other media types (MPEG transport stream,
# an XML format, an executable), so their source files would be refused.
_CODE_EXTENSION_MIME_TYPES = {
    ".ts": "application/typescript",
    ".mts": "application/typescript",
    ".cts": "application/typescript",
    ".rs": "text/x-rust",
    ".bat": "text/x-msdos-batch",
}


def infer_mime_type(filename: str, sample: bytes) -> str:
    """Use the host MIME database, then distinguish UTF-8 text from binary bytes.

    The sample may end within a UTF-8 character. This detects a declared MIME type;
    the host still validates whether its complete content is supported.
    """
    return guess_mime_type(filename) or sniff_mime_type(sample)


def guess_mime_type(filename: str) -> str | None:
    """Return the normalized type for a filename's extension, if the host MIME database knows one.

    A few code extensions take their source-code type before the database is consulted.
    """
    code_type = _CODE_EXTENSION_MIME_TYPES.get(Path(filename).suffix.lower())
    if code_type is not None:
        return code_type
    guessed = mimetypes.guess_type(filename, strict=False)[0]
    return normalize_mime_type(guessed) if guessed is not None else None


def sniff_mime_type(sample: bytes) -> str:
    """Classify a leading sample as UTF-8 text or binary; it may end mid-character."""
    if b"\x00" in sample:
        return "application/octet-stream"
    try:
        codecs.getincrementaldecoder("utf-8")().decode(sample, final=False)
    except UnicodeDecodeError:
        return "application/octet-stream"
    return "text/plain"


def normalize_mime_type(mime_type: str) -> str:
    """Lowercase the type and drop parameters such as ``; charset=utf-8``."""
    return mime_type.split(";", 1)[0].strip().lower()


def accepted_upload_mime_type(mime_type: str) -> str | None:
    """Return the normalized type when uploads accept it, else ``None``."""
    declared_type = normalize_mime_type(mime_type)
    if (
        _TEXT_SUBTYPE.fullmatch(declared_type) is None
        and declared_type not in ACCEPTED_UPLOAD_MIME_TYPES
    ):
        return None
    return declared_type


def is_text_mime_type(mime_type: str) -> bool:
    """Whether content of an accepted type must be UTF-8 text without NUL bytes."""
    return mime_type.startswith("text/") or mime_type in _TEXT_UPLOAD_MIME_TYPES


class UploadRefusedError(ValueError):
    """A host refused a file as upload input: its type, its size, or its content."""


class UploadContentInvalidError(UploadRefusedError):
    """The content does not match its declared type; sending it again cannot succeed."""


class TextContentValidator:
    """Check streamed text content chunk by chunk; a sequence may span chunks."""

    def __init__(self) -> None:
        self._decoder = codecs.getincrementaldecoder("utf-8")()

    def feed(self, chunk: bytes, *, final: bool = False) -> None:
        """Refuse a NUL byte or invalid UTF-8; ``final`` also refuses an unfinished sequence."""
        # In UTF-8 the NUL byte only ever encodes U+0000.
        if b"\x00" in chunk:
            raise UploadContentInvalidError(_NOT_TEXT)
        try:
            self._decoder.decode(chunk, final=final)
        except UnicodeDecodeError:
            raise UploadContentInvalidError(_NOT_TEXT) from None


def upload_source_name(source: str | Path | bytes | AsyncIterator[bytes], name: str | None) -> str:
    """Use a path's basename; bytes and streams require an explicit display name."""
    filename = name or (Path(source).name if isinstance(source, str | Path) else None)
    if not filename:
        raise ValueError("A filename is required for byte and stream uploads")
    return filename
