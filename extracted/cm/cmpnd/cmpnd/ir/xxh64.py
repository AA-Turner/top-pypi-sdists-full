"""XXH64 over a bytes object, with a pure-Python implementation to fall back on.

The IR's hash is xxh64 of :mod:`cmpnd.ir.encode`'s byte stream, and that stream
"declares itself a byte-exact cross-language contract" — so any correct xxh64
gives the same answer, and having a second implementation costs nothing in
fidelity. Which is what makes the fallback safe by construction rather than by
luck.

Two reasons it exists, and the first is not about wasm:

* ``xxhash`` is a C extension, so a platform without a wheel or a compiler could
  not compute a program's identity at all — the SDK would import and then fail
  at the one value every trace, eval and optimization run is keyed by.
* The wasm guest is that platform, and worse than absent. ``xxhash`` does
  cross-compile for wasm32-wasip2, imports fine, and then **hard-traps** at the
  object API: ``_xxhash.c`` declares ``PYXXH64_intdigest(self)`` with one
  parameter and registers it ``METH_NOARGS`` behind a ``(PyCFunction)`` cast,
  while CPython's ``method_vectorcall_NOARGS`` calls it as ``meth(self, NULL)``
  — two. Native ABIs shrug; wasm type-checks indirect calls. And a wasm trap is
  not a Python exception, so ``except BaseException`` never sees it and the
  instance dies. There is no degrading gracefully from that, which is why the
  guest does not ship the C module at all.

:func:`intdigest` is therefore the single callsite shape for the whole IR, and
it is one-shot: it takes the complete input, because both real callers already
have it, and a one-shot function has no streaming state to get wrong. When the C
module is present it routes to ``xxhash.xxh64_intdigest`` — the module-level
one-shot rather than ``xxhash.xxh64(...).intdigest()``, which is the API that
traps.

``tests/test_xxh64.py`` asserts the two agree.
"""

from __future__ import annotations

import struct

try:  # pragma: no cover - exercised by whichever branch the platform takes
    import xxhash as _xxhash
except ImportError:  # pragma: no cover
    _xxhash = None

_MASK = 0xFFFFFFFFFFFFFFFF

_PRIME64_1 = 0x9E3779B185EBCA87
_PRIME64_2 = 0xC2B2AE3D27D4EB4F
_PRIME64_3 = 0x165667B19E3779F9
_PRIME64_4 = 0x85EBCA77C2B2AE63
_PRIME64_5 = 0x27D4EB2F165667C5

_u64 = struct.Struct("<Q").unpack_from
_u32 = struct.Struct("<I").unpack_from


def intdigest(data: bytes, seed: int = 0) -> int:
    """The unsigned 64-bit xxh64 of ``data``.

    Unsigned, matching ``xxhash.xxh64_intdigest``; the signed cast a Postgres
    ``BIGINT`` needs is :func:`cmpnd.identity._unsigned_to_signed_int64`, applied
    once in :mod:`cmpnd.ir.hash`.
    """
    if _xxhash is not None:
        return _xxhash.xxh64_intdigest(data, seed=seed)
    return _pure_intdigest(data, seed)


def _rotl(value: int, bits: int) -> int:
    return ((value << bits) | (value >> (64 - bits))) & _MASK


def _round(acc: int, lane: int) -> int:
    acc = (acc + lane * _PRIME64_2) & _MASK
    return (_rotl(acc, 31) * _PRIME64_1) & _MASK


def _merge_round(acc: int, lane: int) -> int:
    acc ^= _round(0, lane)
    return (acc * _PRIME64_1 + _PRIME64_4) & _MASK


def _avalanche(h: int) -> int:
    h ^= h >> 33
    h = (h * _PRIME64_2) & _MASK
    h ^= h >> 29
    h = (h * _PRIME64_3) & _MASK
    h ^= h >> 32
    return h


def _pure_intdigest(data: bytes, seed: int) -> int:
    """XXH64 as specified: four interleaved lanes over 32-byte blocks, then a
    tail that steps 8 bytes, then 4, then 1, then the final avalanche."""
    length = len(data)
    pos = 0

    if length >= 32:
        v1 = (seed + _PRIME64_1 + _PRIME64_2) & _MASK
        v2 = (seed + _PRIME64_2) & _MASK
        v3 = seed & _MASK
        v4 = (seed - _PRIME64_1) & _MASK
        limit = length - 32
        while pos <= limit:
            v1 = _round(v1, _u64(data, pos)[0])
            v2 = _round(v2, _u64(data, pos + 8)[0])
            v3 = _round(v3, _u64(data, pos + 16)[0])
            v4 = _round(v4, _u64(data, pos + 24)[0])
            pos += 32
        h = (_rotl(v1, 1) + _rotl(v2, 7) + _rotl(v3, 12) + _rotl(v4, 18)) & _MASK
        h = _merge_round(h, v1)
        h = _merge_round(h, v2)
        h = _merge_round(h, v3)
        h = _merge_round(h, v4)
    else:
        h = (seed + _PRIME64_5) & _MASK

    h = (h + length) & _MASK

    while length - pos >= 8:
        h ^= _round(0, _u64(data, pos)[0])
        h = (_rotl(h, 27) * _PRIME64_1 + _PRIME64_4) & _MASK
        pos += 8
    if length - pos >= 4:
        h ^= (_u32(data, pos)[0] * _PRIME64_1) & _MASK
        h = (_rotl(h, 23) * _PRIME64_2 + _PRIME64_3) & _MASK
        pos += 4
    while pos < length:
        h ^= (data[pos] * _PRIME64_5) & _MASK
        h = (_rotl(h, 11) * _PRIME64_1) & _MASK
        pos += 1

    return _avalanche(h)
