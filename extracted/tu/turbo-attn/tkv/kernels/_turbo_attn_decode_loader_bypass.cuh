// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// BypassDecodeLoader — raw 16-bit SMEM-fill Loader for the split-K
// decode kernel.
//
// Two independent axes place it (see `_turbo_attn_decode_loader_common.cuh`).
// GEOMETRY: per-head K and V, two packed slices, two SMEM tiles — the
// shape TkvDecodeLoader reads. CODEC: bypass. The cache holds the model's
// own bytes, so nothing here decodes: no centroid table, no calibration.
// BypassLatentMqaDecodeLoader is the same passthrough over one shared
// latent.
//
// The point: an apples-to-apples baseline where TKV's mainloop +
// scheduler + softmax + epilogue stays identical and ONLY the per-
// token SMEM-fill body changes. A user with a raw paged KV slab who
// wants to A/B against the codec can just swap loaders.
//
// TEMPLATED ON THE ELEMENT TYPE. The slab holds the MODEL's own bytes,
// and a paged slab carries no dtype tag — so for bf16 and fp16, which
// are the same width, the element type is something only the caller
// knows. Pinning it in the Loader would mean an fp16 model's K/V read
// back as bf16: the same bytes under a different exponent field, so
// plausible wrong numbers with nothing to assert on. `Elem` is therefore
// a parameter, `BypassDecodeLoader` is the alias the compiled arm
// selects through `TQ_IO_FP16`, and the host wrapper checks the tensors
// it is handed against it.
//
// SMEM fast path
// --------------
// `using SmemDtype = Elem;` — the source is already in the kernel's I/O
// dtype, so the SMEM tile keeps it. Lossless w.r.t. the source (no fp32
// round-trip and clip), and the SMEM tile is half the size of the TKV
// path, which stages fp32 to avoid the centroid-tail clip. The QK /
// softmax / V·acc math still runs in fp32 in registers — only the
// per-tile SMEM dtype changes. The `tq_load_smem_vec` overloads in
// `_turbo_attn_decode_core.cuh` do the convert on the LDS path, one per
// element type.
//
// LoaderTensors
// -------------
// Bypass keeps the same packed-KV cache layout as TKV: per-token
// `(k_bytes | v_bytes)` slot in a `(NB, BS, total_bytes)` cache. The
// bytes are `Elem` head_dim values (no codec). The Loader carries the
// per-token byte offsets + per-(token,kv_head) byte stride so the
// cache layout is honored bit-identically with TKV's slot geometry.

#pragma once

#include "_turbo_attn_decode_loader_common.cuh"

#ifndef TQ_LOGICAL_HEAD_DIM
#define TQ_LOGICAL_HEAD_DIM (TQ_VEC_SIZE * 32)
#endif


template <typename Elem>
struct BypassDecodeLoaderT {
    // SMEM tile element type. The source's own — no fp32 round-trip
    // needed. Halves SMEM use vs the TKV path (which uses fp32 to avoid
    // the centroid-tail clip).
    using SmemDtype = Elem;

    // No register-prefetch fast path — the bypass fill is a plain 16-bit
    // copy (no dequant work to overlap); the kernel's TQ_PREFETCH
    // branch constexpr-falls back to the direct staging loop.
    static constexpr bool has_raw_prefetch = false;
    template <int K_BW, int V_BW, int VEC>
    __device__ __host__ static constexpr bool raw_prefetch_ok() { return false; }

    // Per-token online softmax. This arm reads a raw 16-bit slab and runs
    // at the DRAM read roofline, so trading softmax ALU for a live tile
    // mask buys nothing and costs registers. See tile_softmax on
    // TkvDecodeLoader for the codec arm, which is ALU-bound.
    static constexpr bool tile_softmax = false;

    // K and V are distinct byte slices; the kernel stages two tiles.
    static constexpr bool v_aliases_k = false;

    // Per-CTA inputs that are stable across the per-tile loop.
    struct LoaderTensors {
        // Per-token byte offsets within the slot.
        int k_off;     // offset to start of K bytes (bf16)
        int v_off;     // offset to start of V bytes (bf16)
        // Per-(token, kv_head) byte stride. For a raw 16-bit head_dim D:
        //   k_dim_bytes = D * sizeof(Elem) = 2*D
        // Same for V (same head_dim assumed).
        int k_dim_bytes;
        int v_dim_bytes;
        float q_scale;
    };

    // Fold the softmax scale into Q in registers (1.0f when the caller already scaled Q).
    static constexpr bool folds_q_scale = true;

    template <int VEC>
    __device__ __forceinline__ static void apply_q_scale(
        float (&q_reg)[VEC], const LoaderTensors& lt)
    {
        if (lt.q_scale != 1.0f) {
            #pragma unroll
            for (int i = 0; i < VEC; ++i) q_reg[i] *= lt.q_scale;
        }
    }

    // No codec metadata — bypass has no centroids / no LUT.
    template <int K_BW, int V_BW>
    __device__ __host__ static constexpr int codec_smem_floats() {
        // Allocate 1 word so the kernel's `codec_smem` pointer is well-
        // defined even when unused. The compiler hoists the load+store
        // away because the body never reads it. Cheaper than threading
        // an `if constexpr (codec_smem_floats > 0)` guard through every
        // call site.
        return 1;
    }

    template <int K_BW, int V_BW>
    __device__ __forceinline__ static void load_codec_smem(
        float* /*codec_smem*/, const LoaderTensors& /*lt*/,
        int /*tid*/, int /*block_size*/)
    {
        // No-op. K_BW / V_BW are template parameters of the kernel
        // (so the body inlines per (K_BW, V_BW) constexpr), but the
        // bypass loader doesn't depend on them — the source is raw
        // 16-bit, no per-bit-width unpack.
    }

    // Combined K+V SMEM-tile fill for one (token, kv_head). Reads the
    // source bytes from gmem and writes them straight into SMEM
    // (no decode). The staging keeps `tq_dequant_kv_pair`'s thread-tx
    // layout so the smem stride is identical between Loaders.
    template <int K_BW, int V_BW, int VEC>
    __device__ __forceinline__ static void fill_kv_smem_pair(
        SmemDtype* k_smem_row, SmemDtype* v_smem_row, int tx,
        const uint8_t* __restrict__ cache,
        int pidx, int64_t page_stride, int entry, int64_t token_stride,
        int kv_head_idx, int head_dim,
        const float* /*codec_smem*/, const LoaderTensors& lt)
    {
        const uint8_t* token_base =
            cache + tq_slot_offset(pidx, page_stride, entry, token_stride);
        const Elem* k_src = reinterpret_cast<const Elem*>(
            token_base + lt.k_off + kv_head_idx * lt.k_dim_bytes);
        const Elem* v_src = reinterpret_cast<const Elem*>(
            token_base + lt.v_off + kv_head_idx * lt.v_dim_bytes);
        tq_stage_elem_slice<VEC>(k_smem_row, tx, k_src, head_dim);
        tq_stage_elem_slice<VEC>(v_smem_row, tx, v_src, head_dim);
    }
};

// The arm this translation unit compiles. `TQ_IO_FP16` is the ONE place
// the element type is decided; the Python dispatch sets it from the KV
// slab's dtype and the host wrapper refuses a tensor that disagrees.
using BypassDecodeLoader = BypassDecodeLoaderT<TqIoDtype>;
