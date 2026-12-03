import asyncio
from collections.abc import AsyncGenerator, AsyncIterator
from typing import TYPE_CHECKING

from . import _core

if TYPE_CHECKING:
    import blokhus_core as core


class FilesClient:
    """File transfers; path-based ones run entirely in the engine."""

    def __init__(self, target: "core.Target") -> None:
        self._target = target

    def _as(self, user: str | None) -> "core.Target":
        return self._target if user is None else self._target.as_user(user)

    async def read(self, path: str, *, user: str | None = None) -> str:
        data = await self._as(user).read_file(path, _core.headers())
        return data.decode("utf-8")

    async def write(self, path: str, content: str, *, user: str | None = None) -> None:
        await self.put(path, content.encode("utf-8"), user=user)

    async def upload(self, source: str, path: str, *, user: str | None = None) -> None:
        """Upload a file or a directory's contents, preserving nested links."""
        await self._as(user).upload(source, path, _core.headers())

    async def put(
        self,
        path: str,
        data: bytes | AsyncIterator[bytes],
        *,
        directory: bool = False,
        user: str | None = None,
    ) -> None:
        """Write `data`; with `directory`, a tar + zstd archive. A stream replays
        its first 16 MiB if a resend needs it, then fails with
        `UploadNotReplayableError`."""
        target = self._as(user)
        match data:
            case bytes():
                await target.put_file(path, data, directory, _core.headers())
                return
        upload = await target.put_file_stream(path, directory, _core.headers())
        failed = asyncio.timeout(None)
        try:
            async with failed:
                watcher = asyncio.create_task(_expire_on_failure(upload, failed))
                try:
                    async for chunk in data:
                        await upload.write(chunk)
                    await upload.finish()
                finally:
                    watcher.cancel()
        except BaseException:
            upload.abort()
            if not failed.expired():
                raise
            match data:
                case AsyncGenerator():
                    await data.aclose()
            error = watcher.result()
            assert error is not None, f"the put of {path} expired without a failure"
            raise error from None

    async def get(self, path: str, *, user: str | None = None) -> AsyncIterator[bytes]:
        stream = await self._as(user).get_file(path, _core.headers())
        ended = False
        try:
            while (chunk := await stream.read()) is not None:
                yield chunk
            ended = True
        finally:
            if not ended:
                await _core.shielded(stream.close())

    async def download(self, path: str, dest: str, *, user: str | None = None) -> None:
        await self._as(user).download_to(path, dest, _core.headers())


async def _expire_on_failure(
    upload: "core.FileUpload", failed: asyncio.Timeout
) -> Exception | None:
    try:
        await upload.failure()
    except Exception as error:
        failed.reschedule(asyncio.get_running_loop().time())
        return error
    return None
