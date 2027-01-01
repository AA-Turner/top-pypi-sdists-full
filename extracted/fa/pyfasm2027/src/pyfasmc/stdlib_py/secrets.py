"""Pure-FASM compiled `secrets` module (token generation and constant-time compare)."""

from __future__ import annotations

import base64
import random

from _pyfasmc_native import bytes_from_list

_HEX: str = "0123456789abcdef"


def token_bytes(nbytes: int = 32) -> bytes:
    """Return `nbytes` random bytes."""
    if nbytes < 0:
        raise ValueError("nbytes must be non-negative")
    out: list[int] = []
    i: int = 0
    while i < nbytes:
        out.append(random.randint(0, 255))
        i += 1
    return bytes_from_list(out)


def token_hex(nbytes: int = 32) -> str:
    """Return a random lowercase hexadecimal string of length `2 * nbytes`."""
    if nbytes < 0:
        raise ValueError("nbytes must be non-negative")
    parts: list[str] = []
    i: int = 0
    while i < nbytes:
        b: int = random.randint(0, 255)
        parts.append(_HEX[(b >> 4) & 0xF])
        parts.append(_HEX[b & 0xF])
        i += 1
    return "".join(parts)


def token_urlsafe(nbytes: int = 32) -> str:
    """Return a URL-safe base64-encoded random text string without `=` padding."""
    raw: bytes = token_bytes(nbytes)
    enc: str = base64.urlsafe_b64encode(raw).decode()
    end: int = len(enc)
    while end > 0 and enc[end - 1] == "=":
        end -= 1
    return enc[0:end]


def randbelow(exclusive_upper_bound: int) -> int:
    """Return a random int in `[0, exclusive_upper_bound)`."""
    if exclusive_upper_bound <= 0:
        raise ValueError("Upper bound must be positive.")
    return random.randint(0, exclusive_upper_bound - 1)


def randbits(k: int) -> int:
    """Return a non-negative int with `k` random bits (capped at 63 for int64)."""
    if k < 0:
        raise ValueError("number of bits must be non-negative")
    if k == 0:
        return 0
    bits: int = k if k <= 62 else 62
    val: int = 0
    rem: int = bits
    while rem > 0:
        chunk: int = 8 if rem >= 8 else rem
        mask: int = (1 << chunk) - 1
        val = (val << chunk) | (random.randint(0, 255) & mask)
        rem -= chunk
    return val


def choice(seq: str) -> str:
    """Return a randomly chosen character from a non-empty string."""
    n: int = len(seq)
    if n <= 0:
        raise IndexError("Cannot choose from an empty sequence")
    return seq[random.randint(0, n - 1)]


def compare_digest(a: str, b: str) -> bool:
    """Constant-time string comparison matching `secrets.compare_digest`."""
    ab: bytes = a.encode("utf-8")
    bb: bytes = b.encode("utf-8")
    na: int = len(ab)
    nb: int = len(bb)
    diff: int = na ^ nb
    m: int = na if na < nb else nb
    i: int = 0
    while i < m:
        diff = diff | (ab[i] ^ bb[i])
        i += 1
    return diff == 0
