"""Strict GGUF parsing and the canonical rewrite."""

import io
import struct
import zipfile
from pathlib import Path

import numpy as np
import pytest

from lazaret_ml.formats.gguf_file import (
    ALIGNMENT,
    GGML_TYPES,
    GgufError,
    canonical_data,
    gaps,
    keep_metadata,
    parse,
    read_tensors,
    verify_canonical,
    write_canonical,
)
from weightfiles import NEG_ZERO, ONE, f32, gguf, q8_block

F32, Q8_0, Q4_0, Q2_K, Q6_K, IQ2_XXS, IQ1_M, MXFP4 = 0, 8, 2, 10, 14, 16, 29, 39


def test_clean_file_rewrites_to_the_same_tensors(tmp_path: Path) -> None:
    source = gguf(
        tmp_path / "m.gguf", [("a", (4,), F32, f32(1, 2, 3, 4)), ("b", (2,), F32, f32(5, 6))]
    )
    hashes, cleanup = write_canonical(parse(source), source, tmp_path / "out.gguf")
    again, problems = verify_canonical(tmp_path / "out.gguf")
    assert problems == []
    assert again == hashes
    assert cleanup.negative_zero == cleanup.hidden_blocks == 0


def test_rewrite_clears_padding_trailing_bytes_and_hidden_blocks(tmp_path: Path) -> None:
    hidden = q8_block(0, b"secret message in a zero block!!")
    blocks = q8_block(ONE, bytes(range(32))) + hidden + q8_block(NEG_ZERO, b"\x01" * 32)
    source = gguf(
        tmp_path / "m.gguf",
        [("a", (2,), F32, f32(1, 2)), ("q", (96,), Q8_0, blocks)],
        alignment=64,
        kind_alignment=64,
        padding=b"\xaa",
        trailing=b"tail data",
    )
    parsed = parse(source)
    assert parsed.alignment == 64
    report = gaps(parsed, source)
    assert report.hidden_padding > 0
    assert report.trailing == report.trailing_nonzero == len(b"tail data")

    hashes, cleanup = write_canonical(parsed, source, tmp_path / "out.gguf")
    assert cleanup.hidden_blocks == 2
    assert cleanup.negative_zero == 1
    out = tmp_path / "out.gguf"
    assert b"secret" not in out.read_bytes()
    assert b"tail data" not in out.read_bytes()
    again, problems = verify_canonical(out)
    assert problems == []
    assert again == hashes
    rebuilt = parse(out)
    assert rebuilt.alignment == ALIGNMENT
    assert all(t.offset % ALIGNMENT == 0 for t in rebuilt.tensors)
    assert gaps(rebuilt, out).trailing == 0


def test_quants_under_a_nonzero_scale_are_kept() -> None:
    block = q8_block(ONE, bytes(range(32)))
    data, cleanup = canonical_data(block, GGML_TYPES[Q8_0])
    assert data == block
    assert cleanup.hidden_blocks == 0


def test_rebuild_removes_inert_zip_trailer_and_writes_expected_tensor_bytes(
    tmp_path: Path,
) -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("fixture.txt", "ordinary test data")
    trailer = buffer.getvalue()
    source = gguf(
        tmp_path / "source.gguf",
        [
            ("f", (1,), F32, struct.pack("<I", 0x7FC00021)),
            ("q", (32,), Q8_0, struct.pack("<H", 0) + b"\x01" * 32),
        ],
        padding=b"\xaa",
        trailing=trailer,
    )
    parsed = parse(source)
    before = gaps(parsed, source)
    assert zipfile.is_zipfile(source)
    assert before.hidden_padding > 0
    assert before.trailing == len(trailer)
    output = tmp_path / "canonical.gguf"
    _, cleanup = write_canonical(parsed, source, output)
    assert cleanup.hidden_blocks == cleanup.nan_payloads == 1
    rebuilt = parse(output)
    assert {tensor.name: raw for tensor, raw in read_tensors(rebuilt, output)} == {
        "f": struct.pack("<I", 0x7FC00000),
        "q": bytes(34),
    }
    after = gaps(rebuilt, output)
    assert after.hidden_padding == after.trailing == 0
    assert not zipfile.is_zipfile(output)


