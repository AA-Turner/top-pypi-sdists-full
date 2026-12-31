// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// y[t, h, :] = x[t, h, :] @ w (one matrix, or one per head): the codec's basis
// changes of Q, fresh K/V and the attention output, whose gate it can apply.
//
// A CTA stages its rows of x in shared memory before it writes any, so y may be
// x when it holds every column. A warp owns 64 columns of y as eight interleaved
// m16n8 tiles: a lane's 16-byte load of the matrix feeds all eight, and its share
// of a row of y is one 16-byte store.
//
// The sum over the keys is cut in tkv_rows_mm_parts equal spans, a warp a span, added in order. The short forms
// (tkv_rows_matmul_kernel) cut it alike, so a row's bits are the same from any of them; the long form
// (tkv_rows_matmul_long_kernel) cuts it in fewer. rows_matmul_form (_tkv_aux_host.h) chooses.
//
// Built two ways, like _cuda_prefill_split_combine.cu: device-only for the
// launch pipeline, and in process as that build's reference.
#include <cuda_bf16.h>
#include <cuda_fp16.h>
#include <cuda_runtime.h>

#include <type_traits>

#include "_tkv_aux_meta.h"
#include "_tkv_pdl.cuh"
#include "_turbo_attn_mma_core.cuh"

namespace {

constexpr int kThreads = TKV_ROWS_MM_THREADS;
constexpr int kCols = TKV_ROWS_MM_COLS;

__device__ __forceinline__ __half narrow(float v, __half) { return __float2half(v); }
__device__ __forceinline__ __nv_bfloat16 narrow(float v, __nv_bfloat16)
{
    return __float2bfloat16(v);
}

__device__ __forceinline__ float widen(__half v) { return __half2float(v); }
__device__ __forceinline__ float widen(__nv_bfloat16 v) { return __bfloat162float(v); }

// This lane's share of a row of y: kTiles neighbouring columns, one of each interleaved tile, of rows t0 + g
// and t0 + g + 8, from the sums of its mmas.
template <typename T, int kTiles>
__device__ __forceinline__ void store_rows(
    const float (&acc)[kTiles][4], T* y, const T* gate, int t0, int g, int n0, int q, int tokens,
    int n_dim, int64_t y_tok, int64_t gate_tok)
{
    using Word = std::conditional_t<kTiles == 8, uint4, uint2>;
#pragma unroll
    for (int i = 0; i < 4; ++i) {
        const int t = t0 + g + 8 * (i >> 1), n = n0 + kTiles * (q + (i & 1));
        if (t >= tokens || n >= n_dim) continue;
        __align__(16) T out[kTiles];
        if (gate != nullptr) {
            // The decode reduce's own gate (tq_splitk_reduce_rot_kernel), op for op.
            __align__(16) T gv[kTiles];
            *reinterpret_cast<Word*>(gv) = *reinterpret_cast<const Word*>(gate + t * gate_tok + n);
#pragma unroll
            for (int j = 0; j < kTiles; ++j)
                out[j] = narrow(acc[j][i] / (1.0f + __expf(-widen(gv[j]))), T{});
        } else {
#pragma unroll
            for (int j = 0; j < kTiles; ++j) out[j] = narrow(acc[j][i], T{});
        }
        *reinterpret_cast<Word*>(y + t * y_tok + n) = *reinterpret_cast<const Word*>(out);
    }
}

// The b fragments of kTiles interleaved tiles for eight keys, from this lane's words of two of them.
template <int kTiles, typename Word>
__device__ __forceinline__ void pair_words(uint32_t (&bt)[kTiles][2], int half, const Word& e, const Word& o)
{
    const uint32_t* const ew = reinterpret_cast<const uint32_t*>(&e);
    const uint32_t* const ow = reinterpret_cast<const uint32_t*>(&o);
#pragma unroll
    for (int i = 0; i < kTiles / 2; ++i) {
        bt[2 * i][half] = (ew[i] & 0xffffu) | (ow[i] << 16);
        bt[2 * i + 1][half] = (ew[i] >> 16) | (ow[i] & 0xffff0000u);
    }
}

// A CTA stages 16 kSets rows, and a warp multiplies them all by kTiles x 8 columns over its span of the keys.
// One set: the matrix is read in as many places at once as there are rows. Two read it half as often.
template <typename T, int kTiles, int kSets>
__global__ __launch_bounds__(kThreads) void tkv_rows_matmul_kernel(
    const T* x, const T* w, T* y, const int tokens, const int k_dim, const int n_dim,
    // Strides in elements; w_head is 0 for one matrix shared by the heads.
    const int64_t x_tok, const int64_t x_head, const int64_t w_head, const int64_t y_tok,
    const int64_t y_head,
    // Null, or one bf16/fp16 gate per output: y = (x @ w) * sigmoid(gate), rounded once.
    const T* gate, const int64_t gate_tok, const int64_t gate_head)
{
    using Word = std::conditional_t<kTiles == 8, uint4, uint2>;
    constexpr int kRows = 16 * kSets;
    // Matrix chunks (16 keys) loaded ahead of the mmas, as the accumulators leave registers.
    constexpr int kAhead = kSets == 1 ? 4 : 2;
    extern __shared__ __align__(16) char smem[];
    T* const rows = reinterpret_cast<T*>(smem);
    // Block x walks the tokens, so neighbouring CTAs read one head's matrix.
    const int head = blockIdx.y;
    const int t0 = blockIdx.x * kRows;
    const int lane = threadIdx.x & 31, warp = threadIdx.x >> 5;
    const int g = lane >> 2, q = 2 * (lane & 3);
    const int parts = tkv_rows_mm_parts(k_dim, n_dim, false);
    const int span = k_dim / parts, part = warp % parts;
    // Block z walks the columns when a CTA does not hold them all.
    const int n0 = (blockIdx.z * (blockDim.x / 32 / parts) + warp / parts) * (8 * kTiles);
    // This lane's columns of the matrix, one of each tile's column g.
    const int col = n0 + kTiles * g;
    const bool in = col < n_dim;
    const T* const wh = w + head * w_head + (in ? col : 0);
    const int k_begin = part * span, k_end = k_begin + span;

    Word b[kAhead][2][2];
    const auto load = [&](const int k0) {
#pragma unroll
        for (int c = 0; c < kAhead; ++c)
#pragma unroll
            for (int half = 0; half < 2; ++half)
#pragma unroll
                for (int odd = 0; odd < 2; ++odd) {
                    const int k = k0 + 16 * c + 8 * half + q + odd;
                    b[c][half][odd] =
                        in && k < k_end ? *reinterpret_cast<const Word*>(wh + (int64_t)k * n_dim) : Word{};
                }
    };

    tkv_pdl_wait();
    load(k_begin);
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

    float acc[kSets][kTiles][4];
#pragma unroll
    for (int s = 0; s < kSets; ++s)
#pragma unroll
        for (int j = 0; j < kTiles; ++j)
#pragma unroll
            for (int i = 0; i < 4; ++i) acc[s][j][i] = 0.0f;

    for (int k0 = k_begin; k0 < k_end; k0 += 16 * kAhead) {
        if (k0 != k_begin) load(k0);
#pragma unroll
        for (int c = 0; c < kAhead; ++c) {
            const int k = k0 + 16 * c;
            if (k >= k_end) break;
            uint32_t bt[kTiles][2];
            pair_words<kTiles>(bt, 0, b[c][0][0], b[c][0][1]);
            pair_words<kTiles>(bt, 1, b[c][1][0], b[c][1][1]);
#pragma unroll
            for (int s = 0; s < kSets; ++s) {
                const uint32_t* const row =
                    reinterpret_cast<const uint32_t*>(rows + (16 * s + g) * k_dim + k + q);
                const uint32_t a0 = row[0], a1 = row[4 * k_dim], a2 = row[4], a3 = row[4 * k_dim + 4];
#pragma unroll
                for (int j = 0; j < kTiles; ++j)
                    tq_mma::mma_t<T>(acc[s][j], a0, a1, a2, a3, bt[j][0], bt[j][1]);
            }
        }
    }

    if (parts > 1) {
        // The staged rows are spent: the later spans' sums take their place, and are added in order.
        __syncthreads();
        float4* const sums = reinterpret_cast<float4*>(smem) + lane;
        const int slot = warp / parts * (parts - 1);
        if (part > 0)
#pragma unroll
            for (int j = 0; j < kSets * kTiles; ++j) {
                const float* const v = acc[j / kTiles][j % kTiles];
                sums[((slot + part - 1) * kSets * kTiles + j) * 32] = make_float4(v[0], v[1], v[2], v[3]);
            }
        __syncthreads();
        if (part == 0)
            for (int p = 0; p < parts - 1; ++p)
#pragma unroll
                for (int j = 0; j < kSets * kTiles; ++j) {
                    const float4 v = sums[((slot + p) * kSets * kTiles + j) * 32];
                    float* const to = acc[j / kTiles][j % kTiles];
                    to[0] += v.x;
                    to[1] += v.y;
                    to[2] += v.z;
                    to[3] += v.w;
                }
    }
    if (part == 0)
#pragma unroll
        for (int s = 0; s < kSets; ++s)
            store_rows<T, kTiles>(acc[s], y + head * y_head, gate != nullptr ? gate + head * gate_head : nullptr,
                                  t0 + 16 * s, g, n0, q, tokens, n_dim, y_tok, gate_tok);
    tkv_pdl_launch_dependents();
}

// The long form: 32 rows a CTA by every column, 64 a warp. A step whose CTAs fill the card waits on the matrix, which
// this reads once for 32 rows; its first load follows the staging, whose registers it would otherwise hold.
// With one row set it is the launch of a short step in place, where every CTA holds every column anyway.
template <typename T, int kSets>
__global__ __launch_bounds__(kThreads / 2) void tkv_rows_matmul_long_kernel(
    const T* x, const T* w, T* y, const int tokens, const int k_dim, const int n_dim,
    // Strides in elements; w_head is 0 for one matrix shared by the heads.
    const int64_t x_tok, const int64_t x_head, const int64_t w_head, const int64_t y_tok,
    const int64_t y_head,
    // Null, or one bf16/fp16 gate per output: y = (x @ w) * sigmoid(gate), rounded once.
    const T* gate, const int64_t gate_tok, const int64_t gate_head)
{
    constexpr int kTiles = kCols / 8, kRows = 16 * kSets;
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
    const int parts = tkv_rows_mm_parts(k_dim, n_dim, true);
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
    (const void*)tkv_rows_matmul_kernel<__nv_bfloat16, 8, 1>,
    (const void*)tkv_rows_matmul_kernel<__half, 8, 1>,
    (const void*)tkv_rows_matmul_kernel<__nv_bfloat16, 4, 1>,
    (const void*)tkv_rows_matmul_kernel<__half, 4, 1>,
    (const void*)tkv_rows_matmul_kernel<__nv_bfloat16, 4, 2>,
    (const void*)tkv_rows_matmul_kernel<__half, 4, 2>,
    (const void*)tkv_rows_matmul_long_kernel<__nv_bfloat16, 2>,
    (const void*)tkv_rows_matmul_long_kernel<__half, 2>,
    (const void*)tkv_rows_matmul_long_kernel<__nv_bfloat16, 1>,
    (const void*)tkv_rows_matmul_long_kernel<__half, 1>,
    (const void*)tkv_rel_logits_kernel};
#else
void tkv_rows_matmul_inproc(TkvRowsMmMeta* m, const void** k)
{
    *m = TkvRowsMmMeta{TKV_AUX_META_ABI, kCols, kThreads};
    k[kRowsMmBf16] = (const void*)tkv_rows_matmul_kernel<__nv_bfloat16, 8, 1>;
    k[kRowsMmFp16] = (const void*)tkv_rows_matmul_kernel<__half, 8, 1>;
    k[kRowsMmBf16Few] = (const void*)tkv_rows_matmul_kernel<__nv_bfloat16, 4, 1>;
    k[kRowsMmFp16Few] = (const void*)tkv_rows_matmul_kernel<__half, 4, 1>;
    k[kRowsMmBf16Some] = (const void*)tkv_rows_matmul_kernel<__nv_bfloat16, 4, 2>;
    k[kRowsMmFp16Some] = (const void*)tkv_rows_matmul_kernel<__half, 4, 2>;
    k[kRowsMmBf16Many] = (const void*)tkv_rows_matmul_long_kernel<__nv_bfloat16, 2>;
    k[kRowsMmFp16Many] = (const void*)tkv_rows_matmul_long_kernel<__half, 2>;
    k[kRowsMmBf16Still] = (const void*)tkv_rows_matmul_long_kernel<__nv_bfloat16, 1>;
    k[kRowsMmFp16Still] = (const void*)tkv_rows_matmul_long_kernel<__half, 1>;
    k[kRelLogits] = (const void*)tkv_rel_logits_kernel;
}
#endif
