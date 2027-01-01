import mimetypes
from collections.abc import AsyncIterable
from dataclasses import dataclass
from datetime import datetime, timezone

from mistralai.search.toolkit.storage import (
    ObjectContent,
    ObjectMetadata,
    ObjectNotFoundError,
    ObjectStorage,
)


@dataclass(frozen=True, slots=True)
class _StoredObject:
    body: bytes
    content_type: str | None
    last_modified: datetime


class InMemoryStorage(ObjectStorage):
    """ObjectStorage implementation held in process memory, for tests.

    Factories should return one shared instance; each new instance starts empty.
    """

    def __init__(self) -> None:
        self._objects: dict[str, _StoredObject] = {}

    def _get(self, key: str) -> _StoredObject:
        try:
            return self._objects[key]
        except KeyError:
            raise ObjectNotFoundError(key) from None

    async def get(self, key: str) -> bytes:
        return self._get(key).body

    async def put(
        self,
        key: str,
        content: ObjectContent,
        *,
        overwrite: bool = True,
        content_type: str | None = None,
    ) -> None:
        if not overwrite and key in self._objects:
            raise FileExistsError(key)
        if isinstance(content, bytes):
            body = content
        elif isinstance(content, AsyncIterable):
            body = b"".join([chunk async for chunk in content])
        else:
            body = content.read()
        self._objects[key] = _StoredObject(
            body=body,
            content_type=content_type or mimetypes.guess_type(key)[0],
            last_modified=datetime.now(timezone.utc),
        )

    async def stat(self, key: str) -> ObjectMetadata:
        return self._metadata(key, self._get(key))

    async def list_objects(self, *, prefix: str | None = None) -> list[ObjectMetadata]:
        return [
            self._metadata(key, stored)
            for key, stored in sorted(self._objects.items())
            if prefix is None or key.startswith(prefix)
        ]

    async def delete(self, key: str) -> None:
        self._objects.pop(key, None)

    @staticmethod
    def _metadata(key: str, stored: _StoredObject) -> ObjectMetadata:
        return ObjectMetadata(
            key=key,
            size=len(stored.body),
            content_type=stored.content_type,
            last_modified=stored.last_modified,
        )
