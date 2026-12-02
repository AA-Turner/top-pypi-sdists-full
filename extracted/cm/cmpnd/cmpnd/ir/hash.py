"""Finalize an IR ``Module`` to a signed int64 hash."""

from __future__ import annotations

from .. import identity
from . import encode, program, xxh64


def program_signature_hash(m: program.Module) -> int:
    return identity._unsigned_to_signed_int64(xxh64.intdigest(encode.encode_module(m)))
