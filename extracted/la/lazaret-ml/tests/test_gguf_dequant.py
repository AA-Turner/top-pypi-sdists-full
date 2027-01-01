"""The weight diff dequantises GGUF blocks with the pinned ``gguf`` package. Check its
decoding of every type the diff reads against line-by-line translations of llama.cpp's
``dequantize_row_*`` in ``ggml-quants.c``, written independently of it."""

from __future__ import annotations

import struct

import numpy as np
import pytest
from gguf import GGMLQuantizationType, dequantize

from lazaret_ml.formats.gguf_file import GGML_TYPES
from lazaret_ml.worker.gguf_diff import DEQUANTISED
from test_gguf_file import DEQUANT, KVALUES_IQ4NL, half

SCALES = [0x3C00, 0x3800, 0xC000, 0x2E66, 0x0000, 0x8000]  # 1, 0.5, -2, 0.1, 0, -0


def deq_q4_0(b: bytes) -> list[float]:
    d, y = half(b, 0), [0.0] * 32
    for j in range(16):
        y[j] = ((b[2 + j] & 0xF) - 8) * d
        y[j + 16] = ((b[2 + j] >> 4) - 8) * d
    return y


def deq_q4_1(b: bytes) -> list[float]:
    d, m, y = half(b, 0), half(b, 2), [0.0] * 32
    for j in range(16):
        y[j] = (b[4 + j] & 0xF) * d + m
        y[j + 16] = (b[4 + j] >> 4) * d + m
    return y


def deq_q5(b: bytes, one: bool) -> list[float]:
    d = half(b, 0)
    m = half(b, 2) if one else 0.0
    at = 4 if one else 2
    (qh,) = struct.unpack("<I", b[at : at + 4])
    qs, y = b[at + 4 : at + 20], [0.0] * 32
    for j in range(16):
        xh0 = ((qh >> j) << 4) & 0x10
        xh1 = (qh >> (j + 12)) & 0x10
        x0 = (qs[j] & 0xF) | xh0
        x1 = (qs[j] >> 4) | xh1
        if one:
            y[j], y[j + 16] = x0 * d + m, x1 * d + m
        else:
            y[j], y[j + 16] = (x0 - 16) * d, (x1 - 16) * d
    return y


def deq_q8_0(b: bytes) -> list[float]:
    d = half(b, 0)
    return [q * d for q in struct.unpack("<32b", b[2:34])]


def deq_iq4_nl(b: bytes) -> list[float]:
    d, y = half(b, 0), [0.0] * 32
    for j in range(16):
        y[j] = d * KVALUES_IQ4NL[b[2 + j] & 0xF]
        y[j + 16] = d * KVALUES_IQ4NL[b[2 + j] >> 4]
    return y


# type name -> (dequantiser, offsets of its fp16 fields)
REFERENCE = {
    "Q4_0": (deq_q4_0, (0,)),
    "Q4_1": (deq_q4_1, (0, 2)),
    "Q5_0": (lambda b: deq_q5(b, False), (0,)),
    "Q5_1": (lambda b: deq_q5(b, True), (0, 2)),
    "Q8_0": (deq_q8_0, (0,)),
    "IQ4_NL": (deq_iq4_nl, (0,)),
    **{GGML_TYPES[kind].name: entry for kind, entry in DEQUANT.items()},
}
KIND = {t.name: kind for kind, t in GGML_TYPES.items()}


def test_every_dequantised_type_has_a_reference() -> None:
    assert set(REFERENCE) == DEQUANTISED


@pytest.mark.parametrize("name", sorted(DEQUANTISED))
def test_gguf_package_matches_llama_cpp_reference(name: str) -> None:
    kind = KIND[name]
    layout = GGML_TYPES[kind]
    reference, fields = REFERENCE[name]
    rng = np.random.default_rng(kind)
    count = 64
    raw = bytearray(rng.integers(0, 256, size=layout.size * count, dtype=np.uint8).tobytes())
    for block in range(count):
        for at in fields:
            value = SCALES[int(rng.integers(len(SCALES)))]
            raw[block * layout.size + at : block * layout.size + at + 2] = struct.pack("<H", value)
    blocks = np.frombuffer(bytes(raw), dtype=np.uint8).reshape(count, layout.size)
    got = dequantize(blocks, GGMLQuantizationType(kind)).reshape(count, layout.block)
    for block in range(count):
        want = np.asarray(reference(bytes(blocks[block])), dtype=np.float64)
        np.testing.assert_allclose(got[block], want, rtol=1e-5, atol=1e-5, err_msg=f"block {block}")
