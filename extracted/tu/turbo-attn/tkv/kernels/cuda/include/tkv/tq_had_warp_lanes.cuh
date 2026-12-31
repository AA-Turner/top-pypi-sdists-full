// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The lane stages of the 128-point warp Hadamard (tq_had_warp.cuh), on their own.
// Framework-agnostic, header-only.
//
// tq_had128_warp (tq_had_warp.cuh) and tq_had128_warp_scaled
// (tq_had_warp_scaled.cuh) both run their local stage over index bits 0-1 and
// then delegate the lane stages over bits 2-6 to tq_had128_warp_lanes here.
//
// ARITHMETIC: tq_had_warp.cuh's lane-stage contract (partner = 1, 2, 4, 8, 16;
// `x + other` on the low lane, `other - x` spelled `(-x) + other` on the high
// one; every step one correctly rounded __fadd_rn).
#pragma once

#include <cuda_runtime.h>

namespace tkv {

/// The lane stages of tq_had128_warp, in place: index bits 2-6 across the warp.
/// All 32 lanes must call it together (full-mask shuffles); `lane` owns
/// elements 4*lane .. 4*lane+3, and `x` holds them after the local stage.
__device__ __forceinline__ void tq_had128_warp_lanes(float (&x)[4], int lane) {
#pragma unroll
    for (int partner = 1; partner < 32; partner <<= 1) {
        const unsigned long long p01 = __shfl_xor_sync(
            0xFFFFFFFFu,
            (unsigned long long) __float_as_uint(x[0]) |
                ((unsigned long long) __float_as_uint(x[1]) << 32),
            partner);
        const unsigned long long p23 = __shfl_xor_sync(
            0xFFFFFFFFu,
            (unsigned long long) __float_as_uint(x[2]) |
                ((unsigned long long) __float_as_uint(x[3]) << 32),
            partner);
        // 0 on the low lane, the sign bit on the high one: (-x) + other == other - x.
        // An arithmetic mask, not a select: the spelling tq_had_warp.cuh's SPELLING note measured.
        const unsigned int flip =
            (unsigned int) (-static_cast<int>(lane & partner) >> 31) & 0x80000000u;
        x[0] = __fadd_rn(__uint_as_float(__float_as_uint(x[0]) ^ flip),
                         __uint_as_float((unsigned int) p01));
        x[1] = __fadd_rn(__uint_as_float(__float_as_uint(x[1]) ^ flip),
                         __uint_as_float((unsigned int) (p01 >> 32)));
        x[2] = __fadd_rn(__uint_as_float(__float_as_uint(x[2]) ^ flip),
                         __uint_as_float((unsigned int) p23));
        x[3] = __fadd_rn(__uint_as_float(__float_as_uint(x[3]) ^ flip),
                         __uint_as_float((unsigned int) (p23 >> 32)));
    }
}

}  // namespace tkv
