"""Pure-FASM compiled RFC 4648 `base64` module."""

from __future__ import annotations

from _pyfasmc_native import bytes_from_list

_ALPHABET: str = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


def _b64_val(code: int) -> int:
    if 65 <= code <= 90:
        return code - 65
    if 97 <= code <= 122:
        return code - 71
    if 48 <= code <= 57:
        return code + 4
    if code == 43:
        return 62
    if code == 47:
        return 63
    return -1


def _ascii_code(ch: str) -> int:
    idx: int = _ALPHABET.find(ch)
    if idx >= 0:
        if idx < 26:
            return 65 + idx
        if idx < 52:
            return 71 + idx
        if idx < 62:
            return idx - 4
        if idx == 62:
            return 43
        return 47
    return 61


def b64encode(data: bytes) -> bytes:
    n: int = len(data)
    out: list[int] = []
    i: int = 0
    while i < n:
        b0: int = data[i]
        rem: int = n - i
        b1: int = data[i + 1] if rem > 1 else 0
        b2: int = data[i + 2] if rem > 2 else 0
        triple: int = (b0 << 16) | (b1 << 8) | b2
        out.append(_ascii_code(_ALPHABET[(triple >> 18) & 63]))
        out.append(_ascii_code(_ALPHABET[(triple >> 12) & 63]))
        if rem > 1:
            out.append(_ascii_code(_ALPHABET[(triple >> 6) & 63]))
        else:
            out.append(61)
        if rem > 2:
            out.append(_ascii_code(_ALPHABET[triple & 63]))
        else:
            out.append(61)
        i += 3
    return bytes_from_list(out)


def b64decode(data: bytes) -> bytes:
    n: int = len(data)
    if n == 0:
        return b""
    clean: list[int] = []
    i: int = 0
    while i < n:
        c: int = data[i]
        if c != 9 and c != 10 and c != 13 and c != 32:
            clean.append(c)
        i += 1
    m: int = len(clean)
    if m % 4 != 0:
        raise ValueError("Invalid base64 length")
    out: list[int] = []
    j: int = 0
    while j < m:
        c0: int = clean[j]
        c1: int = clean[j + 1]
        c2: int = clean[j + 2]
        c3: int = clean[j + 3]
        v0: int = _b64_val(c0)
        v1: int = _b64_val(c1)
        if v0 < 0 or v1 < 0:
            raise ValueError("Invalid base64 character")
        if c2 == 61:
            if c3 != 61:
                raise ValueError("Invalid base64 padding")
            out.append(((v0 << 2) | (v1 >> 4)) & 255)
        elif c3 == 61:
            v2: int = _b64_val(c2)
            if v2 < 0:
                raise ValueError("Invalid base64 character")
            triple: int = (v0 << 18) | (v1 << 12) | (v2 << 6)
            out.append((triple >> 16) & 255)
            out.append((triple >> 8) & 255)
        else:
            v2 = _b64_val(c2)
            v3: int = _b64_val(c3)
            if v2 < 0 or v3 < 0:
                raise ValueError("Invalid base64 character")
            triple = (v0 << 18) | (v1 << 12) | (v2 << 6) | v3
            out.append((triple >> 16) & 255)
            out.append((triple >> 8) & 255)
            out.append(triple & 255)
        j += 4
    return bytes_from_list(out)


def urlsafe_b64encode(data: bytes) -> bytes:
    """RFC 4648 URL-safe base64 encoding (`+` -> `-`, `/` -> `_`)."""
    raw: bytes = b64encode(data)
    out: list[int] = []
    i: int = 0
    n: int = len(raw)
    while i < n:
        c: int = raw[i]
        if c == 43:
            out.append(45)
        elif c == 47:
            out.append(95)
        else:
            out.append(c)
        i += 1
    return bytes_from_list(out)


def urlsafe_b64decode(data: bytes) -> bytes:
    """RFC 4648 URL-safe base64 decoding (`-` -> `+`, `_` -> `/`)."""
    norm: list[int] = []
    i: int = 0
    n: int = len(data)
    while i < n:
        c: int = data[i]
        if c == 45:
            norm.append(43)
        elif c == 95:
            norm.append(47)
        else:
            norm.append(c)
        i += 1
    return b64decode(bytes_from_list(norm))
