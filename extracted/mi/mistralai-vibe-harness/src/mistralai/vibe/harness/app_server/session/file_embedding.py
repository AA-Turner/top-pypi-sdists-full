"""Read caller-owned files into bounded, self-contained Session content."""

import asyncio
import base64
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4

from ...session_values import EMBEDDED_RESOURCE_URI_PREFIX
from .file_metadata import (
    FILE_MIME_SAMPLE_BYTES,
    UploadContentInvalidError,
    UploadRefusedError,
    guess_mime_type,
    sniff_mime_type,
    upload_source_name,
)
from .file_sources import read_file_source, sanitize_filename
from .file_upload import FileUploader
from .models.content import EmbeddedResourceContentBlock


@dataclass(frozen=True, slots=True)
class FileEmbeddingPolicy:
    max_file_bytes: int = 20 * 1024 * 1024
    read_timeout_seconds: float = 300

    def __post_init__(self) -> None:
        if min(self.max_file_bytes, self.read_timeout_seconds) <= 0:
            raise ValueError("File embedding limits must be positive")


DEFAULT_FILE_EMBEDDING_POLICY = FileEmbeddingPolicy()


class FileEmbedder(FileUploader):
    """Return self-contained message content from a bounded file snapshot."""

    def __init__(self, policy: FileEmbeddingPolicy = DEFAULT_FILE_EMBEDDING_POLICY) -> None:
        self._policy = policy

    async def __call__(
        self,
        session_id: str,
        source: str | Path | bytes | AsyncIterator[bytes],
        *,
        name: str | None,
        media_type: str | None,
    ) -> EmbeddedResourceContentBlock:
        return await embed_file(source, name=name, media_type=media_type, policy=self._policy)


async def embed_file(
    source: str | Path | bytes | AsyncIterator[bytes],
    *,
    name: str | None,
    media_type: str | None,
    policy: FileEmbeddingPolicy,
) -> EmbeddedResourceContentBlock:
    """Snapshot one source without storage, transport I/O, or message submission."""
    filename = sanitize_filename(upload_source_name(source, name))
    # Refuse a type known before the read so one-shot streams stay unconsumed.
    declared = (media_type or guess_mime_type(filename) or "").lower()
    if declared and not supports_inline_file(declared):
        raise UploadRefusedError(
            "File embedding supports UTF-8 text, JSON, XML and common images only"
        )
    async with asyncio.timeout(policy.read_timeout_seconds):
        snapshot = await read_file_source(source, policy.max_file_bytes)
    media_type = declared or sniff_mime_type(snapshot[:FILE_MIME_SAMPLE_BYTES])
    if not supports_inline_file(media_type):
        raise UploadRefusedError(
            "File embedding supports UTF-8 text, JSON, XML and common images only"
        )
    text = validate_inline_bytes(snapshot, media_type)
    uri = f"{EMBEDDED_RESOURCE_URI_PREFIX}ef_{uuid4().hex}/{quote(filename, safe='')}"
    if text is None:
        return EmbeddedResourceContentBlock(
            uri=uri, media_type=media_type, blob=base64.b64encode(snapshot).decode("ascii")
        )
    return EmbeddedResourceContentBlock(uri=uri, media_type=media_type, text=text)


def supports_inline_file(media_type: str) -> bool:
    return bool(re.fullmatch(r"text/[a-z0-9!#$&^_.+-]+", media_type)) or media_type in {
        "application/csv",
        "application/dart",
        "application/graphql",
        "application/javascript",
        "application/json",
        "application/jsonl",
        "application/jsonlines",
        "application/sql",
        "application/typescript",
        "application/vnd.dart",
        "application/x-httpd-php",
        "application/x-javascript",
        "application/x-perl",
        "application/x-sh",
        "application/x-sql",
        "application/x-yaml",
        "application/xml",
        "application/yaml",
        "image/png",
        "image/jpeg",
        "image/webp",
        "image/gif",
    }


def validate_inline_bytes(data: bytes, media_type: str) -> str | None:
    if media_type.startswith("image/"):
        valid = {
            "image/png": data.startswith(b"\x89PNG\r\n\x1a\n"),
            "image/jpeg": data.startswith(b"\xff\xd8\xff"),
            "image/gif": data.startswith((b"GIF87a", b"GIF89a")),
            "image/webp": len(data) >= 12 and data.startswith(b"RIFF") and data[8:12] == b"WEBP",
        }.get(media_type, False)
        if not valid:
            raise UploadContentInvalidError("Image signature does not match its media type")
        return
    try:
        return data.decode("utf-8")
    except UnicodeError as error:
        raise UploadContentInvalidError("Embedded text must be UTF-8") from error
