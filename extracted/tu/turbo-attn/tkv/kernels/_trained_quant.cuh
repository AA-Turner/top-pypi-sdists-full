// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Trained-forward quantization primitives, shared by the fused compress-store
// and indexer-query kernels.
//
// Every routine here reproduces one producer-side statement EXACTLY, including
// its rounding. The round trips are part of the trained forward, so a
// "close enough" variant is a different model. Three properties are
// load-bearing:
//
//   * the group scale is derived as exp2(ceil(log2(amax / grid_max))) in fp32,
//     NOT as an exact ceiling of the binary exponent: fp32 log2 of a value one
//     ULP above a power of two rounds back onto the integer, so the two differ
//     on that input and the producer's answer is the log2 one;
//   * E2M1 rounds to nearest-EVEN CODE at exact midpoints, which a power-of-two
//     scale makes common rather than exotic;
//   * E2M1 carries the sign through sign(a), which maps -0.0 to +0.0. E4M3
//     does not — it keeps 0x80. The two zero conventions are not the same.
//
// Compiled WITHOUT --use_fast_math. -ftz=true would flush the subnormal groups
// the FP4 floor is sized for, and the approximate log2/exp2/div would move the
// group exponent by a whole power of two.

#pragma once

#include <cuda_fp8.h>
#include <cuda_bf16.h>

#define TQ_FP8_E4M3_MAX 448.0f
#define TQ_FP8_AMAX_FLOOR 1e-4f
#define TQ_FP4_E2M1_MAX 6.0f
// 6 * 2**-126 — the smallest normal times the E2M1 grid max. Spelled as a hex
// float because a decimal literal one ULP off moves the floored group's scale
// a whole power of two: 6 * 2**-126 divided by the grid max is EXACTLY
// 2**-126, and ceil(log2(...)) of anything above it is -125.
#define TQ_FP4_AMAX_FLOOR 0x1.8p-124f

__device__ __forceinline__ float tq_pow2_ceil_scale(float amax, float grid_max) {
    return exp2f(ceilf(log2f(__fdiv_rn(amax, grid_max))));
}

// Exact for a power-of-two scale over the whole exponent range, where a
// reciprocal multiply would round once the reciprocal itself goes subnormal.
__device__ __forceinline__ float tq_div_pow2(float x, float scale) {
    return __fdiv_rn(x, scale);
}

__device__ __forceinline__ float tq_clampf(float x, float lo, float hi) {
    return fminf(fmaxf(x, lo), hi);
}

__device__ __forceinline__ unsigned char tq_f32_to_e4m3(float x) {
    return (unsigned char)__nv_cvt_float_to_fp8(x, __NV_SATFINITE, __NV_E4M3);
}

__device__ __forceinline__ float tq_e4m3_to_f32(unsigned char b) {
    return __half2float(__nv_cvt_fp8_to_halfraw((__nv_fp8_storage_t)b, __NV_E4M3));
}

// E8M0 stores the biased exponent of a power of two; there is no mantissa to
// drop, so the byte is the whole value.
__device__ __forceinline__ unsigned char tq_pow2_to_e8m0(float scale) {
    return (unsigned char)(((__float_as_uint(scale) >> 23) & 0xFFu));
}

__device__ __forceinline__ float tq_e2m1_magnitude(int code) {
    const float mags[8] = {0.0f, 0.5f, 1.0f, 1.5f, 2.0f, 3.0f, 4.0f, 6.0f};
    return mags[code];
}

// Round |a| onto the E2M1 grid and re-apply torch's sign(), which is
// (0 < a) - (a < 0): -0.0 comes back as +0.0.
__device__ __forceinline__ float tq_e2m1_roundtrip_unit(float a) {
    const float mids[7] = {0.25f, 0.75f, 1.25f, 1.75f, 2.5f, 3.5f, 5.0f};
    float absa = fabsf(a);
    int code = 0;
#pragma unroll
    for (int i = 0; i < 7; ++i) {
        code += (mids[i] < absa) ? 1 : 0;
    }
    if (code < 7 && absa == mids[code] && (code & 1)) {
        code += 1;
    }
    float sign = (float)((0.0f < a) ? 1 : 0) - (float)((a < 0.0f) ? 1 : 0);
    return __fmul_rn(sign, tq_e2m1_magnitude(code));
}

// Butterfly max over ``lanes`` consecutive lanes of one warp. Max is
// order-independent, so the tree shape carries no numerical choice.
__device__ __forceinline__ float tq_warp_segment_amax(float v, int lanes) {
    for (int off = lanes >> 1; off > 0; off >>= 1) {
        v = fmaxf(v, __shfl_xor_sync(0xFFFFFFFFu, v, off));
    }
    return v;
}

// XOR butterfly sum over a full warp. Every lane accumulates the same pairs in
// the same order, so all 32 lanes end with bit-identical results.
__device__ __forceinline__ float tq_warp_sum(float v) {
#pragma unroll
    for (int off = 16; off > 0; off >>= 1) {
        v = __fadd_rn(v, __shfl_xor_sync(0xFFFFFFFFu, v, off));
    }
    return v;
}

__device__ __forceinline__ float tq_bf16_round(float x) {
    return __bfloat162float(__float2bfloat16(x));
}
