// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Sparse-indexer query, fused: interleaved RoPE on the tail, the
// Sylvester Walsh-Hadamard rotation over the whole head, and the FP4 E2M1
// round trip, in one launch with the row resident in registers.
//
// One warp owns one (token, head) row of RHFP4_DIM channels, four channels
// per lane, so the Hadamard's first two butterfly stages are intra-lane and
// the rest are lane XORs. Every stage is a single add or subtract of two
// values, and the group amax is order-independent, so this kernel has no
// reduction-order freedom at all: its arithmetic is bit-determined.
//
// The producer's `.to(x.dtype)` after the rotation and after the Hadamard is
// part of the numerics, not a storage step — at bf16 activations each one
// rounds the value the next stage reads. RHFP4_BF16 selects that chain.
//
// Compiled WITHOUT --use_fast_math (see _trained_quant.cuh).
//
// Built two ways (tkv/kernels/_devmod.py): device-only (-DTQ_DEVICE_ONLY, no
// torch) into a fatbin the once-per-torch launch pipeline (_tkv_aux_host.h,
// _tkv_aux_adapter.cpp) loads, and in process, where the same pipeline
// launches this kernel's host stub as the device-only build's reference
// (tests/kernels/test_aux_devmod_sass.py).
#ifndef TQ_DEVICE_ONLY
#include <torch/extension.h>
#include <c10/cuda/CUDAStream.h>
#endif
#include <cuda_runtime.h>
#include "_tkv_pdl.cuh"

#include "_tkv_aux_meta.h"

#include "_trained_quant.cuh"
#include "cuda/include/tkv/tq_had_warp.cuh"

#ifndef RHFP4_DIM
#error "RHFP4_DIM must be defined"
#endif

#define RHFP4_PER_LANE 4
#define RHFP4_NOPE (RHFP4_DIM - RHFP4_ROPE)
#define RHFP4_LANES (RHFP4_DIM / RHFP4_PER_LANE)
#define RHFP4_ROWS_PER_BLOCK 4
#define RHFP4_BLOCK (RHFP4_LANES * RHFP4_ROWS_PER_BLOCK)
#define RHFP4_FP4_LANES (RHFP4_GROUP / RHFP4_PER_LANE)

static_assert(RHFP4_LANES == 32, "one warp owns one row, four channels per lane");
static_assert(RHFP4_DIM == tkv::kTqHad128Width && RHFP4_PER_LANE == tkv::kTqHad128PerLane,
              "the rotation is the shared 128-wide warp Hadamard");
static_assert((RHFP4_DIM & (RHFP4_DIM - 1)) == 0, "the Hadamard width must be a power of two");
static_assert(RHFP4_NOPE % RHFP4_PER_LANE == 0, "the NoPE/RoPE split must fall on a lane edge");
static_assert(RHFP4_GROUP % RHFP4_PER_LANE == 0, "an FP4 group must be a whole number of lanes");
static_assert(32 % RHFP4_FP4_LANES == 0, "an FP4 group must not straddle a warp");
static_assert(RHFP4_ROPE % 2 == 0, "the rotation pairs adjacent channels");

#if RHFP4_BF16
typedef __nv_bfloat16 rhfp4_io_t;
__device__ __forceinline__ float rhfp4_load(rhfp4_io_t v) { return __bfloat162float(v); }
__device__ __forceinline__ rhfp4_io_t rhfp4_store(float v) { return __float2bfloat16(v); }
__device__ __forceinline__ float rhfp4_narrow(float v) { return tq_bf16_round(v); }
#else
typedef float rhfp4_io_t;
__device__ __forceinline__ float rhfp4_load(rhfp4_io_t v) { return v; }
__device__ __forceinline__ rhfp4_io_t rhfp4_store(float v) { return v; }
__device__ __forceinline__ float rhfp4_narrow(float v) { return v; }
#endif

