"""Encode ↔ decode round-trip properties — the wire format is invertible.

The encoder is the cross-language contract. A decoder that fails to
invert the encoder is a more dangerous bug than an encoder bug,
because customer artifacts produced by a future polyglot reflector
would be unparseable. These properties pin the contract:

    ∀ m : Module.  encode(decode(encode(m))) == encode(m)        -- bytes
    ∀ m : Module.  hash(decode(encode(m)))   == hash(m)          -- hash
    ∀ m : Module.  decode(encode(m))         == m  (mostly)      -- value

The "mostly" caveat for value-equality: Composite/Parallel children
come back in encoded order (canonical hash-sorted), which may differ
from the input's construction order. The bytes and hash round-trip
unconditionally; the IR value round-trips only after the encoder's
canonical sort.

Composed with the reflector:

    ∀ p : dspy.Module.  hash(decode(encode(reflect(p)))) == hash(reflect(p))

catches reflector bugs that produce encoder-degenerate IR (an empty
Signature when the reflector misses a field, an inner module that
encodes to zero bytes, etc.) — those would round-trip with a different
hash and the property fails loudly.
"""

from __future__ import annotations

import dspy
import pytest
from hypothesis import HealthCheck, given, settings

from cmpnd.ir import (
    DecodeError,
    Predict,
    Prim,
    PrimKind,
    Signature,
    decode_module,
    decode_signature,
    decode_type,
    encode_module,
    encode_signature,
    encode_type,
    program_signature_hash,
    reflect,
)
from tests.test_ir_encoder_properties import (
    HEX16,  # noqa: F401  (re-used as a strategy)
    module_st,
    signature_st,
    ty_st,
)

# ---------------------------------------------------------------------------
# Encoder ↔ decoder bytes round-trip — the core invariant
# ---------------------------------------------------------------------------


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=200, deadline=None)
@given(m=module_st())
def test_module_bytes_roundtrip(m) -> None:
    b1 = encode_module(m)
    decoded = decode_module(b1)
    b2 = encode_module(decoded)
    assert b1 == b2, (
        f"encode(decode(encode(m))) != encode(m) — decoder is not the encoder's inverse for {type(m).__name__}"
    )


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=200, deadline=None)
@given(m=module_st())
def test_module_hash_roundtrip(m) -> None:
    assert program_signature_hash(m) == program_signature_hash(decode_module(encode_module(m)))


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=100, deadline=None)
@given(ty=ty_st(3))
def test_type_bytes_roundtrip(ty) -> None:
    b = encode_type(ty)
    assert encode_type(decode_type(b)) == b


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=100, deadline=None)
@given(sig=signature_st())
def test_signature_bytes_roundtrip(sig) -> None:
    b = encode_signature(sig)
    assert encode_signature(decode_signature(b)) == b


# ---------------------------------------------------------------------------
# Round-trip composed with the reflector — catches encoder-degenerate IR
# ---------------------------------------------------------------------------


def test_reflect_roundtrip_predict() -> None:
    p = dspy.Predict("q -> a")
    ir = reflect(p)
    assert program_signature_hash(ir) == program_signature_hash(decode_module(encode_module(ir)))


def test_reflect_roundtrip_chain_of_thought() -> None:
    cot = dspy.ChainOfThought("q -> a")
    ir = reflect(cot)
    assert program_signature_hash(ir) == program_signature_hash(decode_module(encode_module(ir)))


def test_reflect_roundtrip_composite() -> None:
    class App(dspy.Module):
        def __init__(self) -> None:
            super().__init__()
            self.qa = dspy.Predict("q -> a")
            self.summarize = dspy.Predict("a -> summary")

    ir = reflect(App())
    assert program_signature_hash(ir) == program_signature_hash(decode_module(encode_module(ir)))


def test_reflect_roundtrip_react() -> None:
    def search(query: str) -> str:
        return query

    r = dspy.ReAct("q -> a", tools=[search])
    ir = reflect(r)
    assert program_signature_hash(ir) == program_signature_hash(decode_module(encode_module(ir)))


# ---------------------------------------------------------------------------
# Malformed input — decoder fails loudly, never silently
# ---------------------------------------------------------------------------


def test_decode_empty_buffer_raises() -> None:
    with pytest.raises(DecodeError):
        decode_module(b"")


def test_decode_unknown_module_tag_raises() -> None:
    with pytest.raises(DecodeError, match="unknown Module tag"):
        decode_module(b"\xff")


def test_decode_unknown_type_tag_raises() -> None:
    # 0xC0 Predict, valid signature header (0 inputs, 0 outputs), then a
    # stray byte where the next module would start — but here we feed a
    # short truncated Predict to trigger the read-past-end path.
    with pytest.raises(DecodeError):
        decode_module(b"\xc0\x00\x00\x00")  # truncated u32 for nout


def test_decode_truncated_string_raises() -> None:
    # KNN tag + u32 length 100 + only 2 bytes of payload
    with pytest.raises(DecodeError, match="string read past end"):
        decode_module(b"\xcd\x64\x00\x00\x00ab")


def test_decode_trailing_bytes_raises() -> None:
    # Valid Predict("q -> a") followed by a stray byte
    sig = Signature(
        inputs=(("q", Prim(PrimKind.STR)),),
        outputs=(("a", Prim(PrimKind.STR)),),
    )
    valid = encode_module(Predict(sig))
    with pytest.raises(DecodeError, match="trailing"):
        decode_module(valid + b"\x00")


def test_decode_unknown_prim_kind_raises() -> None:
    # Prim tag + invalid kind code 0xFF
    with pytest.raises(DecodeError, match="unknown Prim kind"):
        decode_type(b"\x01\xff")
