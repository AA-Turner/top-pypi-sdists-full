// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// ════════════════════════════════════════════════════════════════════
// Prefill split-KV combine (phase 2).
//
// The Turbo CuTeDSL prefill mainloop, launched with num_splits > 1, gives
// each CTA a 1/num_splits slice of a row's KV range and has it write an
// fp32 PARTIAL pair:
//
//   o_accum   : (num_splits, total_q, num_qo_heads, head_dim)  fp32
//   lse_accum : (num_splits, total_q, num_qo_heads)            fp32
//
// ``o_accum[s]`` is already divided by split s's own softmax
// denominator and ``lse_accum[s]`` is that split's natural-log
// log-sum-exp (-inf when the split owned no KV blocks). This kernel
// merges them into the model's bf16 output:
//
//   m       = max_s lse[s]
//   w_s     = exp(lse[s] - m)
//   out     = (sum_s w_s * o[s]) / (sum_s w_s)
//   lse_out = m + log(sum_s w_s)
//
// which is the identity that makes split attention exact: the weights
// restore each split's denominator and renormalise by the global one.
// Every row with m == -inf (no split saw any KV) writes zeros, matching
// the all-masked convention of the single-CTA path.
//
// A learnable sink is one more split of the row, with o = 0 and the sink's
// logit for its LSE: it adds to the denominator and nothing to the numerator,
// so it is read from the sink itself and has no partial.
//
// D-SPLIT CONTRACT (what this kernel assumes about the partial layout).
// At padded head_dim >= 512 the mainloop computes O in ``o_dsplit``
// disjoint column passes (Route 1, TurboAttnCute._resolve_o_dsplit).
// Each pass stores its own ABSOLUTE column range of the SAME
// (split, token, head) row of ``o_accum``, and ``lse_accum`` -- which is
// per (split, token, head) and NEVER per column half -- is stored by
// pass 0 alone. This kernel therefore needs no notion of the D split: it
// merges each ``d`` independently under one per-row weight, so a row is
// complete once every pass has run and a column-offset write is
// transparent here. Any future change to the partial layout must keep
// all three of: ``o_accum`` is FULL head_dim wide (TORCH_CHECKed below
// against ``out``), the mainloop's column indices are absolute, and
// ``lse_accum`` is written exactly once per (split, token, head).
//
// One CTA per (token, qo_head). The row's LSEs are staged in shared memory
// once, one thread reduces them in split order (the same order, so the same
// rounding, as a per-thread re-derivation) and compacts the finite splits'
// weights, and the threads then stride the head dim with each column's
// partial loads issued ahead of its FMA chain. A verify-sized combine is a
// grid of a few hundred CTAs whose time is the latency of that chain: a
// per-thread walk over the global LSE stream, then a dependent load per
// split, left the chain uncovered.
//
// CONSUMING THE PARTIALS (``consume``). The partials are fp32 scratch that
// is dead once merged: the mainloop wrote them into L2 moments ago, so they
// sit there as DIRTY lines, and whichever kernel next streams enough data
// through L2 to evict them pays their write-back to DRAM: in a served verify
// step, the MLP's first weight-streaming GEMM. Under ``consume`` each warp,
// once its last read of a 128-byte line is
// done, invalidates the line with ``discard.global.L2`` (sm_80+, every arch
// this repo builds), which drops it from L2 without a write-back. It costs
// one fire-and-forget instruction per line, issued by lanes that are idle at
// that point anyway. Nothing reads a discarded line before it is written
// again, for two reasons. Each (split, token, head) row is read by exactly
// one CTA, and inside that CTA each line is read only by the warp that
// discards it. And a later read happens only after the next mainloop has
// rewritten the row: the combine reads a split's row only when its LSE is
// finite, and every launch resets the LSEs to -inf (split_scratch.py,
// get_split_scratch). The host enables it only when every line of every row
// lies wholly inside that row: contiguous partials, a 128-byte-aligned base
// and head_dim % 32 == 0. A caller that reads ``o_accum`` again after the
// combine, as tests comparing builds on one input do, leaves it off.
// ════════════════════════════════════════════════════════════════════

// c10/cuda/CUDAStream.h, not ATen/cuda/CUDAContext.h: the only thing
// needed from the CUDA context here is the current stream, and
// CUDAContext.h reaches it through CUDAContextLight.h, which includes
// cusparse.h / cusolverDn.h / cublas_v2.h to declare the handle
// accessors. Those are CUDA math-library headers, and a CUDA install
// that ships nvcc without them (the pip-wheel toolkits several base
// images use) then cannot compile this kernel at all — for handles it
// never touches. Every other kernel in tkv/kernels takes the light
// include; this one is held to the same rule by
// tests/test_kernel_includes.py.
//
// Built two ways (tkv/kernels/_devmod.py): device-only (-DTQ_DEVICE_ONLY, no
// torch) into a fatbin the once-per-torch launch pipeline (_tkv_aux_host.h,
// _tkv_aux_adapter.cpp) loads, and in process, where the same pipeline
// launches this kernel's host stub as the device-only build's reference
// (tests/kernels/test_aux_devmod_sass.py).
#include <cuda_bf16.h>
#include <cuda_runtime.h>
#include "_tkv_pdl.cuh"
#include <math_constants.h>

