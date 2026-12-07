"""Chunked reads of caller-owned file sources and safe display filenames."""

import asyncio
import os
import stat
import tempfile
import unicodedata
from collections.abc import AsyncGenerator, AsyncIterator, Callable, Generator
from contextlib import aclosing, asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import IO

from .file_metadata import FILE_MIME_SAMPLE_BYTES, UploadRefusedError
from .local_lifetime import finish_local_cleanup

_CHUNK_BYTES = 64 * 1024
_MIB = 1024 * 1024


@dataclass(frozen=True, slots=True)
class FileSourceSnapshot:
    """Sized source bytes that can be replayed sequentially until the owning context exits."""

    size: int
    sample: bytes
    chunks: Callable[[], AsyncIterator[bytes]]


@asynccontextmanager
async def snapshot_file_source(
    source: str | Path | bytes | AsyncIterator[bytes],
    max_bytes: int,
) -> AsyncIterator[FileSourceSnapshot]:
    """Read once before upload; retries send the same bytes even if the source changes.

    Paths use the regular-file reader and iterators remain caller-owned. Path/iterator
    snapshots live in a temporary disk file, with only bounded chunks and the MIME sample
    held in memory. The context closes it after the last read or write finishes. An empty
    source, or one over ``max_bytes``, raises ``UploadRefusedError``.
    """

    if isinstance(source, bytes):
        _validate_size(len(source), max_bytes, allow_empty=False)
        yield FileSourceSnapshot(
            size=len(source),
            sample=source[:FILE_MIME_SAMPLE_BYTES],
            chunks=lambda: iter_file_source(source),
        )
        return
    opening = asyncio.create_task(asyncio.to_thread(tempfile.TemporaryFile, mode="w+b"))
    try:
        spool = await asyncio.shield(opening)
    except asyncio.CancelledError:
        opening.add_done_callback(_close_abandoned_snapshot)
        raise
    try:
        size = 0
        sample = bytearray()
        async with aclosing(iter_file_source(source, max_bytes, allow_empty=False)) as chunks:
            async for chunk in chunks:
                size += len(chunk)
                sample.extend(chunk[: max(0, FILE_MIME_SAMPLE_BYTES - len(sample))])
                await finish_local_cleanup(
                    asyncio.create_task(asyncio.to_thread(spool.write, chunk))
                )
        yield FileSourceSnapshot(
            size=size, sample=bytes(sample), chunks=lambda: _read_snapshot(spool)
        )
    finally:
        await finish_local_cleanup(asyncio.create_task(asyncio.to_thread(spool.close)))


async def _read_snapshot(spool: IO[bytes]) -> AsyncGenerator[bytes, None]:
    await finish_local_cleanup(asyncio.create_task(asyncio.to_thread(spool.seek, 0)))
    while chunk := await finish_local_cleanup(
        asyncio.create_task(asyncio.to_thread(spool.read, _CHUNK_BYTES))
    ):
        yield chunk


def _close_abandoned_snapshot(task: asyncio.Task[IO[bytes]]) -> None:
    if not task.cancelled() and task.exception() is None:
        task.result().close()


async def read_file_source(
    source: str | Path | bytes | AsyncIterator[bytes], max_bytes: int
) -> bytes:
    """Read a bounded snapshot using the same validation as streamed uploads."""
    data = bytearray()
    async with aclosing(iter_file_source(source, max_bytes)) as chunks:
        async for chunk in chunks:
            data.extend(chunk)
    return bytes(data)


async def iter_file_source(
    source: str | Path | bytes | AsyncIterator[bytes],
    max_bytes: int | None = None,
    *,
    allow_empty: bool = True,
) -> AsyncGenerator[bytes, None]:
    """Yield the source's bytes; raise ``UploadRefusedError`` over ``max_bytes``, or when it is
    empty without ``allow_empty``.

    Filesystem operations run off the event loop.
    """
    size = 0
    async with aclosing(_iter_chunks(source, max_bytes)) as chunks:
        async for chunk in chunks:
            await asyncio.sleep(0)
            if not isinstance(chunk, bytes):
                raise ValueError("File sources must yield bytes")
            size += len(chunk)
            if max_bytes is not None and size > max_bytes:
                raise _too_large(max_bytes)
            yield chunk
    _validate_size(size, max_bytes, allow_empty=allow_empty)


