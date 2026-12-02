"""Structural, content-addressed program identity for DSPy modules.

Inspired by Unison's approach to type hashing — a small algebraic IR is
canonicalized, byte-encoded against a pinned cross-language schema, then
xxhash64'd and sign-cast to int64. See:
https://www.unison-lang.org/docs/language-reference/hashes/

Re-implemented in our own words; no code or naming carried over from
unison-core. Design lives in
docs/plans/2026-05-12-program-identity-ir.md.

Layers:
- ``types``    — ``TyExpr`` algebra for field types + ``Signature``.
- ``program``  — one frozen dataclass per DSPy module kind; ``Module`` union.
- ``encode``   — deterministic byte encoding per the spec's tag table.
- ``hash``     — ``program_signature_hash(m) = signed_int64(xxhash64(encode_module(m)))``.
- ``reflection`` — live ``dspy.Module`` → IR ``Module``.
"""

from .decode import DecodeError, decode_module, decode_signature, decode_type
from .encode import encode_module, encode_signature, encode_type
from .hash import program_signature_hash
from .program import (
    KNN,
    RLM,
    BestOfN,
    ChainOfThought,
    Composite,
    Module,
    MultiChainComparison,
    Opaque,
    Parallel,
    Predict,
    ProgramOfThought,
    ReAct,
    Refine,
    Retrieve,
    Retry,
)
from .reflection import reflect
from .types import (
    List_,
    Map_,
    Opt,
    Prim,
    PrimKind,
    Record,
    Set_,
    Signature,
    Tuple_,
    TyExpr,
)
from .types import Opaque as OpaqueTy

__all__ = [
    "BestOfN",
    "ChainOfThought",
    "Composite",
    "DecodeError",
    "KNN",
    "List_",
    "Map_",
    "Module",
    "MultiChainComparison",
    "Opaque",
    "OpaqueTy",
    "Opt",
    "Parallel",
    "Predict",
    "Prim",
    "PrimKind",
    "ProgramOfThought",
    "RLM",
    "ReAct",
    "Record",
    "Refine",
    "Retrieve",
    "Retry",
    "Set_",
    "Signature",
    "Tuple_",
    "TyExpr",
    "decode_module",
    "decode_signature",
    "decode_type",
    "encode_module",
    "encode_signature",
    "encode_type",
    "program_signature_hash",
    "reflect",
]
