# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Shared codec bit-layout helpers and decode-header generator."

# NORM_BYTES / packed_dim / padded_dim are owned by tkv.core (paired
# with the vLLM slot layout). Re-exported here so kernel-side code has one
# import for the whole layout contract.
from tkv.core import NORM_BYTES, packed_dim, padded_dim  # noqa: F401  (re-export)

#: Codec bit-width range. Matches TkvCodec's __post_init__ assert and
#: the decode kernels' template instantiation set.
MIN_BW = 2
MAX_BW = 8

#: Widths with a whole number of elements per byte (dedicated fast paths
#: on every kernel side). Everything else in [MIN_BW, MAX_BW] takes a
#: funnel-shift / wide-load bitstream path.
BYTE_ALIGNED_BWS = (2, 4, 8)

#: Bits per byte / per packed u32 word — named so the shift constants
#: below trace back to the spec instead of appearing as bare magic.
BYTE_BITS = 8
U32_BITS = 32
LOG2_U32_BITS = 5

#: Supported per-thread vector widths (elements dequant'd per lane).
SUPPORTED_VEC = (2, 4, 8, 16)


def _check_bw(bw: int) -> None:
    if not (MIN_BW <= bw <= MAX_BW):
        raise ValueError(f"bw must be in [{MIN_BW}, {MAX_BW}], got {bw}")


def index_mask(bw: int) -> int:
    """Extraction mask for one element: the low ``bw`` bits."""
    _check_bw(bw)
    return (1 << bw) - 1


def centroid_table_size(bw: int) -> int:
    """Entries in one side's fp32 centroid table (== index space)."""
    _check_bw(bw)
    return 1 << bw


def elems_per_u32(bw: int) -> int:
    """Elements packed in one u32 word (byte-aligned widths only)."""
    if bw not in BYTE_ALIGNED_BWS:
        raise ValueError(f"elems_per_u32 is byte-aligned-only, got bw={bw}")
    return U32_BITS // bw


def log2_elems_per_u32(bw: int) -> int:
    "Return the word-offset shift for byte-aligned widths."
    return {2: 4, 4: 3, 8: 2}[bw]