__global__ __launch_bounds__(RHFP4_BLOCK) void fused_rope_hadamard_fp4_kernel(
    const rhfp4_io_t* __restrict__ q,
    const float* __restrict__ cos_table,
    const float* __restrict__ sin_table,
    const int* __restrict__ positions,
    rhfp4_io_t* __restrict__ out,
    int num_rows,
    int num_heads) {
    const int lane = threadIdx.x & (RHFP4_LANES - 1);
    const int row = blockIdx.x * RHFP4_ROWS_PER_BLOCK + (threadIdx.x / RHFP4_LANES);
    if (row >= num_rows) {
        return;
    }
    const int c0 = lane * RHFP4_PER_LANE;
    const long base = (long)row * RHFP4_DIM + c0;

    tkv_pdl_wait();
    float x[RHFP4_PER_LANE];
#pragma unroll
    for (int j = 0; j < RHFP4_PER_LANE; ++j) {
        x[j] = rhfp4_load(q[base + j]);
    }

    if (c0 >= RHFP4_NOPE) {
        const int tail = c0 - RHFP4_NOPE;
        const long angle = (long)positions[row / num_heads] * RHFP4_ROPE + tail;
#pragma unroll
        for (int p = 0; p < RHFP4_PER_LANE; p += 2) {
            const float c = cos_table[angle + p];
            const float s = sin_table[angle + p];
            const float even = x[p];
            const float odd = x[p + 1];
            x[p] = rhfp4_narrow(__fsub_rn(__fmul_rn(even, c), __fmul_rn(odd, s)));
            x[p + 1] = rhfp4_narrow(__fadd_rn(__fmul_rn(even, s), __fmul_rn(odd, c)));
        }
    }

    // Sylvester in-place butterfly (cuda/include/tkv/tq_had_warp.cuh):
    // out[i] = x[i] + x[i^step] when (i & step) is clear, x[i^step] - x[i]
    // when it is set, then * fp32 rsqrt(128) — the producer's python double
    // constant lands on the same fp32 value.
    tkv::tq_had128_warp(x, lane);
    tkv::tq_had128_warp_normalize(x);
#pragma unroll
    for (int j = 0; j < RHFP4_PER_LANE; ++j) {
        x[j] = rhfp4_narrow(x[j]);
    }

    float amax = 0.0f;
#pragma unroll
    for (int j = 0; j < RHFP4_PER_LANE; ++j) {
        amax = fmaxf(amax, fabsf(x[j]));
    }
    amax = tq_warp_segment_amax(amax, RHFP4_FP4_LANES);
    const float scale = tq_pow2_ceil_scale(fmaxf(amax, TQ_FP4_AMAX_FLOOR), TQ_FP4_E2M1_MAX);

#pragma unroll
    for (int j = 0; j < RHFP4_PER_LANE; ++j) {
        const float unit = tq_e2m1_roundtrip_unit(tq_clampf(
            tq_div_pow2(x[j], scale), -TQ_FP4_E2M1_MAX, TQ_FP4_E2M1_MAX));
        out[base + j] = rhfp4_store(__fmul_rn(unit, scale));
    }
    tkv_pdl_launch_dependents();
}


#ifdef TQ_DEVICE_ONLY
// The constants ride in the fatbin as the template arguments of this empty,
// never-launched kernel; the host reads them off its name.
template <int... V>
__global__ void tkv_rhfp4_meta_kernel() {}
constexpr TkvRhfp4Meta kTkvRhfp4Meta{TKV_AUX_META_ABI, RHFP4_DIM, RHFP4_ROPE, RHFP4_BF16, RHFP4_ROWS_PER_BLOCK, RHFP4_BLOCK};
#define TKV_AUX_META_ARG(name) kTkvRhfp4Meta.name,
template __global__ void tkv_rhfp4_meta_kernel<TKV_RHFP4_META_FIELDS(TKV_AUX_META_ARG) TKV_AUX_META_END>();
#undef TKV_AUX_META_ARG

// Taking the kernel's address instantiates it, as the in-process launch does.
[[maybe_unused]] static const void* const tkv_rhfp4_kernel_table[] = {(const void*)fused_rope_hadamard_fp4_kernel};
#else
#include "_tkv_aux_host.h"

void fused_rope_hadamard_fp4(torch::Tensor q, torch::Tensor cos_table, torch::Tensor sin_table,
                          torch::Tensor positions, torch::Tensor out) {
    static const tkv_aux::Rhfp4Variant* v = [] {
        auto* r = new tkv_aux::Rhfp4Variant;
        r->k[0] = (const void*)fused_rope_hadamard_fp4_kernel;
        r->stubs = true;
        r->m = TkvRhfp4Meta{TKV_AUX_META_ABI, RHFP4_DIM, RHFP4_ROPE, RHFP4_BF16,
                            RHFP4_ROWS_PER_BLOCK, RHFP4_BLOCK};
        r->file = "tkv_rope_hadamard_fp4 (in process)";
        return r;
    }();
    tkv_aux::rope_hadamard_fp4(*v, q, cos_table, sin_table, positions, out);
}
#endif
