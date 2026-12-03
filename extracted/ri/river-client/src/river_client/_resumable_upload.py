"""Resumable uploads to signed Google Cloud Storage URLs.

The server returns a signed URL that starts a resumable upload session; the
file's bytes go straight to storage, never through the River API. Chunks are
sent with ``Content-Range``; after a failure the session is asked how many
bytes it committed and the upload continues from there.
"""

from __future__ import annotations

import hashlib
import http.client
import random
import re
import time
import urllib.parse
from collections.abc import Callable, Mapping
from pathlib import Path

import numpy as np

from river_client.types import RiverError, RiverTimeoutError

# Every chunk but the last must be a multiple of 256 KiB.
CHUNK_BYTES = 8 * 1024 * 1024
MAX_ATTEMPTS = 6
REQUEST_TIMEOUT_SECS = 300.0
_MAX_BACKOFF_SECS = 30.0
_TRANSIENT_STATUSES = frozenset({408, 429, 500, 502, 503, 504})
_RANGE = re.compile(r"bytes=0-(\d+)")


class UploadError(RiverError):
    """A file could not be uploaded to its signed storage URL."""


class SignedUrlRejected(UploadError):
    """Storage refused to start a session: the signed URL expired or is invalid."""


class _TransientStatus(Exception):
    pass


# CRC32C (Castagnoli), reflected, as storage reports it. numpy computes the
# CRC of many fixed-size blocks at once; the blocks are then chained with a
# precomputed table for "advance the CRC register over one block of zeros".
_CRC_POLY = 0x82F63B78
_CRC_BLOCK = 1024


def _crc_byte_table() -> np.ndarray:
    table = np.arange(256, dtype=np.uint32)
    for _ in range(8):
        table = np.where(table & 1, (table >> 1) ^ np.uint32(_CRC_POLY), table >> 1)
    return table.astype(np.uint32)


_CRC_TABLE = _crc_byte_table()
_CRC_TABLE_LIST = _CRC_TABLE.tolist()


def _crc_shift_tables(length: int) -> list[list[int]]:
    # The register update is linear over GF(2): advance each basis state.
    state = np.uint32(1) << np.arange(32, dtype=np.uint32)
    for _ in range(length):
        state = _CRC_TABLE[state & 0xFF] ^ (state >> 8)
    bits = ((np.arange(256)[:, None] >> np.arange(8)) & 1).astype(bool)
    return [
        np.bitwise_xor.reduce(
            np.where(bits, state[8 * byte : 8 * byte + 8], np.uint32(0)), axis=1
        ).tolist()
        for byte in range(4)
    ]


_CRC_SHIFT = _crc_shift_tables(_CRC_BLOCK)


def _crc_blocks(data: bytes) -> list[int]:
    """CRC register of each whole block, each started from zero."""
    count = len(data) // _CRC_BLOCK
    columns = np.frombuffer(data, dtype=np.uint8, count=count * _CRC_BLOCK)
    columns = columns.reshape(count, _CRC_BLOCK).T.copy()
    crc = np.zeros(count, dtype=np.uint32)
    index = np.empty(count, dtype=np.uint32)
    looked = np.empty(count, dtype=np.uint32)
    for column in columns:
        np.bitwise_xor(crc, column, out=index)
        index &= 0xFF
        np.take(_CRC_TABLE, index, out=looked)
        crc >>= 8
        crc ^= looked
    return crc.tolist()


def crc32c(chunks) -> int:
    """CRC32C of the concatenated byte chunks."""
    t0, t1, t2, t3 = _CRC_SHIFT
    state = 0xFFFFFFFF
    pending = b""
    for chunk in chunks:
        data = pending + chunk
        whole = len(data) // _CRC_BLOCK * _CRC_BLOCK
        for block in _crc_blocks(data[:whole]):
            state = (
                t0[state & 0xFF]
                ^ t1[(state >> 8) & 0xFF]
                ^ t2[(state >> 16) & 0xFF]
                ^ t3[state >> 24]
                ^ block
            )
        pending = data[whole:]
    for byte in pending:
        state = _CRC_TABLE_LIST[(state ^ byte) & 0xFF] ^ (state >> 8)
    return state ^ 0xFFFFFFFF


def file_manifest(path: Path, *, deadline: float | None = None) -> tuple[int, int, str]:
    """Size, CRC32C and lowercase hex SHA-256 of a file, read once.

    ``deadline`` is a ``time.monotonic()`` value checked between chunks.
    """
    sha256 = hashlib.sha256()
    size = 0

    def chunks():
        nonlocal size
        with path.open("rb") as file:
            while chunk := file.read(CHUNK_BYTES):
                if deadline is not None and time.monotonic() >= deadline:
                    raise RiverTimeoutError(
                        f"Adapter import timed out hashing {path.name}"
                    )
                sha256.update(chunk)
                size += len(chunk)
                yield chunk

    crc = crc32c(chunks())
    return size, crc, sha256.hexdigest()