def _too_large(max_bytes: int) -> UploadRefusedError:
    limit = f"{max_bytes // _MIB} MiB" if max_bytes % _MIB == 0 else f"{max_bytes} bytes"
    return UploadRefusedError(f"File byte limit exceeded: a file may hold at most {limit}")


def _validate_size(size: int, max_bytes: int | None, *, allow_empty: bool) -> None:
    if max_bytes is not None and size > max_bytes:
        raise _too_large(max_bytes)
    if size == 0 and not allow_empty:
        raise UploadRefusedError("Cannot upload an empty file")


async def _iter_chunks(
    source: str | Path | bytes | AsyncIterator[bytes], max_bytes: int | None
) -> AsyncGenerator[bytes, None]:
    if isinstance(source, str | Path):
        chunks = _iter_regular_file(source, max_bytes)
        abandoned = False
        try:
            while True:
                pending = asyncio.create_task(asyncio.to_thread(next, chunks, None))
                try:
                    chunk = await asyncio.shield(pending)
                except asyncio.CancelledError:
                    # Cancellation stops waiting, not I/O. Close only after the worker returns.
                    abandoned = True
                    pending.add_done_callback(lambda task: _close_abandoned_reader(task, chunks))
                    raise
                if chunk is None:
                    break
                yield chunk
        finally:
            if not abandoned:
                await finish_local_cleanup(asyncio.create_task(asyncio.to_thread(chunks.close)))
    elif isinstance(source, bytes):
        if max_bytes is not None and len(source) > max_bytes:
            raise _too_large(max_bytes)
        for offset in range(0, len(source), _CHUNK_BYTES):
            yield source[offset : offset + _CHUNK_BYTES]
    else:
        async for chunk in source:
            yield chunk


def _close_abandoned_reader(
    task: asyncio.Task[bytes | None], chunks: Generator[bytes, None, None]
) -> None:
    if not task.cancelled():
        task.exception()
    chunks.close()


def _iter_regular_file(source: str | Path, max_bytes: int | None) -> Generator[bytes, None, None]:
    file_descriptor = os.open(source, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
    try:
        stream = os.fdopen(file_descriptor, "rb")
    except BaseException:
        os.close(file_descriptor)
        raise
    with stream:
        metadata = os.fstat(stream.fileno())
        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError("File source must be a regular file")
        if max_bytes is not None and metadata.st_size > max_bytes:
            raise _too_large(max_bytes)
        remaining = None if max_bytes is None else max_bytes + 1
        while chunk := stream.read(
            _CHUNK_BYTES if remaining is None else min(_CHUNK_BYTES, remaining)
        ):
            yield chunk
            if remaining is not None:
                remaining -= len(chunk)
                if remaining == 0:
                    return


_UNSAFE_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp"})
_MAX_FILENAME_CHARS = 180
_MAX_KEPT_EXTENSION_CHARS = 16


def sanitize_filename(name: str) -> str:
    """Reduce a caller-supplied name to a bounded display filename.

    Keeps Unicode, punctuation and a leading dot (``.env``) so distinct files
    stay distinguishable; URI escaping happens when the name is placed into a
    URI. Trims leading spaces and trailing dots and spaces. Shortening keeps
    the extension, which MIME inference reads from the sanitized name.
    """
    basename = name.replace("\\", "/").rsplit("/", 1)[-1]
    cleaned = "".join(
        char for char in basename if unicodedata.category(char) not in _UNSAFE_CATEGORIES
    )
    if len(cleaned) > _MAX_FILENAME_CHARS:
        stem, extension = os.path.splitext(cleaned)
        if len(extension) > _MAX_KEPT_EXTENSION_CHARS:
            stem, extension = cleaned, ""
        cleaned = stem[: _MAX_FILENAME_CHARS - len(extension)].rstrip(". ") + extension
    return cleaned.lstrip(" ").rstrip(". ") or "file"