def prefill_row_bytes(bw: int, head_dim: int) -> int:
    "Return the packed row size in bytes for the prefill loader."
    _check_bw(bw)
    return -(-(head_dim * bw) // U32_BITS) * (U32_BITS // BYTE_BITS)


def words_per_row(bw: int, head_dim: int) -> int:
    "Return the number of packed u32 words per row."
    pd_bytes = packed_dim(bw, head_dim)
    if pd_bytes % 4 != 0:
        raise ValueError(
            f"packed row (bw={bw}, head_dim={head_dim}) is {pd_bytes} bytes — "
            f"not u32-viewable; the prefill int32-view contract breaks"
        )
    return pd_bytes // 4


# ── Closed-form element position (axiom 2) ───────────────────────────────────


def element_bit_offset(e: int, bw: int) -> int:
    """Bit index within the row where element ``e`` starts."""
    return e * bw


def element_byte_offset(e: int, bw: int) -> int:
    """Byte holding element ``e``'s first bit (scalar reader ``byte0``)."""
    return element_bit_offset(e, bw) >> 3


def element_bit_in_byte(e: int, bw: int) -> int:
    """Bit position of element ``e``'s LSB within its byte (``bit0``)."""
    return element_bit_offset(e, bw) & (BYTE_BITS - 1)


def element_word_offset(e: int, bw: int) -> int:
    """u32 word holding element ``e``'s first bit (prefill odd-width
    ``word_off_base``)."""
    return element_bit_offset(e, bw) >> LOG2_U32_BITS


def element_bit_in_word(e: int, bw: int) -> int:
    """Bit position of element ``e``'s LSB within its u32 word (prefill
    odd-width ``bit_in_word_base``, the funnel-shift amount)."""
    return element_bit_offset(e, bw) & (U32_BITS - 1)


# ── Pure-Python reference (authoritative for the CPU tests) ──────────────────


def extract_index(packed, e: int, bw: int) -> int:
    "Extract an element's codebook index from a packed row."
    _check_bw(bw)
    bit0 = element_bit_offset(e, bw)
    byte0 = bit0 >> 3
    sh = bit0 & (BYTE_BITS - 1)
    val = packed[byte0] >> sh
    if sh + bw > BYTE_BITS:
        val |= packed[byte0 + 1] << (BYTE_BITS - sh)
    return val & index_mask(bw)


def dequant_element(packed, e: int, bw: int, centroids, norm: float) -> float:
    """Full single-element dequant: ``centroids[index_e] * norm``."""
    return centroids[extract_index(packed, e, bw)] * norm


# ── C++ generator: tq_unpack.cuh (decode scalar extraction) ──────────────────

_HEADER_BANNER = """\
// SPDX-License-Identifier: Apache-2.0
// Turbo Attention bit unpacking primitives. Framework-agnostic.
//
// GENERATED FILE — do not edit by hand.
// Source of truth: tkv/kernels/codec_layout.py (emit_tq_unpack_header()).
// Regenerate:
//   python -m tkv.kernels.codec_layout --emit tq_unpack \\
//       > tkv/kernels/cuda/include/tkv/tq_unpack.cuh
// The drift guard tests/test_codec_layout_single_source.py fails if this
// file and the generator disagree.
"""


def emit_tq_unpack_header() -> str:
    "Generate the scalar extraction header for CUDA decoding."
    byte_bits = BYTE_BITS

    lines = [_HEADER_BANNER.rstrip("\n")]
    lines.append("#pragma once")
    lines.append("")
    lines.append("#include <cuda_runtime.h>")
    lines.append("#include <cstdint>")
    lines.append("")
    lines.append("namespace tkv {")
    lines.append("")

    # bw=4: two nibbles per byte (axiom 2, even=low, odd=high).
    lines.append("__device__ __forceinline__")
    lines.append("int tq_unpack_4bit(const uint8_t* packed, int dim_idx) {")
    lines.append("    int byte_idx = dim_idx / 2;")
    lines.append("    uint8_t byte_val = packed[byte_idx];")
    lines.append("    return (dim_idx & 1) ? ((byte_val >> 4) & 0x0F) : (byte_val & 0x0F);")
    lines.append("}")
    lines.append("")

    # bw=2: four fields per byte.
    lines.append("__device__ __forceinline__")
    lines.append("int tq_unpack_2bit(const uint8_t* packed, int dim_idx) {")
    lines.append("    int byte_idx = dim_idx / 4;")
    lines.append("    int shift = (dim_idx % 4) * 2;")
    lines.append("    return (packed[byte_idx] >> shift) & 0x03;")
    lines.append("}")
    lines.append("")

    # bw=8: one byte per element.
    lines.append("__device__ __forceinline__")
    lines.append("int tq_unpack_8bit(const uint8_t* packed, int dim_idx) {")
    lines.append("    return packed[dim_idx];")
    lines.append("}")
    lines.append("")

    # Generic sub-byte funnel (bw in {3,5,6,7}); correct for any bw<=8.
    lines.append("/// Generic bitstream unpack for any bit width (5/6/7 etc).")
    lines.append("/// Handles indices that span byte boundaries.")
    lines.append("template <int BW>")
    lines.append("__device__ __forceinline__")
    lines.append("int tq_unpack_generic(const uint8_t* packed, int dim_idx) {")
    lines.append("    constexpr int MASK = (1 << BW) - 1;")
    lines.append("    int base_bit = dim_idx * BW;")
    lines.append(f"    int byte0 = base_bit / {byte_bits};")
    lines.append(f"    int bit0 = base_bit % {byte_bits};")
    lines.append("    int val = (packed[byte0] >> bit0);")
    lines.append("    // If the index spans a byte boundary, grab bits from the next byte")
    lines.append(f"    if (bit0 + BW > {byte_bits}) {{")
    lines.append(f"        val |= (packed[byte0 + 1] << ({byte_bits} - bit0));")
    lines.append("    }")
    lines.append("    return val & MASK;")
    lines.append("}")
    lines.append("")

    # Dispatch — byte-aligned widths route to their fast path, everything
    # else (incl. bw=3) to the generic funnel.
    lines.append("/// Unpack one index from packed bytes, dispatched by bit_width template.")
    lines.append("/// Specialized fast paths for 2/4/8-bit (byte-aligned), generic bitstream")
    lines.append("/// for all others (3/5/6/7-bit).")
    lines.append("template <int BIT_WIDTH>")
    lines.append("__device__ __forceinline__")
    lines.append("int tq_unpack(const uint8_t* packed, int dim_idx) {")
    lines.append("    if constexpr (BIT_WIDTH == 8) return tq_unpack_8bit(packed, dim_idx);")
    lines.append("    else if constexpr (BIT_WIDTH == 4) return tq_unpack_4bit(packed, dim_idx);")
    lines.append("    else if constexpr (BIT_WIDTH == 2) return tq_unpack_2bit(packed, dim_idx);")
    lines.append(
        "    else if constexpr (BIT_WIDTH == 3) return tq_unpack_generic<3>(packed, dim_idx);"
    )
    lines.append("    else return tq_unpack_generic<BIT_WIDTH>(packed, dim_idx);")
    lines.append("}")
    lines.append("")
    lines.append("}  // namespace tkv")
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="TKV codec-layout code generator")
    parser.add_argument(
        "--emit",
        choices=["tq_unpack"],
        required=True,
        help="which generated artifact to write to stdout",
    )
    args = parser.parse_args()
    if args.emit == "tq_unpack":
        sys.stdout.write(emit_tq_unpack_header())
