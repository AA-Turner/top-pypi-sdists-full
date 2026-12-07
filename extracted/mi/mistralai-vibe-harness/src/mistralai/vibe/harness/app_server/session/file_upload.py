"""Explicit client upload strategy, selected by the host composing the client."""

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Protocol

from .models.content import EmbeddedResourceContentBlock, ResourceLinkContentBlock


class FileUploader(Protocol):
    async def __call__(
        self,
        session_id: str,
        source: str | Path | bytes | AsyncIterator[bytes],
        *,
        name: str | None,
        media_type: str | None,
    ) -> EmbeddedResourceContentBlock | ResourceLinkContentBlock: ...
