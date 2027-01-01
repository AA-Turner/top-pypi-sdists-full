"""Pure-FASM compiled `gzip` stdlib module (RFC 1952, built on `zlib`)."""

from __future__ import annotations

import zlib
from pathlib import Path

from _pyfasmc_native import bytes_from_list


def compress(data: bytes, compresslevel: int = 9) -> bytes:
    """Emit a valid RFC 1952 gzip stream (stored DEFLATE blocks + CRC-32 + ISIZE)."""
    _lvl: int = compresslevel
    out: list[int] = [0x1F, 0x8B, 0x08, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xFF]
    raw_def: bytes = zlib.compress_raw(data, compresslevel)  # type: ignore[attr-defined]
    i: int = 0
    n_def: int = len(raw_def)
    while i < n_def:
        out.append(raw_def[i])
        i += 1
    crc: int = zlib.crc32(data)
    out.append(crc & 0xFF)
    out.append((crc >> 8) & 0xFF)
    out.append((crc >> 16) & 0xFF)
    out.append((crc >> 24) & 0xFF)
    sz: int = len(data) & 0xFFFFFFFF
    out.append(sz & 0xFF)
    out.append((sz >> 8) & 0xFF)
    out.append((sz >> 16) & 0xFF)
    out.append((sz >> 24) & 0xFF)
    return bytes_from_list(out)


def decompress(data: bytes) -> bytes:
    """Decompress an RFC 1952 gzip stream (delegates to `zlib.decompress(data, 31)`)."""
    return zlib.decompress(data, 31)


class GzipFile:
    """Context-managed binary gzip file reader/writer."""

    _path: str
    _mode: str
    _buf: list[int]
    _closed: bool
    _decoded: bytes | None
    _pos: int

    def __init__(self, filename: str, mode: str = "rb") -> None:
        self._path = filename
        self._mode = mode
        self._buf = []
        self._closed = False
        self._decoded = None
        self._pos = 0

    def __enter__(self) -> GzipFile:
        return self

    def __exit__(self, exc_type: int, exc_val: int, exc_tb: int) -> None:
        _t: int = exc_type
        _v: int = exc_val
        _tb: int = exc_tb
        self.close()

    def read(self, size: int = -1) -> bytes:
        if self._decoded is None:
            raw: bytes = Path(self._path).read_bytes()
            self._decoded = decompress(raw)
            self._pos = 0
        data: bytes = self._decoded
        total: int = len(data)
        if self._pos >= total:
            return b""
        if size < 0 or self._pos + size >= total:
            rem: bytes = data[self._pos:]
            self._pos = total
            return rem
        end: int = self._pos + size
        chunk: bytes = data[self._pos:end]
        self._pos = end
        return chunk

    def write(self, data: bytes) -> int:
        i: int = 0
        n: int = len(data)
        while i < n:
            self._buf.append(data[i])
            i += 1
        return n

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if "w" in self._mode or "a" in self._mode:
            payload: bytes = bytes_from_list(self._buf)
            gz: bytes = compress(payload)
            Path(self._path).write_bytes(gz)


def open_gzip(filename: str, mode: str = "rb") -> GzipFile:
    return GzipFile(filename, mode)


def open(filename: str, mode: str = "rb") -> GzipFile:
    """Open a gzip-compressed binary file for reading (`rb`) or writing (`wb`)."""
    return GzipFile(filename, mode)
