from abc import ABC, abstractmethod
from collections.abc import AsyncIterable, Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, BinaryIO, Self, TypeAlias

ObjectContent: TypeAlias = bytes | BinaryIO | AsyncIterable[bytes]


@dataclass(frozen=True, slots=True)
class ObjectMetadata:
    key: str
    size: int
    content_type: str | None = None
    etag: str | None = None
    last_modified: datetime | None = None
    metadata: Mapping[str, str] = field(default_factory=dict)


class ObjectStorageError(RuntimeError):
    """Base exception for object storage operations."""


class ObjectNotFoundError(ObjectStorageError, FileNotFoundError):
    """Raised when an object does not exist in the backing storage."""


class ObjectStorage(ABC):
    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        return None

    @abstractmethod
    async def get(self, key: str) -> bytes:
        """Load the full payload for the provided key."""

    @abstractmethod
    async def put(
        self,
        key: str,
        content: ObjectContent,
        *,
        overwrite: bool = True,
        content_type: str | None = None,
    ) -> None:
        """Upload a payload for the provided key."""

    @abstractmethod
    async def stat(self, key: str) -> ObjectMetadata:
        """Return metadata for the provided key."""

    @abstractmethod
    async def list_objects(self, *, prefix: str | None = None) -> list[ObjectMetadata]:
        """List objects visible through this storage, optionally filtered by prefix."""

    @abstractmethod
    async def delete(self, key: str) -> None:
        """Delete an object if it exists."""

    async def delete_many(self, keys: list[str]) -> None:
        for key in keys:
            await self.delete(key)

    async def exists(self, key: str) -> bool:
        try:
            await self.stat(key)
        except ObjectNotFoundError:
            return False
        return True


ObjectStorageFactory = Callable[[], ObjectStorage]
