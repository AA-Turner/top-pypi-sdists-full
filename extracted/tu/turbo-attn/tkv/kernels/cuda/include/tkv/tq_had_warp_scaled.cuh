// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// 128-point warp Hadamard of an elementwise product, x (.) s, with the scale
// multiply folded into the first butterfly stage. Framework-agnostic,
// header-only. Layout, lane stages and normalisation are tq_had_warp.cuh's.
//
// WHY A SEPARATE ENTRY. tq_had128_warp(x (.) s) rounds all four products and
// then adds them. A kernel that wrote `a0 = x0 * s0; ... s0 = a0 + a1` before
// the shared primitive existed had the compiler contract that into an FMA, so
// its words were not that: they were this entry's. Reproducing them by hoping
// the compiler contracts again is not a contract; this spells the FMA.
//
// ARITHMETIC (the contract, bit for bit):
//   1. local stage over bits 0-1, the EVEN element's product fused, the ODD
//      element's rounded first:
//        p1 = rn(x1 * s1),            p3 = rn(x3 * s3);
//        a0 = fma(x0, s0,  p1),       a1 = fma(x0, s0, -p1);
//        a2 = fma(x2, s2,  p3),       a3 = fma(x2, s2, -p3);
//        x0 = a0 + a2, x1 = a1 + a3, x2 = a0 - a2, x3 = a1 - a3;
//      (fma rounds once; negating p1/p3 is exact, so fma(x0, s0, -p1) is the
//      fused x0*s0 - p1; every add is __fadd_rn / __fsub_rn.)
//   2. the lane stages of tq_had128_warp (tq_had_warp_lanes.cuh).
// At s == 1 every fma is a correctly rounded add (x * 1 is exact), so the result
// is tq_had128_warp(x) word for word. Neither --use_fast_math nor contraction
// can move a bit: every operation is an explicit __fmaf_rn / __fmul_rn /
// __fadd_rn / __fsub_rn.
#pragma once

#include <cuda_runtime.h>

#include "tq_had_warp.cuh"
#include "tq_had_warp_lanes.cuh"

namespace tkv {

static_assert(kTqHad128PerLane == 4, "tq_had_warp_lanes.cuh is written for four values a lane");

/// In-place unnormalised 128-point Sylvester Hadamard of x (.) s over the warp,
/// the scale folded into the first stage as above. All 32 lanes must call it
/// together; `lane` owns elements 4*lane .. 4*lane+3 of both x and s.
__device__ __forceinline__ void tq_had128_warp_scaled(float (&x)[kTqHad128PerLane],
                                                      const float (&s)[kTqHad128PerLane],
                                                      int lane) {
    {
        const float p1 = __fmul_rn(x[1], s[1]);
        const float p3 = __fmul_rn(x[3], s[3]);
        const float a0 = __fmaf_rn(x[0], s[0], p1);
        const float a1 = __fmaf_rn(x[0], s[0], -p1);
        const float a2 = __fmaf_rn(x[2], s[2], p3);
        const float a3 = __fmaf_rn(x[2], s[2], -p3);
        x[0] = __fadd_rn(a0, a2);
        x[1] = __fadd_rn(a1, a3);
        x[2] = __fsub_rn(a0, a2);
        x[3] = __fsub_rn(a1, a3);
    }
    tq_had128_warp_lanes(x, lane);
}

}  // namespace tkv
