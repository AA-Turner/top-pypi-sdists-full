"""Pinned byte encoding for the IR — the cross-language contract.

Tag bytes, integer widths, string normalization, and child-sort rules
are documented in §8 of the design plan. Implementations in any language
must produce byte-for-byte identical streams for equal IR values.
"""

from __future__ import annotations

import struct
import unicodedata

from . import program, types, xxh64

# TyExpr tags
_TAG_PRIM = 0x01
_TAG_LIST = 0x02
_TAG_SET = 0x03
_TAG_TUPLE = 0x04
_TAG_MAP = 0x05
_TAG_RECORD = 0x06
_TAG_OPT = 0x07
_TAG_OPAQUE_TY = 0x08

# Module tags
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


def _u32(n: int) -> bytes:
    return struct.pack("<I", n)


def _utf8(s: str) -> bytes:
    return unicodedata.normalize("NFC", s).encode("utf-8")


def _len_str(s: str) -> bytes:
    b = _utf8(s)
    return _u32(len(b)) + b


def encode_type(ty: types.TyExpr) -> bytes:
    if isinstance(ty, types.Prim):
        return bytes([_TAG_PRIM, ty.kind.value])
    if isinstance(ty, types.List_):
        return bytes([_TAG_LIST]) + encode_type(ty.elt)
    if isinstance(ty, types.Set_):
        return bytes([_TAG_SET]) + encode_type(ty.elt)
    if isinstance(ty, types.Tuple_):
        out = bytes([_TAG_TUPLE]) + _u32(len(ty.elts))
        for e in ty.elts:
            out += encode_type(e)
        return out
    if isinstance(ty, types.Map_):
        return bytes([_TAG_MAP]) + encode_type(ty.key) + encode_type(ty.val)
    if isinstance(ty, types.Record):
        out = bytes([_TAG_RECORD]) + _u32(len(ty.fields))
        for name, sub in ty.fields:
            out += _len_str(name) + encode_type(sub)
        return out
    if isinstance(ty, types.Opt):
        return bytes([_TAG_OPT]) + encode_type(ty.inner)
    if isinstance(ty, types.Opaque):  # pyright: ignore[reportUnnecessaryIsInstance]
        return bytes([_TAG_OPAQUE_TY]) + _len_str(ty.name)
    raise TypeError(f"Unknown TyExpr: {type(ty).__name__}")  # pyright: ignore[reportUnreachable]


def encode_signature(sig: types.Signature) -> bytes:
    out = _u32(len(sig.inputs))
    for name, ty in sig.inputs:
        out += _len_str(name) + encode_type(ty)
    out += _u32(len(sig.outputs))
    for name, ty in sig.outputs:
        out += _len_str(name) + encode_type(ty)
    return out


def _encode_children_sorted(children: tuple[program.Module, ...]) -> bytes:
    encoded = [encode_module(c) for c in children]
    encoded.sort(key=lambda b: (xxh64.intdigest(b), b))
    out = _u32(len(encoded))
    for b in encoded:
        out += b
    return out


def encode_module(m: program.Module) -> bytes:
    if isinstance(m, program.Predict):
        return bytes([_TAG_PREDICT]) + encode_signature(m.signature)
    if isinstance(m, program.ChainOfThought):
        return bytes([_TAG_COT]) + encode_signature(m.signature)
    if isinstance(m, program.MultiChainComparison):
        return bytes([_TAG_MCC]) + encode_signature(m.signature)
    if isinstance(m, program.ProgramOfThought):
        return bytes([_TAG_POT]) + encode_signature(m.signature)
    if isinstance(m, program.RLM):
        return bytes([_TAG_RLM]) + encode_signature(m.signature)
    if isinstance(m, program.Composite):
        return bytes([_TAG_COMPOSITE]) + _encode_children_sorted(m.children)
    if isinstance(m, program.Opaque):
        return bytes([_TAG_OPAQUE_MOD]) + _len_str(m.name)
    if isinstance(m, program.ReAct):
        out = bytes([_TAG_REACT]) + encode_signature(m.signature) + _u32(len(m.tools))
        for tool in m.tools:
            out += _len_str(tool)
        return out
    if isinstance(m, program.BestOfN):
        return bytes([_TAG_BESTOFN]) + encode_module(m.inner) + _len_str(m.reward_fn_hash)
    if isinstance(m, program.Refine):
        return bytes([_TAG_REFINE]) + encode_module(m.inner) + _len_str(m.reward_fn_hash)
    if isinstance(m, program.Retry):
        return bytes([_TAG_RETRY]) + encode_module(m.inner)
    if isinstance(m, program.Parallel):
        return bytes([_TAG_PARALLEL]) + _encode_children_sorted(m.children)
    if isinstance(m, program.Retrieve):
        return bytes([_TAG_RETRIEVE])
    if isinstance(m, program.KNN):  # pyright: ignore[reportUnnecessaryIsInstance]
        return bytes([_TAG_KNN]) + _len_str(m.trainset_hash)
    raise TypeError(f"Unknown Module: {type(m).__name__}")  # pyright: ignore[reportUnreachable]
