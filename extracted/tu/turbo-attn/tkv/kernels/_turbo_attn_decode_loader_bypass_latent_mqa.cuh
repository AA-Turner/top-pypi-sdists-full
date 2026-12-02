// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// BypassLatentMqaDecodeLoader — SMEM-fill Loader for ONE shared latent held
// in the model's own quantized format, for the unified split-K decode kernel.
//
// Two independent axes place it (see `_turbo_attn_decode_loader_common.cuh`). GEOMETRY:
// one latent per token that is both key and value and is shared by every Q
// head — the shape MlaDecodeLoader reads. CODEC: bypass. The model quantized
// this KV inside its own trained forward and the cache holds what that round
// trip produced, so nothing here compresses: no centroid table, no
// calibration, codec_smem_floats() == 0 — the contract BypassDecodeLoader
// keeps for bf16, over a latent instead of per-head K and V.
//
// Slot layout (one shared latent per token, no kv_head axis):
//   [nope_off  .. +nope_dim)           FP8 E4M3 payload, one byte/channel
//   [scale_off .. +nope_dim>>gshift)   E8M0 group exponents, one byte each
//   [rope_off  .. +2*(D - nope_dim))   the remaining channels, bf16
//
// Dequant of channel c < nope_dim is
//   fp8_e4m3(byte[c]) * 2^(exp[c >> group_shift] - 127)
// and channels at or past nope_dim are copied through unscaled. E8M0 is a
// bare biased exponent — no sign, no mantissa — so the scale is built by
// shifting the raw byte into fp32's exponent field.
//
// Policy flags:
//   v_aliases_k  — the latent IS the value; K == V over the FULL width, so
//                  the kernel allocates one tile and points v_smem at it.
//   no score tail — both the score dot and the V accumulation span every
//                  channel, so this Loader compiles at TQ_VEC_SIZE_R == 0
//                  and fills through `fill_kv_smem_pair` like the
//                  GQA-family arms rather than MLA's `fill_k_smem`.
//
// The attention scale is applied to Q in-kernel via `apply_q_scale`
// because Q arrives raw — there is no codec rotation on this path.

#pragma once

#include <cuda_fp8.h>

#include "_turbo_attn_decode_loader_common.cuh"


// One E4M3 byte to fp32. Every E4M3 value — subnormals included — is
// exactly representable in fp16, so the two-step convert is lossless.
__device__ __forceinline__ float tq_fp8_e4m3_to_float(uint8_t b)
{
    return __half2float(
        __nv_cvt_fp8_to_halfraw(static_cast<__nv_fp8_storage_t>(b), __NV_E4M3));
}


// 2^(e - 127) from a raw E8M0 byte, as fp32 exponent bits. Exact for
// e in [1, 254], which is the whole range the encoder emits: the scale is
// 2^ceil(log2(amax / 448)) with amax floored away from zero, so neither the
// e == 0 (2^-127) nor the e == 255 (NaN) codepoint is reachable.
__device__ __forceinline__ float tq_e8m0_to_scale(uint8_t e)
{
    return __uint_as_float(static_cast<uint32_t>(e) << 23);
}


struct BypassLatentMqaDecodeLoader {
    // Dequant is fp32 (fp8 payload * power-of-two scale) and narrows to
    // bf16 at STS. The tail is bf16 in the slot already.
    using SmemDtype = __nv_bfloat16;

    // V is the K tile; the kernel allocates one tile and aliases.
    static constexpr bool v_aliases_k = true;

    // The payload and the exponents sit at slot offsets that carry no
    // alignment beyond the slot's own, so the raw-container typed load the
    // prefetch pipeline issues would fault.
    static constexpr bool has_raw_prefetch = false;
    template <int K_BW, int V_BW, int VEC>
    __device__ __host__ static constexpr bool raw_prefetch_ok() { return false; }

    // Per-token online softmax.
    static constexpr bool tile_softmax = false;

    struct LoaderTensors {
        int nope_off;     // byte offset of the FP8 payload
        int scale_off;    // byte offset of the E8M0 exponents
        int rope_off;     // byte offset of the bf16 tail
        int nope_dim;     // channels stored as FP8
        int group_shift;  // log2 of the channels one exponent covers
        // Softmax scale, folded into Q in the kernel prologue.
        float q_scale;
        // Bytes of the slab from `cache`: bounds the tensor-core body's
        // 16-byte row copies, which round each slot out to 16 bytes.
        int64_t cache_bytes;
    };

    // No centroid table and no per-token norm — the payload carries its own
    // group exponent, so nothing is staged per CTA.
    template <int K_BW, int V_BW>
    __device__ __host__ static constexpr int codec_smem_floats() { return 0; }

    template <int K_BW, int V_BW>
    __device__ __forceinline__ static void load_codec_smem(
        float* /*codec_smem*/, const LoaderTensors& /*lt*/,
        int /*tid*/, int /*block_size*/) {}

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

