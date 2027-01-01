"""Pure-FASM compiled `uuid` module (UUID v4/v1 generation and representation)."""

from __future__ import annotations

import random
import time

from _pyfasmc_native import bytes_from_list

_HEX: str = "0123456789abcdef"


def _byte_to_hex(v: int) -> str:
    b: int = v & 0xFF
    return _HEX[(b >> 4) & 0xF] + _HEX[b & 0xF]


def _hex_val(code: int) -> int:
    if 48 <= code <= 57:
        return code - 48
    if 65 <= code <= 70:
        return code - 55
    if 97 <= code <= 102:
        return code - 87
    return -1


def _strip_hex(raw: str) -> str:
    out: list[str] = []
    for ch in raw:
        c: int = ord(ch)
        if _hex_val(c) >= 0:
            if 65 <= c <= 70:
                out.append(chr(c + 32))
            else:
                out.append(ch)
    s: str = "".join(out)
    if len(s) != 32:
        raise ValueError("badly formed hexadecimal UUID string")
    return s


def _hex_to_bytes(h: str) -> bytes:
    vals: list[int] = []
    i: int = 0
    while i < 32:
        hi: int = _hex_val(ord(h[i]))
        lo: int = _hex_val(ord(h[i + 1]))
        vals.append((hi << 4) | lo)
        i += 2
    return bytes_from_list(vals)


class UUID:
    """RFC 4122 UUID value object."""

    hex: str
    bytes: bytes
    urn: str

    def __init__(self, hex_str: str = "") -> None:
        clean: str = _strip_hex(hex_str)
        self.hex = clean
        self.bytes = _hex_to_bytes(clean)
        self.urn = "urn:uuid:" + str(self)

    def __str__(self) -> str:
        h: str = self.hex
        return h[0:8] + "-" + h[8:12] + "-" + h[12:16] + "-" + h[16:20] + "-" + h[20:32]

    def __repr__(self) -> str:
        return "UUID('" + str(self) + "')"

    def __eq__(self, other: UUID) -> bool:  # type: ignore[override]
        return self.hex == other.hex

    def __hash__(self) -> int:
        h: int = 1469598103934665603
        for ch in self.hex:
            h = ((h ^ ord(ch)) * 1099511628211) & 0x7FFFFFFFFFFFFFFF
        return h


def uuid4() -> UUID:
    """Generate a random version-4 UUID."""
    parts: list[str] = []
    i: int = 0
    while i < 16:
        b: int = random.randint(0, 255)
        if i == 6:
            b = (b & 0x0F) | 0x40
        elif i == 8:
            b = (b & 0x3F) | 0x80
        parts.append(_byte_to_hex(b))
        i += 1
    return UUID("".join(parts))


def uuid1() -> UUID:
    """Generate a timestamp-mixed version-1-formatted UUID."""
    ns: int = time.time_ns()
    parts: list[str] = []
    i: int = 0
    while i < 16:
        mix: int = (ns >> ((i % 8) * 8)) & 0xFF
        b: int = (random.randint(0, 255) ^ mix) & 0xFF
        if i == 6:
            b = (b & 0x0F) | 0x10
        elif i == 8:
            b = (b & 0x3F) | 0x80
        parts.append(_byte_to_hex(b))
        i += 1
    return UUID("".join(parts))
