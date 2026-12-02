// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Compressed-stream write, fused: gate softmax pooling, RMSNorm,
// interleaved RoPE on the tail, the UE8M0-scaled FP8 E4M3 round trip, and the
// packed slot write, in one launch over one read of the pooling window.
//
// The producer applies the round trip TWICE on this path — once as part of the
// forward (the checkpoint was trained through it) and once as the slot
// encoder's own quantization of the already-round-tripped value. That is not
// idempotent on the STORED BYTES: a group whose post-round-trip amax falls back
// to 224 re-derives a scale one power of two smaller and stores doubled
// payloads. The second stage is reproduced here for that reason.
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

#include "_tkv_aux_meta.h"

#include "_trained_quant.cuh"

#ifndef POOLED_WIDTH
#error "POOLED_WIDTH must be defined"
#endif

#define POOLED_NOPE (POOLED_WIDTH - POOLED_ROPE)
#define POOLED_PER_THREAD 4
#define POOLED_THREADS (POOLED_WIDTH / POOLED_PER_THREAD)
#define POOLED_NWARPS (POOLED_THREADS / 32)
#define POOLED_NGROUPS (POOLED_NOPE / POOLED_GROUP)
#define POOLED_LANES_PER_GROUP (POOLED_GROUP / POOLED_PER_THREAD)
#define POOLED_SCALE_END (POOLED_SCALE_OFF + POOLED_NGROUPS)
#define POOLED_ROPE_END (POOLED_ROPE_OFF + POOLED_ROPE * 2)

static_assert(POOLED_PER_THREAD == 4, "the vectorised pooling load is a float4 per lane");
static_assert(POOLED_WIDTH % POOLED_PER_THREAD == 0, "width must split into 4-channel lanes");
static_assert(POOLED_NOPE % POOLED_PER_THREAD == 0, "the NoPE/RoPE split must fall on a lane edge");
static_assert(POOLED_NOPE % POOLED_GROUP == 0, "NoPE width must be a whole number of scale groups");
static_assert(POOLED_GROUP % POOLED_PER_THREAD == 0, "a scale group must be a whole number of lanes");
static_assert(32 % POOLED_LANES_PER_GROUP == 0, "a scale group must not straddle a warp");
static_assert(POOLED_THREADS % 32 == 0, "the block must be whole warps");
static_assert(POOLED_ROPE % 2 == 0, "the rotation pairs adjacent channels");

