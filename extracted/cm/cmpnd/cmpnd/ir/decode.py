"""Inverse of :mod:`cmpnd.ir.encode` — bytes → IR.

The decoder mirrors the encoder's tag-byte table from §8 of the design
doc. Together they give the round-trip property the property suite
relies on:

    ∀ m : Module.  encode(decode(encode(m))) == encode(m)
    ∀ m : Module.  program_signature_hash(decode(encode(m))) == program_signature_hash(m)

Composite/Parallel children come back in encoded order (which is
canonical hash-sorted order, *not* the input order). The bytes and the
hash round-trip; the IR value itself may differ from the input by child
ordering. That's correct — the encoder defines the canonical form, and
the decoder is its inverse on canonical inputs.

This module also unblocks any cross-language fixture that needs to
re-parse bytes produced by a non-Python reflector.
"""

from __future__ import annotations

import struct
import unicodedata

from . import program, types

# Tag byte table — kept in sync with encode.py by structure, not import,
# so a typo in either module shows up as a round-trip property failure.
_TAG_PRIM = 0x01
_TAG_LIST = 0x02
_TAG_SET = 0x03
_TAG_TUPLE = 0x04
_TAG_MAP = 0x05
_TAG_RECORD = 0x06
_TAG_OPT = 0x07
_TAG_OPAQUE_TY = 0x08

_TAG_PREDICT = 0xC0
_TAG_COT = 0xC1
_TAG_MCC = 0xC2
_TAG_POT = 0xC3
_TAG_RLM = 0xC4
_TAG_COMPOSITE = 0xC5
_TAG_OPAQUE_MOD = 0xC6
_TAG_REACT = 0xC7
_TAG_BESTOFN = 0xC8
_TAG_REFINE = 0xC9
_TAG_RETRY = 0xCA
_TAG_PARALLEL = 0xCB
_TAG_RETRIEVE = 0xCC
_TAG_KNN = 0xCD


class DecodeError(ValueError):
    """Raised when a byte stream does not parse as a valid IR encoding."""


def _read_u32(buf: bytes, pos: int) -> tuple[int, int]:
    if pos + 4 > len(buf):
        raise DecodeError(f"u32 read past end of buffer at offset {pos}")
    (n,) = struct.unpack_from("<I", buf, pos)
    return n, pos + 4


def _read_str(buf: bytes, pos: int) -> tuple[str, int]:
    n, pos = _read_u32(buf, pos)
    if pos + n > len(buf):
        raise DecodeError(f"string read past end of buffer (len={n}, offset={pos})")
    s = buf[pos : pos + n].decode("utf-8")
    # Re-normalize defensively — the encoder normalizes on the way in, so this
    # is a no-op on well-formed streams. Catches a cross-language emitter that
    # forgets the NFC step.
    return unicodedata.normalize("NFC", s), pos + n


def _decode_type(buf: bytes, pos: int) -> tuple[types.TyExpr, int]:
    if pos >= len(buf):
        raise DecodeError(f"type tag read past end of buffer at offset {pos}")
    tag = buf[pos]
    pos += 1
    if tag == _TAG_PRIM:
        if pos >= len(buf):
            raise DecodeError("Prim kind byte missing")
        kind_byte = buf[pos]
        pos += 1
        try:
            return types.Prim(types.PrimKind(kind_byte)), pos
        except ValueError as e:
            raise DecodeError(f"unknown Prim kind code 0x{kind_byte:02x}") from e
    if tag == _TAG_LIST:
        elt, pos = _decode_type(buf, pos)
        return types.List_(elt), pos
    if tag == _TAG_SET:
        elt, pos = _decode_type(buf, pos)
        return types.Set_(elt), pos
    if tag == _TAG_TUPLE:
        n, pos = _read_u32(buf, pos)
        elts = []
        for _ in range(n):
            e, pos = _decode_type(buf, pos)
            elts.append(e)
        return types.Tuple_(tuple(elts)), pos
    if tag == _TAG_MAP:
        key, pos = _decode_type(buf, pos)
        val, pos = _decode_type(buf, pos)
        return types.Map_(key, val), pos
    if tag == _TAG_RECORD:
        n, pos = _read_u32(buf, pos)
        fields = []
        for _ in range(n):
            name, pos = _read_str(buf, pos)
            ty, pos = _decode_type(buf, pos)
            fields.append((name, ty))
        return types.Record(tuple(fields)), pos
    if tag == _TAG_OPT:
        inner, pos = _decode_type(buf, pos)
        return types.Opt(inner), pos
    if tag == _TAG_OPAQUE_TY:
        name, pos = _read_str(buf, pos)
        return types.Opaque(name), pos
    raise DecodeError(f"unknown TyExpr tag 0x{tag:02x} at offset {pos - 1}")