    // Stage one token's latent into the K(=V) tile row. `kv_head_idx` is
    // unused: one latent serves every Q head.
    //
    // Lane tx owns channels [tx*VEC, tx*VEC + VEC). The host contract is
    // that the exponent group divides evenly by VEC, and the layout already
    // requires nope_dim to be a whole number of groups, so a lane's slice
    // lies wholly inside one group AND wholly on one side of the
    // FP8/bf16 boundary — which is what lets the group exponent be read
    // once per lane and the two encodings never interleave within a slice.
    template <int K_BW, int V_BW, int VEC>
    __device__ __forceinline__ static void fill_kv_smem_pair(
        SmemDtype* k_smem_row, SmemDtype* /*v_smem_row*/, int tx,
        const uint8_t* __restrict__ cache,
        int pidx, int64_t page_stride, int entry, int64_t token_stride,
        int /*kv_head_idx*/, int /*head_dim*/,
        const float* /*codec_smem*/, const LoaderTensors& lt)
    {
        const uint8_t* slot_base =
            cache + tq_slot_offset(pidx, page_stride, entry, token_stride);
        const int d0 = tx * VEC;

        __nv_bfloat16 local[VEC];
        if (d0 < lt.nope_dim) {
            // Byte-wise payload read: the slot is only as aligned as
            // slot_bytes allows and `nope_off` is a runtime field, so a
            // wider reinterpret would fault rather than merely slow down.
            const uint8_t* pp = slot_base + lt.nope_off + d0;
            const float scale = tq_e8m0_to_scale(
                slot_base[lt.scale_off + (d0 >> lt.group_shift)]);
            #pragma unroll
            for (int i = 0; i < VEC; ++i) {
                local[i] = __float2bfloat16(tq_fp8_e4m3_to_float(pp[i]) * scale);
            }
        } else {
            // The tail is bf16 in the slot; the read is per-element because
            // `slot_base + rope_off` is at best 4-byte aligned.
            const __nv_bfloat16* tail = reinterpret_cast<const __nv_bfloat16*>(
                slot_base + lt.rope_off);
            const int t0 = d0 - lt.nope_dim;
            #pragma unroll
            for (int i = 0; i < VEC; ++i) local[i] = tail[t0 + i];
        }
        // The SMEM destination is wider-aligned than the source, so the
        // store side vectorises even though every gmem read above did not.
        tq_store_smem_elem_row<VEC>(k_smem_row, tx, local);
    }

    // Stage one token for the tensor-core body: the latent in DIM order
    // from the slot at `slot` (the raw bytes the body copied into SMEM).
    // Same values as fill_kv_smem_pair; the mma addresses dims by
    // position, so the tile carries no lane-plane permutation. Lane tx
    // takes 8-channel groups at 256 * plane + 8 * tx: a group divides the
    // exponent group (group % VEC == 0, VEC >= 8 here) and nope_dim, so it
    // reads one exponent and never straddles the FP8/bf16 boundary.
    template <int VEC>
    __device__ __forceinline__ static void stage_row_natural(
        SmemDtype* row, int tx, const uint8_t* slot,
        const float* /*codec_smem*/, const LoaderTensors& lt)
    {
        constexpr int G = VEC < 8 ? VEC : 8;
        #pragma unroll 1
        for (int pl = 0; pl < VEC / G; ++pl) {
            const int d0 = pl * (G * 32) + tx * G;
            __nv_bfloat16 local[G];
            if (d0 < lt.nope_dim) {
                const uint8_t* pp = slot + lt.nope_off + d0;
                const float scale = tq_e8m0_to_scale(slot[lt.scale_off + (d0 >> lt.group_shift)]);
                // Two E4M3 bytes per convert; every E4M3 value is exact in
                // fp16 and the scale is a power of two, so this is the same
                // value fill_kv_smem_pair stages.
                #pragma unroll
                for (int i = 0; i < G; i += 2) {
                    const __nv_fp8x2_storage_t two = static_cast<__nv_fp8x2_storage_t>(
                        pp[i] | (static_cast<unsigned>(pp[i + 1]) << 8));
                    const float2 f = __half22float2(
                        __half2(__nv_cvt_fp8x2_to_halfraw2(two, __NV_E4M3)));
                    local[i] = __float2bfloat16(f.x * scale);
                    local[i + 1] = __float2bfloat16(f.y * scale);
                }
            } else {
                const __nv_bfloat16* tail =
                    reinterpret_cast<const __nv_bfloat16*>(slot + lt.rope_off);
                const int t0 = d0 - lt.nope_dim;
                #pragma unroll
                for (int i = 0; i < G; ++i) local[i] = tail[t0 + i];
            }
            tq_copy_elem_vec<G>(row + d0, local);
        }
    }
};