__global__ __launch_bounds__(POOLED_THREADS) void fused_pooled_compress_store_kernel(
    const float* __restrict__ pool_kv,
    const float* __restrict__ pool_score,
    const float* __restrict__ norm_weight,
    const float* __restrict__ cos_table,
    const float* __restrict__ sin_table,
    const int* __restrict__ entry_pos,
    const int* __restrict__ dst_row,
    const int* __restrict__ dst_slot,
    const unsigned char* __restrict__ valid,
    unsigned char* __restrict__ store,
    long row_stride,
    long slot_stride,
    float eps) {
    const int e = blockIdx.x;
    if (valid[e] == 0) {
        return;
    }
    const int t = threadIdx.x;
    const int c0 = t * POOLED_PER_THREAD;

    const float* kvp = pool_kv + (long)e * POOLED_SPAN * POOLED_WIDTH + c0;
    const float* scp = pool_score + (long)e * POOLED_SPAN * POOLED_WIDTH + c0;

    // Three passes over the window rather than one. Fusing them would hold
    // POOLED_SPAN * POOLED_PER_THREAD exponentials live per lane; the passes trade
    // that register pressure for re-reading scores that stay in L1.
    float mx[POOLED_PER_THREAD];
#pragma unroll
    for (int j = 0; j < POOLED_PER_THREAD; ++j) {
        mx[j] = -INFINITY;
    }
    for (int s = 0; s < POOLED_SPAN; ++s) {
        const float4 sc = *reinterpret_cast<const float4*>(scp + (long)s * POOLED_WIDTH);
        mx[0] = fmaxf(mx[0], sc.x);
        mx[1] = fmaxf(mx[1], sc.y);
        mx[2] = fmaxf(mx[2], sc.z);
        mx[3] = fmaxf(mx[3], sc.w);
    }

    float den[POOLED_PER_THREAD];
#pragma unroll
    for (int j = 0; j < POOLED_PER_THREAD; ++j) {
        den[j] = 0.0f;
    }
    for (int s = 0; s < POOLED_SPAN; ++s) {
        const float4 sc = *reinterpret_cast<const float4*>(scp + (long)s * POOLED_WIDTH);
        den[0] = __fadd_rn(den[0], expf(__fsub_rn(sc.x, mx[0])));
        den[1] = __fadd_rn(den[1], expf(__fsub_rn(sc.y, mx[1])));
        den[2] = __fadd_rn(den[2], expf(__fsub_rn(sc.z, mx[2])));
        den[3] = __fadd_rn(den[3], expf(__fsub_rn(sc.w, mx[3])));
    }

    float v[POOLED_PER_THREAD];
#pragma unroll
    for (int j = 0; j < POOLED_PER_THREAD; ++j) {
        v[j] = 0.0f;
    }
    for (int s = 0; s < POOLED_SPAN; ++s) {
        const float4 sc = *reinterpret_cast<const float4*>(scp + (long)s * POOLED_WIDTH);
        const float4 kv = *reinterpret_cast<const float4*>(kvp + (long)s * POOLED_WIDTH);
        const float sv[POOLED_PER_THREAD] = {sc.x, sc.y, sc.z, sc.w};
        const float kvv[POOLED_PER_THREAD] = {kv.x, kv.y, kv.z, kv.w};
#pragma unroll
        for (int j = 0; j < POOLED_PER_THREAD; ++j) {
            const float w = __fdiv_rn(expf(__fsub_rn(sv[j], mx[j])), den[j]);
            v[j] = __fadd_rn(v[j], __fmul_rn(kvv[j], w));
        }
    }

    float ss = 0.0f;
#pragma unroll
    for (int j = 0; j < POOLED_PER_THREAD; ++j) {
        ss = __fadd_rn(ss, __fmul_rn(v[j], v[j]));
    }
    ss = tq_warp_sum(ss);
    __shared__ float warp_partial[POOLED_NWARPS];
    if ((t & 31) == 0) {
        warp_partial[t >> 5] = ss;
    }
    __syncthreads();
    float total = 0.0f;
#pragma unroll
    for (int w = 0; w < POOLED_NWARPS; ++w) {
        total = __fadd_rn(total, warp_partial[w]);
    }
    const float rstd = __frsqrt_rn(__fadd_rn(__fdiv_rn(total, (float)POOLED_WIDTH), eps));

    float x[POOLED_PER_THREAD];
#pragma unroll
    for (int j = 0; j < POOLED_PER_THREAD; ++j) {
        x[j] = __fmul_rn(norm_weight[c0 + j], __fmul_rn(v[j], rstd));
    }

    if (c0 >= POOLED_NOPE) {
        const int tail = c0 - POOLED_NOPE;
        const float* cosr = cos_table + (long)entry_pos[e] * POOLED_ROPE + tail;
        const float* sinr = sin_table + (long)entry_pos[e] * POOLED_ROPE + tail;
#pragma unroll
        for (int p = 0; p < POOLED_PER_THREAD; p += 2) {
            const float c = cosr[p];
            const float s = sinr[p];
            const float even = x[p];
            const float odd = x[p + 1];
            x[p] = __fsub_rn(__fmul_rn(even, c), __fmul_rn(odd, s));
            x[p + 1] = __fadd_rn(__fmul_rn(even, s), __fmul_rn(odd, c));
        }
    }

    float amax = 0.0f;
#pragma unroll
    for (int j = 0; j < POOLED_PER_THREAD; ++j) {
        amax = fmaxf(amax, fabsf(x[j]));
    }
    amax = tq_warp_segment_amax(amax, POOLED_LANES_PER_GROUP);
    const float scale1 = tq_pow2_ceil_scale(fmaxf(amax, TQ_FP8_AMAX_FLOOR), TQ_FP8_E4M3_MAX);

    float deq[POOLED_PER_THREAD];
#pragma unroll
    for (int j = 0; j < POOLED_PER_THREAD; ++j) {
        const unsigned char q = tq_f32_to_e4m3(tq_clampf(
            tq_div_pow2(x[j], scale1), -TQ_FP8_E4M3_MAX, TQ_FP8_E4M3_MAX));
        deq[j] = __fmul_rn(tq_e4m3_to_f32(q), scale1);
    }

    float amax2 = 0.0f;
#pragma unroll
    for (int j = 0; j < POOLED_PER_THREAD; ++j) {
        amax2 = fmaxf(amax2, fabsf(deq[j]));
    }
    amax2 = tq_warp_segment_amax(amax2, POOLED_LANES_PER_GROUP);
    const float scale2 = tq_pow2_ceil_scale(fmaxf(amax2, TQ_FP8_AMAX_FLOOR), TQ_FP8_E4M3_MAX);

    unsigned char* dst = store + (long)dst_row[e] * row_stride + (long)dst_slot[e] * slot_stride;

    if (c0 < POOLED_NOPE) {
        uchar4 packed;
        unsigned char* pb = reinterpret_cast<unsigned char*>(&packed);
#pragma unroll
        for (int j = 0; j < POOLED_PER_THREAD; ++j) {
            pb[j] = tq_f32_to_e4m3(tq_clampf(
                tq_div_pow2(deq[j], scale2), -TQ_FP8_E4M3_MAX, TQ_FP8_E4M3_MAX));
        }
        *reinterpret_cast<uchar4*>(dst + c0) = packed;
        if ((t % POOLED_LANES_PER_GROUP) == 0) {
            dst[POOLED_SCALE_OFF + c0 / POOLED_GROUP] = tq_pow2_to_e8m0(scale2);
        }
    } else {
        const int tail = c0 - POOLED_NOPE;
        __nv_bfloat16 bf[POOLED_PER_THREAD];
#pragma unroll
        for (int j = 0; j < POOLED_PER_THREAD; ++j) {
            bf[j] = __float2bfloat16(x[j]);
        }
        unsigned char* out = dst + POOLED_ROPE_OFF + tail * 2;
        const unsigned int* src = reinterpret_cast<const unsigned int*>(bf);
#pragma unroll
        for (int u = 0; u < POOLED_PER_THREAD / 2; ++u) {
            *reinterpret_cast<unsigned int*>(out + u * 4) = src[u];
        }
    }

    // The producer builds the slot from a zeroed buffer, so the alignment pad
    // between the exponents and the tail — and the tail-to-slot pad — are part
    // of the stored bytes, not don't-cares.
    if (t == 0) {
#pragma unroll
        for (int b = POOLED_SCALE_END; b < POOLED_ROPE_OFF; ++b) {
            dst[b] = 0;
        }
#pragma unroll
        for (int b = POOLED_ROPE_END; b < POOLED_SLOT_BYTES; ++b) {
            dst[b] = 0;
        }
    }
}