def test_q4_1_keeps_its_min_when_the_scale_is_zero() -> None:
    block = struct.pack("<HH", 0, ONE) + b"\x55" * 16
    data, cleanup = canonical_data(block, GGML_TYPES[3])
    assert data == struct.pack("<HH", 0, ONE) + b"\0" * 16
    assert cleanup.hidden_blocks == 1


def test_q2_k_clears_only_the_nibbles_a_zero_scale_governs() -> None:
    block = bytearray(84)
    block[0:16] = b"\x5a" * 16  # low nibble follows d, high nibble follows dmin
    block[16:80] = b"\x11" * 64
    block[80:82] = struct.pack("<H", 0)  # d = 0
    block[82:84] = struct.pack("<H", ONE)  # dmin = 1
    data, cleanup = canonical_data(bytes(block), GGML_TYPES[Q2_K])
    out = np.frombuffer(data, dtype=np.uint8)
    assert bytes(out[0:16]) == b"\x50" * 16
    assert bytes(out[16:80]) == b"\0" * 64
    assert cleanup.hidden_blocks == 1


def test_unsupported_tensor_type_fails(tmp_path: Path) -> None:
    source = gguf(tmp_path / "m.gguf", [("q", (32,), MXFP4, b"\0" * 17)])
    with pytest.raises(GgufError, match="not supported for rebuild yet"):
        parse(source)


# Block sizes from llama.cpp's gguf-py GGML_QUANT_SIZES.
IQ_SIZES = {
    16: (256, 66),
    17: (256, 74),
    18: (256, 98),
    19: (256, 50),
    20: (32, 18),
    21: (256, 110),
    22: (256, 82),
    23: (256, 136),
    29: (256, 56),
    34: (256, 54),
    35: (256, 66),
}


@pytest.mark.parametrize("kind", sorted(IQ_SIZES))
def test_iq_and_tq_block_sizes(kind: int) -> None:
    assert (GGML_TYPES[kind].block, GGML_TYPES[kind].size) == IQ_SIZES[kind]


@pytest.mark.parametrize("kind", [16, 17, 18, 19, 20, 21, 22, 23, 34, 35])
def test_iq_zero_scale_blocks_are_cleared(kind: int) -> None:
    ggml = GGML_TYPES[kind]
    (at, ((begin, end),)) = ggml.layout.scales[0]  # type: ignore[union-attr]
    kept = bytearray(b"\x37" * ggml.size)
    kept[at : at + 2] = struct.pack("<H", ONE)
    zero = bytearray(b"\x37" * ggml.size)
    zero[at : at + 2] = struct.pack("<H", NEG_ZERO)
    data, cleanup = canonical_data(bytes(kept + zero), ggml)
    assert data[: ggml.size] == kept
    assert data[ggml.size :] == bytes(ggml.size)
    assert (cleanup.negative_zero, cleanup.hidden_blocks) == (1, 1)
    assert end - begin == ggml.size - 2


def iq1_m_block(scale: int, quants: bytes, sub: int) -> bytes:
    """56 bytes: 48 of quants, then four uint16 with a 12-bit sub-scale and one nibble of
    the fp16 scale each (lowest nibble first)."""
    words = [(sub & 0x0FFF) | (((scale >> (4 * k)) & 0xF) << 12) for k in range(4)]
    return quants + struct.pack("<4H", *words)


def test_iq1_m_scale_is_read_from_its_nibbles() -> None:
    ggml = GGML_TYPES[IQ1_M]
    kept = iq1_m_block(ONE, b"\x21" * 48, 0x0ABC)
    data, cleanup = canonical_data(kept, ggml)
    assert data == kept
    assert cleanup.hidden_blocks == 0
    for scale in (0, NEG_ZERO):
        data, cleanup = canonical_data(iq1_m_block(scale, b"hidden!!" * 6, 0x0ABC), ggml)
        assert data == bytes(56)
        assert cleanup.hidden_blocks == 1
        assert cleanup.negative_zero == (scale == NEG_ZERO)


