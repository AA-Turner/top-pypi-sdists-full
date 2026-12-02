"""Multipart bodies sent from the open files instead of built in memory.

requests encodes ``files=`` by reading every file into one in-memory body, so a
1 GiB weights upload holds about 2 GiB. :class:`StreamingMultipartSession`
prepares the same request with a body that streams each file from its open
handle, with a ``Content-Length``: the bytes on the wire are the ones requests
would send. Callers keep passing ``files=`` and ``data=`` to
``Session.request``; a request it cannot stream is prepared as requests does.
"""

from __future__ import annotations

import io
import os
import stat
import uuid
from collections.abc import Iterator, Mapping
from typing import Any, BinaryIO, cast

import requests
from requests.models import PreparedRequest, Request, RequestEncodingMixin
from requests.utils import to_key_val_list

#: Bytes read from a file per chunk handed to the connection.
CHUNK_BYTES = 1024 * 1024


class _Placeholder:
    """Stands in for a file while requests frames the body: same ``name`` (so
    the same filename), and a unique token as its content."""

    def __init__(self, name: Any, token: bytes) -> None:
        self.name = name
        self._content = token

    def read(self, *_args: Any) -> bytes:
        return self._content


class FileSlice:
    """``length`` bytes of an open binary file from ``offset``: a multipart
    file value the streaming session sends from disk. ``read()`` returns the
    whole slice, for a session that encodes the body in memory."""

    def __init__(self, handle: BinaryIO, offset: int, length: int) -> None:
        self.handle = handle
        self.offset = offset
        self.length = length
        self.name = getattr(handle, "name", None)

    def read(self, *_args: Any) -> bytes:
        self.handle.seek(self.offset)
        return self.handle.read(self.length)


class _FilePart:
    """A run of a file's bytes: by default from its position when prepared to
    its end."""

    def __init__(self, handle: BinaryIO, start: int | None = None, size: int | None = None) -> None:
        self.handle = handle
        self.start = handle.tell() if start is None else start
        if size is None:
            # A handle at or past EOF sends nothing, as ``fp.read()`` would.
            size = max(0, os.fstat(handle.fileno()).st_size - self.start)
        self.size = size

    def chunks(self) -> Iterator[bytes]:
        self.handle.seek(self.start)
        left = self.size
        while left:
            chunk = self.handle.read(min(CHUNK_BYTES, left))
            if not chunk:
                raise OSError(
                    f"{getattr(self.handle, 'name', 'a file')} shrank while it was sent"
                )
            left -= len(chunk)
            yield chunk


class MultipartStream:
    """A multipart body as framing bytes and file parts; iterable any number of
    times (a retry re-sends it whole), with its length known up front."""

    def __init__(self, segments: list[bytes | _FilePart], content_type: str) -> None:
        self._segments = segments
        self.content_type = content_type

    def __len__(self) -> int:
        return sum(
            len(segment) if isinstance(segment, bytes) else segment.size
            for segment in self._segments
        )

    def __iter__(self) -> Iterator[bytes]:
        for segment in self._segments:
            if isinstance(segment, bytes):
                if segment:
                    yield segment
            else:
                yield from segment.chunks()


def _plain_file(value: Any) -> BinaryIO | None:
    """``value`` when it is a seekable binary regular file on disk with a size,
    else ``None``. A procfs-style file reports size 0 whatever it holds, so a
    zero-size file is left to requests, which reads it."""
    if not isinstance(value, io.BufferedIOBase) or not value.seekable():
        return None
    try:
        status = os.fstat(value.fileno())
        if not stat.S_ISREG(status.st_mode) or status.st_size == 0:
            return None
    except (OSError, io.UnsupportedOperation):
        return None
    return value  # type: ignore[return-value]  # a BufferedIOBase with a fileno


def _part_and_placeholder(value: Any, token: bytes) -> tuple[_FilePart, Any] | None:
    """The file part for a ``files`` value and what stands in for it while
    requests frames the body: a plain file, or a ``(filename, plain file or
    FileSlice)`` pair. ``None`` for anything else."""
    if isinstance(value, tuple) and len(value) == 2:  # pyright: ignore[reportUnknownArgumentType]
        filename, inner = cast("tuple[Any, Any]", value)
        if isinstance(inner, FileSlice):
            if _plain_file(inner.handle) is None:
                return None
            part = _FilePart(inner.handle, inner.offset, inner.length)
        else:
            handle = _plain_file(inner)
            if handle is None:
                return None
            part = _FilePart(handle)
        return part, (filename, _Placeholder(None, token))
    handle = _plain_file(value)
    if handle is None:
        return None
    return _FilePart(handle), _Placeholder(getattr(handle, "name", None), token)


def multipart_stream(files: Any, data: Any) -> MultipartStream | None:
    """The streamed body for ``files`` and ``data``, or ``None`` when a file is
    not a plain one or a ``(filename, plain file or FileSlice)`` pair (bytes, an
    in-memory buffer, a 3-tuple), or ``data`` is not form fields: requests then
    encodes the request itself."""
    if not files or isinstance(data, (str, bytes)):
        return None
    if data is not None and not isinstance(data, (Mapping, list, tuple)):
        return None
    pairs = cast("list[tuple[Any, Any]]", to_key_val_list(files))
    parts: dict[bytes, _FilePart] = {}
    placeholders: list[tuple[Any, Any]] = []
    for key, value in pairs:
        token = b"\x00tracebloc-part-" + uuid.uuid4().hex.encode() + b"\x00"
        found = _part_and_placeholder(value, token)
        if found is None:
            return None
        parts[token], placeholder = found
        placeholders.append((key, placeholder))
    body, content_type = RequestEncodingMixin._encode_files(  # pyright: ignore[reportPrivateUsage]
        cast(Any, placeholders), cast(Any, data)
    )
    segments: list[bytes | _FilePart] = []
    rest = body
    for token, part in parts.items():
        if rest.count(token) != 1:
            return None
        before, rest = rest.split(token)
        segments += [before, part]
    segments.append(rest)
    return MultipartStream(segments, content_type)


class StreamingMultipartSession(requests.Session):
    """A :class:`requests.Session` that sends a multipart request's files from
    their open handles."""

    def prepare_request(self, request: Request) -> PreparedRequest:
        stream = multipart_stream(request.files, request.data)
        if stream is None:
            return super().prepare_request(request)
        files, data = request.files, request.data
        request.files, request.data = [], []
        try:
            prepared = super().prepare_request(request)
        finally:
            request.files, request.data = files, data
        prepared.body = stream  # type: ignore[assignment]
        prepared.headers["Content-Type"] = stream.content_type
        prepared.headers["Content-Length"] = str(len(stream))
        return prepared
