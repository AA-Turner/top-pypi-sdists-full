import asyncio
import os
import random
import sys
import tarfile
import tempfile
import time
from collections.abc import AsyncGenerator, AsyncIterator, Callable, Mapping
from contextlib import aclosing, asynccontextmanager, suppress
from pathlib import Path
from typing import TYPE_CHECKING, cast

import aiohttp
import anyio
from blokhus_common.models import FileWrite

from . import _transport, errors
from ._generated import sandboxes_api as api
from ._wire import Request

if sys.version_info >= (3, 14):
    from compression import zstd
else:
    from backports import zstd

if TYPE_CHECKING:
    from typing import BinaryIO

    from anyio.streams.memory import MemoryObjectSendStream

_CHUNK = 64 * 1024
_ARCHIVE = "application/x-tar+zstd"
_RAW = "application/octet-stream"
_UPLOAD_IDLE_S = 120.0
_REPLAY_HEAD_BYTES = 16 * 1024 * 1024


class _ArchiveWriter:
    """File-like tar sink that streams compressed chunks to the event loop."""

    def __init__(self, sender: "MemoryObjectSendStream[bytes]") -> None:
        self.sender = sender
        self.compressor = zstd.ZstdCompressor(
            options={
                zstd.CompressionParameter.compression_level: 1,
                zstd.CompressionParameter.window_log: 20,
                zstd.CompressionParameter.checksum_flag: 1,
            }
        )
        self.total = 0
        self.pending = bytearray()

    def tell(self) -> int:
        return self.total

    def send(self, data: bytes) -> None:
        for offset in range(0, len(data), _CHUNK):
            anyio.from_thread.run(self.sender.send, data[offset : offset + _CHUNK])

    def write(self, data: bytes) -> int:
        anyio.from_thread.check_cancelled()
        self.total += len(data)
        self.pending += self.compressor.compress(data)
        if len(self.pending) >= _CHUNK:
            self.flush()
        return len(data)

    def flush(self) -> None:
        self.send(bytes(self.pending))
        self.pending.clear()


def _write_upload_archive(
    source: Path, sender: "MemoryObjectSendStream[bytes]"
) -> None:
    writer = _ArchiveWriter(sender)
    # Writing a tar needs tell(), but no seek or intermediate archive file.
    with tarfile.open(
        fileobj=cast("BinaryIO", writer),  # noqa: APS014
        mode="w",
        format=tarfile.GNU_FORMAT,
        dereference=False,
    ) as archive:

        def add(path: Path) -> None:
            member = archive.gettarinfo(path, path.relative_to(source).as_posix())
            if member is None or not (
                member.isreg() or member.isdir() or member.issym() or member.islnk()
            ):
                raise ValueError(f"Unsupported upload entry: {path}")
            if member.isreg():
                with path.open("rb") as data:
                    archive.addfile(member, data)
            else:
                if member.isdir():
                    with os.scandir(path) as entries:
                        for entry in entries:
                            add(Path(entry.path))
                # Postorder lets the server apply read-only modes immediately.
                archive.addfile(member)
            # Keep only the inode map that preserves hardlink topology.
            archive.members.clear()  # type: ignore[attr-defined]

        add(source)
    # A producer failure must never finalize a truncated zstd frame.
    writer.pending += writer.compressor.flush()
    writer.flush()


def _archive_entry(member: tarfile.TarInfo, destination: str) -> tarfile.TarInfo:
    filtered = tarfile.data_filter(member, destination)
    # The server emits directories after their contents, including the root.
    return filtered.replace(mode=member.mode & 0o777) if member.isdir() else filtered


def _extract_symlink(member: tarfile.TarInfo, destination: Path) -> None:
    path = Path(member.name)
    if path.anchor or ".." in path.parts or not path.name:
        raise tarfile.FilterError(f"Unsafe archive symlink path: {member.name!r}")
    parent = destination
    for part in path.parts[:-1]:
        parent /= part
        if parent.is_symlink():
            raise tarfile.FilterError(
                f"Archive symlink has a linked parent: {member.name!r}"
            )
        parent.mkdir(exist_ok=True)
    target = parent / path.name
    if target.is_symlink() or target.is_file():
        target.unlink()
    # Guest absolute links are data, not paths to resolve on the client's host.
    target.symlink_to(member.linkname)


def _extract_archive(source: Path, destination: Path) -> None:
    if destination.is_symlink():
        raise tarfile.FilterError("Archive destination must not be a symlink")
    with tarfile.open(source, mode="r|", errorlevel=2) as archive:
        for member in archive:
            if member.issym():
                _extract_symlink(member, destination)
            else:
                archive.extract(member, destination, filter=_archive_entry)
            # Python 3.12 caches TarInfo objects even in streaming mode.
            archive.members.clear()  # type: ignore[attr-defined]