def _request(
    method: str,
    url: str,
    headers: Mapping[str, str],
    body: bytes,
    timeout: float,
) -> tuple[int, dict[str, str], bytes]:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme == "https":
        connection = http.client.HTTPSConnection(parts.netloc, timeout=timeout)
    elif parts.scheme == "http":
        connection = http.client.HTTPConnection(parts.netloc, timeout=timeout)
    else:
        raise UploadError(f"Unsupported upload URL scheme: {parts.scheme!r}")
    target = parts.path or "/"
    if parts.query:
        target += f"?{parts.query}"
    try:
        connection.request(
            method,
            target,
            body=body,
            headers={**headers, "Content-Length": str(len(body))},
        )
        response = connection.getresponse()
        data = response.read()
        return (
            response.status,
            {key.lower(): value for key, value in response.getheaders()},
            data,
        )
    finally:
        connection.close()


class _Attempts:
    """Bounded retries with exponential backoff, within an overall deadline."""

    def __init__(
        self, what: str, max_attempts: int, deadline: float, sleep: Callable
    ) -> None:
        self.what = what
        self.max_attempts = max_attempts
        self.deadline = deadline
        self.sleep = sleep
        self.failures = 0

    def timeout(self) -> float:
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise RiverTimeoutError(f"Adapter import timed out uploading {self.what}")
        return min(REQUEST_TIMEOUT_SECS, remaining)

    def failed(self, error: BaseException) -> None:
        self.failures += 1
        if self.failures >= self.max_attempts:
            raise UploadError(
                f"Uploading {self.what} failed after {self.failures} attempts: {error}"
            ) from error
        delay = min(_MAX_BACKOFF_SECS, 2.0 ** (self.failures - 1))
        self.sleep(min(delay * random.uniform(0.5, 1.0), self.timeout()))


def _check_status(what: str, status: int, body: bytes) -> None:
    if status in _TRANSIENT_STATUSES:
        raise _TransientStatus(f"HTTP {status}")
    detail = body[:300].decode("utf-8", "replace").strip()
    if status in (404, 410):
        raise UploadError(
            f"The upload session for {what} expired (HTTP {status}); start the import again"
        )
    raise UploadError(f"Uploading {what} failed with HTTP {status}: {detail}")


def upload_file(
    path: Path,
    url: str,
    headers: Mapping[str, str],
    *,
    timeout: float,
    chunk_bytes: int = CHUNK_BYTES,
    max_attempts: int = MAX_ATTEMPTS,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """Upload ``path`` through a signed resumable-upload start URL.

    ``max_attempts`` bounds consecutive failures without progress; any
    committed progress resets the count. ``timeout`` bounds the whole upload.
    """
    if chunk_bytes <= 0 or chunk_bytes % (256 * 1024):
        raise ValueError("chunk_bytes must be a positive multiple of 256 KiB")
    what = path.name
    # Bytes are sent as they are: an object stored with a Content-Encoding
    # would not match the declared size and digests, and commit refuses it.
    headers = {
        key: value
        for key, value in headers.items()
        if key.lower() != "content-encoding"
    }
    attempts = _Attempts(what, max_attempts, time.monotonic() + timeout, sleep)
    retryable = (OSError, http.client.HTTPException, _TransientStatus)

    while True:
        try:
            status, response, body = _request(
                "POST", url, headers, b"", attempts.timeout()
            )
            if status in (400, 401, 403):
                raise SignedUrlRejected(
                    f"Storage refused the signed upload URL for {what} (HTTP {status})"
                )
            if status not in (200, 201):
                _check_status(what, status, body)
            session = response.get("location")
            if not session:
                raise UploadError(f"Storage started no upload session for {what}")
            break
        except retryable as error:
            attempts.failed(error)
    attempts.failures = 0

    size = path.stat().st_size
    offset = 0
    known = True  # Whether offset is what storage last reported as committed.
    with path.open("rb") as file:
        while True:
            try:
                if known:
                    file.seek(offset)
                    data = file.read(chunk_bytes)
                    content_range = (
                        f"bytes {offset}-{offset + len(data) - 1}/{size}"
                        if data
                        else f"bytes */{size}"
                    )
                else:
                    data = b""
                    content_range = f"bytes */{size}"
                status, response, body = _request(
                    "PUT",
                    session,
                    {"Content-Range": content_range},
                    data,
                    attempts.timeout(),
                )
                if status in (200, 201):
                    return
                if status != 308:
                    _check_status(what, status, body)
                match = _RANGE.fullmatch(response.get("range", ""))
                committed = int(match[1]) + 1 if match else 0
                if committed > size:
                    raise UploadError(f"Storage reports more bytes than {what} holds")
                progressed = committed > offset
                offset, known = committed, True
                if progressed:
                    attempts.failures = 0
                elif data:
                    raise _TransientStatus("storage committed none of the chunk")
            except retryable as error:
                known = False
                attempts.failed(error)