#ifdef TQ_DEVICE_ONLY
// The constants ride in the fatbin as the template arguments of this empty,
// never-launched kernel; the host reads them off its name.
template <int... V>
__global__ void tkv_pooled_cs_meta_kernel() {}
constexpr TkvPooledMeta kTkvPooledMeta{TKV_AUX_META_ABI, POOLED_WIDTH, POOLED_ROPE, POOLED_SPAN, POOLED_SLOT_BYTES, POOLED_THREADS};
#define TKV_AUX_META_ARG(name) kTkvPooledMeta.name,
template __global__ void tkv_pooled_cs_meta_kernel<TKV_POOLED_META_FIELDS(TKV_AUX_META_ARG) TKV_AUX_META_END>();
#undef TKV_AUX_META_ARG

// Taking the kernel's address instantiates it, as the in-process launch does.
[[maybe_unused]] static const void* const tkv_pooled_cs_kernel_table[] = {(const void*)fused_pooled_compress_store_kernel};
#else
#include "_tkv_aux_host.h"

void fused_pooled_compress_store(
    torch::Tensor pool_kv,
    torch::Tensor pool_score,
    torch::Tensor norm_weight,
    torch::Tensor cos_table,
    torch::Tensor sin_table,
    torch::Tensor entry_pos,
    torch::Tensor dst_row,
    torch::Tensor dst_slot,
    torch::Tensor valid,
    torch::Tensor store,
    double eps) {
    static const tkv_aux::PooledVariant* v = [] {
        auto* p = new tkv_aux::PooledVariant;
        p->k[0] = (const void*)fused_pooled_compress_store_kernel;
        p->stubs = true;
        p->m = TkvPooledMeta{TKV_AUX_META_ABI, POOLED_WIDTH, POOLED_ROPE, POOLED_SPAN,
                             POOLED_SLOT_BYTES, POOLED_THREADS};
        p->file = "tkv_pooled_compress_store (in process)";
        return p;
    }();
    tkv_aux::pooled_compress_store(*v, pool_kv, pool_score, norm_weight, cos_table, sin_table,
                                   entry_pos, dst_row, dst_slot, valid, store, eps);
}
#endif