class _ArchiveError(aiohttp.ClientPayloadError):
    pass


_CUT = (aiohttp.ClientPayloadError, aiohttp.ClientConnectionError)


def _unresumable(message: str) -> errors.SandboxSDKError:
    return errors.DownloadInterruptedError(errors.ApiError(status=409, message=message))


def _interrupted(path: str, error: Exception) -> errors.SandboxSDKError:
    return errors.DownloadInterruptedError(
        errors.ApiError(status=503, message=f"download of {path} was cut: {error}")
    )


async def _decoded_chunks(
    response: aiohttp.ClientResponse, *, read_timeout: float
) -> AsyncIterator[bytes]:
    """Yield raw bytes, or decoded archive bytes."""
    chunks = response.content.iter_chunked(_CHUNK)
    decoder = (
        zstd.ZstdDecompressor(options={zstd.DecompressionParameter.window_log_max: 20})
        if response.content_type == _ARCHIVE
        else None
    )
    while True:
        try:
            with anyio.fail_after(read_timeout):
                received = await anext(chunks, None)
        except TimeoutError as error:
            raise aiohttp.ClientPayloadError(f"no data for {read_timeout} s") from error
        if received is None:
            break
        if decoder is None:
            yield received
            continue
        if decoder.eof:
            raise _ArchiveError("archive has data after its zstd frame")
        while True:
            try:
                data = decoder.decompress(received, max_length=_CHUNK)
            except zstd.ZstdError as error:
                raise _ArchiveError("invalid compressed archive") from error
            if data:
                yield data
            received = b""
            if decoder.needs_input or decoder.eof:
                break
    if decoder is not None and (not decoder.eof or decoder.unused_data):
        raise _ArchiveError("archive zstd frame is truncated or trailed")


class _ReplayHead:
    def __init__(self, source: AsyncIterator[bytes]) -> None:
        self.source = source
        self.head: list[bytes] = []
        self.size = 0
        self.overflowed = False
        # Set when the source itself raised, including the cancellation an early
        # response throws into it. A raising async generator is closed, so a retry
        # would end after the replayed head: a short file. An attempt that only
        # stopped reading, such as on a connection reset, leaves the source usable.
        self.failed = False

    async def chunks(self) -> AsyncIterator[bytes]:
        for chunk in list(self.head):
            yield chunk
        while True:
            try:
                chunk = await anext(self.source)
            except StopAsyncIteration:
                return
            except BaseException:
                self.failed = True
                raise
            if not self.overflowed:
                self.size += len(chunk)
                self.overflowed = self.size > _REPLAY_HEAD_BYTES
                if self.overflowed:
                    self.head.clear()
                else:
                    self.head.append(chunk)
            yield chunk


def _not_replayable(path: str, status: int, cause: Exception) -> errors.SandboxSDKError:
    return errors.UploadNotReplayableError(
        errors.ApiError(
            status=status,
            message=f"upload of {path} failed after more than 16 MiB of a one-shot "
            f"source was sent, so it cannot be resent: {cause}",
        )
    )


def _retry_delay(
    response: aiohttp.ClientResponse, rng: random.Random, backoff: float
) -> float | None:
    retry_after = _transport.retry_after_s(
        response.status, response.headers.get("Retry-After")
    )
    if retry_after is None and not _transport.gateway_failure(response):
        return None
    return _transport.jittered_delay(rng, backoff, retry_after)


def _retry_deadline_from(deadline: float | None) -> float:
    """Starts the retry budget at the first failure, not at the upload start."""
    return _transport.retry_deadline() if deadline is None else deadline


_USER_HEADER = "X-Blokhus-User"


def _require_user_echo(echoed: str | None, user: str) -> None:
    """An API that predates user-scoped files ignores `?user=` and acts as the
    image USER; it doesn't echo the user back."""
    if echoed != user:
        raise errors.api_error(
            409,
            f"this API does not support user-scoped file transfers (user={user!r}); "
            "upgrade the API",
        )