#include "_tkv_aux_meta.h"

#ifndef TQ_COMBINE_THREADS
#  define TQ_COMBINE_THREADS 128
#endif

namespace {

constexpr int kThreads = TQ_COMBINE_THREADS;
constexpr int kConsume = 1, kFold = 2;

// Loads of one column issued ahead of its FMA chain. The chain itself stays
// one fmaf per finite split in split order, so unrolling changes when the
// operands arrive, never the arithmetic.
constexpr int kUnroll = 8;

// N consecutive splits of one column into ``acc``: their loads first, then
// their FMAs in split order. A split that owned no blocks contributes
// exactly nothing: its load is predicated off (its O row is never read) and
// its FMA skipped, which also keeps exp(-inf - m) out of the sum.
template <int N>
__device__ __forceinline__ float fma_splits(float acc, const float* __restrict__ o_base,
                                            const float* lse_s, int s, float m,
                                            long long o_stride_split, int d) {
    float v[N];
#pragma unroll
    for (int u = 0; u < N; ++u) {
        v[u] = isfinite(lse_s[s + u]) ? o_base[(long long)(s + u) * o_stride_split + d] : 0.0f;
    }
#pragma unroll
    for (int u = 0; u < N; ++u) {
        const float l = lse_s[s + u];
        if (isfinite(l)) acc = fmaf(__expf(l - m), v[u], acc);
    }
    return acc;
}

__global__ __launch_bounds__(kThreads) void tq_prefill_split_combine_kernel(
    const float* __restrict__ o_accum,    // (S, T, H, D)
    const float* __restrict__ lse_accum,  // (S, T, H)
    void* out,                            // (T, H, D): bf16, or fp32 under kFold
    float* __restrict__ lse_out,          // (T, H) or nullptr
    const int num_splits,
    const int num_tokens,
    const int num_heads,
    const int head_dim,
    // Strides in ELEMENTS.
    const long long o_stride_split,
    const long long o_stride_tok,
    const long long o_stride_head,
    const long long lse_stride_split,
    const long long lse_stride_tok,
    const long long lse_stride_head,
    const long long out_stride_tok,
    const long long out_stride_head,
    const long long lse_out_stride_tok,
    const long long lse_out_stride_head,
    // kConsume: discard each consumed o_accum line from L2 (see the header).
    // The host sets it only for a layout where every line lies in one row.
    // kFold: the output is a partial again, which may be split 0 itself: a row's
    // LSEs are read before one is written, and a column before it is written.
    const int mode,
    // The sink's logits, or null; strides in elements, 0 across tokens for one
    // logit per head.
    const float* __restrict__ sink,
    const long long sink_stride_tok,
    const long long sink_stride_head)
{
    const bool consume = mode == kConsume, fold = mode == kFold;
    // Dynamic smem: the row's num_splits LSEs and a sink's behind them, padded
    // by the host to a whole number of float4s (_tkv_combine_emit.h): the
    // compiler's vector loads of the split tail read up to the next 16 bytes.
    extern __shared__ float lse_s[];

    const int flat = blockIdx.x;
    if (flat >= num_tokens * num_heads) return;
    const int head = flat % num_heads;
    const int tok  = flat / num_heads;

    const float* __restrict__ lse_base =
        lse_accum + (long long)tok * lse_stride_tok + (long long)head * lse_stride_head;

    tkv_pdl_wait();

    // ── Pass 1: the row's LSEs, read from global memory once per CTA. ──
    for (int s = threadIdx.x; s < num_splits; s += kThreads) {
        lse_s[s] = lse_base[(long long)s * lse_stride_split];
    }
    if (sink != nullptr && threadIdx.x == 0) {
        lse_s[num_splits] = sink[(long long)tok * sink_stride_tok + (long long)head * sink_stride_head];
    }
    __syncthreads();

    // ── Pass 2: global max and the weight sum from shared memory. The sum
    // runs per thread in split order, so its rounding is the same as ever.
    // `live` ends past the last finite split: a pooled launch's arena holds
    // more partials than most rows' sequences took, and the -inf tail past
    // them adds nothing to either reduction below.
    // Both are order-free (a max), so each warp folds them lane-parallel
    // rather than walking the whole row serially per thread.
    float m = -CUDART_INF_F;
    int live = 0;
    for (int s = threadIdx.x & 31; s < num_splits; s += 32) {
        m = fmaxf(m, lse_s[s]);
        if (isfinite(lse_s[s])) live = s + 1;
    }
#pragma unroll
    for (int o = 16; o > 0; o >>= 1) {
        m = fmaxf(m, __shfl_xor_sync(0xffffffffu, m, o));
        live = max(live, __shfl_xor_sync(0xffffffffu, live, o));
    }
    const float sink_lse = sink != nullptr ? lse_s[num_splits] : -CUDART_INF_F;
    m = fmaxf(m, sink_lse);
    const bool empty = !isfinite(m);

    float sum_w = 0.0f;
    if (!empty) {
        for (int s = 0; s < live; ++s) sum_w += __expf(lse_s[s] - m);
        if (sink != nullptr) sum_w += __expf(sink_lse - m);
    }
    // sum_w >= 1 whenever any split is finite (its own term is exp(0)),
    // so the reciprocal is safe on the non-empty branch.
    const float inv_sum = empty ? 0.0f : (1.0f / sum_w);

    if (lse_out != nullptr && threadIdx.x == 0) {
        lse_out[(long long)tok * lse_out_stride_tok +
                (long long)head * lse_out_stride_head] =
            empty ? -CUDART_INF_F : (m + __logf(sum_w));
    }

    const long long row_at = (long long)tok * out_stride_tok + (long long)head * out_stride_head;
    auto write = [&](int d, float x) {
        if (fold) static_cast<float*>(out)[row_at + d] = x;
        else static_cast<__nv_bfloat16*>(out)[row_at + d] = __float2bfloat16(x);
    };

    if (empty) {
        for (int d = threadIdx.x; d < head_dim; d += kThreads) {
            write(d, 0.0f);
        }
        tkv_pdl_launch_dependents();
        return;
    }

    const float* __restrict__ o_base =
        o_accum + (long long)tok * o_stride_tok + (long long)head * o_stride_head;

    // ── Pass 3: one column per thread, its splits' loads issued kUnroll
    // (then kUnroll / 2) at a time ahead of the FMAs that consume them.
    for (int d = threadIdx.x; d < head_dim; d += kThreads) {
        float acc = 0.0f;
        int s = 0;
        for (; s + kUnroll <= live; s += kUnroll) acc = fma_splits<kUnroll>(acc, o_base, lse_s, s, m, o_stride_split, d);
        if (s + kUnroll / 2 <= live) {
            acc = fma_splits<kUnroll / 2>(acc, o_base, lse_s, s, m, o_stride_split, d);
            s += kUnroll / 2;
        }
        for (; s < live; ++s) acc = fma_splits<1>(acc, o_base, lse_s, s, m, o_stride_split, d);
        write(d, acc * inv_sum);
        if (consume) {
            // The warp's 32 columns of every split are one 128-byte line per
            // split (head_dim % 32 == 0 keeps the trip count warp-uniform).
            // Every lane's loads of them were consumed above, and the warp
            // barrier orders those reads before any lane's discard. Lane l
            // then drops splits l, l + 32, ...: every split's line, including
            // a -inf split's, which no launch reads before rewriting it. Splits
            // past `live` were not written by this launch: nothing of theirs to drop.
            __syncwarp();
            const float* col = o_base + (d & ~31);
            for (int sl = threadIdx.x & 31; sl < live; sl += 32) {
                asm volatile("discard.global.L2 [%0], 128;" ::"l"(col + (long long)sl * o_stride_split)
                             : "memory");
            }
        }
    }
    tkv_pdl_launch_dependents();
}

}  // namespace

#ifdef TQ_DEVICE_ONLY
// The constants ride in the fatbin as the template arguments of this empty,
// never-launched kernel; the host reads them off its name.
template <int... V>
__global__ void tkv_split_combine_meta_kernel() {}
constexpr TkvCombineMeta kTkvCombineMeta{TKV_AUX_META_ABI, kThreads};
#define TKV_COMBINE_META_ARG(name) kTkvCombineMeta.name,
template __global__ void
tkv_split_combine_meta_kernel<TKV_COMBINE_META_FIELDS(TKV_COMBINE_META_ARG) TKV_AUX_META_END>();
#undef TKV_COMBINE_META_ARG

// Taking the kernel's address instantiates it, as the in-process launch does.
[[maybe_unused]] static const void* const tkv_split_combine_kernel_table[] = {
    (const void*)tq_prefill_split_combine_kernel};
#else
void tkv_split_combine_inproc(TkvCombineMeta* m, const void** k)
{
    *m = TkvCombineMeta{TKV_AUX_META_ABI, kThreads};
    k[0] = (const void*)tq_prefill_split_combine_kernel;
}
#endif