def _decode_signature(buf: bytes, pos: int) -> tuple[types.Signature, int]:
    nin, pos = _read_u32(buf, pos)
    inputs = []
    for _ in range(nin):
        name, pos = _read_str(buf, pos)
        ty, pos = _decode_type(buf, pos)
        inputs.append((name, ty))
    nout, pos = _read_u32(buf, pos)
    outputs = []
    for _ in range(nout):
        name, pos = _read_str(buf, pos)
        ty, pos = _decode_type(buf, pos)
        outputs.append((name, ty))
    return types.Signature(inputs=tuple(inputs), outputs=tuple(outputs)), pos


def _decode_children(buf: bytes, pos: int) -> tuple[tuple[program.Module, ...], int]:
    n, pos = _read_u32(buf, pos)
    children = []
    for _ in range(n):
        c, pos = _decode_module(buf, pos)
        children.append(c)
    return tuple(children), pos


def _decode_module(buf: bytes, pos: int) -> tuple[program.Module, int]:
    if pos >= len(buf):
        raise DecodeError(f"module tag read past end of buffer at offset {pos}")
    tag = buf[pos]
    pos += 1
    if tag == _TAG_PREDICT:
        sig, pos = _decode_signature(buf, pos)
        return program.Predict(sig), pos
    if tag == _TAG_COT:
        sig, pos = _decode_signature(buf, pos)
        return program.ChainOfThought(sig), pos
    if tag == _TAG_MCC:
        sig, pos = _decode_signature(buf, pos)
        return program.MultiChainComparison(sig), pos
    if tag == _TAG_POT:
        sig, pos = _decode_signature(buf, pos)
        return program.ProgramOfThought(sig), pos
    if tag == _TAG_RLM:
        sig, pos = _decode_signature(buf, pos)
        return program.RLM(sig), pos
    if tag == _TAG_COMPOSITE:
        children, pos = _decode_children(buf, pos)
        return program.Composite(children=children), pos
    if tag == _TAG_OPAQUE_MOD:
        name, pos = _read_str(buf, pos)
        return program.Opaque(name=name), pos
    if tag == _TAG_REACT:
        sig, pos = _decode_signature(buf, pos)
        ntools, pos = _read_u32(buf, pos)
        tools = []
        for _ in range(ntools):
            name, pos = _read_str(buf, pos)
            tools.append(name)
        return program.ReAct(signature=sig, tools=tuple(tools)), pos
    if tag == _TAG_BESTOFN:
        inner, pos = _decode_module(buf, pos)
        rfh, pos = _read_str(buf, pos)
        return program.BestOfN(inner=inner, reward_fn_hash=rfh), pos
    if tag == _TAG_REFINE:
        inner, pos = _decode_module(buf, pos)
        rfh, pos = _read_str(buf, pos)
        return program.Refine(inner=inner, reward_fn_hash=rfh), pos
    if tag == _TAG_RETRY:
        inner, pos = _decode_module(buf, pos)
        return program.Retry(inner=inner), pos
    if tag == _TAG_PARALLEL:
        children, pos = _decode_children(buf, pos)
        return program.Parallel(children=children), pos
    if tag == _TAG_RETRIEVE:
        return program.Retrieve(), pos
    if tag == _TAG_KNN:
        h, pos = _read_str(buf, pos)
        return program.KNN(trainset_hash=h), pos
    raise DecodeError(f"unknown Module tag 0x{tag:02x} at offset {pos - 1}")


def decode_module(buf: bytes) -> program.Module:
    """Decode a byte stream produced by :func:`cmpnd.ir.encode.encode_module`.

    Raises :class:`DecodeError` for unknown tag bytes, truncated streams,
    or trailing bytes after a valid module.
    """
    m, pos = _decode_module(buf, 0)
    if pos != len(buf):
        raise DecodeError(f"trailing {len(buf) - pos} byte(s) after module ends at offset {pos}")
    return m


def decode_type(buf: bytes) -> types.TyExpr:
    """Decode a byte stream produced by :func:`cmpnd.ir.encode.encode_type`."""
    ty, pos = _decode_type(buf, 0)
    if pos != len(buf):
        raise DecodeError(f"trailing {len(buf) - pos} byte(s) after TyExpr ends at offset {pos}")
    return ty


def decode_signature(buf: bytes) -> types.Signature:
    """Decode a byte stream produced by :func:`cmpnd.ir.encode.encode_signature`."""
    sig, pos = _decode_signature(buf, 0)
    if pos != len(buf):
        raise DecodeError(f"trailing {len(buf) - pos} byte(s) after Signature ends at offset {pos}")
    return sig