class FilesClient:
    def __init__(self, target: _transport.Target) -> None:
        self._target = target
        self._config = target.config

    async def _request(
        self,
        wire: Request,
        *,
        headers: Mapping[str, str],
        data: AsyncIterator[bytes] | None = None,
    ) -> aiohttp.ClientResponse:
        """Open a streamed transfer; an upload may wait out a node rollout between
        chunks."""
        return await _transport.request(
            self._target.client,
            wire,
            config=self._config,
            timeout=_transport.timeout(
                self._config.request_timeout_s,
                connect=self._config.connect_timeout_s,
                read=self._config.read_timeout_s + self._config.request_timeout_s
                if data is None
                else max(
                    self._config.read_timeout_s, self._config.node_recovery_timeout_s
                ),
            ),
            stream=True,
            auto_decompress=False,
            headers=headers,
            data=data,
        )

    async def _raise_for_response(self, response: aiohttp.ClientResponse) -> None:
        async with asyncio.timeout(self._config.read_timeout_s):
            await response.read()
            await _transport.raise_for_response(response)

    async def read(self, path: str, *, user: str | None = None) -> str:
        chunks = [chunk async for chunk in self.get(path, user=user)]
        return b"".join(chunks).decode("utf-8")

    async def write(self, path: str, content: str, *, user: str | None = None) -> None:
        await self.put(path, content.encode("utf-8"), user=user)

    async def upload(self, source: str, path: str, *, user: str | None = None) -> None:
        """Upload a file or a directory's contents, preserving nested links."""
        local = await anyio.Path(source).resolve(strict=True)
        if await local.is_file():

            async def file_chunks() -> AsyncIterator[bytes]:
                async with await local.open("rb") as data:
                    while chunk := await data.read(_CHUNK):
                        yield chunk

            await self._put(path, file_chunks, head=None, directory=False, user=user)
            return
        sender, receiver = anyio.create_memory_object_stream[bytes](1)

        async def produce() -> None:
            with sender:
                await anyio.to_thread.run_sync(
                    _write_upload_archive, Path(local), sender
                )

        producer = asyncio.create_task(produce())

        async def archive_chunks() -> AsyncIterator[bytes]:
            async for chunk in receiver:
                yield chunk
            await producer

        try:
            await self.put(path, archive_chunks(), directory=True, user=user)
        finally:
            receiver.close()
            with suppress(Exception):  # noqa: APS017
                await producer

    async def put(
        self,
        path: str,
        data: bytes | AsyncIterator[bytes],
        *,
        directory: bool = False,
        user: str | None = None,
    ) -> None:
        match data:
            case bytes():

                async def once() -> AsyncIterator[bytes]:  # noqa: RUF029
                    yield data

                await self._put(path, once, head=None, directory=directory, user=user)
            case AsyncIterator():
                head = _ReplayHead(data)
                await self._put(
                    path, head.chunks, head=head, directory=directory, user=user
                )

    async def _put(
        self,
        path: str,
        source: Callable[[], AsyncIterator[bytes]],
        *,
        head: _ReplayHead | None,
        directory: bool,
        user: str | None,
    ) -> None:
        loop = asyncio.get_running_loop()
        deadline: float | None = None
        reset_delay = _transport.RESET_FIRST_DELAY_S
        # aiohttp reports a failing body as a connection error. The caller's data
        # failed, so retrying would replay only the buffered head and could store a
        # short file as a success; the source's own error is final instead.
        source_error: Exception | None = None
        rng = random.Random()
        while True:

            async def chunks() -> AsyncGenerator[bytes, None]:
                nonlocal source_error
                # Producer progress has a deadline; the API bounds the wait after the
                # body by the guest's progress.
                progress.reschedule(loop.time() + _UPLOAD_IDLE_S)
                try:
                    async for chunk in source():
                        progress.reschedule(loop.time() + _UPLOAD_IDLE_S)
                        yield chunk
                except Exception as error:
                    source_error = error
                    raise
                progress.reschedule(None)

            try:
                async with (
                    asyncio.timeout(None) as progress,
                    aclosing(chunks()) as body,
                    await self._request(
                        self._target.route(
                            api.put_file, api.sidecar_put_file, path=path, user=user
                        ),
                        headers={"Content-Type": _ARCHIVE if directory else _RAW},
                        data=body,
                    ) as response,
                ):
                    delay = _retry_delay(response, rng, reset_delay)
                    if delay is not None and head is not None and head.overflowed:
                        try:
                            await self._raise_for_response(response)
                        except errors.SandboxSDKError as error:
                            raise _not_replayable(
                                path, response.status, error
                            ) from error
                    deadline = _retry_deadline_from(deadline)
                    if delay is None or time.monotonic() + delay > deadline:
                        await self._raise_for_response(response)
                        if user is not None:
                            written = FileWrite.model_validate_json(
                                await response.read()
                            )
                            _require_user_echo(written.user, user)
                        return
                    if head is not None:
                        # An early reply cancels the body, and the cancellation
                        # closes the caller's generator: report this reply.
                        await response.read()
                        if head.failed:
                            await self._raise_for_response(response)
            except _CUT as error:
                if source_error is not None:
                    raise source_error from None
                delay = _transport.jittered_delay(rng, reset_delay)
                if head is not None and head.overflowed and not head.failed:
                    raise _not_replayable(path, 503, error) from error
                deadline = _retry_deadline_from(deadline)
                if (
                    head is not None and head.failed
                ) or time.monotonic() + delay > deadline:
                    raise
            await asyncio.sleep(delay)
            reset_delay = min(reset_delay * 2, _transport.RETRY_AFTER_CAP_S)

    @asynccontextmanager
    async def _download(
        self, path: str, start: int, etag: str | None, user: str | None
    ) -> AsyncIterator[tuple[bool, int, str | None, AsyncIterator[bytes]]]:
        resume = (
            {"range": f"bytes={start}-", "if_range": etag}
            if start and etag is not None
            else {}
        )
        wire = self._target.route(
            api.get_file, api.sidecar_get_file, path=path, user=user, **resume
        )
        deadline = _transport.retry_deadline()
        reset_delay = _transport.RESET_FIRST_DELAY_S
        rng = random.Random()
        while True:
            try:
                response = await self._request(
                    wire, headers={"Accept-Encoding": "identity"}
                )
            except aiohttp.ClientConnectionError:
                delay = _transport.jittered_delay(rng, reset_delay)
                if time.monotonic() + delay > deadline:
                    raise
            else:
                retry = _retry_delay(response, rng, reset_delay)
                if retry is None or time.monotonic() + retry > deadline:
                    break
                response.release()
                delay = retry
            await asyncio.sleep(delay)
            reset_delay = min(reset_delay * 2, _transport.RETRY_AFTER_CAP_S)
        async with response:
            if response.status >= 400:
                await self._raise_for_response(response)
            if user is not None:
                _require_user_echo(response.headers.get(_USER_HEADER), user)
            yield (
                response.content_type == _ARCHIVE,
                start if response.status == 206 else 0,
                response.headers.get("ETag"),
                _decoded_chunks(response, read_timeout=self._config.read_timeout_s),
            )

    async def get(self, path: str, *, user: str | None = None) -> AsyncIterator[bytes]:
        deadline = time.monotonic() + self._config.node_recovery_timeout_s
        backoff = _transport.RESET_FIRST_DELAY_S
        rng = random.Random()
        delivered = 0
        etag: str | None = None
        while True:
            try:
                async with self._download(path, delivered, etag, user) as (
                    archive,
                    start,
                    etag,
                    chunks,
                ):
                    if start != delivered:
                        raise _unresumable(f"{path} changed during download")
                    async for chunk in chunks:
                        delivered += len(chunk)
                        yield chunk
                return
            except _ArchiveError:
                raise
            except _CUT as error:
                if delivered and archive:
                    raise _interrupted(path, error) from error
                if delivered and etag is None:
                    raise _unresumable(
                        f"the read of {path} was cut after {delivered} bytes and "
                        "can't resume safely: the sandbox's guest agent reports no "
                        "file validator, so a resume could splice two versions of "
                        "the file. Retry the call, or use a sandbox started after "
                        "the platform update."
                    ) from error
                delay = _transport.jittered_delay(rng, backoff)
                if time.monotonic() + delay > deadline:
                    raise _interrupted(path, error) from error
            await asyncio.sleep(delay)
            backoff = min(backoff * 2, _transport.RETRY_AFTER_CAP_S)

    async def download(self, path: str, dest: str, *, user: str | None = None) -> None:
        destination = Path(dest)
        destination.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + self._config.node_recovery_timeout_s
        backoff = _transport.RESET_FIRST_DELAY_S
        rng = random.Random()
        written = 0
        etag: str | None = None
        staged: Path | None = None
        try:
            while True:
                try:
                    async with self._download(path, written, etag, user) as (
                        archive,
                        written,
                        etag,
                        chunks,
                    ):
                        if staged is None:
                            # Only raw files need sibling staging to replace atomically.
                            with tempfile.NamedTemporaryFile(
                                dir=None if archive else destination.parent,
                                prefix=f".{destination.name}.",
                                delete=False,
                            ) as staging:
                                staged = Path(staging.name)
                        async with await anyio.open_file(staged, "r+b") as out:
                            await out.truncate(written)
                            await out.seek(written)
                            async for chunk in chunks:
                                await out.write(chunk)
                                written += len(chunk)
                    break
                except _ArchiveError:
                    raise
                except _CUT as error:
                    delay = _transport.jittered_delay(rng, backoff)
                    if time.monotonic() + delay > deadline:
                        raise _interrupted(path, error) from error
                await asyncio.sleep(delay)
                backoff = min(backoff * 2, _transport.RETRY_AFTER_CAP_S)
            if not archive:
                staged.replace(destination)
                return
            destination.mkdir(parents=True, exist_ok=True)
            try:
                await anyio.to_thread.run_sync(_extract_archive, staged, destination)
            except tarfile.TarError as error:
                raise errors.api_error(
                    502, f"Invalid sandbox download archive: {error}"
                ) from error
        finally:
            if staged is not None:
                staged.unlink(missing_ok=True)
