import mimetypes
from datetime import datetime, timezone
from pathlib import Path

import aiofiles
import aiofiles.os

from .object_storage import (
    ObjectContent,
    ObjectMetadata,
    ObjectNotFoundError,
    ObjectStorage,
)


class FilesystemStorage(ObjectStorage):
    """ObjectStorage implementation backed by the local filesystem."""

    def __init__(self, root: Path | str) -> None:
        self.root = Path(root).resolve()

    def _resolve(self, key: str) -> Path:
        resolved = (self.root / key).resolve()
        if not resolved.is_relative_to(self.root):
            raise ValueError(f"Key {key!r} resolves outside the storage root")
        return resolved

    async def get(self, key: str) -> bytes:
        path = self._resolve(key)
        if not path.is_file():
            raise ObjectNotFoundError(key)
        async with aiofiles.open(path, "rb") as f:
            return await f.read()

    async def put(
        self,
        key: str,
        content: ObjectContent,
        *,
        overwrite: bool = True,
        content_type: str | None = None,
    ) -> None:
        path = self._resolve(key)
        if not overwrite and path.exists():
            raise FileExistsError(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        if not isinstance(content, bytes):
            raise NotImplementedError("FilesystemStorage only supports bytes content")
        async with aiofiles.open(path, "wb") as f:
            await f.write(content)

    async def stat(self, key: str) -> ObjectMetadata:
        path = self._resolve(key)
        if not path.is_file():
            raise ObjectNotFoundError(key)
        st = await aiofiles.os.stat(path)
        return ObjectMetadata(
            key=key,
            size=st.st_size,
            content_type=mimetypes.guess_type(path.name)[0],
            last_modified=datetime.fromtimestamp(st.st_mtime, tz=timezone.utc),
        )

    def _listing_root(self, prefix: str | None) -> Path | None:
        """The deepest directory a key matching ``prefix`` could sit under.

        ``None`` means no key can match. Walking from here rather than from the root is what keeps
        a listing from costing a scan of the whole store — without it, listing once per stored item
        is quadratic in the size of the store.

        The trailing slash has to be read off the prefix *string*, because `resolve` normalises it
        away and it is the thing that decides how much of the prefix names a directory: `reports/`
        can only match inside that directory, but `reports` is also a prefix of
        `reportsummary.txt`, so it starts one level up. That is object-store prefix semantics —
        `startswith` on a key, with no notion of a directory — which this emulates rather than
        endorses.

        `resolve` then does the normalising, and one containment check covers everything it can
        turn up: a `.` or `..` that climbs out, an absolute prefix, a symlink leaving the store.
        Any of those fall back to walking the whole store, which is what this did before and is
        never wrong, only slower.
        """
        if not prefix:
            return self.root
        named = (self.root / prefix).resolve()
        start = named if prefix.endswith("/") else named.parent
        if not start.is_relative_to(self.root):
            return self.root
        if not start.is_dir():
            # Nothing can be stored under a directory that is not there. Distinct from the fallback
            # above: this is knowing the answer, not declining to shortcut.
            return None
        return start

    async def list_objects(self, *, prefix: str | None = None) -> list[ObjectMetadata]:
        results: list[ObjectMetadata] = []
        if not self.root.is_dir():
            return results
        start = self._listing_root(prefix)
        if start is None:
            return results
        for path in start.rglob("*"):
            if not path.is_file():
                continue
            key = str(path.relative_to(self.root))
            if prefix is not None and not key.startswith(prefix):
                continue
            st = await aiofiles.os.stat(path)
            results.append(
                ObjectMetadata(
                    key=key,
                    size=st.st_size,
                    content_type=mimetypes.guess_type(path.name)[0],
                    last_modified=datetime.fromtimestamp(st.st_mtime, tz=timezone.utc),
                )
            )
        results.sort(key=lambda m: m.key)
        return results

    async def delete(self, key: str) -> None:
        path = self._resolve(key)
        if path.is_file():
            await aiofiles.os.remove(path)
