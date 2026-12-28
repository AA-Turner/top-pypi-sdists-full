// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// y[t, h, :] = x[t, h, :] @ w (one matrix, or one per head): the codec's basis
// changes of Q, fresh K/V and the attention output, whose gate it can apply.
//
// One CTA per (head, kSets x 16 tokens). It stages its rows of x in shared
// memory before it writes any, so y may be x when a CTA holds every column. A
// step of few rows into another buffer gives each 64 columns a CTA of their own,
// which brings the matrix in through as many SMs. A warp owns 64 columns of y as
// eight interleaved m16n8 tiles: a lane's 16-byte load of the matrix feeds all
// eight, and its share of a row of y is one 16-byte store. Up to 256 columns
// the warps also divide the keys in two, so a one-row step waits on fewer
// dependent loads; that split follows from the matrix's shape alone. A row's
// bits therefore do not depend on the rows beside it.
//
// Built two ways, like _cuda_prefill_split_combine.cu: device-only for the
// launch pipeline, and in process as that build's reference.
#include <cuda_bf16.h>
#include <cuda_fp16.h>
#include <cuda_runtime.h>

#include "_tkv_aux_meta.h"
#include "_tkv_pdl.cuh"
#include "_turbo_attn_mma_core.cuh"

namespace {

constexpr int kThreads = TKV_ROWS_MM_THREADS;
constexpr int kCols = TKV_ROWS_MM_COLS;
constexpr int kTiles = kCols / 8;

__device__ __forceinline__ __half narrow(float v, __half) { return __float2half(v); }
__device__ __forceinline__ __nv_bfloat16 narrow(float v, __nv_bfloat16)
{
    return __float2bfloat16(v);
}

__device__ __forceinline__ float widen(__half v) { return __half2float(v); }
__device__ __forceinline__ float widen(__nv_bfloat16 v) { return __bfloat162float(v); }

template <typename T, int kSets>
__global__ __launch_bounds__(kThreads) void tkv_rows_matmul_kernel(
    const T* x, const T* w, T* y, const int tokens, const int k_dim, const int n_dim,
    // Strides in elements; w_head is 0 for one matrix shared by the heads.
    const int64_t x_tok, const int64_t x_head, const int64_t w_head, const int64_t y_tok,
    const int64_t y_head,
    // Null, or one bf16/fp16 gate per output: y = (x @ w) * sigmoid(gate), rounded once.
    const T* gate, const int64_t gate_tok, const int64_t gate_head)
{
    constexpr int kRows = 16 * kSets;
    // Matrix chunks (16 keys) loaded ahead of the mmas; two row sets hold twice the accumulators.
    constexpr int kAhead = 4 / kSets;
    extern __shared__ __align__(16) char smem[];
    T* const rows = reinterpret_cast<T*>(smem);
    // Block x walks the tokens, so neighbouring CTAs read one head's matrix.
    const int head = blockIdx.y;
    const int t0 = blockIdx.x * kRows;

    tkv_pdl_wait();
    {
        // Loads are issued kStage at a time ahead of their stores, so the staging waits on memory
        // once a batch and not once a word.
        constexpr int kStage = 8;
        uint4* const to = reinterpret_cast<uint4*>(rows);
        const int words = k_dim / 8, all = kRows * words;
        for (int i0 = threadIdx.x; i0 < all; i0 += kStage * blockDim.x) {
            uint4 v[kStage];
#pragma unroll
            for (int u = 0; u < kStage; ++u) {
                const int i = i0 + u * blockDim.x, r = i / words, c = i % words;
                v[u] = i < all && t0 + r < tokens
                           ? reinterpret_cast<const uint4*>(x + (t0 + r) * x_tok + head * x_head)[c]
                           : make_uint4(0, 0, 0, 0);
            }
#pragma unroll
            for (int u = 0; u < kStage; ++u)
                if (i0 + u * blockDim.x < all) to[i0 + u * blockDim.x] = v[u];
        }
    }
    __syncthreads();

    const int lane = threadIdx.x & 31, warp = threadIdx.x >> 5;
    const int g = lane >> 2, q = 2 * (lane & 3);
    const int parts = tkv_rows_mm_parts(k_dim, n_dim);
    // Block z walks the columns when a CTA does not hold them all.
    const int cta_cols = blockDim.x / 32 / parts * kCols;
    const int part = warp % parts, n0 = blockIdx.z * cta_cols + warp / parts * kCols;
    const int span = k_dim / parts;
    // This lane's eight columns of the matrix, one of each tile's column g.
    const int col = n0 + 8 * g;
    const bool in = col < n_dim;
    const T* const wh = w + head * w_head + (in ? col : 0);

    float acc[kSets][kTiles][4];
#pragma unroll
    for (int s = 0; s < kSets; ++s)
#pragma unroll
        for (int j = 0; j < kTiles; ++j)
#pragma unroll
            for (int i = 0; i < 4; ++i) acc[s][j][i] = 0.0f;

    for (int k0 = part * span; k0 < (part + 1) * span; k0 += 16 * kAhead) {
        uint4 b[kAhead][2][2];
#pragma unroll
        for (int c = 0; c < kAhead; ++c)
#pragma unroll
            for (int half = 0; half < 2; ++half)
#pragma unroll
                for (int odd = 0; odd < 2; ++odd) {
                    const int k = k0 + 16 * c + 8 * half + q + odd;
                    b[c][half][odd] = in && k < k_dim
                                          ? *reinterpret_cast<const uint4*>(wh + (int64_t)k * n_dim)
                                          : make_uint4(0, 0, 0, 0);
                }
#pragma unroll
        for (int c = 0; c < kAhead; ++c) {
            const int k = k0 + 16 * c;
            if (k >= (part + 1) * span) break;
            uint32_t bt[kTiles][2];
#pragma unroll
            for (int half = 0; half < 2; ++half) {
                const uint4 e = b[c][half][0], o = b[c][half][1];
                const uint32_t ew[4] = {e.x, e.y, e.z, e.w}, ow[4] = {o.x, o.y, o.z, o.w};
#pragma unroll
                for (int i = 0; i < 4; ++i) {
                    bt[2 * i][half] = (ew[i] & 0xffffu) | (ow[i] << 16);
                    bt[2 * i + 1][half] = (ew[i] >> 16) | (ow[i] & 0xffff0000u);
                }
            }
#pragma unroll
            for (int s = 0; s < kSets; ++s) {
                const uint32_t* const row =
                    reinterpret_cast<const uint32_t*>(rows + (int64_t)(16 * s + g) * k_dim + k + q);
                const uint32_t a0 = row[0], a1 = row[4 * k_dim], a2 = row[4], a3 = row[4 * k_dim + 4];
#pragma unroll
                for (int j = 0; j < kTiles; ++j)
                    tq_mma::mma_t<T>(acc[s][j], a0, a1, a2, a3, bt[j][0], bt[j][1]);
            }
        }
    }

    if (parts == 2) {
        // The staged rows are spent: the second half's sums take their place.
        __syncthreads();
        float4* const sums = reinterpret_cast<float4*>(smem) + (warp / 2) * 32 * kSets * kTiles + lane;
        if (part == 1) {
#pragma unroll
            for (int s = 0; s < kSets; ++s)
#pragma unroll
                for (int j = 0; j < kTiles; ++j)
                    sums[(s * kTiles + j) * 32] =
                        make_float4(acc[s][j][0], acc[s][j][1], acc[s][j][2], acc[s][j][3]);
        }
        __syncthreads();
        if (part == 0) {
#pragma unroll
            for (int s = 0; s < kSets; ++s)
#pragma unroll
                for (int j = 0; j < kTiles; ++j) {
                    const float4 v = sums[(s * kTiles + j) * 32];
                    acc[s][j][0] += v.x;
                    acc[s][j][1] += v.y;
                    acc[s][j][2] += v.z;
                    acc[s][j][3] += v.w;
                }
        }
    }
    if (part == 0) {
#pragma unroll
        for (int s = 0; s < kSets; ++s)
#pragma unroll
            for (int i = 0; i < 4; ++i) {
                const int t = t0 + 16 * s + g + 8 * (i >> 1), n = n0 + 8 * (q + (i & 1));
                if (t >= tokens || n >= n_dim) continue;
                __align__(16) T out[8];
                if (gate != nullptr) {
                    // The decode reduce's own gate (tq_splitk_reduce_rot_kernel), op for op.
                    __align__(16) T gv[8];
                    *reinterpret_cast<uint4*>(gv) = *reinterpret_cast<const uint4*>(
                        gate + t * gate_tok + head * gate_head + n);
#pragma unroll
                    for (int j = 0; j < kTiles; ++j)
                        acc[s][j][i] = acc[s][j][i] / (1.0f + __expf(-widen(gv[j])));
                }
#pragma unroll
                for (int j = 0; j < kTiles; ++j) out[j] = narrow(acc[s][j][i], T{});
                *reinterpret_cast<uint4*>(y + t * y_tok + head * y_head + n) =
                    *reinterpret_cast<const uint4*>(out);
            }
    }
    tkv_pdl_launch_dependents();
}

// out[row, d] = sum_k factors[row, k] * table[k, d]: a relative bias per distance (tkv/rel_logits.py),
// one fma per rank from zero in rank order, the chain the attention kernels run when they evaluate it.
__global__ __launch_bounds__(kThreads) void tkv_rel_logits_kernel(
    const float* factors, const float* table, float* out, const int rank, const int64_t extent)
{
    tkv_pdl_wait();
    const int64_t d = (int64_t)blockIdx.y * blockDim.x + threadIdx.x;
    if (d < extent) {
        const float* const r = factors + (int64_t)blockIdx.x * rank;
        float acc = 0.0f;
        for (int k = 0; k < rank; ++k) acc = __fmaf_rn(r[k], table[k * extent + d], acc);
        out[blockIdx.x * extent + d] = acc;
    }
    tkv_pdl_launch_dependents();
}

}  // namespace

