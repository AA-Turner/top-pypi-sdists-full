// SPDX-License-Identifier: Apache-2.0
// Turbo Attention bit unpacking primitives. Framework-agnostic.
//
// GENERATED FILE — do not edit by hand.
// Source of truth: tkv/kernels/codec_layout.py (emit_tq_unpack_header()).
// Regenerate:
//   python -m tkv.kernels.codec_layout --emit tq_unpack \
//       > tkv/kernels/cuda/include/tkv/tq_unpack.cuh
// The drift guard tests/test_codec_layout_single_source.py fails if this
// file and the generator disagree.
#pragma once

#include <cuda_runtime.h>
#include <cstdint>

namespace tkv {

__device__ __forceinline__
int tq_unpack_4bit(const uint8_t* packed, int dim_idx) {
    int byte_idx = dim_idx / 2;
    uint8_t byte_val = packed[byte_idx];
    return (dim_idx & 1) ? ((byte_val >> 4) & 0x0F) : (byte_val & 0x0F);
}

__device__ __forceinline__
int tq_unpack_2bit(const uint8_t* packed, int dim_idx) {
    int byte_idx = dim_idx / 4;
    int shift = (dim_idx % 4) * 2;
    return (packed[byte_idx] >> shift) & 0x03;
}

__device__ __forceinline__
int tq_unpack_8bit(const uint8_t* packed, int dim_idx) {
    return packed[dim_idx];
}

/// Generic bitstream unpack for any bit width (5/6/7 etc).
/// Handles indices that span byte boundaries.
template <int BW>
__device__ __forceinline__
int tq_unpack_generic(const uint8_t* packed, int dim_idx) {
    constexpr int MASK = (1 << BW) - 1;
    int base_bit = dim_idx * BW;
    int byte0 = base_bit / 8;
    int bit0 = base_bit % 8;
    int val = (packed[byte0] >> bit0);
    // If the index spans a byte boundary, grab bits from the next byte
    if (bit0 + BW > 8) {
        val |= (packed[byte0 + 1] << (8 - bit0));
    }
    return val & MASK;
}

/// Unpack one index from packed bytes, dispatched by bit_width template.
/// Specialized fast paths for 2/4/8-bit (byte-aligned), generic bitstream
/// for all others (3/5/6/7-bit).
template <int BIT_WIDTH>
__device__ __forceinline__
int tq_unpack(const uint8_t* packed, int dim_idx) {
    if constexpr (BIT_WIDTH == 8) return tq_unpack_8bit(packed, dim_idx);
    else if constexpr (BIT_WIDTH == 4) return tq_unpack_4bit(packed, dim_idx);
    else if constexpr (BIT_WIDTH == 2) return tq_unpack_2bit(packed, dim_idx);
    else if constexpr (BIT_WIDTH == 3) return tq_unpack_generic<3>(packed, dim_idx);
    else return tq_unpack_generic<BIT_WIDTH>(packed, dim_idx);
}

}  // namespace tkv
