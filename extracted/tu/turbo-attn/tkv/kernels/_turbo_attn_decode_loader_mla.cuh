// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// MlaDecodeLoader — SMEM-fill Loader for ONE shared latent held in OUR
// codec, for the unified split-K decode kernel.
//
// Two independent axes place it (see `_turbo_attn_decode_loader_common.cuh`).
// GEOMETRY: one latent per token that is both key and value and is shared
// by every Q head, beside a RoPE tail that scores but never accumulates.
// CODEC: the trained-quant centroid table, staged per CTA — the contract
// TkvDecodeLoader keeps for per-head K and V, over a latent instead.
// BypassLatentMqaDecodeLoader is this geometry under the model's own bytes.
//
// Slot layout (one shared KV entry per token, no kv_head axis):
//   [k_packed_off .. +k_packed_dim)  packed NoPE indices at K_BW bits
//   [k_norm_off   .. +2)             NoPE norm, bf16
//   [rope_off     .. +2*D_R)         RoPE tail, bf16
//
// Two policy flags drive the kernel body:
//   v_aliases_k  — V IS the dequantised NoPE tile; the kernel allocates
//                  one K/V tile and points v_smem at it.
//   score tail   — the RoPE tile contributes to Q.K scores only, never
//                  to the V accumulation. The kernel stages it in a
//                  separate SMEM region of per-lane width VEC_R
//                  (TQ_VEC_SIZE_R) and adds its dot into the score.
//
// The attention scale is applied to Q in-kernel via `apply_q_scale`
// (sibling Loaders define it as a no-op) because Q arrives raw.

#pragma once

#include "_turbo_attn_decode_loader_common.cuh"


struct MlaDecodeLoader {
    // Dequant is fp32 (centroid * norm) and narrows to bf16 at STS. The
    // RoPE tail is bf16 in the slot already.
    using SmemDtype = __nv_bfloat16;

    // V is the K tile; the kernel allocates one tile and aliases.
    static constexpr bool v_aliases_k = true;

    // The packed NoPE slice starts at a slot offset that is only 2-byte
    // aligned at sub-byte widths, so the raw-container typed load the
    // prefetch pipeline issues would fault.
    static constexpr bool has_raw_prefetch = false;
    template <int K_BW, int V_BW, int VEC>
    __device__ __host__ static constexpr bool raw_prefetch_ok() { return false; }

    // Per-token online softmax.
    static constexpr bool tile_softmax = false;

    struct LoaderTensors {
        const float* k_centroids;  // (1<<K_BW,) fp32
        int k_packed_off;
        int k_norm_off;
        int rope_off;
        int k_packed_dim;  // bytes per token — NoPE packed slice
        // Softmax scale, folded into Q in the kernel prologue.
        float q_scale;
        // Bytes of the slab from `cache`: bounds the tensor-core body's
        // 16-byte row copies, which round each slot out to 16 bytes.
        int64_t cache_bytes;
#if TQ_WINDOW_SPAN
        // [num_seqs, 2] int32 (offset, count): the verify-window positions
        // this rank holds (tq_window_span in _turbo_attn_decode.cu). Only a
        // TQ_WINDOW_SPAN build carries it, so every other build's kernels
        // keep their parameter list and their code.
        const int32_t* window_span;
#endif
    };

    template <int K_BW, int V_BW>
    __device__ __host__ static constexpr int codec_smem_floats() {
        return (1 << K_BW);
    }

    template <int K_BW, int V_BW>
    __device__ __forceinline__ static void load_codec_smem(
        float* codec_smem, const LoaderTensors& lt, int tid, int block_size)
    {
        constexpr int N_K_CENT = (1 << K_BW);
        #pragma unroll 1
        for (int i = tid; i < N_K_CENT; i += block_size) {
            codec_smem[i] = lt.k_centroids[i];
        }
    }

    // Q arrives raw, so the prologue folds the softmax scale off
    // LoaderTensors::q_scale.
    static constexpr bool folds_q_scale = true;

    template <int VEC>
    __device__ __forceinline__ static void apply_q_scale(
        float (&q_reg)[VEC], const LoaderTensors& lt)
    {
        #pragma unroll
        for (int i = 0; i < VEC; ++i) q_reg[i] *= lt.q_scale;
    }

    // Stage one token: dequantised NoPE into the K(=V) tile row, RoPE
    // tail into the score-tail row. Thread tx owns lane slice VEC_V of
    // the former and VEC_R of the latter.
    template <int K_BW, int VEC_V, int VEC_R, int D_R>
    __device__ __forceinline__ static void fill_k_smem(
        SmemDtype* k_smem_row, SmemDtype* r_smem_row, int tx,
        const uint8_t* __restrict__ cache,
        int pidx, int64_t page_stride, int entry, int64_t token_stride,
        const float* codec_smem, const LoaderTensors& lt)
    {
        const uint8_t* slot_base =
            cache + tq_slot_offset(pidx, page_stride, entry, token_stride);
        float nm = __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(
            slot_base + lt.k_norm_off));

        // Byte-wise unpack: the slot's packed slice is not 4-byte aligned
        // at sub-byte widths, so a wider reinterpret would fault.
        float vals[VEC_V];
        tq_unpack_scalar_vec<K_BW, VEC_V>(
            vals, slot_base + lt.k_packed_off, tx * VEC_V, codec_smem, nm);
        __nv_bfloat16 local[VEC_V];
        #pragma unroll
        for (int i = 0; i < VEC_V; ++i) local[i] = __float2bfloat16(vals[i]);
        tq_store_smem_elem_row<VEC_V>(k_smem_row, tx, local);

        tq_stage_bf16_tail<VEC_R, D_R>(
            r_smem_row, tx,
            reinterpret_cast<const __nv_bfloat16*>(slot_base + lt.rope_off));
    }

    // Stage one token for the tensor-core body: the row in DIM order, NoPE
    // then the tail zero-padded to VEC_R * 32, from the slot at `slot`
    // (the raw bytes the body copied into SMEM). Same values as
    // fill_k_smem; the mma addresses dims by position, so the tile carries
    // no lane-plane permutation. Lane tx takes 8-dim groups at
    // 256 * plane + 8 * tx, so each warp STS covers 512 contiguous bytes.
    template <int K_BW, int VEC_V, int VEC_R, int D_R>
    __device__ __forceinline__ static void stage_row_natural(
        SmemDtype* row, int tx, const uint8_t* slot,
        const float* codec_smem, const LoaderTensors& lt)
    {
        constexpr int G = VEC_V < 8 ? VEC_V : 8;
        const float nm = __bfloat162float(
            *reinterpret_cast<const __nv_bfloat16*>(slot + lt.k_norm_off));
        #pragma unroll
        for (int pl = 0; pl < VEC_V / G; ++pl) {
            const int d0 = pl * (G * 32) + tx * G;
            float vals[G];
            tq_unpack_scalar_vec<K_BW, G>(vals, slot + lt.k_packed_off, d0, codec_smem, nm);
            __nv_bfloat16 local[G];
            #pragma unroll
            for (int i = 0; i < G; ++i) local[i] = __float2bfloat16(vals[i]);
            tq_copy_elem_vec<G>(row + d0, local);
        }
        if constexpr (VEC_R > 0) {
            tq_stage_bf16_tail<VEC_R, D_R>(
                row + VEC_V * 32, tx,
                reinterpret_cast<const __nv_bfloat16*>(slot + lt.rope_off));
        }
    }
};
