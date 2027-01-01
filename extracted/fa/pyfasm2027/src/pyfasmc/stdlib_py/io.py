"""Pure-FASM compiled `io` stdlib module (`BytesIO`, `StringIO`)."""

from __future__ import annotations

from _pyfasmc_native import bytes_from_list


class BytesIO:
    """In-memory binary stream backed by a list of byte values."""

    _buf: list[int]
    _pos: int

    def __init__(self, initial: bytes = b"") -> None:
        self._buf = []
        i: int = 0
        n: int = len(initial)
        while i < n:
            self._buf.append(initial[i])
            i += 1
        self._pos = 0

    def write(self, data: bytes) -> int:
        n: int = len(data)
        i: int = 0
        while i < n:
            b: int = data[i]
            if self._pos < len(self._buf):
                self._buf[self._pos] = b
            else:
                self._buf.append(b)
            self._pos += 1
            i += 1
        return n

    def read(self, size: int = -1) -> bytes:
        n: int = len(self._buf)
        if self._pos >= n or size == 0:
            return b""
        end: int = n if size < 0 or self._pos + size > n else self._pos + size
        chunk: list[int] = []
        i: int = self._pos
        while i < end:
            chunk.append(self._buf[i])
            i += 1
        self._pos = end
        return bytes_from_list(chunk)

    def getvalue(self) -> bytes:
        return bytes_from_list(self._buf)

    def seek(self, pos: int, whence: int = 0) -> int:
        target: int = pos
        if whence == 1:
            target = self._pos + pos
        elif whence == 2:
            target = len(self._buf) + pos
        elif whence != 0:
            raise ValueError("invalid whence value")
        if target < 0:
            raise ValueError("negative seek value")
        self._pos = target
        return self._pos

    def tell(self) -> int:
        return self._pos

    def close(self) -> None:
        return

    def __enter__(self) -> BytesIO:
        return self

    def __exit__(self) -> None:
        self.close()


class StringIO:
    """In-memory text stream backed by a list of string chunks."""

    _parts: list[str]
    _pos: int

    def __init__(self, initial: str = "") -> None:
        self._parts = []
        if len(initial) > 0:
            self._parts.append(initial)
        self._pos = len(initial)

    def write(self, text: str) -> int:
        if len(text) > 0:
            self._parts.append(text)
            self._pos += len(text)
        return len(text)

    def getvalue(self) -> str:
        return "".join(self._parts)

    def read(self, size: int = -1) -> str:
        full: str = "".join(self._parts)
        n: int = len(full)
        if self._pos >= n or size == 0:
            return ""
        end: int = n if size < 0 or self._pos + size > n else self._pos + size
        res: str = full[self._pos : end]
        self._pos = end
        return res

    def seek(self, pos: int, whence: int = 0) -> int:
        target: int = pos
        if whence == 1:
            target = self._pos + pos
        elif whence == 2:
            target = len("".join(self._parts)) + pos
        elif whence != 0:
            raise ValueError("invalid whence value")
        if target < 0:
            raise ValueError("negative seek value")
        self._pos = target
        return self._pos

    def tell(self) -> int:
        return self._pos

    def close(self) -> None:
        return

    def __enter__(self) -> StringIO:
        return self

    def __exit__(self) -> None:
        self.close()


class BufferedReader(BytesIO):
    """Buffered binary reader subclass of `BytesIO`."""