#ifdef TQ_DEVICE_ONLY
template <int... V>
__global__ void tkv_rows_matmul_meta_kernel() {}
constexpr TkvRowsMmMeta kMeta{TKV_AUX_META_ABI, kCols, kThreads};
#define TKV_ROWS_MM_META_ARG(name) kMeta.name,
template __global__ void
tkv_rows_matmul_meta_kernel<TKV_ROWS_MM_META_FIELDS(TKV_ROWS_MM_META_ARG) TKV_AUX_META_END>();
#undef TKV_ROWS_MM_META_ARG

// Taking the kernels' addresses instantiates them, as the in-process launch does.
[[maybe_unused]] static const void* const tkv_rows_matmul_kernel_table[] = {
    (const void*)tkv_rows_matmul_kernel<__nv_bfloat16, 1>,
    (const void*)tkv_rows_matmul_kernel<__half, 1>,
    (const void*)tkv_rows_matmul_kernel<__nv_bfloat16, 2>,
    (const void*)tkv_rows_matmul_kernel<__half, 2>,
    (const void*)tkv_rel_logits_kernel};
#else
void tkv_rows_matmul_inproc(TkvRowsMmMeta* m, const void** k)
{
    *m = TkvRowsMmMeta{TKV_AUX_META_ABI, kCols, kThreads};
    k[kRowsMmBf16] = (const void*)tkv_rows_matmul_kernel<__nv_bfloat16, 1>;
    k[kRowsMmFp16] = (const void*)tkv_rows_matmul_kernel<__half, 1>;
    k[kRowsMmBf16x2] = (const void*)tkv_rows_matmul_kernel<__nv_bfloat16, 2>;
    k[kRowsMmFp16x2] = (const void*)tkv_rows_matmul_kernel<__half, 2>;
    k[kRelLogits] = (const void*)tkv_rel_logits_kernel;
}
#endif