def test_iq_tensor_rewrites_and_verifies(tmp_path: Path) -> None:
    blocks = struct.pack("<H", ONE) + bytes(range(64)) + struct.pack("<H", 0) + b"x" * 64
    source = gguf(tmp_path / "m.gguf", [("q", (512,), IQ2_XXS, blocks)])
    hashes, cleanup = write_canonical(parse(source), source, tmp_path / "out.gguf")
    assert cleanup.hidden_blocks == 1
    again, problems = verify_canonical(tmp_path / "out.gguf")
    assert problems == []
    assert again == hashes


def test_rows_must_fill_whole_blocks(tmp_path: Path) -> None:
    source = gguf(tmp_path / "m.gguf", [("q", (33,), Q4_0, b"\0" * 18)])
    with pytest.raises(GgufError, match="not a multiple"):
        parse(source)


def test_tensor_running_past_the_file_fails(tmp_path: Path) -> None:
    source = gguf(tmp_path / "m.gguf", [("a", (4,), F32, f32(1, 2, 3, 4))])
    source.write_bytes(source.read_bytes()[:-4])
    with pytest.raises(GgufError, match="past the end"):
        parse(source)


def test_overlapping_tensors_fail(tmp_path: Path) -> None:
    source = gguf(
        tmp_path / "m.gguf", [("a", (8,), F32, f32(*range(8))), ("b", (8,), F32, f32(*range(8)))]
    )
    raw = bytearray(source.read_bytes())
    # Point b at offset 0, on top of a.
    marker = struct.pack("<IQ", F32, 32)
    at = bytes(raw).index(marker)
    raw[at + 4 : at + 12] = struct.pack("<Q", 0)
    source.write_bytes(bytes(raw))
    with pytest.raises(GgufError, match="overlaps"):
        parse(source)


def test_duplicate_names_and_bad_alignment_fail(tmp_path: Path) -> None:
    dup = gguf(tmp_path / "d.gguf", [("a", (1,), F32, f32(1)), ("a", (1,), F32, f32(2))])
    with pytest.raises(GgufError, match="duplicate tensor name"):
        parse(dup)
    odd = gguf(tmp_path / "o.gguf", [("a", (1,), F32, f32(1))], kind_alignment=48, alignment=48)
    with pytest.raises(GgufError, match="power of two"):
        parse(odd)


def test_verify_flags_a_file_that_is_not_canonical(tmp_path: Path) -> None:
    source = gguf(tmp_path / "m.gguf", [("a", (2,), F32, f32(1, 2))], trailing=b"x")
    _, problems = verify_canonical(source)
    assert any("trailing" in p for p in problems)


def test_keep_metadata_follows_the_architecture(tmp_path: Path) -> None:
    source = gguf(
        tmp_path / "m.gguf",
        [("a", (2,), F32, f32(1, 2))],
        strings={"llama.x": "kept", "qwen2.x": "other arch", "quantize.imatrix.file": "f"},
    )
    kept, dropped = keep_metadata(parse(source).kv)
    assert [k for k, _ in kept] == ["general.architecture", "llama.x", "quantize.imatrix.file"]
    assert dropped == ["qwen2.x"]


def test_verify_flags_metadata_a_rebuild_leaves_out(tmp_path: Path) -> None:
    source = gguf(tmp_path / "m.gguf", [("a", (2,), F32, f32(1, 2))], strings={"zz.x": "y"})
    _, problems = verify_canonical(source)
    assert "1 metadata key(s) a rebuild leaves out" in problems


# -- sub-block scales, checked against llama.cpp's dequantisation -------------------------
#
# The dequantisers below are line-by-line translations of ggml-quants.c. The cleanup must
# leave every dequantised weight as it was: it may only clear bits no weight depends on.

KVALUES_IQ4NL = (-127, -104, -83, -65, -49, -35, -22, -10, 1, 13, 25, 38, 53, 69, 89, 113)


def half(b: bytes, at: int) -> float:
    return float(np.frombuffer(b[at : at + 2], dtype="<f2")[0])


def scale_min_k4(j: int, q: bytes) -> tuple[int, int]:
    if j < 4:
        return q[j] & 63, q[j + 4] & 63
    return (q[j + 4] & 0xF) | ((q[j - 4] >> 6) << 4), (q[j + 4] >> 4) | ((q[j] >> 6) << 4)


