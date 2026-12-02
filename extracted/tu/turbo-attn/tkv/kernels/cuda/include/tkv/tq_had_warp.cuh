// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// 128-point Sylvester Walsh-Hadamard on one warp, in registers.
// Framework-agnostic, header-only.
//
// LAYOUT. One warp holds one 128-vector, four fp32 values per lane:
// element i lives in lane i / 4, register i % 4 (i = 4 * lane + j). Index
// bits 0-1 are the register, bits 2-6 the lane.
//
// ARITHMETIC (the contract; every caller relies on it bit for bit):
//   1. local stage over bits 0-1:
//        a0 = x0 + x1, a1 = x0 - x1, a2 = x2 + x3, a3 = x2 - x3;
//        x0 = a0 + a2, x1 = a1 + a3, x2 = a0 - a2, x3 = a1 - a3;
//   2. lane stages, partner = 1, 2, 4, 8, 16 in that order:
//        other = shfl_xor(x[j], partner);
//        x[j]  = (lane & partner) == 0 ? x[j] + other : other - x[j];
// Each step is one correctly rounded fp32 add or subtract (__fadd_rn /
// __fsub_rn), so neither --use_fast_math nor FMA contraction can move a bit,
// and the stage order is fixed: the result is the unnormalised Sylvester
// transform H_128 x with H[r][c] = (-1)^popcount(r & c), rounded exactly this
// way. `other - x` on the high lane is bitwise `(-x) + other`, so a caller
// that negates its own value and adds the partner computes the same words.
//
// SPELLING. The lane stage is written as exactly that: the high lane flips its
// own sign bit and every lane adds its partner, and the four values travel as
// two 64-bit shuffles. One add per value and no select, half the shuffles.
// The words are the contract's (the negation is exact; signed zeros and
// infinities come out the same either way). Inlined into a register-bound
// kernel, the compute-both-and-select spelling cost arbi-serve's EXL3 int8
// GEMM a median +0.9% over 870 4090 cells (+1.6% on a served shape); this one
// is +0.07%, inside the timer's noise, with the same output bits.
//
// NORMALISATION. tq_had128_warp_normalize multiplies by kTqHad128Scale, the
// correctly rounded fp32 value of 1/sqrt(128) (== __frsqrt_rn(128.f) ==
// float(1/sqrt(2)) * 0.125, the * 0.125 being exact).
#pragma once

#include <cuda_runtime.h>

namespace tkv {

/// Width of the transform, and values per lane.
constexpr int kTqHad128Width = 128;
constexpr int kTqHad128PerLane = 4;

/// fp32 1/sqrt(128), correctly rounded: 2^-3 * fp32(1/sqrt(2)).
constexpr float kTqHad128Scale = 0.70710678118654752440f * 0.125f;
static_assert(kTqHad128Scale == 0.088388347648f, "fp32 rsqrt(128)");

/// In-place unnormalised 128-point Sylvester Hadamard over the warp.
/// All 32 lanes must call it together (full-mask shuffles). `lane` is the
/// caller's lane id, 0..31, the one that owns elements 4*lane .. 4*lane+3.
__device__ __forceinline__ void tq_had128_warp(float (&x)[kTqHad128PerLane], int lane) {
    {
        const float a0 = __fadd_rn(x[0], x[1]);
        const float a1 = __fsub_rn(x[0], x[1]);
        const float a2 = __fadd_rn(x[2], x[3]);
        const float a3 = __fsub_rn(x[2], x[3]);
        x[0] = __fadd_rn(a0, a2);
        x[1] = __fadd_rn(a1, a3);
        x[2] = __fsub_rn(a0, a2);
        x[3] = __fsub_rn(a1, a3);
    }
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
        // An arithmetic mask, not a select: the form the measurement above is of.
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

/// x *= kTqHad128Scale, correctly rounded per element.
__device__ __forceinline__ void tq_had128_warp_normalize(float (&x)[kTqHad128PerLane]) {
#pragma unroll
    for (int j = 0; j < kTqHad128PerLane; ++j) {
        x[j] = __fmul_rn(x[j], kTqHad128Scale);
    }
}

}  // namespace tkv
