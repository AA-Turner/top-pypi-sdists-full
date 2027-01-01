"""Pure-FASM compiled RFC 2104 `hmac` module (HMAC-SHA256)."""

from __future__ import annotations

from hashlib import sha1_bytes, sha256_bytes  # type: ignore[attr-defined]

from _pyfasmc_native import bytes_from_list

_BLOCK_SIZE: int = 64


def hmac_sha1_bytes(key: bytes, msg: bytes) -> bytes:
    k: bytes = key
    if len(k) > _BLOCK_SIZE:
        k = sha1_bytes(k)
    if len(k) < _BLOCK_SIZE:
        k = k + bytes(_BLOCK_SIZE - len(k))
    ipad: list[int] = []
    opad: list[int] = []
    i: int = 0
    while i < _BLOCK_SIZE:
        kb: int = k[i]
        ipad.append(kb ^ 0x36)
        opad.append(kb ^ 0x5C)
        i += 1
    inner: bytes = sha1_bytes(bytes_from_list(ipad) + msg)
    return sha1_bytes(bytes_from_list(opad) + inner)  # type: ignore[no-any-return]


def hmac_sha256_bytes(key: bytes, msg: bytes) -> bytes:
    k: bytes = key
    if len(k) > _BLOCK_SIZE:
        k = sha256_bytes(k)
    if len(k) < _BLOCK_SIZE:
        k = k + bytes(_BLOCK_SIZE - len(k))
    ipad: list[int] = []
    opad: list[int] = []
    i: int = 0
    while i < _BLOCK_SIZE:
        kb: int = k[i]
        ipad.append(kb ^ 0x36)
        opad.append(kb ^ 0x5C)
        i += 1
    inner: bytes = sha256_bytes(bytes_from_list(ipad) + msg)
    return sha256_bytes(bytes_from_list(opad) + inner)  # type: ignore[no-any-return]


def hmac_sha256(key: bytes, msg: bytes) -> str:
    return hmac_sha256_bytes(key, msg).hex()


def compare_digest(a: bytes, b: bytes) -> bool:
    if len(a) != len(b):
        return False
    diff: int = 0
    i: int = 0
    n: int = len(a)
    while i < n:
        diff = diff | (a[i] ^ b[i])
        i += 1
    return diff == 0


class HMAC:
    """RFC 2104 streaming HMAC-SHA256 / SHA-1 object matching `hmac.HMAC`."""

    _key: bytes
    _msg: bytes
    _algo: str
    digest_size: int
    block_size: int

    def __init__(self, key: bytes, msg: bytes = b"", digestmod: str = "sha256") -> None:
        algo: str = digestmod.lower()
        if algo != "sha256" and algo != "sha1":
            raise ValueError("Unsupported digestmod: " + digestmod)
        self._key = key
        self._msg = msg
        self._algo = algo
        self.digest_size = 20 if algo == "sha1" else 32
        self.block_size = 64

    def update(self, msg: bytes) -> None:
        self._msg = self._msg + msg

    def digest(self) -> bytes:
        if self._algo == "sha1":
            return hmac_sha1_bytes(self._key, self._msg)
        return hmac_sha256_bytes(self._key, self._msg)

    def hexdigest(self) -> str:
        return self.digest().hex()

    def copy(self) -> HMAC:
        return HMAC(self._key, self._msg, self._algo)


def new(key: bytes, msg: bytes = b"", digestmod: str = "sha256") -> HMAC:
    """Construct a new HMAC-SHA256 or HMAC-SHA1 object (matching `hmac.new`)."""
    return HMAC(key, msg, digestmod)