def deq_q2_k(b: bytes) -> list[float]:
    d, dmin, y, q, i = half(b, 80), half(b, 82), [], 16, 0
    for _ in range(2):
        for shift in (0, 2, 4, 6):
            for part in (0, 16):
                sc = b[i]
                i += 1
                y += [
                    d * (sc & 0xF) * ((b[q + part + e] >> shift) & 3) - dmin * (sc >> 4)
                    for e in range(16)
                ]
        q += 32
    return y


def deq_q3_k(b: bytes) -> list[float]:
    d, (a0, a1, tmp) = half(b, 108), struct.unpack("<3I", b[96:108])
    k1, k2 = 0x03030303, 0x0F0F0F0F
    aux = (
        (a0 & k2) | (((tmp >> 0) & k1) << 4),
        (a1 & k2) | (((tmp >> 2) & k1) << 4),
        ((a0 >> 4) & k2) | (((tmp >> 4) & k1) << 4),
        ((a1 >> 4) & k2) | (((tmp >> 6) & k1) << 4),
    )
    scales = struct.unpack("<16b", struct.pack("<4I", *aux))
    y, q, m, i = [], 32, 1, 0
    for _ in range(2):
        for shift in (0, 2, 4, 6):
            for part in (0, 16):
                dl = d * (scales[i] - 32)
                i += 1
                y += [
                    dl * (((b[q + part + e] >> shift) & 3) - (0 if b[part + e] & m else 4))
                    for e in range(16)
                ]
            m <<= 1
        q += 32
    return y


def deq_q45_k(b: bytes, five: bool) -> list[float]:
    d, dmin, y, i = half(b, 0), half(b, 2), [], 0
    q, u1, u2 = (48 if five else 16), 1, 2
    for _ in range(4):
        sc1, m1 = scale_min_k4(i, b[4:16])
        sc2, m2 = scale_min_k4(i + 1, b[4:16])
        for e in range(32):
            high = 16 if five and b[16 + e] & u1 else 0
            y.append(d * sc1 * ((b[q + e] & 0xF) + high) - dmin * m1)
        for e in range(32):
            high = 16 if five and b[16 + e] & u2 else 0
            y.append(d * sc2 * ((b[q + e] >> 4) + high) - dmin * m2)
        q, i, u1, u2 = q + 32, i + 2, u1 << 2, u2 << 2
    return y


def deq_q6_k(b: bytes) -> list[float]:
    d, y = half(b, 208), [0.0] * 256
    sc = struct.unpack("<16b", b[192:208])
    for n in range(2):
        ql, qh, s, base = 64 * n, 128 + 32 * n, 8 * n, 128 * n
        for e in range(32):
            i = e // 16
            q1 = ((b[ql + e] & 0xF) | (((b[qh + e] >> 0) & 3) << 4)) - 32
            q2 = ((b[ql + e + 32] & 0xF) | (((b[qh + e] >> 2) & 3) << 4)) - 32
            q3 = ((b[ql + e] >> 4) | (((b[qh + e] >> 4) & 3) << 4)) - 32
            q4 = ((b[ql + e + 32] >> 4) | (((b[qh + e] >> 6) & 3) << 4)) - 32
            y[base + e] = d * sc[s + i] * q1
            y[base + e + 32] = d * sc[s + i + 2] * q2
            y[base + e + 64] = d * sc[s + i + 4] * q3
            y[base + e + 96] = d * sc[s + i + 6] * q4
    return y


def deq_iq4_xs(b: bytes) -> list[float]:
    d, (scales_h,) = half(b, 0), struct.unpack("<H", b[2:4])
    y = []
    for ib in range(8):
        ls = ((b[4 + ib // 2] >> 4 * (ib % 2)) & 0xF) | (((scales_h >> 2 * ib) & 3) << 4)
        qs = b[8 + 16 * ib : 24 + 16 * ib]
        y += [d * (ls - 32) * KVALUES_IQ4NL[x & 0xF] for x in qs]
        y += [d * (ls - 32) * KVALUES_IQ4NL[x >> 4] for x in qs]
    return y


# type id -> (dequantiser, offsets of its fp16 fields)
DEQUANT = {
    10: (deq_q2_k, (80, 82)),
    11: (deq_q3_k, (108,)),
    12: (lambda b: deq_q45_k(b, False), (0, 2)),
    13: (lambda b: deq_q45_k(b, True), (0, 2)),
    14: (deq_q6_k, (208,)),
    23: (deq_iq4_xs, (0,)),
}
SCALES = [0, ONE, NEG_ZERO, 0x3800, 0xC000]  # 0, 1.0, -0, 0.5, -2.0


def random_blocks(kind: int, count: int, seed: int) -> bytes:
    rng = np.random.default_rng(seed)
    size = GGML_TYPES[kind].size
    raw = bytearray(rng.integers(0, 256, size=size * count, dtype=np.uint8).tobytes())
    _, fields = DEQUANT[kind]
    for block in range(count):
        for at in fields:
            value = SCALES[rng.integers(len(SCALES))]
            raw[block * size + at : block * size + at + 2] = struct.pack("<H", value)
        if kind == 14:  # make zero int8 sub-scales common
            for s in range(16):
                if rng.random() < 0.2:
                    raw[block * size + 192 + s] = 0
    return bytes(raw)


@pytest.mark.parametrize("kind", sorted(DEQUANT))
def test_cleanup_never_changes_a_weight(kind: int) -> None:
    ggml = GGML_TYPES[kind]
    deq, _ = DEQUANT[kind]
    data = random_blocks(kind, 300, seed=kind)
    canon, cleanup = canonical_data(data, ggml)
    # random quants under zero scales and zero sub-scales were both found
    assert cleanup.hidden_blocks > 0
    assert cleanup.stale_subblocks > 0
    for at in range(0, len(data), ggml.size):
        before = deq(data[at : at + ggml.size])
        after = deq(canon[at : at + ggml.size])
        assert before == after, f"block {at // ggml.size} changed"
    again, second = canonical_data(canon, ggml)
    assert again == canon
    assert second.hidden_blocks == second.stale_subblocks == 0


def test_q6_k_zero_sub_scale_quants_are_cleared() -> None:
    block = bytearray(b"\x5a" * 210)
    block[192:208] = bytes([0] + [1] * 15)  # sub-block 0 has scale 0
    block[208:210] = struct.pack("<H", ONE)
    data, cleanup = canonical_data(bytes(block), GGML_TYPES[Q6_K])
    assert (cleanup.hidden_blocks, cleanup.stale_subblocks) == (0, 1)
    assert data[0] & 0x0F == 0  # ql low nibble of element 0
    assert data[128] & 0x03 == 0  # its two high bits
    assert data[16] == 0x5A  # sub-block 1 is untouched


def test_nan_or_infinite_scale_fails(tmp_path: Path) -> None:
    for scale in (0x7E00, 0x7C00, 0xFC00):
        with pytest.raises(GgufError, match="NaN or infinite scale"):
            canonical_data(q8_block(scale, bytes(32)), GGML_TYPES[Q8_0])
    source = gguf(tmp_path / "m.gguf", [("bad", (32,), Q8_0, q8_block(0x7C00, bytes(32)))])
    with pytest.raises(GgufError, match="bad: Q8_0 block has a NaN or infinite scale"):
        write_canonical(parse(source), source, tmp_path / "out.gguf")


def test_nan_payloads_in_float_tensors_are_plain_nans() -> None:
    values = struct.pack("<5H", 0x7E01, 0xFE00, 0x7E00, 0x7C00, ONE)  # 2 odd NaNs, NaN, inf, 1
    data, cleanup = canonical_data(values, GGML_TYPES[1])
    assert struct.unpack("<5H", data) == (0x7E00, 0x7E00, 0x7E00, 0x7C00, ONE)
    assert cleanup.nan_payloads == 2
    f32_nan = struct.pack("<2I", 0x7FC00000 | 0x1234, 0x3F800000)
    data, cleanup = canonical_data(f32_nan, GGML_TYPES[F32])
    assert struct.unpack("<2I", data) == (0x7FC00000, 0x3F800000)
    assert cleanup.nan_payloads == 1
